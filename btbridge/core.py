"""Shared Windows/BlueZ import engine. Never expose bonding secrets in results."""
import configparser, contextlib, copy, fcntl, io, json, os, re, shutil, subprocess, tempfile
from pathlib import Path
from datetime import datetime
from Registry import Registry
VERSION = '1.1.0'
MAC = re.compile(r'^[0-9A-F]{2}(:[0-9A-F]{2}){5}$')
BLUEZ = Path('/var/lib/bluetooth')
BACKUPS = Path('/var/lib/bluetooth-bridge/backups')

def mac(s):
    s = s.replace(':','').upper()
    if not re.fullmatch('[0-9A-F]{12}',s): raise ValueError('蓝牙地址无效')
    return ':'.join(s[i:i+2] for i in range(0,12,2))

def child(p, name):
    return next((x for x in p.iterdir() if x.name.casefold()==name.casefold()),p/name)

def hive_path(path):
    p=Path(path).resolve()
    if p.is_file() and p.name.upper()=='SYSTEM': return p
    for part in ('Windows','System32','config','SYSTEM'): p=child(p,part)
    if not p.is_file(): raise ValueError('未找到 Windows SYSTEM 注册表；请选 Windows 系统分区或 SYSTEM 文件')
    return p

def values(k): return {v.name().upper():v.value() for v in k.values()}

def name_of(k, fallback):
    v=values(k)
    for name in ('NAME','LENAME'):
        b=v.get(name)
        if isinstance(b,bytes): return b.decode('utf8','replace').rstrip('\0').strip() or fallback
        if isinstance(b,str): return b.strip() or fallback
    return fallback

def load_windows(path):
    p=hive_path(path)
    r=Registry.Registry(str(p))
    if r._regf.hive_sequence1()!=r._regf.hive_sequence2():
        raise ValueError('Windows 注册表未正常关闭，暂不导入。请在 Windows 完整关机后再试')
    n=r.open('Select').value('Current').value()
    base=fr'ControlSet{n:03d}\Services\BTHPORT\Parameters'
    try: adapters=r.open(base+'\\Keys').subkeys()
    except Registry.RegistryKeyNotFoundException: return []
    out=[]
    for a in adapters:
        try: adapter=mac(a.name())
        except ValueError: continue
        candidates=[]
        for v in a.values():
            if re.fullmatch('[a-fA-F0-9]{12}',v.name()) and isinstance(v.value(),bytes) and len(v.value())==16:
                candidates.append((v.name(),'classic',{'LINKKEY':v.value()}))
        for k in a.subkeys():
            v=values(k)
            if isinstance(v.get('LTK'),bytes) and len(v['LTK'])==16: candidates.append((k.name(),'ble',v))
        for address,kind,keys in candidates:
            try: address=mac(address)
            except ValueError: continue
            # Windows may store BLE under a transient address; Address carries the identity address.
            if kind=='ble' and isinstance(keys.get('ADDRESS'),int): address=mac(f'{keys["ADDRESS"]:012X}')
            name=address;updated=''
            try:
                d=r.open(base+'\\Devices\\'+address.replace(':','').lower())
                name=name_of(d,address);updated=d.timestamp().isoformat()
            except Registry.RegistryKeyNotFoundException: pass
            out.append({'id':adapter+'/'+address+'/'+kind,'adapter':adapter,'address':address,'name':name,'kind':kind,'updated':updated,'keys':keys})
    return out

def read_ini(path):
    c=configparser.ConfigParser(interpolation=None);c.optionxform=str
    c.read_string(Path(path).read_text());return c

def local_devices(adapter):
    root=BLUEZ/adapter
    out=[]
    if not root.exists():return out
    for p in sorted(root.iterdir()):
        if not MAC.fullmatch(p.name) or p.is_symlink() or not (p/'info').is_file():continue
        c=read_ini(p/'info')
        out.append({'address':p.name,'name':c.get('General','Name',fallback=p.name).strip()})
    return out

def adapter_addresses():
    p=subprocess.run(['/usr/bin/bluetoothctl','list'],capture_output=True,text=True,timeout=8)
    return [mac(a) for a in re.findall(r'Controller ([0-9A-Fa-f:]{17})',p.stdout)]

def list_devices(path):
    out=[]
    for d in load_windows(path):
        meta={k:v for k,v in d.items() if k!='keys'}
        meta['adapter_available']=d['adapter'] in adapter_addresses()
        local=local_devices(d['adapter'])
        meta['conflicts']=[x for x in local if x['address']==d['address'] or x['name'].casefold()==d['name'].casefold()]
        meta['same_keys']=False
        p=BLUEZ/d['adapter']/d['address']/'info'
        if p.exists():
            c=read_ini(p)
            section,key=('LinkKey','LINKKEY') if d['kind']=='classic' else ('LongTermKey','LTK')
            meta['same_keys']=c.get(section,'Key',fallback='').upper()==d['keys'][key].hex().upper()
        out.append(meta)
    return out

def make_config(d,template=None):
    c=copy.deepcopy(template) if template is not None else configparser.ConfigParser(interpolation=None)
    c.optionxform=str
    if not c.has_section('General'):c.add_section('General')
    c['General'].update({'Name':d['name'],'Trusted':'true','Blocked':'false','SupportedTechnologies':'BR/EDR;' if d['kind']=='classic' else 'LE;'})
    k=d['keys']
    if d['kind']=='classic':
        c['General']['AddressType']='public'
        c['LinkKey']={'Key':k['LINKKEY'].hex().upper(),'Type':c.get('LinkKey','Type',fallback='4'),'PINLength':c.get('LinkKey','PINLength',fallback='0')}
    else:
        c['General']['AddressType']='static' if k.get('ADDRESSTYPE',0)==1 else 'public'
        size=int(k.get('KEYLENGTH',16));ediv=int(k.get('EDIV',0));rand=int(k.get('ERAND',0))
        if not 7<=size<=16 or not 0<=ediv<=65535 or not 0<=rand<2**64:raise ValueError('Windows BLE 参数无效')
        for section in ('LongTermKey','PeripheralLongTermKey','SlaveLongTermKey'):
            c[section]={'Key':k['LTK'].hex().upper(),'Authenticated':'0','EncSize':str(size),'EDiv':str(ediv),'Rand':str(rand)}
        for sec,key in [('IdentityResolvingKey','IRK'),('LocalSignatureKey','CSRK'),('RemoteSignatureKey','CSRKINBOUND')]:
            if c.has_section(sec):c.remove_section(sec)
            if isinstance(k.get(key),bytes) and len(k[key])==16:
                c[sec]={'Key':k[key].hex().upper()}
                if 'Signature' in sec:c[sec].update({'Counter':'0','Authenticated':'false'})
    if c.has_section('LinkKey') and c.has_section('LongTermKey'):
        c['General']['SupportedTechnologies']='BR/EDR;LE;'
    return c

def service(action):
    p=subprocess.run(['/usr/bin/systemctl',action,'bluetooth.service'],capture_output=True,text=True,timeout=40)
    if p.returncode:raise RuntimeError('蓝牙服务操作失败：'+action)

def private_write(path,text):
    fd,name=tempfile.mkstemp(dir=path.parent,prefix='.bridge-')
    try:
        with os.fdopen(fd,'w') as f:
            os.fchmod(f.fileno(),0o600);f.write(text);f.flush();os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)

@contextlib.contextmanager
def locked():
    fd=os.open('/run/lock/bluetooth-bridge.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);yield
    finally:os.close(fd)

def import_device(path,device_id,mode):
    if mode not in ('keep','overwrite','replace'):raise ValueError('请选择保留、覆盖或删除旧记录后导入')
    matches=[d for d in load_windows(path) if d['id']==device_id]
    if len(matches)!=1:raise ValueError('Windows 设备记录已变化，请重新加载')
    d=matches[0];adapter=d['adapter'];root=BLUEZ/adapter;target=root/d['address']
    available=adapter_addresses()
    if adapter not in available:raise ValueError('没有找到与 Windows 地址相同的本机蓝牙适配器，已停止导入')
    if root.is_symlink() or target.is_symlink():raise ValueError('配对目录结构异常')
    conflicts=[x for x in local_devices(adapter) if x['address']==d['address'] or x['name'].casefold()==d['name'].casefold()]
    if mode=='keep' and conflicts:return {'message':'已保留 Linux 现有记录，未导入','skipped':True}
    with locked():
        BACKUPS.mkdir(parents=True,mode=0o700,exist_ok=True);os.chmod(BACKUPS.parent,0o700);os.chmod(BACKUPS,0o700)
        b=Path(tempfile.mkdtemp(prefix=datetime.now().strftime('%Y%m%d-%H%M%S-'),dir=BACKUPS))
        service('stop')
        existed=root.exists()
        try:
            if existed:shutil.copytree(root,b/'adapter',symlinks=True)
            private_write(b/'manifest.json',json.dumps({'adapter':adapter,'existed':existed,'device':d['name']},ensure_ascii=False))
            template=read_ini(target/'info') if (target/'info').exists() else None
            if template is None and len(conflicts)==1:template=read_ini(root/conflicts[0]['address']/'info')
            config=make_config(d,template)
            root.mkdir(mode=0o700,parents=True,exist_ok=True)
            if mode=='replace':
                for x in conflicts:
                    old=root/x['address']
                    if old.is_symlink():raise ValueError('旧记录目录异常')
                    shutil.rmtree(old)
                    cache=root/'cache'/x['address']
                    if cache.is_file():cache.unlink()
            target.mkdir(mode=0o700,exist_ok=True)
            buf=io.StringIO();config.write(buf,space_around_delimiters=False);private_write(target/'info',buf.getvalue())
            # Validate persisted key before starting bluetoothd.
            actual=read_ini(target/'info');sec,key=('LinkKey','LINKKEY') if d['kind']=='classic' else ('LongTermKey','LTK')
            if actual.get(sec,'Key')!=d['keys'][key].hex().upper():raise RuntimeError('密钥写入验证失败')
            service('start')
        except BaseException:
            if (b/'manifest.json').exists():
                if root.exists():shutil.rmtree(root)
                if existed:shutil.copytree(b/'adapter',root,symlinks=True)
            service('start');raise
    return {'message':'导入完成，蓝牙服务已恢复。请打开设备测试连接。','backup':b.name,'address':d['address'],'adapter':adapter}

def backups():
    if not BACKUPS.exists():return []
    out=[]
    for p in sorted(BACKUPS.iterdir(),reverse=True):
        if (p/'manifest.json').is_file():out.append({'id':p.name,**json.loads((p/'manifest.json').read_text())})
    return out

def restore(backup_id):
    if not re.fullmatch(r'[0-9]{8}-[0-9]{6}-[a-zA-Z0-9_-]+',backup_id):raise ValueError('备份编号无效')
    p=BACKUPS/backup_id;m=json.loads((p/'manifest.json').read_text());adapter=mac(m['adapter']);root=BLUEZ/adapter
    with locked():
        service('stop')
        try:
            # Keep current state as an undo point before restoring the selected backup.
            q=Path(tempfile.mkdtemp(prefix=datetime.now().strftime('%Y%m%d-%H%M%S-'),dir=BACKUPS))
            exists=root.exists()
            if exists:shutil.copytree(root,q/'adapter',symlinks=True)
            private_write(q/'manifest.json',json.dumps({'adapter':adapter,'existed':exists,'device':'恢复前的状态'}))
            if root.exists():shutil.rmtree(root)
            if m['existed']:shutil.copytree(p/'adapter',root,symlinks=True)
        except BaseException:
            if 'q' in locals() and (q/'manifest.json').exists():
                if root.exists():shutil.rmtree(root)
                if exists:shutil.copytree(q/'adapter',root,symlinks=True)
            raise
        finally:service('start')
    return {'message':'已恢复所选备份（该适配器的全部配对记录）','backup':q.name}

def dispatch(req):
    op=req.get('operation')
    if op=='list':return {'devices':list_devices(req['path'])}
    if op=='import':
        result=import_device(req['path'],req['device'],req['mode']);result['devices']=list_devices(req['path']);return result
    if op=='backups':return {'backups':backups()}
    if op=='restore':return restore(req['backup'])
    raise ValueError('不支持的操作')

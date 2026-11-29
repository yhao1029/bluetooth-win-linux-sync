import json,os,subprocess,tempfile,time,shlex,shutil
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
HELPER=BASE/'helper.py'

def discover():
    """Mounted Windows roots plus unmounted NTFS partitions. No disk writes."""
    found=[]
    try:
        data=json.loads(subprocess.check_output(['lsblk','-J','-p','-o','NAME,LABEL,FSTYPE,MOUNTPOINTS'],text=True))
        def walk(items):
            for x in items:
                fs=x.get('fstype') or '';mounts=x.get('mountpoints') or []
                if fs.lower() in ('ntfs','ntfs3','bitlocker'):
                    roots=[m for m in mounts if m]
                    for root in roots:
                        try:
                            from btbridge.core import hive_path
                            hive_path(root)
                        except (OSError,ValueError):continue
                        found.append({'label':f'{x.get("label") or "Windows"} · {root}','path':root,'device':x['name']})
                    if not roots:found.append({'label':f'{x.get("label") or "未挂载分区"} · {x["name"]} ({fs})','path':None,'device':x['name']})
                walk(x.get('children',[]))
        walk(data['blockdevices'])
    except (OSError,subprocess.SubprocessError,ValueError):pass
    return found

def mount_partition(device):
    p=subprocess.run(['udisksctl','mount','-b',device],capture_output=True,text=True,timeout=90)
    if p.returncode:raise RuntimeError('无法挂载所选分区，请在“文件”中解锁或挂载 Windows 分区后重试')
    data=json.loads(subprocess.check_output(['findmnt','-J','-S',device,'-o','TARGET'],text=True))
    return data['filesystems'][0]['target']

def request(req,gui=False):
    with tempfile.TemporaryDirectory(prefix='bluetooth-bridge-') as folder:
        root=Path(folder);r=root/'request.json';r.write_text(json.dumps(req));r.chmod(0o600)
        out=root/'result.json'
        if os.geteuid()==0:
            p=subprocess.run(['/usr/bin/python3','-I',str(HELPER),str(r)],capture_output=True,text=True,timeout=120)
            text=p.stdout
        elif not gui:
            p=subprocess.run(['sudo','/usr/bin/python3','-I',str(HELPER),str(r)],capture_output=False,stdout=subprocess.PIPE,text=True,timeout=240)
            text=p.stdout
        else:
            # Use the visible terminal consistently: this host's polkit dialog sometimes appears in another GNOME session.
            argv=['sudo','/usr/bin/python3','-I',str(HELPER),str(r)]
            script=shlex.join(argv)+' > '+shlex.quote(str(out))+'; echo "操作结束，此窗口将自动关闭。"'
            done=root/'done'
            script+='; touch '+shlex.quote(str(done))
            terminals=[('gnome-terminal',['--title=Bluetooth Bridge','--','/bin/bash','-c',script]),
                       ('konsole',['-e','/bin/bash','-c',script]),
                       ('xfce4-terminal',['--disable-server','-x','/bin/bash','-c',script]),
                       ('xterm',['-e','/bin/bash','-c',script]),
                       ('x-terminal-emulator',['-e','/bin/bash','-c',script])]
            selected=next(((cmd,args) for cmd,args in terminals if shutil.which(cmd)),None)
            if selected is None:
                raise RuntimeError('需要一个终端进行管理员认证：请安装 gnome-terminal、konsole、xfce4-terminal 或 xterm，或在终端运行 bluetooth-bridge wizard')
            subprocess.Popen([selected[0],*selected[1]],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
            until=time.monotonic()+240
            while not done.exists():
                if time.monotonic()>until:raise RuntimeError('管理员认证已超时，请关闭认证窗口后重试')
                time.sleep(.2)
            text=out.read_text() if out.exists() else ''
        try:result=json.loads(text)
        except ValueError:raise RuntimeError('操作未完成或管理员认证已取消')
        if not result.get('ok'):raise RuntimeError(result.get('error','操作失败'))
        return result

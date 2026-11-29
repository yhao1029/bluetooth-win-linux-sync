#!/usr/bin/python3
"""Build native packages and a portable source installer from one versioned tree."""
from pathlib import Path
import argparse,hashlib,os,shutil,subprocess,sys,tarfile,tempfile,time,io,base64
BASE=Path(__file__).resolve().parent
sys.path[:0]=[str(BASE),str(BASE/'vendor')]
from btbridge.core import VERSION

def stage():
 root=BASE/'build/package'
 if root.exists():shutil.rmtree(root)
 app=root/'usr/lib/bluetooth-bridge';app.mkdir(parents=True)
 for f in ['bridge.py','helper.py']:shutil.copy2(BASE/f,app/f)
 for d in ['btbridge','vendor']:shutil.copytree(BASE/d,app/d,ignore=shutil.ignore_patterns('__pycache__','*.pyc','RECORD','INSTALLER','REQUESTED'))
 (root/'usr/bin').mkdir(parents=True)
 launcher=root/'usr/bin/bluetooth-bridge';launcher.write_text('#!/bin/sh\nexec /usr/bin/python3 -I /usr/lib/bluetooth-bridge/bridge.py "$@"\n');launcher.chmod(0o755)
 for src,dest in [('packaging/io.local.BluetoothBridge.desktop','usr/share/applications/io.local.BluetoothBridge.desktop'),('packaging/bluetooth-bridge.svg','usr/share/icons/hicolor/scalable/apps/bluetooth-bridge.svg')]:
  target=root/dest;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(BASE/src,target)
 doc=root/'usr/share/doc/bluetooth-bridge';doc.mkdir(parents=True)
 for name in ['README.md','README.en.md','LICENSE','THIRD_PARTY_NOTICES.md']:shutil.copy2(BASE/name,doc/name)
 for p in root.rglob('*'):
  if p.is_dir():p.chmod(0o755)
  else:p.chmod(0o755 if p==launcher else 0o644)
 return root

def deb(root):
 control=root/'DEBIAN';control.mkdir()
 (control/'control').write_text(f'''Package: bluetooth-bridge
Version: {VERSION}
Section: utils
Priority: optional
Architecture: all
Maintainer: yhao1029 <yhao1029@users.noreply.github.com>
Homepage: https://github.com/yhao1029/bluetooth-win-linux-sync
Depends: python3 (>= 3.10), python3-gi, gir1.2-gtk-4.0 (>= 4.8), gir1.2-adw-1 (>= 1.2), bluez, gnome-terminal, sudo, udisks2, util-linux
Description: Import Windows Bluetooth pairings into Linux
 Native GTK4/libadwaita GUI and CLI with Classic/BLE import,
 conflict handling, backups and restore. Windows registry is read-only.
''')
 subprocess.run(['dpkg-deb','--root-owner-group','--build',str(root),str(BASE/'dist'/f'bluetooth-bridge_{VERSION}_all.deb')],check=True)
 shutil.rmtree(control)

def rpm(root):
 top=BASE/'build/rpmbuild'
 for name in ['BUILD','RPMS','SOURCES','SPECS','SRPMS']: (top/name).mkdir(parents=True,exist_ok=True)
 spec=top/'SPECS/bluetooth-bridge.spec'
 spec.write_text(f'''Name: bluetooth-bridge
Version: {VERSION}
Release: 1
Summary: Import Windows Bluetooth pairings into Linux
License: MIT AND Apache-2.0 AND BSD-2-Clause
URL: https://github.com/yhao1029/bluetooth-win-linux-sync
BuildArch: noarch
Requires: python3 >= 3.10
Requires: python3-gobject, gtk4 >= 4.8, libadwaita >= 1.2, bluez, udisks2, util-linux, sudo, gnome-terminal
AutoReqProv: no
%description
GTK4/libadwaita desktop app and CLI. Classic/BLE import, backups and restore.
%prep
%build
%install
mkdir -p %{{buildroot}}
cp -a {root}/usr %{{buildroot}}/
%files
/usr/bin/bluetooth-bridge
/usr/lib/bluetooth-bridge
/usr/share/applications/io.local.BluetoothBridge.desktop
/usr/share/icons/hicolor/scalable/apps/bluetooth-bridge.svg
/usr/share/doc/bluetooth-bridge
''')
 cmd=[shutil.which('rpmbuild') or str(BASE/'tools/runtime/usr/bin/rpmbuild'),'--define',f'_topdir {top}','--define','_build_id_links none','--define','_buildhost reproducible','--define','__os_install_post %{nil}','-bb',str(spec)]
 local=BASE/'tools/runtime/usr/lib/rpm'
 if local.exists():cmd[1:1]=['--macros',str(local/'macros'),'--define',f'_rpmconfigdir {local}']
 env=os.environ.copy()
 if local.exists():env['LD_LIBRARY_PATH']=str(BASE/'tools/runtime/usr/lib/x86_64-linux-gnu')
 subprocess.run(cmd,check=True,env=env)
 for p in (top/'RPMS').rglob('*.rpm'):shutil.copy2(p,BASE/'dist'/p.name)

def arch(root):
 name=f'bluetooth-bridge-{VERSION}-1-any.pkg.tar.zst'
 info=f'''pkgname = bluetooth-bridge
pkgbase = bluetooth-bridge
pkgver = {VERSION}-1
pkgdesc = Import Windows Bluetooth pairings into Linux (GTK4 GUI and CLI)
url = https://github.com/yhao1029/bluetooth-win-linux-sync
builddate = {int(time.time())}
packager = yhao1029
size = {sum(p.stat().st_size for p in root.rglob('*') if p.is_file())}
arch = any
license = MIT
'''
 for dep in ['python>=3.10','python-gobject','gtk4','libadwaita','bluez','bluez-utils','udisks2','util-linux','sudo','gnome-terminal']:info+='depend = '+dep+'\n'
 (root/'.PKGINFO').write_text(info)
 try:subprocess.run(['tar','--zstd','--owner=0','--group=0','-cf',str(BASE/'dist'/name),'-C',str(root),'.PKGINFO','usr'],check=True)
 finally:(root/'.PKGINFO').unlink()

def portable():
 name=f'bluetooth-bridge-{VERSION}'
 allow=['btbridge','vendor','tests','packaging','docs','.github','bridge.py','helper.py','build.py','README.md','README.en.md','LICENSE','THIRD_PARTY_NOTICES.md','CHANGELOG.md','install.sh','bluetooth-sync.sh','蓝牙同步.sh','.gitignore']
 with tarfile.open(BASE/'dist'/f'{name}-portable.tar.gz','w:gz') as t:
  for item in allow:
   if not (BASE/item).exists():continue
   t.add(BASE/item,arcname=name+'/'+item,filter=lambda ti:None if '__pycache__' in ti.name or ti.name.endswith('.pyc') else ti)
 shutil.copy2(BASE/'bluetooth-sync.sh',BASE/'dist/bluetooth-sync.sh')
 shutil.copy2(BASE/'install.sh',BASE/'dist/install.sh')
 # A genuinely standalone shell artifact: embedded CLI and vendored parser, no network fetch.
 payload=io.BytesIO()
 with tarfile.open(fileobj=payload,mode='w:gz') as t:
  for item in ['bridge.py','helper.py','btbridge','vendor','LICENSE','THIRD_PARTY_NOTICES.md']:
   t.add(BASE/item,arcname=item,filter=lambda ti:None if '__pycache__' in ti.name or ti.name.endswith('.pyc') else ti)
 header="""#!/bin/sh
# Self-contained CLI bundle; Python 3.10+, sudo, BlueZ and systemd are required.
set -eu
bridge_tmp=$(mktemp -d)
trap 'rm -rf -- "$bridge_tmp"' EXIT HUP INT TERM
sed '1,/^__BRIDGE_PAYLOAD__$/d' "$0" | base64 -d | tar -xz -C "$bridge_tmp"
/usr/bin/python3 -I "$bridge_tmp/bridge.py" wizard "$@"
exit $?
__BRIDGE_PAYLOAD__
"""
 standalone=BASE/'dist/bluetooth-sync-standalone.sh'
 standalone.write_text(header+base64.encodebytes(payload.getvalue()).decode());standalone.chmod(0o755)


def main():
 parser=argparse.ArgumentParser();parser.add_argument('--format',choices=['all','deb','rpm','arch','portable','stage'],default='deb');args=parser.parse_args()
 (BASE/'dist').mkdir(exist_ok=True)
 if args.format=='portable':portable();return
 root=stage()
 if args.format=='stage':return
 for name,fn in [('deb',deb),('rpm',rpm),('arch',arch)]:
  if args.format in ('all',name):fn(root)
 if args.format=='all':portable()
 checks=[]
 for p in sorted((BASE/'dist').iterdir()):
  if p.is_file() and (VERSION in p.name or p.suffix=='.sh'):checks.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name)
 (BASE/'dist/SHA256SUMS').write_text('\n'.join(checks)+'\n')
if __name__=='__main__':main()

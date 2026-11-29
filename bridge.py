#!/usr/bin/python3
import argparse,json,sys
from pathlib import Path
BASE=Path(__file__).resolve().parent
sys.path[:0]=[str(BASE),str(BASE/'vendor')]
from btbridge.client import discover,request
from btbridge.core import VERSION

def main():
    p=argparse.ArgumentParser(description='蓝牙配对桥：把 Windows 已配对设备导入 Linux；不写 Windows 注册表')
    p.add_argument('--version',action='version',version=VERSION)
    sub=p.add_subparsers(dest='action')
    sub.add_parser('wizard',help='交互式命令行向导');sub.add_parser('gui',help='打开图形界面');sub.add_parser('partitions',help='查找 Windows 分区')
    ls=sub.add_parser('list',help='加载 Windows 已配对设备');ls.add_argument('path')
    imp=sub.add_parser('import',help='备份并导入一个设备');imp.add_argument('path');imp.add_argument('device',help='list 给出的设备 id')
    imp.add_argument('--mode',choices=['keep','overwrite','replace'],default='keep',help='keep=保留不导入；overwrite=覆盖同地址且保留其他同名；replace=删除同名旧记录后导入')
    imp.add_argument('--yes',action='store_true',help='确认短暂重启蓝牙服务')
    sub.add_parser('backups',help='列出可恢复备份')
    res=sub.add_parser('restore',help='恢复一个适配器的全部配对记录');res.add_argument('backup');res.add_argument('--yes',action='store_true')
    args=p.parse_args()
    if args.action in (None,'gui'):
        from btbridge.gui import main as gui_main
        return gui_main()
    try:
        if args.action=='wizard':
            from btbridge.wizard import main as wizard
            return wizard()
        if args.action=='partitions':result=discover()
        else:
            req={'operation':args.action}
            if args.action in ('list','import'):req['path']=args.path
            if args.action=='import':req.update(device=args.device,mode=args.mode)
            if args.action=='restore':req['backup']=args.backup
            if args.action in ('import','restore') and not args.yes:
                if input('将自动备份并短暂重启蓝牙，继续？[y/N] ').strip().lower()!='y':return 0
            result=request(req)
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0
    except (Exception,KeyboardInterrupt) as e:
        print('错误：'+str(e),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())

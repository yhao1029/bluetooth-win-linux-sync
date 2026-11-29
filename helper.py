#!/usr/bin/python3 -I
import sys,json,os
from pathlib import Path
sys.dont_write_bytecode=True
BASE=Path(__file__).resolve().parent
sys.path[:0]=[str(BASE),str(BASE/'vendor')]
from btbridge.core import dispatch

def main():
    try:
        if os.geteuid()!=0:raise ValueError('需要管理员认证')
        if len(sys.argv)!=2:raise ValueError('请求参数无效')
        p=Path(sys.argv[1]);st=p.stat()
        uid=int(os.environ.get('SUDO_UID',os.environ.get('PKEXEC_UID','0')))
        if st.st_size>65536 or (uid and st.st_uid!=uid):raise ValueError('请求文件无效')
        req=json.loads(p.read_text())
        result=dispatch(req)
        print(json.dumps({'ok':True,**result},ensure_ascii=False))
    except Exception as e:
        # Parser exceptions can contain data; only user-facing controlled errors are emitted.
        message=str(e) if isinstance(e,(ValueError,RuntimeError)) else '操作失败：'+type(e).__name__+'。请检查分区权限或重新加载'
        print(json.dumps({'ok':False,'error':message},ensure_ascii=False));return 1
    return 0
if __name__=='__main__':raise SystemExit(main())

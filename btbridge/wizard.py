"""Interactive CLI front end; all privileged work uses the shared engine."""
from btbridge.client import discover,mount_partition,request

def choose(prompt,items):
    for n,text in enumerate(items,1):print(f'  {n}. {text}')
    while True:
        value=input(prompt+'（q 退出）：').strip()
        if value.lower()=='q':raise KeyboardInterrupt
        if value.isdigit() and 1<=int(value)<=len(items):return int(value)-1
        print('请输入列表中的编号。')

def main():
    print('蓝牙配对桥 · 命令行向导\n读取 Windows 配对到 Linux；认证时请在终端输入 sudo 密码。')
    sources=discover()
    n=choose('选择 Windows 来源',[x['label'] for x in sources]+['手动输入 Windows 目录 / SYSTEM 文件'])
    if n==len(sources):path=input('Windows 路径：').strip()
    else:path=sources[n]['path'] or mount_partition(sources[n]['device'])
    result=request({'operation':'list','path':path});devices=result['devices']
    if not devices:print('未找到有配对凭据的设备。');return 0
    n=choose('选择设备',[x['name']+' · '+x['address']+' · '+x['kind']+(' · 已同步' if x['same_keys'] else '') for x in devices]);device=devices[n]
    mode='overwrite'
    if device['conflicts']:
        print('Linux 中相关记录：')
        for x in device['conflicts']:print('  '+x['name']+' · '+x['address'])
        mode=['keep','overwrite','replace'][choose('选择处理方式',['保留现有，跳过导入','覆盖同地址，保留其他同名记录','删除同名旧记录后导入'])]
    if mode=='keep':print('已保留现有配对，没有修改。');return 0
    if input('将自动备份并短暂重启蓝牙。继续？[y/N] ').strip().lower()!='y':return 0
    result=request({'operation':'import','path':path,'device':device['id'],'mode':mode})
    print(result['message'])
    if result.get('backup'):print('备份编号：'+result['backup'])
    print('请打开蓝牙设备，使用系统蓝牙设置连接；不要重新配对。')
    return 0

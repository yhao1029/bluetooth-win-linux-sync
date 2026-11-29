import threading
import gi
gi.require_version('Gtk','4.0');gi.require_version('Adw','1')
from gi.repository import Gtk,Adw,GLib,Gio
from btbridge.client import discover,mount_partition,request
from btbridge.core import VERSION

class Window(Adw.ApplicationWindow):
    def __init__(self,app):
        super().__init__(application=app,title='蓝牙配对桥',default_width=860,default_height=760)
        self.path=None;self.devices=[];self.sources=[];self.busy=False
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.set_content(box)
        header=Adw.HeaderBar();header.set_title_widget(Adw.WindowTitle(title='蓝牙配对桥',subtitle='Windows → Linux'))
        backup=Gtk.Button(icon_name='document-revert-symbolic',tooltip_text='备份与恢复');backup.connect('clicked',self.show_backups);header.pack_start(backup)
        about=Gtk.Button(icon_name='help-about-symbolic',tooltip_text='关于');about.connect('clicked',self.about);header.pack_end(about);box.append(header)
        scroll=Gtk.ScrolledWindow(vexpand=True);box.append(scroll)
        clamp=Adw.Clamp(maximum_size=780);scroll.set_child(clamp)
        content=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12,margin_start=24,margin_end=24,margin_top=18,margin_bottom=24);clamp.set_child(content)
        title=Gtk.Label(label='同步 Windows 蓝牙设备',xalign=0);title.add_css_class('title-2');content.append(title)
        desc=Gtk.Label(label='读取 Windows 的配对记录，选择设备后导入 Linux。每次修改前自动备份。',wrap=True,xalign=0);desc.add_css_class('dim-label');content.append(desc)
        group=Adw.PreferencesGroup(title='1 · 选择 Windows 系统分区',description='支持自动查找、挂载分区，或手动选择目录 / SYSTEM 注册表文件。');content.append(group)
        row=Adw.ActionRow(title='Windows 来源')
        self.combo=Gtk.DropDown(model=Gtk.StringList.new([]),valign=Gtk.Align.CENTER,hexpand=True)
        row.add_suffix(self.combo);group.add(row)
        buttons=Gtk.Box(spacing=8,margin_top=10)
        for label,callback in [('重新查找',self.find_sources),('选择目录',self.choose_folder),('选择 SYSTEM 文件',self.choose_file)]:
            b=Gtk.Button(label=label);b.connect('clicked',callback);buttons.append(b)
        self.load=Gtk.Button(label='加载配对设备');self.load.add_css_class('suggested-action');self.load.connect('clicked',self.load_source);buttons.append(self.load)
        content.append(buttons)
        self.source_label=Gtk.Label(label='尚未加载',xalign=0,wrap=True);self.source_label.add_css_class('dim-label')
        devices_group=Adw.PreferencesGroup(title='2 · 选择要同步的设备',description='只显示 Windows 保存了配对凭据的设备；不会显示密钥。');content.append(devices_group)
        self.list=Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE);self.list.add_css_class('boxed-list')
        device_scroll=Gtk.ScrolledWindow(min_content_height=230,max_content_height=320,propagate_natural_height=True);device_scroll.set_child(self.list);devices_group.add(device_scroll)
        self.empty=Gtk.Label(label='加载 Windows 分区后，设备会显示在这里。',margin_top=24,margin_bottom=24);self.list.set_placeholder(self.empty)
        self.list.connect('row-selected',lambda *_:self.update_buttons())
        bottom=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8,margin_start=24,margin_end=24,margin_top=10,margin_bottom=16);box.append(bottom)
        self.status=Gtk.Label(label='准备就绪',wrap=True,xalign=0,selectable=True);bottom.append(self.status)
        self.spinner=Gtk.Spinner();bottom.append(self.spinner)
        self.apply=Gtk.Button(label='导入所选设备',sensitive=False,halign=Gtk.Align.END);self.apply.add_css_class('suggested-action');self.apply.add_css_class('pill');self.apply.connect('clicked',self.confirm_import);bottom.append(self.apply)
        foot=Gtk.Label(label='认证时会打开终端窗口。蓝牙服务会短暂重启，连接中的设备可能瞬断。',wrap=True,xalign=0);foot.add_css_class('dim-label');bottom.append(foot)
        self.find_sources()

    def update_buttons(self):
        self.load.set_sensitive(not self.busy)
        self.apply.set_sensitive(not self.busy and self.list.get_selected_row() is not None)
    def job(self,fn,done):
        if self.busy:return
        self.busy=True;self.spinner.start();self.update_buttons();self.status.set_text('正在处理，请完成管理员认证…')
        def worker():
            try:result=fn();error=None
            except Exception as e:result=None;error=str(e)
            def finish():
                self.busy=False;self.spinner.stop();self.update_buttons()
                if error:self.status.set_text(error);self.message('操作未完成',error)
                else:done(result)
                return False
            GLib.idle_add(finish)
        threading.Thread(target=worker,daemon=True).start()
    def message(self,title,text):
        d=Adw.MessageDialog(transient_for=self,heading=title,body=text);d.add_response('ok','知道了');d.present()
    def find_sources(self,*_):
        if self.busy:return
        self.sources=discover();self.combo.set_model(Gtk.StringList.new([x['label'] for x in self.sources]))
        self.status.set_text('请选择分区后加载。' if self.sources else '未找到可用分区。请在“文件”中挂载 Windows，或手动选择。')
    def choose_folder(self,*_):self.choose(Gtk.FileChooserAction.SELECT_FOLDER)
    def choose_file(self,*_):self.choose(Gtk.FileChooserAction.OPEN)
    def choose(self,action):
        if self.busy:return
        d=Gtk.FileChooserNative(title='选择 Windows 分区或 SYSTEM',transient_for=self,action=action,accept_label='选择',cancel_label='取消')
        def response(dialog,response):
            if response==Gtk.ResponseType.ACCEPT:
                p=dialog.get_file().get_path()
                if p:
                    self.sources.append({'label':p,'path':p,'device':None});self.combo.set_model(Gtk.StringList.new([x['label'] for x in self.sources]));self.combo.set_selected(len(self.sources)-1)
            dialog.destroy()
        d.connect('response',response);d.show()
    def load_source(self,*_):
        i=self.combo.get_selected()
        if i>=len(self.sources):self.message('请选择来源','先选择 Windows 分区或目录。');return
        source=self.sources[i]
        def work():
            path=source['path'] or mount_partition(source['device'])
            result=request({'operation':'list','path':path},gui=True)
            return path,result
        def done(result):
            self.path,result=result;self.source_label.set_text('已加载：'+self.path);self.populate(result['devices']);self.status.set_text(f'找到 {len(self.devices)} 个已配对设备。')
        self.job(work,done)
    def populate(self,devices):
        self.devices=devices
        while self.list.get_first_child():self.list.remove(self.list.get_first_child())
        for d in devices:
            row=Adw.ActionRow(title=d['name'],subtitle=f'{d["address"]}  ·  '+('经典蓝牙' if d['kind']=='classic' else '低功耗蓝牙 BLE')+'  ·  适配器 '+d['adapter'])
            status='已同步' if d['same_keys'] else ('存在同名 / 同地址记录' if d['conflicts'] else '可导入')
            if not d['adapter_available']:status='未找到对应的本机适配器'
            label=Gtk.Label(label=status,margin_start=8);label.add_css_class('dim-label');row.add_suffix(label);self.list.append(row)
        self.update_buttons()
    def confirm_import(self,*_):
        row=self.list.get_selected_row()
        if row is None:return
        device=self.devices[row.get_index()]
        if not device['adapter_available']:self.message('无法导入','未找到与 Windows 相同地址的蓝牙适配器。');return
        conflicts=device['conflicts'];body='将自动备份 Linux 配对记录，并短暂重启蓝牙服务。'
        if conflicts:body+='\n\nLinux 中相关记录：\n'+'\n'.join(x['name']+' · '+x['address'] for x in conflicts)
        d=Adw.MessageDialog(transient_for=self,heading='导入 '+device['name']+'？',body=body)
        modes=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12)
        options=[]
        for mode,label in [('keep','保留 Linux 现有记录，不导入'),('overwrite','覆盖同地址记录；保留其他同名记录'),('replace','删除同名旧记录后导入')]:
            check=Gtk.CheckButton(label=label)
            if options:check.set_group(options[0][1])
            modes.append(check);options.append((mode,check))
        options[1][1].set_active(True)
        if conflicts:d.set_extra_child(modes)
        d.add_response('cancel','取消');d.add_response('apply','备份并导入');d.set_response_appearance('apply',Adw.ResponseAppearance.SUGGESTED);d.set_close_response('cancel')
        def response(dialog,response):
            if response!='apply':return
            mode=next(x for x,c in options if c.get_active()) if conflicts else 'overwrite'
            self.job(lambda:request({'operation':'import','path':self.path,'device':device['id'],'mode':mode},gui=True),lambda r:self.import_done(r,device))
        d.connect('response',response);d.present()
    def import_done(self,result,device):
        text=result['message']
        if result.get('backup'):text+='\n备份编号：'+result['backup']
        self.status.set_text(text)
        if 'devices' in result:self.populate(result['devices'])
        if result.get('skipped'):return
        d=Adw.MessageDialog(transient_for=self,heading='配对记录已导入',body=text+'\n\n请打开设备（不要重新配对）。可以现在尝试连接。')
        d.add_response('close','完成');d.add_response('connect','尝试连接');d.set_response_appearance('connect',Adw.ResponseAppearance.SUGGESTED)
        def connect(dialog,response):
            if response!='connect':return
            def work():
                import subprocess
                p=subprocess.run(['bluetoothctl','--timeout','20','connect',device['address']],capture_output=True,text=True,timeout=25)
                return '连接成功，请测试实际使用。' if p.returncode==0 and 'Connection successful' in p.stdout else '暂未连接成功。请确认设备已开机，并在系统蓝牙设置中重试；不必重新配对。'
            self.job(work,lambda r:self.status.set_text(r))
        d.connect('response',connect);d.present()
    def show_backups(self,*_):
        def done(r):
            items=r['backups']
            if not items:self.message('没有备份','首次导入后会自动生成备份。');return
            d=Adw.MessageDialog(transient_for=self,heading='恢复配对备份',body='恢复会还原所选适配器当时的全部配对记录，并短暂重启蓝牙。恢复前也会保存当前状态。')
            combo=Gtk.DropDown(model=Gtk.StringList.new([x['id']+' · '+x['device'] for x in items]));d.set_extra_child(combo)
            d.add_response('cancel','取消');d.add_response('restore','恢复所选备份');d.set_response_appearance('restore',Adw.ResponseAppearance.DESTRUCTIVE)
            d.connect('response',lambda dialog,response:self.job(lambda:request({'operation':'restore','backup':items[combo.get_selected()]['id']},gui=True),lambda r:self.status.set_text(r['message'])) if response=='restore' else None);d.present()
        self.job(lambda:request({'operation':'backups'},gui=True),done)
    def about(self,*_):
        self.message('蓝牙配对桥 '+VERSION,'原生 GTK4 / libadwaita 界面\n图形版与命令行共用同一同步引擎。\nWindows 注册表只读；密钥不显示、不写入日志。\n作者：本机定制工具')

class Application(Adw.Application):
    def __init__(self):super().__init__(application_id='io.local.BluetoothBridge',flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
    def do_activate(self):
        if not self.get_active_window():Window(self)
        self.get_active_window().present()

def main():return Application().run([])

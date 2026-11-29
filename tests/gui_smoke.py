"""Render a synthetic demo. No disks, registry or pairing files are accessed."""
from pathlib import Path
import sys
BASE=Path(__file__).resolve().parents[1];sys.path[:0]=[str(BASE),str(BASE/'vendor')]
import gi
gi.require_version('Gtk','4.0');gi.require_version('Adw','1')
from gi.repository import Gtk,GLib
from btbridge.gui import Application,Window
from unittest.mock import patch
app=Application()
def activated(app):
 with patch('btbridge.gui.discover',return_value=[{'label':'Windows · /mnt/windows','path':'/mnt/windows','device':'/dev/demo'}]):
  w=app.get_active_window()
  if w is None:w=Window(app);w.present()
 adapter='02:00:00:00:00:01'
 devices=[{'id':'demo','name':name,'adapter':adapter,'address':f'02:00:00:00:01:{n:02X}','kind':kind,'updated':'','adapter_available':True,'same_keys':n==2,'conflicts':[]} for n,(name,kind) in enumerate([('Bluetooth Headphones','classic'),('Wireless Mouse','ble'),('Bluetooth Keyboard','ble')])]
 w.populate(devices);w.list.select_row(w.list.get_row_at_index(0));w.path='/mnt/windows';w.status.set_text('已加载 3 个设备 · 演示数据 / Sample data')
 def capture():
  try:
   from gi.repository import Gsk
   paint=Gtk.WidgetPaintable.new(w);snap=Gtk.Snapshot.new();paint.snapshot(snap,w.get_width(),w.get_height());node=snap.to_node()
   renderer=Gsk.Renderer.new_for_surface(w.get_surface());texture=renderer.render_texture(node,None)
   (BASE/'docs').mkdir(exist_ok=True);texture.save_to_png(str(BASE/'docs/screenshot.png'));renderer.unrealize()
  except Exception as e:
   print('Screenshot unavailable:',type(e).__name__,flush=True)
  assert w.apply.get_sensitive() and len(w.devices)==3
  print('GUI smoke passed with synthetic data.',flush=True);app.quit();return False
 GLib.timeout_add(1000,capture)
app.connect('activate',activated);app.run([])

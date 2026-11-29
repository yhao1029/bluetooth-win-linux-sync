import contextlib,copy,io,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
BASE=Path(__file__).resolve().parents[1];sys.path[:0]=[str(BASE),str(BASE/'vendor')]
from btbridge import core as c

class ImportTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name)
  self.adapter='11:22:33:44:55:66';self.old='C1:22:33:44:55:66';self.new='D0:11:22:33:44:55'
  self.root=self.base/'bluez'/self.adapter;self.root.mkdir(parents=True)
  for address,name in [(self.old,'Mouse'),('AA:BB:CC:DD:EE:FF','Headset')]:
   p=self.root/address;p.mkdir();(p/'info').write_text('[General]\nName='+name+'\nAddressType=static\n[LongTermKey]\nKey='+'00'*16+'\n')
  self.device={'id':'test','name':'Mouse','adapter':self.adapter,'address':self.new,'kind':'ble','keys':{'LTK':b'1'*16,'IRK':b'2'*16,'CSRK':b'3'*16,'CSRKINBOUND':b'4'*16,'EDIV':7,'ERAND':123,'KEYLENGTH':16,'ADDRESSTYPE':1}}
  self.stack=contextlib.ExitStack()
  for target,value in [('BLUEZ',self.base/'bluez'),('BACKUPS',self.base/'backups')]:self.stack.enter_context(patch.object(c,target,value))
  self.stack.enter_context(patch.object(c,'locked',contextlib.nullcontext))
  self.stack.enter_context(patch.object(c,'adapter_addresses',return_value=[self.adapter]))
  self.stack.enter_context(patch.object(c,'load_windows',return_value=[self.device]))
  self.service=self.stack.enter_context(patch.object(c,'service'))
 def tearDown(self):self.stack.close();self.tmp.cleanup()
 def test_keep_does_not_restart_or_write(self):
  self.assertTrue(c.import_device('unused','test','keep')['skipped']);self.service.assert_not_called();self.assertFalse((self.root/self.new).exists())
 def test_overwrite_preserves_other_slot_and_headset(self):
  r=c.import_device('unused','test','overwrite');self.assertTrue((self.root/self.old).exists());self.assertTrue((self.root/'AA:BB:CC:DD:EE:FF').exists())
  config=c.read_ini(self.root/self.new/'info')
  for section in ('LongTermKey','PeripheralLongTermKey','SlaveLongTermKey'):self.assertEqual(config.get(section,'Key'),(b'1'*16).hex().upper())
  self.assertEqual(config.get('LongTermKey','Rand'),'123');self.assertEqual(config.get('IdentityResolvingKey','Key'),(b'2'*16).hex().upper())
  self.assertEqual((self.root/self.new/'info').stat().st_mode & 0o777,0o600)
  self.assertTrue((c.BACKUPS/r['backup']/'adapter'/self.old/'info').exists())
 def test_replace_removes_only_same_name(self):
  c.import_device('unused','test','replace');self.assertFalse((self.root/self.old).exists());self.assertTrue((self.root/'AA:BB:CC:DD:EE:FF').exists())
 def test_service_failure_rolls_back(self):
  self.service.side_effect=[None,RuntimeError('start failed'),None]
  with self.assertRaises(RuntimeError):c.import_device('unused','test','replace')
  self.assertTrue((self.root/self.old).exists());self.assertFalse((self.root/self.new).exists())
 def test_restore_restores_old_state_and_saves_undo(self):
  r=c.import_device('unused','test','replace');c.restore(r['backup']);self.assertTrue((self.root/self.old).exists());self.assertFalse((self.root/self.new).exists());self.assertEqual(len(c.backups()),2)
 def test_invalid_adapter_rejected(self):
  with patch.object(c,'adapter_addresses',return_value=[]):
   with self.assertRaises(ValueError):c.import_device('unused','test','overwrite')
  self.service.assert_not_called()
 def test_classic_preserves_codec_metadata(self):
  self.device['kind']='classic';self.device['keys']={'LINKKEY':b'5'*16};self.device['name']='Headset';self.device['address']='AA:BB:CC:DD:EE:FF'
  p=self.root/self.device['address']/'info';p.write_text('[General]\nName=Headset\nServices=audio;\n[LinkKey]\nKey='+'00'*16+'\nType=8\nPINLength=0\n')
  c.import_device('unused','test','overwrite');config=c.read_ini(p);self.assertEqual(config.get('LinkKey','Type'),'8');self.assertEqual(config.get('General','Services'),'audio;')
 def test_path_traversal_restore_rejected(self):
  with self.assertRaises(ValueError):c.restore('../../outside')

if __name__=='__main__':unittest.main()

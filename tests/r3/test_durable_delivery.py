import unittest,tempfile,json,hashlib
from pathlib import Path
from evidence_platform.protocol_r3.durable_delivery import commit_delivery
class DurableDeliveryTests(unittest.TestCase):
 def test_reject_truncated_after_signed_checkpoint(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);raw=b'{"hash":"seal"}\n';(p/'log').write_bytes(raw);r={'log_sha256':hashlib.sha256(raw).hexdigest(),'checkpoints':{'terminal':{'count':2,'hash':'terminal'}}}
   with self.assertRaisesRegex(ValueError,'TERMINAL_INCOMPLETE'):commit_delivery(p/'log',p/'report',r)
   self.assertFalse((p/'report').exists())
 def test_no_history_overwrite(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);raw=b'{"hash":"terminal"}\n';(p/'log').write_bytes(raw);r={'log_sha256':hashlib.sha256(raw).hexdigest(),'checkpoints':{'terminal':{'count':1,'hash':'terminal'}}};commit_delivery(p/'log',p/'report',r)
   with self.assertRaises(FileExistsError):commit_delivery(p/'log',p/'report',r)
if __name__=='__main__':unittest.main()

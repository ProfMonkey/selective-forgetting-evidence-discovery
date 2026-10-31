import unittest,tempfile,json,hashlib
from pathlib import Path
from evidence_platform.protocol_r3.durable_delivery import commit_delivery

def event_bytes(*,seq=1,previous='GENESIS',kind='event'):
 body={'seq':seq,'phase':'acquisition','kind':kind,'previous':previous}
 body['hash']=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
 return (json.dumps(body,sort_keys=True)+'\n').encode(),body

class DurableDeliveryTests(unittest.TestCase):
 def test_reject_truncated_after_signed_checkpoint(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);raw,event=event_bytes();(p/'log').write_bytes(raw);r={'log_sha256':hashlib.sha256(raw).hexdigest(),'checkpoints':{'terminal':{'count':2,'hash':'terminal'}}}
   with self.assertRaisesRegex(ValueError,'TERMINAL_INCOMPLETE'):commit_delivery(p/'log',p/'report',r)
   self.assertFalse((p/'report').exists())
 def test_no_history_overwrite(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);raw,event=event_bytes();(p/'log').write_bytes(raw)
   r={'log_sha256':hashlib.sha256(raw).hexdigest(),'checkpoints':{'terminal':{'count':1,'hash':event['hash']}}}
   commit_delivery(p/'log',p/'report',r)
   with self.assertRaises(FileExistsError):commit_delivery(p/'log',p/'report',r)

 def test_reject_broken_event_chain_even_when_terminal_matches(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);raw,event=event_bytes(previous='FORGED');(p/'log').write_bytes(raw)
   r={'log_sha256':hashlib.sha256(raw).hexdigest(),'checkpoints':{'terminal':{'count':1,'hash':event['hash']}}}
   with self.assertRaisesRegex(ValueError,'DELIVERY_EVENT_CHAIN'):commit_delivery(p/'log',p/'report',r)
   self.assertFalse((p/'report').exists())

 def test_reject_empty_log(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);raw=b'';(p/'log').write_bytes(raw)
   r={'log_sha256':hashlib.sha256(raw).hexdigest(),'checkpoints':{'terminal':{'count':0,'hash':'GENESIS'}}}
   with self.assertRaisesRegex(ValueError,'DELIVERY_EMPTY_LOG'):commit_delivery(p/'log',p/'report',r)
   self.assertFalse((p/'report').exists())


 def test_reject_semantically_equal_but_noncanonical_jsonl(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);raw,event=event_bytes()
   parsed=json.loads(raw)
   reordered=(json.dumps(dict(reversed(list(parsed.items()))))+'\\n').encode()
   self.assertEqual(len(reordered),len(raw))
   (p/'log').write_bytes(reordered)
   r={'log_sha256':hashlib.sha256(reordered).hexdigest(),'checkpoints':{'terminal':{'count':1,'hash':event['hash']}}}
   with self.assertRaisesRegex(ValueError,'DELIVERY_NONCANONICAL_LOG'):commit_delivery(p/'log',p/'report',r)
   self.assertFalse((p/'report').exists())

if __name__=='__main__':unittest.main()

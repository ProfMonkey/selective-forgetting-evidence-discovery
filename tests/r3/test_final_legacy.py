import unittest,json
from dataclasses import asdict
from evidence_platform.protocol_r3.core import Fact
from evidence_platform.protocol_r3.legacy_bridge import LegacyBridge
from evidence_platform.protocol_r3.baselines import PublicInput
class FakePort:
 def __init__(self,text):self.text=text;self.opened=[];self.events=[]
 def search(self,q,limit=20,offset=0):return [{'memory_id':'m','retrieval_score':1}] if offset==0 else []
 def open(self,mid):self.opened.append(mid);return self.text
 def trace(self,**event):self.events.append(event)
class LegacyBridgeTests(unittest.TestCase):
 def test_four_native_algorithms_run(self):
  text=json.dumps(asdict(Fact('a','link','b')))
  for name in ['direct','association','recursive','spindle']:
   p=FakePort(text);r=LegacyBridge(name).run(PublicInput('t','a reaches b',('a','b')),p,1)
   self.assertEqual(r['candidates'],['m']);self.assertEqual(len(p.opened),1)
 def test_no_silent_multifact_loss(self):
  p=FakePort('\n'.join(json.dumps(asdict(Fact('a','link',b))) for b in ['b','c']))
  with self.assertRaisesRegex(ValueError,'MULTIFACT'):LegacyBridge('association').run(PublicInput('t','a reaches b',('a','b')),p,1)
 def test_direct_can_retain_multifact(self):
  p=FakePort('\n'.join(json.dumps(asdict(Fact('a','link',b))) for b in ['b','c']))
  self.assertEqual(LegacyBridge('direct').run(PublicInput('t','a reaches b',('a','b')),p,1)['candidates'],['m'])

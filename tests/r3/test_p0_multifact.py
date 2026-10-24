import unittest,json
from dataclasses import asdict
from evidence_platform.protocol_r3.core import Fact
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.legacy_bridge import MultiFactBridge
class P:
 def __init__(self,records):self.records=records;self.opened=[];self.events=[]
 def search(self,q,limit=20,offset=0):return [{'memory_id':m} for m,t in self.records.items() if q=='A reaches B' or q in t][offset:offset+limit]
 def open(self,m):
  if m not in self.opened:self.opened.append(m)
  return self.records[m]
 def trace(self,**x):self.events.append(x)
class MultiFactRegressionTests(unittest.TestCase):
 def test_all_three_consume_every_fact_without_extra_charge(self):
  text='\n'.join(json.dumps(asdict(f)) for f in [Fact('A','link','X'),Fact('A','link','Y'),Fact('A','alias','Z')]);records={'m1':text,'m2':json.dumps(asdict(Fact('Y','link','B')))}
  for name in ['association','recursive','spindle']:
   p=P(records);r=MultiFactBridge(name).run(PublicInput('t','A reaches B',('A','B')),p,2)
   self.assertIn('m1',r['candidates']);self.assertTrue(set(r['candidates'])<={'m1','m2'});self.assertLessEqual(len(p.opened),2)
   self.assertTrue(any(e.get('fact_count')==3 for e in p.events))
 def test_relation_names_unchanged(self):
  p=P({'m':json.dumps(asdict(Fact('A','employment','B')))})
  MultiFactBridge('spindle').run(PublicInput('t','A reaches B',('A','B')),p,1)
  self.assertTrue(any('employment' in str(e) for e in p.events))
 def test_bad_content_not_silently_fabricated(self):
  with self.assertRaises((ValueError,TypeError)):
   MultiFactBridge('association').run(PublicInput('t','A reaches B',('A','B')),P({'m':'not a fact'}),1)

import unittest,json,tempfile
from pathlib import Path
from dataclasses import replace
from evidence_platform.protocol_r3.core import Fact,Rules
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.legacy_bridge import MultiFactBridge
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.oracle import minimal_routes
from test_followup_rules import gate_for
class IndependentEngineeringCases(unittest.TestCase):
 def test_new_overlapping_alias_conflict_cycle_and_budget_cases(self):
  A='fresh-person';B='fresh-org';P='fresh-alias';X='new-middle';Y='alternate-middle';q=Fact(A,'link',B);rules=Rules(frozenset({'link'}))
  fixtures=[[[Fact(A,'alias',P),Fact(P,'link',X)],[Fact(X,'link',B)]],[[Fact(A,'link',X),Fact(X,'link',Y)],[Fact(Y,'link',B),Fact(X,'link',B)]],[[Fact(A,'link',X),Fact(X,'link',A)],[Fact(X,'link',B),replace(q,polarity=-1)]],[[Fact(A,'link',X,end=50)],[Fact(X,'link',B,start=50)]]]
  for records in fixtures:
   recs={f'm{i}':fs for i,fs in enumerate(records)};core=[f for fs in records for f in fs]
   for name in ['association','recursive','spindle']:
    for K in [0,1,2,4]:
     g=gate_for(recs);ref={'split':'development','records':recs,'groups':{m:m for m in recs},'positive':{'routes':minimal_routes(core,[q],rules),'ids':set(recs),'complete':True},'negative':{'routes':frozenset(),'ids':set(),'complete':True}}
     with tempfile.TemporaryDirectory() as d:
      r=execute(g.db,PublicInput('fresh','fresh-person reaches fresh-org',(A,B)),[q],rules,MultiFactBridge(name),K,0,{'task_id':'fresh','run_id':'fresh','method':name,'config_hash':'cfg','protocol_hash':'p','data_hash':'d'},ref,str(Path(d)/'log.jsonl'))
      self.assertEqual(r['phase1_stop'],'COMPLETED');self.assertLessEqual(r['opened'],K);self.assertTrue(r['log_audit']['assembly_log_trusted']);self.assertTrue(all(v['supported'] for v in r['verdicts']))

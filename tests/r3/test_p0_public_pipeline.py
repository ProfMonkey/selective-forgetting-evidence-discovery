import unittest,tempfile,json,os
from unittest.mock import patch
from pathlib import Path
from dataclasses import asdict,replace
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.oracle import minimal_routes
from test_followup_rules import gate_for
class PublicRefutationPipelineTests(unittest.TestCase):
 def run_case(self,negative=True,bad_pin=False,interval=False,extra=False,registry=False,registry_root=None):
  a=Fact('A','r','B',start=5,end=7 if interval else 6);b=Fact('A','r','C',start=5,end=7 if interval else 6);na=replace(a,polarity=-1);facts=[a,b]+([na] if negative else []);rules=Rules();goals=[a,b]
  reg={'version':'public-refutations-1','rule_fingerprint':rules.fingerprint,'target_hash':digest([asdict(x) for x in goals]),'claims':[{'id':'negative-a','scope':'interval' if interval else 'point','goals':[asdict(na)]}]}
  if extra:reg['reference_routes']=['hidden-gold']
  g=gate_for({'m':[a,b]+([na] if negative else [])});ref={'split':'development','records':{'m':facts},'groups':{'m':'e'},'positive':{'routes':minimal_routes(facts,goals,rules),'ids':{'m'},'complete':True},'negative':{'routes':frozenset(),'ids':set(),'complete':True}}
  observed={}
  class Method:
   def run(self,p,port,K,seed):
    observed['public_registry']=p.refutations_json;observed['no_reference']=not hasattr(p,'reference') and not hasattr(port,'reference');port.search('A');port.open('m');return {'candidates':['m'],'stop':'done'}
  with tempfile.TemporaryDirectory() as d:
   root=Path(registry_root) if registry_root is not None else Path(d)
   registry_path=str(root/'nested'/'keys'/'registry.json') if registry else None
   out=execute(g.db,PublicInput('t','A reaches B and A reaches C',('A','B','C')),goals,rules,Method(),1,0,{'task_id':'t','run_id':'r','method':'public-test','config_hash':'config','protocol_hash':'protocol','data_hash':'data'},ref,str(Path(d)/'events.jsonl'),public_refutations=reg,trusted_refutation_hash='bad' if bad_pin else digest(reg),registry_path=registry_path)
   if registry:
    rp=Path(registry_path)
    observed['registry']=json.loads(rp.read_text())
    observed['registry_mode']=rp.stat().st_mode & 0o777
    observed['pending_files']=[x.name for x in rp.parent.iterdir() if x.name.endswith('.pending')]
   return out,observed
 def test_registered_refutation_scores_in_pipeline_and_public_only(self):
  out,seen=self.run_case();self.assertEqual(out['observed_support_state'],'CONFLICT');self.assertEqual(out['metrics']['negative']['SR_route_proof'],1.0);self.assertTrue(seen['no_reference']);self.assertIn('negative-a',seen['public_registry']);self.assertEqual(out['source_metrics']['negative']['SC_visible_proof'],1.0)
 def test_missing_conjunct_not_used_as_negation(self):
  out,_=self.run_case(negative=False);self.assertEqual(out['observed_support_state'],'SUPPORT_ONLY');self.assertIsNone(out['metrics']['negative']['SR_route_open'])
 def test_pin_mismatch_rejected_before_search(self):
  with self.assertRaisesRegex(ValueError,'PIN'):self.run_case(bad_pin=True)
 def test_interval_no_invented_semantics(self):
  out,seen=self.run_case(interval=True);self.assertEqual(out['status'],'INTERVAL_REFUTATION_POLICY_REQUIRED');self.assertEqual(seen,{})

 def test_no_reference_fields_in_public_registry(self):
  with self.assertRaisesRegex(ValueError,'PUBLIC_REGISTRY_FIELDS'):self.run_case(extra=True)

 def test_conjuncts_at_different_points_are_not_same_point_scope(self):
  from evidence_platform.protocol_r3.approved_operations import evaluate_refutations
  a=Fact('A','r','B',start=1,end=2);b=Fact('A','r','C',start=3,end=4)
  reg={'version':'public-refutations-1','target_hash':digest([asdict(a),asdict(b)]),'claims':[{'id':'na','scope':'point','goals':[asdict(replace(a,polarity=-1))]}]}
  with self.assertRaisesRegex(ValueError,'SAME_POINT'):evaluate_refutations(reg,[a,b],[],Rules(),trusted_hash=digest(reg))


 def test_runner_registry_is_atomically_published_and_private(self):
  out,seen=self.run_case(registry=True)
  self.assertEqual(seen['registry']['public_key'],out['runner_public_key'])
  self.assertEqual(seen['registry_mode'],0o600)
  self.assertEqual(seen['pending_files'],[])

 def test_runner_registry_sync_failure_leaves_no_published_partial_file(self):
  with tempfile.TemporaryDirectory() as d:
   with patch('os.fsync',side_effect=OSError('injected registry sync failure')):
    with self.assertRaisesRegex(OSError,'injected registry sync failure'):
     self.run_case(registry=True,registry_root=d)
   registry=Path(d)/'nested'/'keys'/'registry.json'
   self.assertFalse(registry.exists())
   self.assertEqual([x.name for x in registry.parent.iterdir() if x.name.endswith('.pending')],[])


 def test_runner_registry_final_directory_sync_failure_rolls_back_publication(self):
  with tempfile.TemporaryDirectory() as d:
   calls=[]
   def fail_after_publish(fd):
    calls.append(fd)
    if len(calls)==4:
     raise OSError('injected final directory sync failure')
   with patch('os.fsync',side_effect=fail_after_publish):
    with self.assertRaisesRegex(OSError,'injected final directory sync failure'):
     self.run_case(registry=True,registry_root=d)
   registry=Path(d)/'nested'/'keys'/'registry.json'
   self.assertFalse(registry.exists())
   self.assertEqual([x.name for x in registry.parent.iterdir() if x.name.endswith('.pending')],[])
   self.assertEqual(len(calls),5)

import unittest
from dataclasses import asdict,replace
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.approved_operations import evaluate_refutations

class IntervalCounterexampleTests(unittest.TestCase):
 def test_explicit_universal_inside_local_counterexample(self):
  p=Fact('A','r','B',start=10,end=20);rules=Rules()
  reg={'version':'public-refutations-2-universal','target_hash':digest([asdict(p)]),'rule_fingerprint':rules.fingerprint,
       'target_semantics':[{'quantifier':'forall','time_domain':'utc-second','bounds':'[)'}],
       'claims':[{'id':'not-forall','scope':'universal_interval_counterexample','target_index':0}]}
  out=evaluate_refutations(reg,[p],[replace(p,polarity=-1,start=15,end=16)],rules,trusted_hash=digest(reg))
  self.assertTrue(out['negative_supported']);self.assertFalse(out['positive_supported'])
 def fixture(self,**change):
  p=Fact('A','r','B',start=10,end=20);r=Rules();reg={'version':'public-refutations-2-universal','target_hash':digest([asdict(p)]),'rule_fingerprint':r.fingerprint,'target_semantics':[{'quantifier':'forall','time_domain':'utc-second','bounds':'[)'}],'claims':[{'id':'counter','scope':'universal_interval_counterexample','target_index':0}]};reg.update(change);return p,r,reg
 def test_boundary_inside_left_outside_right(self):
  p,r,reg=self.fixture()
  for start,expected in [(9,False),(10,True),(19,True),(20,False),(21,False)]:
   with self.subTest(start=start):self.assertEqual(evaluate_refutations(reg,[p],[replace(p,polarity=-1,start=start,end=start+1)],r,trusted_hash=digest(reg))['negative_supported'],expected)
 def test_missing_unknown_wrong_predicate_context_direction(self):
  p,r,reg=self.fixture();n=replace(p,polarity=-1,start=15,end=16)
  for facts in [[],[p],[replace(n,time_kind='unknown')],[replace(n,subject='X')],[replace(n,object='X')],[replace(n,relation='other')],[replace(n,context='other')],[replace(n,subject='B',object='A')]]:
   with self.subTest(facts=facts):self.assertFalse(evaluate_refutations(reg,[p],facts,r,trusted_hash=digest(reg))['negative_supported'])
 def test_nonuniversal_and_wrong_precision_rejected(self):
  p,r,reg=self.fixture()
  for q in ['exists','average','total','trend','unknown',None]:
   x={**reg,'target_semantics':[{'quantifier':q,'time_domain':'utc-second','bounds':'[)'}]}
   with self.subTest(q=q),self.assertRaisesRegex(ValueError,'SEMANTICS'):evaluate_refutations(x,[p],[],r,trusted_hash=digest(x))
  x={**reg,'target_semantics':[{'quantifier':'forall','time_domain':'utc-microsecond','bounds':'[)'}]}
  with self.assertRaisesRegex(ValueError,'SEMANTICS'):evaluate_refutations(x,[p],[],r,trusted_hash=digest(x))
 def test_registry_pin_version_rules_target_and_gold_fields(self):
  p,r,reg=self.fixture()
  for x,pin in [(reg,'bad'),({**reg,'version':'bogus'},None),({**reg,'target_hash':'wrong'},None),({**reg,'rule_fingerprint':'wrong'},None),({**reg,'gold_routes':[]},None)]:
   with self.subTest(x=x),self.assertRaises(ValueError):evaluate_refutations(x,[p],[],r,trusted_hash=pin or digest(x))
 def test_alias_requires_premise_and_authorization(self):
  p,r,reg=self.fixture();alias=Fact('X','alias','A',start=10,end=20);n=replace(p,subject='X',polarity=-1,start=15,end=16)
  self.assertFalse(evaluate_refutations(reg,[p],[n],r,trusted_hash=digest(reg))['negative_supported'])
  self.assertTrue(evaluate_refutations(reg,[p],[n,alias],r,trusted_hash=digest(reg))['negative_supported'])
  r=Rules(alias=False);reg['rule_fingerprint']=r.fingerprint
  self.assertFalse(evaluate_refutations(reg,[p],[n,alias],r,trusted_hash=digest(reg))['negative_supported'])
 def test_unlicensed_link_and_inverse_are_not_negation(self):
  p=Fact('A','link','B',start=10,end=20);r=Rules();_,_,reg=self.fixture();reg['target_hash']=digest([asdict(p)])
  for fs in [[Fact('A','link','X'),Fact('X','link','B')],[Fact('B','inverse_link','A',polarity=-1)]]:
   self.assertFalse(evaluate_refutations(reg,[p],fs,r,trusted_hash=digest(reg))['negative_supported'])
 def pipeline(self,facts,open_ids=None,complete=True,reg_change=None,fault=None):
  import tempfile
  from pathlib import Path
  from test_followup_rules import gate_for
  from evidence_platform.protocol_r3.oracle import minimal_routes
  from evidence_platform.protocol_r3.pipeline import execute
  from evidence_platform.protocol_r3.baselines import PublicInput
  p,r,reg=self.fixture();reg.update(reg_change or {});records={str(i):[f] for i,f in enumerate(facts)};g=gate_for(records);seen={}
  class Method:
   def run(self,public,port,K,seed):
    seen['no_gold']=not hasattr(public,'reference') and not hasattr(port,'reference') and 'gold' not in public.refutations_json
    ids=list(records) if open_ids is None else open_ids
    port.search('A')
    for mid in ids:port.open(mid)
    return {'candidates':ids,'stop':'done'}
  ref={'split':'development','records':records,'groups':{m:m for m in records},'positive':{'routes':minimal_routes(facts,[p],r),'ids':set(records),'complete':complete},'negative':{'complete':complete}}
  with tempfile.TemporaryDirectory() as d:
   out=execute(g.db,PublicInput('t','A r B',('A','B')),[p],r,Method(),8,0,dict(task_id='t',run_id='r',method='test',config_hash='c',protocol_hash='p',data_hash='d'),ref,str(Path(d)/'log'),fault=fault,public_refutations=reg,trusted_refutation_hash=digest(reg))
   return out,seen
 def test_real_pipeline_refute_conflict_and_no_positive_reward(self):
  p,r,reg=self.fixture();n=replace(p,polarity=-1,start=15,end=16)
  out,seen=self.pipeline([n]);self.assertEqual(out['observed_support_state'],'REFUTE_ONLY');self.assertTrue(seen['no_gold']);self.assertEqual(out['metrics']['negative']['SR_route_proof'],1);self.assertIsNone(out['metrics']['positive']['SR_route_proof']);self.assertFalse(out['counterexample_verdicts'][0]['negative_everywhere'])
  out,_=self.pipeline([p,n]);self.assertEqual(out['observed_support_state'],'CONFLICT');self.assertEqual(out['metrics']['positive']['SR_route_proof'],1)
 def test_no_exposure_no_credit_and_incomplete_truth_NA(self):
  p,r,reg=self.fixture();n=replace(p,polarity=-1,start=15,end=16)
  out,_=self.pipeline([n],open_ids=[]);self.assertEqual(out['observed_support_state'],'NEITHER');self.assertEqual(out['metrics']['negative']['SR_route_proof'],0)
  out,_=self.pipeline([n],complete=False);self.assertIsNone(out['metrics']['negative']['SR_route_proof'])
 def test_positive_only_no_refutation(self):
  p,r,reg=self.fixture();out,_=self.pipeline([p]);self.assertEqual(out['observed_support_state'],'SUPPORT_ONLY');self.assertIsNone(out['metrics']['negative']['SR_route_proof'])
 def test_actual_submission_and_receipt_are_required(self):
  from test_followup_rules import gate_for
  from evidence_platform.protocol_r3.core import assemble
  from evidence_platform.protocol_r3.receipts import bind_receipts
  from evidence_platform.protocol_r3.interval_refutations import verify_counterexample
  p,r,reg=self.fixture();n=replace(p,polarity=-1,start=15,end=16);g=gate_for({'m':[n]});g.open('m');g.seal(['m']);proof=assemble([n],g.candidate_facts(),g.source_map(),r)[0][0];receipt=bind_receipts(proof,g)
  with self.assertRaisesRegex(ValueError,'UNSUBMITTED'):verify_counterexample(proof,receipt,g,reg,[p],r,trusted_hash=digest(reg),record_truth={'m':[n]})
  g.submit([proof]);self.assertTrue(verify_counterexample(proof,receipt,g,reg,[p],r,trusted_hash=digest(reg),record_truth={'m':[n]})['universal_refuted'])
  with self.assertRaisesRegex(ValueError,'RECEIPT'):verify_counterexample(proof,{},g,reg,[p],r,trusted_hash=digest(reg),record_truth={'m':[n]})
 def test_unbounded_target_explicitly_blocked(self):
  p,r,reg=self.fixture();p=replace(p,start=None);reg['target_hash']=digest([asdict(p)])
  with self.assertRaisesRegex(ValueError,'BLOCKED_UNBOUNDED'):evaluate_refutations(reg,[p],[],r,trusted_hash=digest(reg))
 def test_submitted_wrong_target_and_unexposed_proof_rejected(self):
  from test_followup_rules import gate_for
  from evidence_platform.protocol_r3.core import assemble
  from evidence_platform.protocol_r3.receipts import bind_receipts
  from evidence_platform.protocol_r3.interval_refutations import verify_counterexample
  p,r,reg=self.fixture();n=replace(p,polarity=-1,start=15,end=16);g=gate_for({'m':[n]});g.open('m');g.seal(['m']);proof=assemble([n],g.candidate_facts(),g.source_map(),r)[0][0];rc=bind_receipts(proof,g);g.submit([proof])
  original=proof.goals
  for wrong in [replace(n,context='other'),replace(n,subject='X'),replace(n,object='X'),replace(n,relation='other'),replace(n,start=20,end=21)]:
   proof.goals=(wrong,)
   with self.subTest(wrong=wrong),self.assertRaisesRegex(ValueError,'TARGET_MISMATCH'):verify_counterexample(proof,rc,g,reg,[p],r,trusted_hash=digest(reg),record_truth={'m':[n]})
  proof.goals=original;g.candidates=set();result=verify_counterexample(proof,rc,g,reg,[p],r,trusted_hash=digest(reg),record_truth={'m':[n]});self.assertFalse(result['universal_refuted']);self.assertEqual(result['verdict']['reason'],'UNEXPOSED_PREMISE')
 def test_invalid_derivation_rule_pin_and_damaged_log(self):
  from test_followup_rules import gate_for
  from evidence_platform.protocol_r3.core import assemble,Step
  from evidence_platform.protocol_r3.receipts import bind_receipts
  from evidence_platform.protocol_r3.interval_refutations import verify_counterexample
  p,r,reg=self.fixture();n=replace(p,polarity=-1,start=15,end=16);g=gate_for({'m':[n]});g.open('m');g.seal(['m']);proof=assemble([n],g.candidate_facts(),g.source_map(),r)[0][0];proof.roots=(Step(n,'FORGED',proof.roots),);rc=bind_receipts(proof,g);g.submit([proof]);v=verify_counterexample(proof,rc,g,reg,[p],r,trusted_hash=digest(reg),record_truth={'m':[n]});self.assertFalse(v['universal_refuted'])
  g.events[-1]['kind']='tampered'
  with self.assertRaisesRegex(ValueError,'UNVERIFIABLE'):verify_counterexample(proof,rc,g,reg,[p],r,trusted_hash=digest(reg),record_truth={'m':[n]})
 def test_incomplete_truth_is_not_negative_everywhere(self):
  p,r,reg=self.fixture();out,_=self.pipeline([replace(p,polarity=-1,start=15,end=16)],complete=False)
  self.assertEqual(out['observed_support_state'],'REFUTE_ONLY') # a valid explicit witness exists even when reference enumeration is incomplete
  self.assertIsNone(out['metrics']['negative']['ER_fact_proof']);self.assertFalse(out['counterexample_verdicts'][0]['negative_everywhere'])
 def test_nonuniversal_is_rejected_before_method(self):
  p,r,reg=self.fixture()
  out,seen=self.pipeline([p],reg_change={'target_semantics':[{'quantifier':'exists','time_domain':'utc-second','bounds':'[)'}]});self.assertTrue(out['status'].startswith('BLOCKED_'));self.assertIsNone(out['metrics']);self.assertEqual(seen,{})

 def test_empty_incomplete_reference_not_called_complete(self):
  p,r,reg=self.fixture();out,_=self.pipeline([p],complete=False)
  self.assertEqual(out['metrics']['negative']['status'],'INCOMPLETE_REFERENCE')
  self.assertIsNone(out['metrics']['negative']['SR_route_proof'])
 def test_corrupt_terminal_log_no_trusted_refutation_but_sealed_search_retained(self):
  from evidence_platform.protocol_r3.claims import judged_state
  p,r,reg=self.fixture();out,_=self.pipeline([replace(p,polarity=-1,start=15,end=16)],fault='phase2_log_corruption')
  self.assertFalse(out['refutation_decision_trusted']);self.assertEqual(out['observed_support_state'],judged_state(None,None))
  self.assertIsNone(out['metrics']['negative']['SR_route_proof']);self.assertEqual(out['metrics']['negative']['SR_route_open'],1)

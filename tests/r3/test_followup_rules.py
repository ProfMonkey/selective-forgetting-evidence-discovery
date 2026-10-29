import unittest,sqlite3,json,tempfile,copy
from pathlib import Path
from dataclasses import asdict,replace
from evidence_platform.protocol_r3.core import Fact,Rules,assemble,digest
from evidence_platform.protocol_r3.claims import judged_state,check_interpretation,diagnose_interpretations
from evidence_platform.protocol_r3.summary_receipts import SummaryRegistry,SummaryUnjudged
from evidence_platform.protocol_r3.receipts import bind_receipts,verify_submission
from test_contracts import gate_for

class RemainingClaimsTests(unittest.TestCase):
 def setUp(self):self.p=Fact('A','r','B');self.q=Fact('B','r','C');self.r=Rules()
 def test_R12_unproved_conjunct_is_not_refutation(self):
  from evidence_platform.protocol_r3.oracle import entails
  self.assertFalse(entails([self.p],[self.p,self.q],self.r));self.assertEqual(judged_state(False,None),'POSITIVE_NOT_ESTABLISHED_NEGATIVE_UNJUDGED')
  self.assertEqual(judged_state(False,False),'NEITHER')
 def test_R12_explicit_negative_and_conflict(self):
  from evidence_platform.protocol_r3.oracle import entails
  facts=[self.p,self.q,replace(self.p,polarity=-1)]
  self.assertTrue(entails(facts,[self.p,self.q],self.r));self.assertTrue(entails(facts,[replace(self.p,polarity=-1)],self.r))
  self.assertEqual(judged_state(True,True),'CONFLICT');self.assertEqual(judged_state(False,True),'REFUTE_ONLY')
  # This verifies supplied claim, not an approved rule mapping not-p to not-(p and q).
 def test_R13_per_interpretation_no_best_of(self):
  m={'version':'public-interpretations-1','parser_version':'manual-fixture-1','adjudication_reason':'explicit development fixture','alternatives':[{'id':'p','goals':[asdict(self.p)]},{'id':'q','goals':[asdict(self.q)]}]}
  d=diagnose_interpretations(m,[self.p],self.r,trusted_manifest_hash=digest(m));self.assertEqual(d['overall_state'],'AMBIGUOUS');self.assertIsNone(d['formal_metrics'])
  self.assertTrue(d['interpretations'][0]['positive_supported']);self.assertFalse(d['interpretations'][1]['positive_supported'])
  self.assertEqual(check_interpretation(m,[self.p])['status'],'AMBIGUOUS')
  with self.assertRaises(ValueError):diagnose_interpretations(m,[self.p],self.r,trusted_manifest_hash='forged')
 def test_R13_manifest_rejects_unrecognized_fields_and_malformed_alternatives(self):
  base={'version':'public-interpretations-1','parser_version':'p1','adjudication_reason':'fixed before search','alternatives':[{'id':'p','goals':[asdict(self.p)]}]}
  for bad in [
   {**base,'SR_route_proof':1},
   {**base,'alternatives':[{'id':'p','goals':[asdict(self.p)],'gold_routes':[]}]},
   {**base,'alternatives':[{'id':'p','goals':[asdict(self.p)]},{'id':'p','goals':[asdict(self.q)]}]},
   {**base,'alternatives':[{'id':'p','goals':[asdict(self.p)],'negative_definition_id':'not-p'}]},
   {**base,'status':'MAGIC'}
  ]:
   with self.subTest(bad=bad),self.assertRaises(ValueError):check_interpretation(bad,[self.p])
 def test_R13_unknown_manifest_is_still_schema_checked(self):
  bad={'version':'public-interpretations-1','parser_version':'p1','adjudication_reason':'unresolved','status':'UNKNOWN','alternatives':[{'id':'p','goals':[asdict(self.p)],'gold_routes':[]}]}
  with self.assertRaisesRegex(ValueError,'ALTERNATIVE_SCHEMA'):check_interpretation(bad,[])
  good={'version':'public-interpretations-1','parser_version':'p1','adjudication_reason':'unresolved','status':'UNKNOWN'}
  self.assertEqual(check_interpretation(good,[])['status'],'UNKNOWN')
 def test_R13_status_cannot_contradict_selection_or_alternative_count(self):
  base={'version':'public-interpretations-1','parser_version':'p1','adjudication_reason':'fixed before search','alternatives':[{'id':'p','goals':[asdict(self.p)]}]}
  for bad in [
   {**base,'status':'UNKNOWN','public_selected_id':'p'},
   {**base,'status':'AMBIGUOUS','public_selected_id':'p'},
   {**base,'status':'AMBIGUOUS'},
   {**base,'status':'AMBIGUOUS','alternatives':[{'id':'p','goals':[asdict(self.p)]},{'id':'q','goals':[asdict(self.q)]}],'public_selected_id':'q'}
  ]:
   with self.subTest(bad=bad),self.assertRaises(ValueError):check_interpretation(bad,[self.p])
  valid={**base,'status':'AMBIGUOUS','alternatives':[{'id':'p','goals':[asdict(self.p)]},{'id':'q','goals':[asdict(self.q)]}]}
  self.assertEqual(check_interpretation(valid,[self.p])['status'],'AMBIGUOUS')
 def test_R13_public_selection_fixed_and_unknown(self):
  m={'version':'public-interpretations-1','parser_version':'manual-fixture-1','adjudication_reason':'explicit development fixture','alternatives':[{'id':'p','goals':[asdict(self.p)]},{'id':'q','goals':[asdict(self.q)]}],'public_selected_id':'q'}
  self.assertEqual(check_interpretation(m,[self.q])['selected_id'],'q')
  with self.assertRaises(ValueError):check_interpretation(m,[self.p])
  self.assertEqual(check_interpretation({'version':'public-interpretations-1','parser_version':'manual-fixture-1','adjudication_reason':'explicit development fixture','status':'UNKNOWN'},[])['status'],'UNKNOWN')
  self.assertNotEqual(judged_state(None,None),judged_state(False,False))
 def test_pipeline_does_not_merge_ambiguity_unknown_negative(self):
  from evidence_platform.protocol_r3.pipeline import execute
  from evidence_platform.protocol_r3.baselines import METHODS,PublicInput
  g=gate_for({'m':[self.p]});identity=dict(run_id='r',task_id='t',method='bm25',config_hash='c',protocol_hash='p',data_hash='d')
  ref={'split':'development','records':{'m':[self.p]},'groups':{'m':'g'},'positive':{'routes':frozenset({frozenset({self.p.key})}),'ids':{'m'},'complete':True},'negative':{'routes':frozenset(),'ids':set(),'complete':True},'negative_goals':None}
  for status,alts,expected in [('UNKNOWN',[], 'BLOCKED_UNKNOWN_TARGET'),('AMBIGUOUS',[{'id':'p','goals':[asdict(self.p)]},{'id':'q','goals':[asdict(self.q)]}],'BLOCKED_AMBIGUOUS_TARGET')]:
   with tempfile.TemporaryDirectory() as d:
    out=execute(g.db,PublicInput('t','A',('A','B')),[self.p],self.r,METHODS['bm25'](),4,1,identity,ref,str(Path(d)/'events'),public_interpretations={'version':'public-interpretations-1','parser_version':'manual-fixture-1','adjudication_reason':'explicit development fixture','status':status,'alternatives':alts})
    self.assertEqual(out['status'],expected);self.assertIsNone(out['metrics'])
  with tempfile.TemporaryDirectory() as d:
   out=execute(g.db,PublicInput('t','A',('A','B')),[self.p],self.r,METHODS['bm25'](),4,1,identity,ref,str(Path(d)/'events'))
   self.assertEqual(out['observed_support_state'],'POSITIVE_SUPPORTED_NEGATIVE_UNJUDGED')

class SummaryChainTests(unittest.TestCase):
 def fixture(self,*,negative=False):
  from evidence_platform.protocol_r3.access import encode
  a=Fact('A','r','B',polarity=-1 if negative else 1);other=Fact('X','z','Y');texts={'m1':encode([a,other]),'m2':encode([a])};g=gate_for({'m1':[a,other],'m2':[a]})
  g.db.execute('CREATE TABLE offline_summaries(summary_id TEXT,content TEXT,origins TEXT)');g.db.execute('INSERT INTO offline_summaries VALUES(?,?,?)',('s',encode([a]),json.dumps({a.key:['m1','m2']})))
  g.expose_offline_summary('s',tier='S');g.seal(['m1','m2']);p=assemble([a],g.candidate_facts(),g.source_map(),Rules())[0][0]
  certs={}
  for mid,text in texts.items():
   line=text.splitlines(keepends=True)[0];key=digest(['s',a.key,mid]);certs[key]={'version':'summary-quote-1','data_hash':'fixture-v1','summary_id':'s','fact_key':a.key,'source_id':mid,'source_hash':digest(text),'start':0,'end':len(line),'span_hash':digest(line),'semantic_kind':'exact_structured_quote'}
  reg=SummaryRegistry(certs,trusted_hashes={k:digest(v) for k,v in certs.items()},source_reader=lambda mid:texts[mid],data_hash='fixture-v1')
  return a,g,p,texts,certs,reg
 def test_R16_summary_exact_quote_with_multiple_origins(self):
  a,g,p,texts,cs,reg=self.fixture();rc=bind_receipts(p,g,summary_registry=reg);g.submit([p]);v=verify_submission(p,rc,g,[a],Rules(),{m:[Fact(**json.loads(line)) for line in t.splitlines()] for m,t in texts.items()},summary_registry=reg)
  self.assertTrue(v.supported);self.assertTrue(v.minimal_fact);self.assertEqual(rc['premises'][a.key]['kind'],'summary_quote')
  self.assertEqual(g.opened,{'m1','m2'})
 def test_R16_missing_or_self_approved_certificate(self):
  a,g,p,texts,cs,reg=self.fixture()
  with self.assertRaises(ValueError):bind_receipts(p,g)
  fake=SummaryRegistry(cs,trusted_hashes={},source_reader=lambda mid:texts[mid],data_hash='fixture-v1')
  with self.assertRaisesRegex(ValueError,'UNTRUSTED'):bind_receipts(p,g,summary_registry=fake)
 def test_R16_partial_summary_does_not_certify_unseen_fact(self):
  a,g,p,texts,cs,reg=self.fixture();other=Fact('X','z','Y');ev=g.events[0]
  with self.assertRaisesRegex(ValueError,'NOT_DECLARED'):reg.receipt(other,'m1',ev)
 def test_R16_origin_changed_span_or_conflicting_polarity(self):
  a,g,p,texts,cs,reg=self.fixture();mid=p.source_for_fact[a.key];key=digest(['s',a.key,mid]);bad=copy.deepcopy(cs);bad[key]['start']=1
  altered=SummaryRegistry(bad,trusted_hashes={k:digest(v) for k,v in bad.items()},source_reader=lambda mid:texts[mid],data_hash='fixture-v1')
  with self.assertRaises(ValueError):bind_receipts(p,g,summary_registry=altered)
  changed=dict(texts);changed[mid]=changed[mid].replace('"polarity":1','"polarity":-1')
  reg2=SummaryRegistry(cs,trusted_hashes={k:digest(v) for k,v in cs.items()},source_reader=lambda m:changed[m],data_hash='fixture-v1')
  with self.assertRaisesRegex(ValueError,'SOURCE_HASH'):bind_receipts(p,g,summary_registry=reg2)
 def test_R16_negative_quote_not_positive_entailment(self):
  a,g,p,texts,cs,reg=self.fixture(negative=True);rc=bind_receipts(p,g,summary_registry=reg)
  self.assertTrue(verify_submission(p,rc,g,[a],Rules(),summary_registry=reg).supported)
  with self.assertRaises(ValueError):verify_submission(p,rc,g,[replace(a,polarity=1)],Rules(),summary_registry=reg)
 def test_R16_general_semantic_derivation_unjudged(self):
  a,g,p,texts,cs,reg=self.fixture();bad=copy.deepcopy(cs)
  for c in bad.values():c['semantic_kind']='free_text_entailment'
  other=SummaryRegistry(bad,trusted_hashes={k:digest(v) for k,v in bad.items()},source_reader=lambda mid:texts[mid],data_hash='fixture-v1')
  with self.assertRaises(SummaryUnjudged):bind_receipts(p,g,summary_registry=other)

class InterpretationMetadataTests(unittest.TestCase):
 def test_parse_version_and_reason_required(self):
  with self.assertRaisesRegex(ValueError,'PROVENANCE'):check_interpretation({'version':'public-interpretations-1','status':'UNKNOWN'},[])
  m={'version':'public-interpretations-1','parser_version':'p1','adjudication_reason':'unresolved target','status':'UNKNOWN'}
  self.assertEqual(diagnose_interpretations(m,[],Rules(),trusted_manifest_hash=digest(m))['overall_state'],'UNJUDGED_TARGET')

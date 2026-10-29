import unittest
class AIReviewPolicyTests(unittest.TestCase):
 def test_human_requirement_removed_but_quality_not_waived(self):
  from evidence_platform.protocol_r3.ai_review import assess_review_readiness
  r=assess_review_readiness({'policy_active':True,'evidence_complete':True,'quality_validated':False,'model_locked':False,'license_checked':True,'heldout_isolated':True})
  self.assertEqual(r['human_requirement'],'REMOVED');self.assertEqual(r['status'],'BLOCKED');self.assertNotIn('HUMAN',','.join(r['reasons']))
 def fixture(self,*,text='Alice is a member of Team.',decision='SUPPORTED',mode='controlled_sentence_v1',scope='development',typ='DETERMINISTIC_VERIFICATION'):
  from evidence_platform.protocol_r3.core import Fact,digest
  from evidence_platform.protocol_r3.ai_review import AIReviewRegistry,VERSION
  from dataclasses import asdict
  f=Fact('Alice','member_of','Team',context='controlled-english-v1',time_kind='timeless');model={'interface':'DEVELOPMENT_FIXTURE_NOT_REAL_MODEL_CALL','model_id':'fixture-only','deployment_revision':None,'settings':{}}
  policy={'version':VERSION,'human_requirement':'REMOVED','allowed_prompt_hashes':[digest('fixed-review-prompt')],'allowed_model_hashes':[],'validated_modes':['structured_fact','controlled_sentence_v1']}
  inp={'source_id':'m','source_version':'source-v1','source_hash':digest(text),'spans':[{'start':0,'end':len(text),'quote':text,'hash':digest(text)}],'target':{'fact':asdict(f)},'normalized_facts':[asdict(f)],'context':f.context,'tense':'atemporal','quantifier':'not-inferred','polarity':f.polarity,'alternatives':[],'summary_content_hash':None,'language_mode':mode}
  cert={'version':VERSION,'policy_hash':digest(policy),'input':inp,'input_hash':digest(inp),'review_provenance_type':typ,'model':model,'prompt_hash':digest('fixed-review-prompt'),'output':{'decision':decision,'reason':'fixture decision, no actual AI call','fact_decisions':[{'fact_key':f.key,'status':decision,'reason':'declared fixture'}]},'scope':scope,'license_status':'CLEARED_FOR_SCOPE','created_at':'2026-10-23T00:00:00Z','review_history':[{'attempt':1,'scope':'synthetic fixture'}]}
  registry=lambda c=cert:AIReviewRegistry(policy,policy_hash=digest(policy),certificates={'c':c},trusted_hashes={'c':digest(c)},source_reader=lambda source,version:text if (source,version)==('m','source-v1') else None)
  return f,policy,cert,registry
 def test_no_humans_can_pass_review_subgate_with_all_actual_evidence(self):
  from evidence_platform.protocol_r3.ai_review import assess_review_readiness
  e={k:True for k in ['policy_active','evidence_complete','quality_validated','model_locked','license_checked','heldout_isolated']};e['human_initial_reviews']=0
  self.assertEqual(assess_review_readiness(e)['status'],'PASS')
 def test_valid_controlled_certificate_and_unknown_model_not_formal(self):
  f,p,c,reg=self.fixture();v=reg().check('c',expected_fact=f);self.assertTrue(v['semantic_verified']);self.assertFalse(v['formal_eligible']);self.assertFalse(v['real_annotation_evidence'])
  f,p,c,reg=self.fixture(typ='AI_RECHECK',scope='formal_candidate');v=reg().check('c',expected_fact=f,scope='formal_candidate');self.assertFalse(v['model_locked']);self.assertFalse(v['formal_eligible'])
 def test_forged_pin_missing_fields_and_source(self):
  from evidence_platform.protocol_r3.core import digest
  from evidence_platform.protocol_r3.ai_review import AIReviewRegistry
  f,p,c,reg=self.fixture();r=reg();r.certs['c']['output']['reason']='tampered'
  with self.assertRaisesRegex(ValueError,'PIN'):r.check('c')
  del c['created_at']
  with self.assertRaisesRegex(ValueError,'SCHEMA'):reg().check('c')
 def test_wrong_source_span_and_wrong_summary_hash(self):
  from evidence_platform.protocol_r3.core import digest
  f,p,c,reg=self.fixture();c['input']['source_id']='other';c['input_hash']=digest(c['input'])
  with self.assertRaisesRegex(ValueError,'SOURCE'):reg().check('c')
  f,p,c,reg=self.fixture();c['input']['spans'][0]['quote']='wrong';c['input_hash']=digest(c['input'])
  with self.assertRaisesRegex(ValueError,'SPAN'):reg().check('c')
  f,p,c,reg=self.fixture()
  with self.assertRaisesRegex(ValueError,'SUMMARY'):reg().check('c',summary_content_hash='other')
 def test_reverse_polarity_entity_context_not_verified(self):
  for text in ['Team is a member of Alice.','Alice is not a member of Team.','Bob is a member of Team.','Alice is a member of Other.']:
   with self.subTest(text=text):
    f,p,c,reg=self.fixture(text=text);self.assertFalse(reg().check('c',expected_fact=f)['semantic_verified'])
 def test_unjudged_conflict_and_ambiguous_not_upgraded(self):
  for d in ['UNJUDGED','UNSUPPORTED','CONFLICT','AMBIGUOUS']:
   with self.subTest(d=d):
    f,p,c,reg=self.fixture(decision=d);self.assertFalse(reg().check('c')['semantic_verified'])
 def test_natural_text_hash_does_not_prove_semantics(self):
  f,p,c,reg=self.fixture(text='John Lennon wrote Walls and Bridges.',mode='unrestricted_text',typ='AI_SINGLE_REVIEW');v=reg().check('c');self.assertFalse(v['semantic_verified']);self.assertFalse(v['formal_eligible'])
 def test_forbidden_method_scores_and_test_labels_rejected(self):
  from evidence_platform.protocol_r3.core import digest
  for field in ['method_name','SR_route','gold_routes','expected_winner','heldout_label']:
   f,p,c,reg=self.fixture();c['input'][field]='secret';c['input_hash']=digest(c['input'])
   with self.subTest(field=field),self.assertRaisesRegex(ValueError,'FORBIDDEN'):reg().check('c')
 def test_scope_pin_and_target(self):
  f,p,c,reg=self.fixture()
  with self.assertRaisesRegex(ValueError,'SCOPE'):reg().check('c',scope='formal_candidate')
  with self.assertRaisesRegex(ValueError,'TARGET'):reg().check('c',target_hash='wrong')
 def test_AI_summary_chain_actual_exposure_submission_and_score(self):
  from dataclasses import asdict
  import json
  from test_followup_rules import gate_for
  from evidence_platform.protocol_r3.access import encode
  from evidence_platform.protocol_r3.core import digest,Rules,assemble
  from evidence_platform.protocol_r3.summary_receipts import SummaryRegistry
  from evidence_platform.protocol_r3.receipts import bind_receipts,verify_submission
  from evidence_platform.protocol_r3.evaluation import coverage
  f,p,c,reg=self.fixture();summary=encode([f]);c['input']['summary_content_hash']=digest(summary);c['input_hash']=digest(c['input']);ai=reg();source=c['input']['spans'][0]['quote'];g=gate_for({'m':[f]});g.db.execute('CREATE TABLE offline_summaries(summary_id TEXT,content TEXT,origins TEXT)');g.db.execute('INSERT INTO offline_summaries VALUES(?,?,?)',('s',summary,json.dumps({f.key:['m']})))
  r=Rules(timeless_relations=frozenset({f.relation}));g.expose_offline_summary('s',tier='S');self.assertEqual(g.opened,{'m'});g.seal(['m']);proof=assemble([f],g.candidate_facts(),g.source_map(),r)[0][0]
  key=digest(['s',f.key,'m']);cert={'version':'summary-quote-1','data_hash':'d','summary_id':'s','fact_key':f.key,'source_id':'m','source_hash':digest(source),'start':0,'end':len(source),'span_hash':digest(source),'semantic_kind':'ai_reviewed_entailment_v1','ai_review_key':'c'}
  sr=SummaryRegistry({key:cert},trusted_hashes={key:digest(cert)},source_reader=lambda mid:source,data_hash='d',ai_review_registry=ai);rc=bind_receipts(proof,g,summary_registry=sr);g.submit([proof]);v=verify_submission(proof,rc,g,[f],r,{'m':[f]},summary_registry=sr);self.assertTrue(v.supported);self.assertTrue(v.minimal_fact);self.assertEqual(rc['premises'][f.key]['review_provenance_type'],'DETERMINISTIC_VERIFICATION');self.assertFalse(rc['premises'][f.key]['formal_eligible']);self.assertEqual(coverage(g,[proof],[f],r,{frozenset({f.key})})['SR_route_proof'],1)
 def test_AI_interpretation_pinned_before_search_and_ambiguous(self):
  from dataclasses import asdict
  from evidence_platform.protocol_r3.core import digest
  from evidence_platform.protocol_r3.claims import check_reviewed_interpretation
  f,p,c,reg=self.fixture();m={'version':'public-interpretations-1','parser_version':'controlled-english-1','adjudication_reason':'controlled fixture','alternatives':[{'id':'one','goals':[asdict(f)]}]};c['input']['target']=m;c['input']['alternatives']=m['alternatives'];c['input_hash']=digest(c['input']);v=check_reviewed_interpretation(m,[f],reg(),certificate_key='c',trusted_manifest_hash=digest(m));self.assertEqual(v['status'],'EXPLICIT_SINGLE')
  c['output']['decision']='AMBIGUOUS';self.assertEqual(check_reviewed_interpretation(m,[f],reg(),certificate_key='c',trusted_manifest_hash=digest(m))['status'],'AMBIGUOUS')
  with self.assertRaisesRegex(ValueError,'PIN'):check_reviewed_interpretation(m,[f],reg(),certificate_key='c',trusted_manifest_hash='bad')
 def test_legacy_human_record_still_versioned_not_rewritten(self):
  from evidence_platform.protocol_r3.approved_operations import check_reviews
  from evidence_platform.protocol_r3.core import digest
  old={'version':'independent-review-1','item_hash':'i','annotation_version':'v','reviews':[]}
  with self.assertRaisesRegex(ValueError,'TWO_DISTINCT'):check_reviews(old,trusted_hash=digest(old))

 def test_nested_gold_and_method_fields_rejected(self):
  from evidence_platform.protocol_r3.core import digest
  f,p,c,reg=self.fixture();c['input']['target']['method_name']='hidden';c['input_hash']=digest(c['input'])
  with self.assertRaisesRegex(ValueError,'FORBIDDEN'):reg().check('c')
 def test_quality_and_empty_manifest_still_block_after_human_requirement_removed(self):
  from evidence_platform.protocol_r3.core import digest
  from evidence_platform.protocol_r3.final_gate import permit_start_ai_review
  f,p,c,reg=self.fixture();gs=[{'id':i,'status':'PASS','evidence':['fixture-not-scientific-proof']} for i in range(1,11)]
  mf={'review_policy_hash':digest(p),'review_evidence':{},'task_ids':[],'run_ids':[]}
  with self.assertRaisesRegex(PermissionError,'QUALITY'):permit_start_ai_review(gs,mf,p)
  mf['review_evidence']={k:True for k in ['policy_active','evidence_complete','quality_validated','model_locked','license_checked','heldout_isolated']}
  with self.assertRaisesRegex(PermissionError,'EMPTY'):permit_start_ai_review(gs,mf,p)
 def test_unsupported_license_never_earns_semantics(self):
  f,p,c,reg=self.fixture();c['license_status']='UNKNOWN';self.assertFalse(reg().check('c')['semantic_verified'])
 def test_selected_support_span_is_not_arbitrary_source_span(self):
  from evidence_platform.protocol_r3.core import digest
  from evidence_platform.protocol_r3.ai_review import AIReviewRegistry
  f,p,c,reg=self.fixture();text='Alice is a member of Team. Bob is a member of Other.';q='Alice is a member of Team.';other='Bob is a member of Other.';start=len(q)+1
  c['input']['source_hash']=digest(text);c['input']['spans']=[{'start':0,'end':len(q),'quote':q,'hash':digest(q)},{'start':start,'end':len(text),'quote':other,'hash':digest(other)}];c['input_hash']=digest(c['input'])
  r=AIReviewRegistry(p,policy_hash=digest(p),certificates={'c':c},trusted_hashes={'c':digest(c)},source_reader=lambda sid,ver:text);v=r.check('c',expected_fact=f);self.assertEqual(v['support_spans'],[c['input']['spans'][0]])
 def test_default_port_cannot_read_semantic_summary(self):
  from test_followup_rules import gate_for
  from evidence_platform.protocol_r3.baselines import Port,ReviewedSummaryPort
  g=gate_for({});self.assertFalse(hasattr(Port(g),'open_summary'))
  with self.assertRaisesRegex(ValueError,'REQUIRES_S'):ReviewedSummaryPort(g,None,tier='L')
 def test_rejected_summary_preflight_exposes_nothing(self):
  import json
  from test_followup_rules import gate_for
  from evidence_platform.protocol_r3.baselines import ReviewedSummaryPort
  from evidence_platform.protocol_r3.access import encode
  f,p,c,reg=self.fixture();g=gate_for({'m':[f]});g.db.execute('CREATE TABLE offline_summaries(summary_id TEXT,content TEXT,origins TEXT)');g.db.execute('INSERT INTO offline_summaries VALUES(?,?,?)',('s',encode([f]),json.dumps({f.key:['m']})))
  class RejectRegistry:
   def receipt(self,*a,**kw):raise ValueError('UNJUDGED')
  with self.assertRaisesRegex(ValueError,'UNJUDGED'):ReviewedSummaryPort(g,RejectRegistry(),tier='S').open_summary('s')
  self.assertEqual(g.opened,set());self.assertEqual(g.facts,{});self.assertFalse(any(e['kind']=='offline_summary_exposure' for e in g.events))
 def test_S_summary_empty_origin_cannot_leak_free_fact(self):
  import json
  from test_followup_rules import gate_for
  from evidence_platform.protocol_r3.baselines import ReviewedSummaryPort
  from evidence_platform.protocol_r3.access import encode,AccessViolation
  f,p,c,reg=self.fixture();g=gate_for({'m':[f]});g.db.execute('CREATE TABLE offline_summaries(summary_id TEXT,content TEXT,origins TEXT)');g.db.execute('INSERT INTO offline_summaries VALUES(?,?,?)',('s',encode([f]),json.dumps({f.key:[]})))
  with self.assertRaisesRegex(AccessViolation,'SOURCE_MAP'):ReviewedSummaryPort(g,None,tier='S').open_summary('s')
  self.assertFalse(g.opened);self.assertFalse(g.facts)
 def test_S_summary_after_seal_is_stage2_access_violation(self):
  from test_followup_rules import gate_for
  from evidence_platform.protocol_r3.baselines import ReviewedSummaryPort
  from evidence_platform.protocol_r3.access import AccessViolation
  g=gate_for({});g.seal([])
  with self.assertRaisesRegex(AccessViolation,'SUMMARY_AFTER_SEAL'):ReviewedSummaryPort(g,None,tier='S').open_summary('s')
 def test_candidate_preparation_not_deadlocked_on_formal_run_gates(self):
  from evidence_platform.protocol_r3.candidate_preparation import inspect_candidates
  result=inspect_candidates([]);self.assertTrue(result['preparation_distinct_from_formal_comparison']);self.assertFalse(result['formal_run_authorized']);self.assertEqual(result['human_requirement'],'REMOVED')
 def test_new_family_names_not_independence_proof(self):
  from evidence_platform.protocol_r3.candidate_preparation import inspect_candidates
  from hashlib import sha256
  rows=[{'task_id':f't{i}','family_id':f'family{i}','source_records':{f's{i}':{'text':'x','sha256':sha256(b'x').hexdigest()}},'truth_complete':True} for i in range(3)]
  result=inspect_candidates(rows);self.assertEqual(result['eligible_rows'],0);self.assertIsNone(result['independently_sampled_families']);self.assertTrue(all('INDEPENDENCE_EVIDENCE_NOT_VERIFIED' in r['reasons'] for r in result['problems']))
 def test_development_tasks_never_silently_become_retained(self):
  from evidence_platform.protocol_r3.candidate_preparation import inspect_candidates
  rows=[{'task_id':'t','family_id':'f','split':'development','source_records':{},'truth_complete':True,'license_evidence_verified':True,'independence_evidence_verified':True,'review_scope_validated':True}]
  result=inspect_candidates(rows);self.assertEqual(result['eligible_rows'],0);self.assertEqual(result['existing_development_rows'],1)
 def test_active_AI_policy_never_demands_legacy_human_records(self):
  import json
  from test_followup_rules import gate_for
  from evidence_platform.protocol_r3.core import digest
  from evidence_platform.protocol_r3.access import encode
  from evidence_platform.protocol_r3.summary_receipts import SummaryRegistry,SummaryUnjudged
  f,p,c,reg=self.fixture();text=c['input']['spans'][0]['quote'];g=gate_for({'m':[f]});g.db.execute('CREATE TABLE offline_summaries(summary_id TEXT,content TEXT,origins TEXT)');g.db.execute('INSERT INTO offline_summaries VALUES(?,?,?)',('s',encode([f]),json.dumps({f.key:['m']})));g.expose_offline_summary('s',tier='S');event=g.events[-1];key=digest(['s',f.key,'m']);cert={'version':'summary-quote-1','data_hash':'d','summary_id':'s','fact_key':f.key,'source_id':'m','source_hash':digest(text),'start':0,'end':len(text),'span_hash':digest(text),'semantic_kind':'independently_adjudicated_entailment'}
  sr=SummaryRegistry({key:cert},trusted_hashes={key:digest(cert)},source_reader=lambda mid:text,data_hash='d',ai_review_registry=reg())
  with self.assertRaisesRegex(SummaryUnjudged,'MIGRATE'):sr.receipt(f,'m',event)

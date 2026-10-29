"""014 P018-P119 structured-domain acceptance, not natural-language semantic approval."""
import unittest,json,copy
from dataclasses import replace
from evidence_platform.protocol_r3.core import Fact,Rules,Step,Proof,assemble,digest
from evidence_platform.protocol_r3.oracle import entails,minimal_routes,minimal_record_supports
from evidence_platform.protocol_r3.evaluation import verify_proof,support_state
from evidence_platform.protocol_r3.receipts import bind_receipts,verify_submission
from evidence_platform.protocol_r3.time_codec import fact_fields,instant,TimeUnjudged
from evidence_platform.protocol_r3.witness import RunnerWitness
from evidence_platform.protocol_r3.provenance_metrics import source_metrics
from test_contracts import gate_for
from evidence_platform.protocol_r3.access import encode

class D01Acceptance(unittest.TestCase):
 def setUp(self):
  self.a=Fact('A','r','X');self.b=Fact('X','r','B');self.q=Fact('A','r','B');self.r=Rules(frozenset({'r'}))
 def proofs(self,fs,goals=None,rules=None):
  self.rec={str(i):[f] for i,f in enumerate(fs)};g=gate_for(self.rec)
  for m in self.rec:g.open(m)
  g.seal(self.rec);return g,assemble(goals or [self.q],g.candidate_facts(),g.source_map(),rules or self.r)[0]
 def test_R00_rule_fingerprint(self):
  g,ps=self.proofs([self.a,self.b]);self.assertTrue(verify_proof(ps[0],g,self.r).supported)
  self.assertFalse(verify_proof(ps[0],g,Rules()).supported)
 def test_R01_declared_monotone(self):
  self.assertTrue(entails([self.a,self.b],[self.q],self.r));self.assertTrue(entails([self.a,self.b,Fact('U','z','V')],[self.q],self.r))
  self.assertFalse(entails([self.a,self.b],[self.q],Rules()))
 def test_R02_conjunction(self):
  self.assertTrue(entails([self.a,self.b],[self.a,self.q],self.r));self.assertFalse(entails([self.a],[self.a,self.q],self.r))
 def test_R03_typed_transitivity(self):
  self.assertTrue(entails([self.a,self.b],[self.q],self.r));self.assertFalse(entails([self.a,replace(self.b,relation='other')],[self.q],self.r))
  self.assertFalse(entails([replace(self.a,relation='link'),replace(self.b,relation='link')],[replace(self.q,relation='link')],Rules()))
 def test_R04_inverse(self):
  q=Fact('X','inverse','A');self.assertTrue(entails([self.a],[q],Rules(inverse=(('r','inverse'),))))
  self.assertFalse(entails([self.a],[Fact('X','r','A')],Rules()))
 def test_R05_necessary_alias(self):
  alias=Fact('A','alias','AA');a=replace(self.a,subject='AA');g,ps=self.proofs([a,self.b,alias]);self.assertIn(alias,ps[0].premises)
  self.assertFalse(entails([a,self.b],[self.q],self.r));self.assertTrue(verify_proof(ps[0],g,self.r).minimal_fact)
 def test_R06_conversion(self):
  q=replace(self.a,relation='s');self.assertTrue(entails([self.a],[q],Rules(conversions=(('r','s'),))))
  self.assertFalse(entails([self.a],[q],Rules()))
 def test_R07_instant(self):
  q=replace(self.a,**fact_fields('instant',start='1970-01-01T00:00:50Z'))
  self.assertTrue(entails([self.a],[q],Rules()));self.assertFalse(entails([replace(self.a,end=50)],[q],Rules()))
 def test_R08_contiguous_interval(self):
  r=Rules(interval_coverage=frozenset({'r'}));a=replace(self.q,end=50);b=replace(self.q,start=50)
  self.assertTrue(entails([a,b],[self.q],r));self.assertFalse(entails([a,replace(b,start=51)],[self.q],r))
  g,ps=self.proofs([a,b],rules=r);self.assertTrue(verify_proof(ps[0],g,r).supported)
 def test_R09_unknown_and_timeless(self):
  self.assertFalse(entails([replace(self.a,time_kind='unknown')],[self.a],Rules()))
  self.assertFalse(entails([self.a],[replace(self.a,time_kind='unknown')],Rules()))
  timeless=replace(self.a,time_kind='timeless');target=replace(self.a,start=1000,end=1001)
  self.assertFalse(entails([timeless],[target],Rules()))
  licensed=Rules(timeless_relations=frozenset({'r'}))
  self.assertTrue(entails([timeless],[target],licensed))
 def test_R10_nonempty_grounding(self):
  self.assertFalse(entails([],[self.q],self.r));self.assertFalse(minimal_routes([],[self.q],self.r))
  g,ps=self.proofs([self.q]);self.assertTrue(verify_proof(ps[0],g,self.r).supported)
 def test_R11_no_circular_self_proof(self):
  self.assertFalse(entails([self.a,Fact('X','r','A')],[self.q],self.r))
  g,ps=self.proofs([self.q]);node=Step(self.q,'R03');object.__setattr__(node,'children',(node,node))
  bad=replace(ps[0],roots=(node,))
  with self.assertRaisesRegex(ValueError,'NONFINITE'):verify_submission(bad,{},g,[self.q],self.r)
 def test_R12_conflict_without_explosion(self):
  n=replace(self.q,polarity=-1);self.assertTrue(entails([self.q,n],[self.q],self.r));self.assertTrue(entails([self.q,n],[n],self.r))
  self.assertFalse(entails([self.q,n],[Fact('Z','r','Y')],self.r));self.assertEqual(support_state(True,True),'CONFLICT')
 def test_R13_explicit_ambiguity_state(self):
  self.assertEqual(support_state(True,False,True),'AMBIGUOUS');self.assertEqual(support_state(True,False),'SUPPORT_ONLY')
  # Only state dispatch certified here. Text interpretation set is still BLOCKED.
 def test_R14_inclusion_not_cardinality(self):
  direct=self.q;routes=minimal_routes([direct,self.a,self.b],[self.q],self.r)
  self.assertEqual(sorted(map(len,routes)),[1,2]);self.assertEqual(len(minimal_record_supports({'d':[direct],'a':[self.a],'b':[self.b]},[self.q],self.r)),2)
 def test_R15_fact_record_minimality(self):
  rec={'both':[self.a,self.b],'duplicate':[self.a]};g=gate_for(rec)
  for mid in rec:g.open(mid)
  g.seal(rec);ps=assemble([self.q],g.candidate_facts(),g.source_map(),self.r)[0]
  self.assertEqual(len(minimal_routes([self.a,self.b],[self.q],self.r)),1)
  self.assertEqual(minimal_record_supports(rec,[self.q],self.r),frozenset({frozenset({'both'})}))
  self.assertTrue(verify_proof(ps[0],g,self.r,rec).minimal_fact)
 def test_R16_receipts_and_hidden_premise(self):
  g,ps=self.proofs([self.a,self.b]);p=ps[0];rc=bind_receipts(p,g)
  self.assertTrue(verify_submission(p,rc,g,[self.q],self.r,self.rec).supported)
  damaged=copy.deepcopy(rc);damaged['premises'][self.a.key]['start']+=1
  with self.assertRaises(ValueError):verify_submission(p,damaged,g,[self.q],self.r,self.rec)

class TimeAndAttributionAcceptance(unittest.TestCase):
 def test_unbounded_independent_expected(self):
  a=Fact('A','r','B',start=None,end=20);q=replace(a,start=-1000000,end=0)
  self.assertTrue(a.covers(q));self.assertFalse(entails([a],[q],Rules()))
  licensed=Rules(unbounded_relations=frozenset({'r'}))
  self.assertTrue(entails([a],[q],licensed))
  self.assertFalse(entails([replace(a,start=0)],[q],licensed))
  full=Fact('A','r','B',start=None,end=None);self.assertTrue(entails([full],[full],licensed))
  self.assertFalse(entails([full],[full],Rules()))
 def test_R09_relation_level_time_authorization_and_fingerprint(self):
  unbounded=Fact('A','r','B',start=None,end=20)
  target=Fact('A','s','B',start=None,end=20)
  source_rules=Rules(conversions=(('r','s'),),unbounded_relations=frozenset({'r'}))
  self.assertFalse(entails([unbounded],[target],source_rules))
  self.assertFalse(assemble([target],[unbounded],{unbounded.key:'m'},source_rules)[0])
  licensed=Rules(conversions=(('r','s'),),unbounded_relations=frozenset({'r','s'}))
  self.assertTrue(entails([unbounded],[target],licensed))
  self.assertNotEqual(source_rules.fingerprint,licensed.fingerprint)
  timeless=Fact('A','r','B',time_kind='timeless')
  timeless_target=Fact('A','s','B',time_kind='timeless')
  self.assertFalse(entails([timeless],[timeless_target],Rules(conversions=(('r','s'),),timeless_relations=frozenset({'r'}))))
  both=Rules(conversions=(('r','s'),),timeless_relations=frozenset({'r','s'}))
  self.assertTrue(entails([timeless],[timeless_target],both))

 def test_codec_calendar_DST_and_unknown(self):
  v=fact_fields('calendar_date',start='2024-03-10',zone='America/New_York');self.assertEqual(v['end']-v['start'],23*3600)
  with self.assertRaises(TimeUnjudged):instant('2024-11-03T01:30:00','America/New_York')
  self.assertNotEqual(instant('2024-11-03T01:30:00','America/New_York',0)['utc_tick'],instant('2024-11-03T01:30:00','America/New_York',1)['utc_tick'])
  with self.assertRaises(TimeUnjudged):instant('2024-03-10T02:30:00','America/New_York')
  with self.assertRaises(TimeUnjudged):fact_fields('interval',start=0)
 def test_timeless_independent_verifier(self):
  a=Fact('A','r','X',time_kind='timeless',start=0,end=1);b=Fact('X','r','B',time_kind='timeless',start=50,end=60);q=Fact('A','r','B',start=100,end=101)
  g=gate_for({'a':[a],'b':[b]});g.open('a');g.open('b');g.seal(['a','b']);r=Rules(frozenset({'r'}),timeless_relations=frozenset({'r'}));p=assemble([q],g.candidate_facts(),g.source_map(),r)[0][0]
  self.assertTrue(verify_proof(p,g,r).supported)
 def test_multiorigin_partial_fact_requires_certificate(self):
  a=Fact('A','r','B');z=Fact('Z','noise','Y');rec={'merged':[a,z]};g=gate_for(rec)
  g.expose_many([('merged',0,len(encode([a])))]);g.seal(['merged']);p=assemble([a],g.candidate_facts(),g.source_map(),Rules())[0];g.submit(p)
  groups={'merged':['g1','g2']};cert={'version':'fact-source-attribution-1','assignments':{'merged':{a.key:['g1'],z.key:['g2']}}}
  m=source_metrics(g,p,[a],Rules(),{'merged'},{a.key},groups,record_truth=rec,attribution_certificate=cert,trusted_attribution_hash=digest(cert))
  self.assertEqual(m['SC_id_open'],1);self.assertEqual(m['SC_visible_open'],.5);self.assertEqual(m['SC_visible_proof'],.5)
  bad=source_metrics(g,p,[a],Rules(),{'merged'},{a.key},groups,record_truth=rec,attribution_certificate=cert,trusted_attribution_hash='forged')
  self.assertIsNone(bad['SC_visible_open'])

class WitnessAcceptance(unittest.TestCase):
 def setUp(self):
  self.g=gate_for({'m':[Fact('A','r','B')]});self.g.open('m');self.g.seal(['m'])
  self.identity=dict(run_id='run',task_id='task',method='method',config_hash='c',protocol_hash='p',data_hash='d');self.w=RunnerWitness(self.identity)
 def test_witness_missing_forged_and_other_run(self):
  cp=self.w.capture(self.g,'acquisition');end=self.w.capture(self.g,'terminal')
  self.assertTrue(self.w.audit(self.g.events,cp,end)['assembly_log_trusted'])
  self.assertFalse(self.w.audit(self.g.events,None,end)['acquisition_log_trusted'])
  forged={**cp,'signature':'forged'};self.assertFalse(self.w.audit(self.g.events,forged,end)['acquisition_log_trusted'])
  other=RunnerWitness({**self.identity,'run_id':'other'});self.assertFalse(other.audit(self.g.events,cp,end)['acquisition_log_trusted'])
 def test_stage2_damage_sealed_prefix_retained(self):
  cp=self.w.capture(self.g,'acquisition');self.g.event('assembly_step',x=1);end=self.w.capture(self.g,'terminal')
  damaged=copy.deepcopy(self.g.events);damaged[-1]['x']=2
  a=self.w.audit(damaged,cp,end);self.assertTrue(a['acquisition_log_trusted']);self.assertFalse(a['assembly_log_trusted'])
  self.assertFalse(self.w.audit(self.g.events[:-1],cp,end)['assembly_log_trusted'])

class PipelineAcceptance(unittest.TestCase):
 def run_case(self,root,fault=None,method=None):
  from evidence_platform.protocol_r3.pipeline import execute
  from evidence_platform.protocol_r3.baselines import METHODS,PublicInput
  a=Fact('A','r','B');g=gate_for({'m':[a]})
  ref={'split':'development','records':{'m':[a]},'groups':{'m':'g'},'positive':{'routes':frozenset({frozenset({a.key})}),'ids':{'m'},'complete':True},'negative':{'routes':frozenset(),'ids':set(),'complete':True},'negative_goals':[replace(a,polarity=-1)]}
  return execute(g.db,PublicInput('t','A',('A','B')),[a],Rules(),method or METHODS['bm25'](),4,7,dict(run_id='r',task_id='t',method='bm25',config_hash='c',protocol_hash='p',data_hash='d'),ref,str(root/'events.jsonl'),fault=fault)
 def test_complete_persisted_proofs_and_external_replay(self):
  import tempfile
  from pathlib import Path
  from evidence_platform.protocol_r3.witness import audit_external
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);r=self.run_case(p);self.assertEqual(r['metrics']['positive']['SR_route_proof'],1)
   self.assertEqual(r['source_metrics']['positive']['SC_visible_proof'],1)
   events=[json.loads(x) for x in (p/'events.jsonl').read_text().splitlines()]
   self.assertTrue(audit_external(events,**r['checkpoints'],trusted_public_key=r['runner_public_key'],expected_identity=r['identity'])['assembly_log_trusted'])
 def test_stage2_failure_and_tampering(self):
  import tempfile
  from pathlib import Path
  for fault in ('phase2_oom','phase2_access','phase2_log_corruption'):
   with tempfile.TemporaryDirectory() as d:
    r=self.run_case(Path(d),fault);v=r['reliability']['positive'];self.assertEqual(v['adjusted']['search'],1);self.assertEqual(v['adjusted']['proof'],0)
    if fault=='phase2_access':self.assertIsNone(v['raw']['proof'])
    if fault=='phase2_log_corruption':self.assertFalse(r['log_audit']['assembly_log_trusted'])
 def test_illegal_method_access(self):
  import tempfile
  from pathlib import Path
  class Illegal:
   def run(self,task,port,K,seed):port.open('hidden')
  with tempfile.TemporaryDirectory() as d:
   r=self.run_case(Path(d),method=Illegal());self.assertEqual(r['phase1_stop'],'ACCESS_VIOLATION');self.assertEqual(r['reliability']['positive']['adjusted']['search'],0)

class PreparationAndReliabilityAcceptance(unittest.TestCase):
 def test_dependency_components_do_not_split(self):
  from evidence_platform.protocol_r3.preparation import dependency_components,split_families,validate_no_leak
  rows=[{'task_id':'a','family_id':'fa','stratum':'h','source_event_ids':['shared']},{'task_id':'b','family_id':'fb','stratum':'h','source_event_ids':['shared']},{'task_id':'c','family_id':'fc','stratum':'h','depends_on':['b']}]
  result=dependency_components(rows);self.assertEqual(len({r['family_id'] for r in result}),1)
  with self.assertRaises(ValueError):dependency_components([{'task_id':'a','family_id':'f','depends_on':['missing']}])
 def test_unknown_failure_attribution_not_assumed_method(self):
  from evidence_platform.protocol_r3.reliability import score_run,Phase
  r=score_run(.5,.5,phase1=Phase('TECH_ERROR',attribution='unknown'),phase1_seal_independently_trusted=False)
  self.assertIsNone(r['adjusted']['search']);self.assertIsNone(r['adjusted']['proof'])

class FixedWeightHandAcceptance(unittest.TestCase):
 def test_unequal_family_sizes_fixed_strata(self):
  from evidence_platform.protocol_r3.statistics import fixed_statistic
  rows=[]
  for h,f,n,d in [('h1','a',1,1),('h1','b',3,0),('h2','c',2,0),('h2','d',4,1)]:
   rows.extend(dict(task=f'{f}{i}',family=f,stratum=h,difference=d) for i in range(n))
  self.assertEqual(fixed_statistic(rows),.5)
  self.assertEqual(fixed_statistic(rows,{'a':2,'b':0,'c':2,'d':0}),.4)

class SummaryProvenanceAcceptance(unittest.TestCase):
 def test_partial_summary_origin_and_pool(self):
  a=Fact('A','r','B');b=Fact('X','r','Y');rec={'m1':[a],'m2':[b]};g=gate_for(rec)
  g.db.execute('CREATE TABLE offline_summaries(summary_id TEXT,content TEXT,origins TEXT)')
  g.db.execute('INSERT INTO offline_summaries VALUES(?,?,?)',('partial',encode([a]),json.dumps({a.key:['m1']})))
  g.expose_offline_summary('partial',tier='S');g.seal(['m1'])
  m=source_metrics(g,[],[a],Rules(),{'m1','m2'},{a.key,b.key},{'m1':'g1','m2':'g2'},record_truth=rec)
  self.assertEqual(m['SC_visible_open'],.5);self.assertEqual(m['SC_visible_pool'],.5);self.assertEqual(m['SC_visible_proof'],0)
  self.assertEqual(g.opened,{'m1'})
 def test_certificate_repeated_fact_does_not_add_route(self):
  a=Fact('A','r','B');rec={'m1':[a],'m2':[a]};g=gate_for(rec);g.open('m1');g.open('m2');g.seal(['m1','m2'])
  ps=assemble([a],g.candidate_facts(),g.source_map(),Rules())[0];g.submit(ps)
  self.assertEqual(len(ps),1)
  m=source_metrics(g,ps,[a],Rules(),{'m1','m2'},{a.key},{'m1':'g1','m2':'g2'},record_truth=rec)
  self.assertEqual(m['SC_visible_open'],1);self.assertEqual(m['SC_visible_proof'],.5)

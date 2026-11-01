import unittest,sqlite3,json,copy
from pathlib import Path
from dataclasses import replace
from evidence_platform.protocol_r3.core import Fact,Rules,assemble,LimitReached
from evidence_platform.protocol_r3.access import ExposureGate,encode,AccessViolation,BodyLimit
from evidence_platform.protocol_r3.evaluation import verify_proof,coverage,adjust,fpr_bounds,support_state,source_coverage
from evidence_platform.protocol_r3.oracle import minimal_routes,minimal_record_supports
from evidence_platform.protocol_r3.statistics import fixed_statistic,sign_test,bootstrap,holm

def gate_for(records,budget=64):
 d=sqlite3.connect(':memory:');d.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)');d.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)')
 for mid,fs in records.items():
  text=encode(fs);d.execute('INSERT INTO bodies VALUES(?,?)',(mid,text));d.execute('INSERT INTO docs VALUES(?,?)',(mid,text))
 g=ExposureGate(d,budget);g.authorized.update(records);return g

class Tests(unittest.TestCase):
 def test_event_envelope_fields_cannot_be_overridden(self):
  g=ExposureGate(None,4)
  for field,value in [('seq',99),('phase','forged'),('kind','forged'),('previous','FORGED'),('hash','FORGED')]:
   with self.assertRaisesRegex(ValueError,'RESERVED_EVENT_FIELD'):
    g.event('retrieval',**{field:value})
  self.assertEqual(g.events,[])
  event=g.event('retrieval',query='safe')
  self.assertEqual(event['seq'],1)
  self.assertEqual(event['previous'],'GENESIS')

 def setUp(self):
  self.a=Fact('A','r','X');self.b=Fact('X','r','B');self.q=Fact('A','r','B');self.r=Rules(frozenset({'r'}))
 def make(self,records,r=None,goals=None):
  g=gate_for(records)
  for mid in records:g.open(mid)
  g.seal(records);p,_=assemble(goals or [self.q],g.candidate_facts(),g.source_map(),r or self.r);return g,p
 def test_01_type(self):
  a=Fact('A','link','X');b=Fact('X','link','B');q=Fact('A','link','B')
  self.assertFalse(minimal_routes([a,b],[q],Rules()));self.assertEqual(len(minimal_routes([a,b],[q],Rules(frozenset({'link'})))),1)
  g,p=self.make({'a':[self.a],'b':[self.b]});self.assertTrue(verify_proof(p[0],g,self.r).minimal_fact)
 def test_02_sources(self):
  rec={'a1':[self.a],'a2':[self.a],'b':[self.b]};g,p=self.make(rec)
  self.assertEqual(len(p),1);self.assertEqual(len(minimal_record_supports(rec,[self.q],self.r)),2)
 def test_03_alias(self):
  a=Fact('A2','r','X');u=Fact('A','alias','A2')
  self.assertFalse(minimal_routes([a,self.b],[self.q],self.r))
  g,p=self.make({'a':[a],'u':[u],'b':[self.b]});self.assertIn(u.key,{f.key for f in p[0].premises});self.assertTrue(verify_proof(p[0],g,self.r).minimal_fact)
 def test_04_fragment(self):
  z=Fact('Z','other','Y');g=gate_for({'m':[self.a,z]},1);g.expose_many([('m',0,len(encode([self.a])))]);g.seal(['m'])
  self.assertEqual(set(g.facts),{self.a.key})
  with self.assertRaises(AccessViolation):g.open('m')
 def test_05_atomic(self):
  g=gate_for({'a':[self.a],'b':[self.b]},1)
  with self.assertRaises(BodyLimit):g.expose_many([('a',0,None),('b',0,None)])
  self.assertFalse(g.facts);g.open('a');g.open('a');self.assertEqual(len(g.opened),1)
 def test_06_boundaries(self):
  g=gate_for({'a':[self.a],'b':[self.b]});g.open('a')
  with self.assertRaises(AccessViolation):g.seal(['b'])
  g,p=self.make({'a':[self.a],'b':[self.b]});g.sources[self.b.key].clear();self.assertEqual(verify_proof(p[0],g,self.r).reason,'UNEXPOSED_PREMISE')
 def test_07_redundancy(self):
  z=Fact('Z','other','Y');g,ps=self.make({'a':[self.a],'b':[self.b],'z':[z]});p=ps[0]
  self.assertNotIn(z.key,{f.key for f in p.premises})
  bad=replace(p,premises=p.premises+(z,),source_for_fact={**p.source_for_fact,z.key:'z'})
  self.assertTrue(verify_proof(bad,g,self.r).supported);self.assertFalse(verify_proof(bad,g,self.r).minimal_fact)
  ref=minimal_routes([self.a,self.b,z],[self.q],self.r)
  self.assertEqual(coverage(g,[bad],p.goals,self.r,ref)['ER_fact_proof'],0)
  self.assertEqual(coverage(g,[bad,p],p.goals,self.r,ref)['SR_route_proof'],1)
 def test_08_er(self):
  c=Fact('A','r','Y');d=Fact('Y','r','B');ref=minimal_routes([self.a,self.b,c,d],[self.q],self.r)
  g=gate_for({'a':[self.a],'c':[c]});g.open('a');g.open('c');g.seal(['a','c']);m=coverage(g,[],[self.q],self.r,ref)
  self.assertEqual(m['ER_fact_open'],.5);self.assertEqual(m['SR_route_open'],0)
  self.assertIsNone(coverage(g,[],[self.q],self.r,frozenset())['ER_fact_open'])
  self.assertIsNone(coverage(g,[],[self.q],self.r,ref,truth_complete=False)['SR_route_proof'])
 def test_09_time(self):
  self.assertFalse(minimal_routes([replace(self.a,end=5),replace(self.b,start=5)],[self.q],self.r))
  self.assertFalse(minimal_routes([replace(self.a,time_kind='unknown'),self.b],[self.q],self.r))
 def test_10_interval_and_conjunction(self):
  a=replace(self.q,end=50);b=replace(self.q,start=50);r=Rules(interval_coverage=frozenset({'r'}));g,p=self.make({'a':[a],'b':[b]},r)
  self.assertTrue(verify_proof(p[0],g,r).minimal_fact)
  self.assertFalse(minimal_routes([replace(a,end=49),b],[self.q],r));self.assertFalse(minimal_routes([a,b],[self.q,Fact('A','other','B')],r))
 def test_11_inverse_conversion(self):
  a=Fact('B','inverse_r','A');r=Rules(inverse=(('inverse_r','r'),))
  self.assertEqual(len(minimal_routes([a],[self.q],r)),1);self.assertFalse(minimal_routes([a],[self.q],Rules()))
  self.assertEqual(len(minimal_routes([Fact('A','sub','B')],[self.q],Rules(conversions=(('sub','r'),)))),1)
 def test_12_conflict(self):
  for pos,neg,want in [(True,True,'CONFLICT'),(False,False,'NEITHER'),(False,True,'REFUTE_ONLY'),(True,False,'SUPPORT_ONLY')]:self.assertEqual(support_state(pos,neg),want)
  self.assertEqual(support_state(True,False,True),'AMBIGUOUS');g,p=self.make({'a':[self.a],'b':[self.b],'n':[replace(self.q,polarity=-1)]});self.assertTrue(verify_proof(p[0],g,self.r).supported)
 def test_13_cycle_empty(self):
  self.assertFalse(minimal_routes([self.a,Fact('X','r','A')],[self.q],self.r))
  with self.assertRaises(ValueError):assemble([],[],{},self.r)
 def test_14_log(self):
  g,p=self.make({'a':[self.a],'b':[self.b]});self.assertTrue(g.verify_log());events=copy.deepcopy(g.events);events[0]['kind']='forged'
  self.assertFalse(g.verify_log(events));self.assertFalse(g.verify_log(g.events[:-1]))
 def test_15_adjust(self):
  self.assertEqual(adjust(1,1,phase2='TECH_ERROR_OOM')['search'],1);self.assertEqual(adjust(1,1,phase2='ACCESS_VIOLATION')['proof'],0)
  self.assertEqual(adjust(1,1,phase1='ACCESS_VIOLATION')['search'],0)
  self.assertIsNone(adjust(1,1,logs_trusted=False,attribution='unknown')['search'])
  self.assertEqual(adjust(1,1,logs_trusted=False,attribution='infrastructure')['status'],'SCHEDULER_INVALID')
  self.assertIsNone(adjust(1,1,truth_applicable=False)['proof']);self.assertEqual(adjust(.5,.5,phase1='MEMORY_LIMIT')['search'],.5)
 def test_16_fpr_source(self):
  self.assertEqual(fpr_bounds(10,2,3),(.2,.5));self.assertIsNone(fpr_bounds(0,0,0));self.assertEqual(source_coverage({'a','b'},{'a'},{'a':'g','b':'g'}),1)
 def test_17_truncation(self):
  with self.assertRaises(LimitReached):assemble([self.q],[self.a,self.b],{self.a.key:'a',self.b.key:'b'},self.r,max_operations=1)
 def test_18_fixed_weights(self):
  rows=[{'task':str(i),'family':f,'stratum':h,'difference':d} for i,(f,h,d) in enumerate([('g1','h1',.2),('g1','h1',.4),('g2','h1',-.1),('g3','h2',.8),('g4','h2',0),('g4','h2',0),('g4','h2',0),('g4','h2',0)])]
  self.assertAlmostEqual(fixed_statistic(rows),.1625);self.assertAlmostEqual(fixed_statistic(rows,{'g1':2,'g2':0,'g3':2,'g4':0}),.6125);self.assertEqual(bootstrap(rows,20,42),bootstrap(rows,20,42))
 def test_19_p_holm(self):
  rows=[{'task':str(i),'family':str(i),'stratum':'h','difference':d} for i,d in enumerate([.1,.2,.3])]
  self.assertEqual(sign_test(rows,mode='exact')['p'],.25);mc=sign_test(rows,mode='monte_carlo',draws=9,seed=3);self.assertEqual(mc['p'],(mc['extreme']+1)/10)
  for r in rows:r['difference']=0
  self.assertEqual(sign_test(rows,mode='exact')['p'],1);self.assertEqual(holm([.01,.04,.2]),[.03,.08,.2])
 def test_20_record_minimality(self):
  records={'a':[self.a,self.q],'b':[self.b]};g,ps=self.make(records);p=next(p for p in ps if len(p.premises)==2);v=verify_proof(p,g,self.r,records)
  self.assertTrue(v.minimal_fact);self.assertFalse(v.minimal_record)

class AdditionalTests(unittest.TestCase):
 def test_21_time_timezone_date(self):
  from evidence_platform.protocol_r3.time_codec import instant,date_interval,TimeUnjudged,closed_ticks
  self.assertEqual(instant('2026-10-22T10:00:00+08:00')['utc_tick'],instant('2026-10-22T02:00:00+00:00')['utc_tick'])
  with self.assertRaises(TimeUnjudged):instant('2026-10-22T10:00:00')
  self.assertEqual(instant(None)['time_status'],'UNKNOWN')
  self.assertEqual(closed_ticks(0,5,'second'),(0,6))
  spring=date_interval('2026-03-08','2026-03-08','America/New_York')
  self.assertEqual(spring['end']-spring['start'],23*3600)
 def test_22_dst(self):
  from evidence_platform.protocol_r3.time_codec import instant,TimeUnjudged
  with self.assertRaises(TimeUnjudged):instant('2026-11-01T01:30:00','America/New_York')
  with self.assertRaises(TimeUnjudged):instant('2026-03-08T02:30:00','America/New_York')
  a=instant('2026-11-01T01:30:00','America/New_York',fold=0)
  b=instant('2026-11-01T01:30:00','America/New_York',fold=1)
  self.assertEqual(b['utc_tick']-a['utc_tick'],3600)
 def test_23_s_summary_counts_only_visible(self):
  a=Fact('A','r','X');b=Fact('X','r','B');z=Fact('Z','other','Y')
  g=gate_for({'m1':[a,z],'m2':[b]},2)
  g.db.execute('CREATE TABLE offline_summaries(summary_id TEXT,content TEXT,origins TEXT)')
  # Trusted preprocessing certificate, no user-provided online fact injection.
  g.db.execute('INSERT INTO offline_summaries VALUES(?,?,?)',('s',encode([a,b]),json.dumps({a.key:['m1'],b.key:['m2']})))
  g.expose_offline_summary('s',tier='S')
  self.assertEqual(len(g.opened),2);self.assertEqual(set(g.facts),{a.key,b.key});self.assertNotIn(z.key,g.facts)
 def test_24_s_summary_budget_atomic(self):
  a=Fact('A','r','X');b=Fact('X','r','B');g=gate_for({'m1':[a],'m2':[b]},1)
  g.db.execute('CREATE TABLE offline_summaries(summary_id TEXT,content TEXT,origins TEXT)')
  g.db.execute('INSERT INTO offline_summaries VALUES(?,?,?)',('s',encode([a,b]),json.dumps({a.key:['m1'],b.key:['m2']})))
  with self.assertRaises(BodyLimit):g.expose_offline_summary('s',tier='S')
  self.assertFalse(g.opened);self.assertFalse(g.facts)
 def test_25_stratum_crossing_rejected(self):
  from evidence_platform.protocol_r3.statistics import fixed_statistic
  rows=[{'task':'a','family':'g','stratum':'h1','difference':0},{'task':'b','family':'g','stratum':'h2','difference':0}]
  with self.assertRaises(ValueError):fixed_statistic(rows)
 def test_26_log_persistent_replay(self):
  import tempfile
  a=Fact('A','r','B');g=gate_for({'m':[a]})
  with tempfile.TemporaryDirectory() as d:
   g.log_path=Path(d)/'events.jsonl';g.open('m');g.seal(['m'])
   events=[json.loads(x) for x in g.log_path.read_text().splitlines()]
   self.assertTrue(g.verify_log(events))
   raw=g.log_path.read_bytes()
   g.log_path.write_bytes(raw[:-1])
   self.assertFalse(g.verify_log())
   g.log_path.write_bytes(raw[:-1].rstrip(b'\n'))
   self.assertFalse(g.verify_log())
   g.log_path.write_bytes(raw)
   self.assertTrue(g.verify_log())
   # Reordering JSON keys preserves parsed event objects and byte length,
   # but must not pass the byte-for-byte durable-log contract.
   first=json.loads(raw.splitlines()[0])
   reordered=(json.dumps(dict(reversed(list(first.items()))))+'\n').encode()
   self.assertEqual(len(reordered),len(raw.splitlines(keepends=True)[0]))
   g.log_path.write_bytes(reordered+b''.join(raw.splitlines(keepends=True)[1:]))
   self.assertFalse(g.verify_log())
   g.log_path.write_bytes(raw)
   tampered=raw.replace(b'"phase": "acquisition"',b'"phase": "forged_____"',1)
   self.assertNotEqual(tampered,raw)
   g.log_path.write_bytes(tampered)
   self.assertFalse(g.verify_log())
   g.log_path.write_bytes(raw)
   self.assertTrue(g.verify_log())

if __name__=='__main__':unittest.main()


class PerformanceLogDurabilityTests(unittest.TestCase):
 def test_27_performance_modes_checkpoint_and_prefix(self):
  import tempfile
  from evidence_platform.protocol_r3.performance_log import PerformanceExposureGate,inspect_prefix
  for mode in ('batch','memory'):
   with tempfile.TemporaryDirectory() as d:
    db=gate_for({'m':[Fact('A','r','B')]}).db
    path=Path(d)/'events.jsonl'
    g=PerformanceExposureGate(db,4,path,performance_mode=mode)
    g.event('test_event',value=1)
    if mode=='memory':
     self.assertEqual(path.read_bytes(),b'')
    g.flush_checkpoint()
    result=inspect_prefix(path)
    self.assertTrue(result['complete_bytes'])
    self.assertEqual(len(result['events']),1)
    self.assertEqual(result['tail_bytes'],0)
    original=path.read_bytes()
    path.write_bytes(original[:-1])
    damaged=inspect_prefix(path)
    self.assertFalse(damaged['complete_bytes'])
    self.assertFalse(damaged['run_success'])

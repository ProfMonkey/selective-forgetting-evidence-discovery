"""Prospective method-independent difficulty development, never confirmatory.
Eight declared mechanisms, four fixed levels. Same source corpus/ledger for all.
"""
import sys,json,sqlite3,random,time,hashlib,itertools,resource,signal
from pathlib import Path
from dataclasses import asdict,replace
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from evidence_platform.protocol_r3.core import Fact,Rules,digest,assemble
from evidence_platform.protocol_r3.oracle import minimal_routes,minimal_record_supports,entails
from evidence_platform.protocol_r3.path_truth import routes as graph_routes,record_supports
from evidence_platform.protocol_r3.access import encode
from evidence_platform.protocol_r3.baselines import PublicInput,METHODS
from evidence_platform.protocol_r3.legacy_bridge import MultiFactBridge
from evidence_platform.methods.diagnostic_spindle import DiagnosticSpindleSearch
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.scoped_formal import source_fingerprint

MECHANISMS=['endpoint_fanout','asymmetric','navigation','chain_budget','shared_routes','alias_multifact_copy','time_conflict','negative_unknown']
BUDGETS=[4,8,16,32,64];NAMES=['direct','association','recursive','spindle','bfs_observed','multisource_bfs','rank_best','spindle_stop_v1','spindle_throttle_v1','spindle_combined_v1','spindle_skip_first']
def write(p,value):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('x') as f:json.dump(value,f,indent=2)
def constructor(name):
 if name in ['direct','association','recursive','spindle']:return MultiFactBridge(name)
 if name.startswith('spindle_'):
  b=MultiFactBridge('spindle')
  if name=='spindle_skip_first':b.native.blocked_open_ordinal=1
  else:b.native=DiagnosticSpindleSearch(bridge_priority=0,fact_decoder=b.decode,policy={'spindle_stop_v1':'stop','spindle_throttle_v1':'throttle','spindle_combined_v1':'combined'}[name],patience=3,activation_period=4)
  return b
 return METHODS[name]()
def case(mechanism,level):
 rng=random.Random(2026102400+100*MECHANISMS.index(mechanism)+level);names=['D'+digest([mechanism,level,i])[:18] for i in range(30)];a,b=names[:2];xs=names[2:];point=lambda s,o,r='link',p=1:Fact(s,r,o,p,0,1,'diagnostic-development');goal=point(a,b);facts=[];navigation=[];noise=[];density=[8,24,48,72][level]
 if mechanism in ('endpoint_fanout','asymmetric','navigation'):facts=[point(a,xs[0]),point(xs[0],xs[1]),point(xs[1],b)]
 if mechanism=='navigation':
  facts=[point(a,xs[0],'alias'),point(xs[0],xs[1]),point(xs[1],b)];navigation=[point(a,xs[1],'note')]
 if mechanism=='chain_budget':
  length=[10,16,18,20][level];chain=[a]+xs[:length-1]+[b];facts=[point(x,y) for x,y in zip(chain,chain[1:])];density=8
 if mechanism=='shared_routes':
  facts=[point(a,xs[0]),point(xs[0],xs[1]),point(xs[1],b),point(xs[0],xs[2]),point(xs[2],b)]
  if level%2:facts+=[point(a,xs[3]),point(xs[3],xs[4]),point(xs[4],b)]
 if mechanism=='alias_multifact_copy':facts=[point(a,xs[0],'alias'),point(xs[0],xs[1]),point(xs[1],b),point(a,xs[2]),point(xs[2],b)]
 if mechanism=='time_conflict':
  goal=replace(goal,start=0,end=10);facts=[replace(point(a,xs[0]),start=0,end=5),replace(point(xs[0],b),start=5,end=10)]
  if level%2==0:facts.extend([replace(point(a,xs[1]),start=0,end=10),replace(point(xs[1],b),start=0,end=10)])
  facts.append(replace(goal,polarity=-1))
 if mechanism=='negative_unknown':
  facts=[point(a,xs[0]),point(xs[1],b)]
  if level==0:facts.append(replace(goal,polarity=-1))
  elif level==1:facts.extend([point(xs[0],b),replace(goal,polarity=-1)])
  elif level==3:goal=replace(goal,time_kind='unknown')
 for i in range(density):
  z='Z'+digest([mechanism,level,i])[:18]
  if mechanism=='asymmetric':noise.append(point(a,z) if level%2==0 else point(z,b))
  elif mechanism=='endpoint_fanout' and level>=2:
   hub=xs[-1];noise.append(point(hub,z))
  else:noise.append(point(a,z) if i%2==0 else point(z,b))
 if mechanism=='endpoint_fanout' and level>=2:noise.append(point(a,xs[-1]))
 recs={}
 for f in facts:recs[f'{rng.getrandbits(80):020x}']=[f]
 if mechanism=='alias_multifact_copy':
  ids=list(recs);recs[ids[0]].extend(recs.pop(ids[1]));recs[f'{rng.getrandbits(80):020x}']=[facts[-1]]
 extras={f'{rng.getrandbits(80):020x}':[f] for f in navigation+noise}
 return goal,recs,extras,{'mechanism':mechanism,'level':level,'local_interference_sources':len(extras),'core_unique_facts':len({f.key for f in facts}),'family_id':'mechanism-'+mechanism,'dependency':'One authored mechanism family; levels share construction logic, no independent-family inflation','event_source':'Authored synthetic graph; no real-source independence claim','category':'controlled_structured','split':'development'}

def truth_reference(goal,recs,rules):
 fs=[f for v in recs.values() for f in v];target=[goal]
 def one(gs):
  if len({f.key for f in fs})<=12:routes=minimal_routes(fs,gs,rules);supports=minimal_record_supports(recs,gs,rules)
  else:routes=graph_routes(fs,gs,rules);supports=record_supports(recs,routes)
  # Deletion checks with independent scalar entailment, no assembler gold.
  for F in routes:
   selected=[f for f in fs if f.key in F];assert entails(selected,gs,rules)
   assert all(not entails([f for f in selected if f.key!=drop],gs,rules) for drop in F)
  return {'routes':routes,'ids':set().union(*supports) if supports else set(),'complete':goal.time_kind!='unknown'}
 positive=one(target);negative=one([replace(goal,polarity=-1)])
 return {'split':'development','records':recs,'groups':{mid:'source:'+digest([asdict(f) for f in fs]) for mid,fs in recs.items()},'positive':positive,'negative':negative}

def main():
 out=Path(sys.argv[1]);out.mkdir(exist_ok=False);rules=Rules(frozenset({'link'}),version='diagnostic-explicit-point-link-1');cases=[];dbpath=out/'corpus.sqlite';db=sqlite3.connect(dbpath);db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)');db.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)');allrecords={}
 for mech in MECHANISMS:
  for level in range(4):
   goal,recs,extras,meta=case(mech,level);tid=f'{mech}-{level}';ref=truth_reference(goal,recs,rules);wire={'goal':asdict(goal),'records':{m:[asdict(f) for f in fs] for m,fs in recs.items()},'extras':{m:[asdict(f) for f in fs] for m,fs in extras.items()},'metadata':meta};cases.append((tid,goal,recs,extras,ref,wire));allrecords.update(recs);allrecords.update(extras)
   # A source-side noise branch cannot re-enter a support node, incoming noise
   # has no source-reachable predecessor; note relation is not an inference rule.
   core_entities={e for fs in recs.values() for f in fs for e in (f.subject,f.object)}
   for fs in extras.values():
    for f in fs:
     if f.relation=='link':assert f.subject not in core_entities or f.object not in core_entities
 for i in range(10000-len(allrecords)):allrecords['background'+str(i)]=[Fact('BGd'+str(i),'link','BGt'+str(i),1,0,1,'diagnostic-development')]
 assert len(allrecords)==10000
 for mid,fs in allrecords.items():text=encode(fs);db.execute('INSERT INTO docs VALUES(?,?)',(mid,text));db.execute('INSERT INTO bodies VALUES(?,?)',(mid,text))
 db.commit();db.close();db=sqlite3.connect('file:'+str(dbpath.resolve())+'?mode=ro',uri=True)
 manifest={'scope':'DEVELOPMENT_EXPLORATORY_ONLY','N':10000,'cases':[wire for _,_,_,_,_,wire in cases],'tasks':32,'mechanism_families':8,'independently_sampled_real_event_families':0,'seed':2026102400,'source_hash':source_fingerprint(ROOT),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'budgets':BUDGETS,'primary_K':16,'methods':NAMES,'stop_patience':3,'activation_period':4,'design_selection':'fixed topological axes; no selection by method results','no_new_heldout':True,'full1200':'NOT_CREATED_DEPENDENCY_AND_NATURAL_GOLD_GATES_BLOCKED','data_hash':hashlib.sha256(dbpath.read_bytes()).hexdigest()};write(out/'FROZEN_DEVELOPMENT_MANIFEST.json',manifest)
 rows=[];start=time.monotonic()
 # Balanced deterministic rotated method order, local SQLite warm cache; not
 # fair isolated timing. Cache state disclosed, no speed superiority claims.
 for ci,(tid,goal,recs,extras,ref,wire) in enumerate(cases):
  for K in BUDGETS:
   order=NAMES[ci%len(NAMES):]+NAMES[:ci%len(NAMES)]
   for name in order:
    rid=f'{tid}-{name}-K{K}';public=PublicInput(tid,f'{goal.subject} reaches {goal.object}',(goal.subject,goal.object));conf={'name':name,'K':K,'seed':0,'source_hash':manifest['source_hash'],'stop_patience':3,'activation_period':4};identity={'task_id':tid,'run_id':rid,'method':name,'config_hash':digest(conf),'data_hash':manifest['data_hash'],'protocol_hash':digest(manifest)}
    registry=None
    if goal.time_kind=='interval' and goal.end==goal.start+1:registry={'version':'public-refutations-1','target_hash':digest([asdict(goal)]),'rule_fingerprint':rules.fingerprint,'claims':[{'id':'explicit-negative-point','scope':'point','goals':[asdict(replace(goal,polarity=-1))]}]}
    def wall_guard(*args):raise TimeoutError('DEVELOPMENT_EVALUATOR_WALL_LIMIT_180')
    signal.signal(signal.SIGALRM,wall_guard);signal.alarm(180)
    try:r=execute(db,public,[goal],rules,constructor(name),K,0,identity,ref,str(out/(rid+'.jsonl')),registry_path=out/'trusted-runner-registry'/(rid+'.json'),public_refutations=registry,trusted_refutation_hash=digest(registry) if registry else None)
    except Exception as error:r={'identity':identity,'status':'HARNESS_EVALUATION_FAILURE','error':repr(error),'metrics':None,'formal_admission':False,'attribution':'UNKNOWN_PENDING_DIAGNOSIS','raw':None,'adjusted':None}
    finally:signal.alarm(0)
    r['actual_configuration']=conf;r['development_metadata']=wire['metadata'];r['runner_context']='NEW_DIFFICULTY_DEVELOPMENT_NOT_CONFIRMATORY';write(out/(rid+'.json'),r)
    metric=r.get('metrics') or {};pm=metric.get('positive',{});rel=r.get('reliability',{}).get('positive',{});row={'run_id':rid,'task':tid,'family':wire['metadata']['family_id'],'mechanism':wire['metadata']['mechanism'],'level':wire['metadata']['level'],'method':name,'K':K,'status':r.get('status','EXECUTED'),'SR_open_raw':pm.get('SR_route_open'),'SR_open_adjusted':rel.get('adjusted',{}).get('search'),'SR_proof_adjusted':rel.get('adjusted',{}).get('proof'),'ER_open':pm.get('ER_fact_open'),'opened':r.get('opened'),'seconds':r.get('total_seconds'),'phase1':r.get('phase1_stop'),'phase2':r.get('phase2_stop'),'native_stop':r.get('stop'),'positive_routes':len(ref['positive']['routes']),'truth_complete':ref['positive']['complete'],'negative_state':r.get('observed_support_state')};rows.append(row)
   print(json.dumps({'task':tid,'K':K,'completed':len(rows),'seconds':time.monotonic()-start}),flush=True)
 write(out/'RUNS.json',rows);write(out/'EXECUTION_STATUS.json',{'runs':len(rows),'expected':32*len(NAMES)*5,'seconds':time.monotonic()-start,'formal_confirmatory':False,'source_hash':manifest['source_hash'],'method_families':8,'independent_real_families':0,'model_calls':0,'CI':False});print('complete',len(rows))
if __name__=='__main__':main()

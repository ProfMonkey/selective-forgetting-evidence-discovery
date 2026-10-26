"""Fixed paired runtime acceptance; all strategy/proof outputs checked exactly."""
from pathlib import Path
import sys,os,json,sqlite3,time,hashlib,importlib.util,cProfile,pstats,csv,collections,platform
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from evidence_platform.protocol_r3.core import Fact,digest
from evidence_platform.protocol_r3.baselines import PublicInput,METHODS
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.legacy_bridge import MultiFactBridge
from evidence_platform.protocol_r3.durable_delivery import commit_delivery,package_verified,verify_delivery
from evidence_platform.methods.spindle_scheduling_v3 import SpindleSchedulingV3
from evidence_platform.methods.spindle_rank_aware import SpindleRankAwareSearch
from current_matrix import reference,replay
from current_benchmark import RULES

A=R/'artifacts/runtime-acceptance-20261026';DATA=Path(os.environ.get('BOUNDARY_RUNTIME_DATA',str(R.parent/'runtime-inputs/data/artifacts/closure-20261024/new-benchmark-v2')))
NAMES=['frozen_boundary','optimized_boundary','rank_aware_v1','rank_best']
ORDERS=[[0,1,3,2],[1,2,0,3],[2,3,1,0],[3,0,2,1]]

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def validate_inputs(plan,data):
 for filename,expected in plan['data_files'].items():
  if sha(data/filename)!=expected:raise ValueError('DATA_FILE_HASH_MISMATCH:'+filename)
 for name,expected in plan['corpora'].items():
  if sha(data/(name+'.sqlite'))!=expected:raise ValueError('CORPUS_HASH_MISMATCH:'+name)
def final_integrity(out,rows):
 for row in rows:
  rp=out/row['report']
  if verify_delivery(rp)['status']!='VERIFIED_TERMINAL':raise ValueError('POST_RUN_DELIVERY_CHANGED:'+row['report'])
  if sha(rp.with_suffix('.jsonl'))!=row['log_sha256']:raise ValueError('POST_RUN_LOG_HASH:'+row['report'])
def put(p,value):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('x') as f:json.dump(value,f,indent=2)
def frozen_module():
 path=R/'tests/fixtures/frozen_boundary_v3_91330.py';spec=importlib.util.spec_from_file_location('evidence_platform.methods._frozen_runtime_boundary',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
FROZEN=frozen_module()

def make(name):
 if name=='rank_best':return METHODS['rank_best']()
 bridge=MultiFactBridge('spindle')
 cls=FROZEN.SpindleSchedulingV3 if name=='frozen_boundary' else SpindleSchedulingV3 if name=='optimized_boundary' else SpindleRankAwareSearch
 kwargs=dict(fact_decoder=bridge.decode)
 if name.endswith('boundary'):kwargs['mode']='boundary'
 bridge.native=cls(**kwargs);return bridge

def prepare():
 A.mkdir(parents=True,exist_ok=True);tasks=json.loads((DATA/'TASKS.json').read_text());families=json.loads((DATA/'FAMILIES.json').read_text());m=json.loads((DATA/'MANIFEST.json').read_text());chosen=[]
 for h in ['chain','multiroute','hub','negative']:
  fs=sorted(f['family_id'] for f in families if f['stratum']==h and f['split']=='development' and all(t['complete'] for t in tasks if t['family_id']==f['family_id']))
  chosen+=fs[:2]
 selected=[t for t in tasks if t['family_id'] in chosen];assert len(selected)==24
 plan=dict(scope='ALREADY_EXPOSED_DEVELOPMENT_RUNTIME_DIAGNOSTIC_NOT_NEW_CONFIRMATION',frozen_source_commit='91330f64a16ae0ef3675198112277de3a2b1df99',input_optimization_commit='1ab4405073f59bc7e59bc1027edd8df986a8b431',methods=NAMES,K=[4,8,16,32,64],timed_repetitions=4,warmup_per_method=2,orders=ORDERS,selection='first two sorted complete development families in each stratum; all three variants, no score/time selection',family_ids=chosen,task_ids=[t['task_id'] for t in selected],profile_family_ids=[chosen[i] for i in [0,2,4,6]],same_process_single_worker=True,affinity='first available CPU pinned for whole invocation',timing='unprofiled execute wall includes complete signed logging; delivery and independent replay separately timed; all evidence retained',failure='save original failure and abort, never select successful retries by score',data_files={p.name:sha(p) for p in DATA.glob('*') if p.is_file() and not p.name.endswith('.sqlite')},corpora={name:c['sha256'] for name,c in m['corpora'].items() if name.startswith('development')},freeze_timestamp=time.time(),paired_interval='descriptive per-task paired median wall ratios, stratified family bootstrap 10000 seed2026102612; timing uncertainty only',no_paid_services=True,no_CI=True)
 put(A/'PLAN.json',plan);print('PLAN_FROZEN',sha(A/'PLAN.json'),flush=True)

def profile_category(filename,name):
 if 'spindle_scheduling_v3' in filename or 'frozen_boundary_v3' in filename:
  if name in ['observed_boundary_states','refresh_graph','reach']:return 'boundary_graph'
  if name in ['score','weight']:return 'rrf_scoring'
 if 'spindle_rank_aware.py' in filename and name in ['score','weight']:return 'rrf_scoring'
 if '/json/' in filename or '/json.' in filename or name=='event' and filename.endswith('/access.py') or filename.endswith('/witness.py'):return 'logging_serialization_signature'
 if filename.endswith('/receipts.py') or filename.endswith('/evaluation.py') and name in ['verify_proof','_valid_tree','validate_proof']:return 'proof_validation'
 if filename.endswith('/access.py'):
  if name=='search':return 'retrieval_database'
  if name in ['open','expose_many']:return 'body_access'
 return 'other'

def partition(stats):
 totals=collections.Counter();functions=[]
 for (filename,line,name),(cc,nc,tt,ct,callers) in stats.stats.items():
  category=profile_category(filename,name)
  if filename=='~' and ('sqlite3' in name or 'fsync' in name or 'write' in name or 'read' in name or 'openssl' in name or 'encode' in name):
   allocated=0.
   for caller,detail in callers.items():
    cost=detail[2] if isinstance(detail,tuple) and len(detail)>=3 else 0.;cat=profile_category(caller[0],caller[2]);totals[cat]+=cost;allocated+=cost
   totals['other']+=tt-allocated
  else:totals[category]+=tt
  functions.append(dict(file=filename,line=line,function=name,calls=nc,self_seconds=tt,cumulative_seconds=ct,category=category))
 return dict(totals),sorted(functions,key=lambda r:-r['self_seconds'])

def invariant_for(result,events):
 return dict(opened_sequence=[e['mid'] for e in events if e['kind']=='exposure'],queries=[dict(query=e['query'],ids=e['ids']) for e in events if e['kind']=='retrieval'],candidates=[e['candidates'] for e in events if e['kind']=='phase1_sealed'],metrics=result['metrics'],reliability=result['reliability'],proofs=result['submitted_proofs'],positive_claim=result['positive_claim_observed'],observed_support_state=result['observed_support_state'],opened=result['opened'],retrieval_calls=result['retrieval_calls'],source_metrics=result['source_metrics'])

def run_one(out,t,truth,name,K,rep,phase,profile=False):
 case=out/f"{phase}-{t['task_id']}-{name}-K{K}-r{rep}";case.mkdir(parents=True,exist_ok=False);rp=case/'report.json';pin=case/'registry.json';g=Fact(**t['goal']);ref=reference(t,truth[t['task_id']]);corpus=DATA/(t['corpus']+'.sqlite');db=sqlite3.connect('file:'+str(corpus.resolve())+'?mode=ro',uri=True)
 identity=dict(run_id=case.name,task_id=t['task_id'],method=name,config_hash=digest([name,K,sha(R/'src/evidence_platform/methods/spindle_scheduling_v3.py')]),data_hash=sha(corpus),protocol_hash=sha(A/'PLAN.json'))
 reg=dict(version='public-refutations-1',target_hash=digest([asdict(g)]),rule_fingerprint=RULES.fingerprint,claims=[dict(id='negative-point',scope='point',goals=[asdict(replace(g,polarity=-1))])]);prof=cProfile.Profile() if profile else None
 begin=time.perf_counter()
 if prof:prof.enable()
 result=execute(db,PublicInput(t['task_id'],t['query'],tuple(t['endpoints'])),[g],RULES,make(name),K,0,identity,ref,str(rp.with_suffix('.jsonl')),registry_path=pin,public_refutations=reg,trusted_refutation_hash=digest(reg))
 if prof:prof.disable()
 elapsed=time.perf_counter()-begin;begin=time.perf_counter();commit_delivery(rp.with_suffix('.jsonl'),rp,result);delivery=time.perf_counter()-begin;begin=time.perf_counter();checked=replay(rp,db,ref,pin);audit=time.perf_counter()-begin;db.close()
 assert result['phase1_stop']==result['phase2_stop']=='COMPLETED' and result['opened']<=K
 assert checked['metrics_recomputed'] and len(result['submitted_proofs'])==len(result['receipts'])
 events=[json.loads(s) for s in rp.with_suffix('.jsonl').read_text().splitlines()]
 rp.with_suffix('.jsonl').chmod(0o400)
 invariant=invariant_for(result,events)
 put(case/'INVARIANT.json',invariant)
 row=dict(task_id=t['task_id'],family_id=t['family_id'],stratum=t['stratum'],variant=t['variant'],method=name,K=K,repetition=rep,phase=phase,execute_wall=elapsed,acquisition_seconds=result['acquisition_seconds'],pipeline_seconds=result['total_seconds'],delivery_seconds=delivery,independent_replay_seconds=audit,full_accepted_wall=elapsed+delivery+audit,opened=result['opened'],queries=result['retrieval_calls'],SR=result['reliability']['positive']['adjusted']['search'],ER=result['metrics']['positive'].get('ER_fact_open'),invariant_hash=digest(invariant),log_bytes=rp.with_suffix('.jsonl').stat().st_size,log_events=len(events),log_sha256=result['log_sha256'],report=str(rp.relative_to(out)),budget_ok=True,proofs_verified=True)
 if prof:
  prof.dump_stats(str(case/'PROFILE.pstats'));stats=pstats.Stats(prof);cats,functions=partition(stats);put(case/'PROFILE_FUNCTIONS.json',functions);row['profile_categories']=cats;row['profile_total_self']=stats.total_tt
 put(case/'ROW.json',row);return row,invariant

def main():
 phase=sys.argv[1]
 if phase=='prepare':return prepare()
 plan=json.loads((A/'PLAN.json').read_text());tasks={t['task_id']:t for t in json.loads((DATA/'TASKS.json').read_text())};truth=json.loads((DATA/'TRUTH.json').read_text());selected=[tasks[tid] for tid in plan['task_ids']]
 validate_inputs(plan,DATA)
 if hasattr(os,'sched_getaffinity'):os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 out=A/phase;out.mkdir(exist_ok=False);put(out/'BINDING.json',dict(plan_sha256=sha(A/'PLAN.json'),optimized_source_sha256=sha(R/'src/evidence_platform/methods/spindle_scheduling_v3.py'),frozen_source_sha256=sha(R/'tests/fixtures/frozen_boundary_v3_91330.py'),python=sys.version,platform=platform.platform(),cpu_affinity=list(os.sched_getaffinity(0)),data_manifest_sha256=sha(DATA/'MANIFEST.json'),pid=os.getpid(),start=time.time()))
 rows=[];comparisons=[];start=time.monotonic()
 try:
  if phase=='timing':
   for rep in range(2):
    for name in NAMES:run_one(out,selected[0],truth,name,16,rep,'warmup')
  cases=[t for t in selected if phase=='timing' or t['family_id'] in plan['profile_family_ids']]
  repeats=plan['timed_repetitions'] if phase=='timing' else 1
  for rep in range(repeats):
   for i,t in enumerate(cases):
    for K in plan['K']:
     order=ORDERS[(rep+i+plan['K'].index(K))%4];invariants={}
     for index in order:
      name=NAMES[index];row,invariant=run_one(out,t,truth,name,K,rep,phase,profile=phase!='timing');rows.append(row);invariants[name]=invariant
      with (out/'PROGRESS.jsonl').open('a') as f:f.write(json.dumps(row)+'\n');f.flush();os.fsync(f.fileno())
     assert invariants['frozen_boundary']==invariants['optimized_boundary'],'FROZEN_OPTIMIZED_DIFFERENCE'
     comparisons.append(dict(task_id=t['task_id'],K=K,repetition=rep,exact_equal=True))
    if (i+1)%3==0:print(phase,'repetition',rep+1,'tasks',i+1,'/',len(cases),'runs',len(rows),'seconds',round(time.monotonic()-start,1),flush=True)
  final_integrity(out,rows)
  put(out/'ROWS.json',rows);put(out/'EQUALITY.json',dict(pairs=len(comparisons),all_exact=True,checks=comparisons,fields='opened order, full query results/counts, unique opens, candidate submission, SR/ER/reliability, actual proofs and claims, source metrics'))
  put(out/'COMPLETE.json',dict(runs=len(rows),seconds=time.monotonic()-start,budget_violations=0,proof_errors=0,all_pairs_exact=True))
 except BaseException:
  import traceback
  (out/'FAILURE.txt').write_text(traceback.format_exc());raise

if __name__=='__main__':main()

"""Fresh prospective structured benchmark; never reuses development fixtures.
No natural-language gold or superpopulation claims. No network/model calls.
"""
import sys,json,sqlite3,hashlib,random,time,resource,csv,subprocess,platform
from pathlib import Path
from dataclasses import asdict,replace
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from evidence_platform.protocol_r3.core import Fact,Rules,digest,Proof,Step,assemble
from evidence_platform.protocol_r3.oracle import minimal_routes,minimal_record_supports
from evidence_platform.protocol_r3.access import encode,ExposureGate
from evidence_platform.protocol_r3.baselines import METHODS,PublicInput
from evidence_platform.protocol_r3.legacy_bridge import MultiFactBridge
from evidence_platform.protocol_r3.scoped_formal import sha,source_fingerprint,execute_formal
from evidence_platform.protocol_r3.witness import audit_external
from evidence_platform.protocol_r3.receipts import verify_submission
from evidence_platform.protocol_r3.evaluation import coverage

RULES=Rules(frozenset({'link'}),alias=True,version='scoped-explicit-link-transitive-point-1')
METHOD_NAMES=['direct','association','recursive','spindle','bm25','rrf_public','bfs_observed','multisource_bfs','rank_best']
BUDGETS=[4,8,16,32,64]

def write(path,value):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('x') as f:json.dump(value,f,ensure_ascii=False,indent=2)

def ctor(name):return MultiFactBridge(name) if name in METHOD_NAMES[:4] else METHODS[name]()
def entities(facts):return {e for f in facts for e in (f.subject,f.object)}
def generated_case(family,variant):
 raise RuntimeError('GRAPH_FRAME_USES_DISTINCT_CORE_GENERATOR')

def graph_cases():
 from itertools import combinations,permutations
 rng=random.Random(2026102301);possible=list(combinations(range(7),2));seen=set();produced=0;attempt=0
 while produced<740:
  attempt+=1
  if attempt>100000:raise RuntimeError('FRAME_CAPACITY_EXHAUSTED')
  edges=rng.sample(possible,8)
  def paths(u):return 1 if u==6 else sum(paths(v) for a,v in edges if a==u)
  if paths(0)<2:continue
  mode=produced%10
  if mode==8:edges=[(a,b) for a,b in edges if b!=6]
  signed=[(a,b,1) for a,b in edges]+([(0,6,-1)] if mode in (7,8) else [])
  # Exact isomorphism canonicalization over all five internal vertices, endpoints fixed.
  canonical=None
  for perm in permutations(range(1,6)):
   mapping=dict(enumerate((0,)+perm+(6,)))
   sig=tuple(sorted((mapping[a],mapping[b],p) for a,b,p in signed))
   if canonical is None or sig<canonical:canonical=sig
  signature=digest(canonical)
  if signature in seen:continue
  seen.add(signature);names=['G'+digest(['graph-frame-v1',produced,i])[:20] for i in range(7)]
  facts=[Fact(names[a],'link',names[b],p,0,1,'scoped-formal-point') for a,b,p in signed];rng.shuffle(facts)
  records={f'q{rng.getrandbits(80):020x}':[f] for f in facts}
  if mode==2 and len(records)>1:
   ids=list(records);records[ids[0]].extend(records.pop(ids[1]))
  if mode==0:records[f'dup{rng.getrandbits(80):020x}']=[facts[0]]
  yield produced,signature,Fact(names[0],'link',names[6],1,0,1,'scoped-formal-point'),records,mode
  produced+=1

def prepare(out):
 out.mkdir(parents=True,exist_ok=False);started=time.monotonic()
 order=list(range(740));random.Random(2026102302).shuffle(order)
 split={f:('development' if i<444 else 'validation' if i<592 else 'heldout') for i,f in enumerate(order)}
 allrows=[];truth={};groups={};sources=[];seen_by_split={s:set() for s in ['development','validation','heldout']}
 for family,signature,goal,recs,variant in graph_cases():
   tid=f'graph{family:04}';fs=[f for v in recs.values() for f in v];s=split[family]
   assert len({f.key for f in fs})<=12 and len(recs)<=12
   seen_by_split[s]|=entities(fs);positive=minimal_routes(fs,[goal],RULES);negative=minimal_routes(fs,[replace(goal,polarity=-1)],RULES)
   # Separate engine provenance vs scalar truth; exact equality before any method run.
   for target,routes in [([goal],positive),([replace(goal,polarity=-1)],negative)]:
    proofs,_=assemble(target,fs,{f.key:m for m,v in recs.items() for f in v},RULES)
    assert {frozenset(f.key for f in p.premises) for p in proofs}==set(routes)
   pub={'goals':[asdict(goal)],'query':f'{goal.subject} reaches {goal.object}','endpoints':[goal.subject,goal.object]}
   taskbody={'public':pub,'records':{m:[asdict(f) for f in v] for m,v in recs.items()},'rule_fingerprint':RULES.fingerprint}
   row={'task_id':tid,'family_id':'core-'+signature,'split':s,'variant':variant,'stratum':'random-DAG-core','task_hash':digest(taskbody),'public_hash':digest(pub),'public':pub,'truth_complete':True,'routes_positive':len(positive),'routes_negative':len(negative)}
   allrows.append(row);truth[tid]=taskbody
   groups[tid]={m:'origin:'+digest([asdict(f) for f in v]) for m,v in recs.items()}
   sources.extend((s,tid,m,encode(v)) for m,v in recs.items())
 assert not any(seen_by_split[a]&seen_by_split[b] for a,b in [('development','validation'),('development','heldout'),('validation','heldout')])
 corpora={}
 for splitname in seen_by_split:
  path=out/(splitname+'.sqlite');db=sqlite3.connect(path);db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)');db.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)')
  selected=[(m,text) for s,t,m,text in sources if s==splitname]
  # Background is mathematically disconnected: no shared entities or aliases/conversions.
  for i in range(10000-len(selected)):
   f=Fact(f'BG{splitname}{i}a','link',f'BG{splitname}{i}b',1,0,1,'scoped-formal-point')
   assert not entities([f])&seen_by_split[splitname]
   selected.append((f'background{i:05}',encode([f])))
  random.Random(2026102301).shuffle(selected)
  db.executemany('INSERT INTO bodies VALUES(?,?)',selected);db.executemany('INSERT INTO docs VALUES(?,?)',selected);db.commit();assert db.execute('SELECT count(*) FROM bodies').fetchone()[0]==10000;db.close()
  corpora[splitname]={'path':str(path.resolve()),'sha256':sha(path),'N':10000,'bytes':path.stat().st_size}
 write(out/'TASKS.json',allrows);write(out/'EVALUATOR_TRUTH.json',truth);write(out/'SOURCE_GROUPS.json',groups)
 # Bound rules allow transitivity for this exact declared link type, never generic storage inference.
 write(out/'RULES.json',{'transitive':['link'],'alias':True,'point':[0,1],'context':'scoped-formal-point','fingerprint':RULES.fingerprint,'source':'014 R01/R03/R05/R07/R10-R16; 016 typed-transitivity; final user scoped-execution authority'})
 manifest={'version':'scoped-formal-structured-1','scope':'FIXED_STRUCTURED_BENCHMARK_DESCRIPTIVE','authorization':'USER_FINAL_EXECUTION_20261023','source_kind':'AUTHORED_EXPLICIT_STRUCTURED_FACTS','frame_version':'distinct-signed-DAG-cores-1','family_definition':'Exact canonical directed signed graph, fixed public endpoints, exhaustive 5! internal permutations; each distinct core is one family, not name variants','post_v2_status':'Prospective supplemental graph frame after discovering v2 has no multiroute heldout; methods unchanged; no confirmatory claim or replacement of v2','higher_dependency':'Single procedural generator; independence beyond this conditional finite benchmark not established','source_license':'Authored synthetic structured facts, no imported third-party text; internal use authorized by user; no root repository LICENSE found, public redistribution license NOT_ASSIGNED','budgets':BUDGETS,'primary_K':16,'deterministic_seeds':[0],'random_seeds_reserved':[2026102303,2026102304,2026102305],'random_method_count':0,'random_repetitions':'NOT_APPLICABLE: all nine admitted implementations ignore seeds; no fictitious independent replications','methods':METHOD_NAMES,'rule_fingerprint':RULES.fingerprint,'tasks':allrows,'corpora':corpora,'source_fingerprint':source_fingerprint(ROOT),'runner_sha256':sha(__file__),'truth_sha256':sha(out/'EVALUATOR_TRUTH.json'),'groups_sha256':sha(out/'SOURCE_GROUPS.json'),'preflight_passed':True,'inference':'DESCRIPTIVE_ONLY_NO_P_OR_CI','family_count':740,'independent_sampled_family_count':None,'counts':{s:sum(r['split']==s for r in allrows) for s in seen_by_split},'target1200_status':'NOT_COMPLETED: this new 740-task prospective structured subunit is separate; natural/public/stress/OOD layers remain required, not deleted','strong_published_baseline_admission':'NOT_MET: RRF is a verified formula adaptation; graph methods standard baselines, not trained SOTA','whole_protocol_frozen':False,'freeze_time_utc':__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'preflight':{'exact_truth_crosscheck_tasks':740,'canonical_core_signatures_unique':740,'split_family_leakage':0,'split_entity_leakage':0,'all_N':10000,'truth_partition':'Each task entity set disjoint; no cross-component inference possible under typed rules; scalar enumeration exhausts each full <=12-fact core including distractors. All other corpus components disconnected.'},'environment':{'python':sys.version,'platform':platform.platform(),'cpu_count':__import__('os').cpu_count(),'cgroup_memory_max':Path('/sys/fs/cgroup/memory.max').read_text().strip()},'preparation_seconds':time.monotonic()-started}
 write(out/'FROZEN_MANIFEST.json',manifest);write(out/'FROZEN_MANIFEST.sha256.json',{'sha256':sha(out/'FROZEN_MANIFEST.json'),'core_digest':digest(manifest)})
 print(json.dumps({'prepared':manifest['counts'],'family_count':740,'seconds':manifest['preparation_seconds']}))

def load_reference(task,truth,groups):
 body=truth[task['task_id']];assert digest(body)==task['task_hash']
 records={m:[Fact(**f) for f in v] for m,v in body['records'].items()};goals=[Fact(**g) for g in task['public']['goals']];fs=[f for v in records.values() for f in v]
 def one(gs):
  routes=minimal_routes(fs,gs,RULES);supports=minimal_record_supports(records,gs,RULES)
  return {'routes':routes,'ids':set().union(*supports) if supports else set(),'complete':True}
 ref={'split':'heldout','task_hash':task['task_hash'],'records':records,'groups':groups[task['task_id']],'positive':one(goals),'negative':one([replace(goals[0],polarity=-1)])}
 neg=[replace(goals[0],polarity=-1)]
 registry={'version':'public-refutations-1','target_hash':digest([asdict(g) for g in goals]),'rule_fingerprint':RULES.fingerprint,'claims':[{'id':'explicit-point-counterclaim','scope':'point','goals':[asdict(f) for f in neg]}]}
 return goals,ref,registry

def run(out,smoke=False):
 manifest=json.loads((out/'FROZEN_MANIFEST.json').read_text());pin=json.loads((out/'FROZEN_MANIFEST.sha256.json').read_text());assert sha(out/'FROZEN_MANIFEST.json')==pin['sha256']
 assert sha(__file__)==manifest['runner_sha256'];assert sha(out/'EVALUATOR_TRUTH.json')==manifest['truth_sha256'];assert sha(out/'SOURCE_GROUPS.json')==manifest['groups_sha256']
 truth=json.loads((out/'EVALUATOR_TRUTH.json').read_text());groups=json.loads((out/'SOURCE_GROUPS.json').read_text());runroot=out/'formal-runs';runroot.mkdir(exist_ok=True)
 dbpath=manifest['corpora']['heldout']['path'];db=sqlite3.connect('file:'+dbpath+'?mode=ro',uri=True)
 tasks=[r for r in manifest['tasks'] if r['split']=='heldout'];completed=0;beg=time.monotonic()
 for task in tasks:
  goals,reference,negative=load_reference(task,truth,groups)
  for method in manifest['methods']:
   for K in manifest['budgets']:
    rid=f'{task["task_id"]}-{method}-K{K}-seed0';dest=runroot/(rid+'.json')
    if dest.exists():continue
    if smoke and completed>=2:return
    public=PublicInput(task['task_id'],task['public']['query'],tuple(task['public']['endpoints']))
    conf={'method':method,'K':K,'seed':0,'shared_phase2':'actual-common-assembler-as-method-component; evaluator never repairs submissions','native_parameters':{'adapter':'r3-all-facts-v2' if method in METHOD_NAMES[:4] else 'r3-standard-observed-graph-1','policy':method,'bridge_priority':0 if method=='spindle' else None},'information_tier':'L','models':None,'native_limit':'preserved','common_phase_seconds':120,'max_queries':200}
    identity={'task_id':task['task_id'],'run_id':rid,'method':method,'config_hash':digest(conf),'protocol_hash':digest(manifest),'data_hash':sha(dbpath)}
    log=runroot/(rid+'.jsonl')
    if log.exists():
     # Never replace an interrupted attempt. Its paired retry is separately named.
     attempt=1
     while (runroot/(rid+f'-attempt{attempt}.jsonl')).exists():attempt+=1
     rid+=f'-attempt{attempt}';identity['run_id']=rid;log=runroot/(rid+'.jsonl');dest=runroot/(rid+'.json')
    result=execute_formal(db,public,goals,RULES,ctor(method),K,0,identity,reference,str(log),manifest=manifest,root=ROOT,data_path=dbpath,registry_path=runroot/'trusted-runner-registry'/(rid+'.json'),public_refutations=negative,trusted_refutation_hash=digest(negative))
    result.update(actual_configuration=conf,family_id=task['family_id'],split='heldout',first_attempt=not '-attempt' in rid,rss_process_highwater_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
    write(dest,result);completed+=1
    if completed%25==0:print(json.dumps({'completed_this_call':completed,'seconds':time.monotonic()-beg}),flush=True)
 print(json.dumps({'completed_this_call':completed,'seconds':time.monotonic()-beg}))

def replay(out):
 manifest=json.loads((out/'FROZEN_MANIFEST.json').read_text());truth=json.loads((out/'EVALUATOR_TRUTH.json').read_text());groups=json.loads((out/'SOURCE_GROUPS.json').read_text());tasks={r['task_id']:r for r in manifest['tasks']};rows=[];counts={'runs':0,'signatures':0,'proofs':0,'ledgers':0,'metric_recomputations':0}
 db=sqlite3.connect('file:'+manifest['corpora']['heldout']['path']+'?mode=ro',uri=True)
 def tree(w):return Step(Fact(**w['conclusion']),w['rule'],tuple(tree(c) for c in w['children']))
 for path in sorted((out/'formal-runs').glob('*.json')):
  report=json.loads(path.read_text());rid=report['identity']['run_id'];log=path.with_suffix('.jsonl');events=[json.loads(x) for x in log.read_text().splitlines()];assert sha(log)==report['log_sha256'];task=tasks[report['identity']['task_id']];goals,ref,negative=load_reference(task,truth,groups)
  reg=json.loads((out/'formal-runs/trusted-runner-registry'/(rid+'.json')).read_text());audit=audit_external(events,**report['checkpoints'],trusted_public_key=reg['public_key'],expected_identity=report['identity']);assert audit['assembly_log_trusted'];counts['signatures']+=1
  gate=ExposureGate(db,report['K']);gate.events=events
  for ev in events:
   if ev['kind']=='exposure':
    assert ev['phase']=='acquisition';assert db.execute('SELECT text FROM bodies WHERE mid=?',(ev['mid'],)).fetchone()[0][ev['start']:ev['end']]==ev['content'];gate.opened.add(ev['mid']);gate.contents.setdefault(ev['mid'],[]).append(ev)
    for line in ev['content'].splitlines():
     f=Fact(**json.loads(line));gate.facts[f.key]=f;gate.sources.setdefault(f.key,set()).add(ev['mid'])
   if ev['kind']=='phase1_sealed':gate.candidates=set(ev['candidates'])
  assert len(gate.opened)<=report['K'] and gate.candidates<=gate.opened and gate.verify_log();counts['ledgers']+=1
  assert [p for e in events if e['kind']=='proof_submission' for p in e['proofs']]==report['submitted_proofs']
  proofs=[]
  for wire,receipt in zip(report['submitted_proofs'],report['receipts']):
   p=Proof(tuple(Fact(**g) for g in wire['goals']),tuple(Fact(**f) for f in wire['premises']),wire['source_for_fact'],tuple(tree(s) for s in wire['roots']),wire['rule_fingerprint']);v=verify_submission(p,receipt,gate,p.goals,RULES,ref['records']);assert v.supported and v.minimal_fact;proofs.append(p);counts['proofs']+=1
  for polarity,target in [('positive',goals),('negative',[replace(goals[0],polarity=-1)])]:
   m=coverage(gate,[p for p in proofs if p.goals==tuple(target)],target,RULES,ref[polarity]['routes'],record_truth=ref['records'])
   for k,v in m.items():
    if k.startswith(('ER_','SR_')):assert v==report['metrics'][polarity].get(k),(rid,k,v,report['metrics'][polarity])
   counts['metric_recomputations']+=1
  positive=report['metrics']['positive'];negative_m=report['metrics']['negative']
  rows.append({'run_id':rid,'task':task['task_id'],'family':task['family_id'],'method':report['identity']['method'],'K':report['K'],'seed':0,'SR_route_proof':positive['SR_route_proof'],'ER_fact_proof':positive['ER_fact_proof'],'SR_route_open':positive['SR_route_open'],'negative_SR_route_proof':negative_m['SR_route_proof'],'opened':report['opened'],'retrieval_calls':report['retrieval_calls'],'seconds':report['total_seconds'],'phase1':report['phase1_stop'],'phase2':report['phase2_stop'],'native_stop':report['stop'],'proof_count':len(proofs),'observed_support_state':report['observed_support_state'],'reference_state':report['reference_state']});counts['runs']+=1
 write(out/'INDEPENDENT_REPLAY.json',counts);write(out/'RUN_RESULTS.json',rows)
 with (out/'metrics.csv').open('x',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 summary=[]
 for method in METHOD_NAMES:
  for K in BUDGETS:
   rs=[r for r in rows if r['method']==method and r['K']==K]
   if not rs:continue
   valid=[r for r in rs if r['SR_route_proof'] is not None]
   summary.append({'method':method,'K':K,'runs':len(rs),'positive_denominator':len(valid),'positive_empty_truth_tasks':len(rs)-len(valid),'SR_route_proof':sum(r['SR_route_proof'] for r in valid)/len(valid) if valid else None,'ER_fact_proof':sum(r['ER_fact_proof'] for r in valid)/len(valid) if valid else None,'mean_opened':sum(r['opened'] for r in rs)/len(rs),'mean_seconds':sum(r['seconds'] for r in rs)/len(rs),'method_failures':sum(r['phase1']!='COMPLETED' or r['phase2']!='COMPLETED' for r in rs),'negative_FPR':sum(r['observed_support_state'] in ('SUPPORT_ONLY','CONFLICT') for r in rs if r['reference_state'] in ('NEITHER','REFUTE_ONLY'))/sum(r['reference_state'] in ('NEITHER','REFUTE_ONLY') for r in rs)})
 write(out/'DESCRIPTIVE_SUMMARY.json',{'status':'FORMAL_SCOPED_FIXED_BENCHMARK_DESCRIPTIVE','rows':summary,'CI':None,'p_values':None,'reason':'Distinct graph-core families but one procedural generator; sampling validity and CI calibration not established. Descriptive only, no significance/winner/generality claim.','expected_runs':sum(t['split']=='heldout' for t in manifest['tasks'])*len(manifest['methods'])*len(manifest['budgets']),'actual_runs':len(rows),'full1200_matrix':'NOT_RUN','source_license':'Authored structured synthetic facts, no imported text','model_calls':0})
 print(json.dumps(counts))

if __name__=='__main__':
 action=sys.argv[1];out=Path(sys.argv[2]).resolve()
 if action=='prepare':prepare(out)
 elif action=='smoke':run(out,True)
 elif action=='run':run(out)
 elif action=='replay':replay(out)
 else:raise ValueError(action)

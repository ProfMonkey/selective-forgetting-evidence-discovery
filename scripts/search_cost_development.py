"""One frozen single-factor candidate, existing development only, full durable evidence."""
from pathlib import Path
import sys,os,json,time,hashlib,sqlite3,traceback,collections,concurrent.futures,multiprocessing,resource
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from evidence_platform.protocol_r3.core import Fact,digest
from evidence_platform.protocol_r3.baselines import PublicInput,METHODS
from evidence_platform.protocol_r3.legacy_bridge import MultiFactBridge
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.durable_delivery import commit_delivery,verify_delivery,package_verified
from evidence_platform.methods.spindle_rank_aware import SpindleRankAwareSearch
from evidence_platform.methods.spindle_scheduling_v3 import SpindleSchedulingV3
from evidence_platform.methods.spindle_shared_credit import SpindleSharedCreditSearch
from current_matrix import reference,replay
from current_benchmark import RULES
from search_cost_diagnose import DATA,OUT,OLD,write,cost_one
from spindle_three_v3_trace_audit import audit as boundary_audit

CONFIG=R/'configs/search-cost-shared-credit-20261027'
RUN=OUT/'development-attempt0'
NAMES=['spindle_boundary_priority_v3','spindle_rank_aware_v1','rank_best','spindle_shared_credit_v1']
ORDERS=[[0,1,3,2],[1,2,0,3],[2,3,1,0],[3,0,2,1]]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def validate(plan):
    for path,h in plan['source_hashes'].items():
        if sha(R/path)!=h:raise ValueError('SOURCE_HASH_MISMATCH:'+path)
    for path,h in plan['data_hashes'].items():
        if sha(DATA/path)!=h:raise ValueError('DATA_HASH_MISMATCH:'+path)
def make(name):
    if name=='rank_best':return METHODS['rank_best']()
    b=MultiFactBridge('spindle')
    if name=='spindle_boundary_priority_v3':b.native=SpindleSchedulingV3(mode='boundary',fact_decoder=b.decode)
    elif name=='spindle_rank_aware_v1':b.native=SpindleRankAwareSearch(fact_decoder=b.decode)
    elif name=='spindle_shared_credit_v1':b.native=SpindleSharedCreditSearch(fact_decoder=b.decode)
    else:raise ValueError(name)
    return b
class Reader:
    def __init__(self,root):self.root=root
    def read(self,path):return (self.root/path).read_bytes()

def prepare():
    CONFIG.mkdir(exist_ok=False,parents=True)
    prior=json.loads((R/'configs/spindle-three-v3-20261026/FROZEN_PLAN.json').read_text())
    tasks={t['task_id']:t for t in json.loads((DATA/'TASKS.json').read_text())}
    assert len(prior['task_ids'])==720 and all(tasks[t]['split']=='development' for t in prior['task_ids'])
    files=[p for p in (R/'src').rglob('*.py')]+[Path(__file__),R/'scripts/search_cost_diagnose.py',R/'scripts/search_cost_branch_credit.py',R/'scripts/search_cost_components.py']
    manifest=json.loads((DATA/'MANIFEST.json').read_text());data={n:sha(DATA/n) for n in ['TASKS.json','FAMILIES.json','TRUTH.json','MANIFEST.json','SPEC.json']}
    for name,record in manifest['corpora'].items():
        if name.startswith('development-'):
            assert sha(DATA/(name+'.sqlite'))==record['sha256'];data[name+'.sqlite']=record['sha256']
    hypotheses=[dict(id='H1',factor='first-page admission cadence for newly discovered branches',rule='seed endpoints unchanged; admit at most one new branch every second body selection, immediate fallback if no candidates',evidence='K16 v1: 6.42/10.92 queries return zero novel IDs; unknown future query yield cannot be certified before retrieval',decision='NOT_IMPLEMENTED: indirect quality basis and querying more is not the dominant measured cost'),dict(id='H2',factor='fairness last-service credit only',rule='after a legal shared body open, set last-service turn for all already-returned branches supporting that candidate; preserve origin opens/stale, RRF, retrieval and guards',evidence='K16 v1 17/82 fair turns force a branch already served through shared bodies; credit correction changes 12 one-step selections',decision='SELECTED: observed-only actionable debt-accounting mechanism, no new threshold'),dict(id='H3',factor='candidate score recomputation schedule only',rule='event-driven exact RRF refresh and per-query/global priority queues; preserve exact scoring and tie order',evidence='K16 approximately 119 RRF calls per 14.46 opens, but score anchor is under 0.2% of profiled time',decision='NOT_IMPLEMENTED: limited measured upside; implementation efficiency rather than a new search-policy contribution')]
    write(CONFIG/'HYPOTHESES.json',dict(scope='DEVELOPMENT_ONLY_NOT_CONFIRMATION',hypotheses=hypotheses,rejected_shortcut='An observed single proof is not all reference routes. Offline all-route completion is not an online stopping oracle.'))
    plan=dict(status='FROZEN_BEFORE_CANDIDATE_RESULTS',parent_commit='3804bb7c05f110b9c13a87121fb5e13d8c2efe08',branch='work/search-cost-shared-credit-20261027',scope='EXISTING_EXPOSED_DEVELOPMENT_ONLY',task_ids=prior['task_ids'],K=[4,8,16,32,64],seed=0,repetitions=1,methods=NAMES,method_order=ORDERS,order_index='(sorted family index + variant + K index) modulo 4',workers=4,cpu_affinity='one distinct allowed CPU per worker, first four available; all paired methods in same family worker',resource_budget=dict(planned_cells=14400,max_workers=4,existing_phase_deadlines_seconds=120,max_total_wall_seconds=7200,max_output_bytes=6*1024**3,paid_calls=0),parameters=dict(rrf_constant=60,fairness_interval=4,page_size=20,max_queries=200,max_depth=32,max_offset=1000,adaptive_hub=False,boundary_weight=1.5),single_factor='fairness service accounting for opened multi-query candidates only',selection=dict(K16_SR_strictly_above_v1=True,K4_max_SR_decline=.02,K8_max_SR_decline=.02,subgroup_max_SR_decline=.10,subgroup_K=[4,8,16,32,64],subgroups=prior['subgroups'],empty_positive_reference='NA, never zero; report negative metrics separately; no positive SR test is possible in an empty subgroup',rank=['K16_SR_desc','K8_SR_desc','K16_queries_asc'],failure='retain_v1; no parameter retries or alternative candidate after results'),source_hashes={str(p.relative_to(R)):sha(p) for p in files},data_hashes=data,diagnostic_hashes={n:sha(OUT/n) for n in ['DIAGNOSTIC_TASKS.json','DIAGNOSTIC_SUMMARY.json','COMPONENT_SUMMARY.json','BRANCH_CREDIT_RECHECK.json']},family_cluster_analysis=dict(repetitions_not_independent=True,stratified_bootstrap=10000,seed=2026102703,scope='descriptive development differences only'),formal_definitions='unchanged existing SR_route_open/ER_fact_open/typed facts/independent proof verification',no_CI=True,no_PR_or_merge=True,no_paid_services=True,created_at=time.time())
    write(CONFIG/'FROZEN_PLAN.json',plan);print('FROZEN',sha(CONFIG/'FROZEN_PLAN.json'),flush=True)

def affinity_init():
    cpus=sorted(os.sched_getaffinity(0))[:4];slot=(multiprocessing.current_process()._identity[0]-1)%len(cpus);os.sched_setaffinity(0,{cpus[slot]})
def family_worker(arg):
    index,family=arg;plan=json.loads((CONFIG/'FROZEN_PLAN.json').read_text());validate(plan)
    all_tasks=json.loads((DATA/'TASKS.json').read_text());tasks=sorted([t for t in all_tasks if t['family_id']==family and t['task_id'] in plan['task_ids']],key=lambda t:t['variant']);assert len(tasks)==3
    truth=json.loads((DATA/'TRUTH.json').read_text());root=RUN/'runs'/family;root.mkdir(parents=True,exist_ok=False);rows=[];begin=time.monotonic()
    try:
        for t in tasks:
            assert t['split']=='development'
            for j,K in enumerate(plan['K']):
                order=ORDERS[(index+t['variant']+j)%4]
                for method_index in order:
                    name=NAMES[method_index];cell='devcredit-'+digest([t['task_id'],name,K,0])[:28]
                    base=dict(run_id=cell,task_id=t['task_id'],family_id=family,stratum=t['stratum'],variant=t['variant'],method=name,K=K,seed=0,split='development',cpu_affinity=list(os.sched_getaffinity(0)))
                    if not t['complete']:
                        rows.append({**base,'status':'NOT_APPLICABLE_UNKNOWN_TIME','SR':None,'ER':None});continue
                    case=root/cell;case.mkdir();rp=case/'report.json';pin=case/'registry.json';corpus=DATA/(t['corpus']+'.sqlite');db=sqlite3.connect('file:'+str(corpus.resolve())+'?mode=ro',uri=True)
                    g=Fact(**t['goal']);ref=reference(t,truth[t['task_id']]);identity=dict(run_id=cell,task_id=t['task_id'],method=name,config_hash=digest([name,plan['source_hashes'],plan['parameters']]),data_hash=sha(corpus),protocol_hash=sha(CONFIG/'FROZEN_PLAN.json'))
                    registry=dict(version='public-refutations-1',target_hash=digest([asdict(g)]),rule_fingerprint=RULES.fingerprint,claims=[dict(id='negative-point',scope='point',goals=[asdict(replace(g,polarity=-1))])])
                    write(case/'REGISTRATION.json',base);start=time.perf_counter()
                    result=execute(db,PublicInput(t['task_id'],t['query'],tuple(t['endpoints'])),[g],RULES,make(name),K,0,identity,ref,str(rp.with_suffix('.jsonl')),registry_path=pin,public_refutations=registry,trusted_refutation_hash=digest(registry))
                    elapsed=time.perf_counter()-start;start=time.perf_counter();commit_delivery(rp.with_suffix('.jsonl'),rp,result);delivery=time.perf_counter()-start
                    assert result['phase1_stop']==result['phase2_stop']=='COMPLETED' and result['paid_model_calls']==0
                    checked=replay(rp,db,ref,pin);assert checked['metrics_recomputed'];db.close()
                    rp.with_suffix('.jsonl').chmod(0o400)
                    costs=cost_one(rp,truth[t['task_id']],t);write(case/'COST.json',costs)
                    if name=='spindle_boundary_priority_v3':boundary_audit(Reader(root),dict(run_id=cell,K=K,opened=result['opened']))
                    actual=[json.loads(line) for line in rp.with_suffix('.jsonl').read_text().splitlines()];assert not any(e['kind'] in ['ACCESS_VIOLATION','BODY_LIMIT'] for e in actual)
                    row={**base,'status':'EXECUTED_REPLAYED','SR':result['reliability']['positive']['adjusted']['search'],'ER':result['metrics']['positive']['ER_fact_open'],'proof_SR':result['reliability']['positive']['adjusted']['proof'],'negative_SR':result['metrics']['negative'].get('SR_route_open'),'negative_ER':result['metrics']['negative'].get('ER_fact_open'),'negative_proof_SR':result['metrics']['negative'].get('SR_route_proof'),'execute_wall':elapsed,'acquisition_seconds':result['acquisition_seconds'],'pipeline_seconds':result['total_seconds'],'delivery_seconds':delivery,'full_validation_wall':time.perf_counter()-start+elapsed,'opened':result['opened'],'queries':result['retrieval_calls'],'counts':costs['counts'],'stop':result['stop'],'proofs':len(result['submitted_proofs']),'positive_claim':result['positive_claim_observed'],'log_sha256':result['log_sha256'],'report':str(rp.relative_to(RUN)),'independent_replay':checked}
                    rows.append(row)
        for row in rows:
            if row['status']=='EXECUTED_REPLAYED':assert verify_delivery(RUN/row['report'])['status']=='VERIFIED_TERMINAL'
        write(root/'ROWS.json',rows);validate(plan)
        inventory={str(p.relative_to(root)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in root.rglob('*') if p.is_file()};write(root/'INVENTORY.json',inventory)
        receipt=package_verified(RUN/'raw'/(family+'.zip'),{str(p.relative_to(root)):p for p in root.rglob('*') if p.is_file()})
        write(RUN/'rows'/(family+'.json'),rows)
        return dict(family=family,rows=len(rows),executed=sum(x['status']=='EXECUTED_REPLAYED' for x in rows),seconds=time.monotonic()-begin,archive=receipt,raw_bytes=sum(x['bytes'] for x in inventory.values()),peak_worker_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
    except BaseException:
        (root/'FAILURE.txt').write_text(traceback.format_exc());write(root/'PARTIAL_ROWS.json',rows);raise

def run():
    plan=json.loads((CONFIG/'FROZEN_PLAN.json').read_text());validate(plan);binding=json.loads((CONFIG/'CODE_COMMIT.json').read_text());assert binding['frozen_plan_sha256']==sha(CONFIG/'FROZEN_PLAN.json')
    RUN.mkdir(parents=True,exist_ok=False)
    for name in ['raw','rows','runs']:(RUN/name).mkdir()
    tasks=[t for t in json.loads((DATA/'TASKS.json').read_text()) if t['task_id'] in plan['task_ids']];families=sorted({t['family_id'] for t in tasks});assert len(families)==240
    write(RUN/'EXECUTION.json',dict(plan_sha256=sha(CONFIG/'FROZEN_PLAN.json'),code_binding=binding,workers=4,cpus=sorted(os.sched_getaffinity(0)),started=time.time(),thread_env={n:os.environ.get(n) for n in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS']}))
    begin=time.monotonic();completed=[]
    try:
        with concurrent.futures.ProcessPoolExecutor(max_workers=4,initializer=affinity_init) as pool:
            futures={pool.submit(family_worker,x):x for x in enumerate(families)}
            for future in concurrent.futures.as_completed(futures):
                result=future.result();completed.append(result)
                with (RUN/'PROGRESS.jsonl').open('a') as f:f.write(json.dumps(result)+'\n');f.flush();os.fsync(f.fileno())
                if len(completed)%10==0:print('FAMILIES',len(completed),'/240','seconds',round(time.monotonic()-begin,1),flush=True)
                if time.monotonic()-begin>plan['resource_budget']['max_total_wall_seconds']:raise RuntimeError('RESOURCE_WALL_BUDGET')
                if sum(x['raw_bytes']+x['archive']['bytes'] for x in completed)>plan['resource_budget']['max_output_bytes']:raise RuntimeError('RESOURCE_OUTPUT_BUDGET')
        validate(plan);rows=[x for f in families for x in json.loads((RUN/'rows'/(f+'.json')).read_text())];assert len(rows)==14400
        for row in rows:
            if row['status']=='EXECUTED_REPLAYED':assert verify_delivery(RUN/row['report'])['status']=='VERIFIED_TERMINAL'
        write(RUN/'ROWS.json',rows);write(RUN/'COMPLETE.json',dict(planned=len(rows),executed=sum(x['status']=='EXECUTED_REPLAYED' for x in rows),not_applicable=sum(x['status']=='NOT_APPLICABLE_UNKNOWN_TIME' for x in rows),failures=0,seconds=time.monotonic()-begin,all_post_run_deliveries_verified=True,source_and_data_unchanged=True,families=completed))
        print('COMPLETE',len(rows),'seconds',time.monotonic()-begin,flush=True)
    except BaseException:
        (RUN/'FAILURE.txt').write_text(traceback.format_exc());raise
if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='run':run()
    else:raise ValueError('COMMAND')

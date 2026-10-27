"""Frozen exposed-development runtime study; never a confirmation analysis."""
from pathlib import Path
import sys, os, json, time, sqlite3, cProfile, pstats, platform, hashlib, traceback
from dataclasses import asdict, replace

R = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(R/'src'), str(R/'scripts')]
import boundary_v3_runtime_acceptance as h
from search_cost_components import SpanMeter, install
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.core import Fact, digest
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.durable_delivery import commit_delivery
from current_matrix import reference, replay
from current_benchmark import RULES

OUT = R/'artifacts/search-runtime-modes-20261027'
DATA = R.parent/'cost-data'
METHODS = ['optimized_boundary', 'rank_aware_v1', 'rank_best', 'lossless_boundary']
MODES = ['audit', 'batch', 'memory']
PLAN = OUT/'PLAN_V2.json'

def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as f: json.dump(value, f, indent=2)

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    old = json.loads((R.parent/'cost-original-evidence/extracted/PLAN.json').read_text())
    tasks = json.loads((DATA/'TASKS.json').read_text())
    selected = [t for t in tasks if t['task_id'] in old['task_ids']]
    assert len(selected) == 24 and all(t['split']=='development' and t['complete'] for t in selected)
    files = [p for p in (R/'src').rglob('*.py')] + [Path(__file__)]
    plan = dict(base_commit='5017d4a2743a5d9ad6aa6784bb5e742db4c28c69',
        scope='EXPOSED_DEVELOPMENT_RUNTIME_ONLY_NO_GENERALIZATION', task_ids=old['task_ids'],
        families=sorted({t['family_id'] for t in selected}), K=[4,8,16,32,64],
        methods=METHODS, modes=MODES, seed=0, repetitions=4, warmups=2,
        order='rotate 12 method/mode cells by task+budget; reverse on odd repetition; single pinned worker',
        batch_events=32, memory_flush='signed acquisition and terminal checkpoints',
        audit='unchanged original ExposureGate event fsync',
        resource=dict(max_wall_seconds=7200,max_output_bytes=6*1024**3,workers=1,paid_calls=0),
        gate='all events/queries/opens/proofs/metrics/stops/permissions identical within method across modes',
        hypothesis='logging system efficiency only, no new search policy',
        B_class='NOT_AUTHORIZED_NOT_IMPLEMENTED', source_hashes={str(p.relative_to(R)):sha(p) for p in files},
        data_hashes={p.name:sha(p) for p in DATA.iterdir() if p.is_file()},
        timing='exclusive span profile separate from uninstrumented paired execute; assembly and reference scoring public evaluator; commit delivery and replay separate',
        intervals='family paired differences; descriptive only; cluster bootstrap seed2026102704 10000',
        freeze_utc=time.time())
    put(PLAN,plan)
    print('FROZEN',sha(PLAN),flush=True)

def validate(plan):
    for name,expected in plan['source_hashes'].items(): assert sha(R/name)==expected, name
    for name,expected in plan['data_hashes'].items(): assert sha(DATA/name)==expected, name

def run_cell(out,t,truth,name,mode,K,rep,profile=False):
    case=out/f"{t['task_id']}-{name}-{mode}-K{K}-r{rep}"
    case.mkdir(exist_ok=False,parents=True)
    rp=case/'report.json';pin=case/'registry.json';log=case/'report.jsonl'
    corpus=DATA/(t['corpus']+'.sqlite')
    db=sqlite3.connect('file:'+str(corpus.resolve())+'?mode=ro',uri=True)
    g=Fact(**t['goal']);ref=reference(t,truth[t['task_id']])
    identity=dict(run_id=case.name,task_id=t['task_id'],method=name,config_hash=digest([name,mode,K]),data_hash=sha(corpus),protocol_hash=sha(PLAN))
    reg=dict(version='public-refutations-1',target_hash=digest([asdict(g)]),rule_fingerprint=RULES.fingerprint,claims=[dict(id='negative-point',scope='point',goals=[asdict(replace(g,polarity=-1))])])
    if name=='lossless_boundary':
        from evidence_platform.methods.spindle_lossless_rrf import SpindleLosslessRRF
        from evidence_platform.protocol_r3.legacy_bridge import MultiFactBridge
        method=MultiFactBridge('spindle');method.native=SpindleLosslessRRF(mode='boundary',fact_decoder=method.decode)
    else:method=h.make(name)
    meter=SpanMeter();undo=[];prof=cProfile.Profile() if profile else None
    if profile:
        undo=install(meter)
        from evidence_platform.protocol_r3 import performance_log
        for obj,attr in [(performance_log.PerformanceExposureGate,'event'),(performance_log.PerformanceExposureGate,'flush_checkpoint')]:
            fn=getattr(obj,attr);undo.append((obj,attr,fn));setattr(obj,attr,meter.wrap('audit_recording_and_IO_exclusive',fn))
        fn=performance_log.digest;undo.append((performance_log,'digest',fn))
        performance_log.digest=meter.wrap('log_serialization_hash_exclusive',fn,lambda:'audit_recording_and_IO_exclusive' in meter.stack)
        method.run=meter.wrap('search_core_exclusive',method.run)
        prof.enable();meter.start()
    start=time.perf_counter()
    try:
        result=execute(db,PublicInput(t['task_id'],t['query'],tuple(t['endpoints'])),[g],RULES,method,K,0,identity,ref,str(log),registry_path=pin,public_refutations=reg,trusted_refutation_hash=digest(reg),performance_mode=mode)
    finally:
        elapsed=time.perf_counter()-start
        if profile:
            meter.stop();prof.disable()
            for obj,attr,fn in reversed(undo):setattr(obj,attr,fn)
            prof.dump_stats(str(case/'PROFILE.pstats'))
    start=time.perf_counter();commit_delivery(log,rp,result);delivery=time.perf_counter()-start
    start=time.perf_counter();checked=replay(rp,db,ref,pin);replay_seconds=time.perf_counter()-start;db.close()
    assert checked['metrics_recomputed'] and result['phase1_stop']==result['phase2_stop']=='COMPLETED'
    events=[json.loads(x) for x in log.read_text().splitlines()]
    assert not any(e['kind'] in ('ACCESS_VIOLATION','BODY_LIMIT') for e in events)
    invariant=h.invariant_for(result,events)
    invariant.update(events=events,stop=result['stop'],phase1_stop=result['phase1_stop'],phase2_stop=result['phase2_stop'],verdicts=result['verdicts'],receipts=result['receipts'])
    put(case/'INVARIANT.json',invariant)
    row=dict(task_id=t['task_id'],family_id=t['family_id'],stratum=t['stratum'],variant=t['variant'],method=name,mode=mode,K=K,repetition=rep,execute_seconds=elapsed,delivery_seconds=delivery,replay_seconds=replay_seconds,SR=result['reliability']['positive']['adjusted']['search'],ER=result['metrics']['positive'].get('ER_fact_open'),opened=result['opened'],queries=result['retrieval_calls'],log_bytes=log.stat().st_size,log_sha256=sha(log),invariant_hash=digest(invariant),report=str(rp.relative_to(OUT)),independent_replay=checked)
    if profile:
        row.update(exclusive_seconds=dict(meter.totals),span_calls=dict(meter.calls),span_elapsed=meter.elapsed)
        cats,functions=h.partition(pstats.Stats(prof));put(case/'PROFILE_FUNCTIONS.json',functions)
        row['profile_self_categories']=cats
    put(case/'ROW.json',row)
    return row

def run(phase):
    plan=json.loads(PLAN.read_text());validate(plan)
    if hasattr(os,'sched_getaffinity'):os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    out=OUT/phase;out.mkdir(exist_ok=False)
    put(out/'ENVIRONMENT.json',dict(python=sys.version,platform=platform.platform(),affinity=list(os.sched_getaffinity(0)),pid=os.getpid(),plan_sha256=sha(PLAN)))
    tasks={t['task_id']:t for t in json.loads((DATA/'TASKS.json').read_text())}
    truth=json.loads((DATA/'TRUTH.json').read_text());rows=[];pairs={}
    try:
        if phase=='timing':
            t=tasks[plan['task_ids'][0]]
            for rep in range(plan['warmups']):
                for name in METHODS:
                    for mode in MODES:run_cell(out/'warmup',t,truth,name,mode,16,rep)
        reps=range(plan['repetitions']) if phase=='timing' else range(1)
        for rep in reps:
            for i,tid in enumerate(plan['task_ids']):
                for j,K in enumerate(plan['K']):
                    cells=[(n,m) for n in METHODS for m in MODES]
                    rotation=(i+j)%len(cells);cells=cells[rotation:]+cells[:rotation]
                    if rep%2:cells.reverse()
                    for name,mode in cells:
                        row=run_cell(out,tasks[tid],truth,name,mode,K,rep,profile=phase=='profile')
                        key=(tid,'optimized_boundary' if name=='lossless_boundary' else name,K)
                        assert pairs.setdefault(key,row['invariant_hash'])==row['invariant_hash'],'MODE_OR_REPETITION_CHANGED_OUTPUT'
                        rows.append(row)
                    with (out/'PROGRESS.jsonl').open('a') as f:f.write(json.dumps(dict(rep=rep,task_id=tid,K=K,rows=len(rows)))+'\n')
                print(phase,'rep',rep,'tasks',i+1,'rows',len(rows),flush=True)
        validate(plan)
        h.final_integrity(OUT,[dict(report=r['report'],log_sha256=r['log_sha256']) for r in rows])
        put(out/'ROWS.json',rows);put(out/'COMPLETE.json',dict(rows=len(rows),exact_mode_and_repetition_equivalence=True,independent_metrics_proofs_verified=True))
    except BaseException:
        (out/'FAILURE.txt').write_text(traceback.format_exc());put(out/'PARTIAL_ROWS.json',rows);raise

if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    else:run(sys.argv[1])

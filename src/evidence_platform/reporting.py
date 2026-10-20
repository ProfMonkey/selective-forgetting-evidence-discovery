"""Streaming SQL aggregation; no all-task/all-event list in RAM."""
import json
import sqlite3
import math
from pathlib import Path
from .contracts.schemas import TaskRunLog,RunManifest
from .contracts.constants import ProtocolError,Status,VERSIONS
from .config import load_frozen
from .util import read_json,atomic_json,digest,file_hash

def report(folder):
    folder=Path(folder)
    if (folder/'failure.json').exists():raise ProtocolError('INCOMPLETE_RUN')
    m=RunManifest.from_dict(read_json(folder/'run_manifest.json'))
    if m.versions!=VERSIONS:raise ProtocolError('MANIFEST_VERSIONS')
    config,cfg=load_frozen(folder/'frozen_config.json')
    from .methods.registry import resolve
    expected_identity,_=resolve(config.method_name,config.method_version,config.method_parameters)
    if expected_identity!=m.method_identity:raise ProtocolError('MANIFEST_METHOD_IDENTITY')
    if cfg!=m.config_sha256 or m.status!='completed':raise ProtocolError('INCOMPLETE_RUN')
    for name in ('tasks','events'):
        if file_hash(folder/(name+'.jsonl'))!=m.environment.get(name+'_sha256'):raise ProtocolError('LOG_HASH')
    if file_hash(folder/'task_schedule.json')!=m.environment.get('task_schedule_sha256'):raise ProtocolError('SCHEDULE_HASH')
    from .audit import audit_run,audit_log_checkpoint
    if audit_run(folder)!=m.actual_task_count:raise ProtocolError('AUDIT_TASK_COUNT')
    if audit_log_checkpoint(folder)['task_count']!=m.actual_task_count:raise ProtocolError('LOG_CHECKPOINT_TASK_COUNT')
    report_temp=folder/'report.sqlite.tmp'
    if report_temp.exists():raise ProtocolError('PARTIAL_REPORT_EXISTS')
    try:
        with report_temp.open('xb'): pass
    except FileExistsError as exc:
        raise ProtocolError('PARTIAL_REPORT_EXISTS') from exc
    db=None;finished=False
    try:
        db=sqlite3.connect(report_temp)
        db.executescript('DROP TABLE IF EXISTS rows; CREATE TABLE rows(scale INTEGER,k INTEGER,seed INTEGER,task TEXT,status TEXT,recall REAL,success INTEGER,coverage INTEGER,opened INTEGER,candidates INTEGER,calls INTEGER,retrieved INTEGER,submitted_recall REAL,submitted_precision REAL,support_set_recall REAL,elapsed REAL,recoverable INTEGER,difficulty TEXT,interference TEXT,peak INTEGER,positive INTEGER,raw_positive INTEGER,denial INTEGER,raw_denial INTEGER,conflicted INTEGER,raw_conflicted INTEGER,PRIMARY KEY(scale,k,seed,task));')
        db.execute('CREATE TEMP TABLE expected(scale INTEGER,k INTEGER,seed INTEGER,task TEXT,PRIMARY KEY(scale,k,seed,task))')
        schedule=read_json(folder/'task_schedule.json')
        for scale in config.dataset_scales:
            for k in config.open_budgets:
                for seed in config.seeds:
                    db.executemany('INSERT INTO expected VALUES(?,?,?,?)',((scale,k,seed,t) for t in schedule[str(scale)]))
        count=0
        with (folder/'tasks.jsonl').open(encoding='utf-8') as f:
            for line in f:
                row=TaskRunLog.from_dict(json.loads(line));count+=1
                from .contracts.metric_definitions import (evidence_recall, submitted_candidate_recall,
                    submitted_candidate_precision, complete_support_set_recall, scored_verification)
                from .verifier import StructuralVerifier
                if row.method_identity!=expected_identity:raise ProtocolError('LOG_METHOD_IDENTITY')
                if {r.memory_id for r in row.candidate_evidence}!=set(row.candidate_memory_ids) or len(row.candidate_evidence)!=len(row.candidate_memory_ids):raise ProtocolError('CANDIDATE_EVIDENCE_BINDING')
                replayed=StructuralVerifier().verify(row.candidate_evidence,row.hidden_truth)
                if replayed!=row.raw_verification or scored_verification(replayed,row.status)!=row.verification:raise ProtocolError('VERIFICATION_RECOMPUTE')
                if row.evidence_recall_at_k!=evidence_recall(row.opened_memory_ids,row.hidden_truth,row.status):raise ProtocolError('RECALL_RECOMPUTE')
                if row.retrieved_memory_ids is None:raise ProtocolError('MISSING_RETRIEVAL_POOL')
                if row.submitted_candidate_recall!=submitted_candidate_recall(row.candidate_memory_ids,row.hidden_truth,row.status):raise ProtocolError('SUBMITTED_RECALL_RECOMPUTE')
                if row.submitted_candidate_precision!=submitted_candidate_precision(row.candidate_memory_ids,row.hidden_truth,row.status):raise ProtocolError('SUBMITTED_PRECISION_RECOMPUTE')
                if row.complete_support_set_recall!=complete_support_set_recall(row.candidate_memory_ids,row.hidden_truth,row.status):raise ProtocolError('SUPPORT_SET_RECALL_RECOMPUTE')
                expected_coverage=any(set(s)<=set(row.candidate_memory_ids) for s in row.hidden_truth.supports) and row.status not in ('crash','timeout','illegal_access')
                if row.verification.complete_evidence_coverage!=expected_coverage:raise ProtocolError('COVERAGE_RECOMPUTE')
                if row.dataset_scale_count not in config.dataset_scales or row.open_budget_count not in config.open_budgets or row.seed not in config.seeds:raise ProtocolError('UNDECLARED_COMBINATION')
                db.execute('INSERT INTO rows VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(row.dataset_scale_count,row.open_budget_count,row.seed,row.task_id,row.status,row.evidence_recall_at_k,int(row.verification.verification_success),int(row.verification.complete_evidence_coverage),row.ledger.opened_unique_count,len(row.candidate_memory_ids),row.ledger.retrieval_call_count,len(row.retrieved_memory_ids),row.submitted_candidate_recall,row.submitted_candidate_precision,row.complete_support_set_recall,row.elapsed_ms,int(row.recoverable),row.tags['difficulty'],row.tags['interference'],row.worker_peak_memory_bytes,int(row.verification.positive_support_exists),int(row.raw_verification.positive_support_exists),int(row.verification.goal_denial_present),int(row.raw_verification.goal_denial_present),int(row.verification.candidate_conflicted),int(row.raw_verification.candidate_conflicted)))
        db.commit()
        if count!=m.expected_task_count or count!=m.actual_task_count:raise ProtocolError('RUN_TASK_COUNT')
        missing=db.execute('SELECT scale,k,seed,task FROM expected EXCEPT SELECT scale,k,seed,task FROM rows').fetchone()
        extra=db.execute('SELECT scale,k,seed,task FROM rows EXCEPT SELECT scale,k,seed,task FROM expected').fetchone()
        if missing or extra:raise ProtocolError('TASK_SCHEDULE_MISMATCH')
        groups=[]
        for columns in ('scale,k,seed','scale,k','scale,k,seed,difficulty','scale,k,seed,interference'):
            select=columns+',' if columns else ''
            group=' GROUP BY '+columns if columns else ''
            for row in db.execute(f'SELECT {select}COUNT(*),COUNT(recall),AVG(recall),COUNT(submitted_recall),AVG(submitted_recall),COUNT(submitted_precision),AVG(submitted_precision),COUNT(support_set_recall),AVG(support_set_recall),AVG(success),AVG(coverage),AVG(opened),AVG(candidates),AVG(calls),AVG(retrieved),AVG(elapsed) FROM rows'+group):
                keys=columns.split(',') if columns else [];n=len(keys);v=row[n:]
                where=' AND '.join(f'{key}=?' for key in keys) or '1';params=row[:n]
                def percentile(field,q):
                    ix=max(0,math.ceil(q*v[0])-1)
                    return db.execute(f'SELECT {field} FROM rows WHERE {where} ORDER BY {field} LIMIT 1 OFFSET ?',(*params,ix)).fetchone()[0]
                rates={s.value+'_rate':db.execute(f'SELECT COUNT(*) FROM rows WHERE {where} AND status=?',(*params,s.value)).fetchone()[0]/v[0] for s in (Status.TIMEOUT,Status.CRASH,Status.BUDGET,Status.RESOURCE,Status.ILLEGAL)}
                neg=db.execute(f"SELECT COUNT(*),COALESCE(SUM(success),0),COALESCE(SUM(CASE WHEN success=0 AND status IN ('completed','budget_exhausted','resource_limit') THEN 1 ELSE 0 END),0) FROM rows WHERE {where} AND recoverable=0",params).fetchone()
                diagnostics=dict(zip(('positive_support_exists_rate','raw_positive_support_exists_rate','goal_denial_present_rate','raw_goal_denial_present_rate','candidate_conflicted_rate','raw_candidate_conflicted_rate'),db.execute(f'SELECT AVG(positive),AVG(raw_positive),AVG(denial),AVG(raw_denial),AVG(conflicted),AVG(raw_conflicted) FROM rows WHERE {where}',params).fetchone()))
                groups.append({'group':dict(zip(keys,params)),'task_count':v[0],'diagnostic_denominator_count':v[0],**diagnostics,'recall_denominator_count':v[1],
                    'evidence_recall_at_k':v[2],'submitted_candidate_recall_denominator_count':v[3],'submitted_candidate_recall':v[4],
                    'submitted_candidate_precision_denominator_count':v[5],'submitted_candidate_precision':v[6],
                    'complete_support_set_recall_denominator_count':v[7],'complete_support_set_recall':v[8],
                    'verification_success_rate':v[9],'complete_evidence_coverage_rate':v[10],
                    'opened_unique_count_mean':v[11],'candidate_memory_count_mean':v[12],'retrieval_call_count_mean':v[13],
                    'retrieved_memory_count_mean':v[14],'elapsed_ms_mean':v[15],'elapsed_ms_p50':percentile('elapsed',.5),'elapsed_ms_p95':percentile('elapsed',.95),
                    'worker_peak_memory_bytes_p95':percentile('peak',.95),'retrieval_call_count_p95':percentile('calls',.95),'opened_unique_count_p95':percentile('opened',.95),'unrecoverable_task_count':neg[0],
                    'false_acceptance_rate':neg[1]/neg[0] if neg[0] else None,
                    'correct_rejection_rate':neg[2]/neg[0] if neg[0] else None,**rates})
        seeds=[]
        for scale,k in db.execute('SELECT DISTINCT scale,k FROM rows ORDER BY scale,k'):
            values=[r[0] for r in db.execute('SELECT AVG(success) FROM rows WHERE scale=? AND k=? GROUP BY seed',(scale,k))]
            avg=sum(values)/len(values)
            seeds.append({'dataset_scale_count':scale,'open_budget_count':k,'seed_count':len(values),'verification_success_rate_mean':avg,'population_sd':math.sqrt(sum((x-avg)**2 for x in values)/len(values)),'seed_min':min(values),'seed_max':max(values)})
        value={'label':('SYNTHETIC METHOD EVALUATION — STRUCTURAL TASKS ONLY' if config.dataset_purpose=='method_evaluation' else 'INTERFACE ACCEPTANCE ONLY — NOT A FORMAL COMPARISON'),'report_version':'report_v0.2.5','diagnostic_scope':'positive: structured supporting subset in C; denial: explicit goal not_link after alias normalization; conflicted: positive AND denial, not whole-set consistency; raw retains failed-run diagnostics; unprefixed scores crash/timeout/illegal_access as false; denominator all scheduled tasks in group','method_identity':expected_identity.to_dict(),'verification_check_scope':'Archived candidate evidence self-check; use replay with dataset root for independently bound original data','seed_interpretation':'Registered deterministic methods; repeated method seeds are not independent dataset trials','config_sha256':cfg,'task_count':count,'groups':groups,'seed_variability':seeds}
        atomic_json(folder/'report.json',value);finished=True;return value
    except BaseException as exc:
        from .persistence import save_failure
        import uuid
        save_failure(folder,'report',exc,[folder/'report.sqlite.tmp'],f'report-failure-{uuid.uuid4().hex}.json')
        if isinstance(exc,sqlite3.IntegrityError):raise ProtocolError('DUPLICATE_TASK_LOG') from exc
        raise
    finally:
        if db is not None:db.close()
        if finished:(folder/'report.sqlite.tmp').unlink(missing_ok=True)


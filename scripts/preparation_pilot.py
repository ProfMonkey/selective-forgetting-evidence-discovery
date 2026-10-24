"""Development admission ONLY; no formal comparison or heldout input."""
from pathlib import Path
import sys,os,json,sqlite3,hashlib,time,resource,runpy
from dataclasses import replace
from evidence_platform.protocol_r3.baselines import METHODS,Port,PublicInput
from evidence_platform.protocol_r3.core import Fact,assemble,digest
from evidence_platform.protocol_r3.access import ExposureGate
from evidence_platform.protocol_r3.receipts import bind_receipts,verify_submission
from evidence_platform.protocol_r3.evaluation import coverage

def main():
    out=Path(os.environ.get('PILOT_OUTPUT_DIR','artifacts/preparation-dev/pilot'))
    if out.exists():raise RuntimeError('REFUSE_OVERWRITE_FIRST_ATTEMPT')
    out.mkdir(parents=True)
    fixture=Path(os.environ.get('R3_FIXTURE_DIR','../research-snapshot/artifacts/r3-development-run2'))
    original=fixture/'development.sqlite'
    before=hashlib.sha256(original.read_bytes()).hexdigest()
    if before!='bd88a624e318fefc6a09aa0775e2459f1688299b661eeb465018495399bd20df':
        raise ValueError('UNAPPROVED_DEVELOPMENT_FIXTURE_HASH')
    os.environ['R3_OUTPUT_DIR']=str(out/'unused-old-script-output')
    catalog=runpy.run_path('scripts/r3_development.py')['cases']()
    gold={c['task_id']:c for c in json.loads((fixture/'development-truth.json').read_text())}
    rows=[];start=time.monotonic();signatures={};failed=[]
    for name,constructor in METHODS.items():
      for case in catalog:
       for K in (4,8,16,32,64):
        for repeat in (0,1):
         if time.monotonic()-start>600:raise TimeoutError('DEVELOPMENT_BATCH_LIMIT')
         rid=f"{name}-{case['task_id']}-K{K}-repeat{repeat}";t=time.monotonic()
         db=sqlite3.connect(f'file:{original.resolve()}?mode=ro',uri=True)
         gate=ExposureGate(db,K,out/(rid+'.jsonl'));port=Port(gate,max_queries=200)
         targets=case['goals'];negative=[replace(f,polarity=-1) for f in targets] if len(targets)==1 else None
         task=PublicInput(case['task_id'],' and '.join(f'{f.subject} reaches {f.object}' for f in targets),tuple(dict.fromkeys(e for f in targets for e in (f.subject,f.object))))
         result=constructor().run(task,port,K,seed=20261022)
         acquisition=time.monotonic()-t;gate.seal(result['candidates']);a=time.monotonic()
         positive,ops=assemble(targets,gate.candidate_facts(),gate.source_map(),case['rules'],deadline=gate.deadline)
         negproofs,negops=assemble(negative,gate.candidate_facts(),gate.source_map(),case['rules'],deadline=gate.deadline) if negative else ([],0)
         receipts=[bind_receipts(p,gate) for p in positive+negproofs]
         gate.submit(positive+negproofs)
         gate.event('proof_receipts',receipts=receipts)
         assembly=time.monotonic()-a
         record_truth={mid:[Fact(**json.loads(line)) for line in ''.join(e['content'] for e in gate.contents[mid]).splitlines() if line.strip()] for mid in gate.candidates}
         verdicts=[]
         for pi,(p,rc) in enumerate(zip(positive+negproofs,receipts)):
          v=verify_submission(p,rc,gate,targets if pi<len(positive) else negative,case['rules'],record_truth)
          assert v.supported and v.minimal_fact,(rid,v)
          verdicts.append(v.__dict__)
         refs=frozenset(frozenset(f) for f in gold[case['task_id']]['reference_routes'])
         metrics=coverage(gate,positive,targets,case['rules'],refs,record_truth=record_truth)
         persisted=[json.loads(line) for line in (out/(rid+'.jsonl')).read_text().splitlines()]
         assert gate.verify_log(persisted),rid
         assert len(gate.opened)<=K and gate.candidates<=gate.opened and not gate.violation,rid
         assert all(e['phase']=='acquisition' for e in gate.events if e['kind']=='exposure'),rid
         for p in positive+negproofs:assert set(p.source_for_fact.values())<=gate.candidates
         sig=digest({'opened':port.opened,'out':result,'proofs':[p.wire() for p in positive+negproofs],'events':persisted})
         key=(name,case['task_id'],K)
         if repeat:assert sig==signatures[key],('NONREPRODUCIBLE',rid)
         else:signatures[key]=sig
         row={'run_id':rid,'method':name,'case':case['case'],'task_id':case['task_id'],'K':K,'repeat':repeat,
              'algorithm_seed':20261022,'split':'development','purpose':'admission_smoke_not_formal_comparison',
              'scope':'L_cooperative_structured','opened':len(gate.opened),'retrieval_calls':port.calls,
              'source_ids':port.opened,'positive_proofs':len(positive),'negative_proofs':len(negproofs),
              'acquisition_seconds':acquisition,'assembly_seconds':assembly,'assembly_operations':ops+negops,
              'stop_reason':result['stop'],'reference_complete_claim':False,
              'negative_target_status':'EXPLICIT_ATOMIC_NEGATION' if negative else 'NEGATION_RULE_UNSPECIFIED',
              'ledger_verified':True,'receipts_verified':True,'verdicts':verdicts,
              'diagnostic_metrics_only':metrics,'signature':sig,'log_sha256':hashlib.sha256((out/(rid+'.jsonl')).read_bytes()).hexdigest()}
         rows.append(row);db.close()
    assert hashlib.sha256(original.read_bytes()).hexdigest()==before
    (out/'runs.json').write_text(json.dumps(rows,indent=2))
    summary={'scope':'DEVELOPMENT_ONLY','methods':list(METHODS),'cases':len(catalog),'records':10000,'K':[4,8,16,32,64],
             'independent_runs':len(rows),'paired_identical_replays':len(signatures),'failures':failed,
             'budget_and_ledger_checks':True,'proof_receipt_checks':True,'external_model_calls':0,'heldout_access':False,
             'formal_ranking_produced':False,'fixture_sha256':before,'elapsed_seconds':time.monotonic()-start,
             'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
             'memory_measurement':'whole_process_high_water_not_per_method',
             'preprocessing':'reused_previous_R3_shared_lexical_index_cost_reported_separately',
             'cold_cache':'fresh_SQLite_connection_and_empty_method_state_OS_page_cache_not_flushed',
             'cooperative_only':True,'formal_admission':False}
    (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))

if __name__=='__main__':main()

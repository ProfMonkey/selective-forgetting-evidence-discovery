"""Final pre-execution binding; preserve initial manifests and all failed attempts."""
from pathlib import Path
import sys,json,datetime
from dataclasses import asdict
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from confirmation_provenance import write,sha,verify_inventory
from spindle_three_v3_development import make

def main():
    C=R/'configs/confirmation-20261026';A=R/'artifacts/confirmation-20261026'
    assert not (A/'run-attempt-1').exists(),'REPAIR_METHOD_OUTPUTS_ALREADY_EXIST'
    assert (A/'run-attempt-0/FAILURES.json').is_file()
    assert not list((A/'run-attempt-0').rglob('*.jsonl')),'UNEXPECTED_EXPOSURE_BEFORE_ADMISSION_REPAIR'
    m=json.loads((C/'RUN_MANIFEST_EXECUTION.json').read_text());verify_inventory(R,m['input_files']);verify_inventory(R,m['source_hashes'])
    m['source_hashes']={str(p.relative_to(R)):sha(p) for p in sorted((R/'src').rglob('*.py'))}
    m['script_hashes']={str(p.relative_to(R)):sha(p) for p in sorted((R/'scripts').glob('confirmation_*.py'))}
    m['initial_manifest_sha256']=sha(C/'RUN_MANIFEST.json');m['final_exclusion_sha256']=sha(A/'history/EXCLUDED_SIGNATURES.json');m['historical_exposure_ledger_sha256']=sha(A/'history/EXPOSURE_LEDGER.json')
    m['pre_execution_addendum']='Preserve attempt0 DEVELOPMENT_ONLY_INPUT rejection before any search or exposure; add source/data/task-pinned confirmation admission wrapper. Old pipeline gate unchanged. Same 240 family cores, seeds, tasks, methods and parameters. No outcomes or exposures occurred before repair. Attempt1 uses new IDs.'
    m['final_freeze_time']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    m['method_parameters']={}
    for name in m['plan']['methods']:
        bridge=make(name);obj=getattr(bridge,'native',bridge)
        config={k:v if isinstance(v,(str,int,float,bool,type(None),list,dict,tuple)) else 'MultiFactBridge.decode' if k=='fact_decoder' else type(v).__name__ for k,v in obj.__dict__.items()}
        m['method_parameters'][name]=dict(class_name=type(obj).__module__+'.'+type(obj).__name__,parameters=config)
    from evidence_platform.protocol_r3.core import digest
    from evidence_platform.protocol_r3.core import Fact
    from current_benchmark import RULES
    tasks=json.loads((A/'dataset/TASKS.json').read_text());truth=json.loads((A/'dataset/TRUTH.json').read_text())
    m['cell_ids']=['confirm-a1-'+digest([t['task_id'],name,K,0])[:28] for t in tasks for K in m['plan']['K'] for name in m['plan']['methods']]
    m['admission_tasks']={}
    for t in tasks:
        wire=dict(goals=[t['goal']],query=t['query'],endpoints=t['endpoints'])
        body=dict(public=wire,records=truth[t['task_id']]['records'],rule_fingerprint=RULES.fingerprint)
        m['admission_tasks'][t['task_id']]=dict(split=t['split'],complete=t['complete'],public_hash=digest(wire),task_hash=digest(body),data_path='artifacts/confirmation-20261026/dataset/'+t['corpus']+'.sqlite')
    m['admission_version']='unseen-structured-confirmation-1';m['admission_source_kind']='AUTHORED_EXPLICIT_STRUCTURED_FACTS';m['admission_rule_fingerprint']=RULES.fingerprint
    m['failed_attempt_manifest_sha256']=sha(C/'RUN_MANIFEST_EXECUTION.json');m['failed_attempt_exposure_count']=0
    write(C/'RUN_MANIFEST_REPAIR1.json',m)
    write(C/'ACTIVE_MANIFEST_REPAIR1.json',dict(path='RUN_MANIFEST_REPAIR1.json',sha256=sha(C/'RUN_MANIFEST_REPAIR1.json'),initial_manifests_preserved=True,failed_attempt_exposure_count=0,outcomes_seen=False))
    print('REPAIR1_FROZEN',sha(C/'RUN_MANIFEST_REPAIR1.json'),flush=True)

if __name__=='__main__':main()

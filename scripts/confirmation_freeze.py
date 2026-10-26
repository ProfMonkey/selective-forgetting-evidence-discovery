"""Final pre-execution binding; preserve initial manifests and all failed attempts."""
from pathlib import Path
import sys,json,datetime
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from confirmation_provenance import write,sha,verify_inventory
from spindle_three_v3_development import make

def main():
    C=R/'configs/confirmation-20261026';A=R/'artifacts/confirmation-20261026'
    assert not (A/'run-attempt-0').exists(),'METHOD_OUTPUTS_ALREADY_EXIST'
    m=json.loads((C/'RUN_MANIFEST.json').read_text());verify_inventory(R,m['input_files']);verify_inventory(R,m['source_hashes'])
    m['script_hashes']={str(p.relative_to(R)):sha(p) for p in sorted((R/'scripts').glob('confirmation_*.py'))}
    m['initial_manifest_sha256']=sha(C/'RUN_MANIFEST.json');m['final_exclusion_sha256']=sha(A/'history/EXCLUDED_SIGNATURES.json');m['historical_exposure_ledger_sha256']=sha(A/'history/EXPOSURE_LEDGER.json')
    m['pre_execution_addendum']='Legacy controlled topology envelope added conservatively; runner/analysis engineering fixes before any method runs. Same selected 240 family cores, seeds, tasks, outcomes and comparison design; outcome data not read.'
    m['final_freeze_time']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    m['method_parameters']={}
    for name in m['plan']['methods']:
        bridge=make(name);obj=getattr(bridge,'native',bridge)
        config={k:v if isinstance(v,(str,int,float,bool,type(None),list,dict,tuple)) else 'MultiFactBridge.decode' if k=='fact_decoder' else type(v).__name__ for k,v in obj.__dict__.items()}
        m['method_parameters'][name]=dict(class_name=type(obj).__module__+'.'+type(obj).__name__,parameters=config)
    write(C/'RUN_MANIFEST_EXECUTION.json',m)
    write(C/'ACTIVE_MANIFEST.json',dict(path='RUN_MANIFEST_EXECUTION.json',sha256=sha(C/'RUN_MANIFEST_EXECUTION.json'),initial_manifest_preserved=True,outcomes_seen=False))
    print('FINAL_FROZEN',sha(C/'RUN_MANIFEST_EXECUTION.json'),flush=True)

if __name__=='__main__':main()

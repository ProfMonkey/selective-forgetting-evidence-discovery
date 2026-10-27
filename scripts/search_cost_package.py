"""Verified lossless delivery repair: enumerate real logs and fail closed on missing metadata."""
from pathlib import Path
import sys,json,hashlib,time
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from search_cost_development import RUN,CONFIG,validate
from search_cost_diagnose import OUT,write
from evidence_platform.protocol_r3.durable_delivery import package_verified

def collect_development_entries(run,repo):
    root_files={p.name:p for p in run.iterdir() if p.is_file()}
    required={'ROWS.json','COMPLETE.json','EXECUTION.json','PROGRESS.jsonl'}
    if not required<=root_files.keys():raise ValueError('MISSING_DEVELOPMENT_METADATA:'+str(sorted(required-root_files.keys())))
    paths=list(root_files.values())
    for directory in ['raw','rows']:paths.extend(p for p in (run/directory).glob('*') if p.is_file())
    return {str(p.relative_to(repo)):p for p in paths}

def main():
    root=R.parent;validate(json.loads((CONFIG/'FROZEN_PLAN.json').read_text()))
    assert json.loads((OUT/'FINAL_INTEGRITY.json').read_text())['all_hashes_verified']
    entries=collect_development_entries(RUN,R)
    for name in ['TASK_RESULTS.csv','PAIRED_TRAJECTORIES.json']:entries['artifacts/search-cost-20261027/reference/'+name]=OUT/name
    inventory={n:dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size) for n,p in entries.items()}
    p=OUT/'DEVELOPMENT_TRANSPORT_INVENTORY.json';write(p,inventory);entries[str(p.relative_to(R))]=p
    start=time.monotonic();path=root/'search_cost_development_20261027.zip'
    first=package_verified(path,entries);first['name']=path.name
    print('MAIN_PACKED',json.dumps(first),flush=True)
    diagnostic={}
    for p in OUT.rglob('*'):
        if p.is_file() and RUN not in p.parents:diagnostic['current_cost/'+str(p.relative_to(OUT))]=p
    original=root/'cost-original-evidence/boundary_v3_runtime_acceptance_20261026.zip'
    assert hashlib.sha256(original.read_bytes()).hexdigest()=='bedf03aa274666da9792cc1623dd3caa2fe7b92401a92b7b67ab71603aec7636'
    diagnostic['historical_runtime/accepted_runtime_20261026.zip']=original
    diagnostic['historical_runtime/CORRUPT_LOCAL_COPY.bin']=root/'boundary_v3_runtime_acceptance_20261026.zip'
    p=root/'cost-diagnostic-inventory.json'
    with p.open('x') as f:json.dump({n:dict(sha256=hashlib.sha256(q.read_bytes()).hexdigest(),bytes=q.stat().st_size) for n,q in diagnostic.items()},f,indent=2)
    diagnostic['DIAGNOSTIC_INVENTORY.json']=p
    path=root/'search_cost_diagnostics_20261027.zip';second=package_verified(path,diagnostic);second['name']=path.name
    print('DIAGNOSTICS_PACKED',json.dumps(second),'seconds',time.monotonic()-start,flush=True)
    write(root/'cost-package-receipts.json',dict(method_code_commit='c951cb9e41c33b54d3dc6b2bec7bf5947ea242dc',frozen_plan_sha256='0d9d5acb19f785cf94bdc2c986e2e1a1d12e6599271c98447127d4c9fb94fd1f',archives=[first,second]))
if __name__=='__main__':main()

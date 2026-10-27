"""Immutable verified archives, actual JSONL enumeration, no old artifact edits."""
from pathlib import Path
import sys,json,hashlib,time,re,shutil
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src')]
from evidence_platform.protocol_r3.durable_delivery import package_verified
A=R/'artifacts/search-runtime-modes-20261027'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def copy_test_logs(repo):
    # Resolve before parent: Path('.').parent is '.', not the workspace parent.
    repo=Path(repo).resolve();logs=repo/'artifacts/search-runtime-modes-20261027/test-logs'
    logs.mkdir(parents=True,exist_ok=True)
    sources=list(repo.parent.glob('runtime-modes-*.log'))
    for p in sources:
        target=logs/p.name
        if target.exists():
            if sha(target)!=sha(p):raise ValueError('REFUSE_LOG_OVERWRITE:'+p.name)
        else:shutil.copy2(p,target)
    return sources

def metadata_files(repo):
    repo=Path(repo)
    required=[repo/name for name in ['pyproject.toml','README.md']]
    if not all(p.is_file() for p in required):raise ValueError('MISSING_SOURCE_METADATA')
    # Archive actual dependency declarations; no guessed legacy lock filename.
    return required+sorted(p for p in repo.glob('requirements*') if p.is_file())

def collect(kind):
    required=[A/'FINAL_INTEGRITY.json',A/'PLAN_V2.json',A/'EXECUTION_SOURCE_BINDING.json',A/'analysis/PARETO.json']
    for phase in [A/'profile',A/'attempt1/profile',A/'attempt1/timing']:
        required.extend(phase/n for n in ['ROWS.json','COMPLETE.json','PROGRESS.jsonl','ENVIRONMENT.json'])
    if not all(p.is_file() for p in required):raise ValueError('MISSING_REQUIRED_DELIVERY_FILE')
    assert json.loads((A/'FINAL_INTEGRITY.json').read_text())['verified_deliveries']==8304
    test_log=(A/'test-logs/runtime-modes-full-tests-sealed.log').read_text()
    assert re.search(r'\d+ passed',test_log) and 'FAILED ' not in test_log
    entries={}
    for p in A.rglob('*'):
        if not p.is_file():continue
        is_timing=A/'attempt1/timing' in p.parents
        if kind=='profiles' and is_timing:continue
        if kind=='timings' and (A/'profile' in p.parents or A/'attempt1/profile' in p.parents):continue
        entries[R.name+'/'+str(p.relative_to(R))]=p
    for directory in ['src','scripts','tests','configs','docs/search-runtime-modes-20261027']:
        for p in (R/directory).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc':entries[R.name+'/'+str(p.relative_to(R))]=p
    for p in metadata_files(R):
        entries[R.name+'/'+p.name]=p
    for p in (R.parent/'cost-data').iterdir():
        if p.is_file():entries['cost-data/'+p.name]=p
    inventory={n:dict(bytes=p.stat().st_size,sha256=sha(p)) for n,p in entries.items()}
    manifest=A/('TRANSPORT_'+kind.upper()+'_INVENTORY.json')
    with manifest.open('x') as f:json.dump(inventory,f,indent=2)
    entries[R.name+'/'+str(manifest.relative_to(R))]=manifest
    return entries

def main():
    receipts=[]
    for kind in ['profiles','timings']:
        path=R.parent/f'search_runtime_modes_{kind}_20261027.zip';start=time.perf_counter()
        receipt=package_verified(path,collect(kind));receipt.update(name=path.name,package_seconds=time.perf_counter()-start)
        receipts.append(receipt);print(json.dumps(receipt),flush=True)
    with (R.parent/'runtime-modes-package-receipt.json').open('x') as f:json.dump(receipts,f,indent=2)

if __name__=='__main__':main()

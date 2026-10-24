from pathlib import Path
import sys,json,time,hashlib
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.durable_delivery import package_verified
A=R/'artifacts/recovery-current-20261024';O=R.parents[1]/'recovery-current-delivery-20261024';O.mkdir(exist_ok=True);done=set();rows=[]
while len(done)<8:
 for i in range(8):
  p=A/f'heldout-worker-{i}'
  if i in done or not (p/'STATUS.json').exists():continue
  s=json.loads((p/'STATUS.json').read_text());assert s['planned']==s['recorded']==4500;entries={str(x.relative_to(R)):x for x in p.rglob('*') if x.is_file()};inventory={k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in entries.items()};f=O/f'worker-{i}-hashes.json';f.write_text(json.dumps(inventory));entries['FILE_HASHES.json']=f;dest=O/f'raw-heldout-worker-{i}.zip';result=package_verified(dest,entries);result.update(worker=i,path=str(dest));rows.append(result);done.add(i);(O/'RAW_ARCHIVE_VALIDATION.json').write_text(json.dumps(rows,indent=2));print(json.dumps(result),flush=True)
 if len(done)<8:time.sleep(5)

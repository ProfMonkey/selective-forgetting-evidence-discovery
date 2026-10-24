from pathlib import Path
import json,hashlib,sys,zipfile,subprocess
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import digest
from evidence_platform.protocol_r3.witness import audit_external
O=R/'artifacts/recovery-current-20261024';base=R/'artifacts/method-diagnosis-20261024/difficulty-v2';p=base/'chain_budget-0-spindle-K16.jsonl';r=json.loads(p.with_suffix('.json').read_text());raw=p.read_bytes();ev=[json.loads(x) for x in raw.splitlines()];candidate=list(ev)
for kind,data in [('proof_submission',{'proofs':r['submitted_proofs']}),('proof_receipts',{'receipts':r['receipts']})]:
 e={'seq':len(candidate)+1,'phase':'assembly','kind':kind,'previous':candidate[-1]['hash'],**data};e['hash']=digest(e);candidate.append(e)
b=b''.join((json.dumps(e,sort_keys=True)+'\n').encode() for e in candidate);pin=json.loads((base/'trusted-runner-registry'/p.with_suffix('.json').name).read_text());audit=audit_external(candidate,**r['checkpoints'],trusted_public_key=pin['public_key'],expected_identity=r['identity']);assert hashlib.sha256(b).hexdigest()==r['log_sha256'] and audit['assembly_log_trusted'];inventory=[]
for x in sorted((R/'artifacts').rglob('chain_budget-0*spindle*')):
 if not x.is_file():continue
 data=x.read_bytes();lines=data.splitlines();errors=[]
 for i,line in enumerate(lines):
  try:json.loads(line)
  except Exception as e:errors.append([i,repr(e)])
 inventory.append({'path':str(x),'bytes':len(data),'mtime_ns':x.stat().st_mtime_ns,'lines':len(lines),'newline':data.endswith(b'\n'),'last_line':lines[-1].decode() if lines else None,'sha256':hashlib.sha256(data).hexdigest(),'parse_errors':errors})
result={'original_path':str(p),'original_sha256':hashlib.sha256(raw).hexdigest(),'old_lines':len(ev),'expected_lines':len(candidate),'exact_candidate_sha256':hashlib.sha256(b).hexdigest(),'expected_original_sha256':r['log_sha256'],'candidate_signature_valid':audit['assembly_log_trusted'],'candidate_written':False,'old_log_untouched':p.read_bytes()==raw,'missing_event_kinds':['proof_submission','proof_receipts'],'location':'after full event image hashed, before earliest retained prefix copy; exact physical actor not recorded','inventory':inventory,'restored_base_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()};(O/'FORENSICS.json').write_text(json.dumps(result,indent=2));print('authenticated suffix',len(ev),len(candidate),'original untouched')

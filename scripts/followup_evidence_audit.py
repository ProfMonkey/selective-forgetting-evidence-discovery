"""Read prior raw logs and existing candidate metadata; no method execution."""
from pathlib import Path
import json,hashlib,sys,inspect,ast
sys.path.insert(0,str(Path('src').resolve()))
from evidence_platform.protocol_r3.preparation import audit_formal_catalog
from evidence_platform.protocol_r3.witness import audit_external
from evidence_platform.protocol_r3.core import digest

def main():
 out=Path('artifacts/p0-p1-followup-20261023/evidence-audit-v1')
 if out.exists():raise ValueError('NO_OVERWRITE')
 out.mkdir(parents=True);old=Path('artifacts/p0-p1-20261023/integration-delivery');rows=json.loads((old/'runs.json').read_text());count=0;proofs=0
 for row in rows:
  rid=row['run_id'];log=old/(rid+'.jsonl');report=json.loads((old/(rid+'.json')).read_text());registry=json.loads((old/'trusted-runner-registry'/(rid+'.json')).read_text())
  assert hashlib.sha256(log.read_bytes()).hexdigest()==report['log_sha256'];events=[json.loads(x) for x in log.read_text().splitlines()]
  assert registry['identity']==report['identity'];assert digest(report['actual_configuration'])==registry['identity']['config_hash']
  assert audit_external(events,**report['checkpoints'],trusted_public_key=registry['public_key'],expected_identity=registry['identity'])['assembly_log_trusted']
  ids={e['mid'] for e in events if e['kind']=='exposure'};assert len(ids)==report['opened']<=report['K']
  assert [p for e in events if e['kind']=='proof_submission' for p in e['proofs']]==report['submitted_proofs'];proofs+=len(report['submitted_proofs']);count+=1
 prior=json.loads((old/'independent-metric-replay.json').read_text());assert prior['runs']==count and prior['proofs']==proofs
 formal=json.loads(Path('configs/formal-preparation/DATA_SPLIT_MANIFEST.json').read_text());quotas=formal['layer_task_quotas_development_validation_heldout'];assert sum(map(sum,quotas.values()))==1200
 assert [sum(v[i] for v in quotas.values()) for i in range(3)]==[284,300,616]
 result={'status':'PASS_PRIOR_LOG_BINDINGS_AUDIT_NOT_REEXECUTION','prior_runs_audited':count,'submitted_proofs_counted':proofs,'previous_full_proof_replay':prior,'new_proof_verification_claim':False,'root_trust':'runner registry and delivered package fingerprint; no independent external publication/timestamp or hostile-worker sandbox','formal_catalog':audit_formal_catalog([{'task_id':t} for t in formal['task_ids']],expected_tasks=formal['candidate_total_tasks']),'quotas_checked':quotas,'actual_formal_task_ids':len(formal['task_ids']),'formal_split_frozen':False,'original_98_unit_log_sha256':hashlib.sha256(Path('artifacts/p0-p1-20261023/unit-delivery.txt').read_bytes()).hexdigest(),'original_2_legacy_log_sha256':hashlib.sha256(Path('artifacts/p0-p1-20261023/legacy-regression.txt').read_bytes()).hexdigest()}
 (out/'report.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k not in ('quotas_checked',)},ensure_ascii=False))
if __name__=='__main__':main()

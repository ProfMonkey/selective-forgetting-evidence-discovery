"""Delivery integrity only. Never upgrades semantic/statistical/formal gates."""
from pathlib import Path
import sys,json,zipfile,hashlib,subprocess
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import digest
from evidence_platform.protocol_r3.final_gate import permit_start_ai_review

def main():
 E=R/'evidence/ai-review-20261023';A=R/'artifacts/ai-review-20261023';C=R/'configs/final-execution-20261023/ai-review';checks=[]
 load=lambda p:json.loads(p.read_text())
 def check(n,yes,d):checks.append(dict(check=n,status='PASS' if yes else 'FAIL',detail=d))
 archive=R.parents[1]/'ai-review-inputs/科研 r1/关联证据发现_Gminus完整源码与历史证据_20261023.zip'
 with zipfile.ZipFile(archive) as z:manifest=json.loads(z.read('SOURCE_AND_ARTIFACT_HASHES.json'))['files']
 selected={f:h for f,h in manifest.items() if f.startswith(('artifacts/','evidence/protocols/','docs/final-execution-20261023/gminus/','configs/final-execution-20261023/gminus/'))}
 bad=[f for f,h in selected.items() if not (R/f).is_file() or hashlib.sha256((R/f).read_bytes()).hexdigest()!=h]
 check('historical_artifacts_protocols_and_gminus_bytes_preserved',not bad,dict(files=len(selected),mismatches=bad))
 for path in ['src/evidence_platform/protocol_r3/statistics.py','src/evidence_platform/protocol_r3/evaluation.py','src/evidence_platform/protocol_r3/provenance_metrics.py','src/evidence_platform/protocol_r3/reliability.py','src/evidence_platform/protocol_r3/oracle.py','src/evidence_platform/protocol_r3/core.py']:
  check('approved_core_unchanged:'+path,(R/path).read_bytes()==subprocess.check_output(['git','show','b9d33ac:'+path],cwd=R),{})
 packet=R/'artifacts/gminus-20261023/human-handoff-v2'
 for name in ['manifest.json','package-v2-manifest.json']:
  m=load(packet/name);bad=[f for f,h in m['files'].items() if hashlib.sha256((packet/f).read_bytes()).hexdigest()!=h];check('original_empty_human_package:'+name,not bad,dict(files=len(m['files']),mismatches=bad))
 arms=[load(packet/f'reviewer_{arm}/responses_to_fill.json') for arm in ['A','B']];check('human_records_not_backfilled',all(x['reviewer_id'] is None and x['decision'] is None for arm in arms for x in arm),dict(human_requirement='REMOVED',historical_completed=0))
 rows=load(A/'reconciled-delivery/AI_REVIEW_21_CASES.json');check('21_reconciled_not_formal_gold',len(rows['entries'])==21 and all(not x['may_be_used_as_complete_formal_truth'] for x in rows['entries']),dict(items=21,formal_tasks=0))
 by={x['task_id']:x for x in rows['entries']};check('known_corrections_preserved',len(by['dev-05']['raw_input']['explicit_goal_fields'])==2 and by['dev-11']['deterministic_check']['positive_entails'] is False and 'NOT_DECLARED' in by['dev-14']['Gminus_status'] and by[None]['review_status']=='UNJUDGED',dict(cases=['dev-05','dev-11','dev-14','Lennon-authorship']))
 source={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((R/'src').rglob('*.py'))}
 for folder,n,proofs in [('pipeline-policy-final',7,4),('gminus-policy-final',10,6),('multifact-policy-final',45,45)]:
  d=load(A/folder/'independent-replay.json');pin=load(A/folder/'source-fingerprints.json');check(folder,d['runs']==n and d['proofs']==proofs and d['signatures']==n and d.get('ledgers',d.get('ledger'))==n and pin==source,d)
 rep=load(A/'ircot-historical-replay.json');check('historical_IRCoT_replay_not_new_generation',rep['runs']==rep['proofs']==2,rep)
 policy=load(C/'AI_REVIEW_POLICY.json');certs=list((A/'pipeline-policy-final').glob('*-certificate.json'));check('runtime_policy_and_formal_candidate_policy_same_hash',all(x['policy']==policy for x in map(load,certs)),dict(certificates=len(certs),policy_hash=digest(policy)))
 full=load(A/'full-suite-policy-final/result.json');unit=(A/'unit-policy-final.txt').read_text();check('actual_full_and_unit_exit_zero',full['collected']==357 and full['failed']==0 and full['exit_status']==0 and 'Ran 195 tests' in unit and unit.rstrip().endswith('OK'),full)
 q=load(A/'quality-controls-v1/quality_report.json');check('quality_claim_scope_honest',q['adjudicated_controls']==21 and q['control_errors']==0 and q['control_abstentions']==3 and q['general_NL_accuracy'] is None and q['formal_validation'] is False,q)
 mf=load(C/'FORMAL_RUN_MANIFEST.json');g=load(C/'FORMAL_GATES.json');error=None
 try:permit_start_ai_review(g['gates'],mf,policy)
 except PermissionError as e:error=str(e)
 check('canonical_guard_not_human_count_and_still_blocks_scientific_gaps',mf['human_requirement']=='REMOVED' and mf['start_permitted'] is False and not mf['task_ids'] and error and 'QUALITY_BLOCKED' in error and 'HUMAN' not in error,dict(result=error))
 for gate in g['gates']:
  for p in gate['evidence']:
   if p=='evidence/ai-review-20261023/DELIVERY_BINDING_AUDIT.json':continue
   check('gate_path:'+str(gate['id']),(R/p).is_file(),dict(path=p))
 no_model=not (R.parent/'flan-t5-base-7bcac572/model.safetensors').exists();check('current_model_resource_not_falsely_claimed',no_model,dict(weights_present_at_prior_runtime_location=not no_model,new_weights_download=False,new_paid_API_calls=0))
 r=dict(status='PASS_DELIVERY_INTEGRITY' if all(x['status']=='PASS' for x in checks) else 'FAIL_DELIVERY_INTEGRITY',scope='artifact_bindings_and_dev_evidence_only_NOT_formal_semantic_or_statistical_certification',checks=checks)
 (E/'SOURCE_FINGERPRINTS.json').write_text(json.dumps(source,indent=2));(E/'DELIVERY_BINDING_AUDIT.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(json.dumps(dict(status=r['status'],checks=len(checks),failures=[x for x in checks if x['status']=='FAIL']),ensure_ascii=False))
 if r['status'].startswith('FAIL'):raise SystemExit(1)
if __name__=='__main__':main()

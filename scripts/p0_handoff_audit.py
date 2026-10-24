"""Evidence integrity checks, not a scientific/formal readiness certification."""
import json,hashlib,subprocess,ast
from pathlib import Path
R=Path.cwd();A=R/'artifacts/p0-closure-20261023';C=R/'configs/final-execution-20261023/p0-closure';E=R/'evidence/p0-closure-20261023'
def load(p):return json.loads(Path(p).read_text())
def main():
 out=A/'handoff-audit-temporal-final';out.mkdir(exist_ok=False);checks=[]
 def check(name,yes,detail):
  checks.append({'check':name,'status':'PASS' if yes else 'FAIL','detail':detail})
 source={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('src/evidence_platform').rglob('*.py')};from sys import path;path.insert(0,str(R/'src'));from evidence_platform.protocol_r3.core import digest
 tested_commit='ec2774b0c865a88c4def52a978ae8d76650e560d'
 tested_source={f:hashlib.sha256(subprocess.check_output(['git','show',tested_commit+':'+f])).hexdigest() for f in source}
 only_changed=[f for f in source if source[f]!=tested_source[f]]
 check('tested_vs_final_source_scope',only_changed==['src/evidence_platform/protocol_r3/approved_operations.py'] and "SAME_POINT_TARGET_REQUIRED" in Path(only_changed[0]).read_text(),{'executed_model_and_method_commit':tested_commit,'changed_in_final_source':only_changed,'validation':'same-point rejection has new unit and full suite; unchanged legacy/model branches not falsely claimed rerun'})
 runrows=load(A/'method-pilot-delivery/runs.json');reports=[load(A/'method-pilot-delivery'/(r['run_id']+'.json')) for r in runrows]
 check('all_400_method_runs_completed_same_K_and_source',len(reports)==400 and all(r['phase1_stop']=='COMPLETED' and r['phase2_stop']=='COMPLETED' and r['opened']<=r['K'] and r['actual_configuration']['source_hash']==digest(tested_source) for r in reports),{'runs':len(reports),'formal':False})
 replay=load(A/'method-pilot-delivery/independent-replay.json');check('independent_method_replay',replay['runs']==400 and replay['proofs']==262,replay)
 old=Path('artifacts/final-execution-20261023/legacy-pilot-v1');fail=[r for r in load(old/'runs.json') if r['phase1_stop']=='TECH_ERROR'];check('prior_three_multifact_failures_preserved',len(fail)==3,fail)
 full=load(A/'full-suite-temporal-final/result.json');check('full_tests_actual_zero_failure',full['collected']==314 and full['failed']==0 and full['exit_status']==0,full)
 pub=load(A/'public-pipeline-temporal-final/independent-replay.json');check('public_pipeline_actual_replay',pub['runs']==4 and pub['proofs']==6,pub)
 model=load(A/'ircot-controls-real-delivery/summary.json');models=[load(A/'ircot-controls-real-delivery'/(r['run_id']+'.json')) for r in load(A/'ircot-controls-real-delivery/runs.json')];check('actual_model_latest_source_binding',model['runs']==2 and model['model_calls']==7 and all(r['actual_configuration']['source_hash']==digest(tested_source) for r in models),model)
 h=load(A/'human-handoff-v1/manifest.json');check('no_fake_human_annotations',h['real_first_reviews']==h['real_adjudications']==h['real_summary_verifications']==0,h['status'])
 cat=load(A/'catalog-v1/report.json');check('catalog_not_inflated_to_independent_1200',cat['actual_development_tasks']==20 and cat['documented_conservative_family_components']==1 and cat['formal_tasks']==0,cat['status'])
 protected=[Path('src/evidence_platform/protocol_r3/statistics.py'),Path('configs/formal-preparation/FORMAL_READINESS.json'),*Path('evidence/protocols').glob('*')];unchanged=all(p.read_bytes()==subprocess.check_output(['git','show','2e8c2a2:'+str(p)]) for p in protected if p.is_file());check('approved_protocol_and_official_statistics_preserved',unchanged,{'files':len(protected)})
 mf=load(C/'FORMAL_RUN_MANIFEST.json');check('formal_start_remains_denied',mf['start_permitted'] is False and not mf['task_ids'] and not mf['run_ids'],mf['reason'])
 for p in [*Path('scripts').glob('p0_*.py'),*Path('src/evidence_platform').rglob('*.py')]:ast.parse(p.read_text())
 E.mkdir(exist_ok=True);report={'status':'PASS_DELIVERY_BINDINGS' if all(c['status']=='PASS' for c in checks) else 'FAIL_DELIVERY_BINDINGS','checks':checks,'scope':'evidence integrity only, not rule completion/statistical calibration/formal experiment admission','formal':False};put=lambda p,v:Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2));put(out/'report.json',report);put(E/'DELIVERY_BINDING_AUDIT.json',report);put(E/'SOURCE_FINGERPRINTS.json',source);put(E/'EXECUTED_MODEL_AND_METHOD_SOURCE_EC2774.json',tested_source)
 for g in load(C/'FORMAL_GATES.json'):
  for p in g['evidence']:assert Path(p).is_file(),p
 print(report['status'],len(checks),'checks')
 if report['status'].startswith('FAIL'):raise SystemExit(1)
if __name__=='__main__':main()

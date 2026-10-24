from pathlib import Path
import json,subprocess,time,hashlib,sys
R=Path(__file__).resolve().parents[1];A=R/'artifacts/recovery-current-20261024';E=R/'evidence/recovery-current-20261024'
while not (A/'new-benchmark/MANIFEST.json').exists() or not (A/'full-suite-portable/result.json').exists():time.sleep(2)
assert json.loads((A/'full-suite-portable/result.json').read_text())['exit_status']==0
assert json.loads((A/'paired-replacement/STATUS.json').read_text())['recorded']==150
assert json.loads((A/'FAULT_CAMPAIGN.json').read_text())['passed']==64
assert json.loads((A/'FORENSICS.json').read_text())['candidate_signature_valid']
subprocess.run(['git','add','src/evidence_platform/protocol_r3/durable_delivery.py','tests/r3/test_delivery_recovery_current.py','scripts/current_launch.py','scripts/current_fetch_model.py'],cwd=R,check=True);subprocess.run(['git','commit','-m','Verify relocated copies and freeze scoped benchmark launch [skip ci]'],cwd=R,check=True)
plan={'scope':'fixed new authored structured heldout benchmark descriptive; NOT whole-protocol confirmation','N':10000,'K':[4,8,16,32,64],'primary_K':16,'seed':0,'stochastic_policies':0,'methods':30,'heldout_tasks':240,'heldout_families':80,'planned_cells':36000,'primary_reference':'complete noncopy variant0 with >1 minimal positive route','primary_pairs':['spindle-recursive','spindle-rank_best','spindle-bfs_observed'],'comparison_family':'3 comparisons x2 SR outcomes jointly Holm only if justified','bootstrap_B_candidate':10000,'MC_draws_candidate':100000,'seed_candidate':20261022,'fixed_stratum_weights':'original applicable task counts n_h/n','cluster':'whole family incl all variants, methods, budgets','formal_inference':False,'reason':'no unjustified sign-exchangeability or population IID assertion','failures':'reliability raw/adjusted/NA unchanged; no failure filtering','unknown':'original unknown targets retained, no manufactured point claims','Yen_scope':'variant0 explicit point-link paid graph only, unsupported cells retained as status','code':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'data_hash':hashlib.sha256((A/'new-benchmark/MANIFEST.json').read_bytes()).hexdigest(),'root_gate_evidence':['FORENSICS.json','FAULT_CAMPAIGN.json','RACE_COMMANDS.json','paired-replacement/STATUS.json','full-suite-portable/result.json'],'root_logger_gate':'PASS restricted mechanism/replacement only','historical_actor_identified':False}
(A/'FROZEN_RUN_PLAN.json').write_text(json.dumps(plan,indent=2));ps=[];start=time.monotonic()
for i in range(8):
 cmd=[sys.executable,'scripts/current_matrix.py','heldout',str(i)];f=(E/f'heldout-{i}.txt').open('x');p=subprocess.Popen(cmd,cwd=R,stdout=f,stderr=subprocess.STDOUT);ps.append((p,f,cmd))
rows=[]
for i,(p,f,cmd) in enumerate(ps):
 code=p.wait();f.close();rows.append({'worker':i,'command':cmd,'exit_code':code,'controller_seconds':time.monotonic()-start});(E/'MATRIX_COMMANDS.json').write_text(json.dumps(rows,indent=2));print(i,code,flush=True)
assert all(x['exit_code']==0 for x in rows)

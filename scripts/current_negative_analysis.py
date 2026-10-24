from pathlib import Path
import sys,json,time,csv
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.provenance_metrics import negative_output_bounds
A=R/'artifacts/recovery-current-20261024'
while not (A/'analysis/STATUS.json').exists():time.sleep(5)
T={t['task_id']:t for t in json.loads((A/'new-benchmark/TASKS.json').read_text())};G=json.loads((A/'new-benchmark/TRUTH.json').read_text());rows=list(csv.DictReader((A/'analysis/all_methods_per_task_results.csv').open()));out=[]
for name in sorted({r['method'] for r in rows}):
 for K in ['4','8','16','32','64']:
  frame=[]
  for r in rows:
   if r['method']!=name or r['K']!=K:continue
   t=T[r['task_id']];tr=G[r['task_id']];pos=bool(tr['positive']['routes']);neg=bool(tr['negative']['routes']);state='CONFLICT' if pos and neg else 'SUPPORT_ONLY' if pos else 'REFUTE_ONLY' if neg else 'NEITHER';q=json.loads((R/r['report_path']).read_text());frame.append({'task_id':r['task_id'],'truth_complete':t['complete'],'reference_state':state,'positive_claim_observed':q.get('positive_claim_observed'),'output_complete_trusted':q.get('output_complete_trusted',False)})
  bounds=negative_output_bounds(frame);out.append({'method':name,'K':int(K),**{k:v for k,v in bounds.items() if k!='tasks'},'known_negative_tasks_retained':True,'Yen_caution':'includes unrun out-of-domain outputs as unknown; do not equate to method false proof'})
(A/'analysis/FPR_IDENTIFICATION_BOUNDS.json').write_text(json.dumps(out,indent=2));print('FPR bounds',len(out),flush=True)

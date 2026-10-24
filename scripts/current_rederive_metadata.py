"""Make new replacement-table provenance match its new-run scores; history untouched."""
from pathlib import Path
import csv,json,hashlib,shutil,sys
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'));from evidence_platform.protocol_r3.core import Fact
A=R/'artifacts/recovery-current-20261024';p=A/'analysis/replacement_development.csv';rows=list(csv.DictReader(p.open()));original=json.loads((R/'artifacts/method-diagnosis-20261024/difficulty-v2/FROZEN_DEVELOPMENT_MANIFEST.json').read_text());case=next(c for c in original['cases'] if c['metadata']['mechanism']=='chain_budget' and c['metadata']['level']==0);E={Fact(**f).key for fs in case['records'].values() for f in fs};shutil.copy2(p,p.with_name('replacement_development_first_derivation.csv'));count=0
for row in rows:
 if row['replacement']!='True':continue
 r=json.loads((R/row['new_report']).read_text());row['old_proof_delivery_status']=row.get('proof_delivery_status');row.update(report_path=row['new_report'],report_sha256=hashlib.sha256((R/row['new_report']).read_bytes()).hexdigest(),log_path=str(Path(row['new_report']).with_suffix('.jsonl')),log_sha256=r['log_sha256'],proof_delivery_status='VERIFIED_NEW_ID_REPLACEMENT',public_task_id=r['identity']['task_id'],config_hash=r['identity']['config_hash'],protocol_hash=r['identity']['protocol_hash'],scope='DEVELOPMENT_PAIRED_REPLACEMENT_NOT_OLD_HISTORY',opened=r['opened'],queries=r['retrieval_calls'],seconds=r['total_seconds'],phase1_stop=r['phase1_stop'],phase2_stop=r['phase2_stop'],native_stop=r['stop']);count+=1
 seen=set();mids=set();B=None;nonref=0;queries=[]
 for event in map(json.loads,(R/row['log_path']).read_text().splitlines()):
  if event['kind']=='retrieval':queries.append((event['query'],tuple(event['ids'])))
  if event['kind']=='exposure' and event['mid'] not in mids:
   mids.add(event['mid']);found={Fact(**json.loads(x)).key for x in event['content'].splitlines() if x};seen|=found;nonref+=not bool(found&E)
   if B is None and E<=seen:B=len(mids)
 row.update(A_open=B,B_open=B,after_B=len(mids)-B if B is not None else None,unique_facts=len(seen),nonpositive_reference_body_count=nonref,branch_created=None,branch_selected=None,exact_repeated_query_results=len(queries)-len(set(queries)))
 for pol in ['positive','negative']:
  for k,v in r.get('metrics',{}).get(pol,{}).items():
   if k.startswith(('SR_','ER_')):row[pol+'_'+k]=v
  for k,v in r.get('source_metrics',{}).get(pol,{}).items():
   if k.startswith('SC_'):row[pol+'_'+k]=v
  for k,target in [('search','search'),('proof','proof')]:row[pol+'_'+target+'_adjusted']=r.get('reliability',{}).get(pol,{}).get('adjusted',{}).get(k)
cols=list(dict.fromkeys(k for r in rows for k in r));f=p.open('w');w=csv.DictWriter(f,cols);w.writeheader();w.writerows(rows);f.close();(A/'analysis/REPLACEMENT_METADATA_ALIGNMENT.json').write_text(json.dumps({'aligned_cells':count,'original_history_unchanged':True,'first_new_derivation_retained':True,'only_provenance_alignment_no_method_or_metric_rule_change':True},indent=2));print('replacement provenance aligned',count)

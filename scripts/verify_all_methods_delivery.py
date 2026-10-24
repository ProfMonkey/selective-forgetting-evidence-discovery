"""Nonmutating final-delivery verification. Does not rerun search or CI."""
from pathlib import Path
import json,csv,hashlib,collections
R=Path(__file__).resolve().parents[1];O=R/'artifacts/all-methods-20261024'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 m=json.loads((O/'all_methods_run_manifest.json').read_text());checked=0;missing=[]
 for row in m['rows']:
  if not row.get('report_path'):continue
  p=R/row['report_path'];assert sha(p)==row['report_sha256'];checked+=1
  if row.get('log_path'):assert sha(R/row['log_path'])==row['log_sha256']
  if (row.get('proof_delivery_status') or '').startswith('NA_'):missing.append(row['report_path'])
 with (O/'all_methods_per_task_results.csv').open() as f:rows=list(csv.DictReader(f))
 assert len(rows)==6560 and len({(r['task'],r['method'],r['K'],r['seed']) for r in rows})==6560
 assert sum(r['status']=='EXECUTED' for r in rows)==4435
 assert len(missing)==1
 bad=next(r for r in rows if r['proof_delivery_status'].startswith('NA_'));assert bad['positive_SR_route_proof']=='' and bad['positive_proof_adjusted']=='' and bad['positive_search_adjusted']!=''
 assert m['formal_confirmatory_runs']==0
 result={'status':'PASS_DELIVERY_CONSISTENCY_NOT_FORMAL_READINESS','reports_hashed':checked,'csv_cells':len(rows),'actual_executed':4435,'expected_preserved_proof_NA':1,'formal_runs':0,'search_not_rerun':True,'CI_not_triggered':True}
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()

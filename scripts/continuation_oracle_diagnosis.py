"""Post-freeze gold-only body-cost lower bounds, never supplied to methods."""
from pathlib import Path
import json,itertools,sys,collections
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import Fact
B=R/'artifacts/closure-20261024/new-benchmark-v2';A=R/'artifacts/continuation-20261025';tasks=json.loads((B/'TASKS.json').read_text());truth=json.loads((B/'TRUTH.json').read_text());rows=[]
for t in tasks:
 if t['split']!='heldout' or not t['complete']:continue
 routes=[set(r) for r in truth[t['task_id']]['positive']['routes']]
 if not routes:continue
 E=set().union(*routes);records=[{Fact(**f).key for f in fs}&E for fs in truth[t['task_id']]['records'].values()];records=[f for f in records if f];bound=None
 for n in range(1,len(records)+1):
  if any(E<=set().union(*selected) for selected in itertools.combinations(records,n)):bound=n;break
 rows.append({'task_id':t['task_id'],'family_id':t['family_id'],'variant':t['variant'],'stratum':t['stratum'],'routes':len(routes),'oracle_body_lower_bound_for_all_routes':bound,'full_authored_local_record_count_including_interference':len(truth[t['task_id']]['records'])+[2,6,12][t['variant']],'not_a_search_baseline':True})
primary=[r for r in rows if r['variant']==0 and r['routes']>1];result={'scope':'post-freeze explanatory diagnostic; no algorithm access and no parameter selection','primary_tasks':len(primary),'primary_max_oracle_body_lower_bound':max(r['oracle_body_lower_bound_for_all_routes'] for r in primary),'primary_max_local_records':max(r['full_authored_local_record_count_including_interference'] for r in primary),'all_primary_local_records_within_K16':all(r['full_authored_local_record_count_including_interference']<=16 for r in primary),'limits':'does not include costs of discovering unknown IDs or necessary navigation; not a feasible algorithm or a claim about open-world completeness','rows':rows};(A/'ORACLE_COST_DIAGNOSIS.json').write_text(json.dumps(result,indent=2));print({k:v for k,v in result.items() if k!='rows'})

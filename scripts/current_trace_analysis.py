from pathlib import Path
import sys,json,time,csv,collections
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import Fact
A=R/'artifacts/recovery-current-20261024'
while not (A/'analysis/STATUS.json').exists():time.sleep(3)
G=json.loads((A/'new-benchmark/TRUTH.json').read_text());rows=[]
with (A/'analysis/all_methods_per_task_results.csv').open() as f:
 for r in csv.DictReader(f):
  if r['method'] not in ['spindle','recursive'] or r['K']!='64' or r['status']!='EXECUTED' or int(r['positive_routes'])==0:continue
  routes=[set(F) for F in G[r['task_id']]['positive']['routes']];E=set().union(*routes);seen=set();mids=set();a=b=None;nonreference=0;querybranches=set();actions=collections.Counter()
  for e in map(json.loads,(R/r['report_path']).with_suffix('.jsonl').read_text().splitlines()):
   if e['kind']=='retrieval':querybranches.add(e['query'])
   if e['kind']=='method_action':actions[e.get('action','native_payload')]+=1
   if e['kind']=='exposure' and e['mid'] not in mids:
    mids.add(e['mid']);found={Fact(**json.loads(x)).key for x in e['content'].splitlines() if x};seen|=found;nonreference+=not bool(found&E)
    if a is None and any(F<=seen for F in routes):a=len(mids)
    if b is None and all(F<=seen for F in routes):b=len(mids)
  rows.append({'task_id':r['task_id'],'family_id':r['family_id'],'method':r['method'],'stratum':r['stratum'],'variant':r['variant'],'routes':len(routes),'K':64,'A':a,'B':b,'C':len(mids),'A_to_B':b-a if a is not None and b is not None else None,'B_to_C':len(mids)-b if b is not None else None,'nonreference_body_opens':nonreference,'query_branches':len(querybranches),'actions':json.dumps(actions),'qualification':'nonreference is observational, not proof an action is dispensable'})
p=A/'analysis/TRACE_MILESTONES.csv';f=p.open('w');w=csv.DictWriter(f,list(rows[0]) if rows else ['task_id']);w.writeheader();w.writerows(rows);f.close();summary=[]
for name in ['spindle','recursive']:
 rr=[r for r in rows if r['method']==name]
 def mean(k):
  x=[r[k] for r in rr if r[k] is not None];return sum(x)/len(x) if x else None
 summary.append({'method':name,'positive_tasks':len(rr),'A_reached':sum(r['A'] is not None for r in rr),'B_reached':sum(r['B'] is not None for r in rr),'mean_A_on_reached':mean('A'),'mean_B_on_reached':mean('B'),'mean_C':mean('C'),'mean_B_to_C_on_reached':mean('B_to_C'),'mean_nonreference_body_opens':mean('nonreference_body_opens')})
(A/'analysis/TRACE_SUMMARY.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)

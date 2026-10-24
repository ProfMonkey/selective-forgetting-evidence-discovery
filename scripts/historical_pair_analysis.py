"""Read-only pair analysis of prior independently audited scalar rows."""
from pathlib import Path
import json,csv,itertools,collections,hashlib
R=Path(__file__).resolve().parents[1];p=R/'artifacts/method-diagnosis-20261024/OLD_ALIGNED_7560.csv';rows=list(csv.DictReader(p.open()));lookup={(r['batch'],r['task'],r['method'],int(r['K'])):r for r in rows};out=[]
for batch in sorted({r['batch'] for r in rows}):
 methods=sorted({r['method'] for r in rows if r['batch']==batch});tasks=sorted({r['task'] for r in rows if r['batch']==batch})
 for K in (4,8,16,32,64):
  for a,b in itertools.combinations(methods,2):
   c=collections.Counter();diff=[]
   for t in tasks:
    u=lookup.get((batch,t,a,K));v=lookup.get((batch,t,b,K))
    if not u or not v or u['SR_route_open']=='' or v['SR_route_open']=='':c['not_comparable']+=1;continue
    x=float(u['SR_route_open']);y=float(v['SR_route_open']);c['paired']+=1;c['both_full' if x==y==1 else 'only_A_full' if x==1 else 'only_B_full' if y==1 else 'neither_full']+=1;c['A_higher' if x>y else 'B_higher' if y>x else 'equal']+=1;diff.append(x-y)
   out.append({'batch':batch,'K':K,'A':a,'B':b,**dict(c),'mean_SR_difference':sum(diff)/len(diff) if diff else None,'inference':'historical fixed sample; previously exposed; not new confirmation'})
(R/'artifacts/all-methods-20261024/HISTORICAL_7560_PAIRS.json').write_text(json.dumps({'input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'rows_read':len(rows),'pair_summaries':out},indent=2));print('read',len(rows),'pair summaries',len(out))

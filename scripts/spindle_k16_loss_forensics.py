"""Reproduce the v1 K16 loss audit from immutable development family archives."""
from pathlib import Path
import sys,json,csv,zipfile,collections
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from evidence_platform.protocol_r3.core import Fact
from spindle_v1_diagnose import trace_stats
A=R/'artifacts/spindle-rank-aware-v1-20261025';O=R/'artifacts/spindle-k16-v2-20261025'
B=R.parent/'rank-v1-recovery/controlled_data_and_truth_20261025/artifacts/closure-20261024/new-benchmark-v2'
def main():
 truth=json.loads((B/'TRUTH.json').read_text());rows=list(csv.DictReader(open(A/'SPINDLE_V1_PER_TASK_RESULTS.csv')));index={(r['task_id'],r['method'],int(r['K'])):r for r in rows};cases=[]
 for row in rows:
  if row['method']!='spindle_rank_aware_v1' or row['K']!='16' or not row['SR']:continue
  other=index[row['task_id'],'rank_best',16]
  if float(row['SR'])>=float(other['SR']):continue
  tid=row['task_id'];tr=truth[tid];E=set().union(*map(set,tr['positive']['routes']))
  with zipfile.ZipFile(A/'raw'/(row['family_id']+'.zip')) as z:
   path=row['run_id']+'/report.json';report=json.loads(z.read(path));events=[json.loads(s) for s in z.read(path[:-5]+'.jsonl').splitlines()];facts={Fact(**json.loads(s)).key for e in events if e['kind']=='exposure' for s in e['content'].splitlines()};missing=E-facts;needed={mid for mid,fs in tr['records'].items() if any(Fact(**f).key in missing for f in fs)};ranks={};selections=[];opened=set();first={}
   for e in events:
    if e['kind']=='retrieval':
     for i,mid in enumerate(e['ids'],1):first.setdefault(mid,{'rank':i,'query':e['query'],'before_open_count':len(opened)})
    if e['kind']=='exposure':opened.add(e['mid'])
    if e['kind']=='method_action':
     n=e.get('native',{})
     if n.get('kind')=='ranking_observed':
      for i,mid in enumerate(n['ranked_ids'],n['offset']+1):ranks.setdefault(mid,{})[n['query']]=i
     if n.get('kind')=='candidate_selected':
      for mid in needed-opened:
       if mid in ranks:
        rr=ranks[mid];best=min(rr.values());selbest=min(n['query_ranks'].values());selections.append({'missed_id':mid,'selected_id':n['memory_id'],'ordinal':len(opened)+1,'missed_best_rank':best,'selected_best_rank':selbest,'missed_query_count':len(rr),'selected_query_count':len(n['query_ranks']),'fair':n['fairness_turn'],'rank_inversion':best<selbest,'rrf_missed':sum(1/(60+r) for r in rr.values()),'rrf_selected':n['fusion_score']})
   detail=trace_stats(report,events,tr);cases.append({'task_id':tid,'family_id':row['family_id'],'variant':int(row['variant']),'stratum':row['stratum'],'SR':float(row['SR']),'rank_best_SR':float(other['SR']),'missing_facts':len(missing),'missing_relations':dict(collections.Counter(f['relation'] for fs in tr['records'].values() for f in fs if Fact(**f).key in missing)),'missing_alias':any(f['relation']=='alias' and Fact(**f).key in missing for fs in tr['records'].values() for f in fs),'missing_candidates':{mid:first.get(mid) for mid in sorted(needed)},'ranking_competition':selections,'trace':detail})
 # Stable order for exact audit reproducibility; set iteration is not an experimental decision.
 for c in cases:c['ranking_competition'].sort(key=lambda s:(s['ordinal'],s['missed_id']))
 summary={'loss_tasks':len(cases),'by_variant':dict(collections.Counter(c['variant'] for c in cases)),'missing_alias_tasks':sum(c['missing_alias'] for c in cases),'retrieved_missing_task_n':sum(any(v is not None for v in c['missing_candidates'].values()) for c in cases),'not_retrieved_missing_task_n':sum(any(v is None for v in c['missing_candidates'].values()) for c in cases),'rank_inversion_task_n':sum(any(s['rank_inversion'] for s in c['ranking_competition']) for c in cases),'fair_pending_task_n':sum(any(s['fair'] for s in c['ranking_competition']) for c in cases),'not_causal_attribution':'score inversions and pending queues are retrospective diagnostics; require reruns to establish policy effect'}
 out={'summary':summary,'cases':cases};dest=O/'K16_LOSS_FORENSICS_REPRODUCED.json';dest.write_text(json.dumps(out,indent=2));original=json.loads((O/'K16_LOSS_FORENSICS.json').read_text());assert original['summary']==json.loads(json.dumps(summary));print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

"""Full-cohort descriptive analysis. No heldout, parameter grid, or result deletion."""
from pathlib import Path
import csv,json,hashlib,collections,statistics,zipfile
R=Path(__file__).resolve().parents[1];A=R/'artifacts/spindle-k16-v2-20261025/age-fair-extension';P=R/'configs/spindle-k16-v2-20261025/AGE_FAIR_EXTENSION_PLAN.json'
def mean(xs):
 xs=[x for x in xs if x is not None];return statistics.mean(xs) if xs else None
def writecsv(p,rows):
 fields=list(dict.fromkeys(k for r in rows for k in r))
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fields);w.writeheader();w.writerows({k:json.dumps(v) if isinstance(v,(list,dict)) else v for k,v in r.items()} for r in rows)
def main():
 p=json.loads(P.read_text());rows=[];archives=[]
 for path in sorted((A/'raw').glob('*.zip')):
  with zipfile.ZipFile(path) as z:
   assert z.testzip() is None
   rr=json.loads(z.read('ROWS.json'));assert rr==json.loads((A/'rows'/(path.stem+'.json')).read_text())
   for r in rr:
    assert r['split']=='development' and r['task_id'] in p['task_ids']
    if r['status']=='EXECUTED_REPLAYED':
     rp=r['run_id']+'/report.json';report=json.loads(z.read(rp));log=z.read(rp[:-5]+'.jsonl');assert hashlib.sha256(log).hexdigest()==r['log_sha256']==report['log_sha256'];assert r['independent_replay']['metrics_recomputed'] and report['opened']<=r['K'];assert not report['formal_admission']
   rows+=rr
  archives.append({'family':path.stem,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size,'rows':len(rr)})
 expected={(t,m,k) for t in p['task_ids'] for m in p['methods'] for k in p['K']};actual=[(r['task_id'],r['method'],r['K']) for r in rows];assert len(expected)==len(actual)==len(set(actual)) and expected==set(actual)
 assert all(r['status']!='HARNESS_FAILED' for r in rows),'RETAIN_FAILED_AND_REPAIR_BEFORE_CANDIDATE_SELECTION'
 groups=[]
 for m in p['methods']:
  for k in p['K']:
   rs=[r for r in rows if r['method']==m and r['K']==k];subs=[('all','all','all',rs)]
   for v in [0,1,2]:subs.append(('variant','all',v,[r for r in rs if r['variant']==v]))
   for h in ['chain','multiroute','hub','negative']:
    for v in [0,1,2]:subs.append(('stratum_variant',h,v,[r for r in rs if r['stratum']==h and r['variant']==v]))
   for scope,h,v,rr in subs:
    pos=[r for r in rr if r['complete'] and r['positive_routes']>0];run=[r for r in rr if r['status']=='EXECUTED_REPLAYED']
    groups.append({'method':m,'K':k,'scope':scope,'stratum':h,'variant':v,'n':len(rr),'positive_n':len(pos),'applicable_n':len(run),'SR':mean(r['SR'] for r in pos),'ER':mean(r['ER'] for r in pos),'proof_SR':mean(r['proof_SR'] for r in pos),'proof_success':mean(float(r['proof_success']) for r in pos),**{x:mean(r[x] for r in run) for x in ['opened','queries','acquisition_seconds','pipeline_seconds']}})
 get=lambda m,k,scope='all',h='all',v='all':next(r for r in groups if (r['method'],r['K'],r['scope'],r['stratum'],r['variant'])==(m,k,scope,h,v))
 index={(r['task_id'],r['method'],r['K']):r for r in rows};paired=[];byfamily=collections.defaultdict(list)
 for t in p['task_ids']:
  for k in p['K']:
   base=index[t,'spindle_rank_aware_v1',k]
   for m in p['methods']:
    other=index[t,m,k];r={key:base[key] for key in ['task_id','family_id','stratum','variant','complete','positive_routes']};r.update(method=m,K=k,delta_SR=other['SR']-base['SR'] if base['SR'] is not None and other['SR'] is not None else None,delta_queries=other.get('queries',0)-base.get('queries',0));paired.append(r);byfamily[r['family_id'],m,k].append(r)
 families=[{'family_id':f,'method':m,'K':k,'positive_n':sum(r['delta_SR'] is not None for r in rs),'delta_SR_macro':mean(r['delta_SR'] for r in rs),'delta_queries':mean(r['delta_queries'] for r in rs)} for (f,m,k),rs in sorted(byfamily.items())]
 candidates=[]
 for m in p['selection']['eligible_candidates']:
  low={k:get(m,k)['SR']-get('spindle_rank_aware_v1',k)['SR'] for k in [4,8]};subs=[get(m,k,'stratum_variant',h,v)['SR']-get('spindle_rank_aware_v1',k,'stratum_variant',h,v)['SR'] for k in [4,8] for h in ['chain','multiroute','hub','negative'] for v in [0,1,2] if get(m,k,'stratum_variant',h,v)['SR'] is not None];delta=get(m,16)['SR']-get('spindle_rank_aware_v1',16)['SR'];ok=min(low.values())>=-.02-1e-12 and min(subs)>=-.10-1e-12 and delta>1e-12
  candidates.append({'method':m,'K16_SR':get(m,16)['SR'],'K16_delta_vs_v1':delta,'K4_delta':low[4],'K8_delta':low[8],'worst_low_budget_subgroup_delta':min(subs),'eligible_by_frozen_rule':ok,'K16_query_ratio':get(m,16)['queries']/get('spindle_rank_aware_v1',16)['queries'],'K16_acquisition_time_ratio':get(m,16)['acquisition_seconds']/get('spindle_rank_aware_v1',16)['acquisition_seconds']})
 eligible=[c for c in candidates if c['eligible_by_frozen_rule']];selected=max(eligible,key=lambda c:(c['K16_SR'],get(c['method'],8)['SR'],-get(c['method'],16)['queries']))['method'] if eligible else 'spindle_rank_aware_v1'
 decision={'selected':selected,'scope':'DEVELOPMENT_ONLY','candidates':candidates,'diagnostic_no_fair_methods_not_eligible':p['selection']['diagnostic_only'],'no_new_heldout_runs':True,'no_population_inference':True}
 accounting={'planned':len(expected),'actual_runs':sum(r['status']=='EXECUTED_REPLAYED' for r in rows),'not_applicable':sum(r['status']=='NOT_APPLICABLE_UNKNOWN_TIME' for r in rows),'missing':0,'duplicates':0,'families':len(archives),'tasks':len(p['task_ids']),'phase_states':dict(collections.Counter(r.get('phase1_stop','NA')+'/'+r.get('phase2_stop','NA') for r in rows)),'source_commits':sorted({r['code'] for r in rows})}
 for name,x in [('AGGREGATE.json',groups),('DEV_DECISION.json',decision),('ACCOUNTING.json',accounting),('RAW_MANIFEST.json',archives)]: (A/name).write_text(json.dumps(x,indent=2))
 writecsv(A/'PER_TASK_RESULTS.csv',rows);writecsv(A/'ABLATION_RESULTS.csv',groups);writecsv(A/'PAIRED_TASK_DIFFERENCES.csv',paired);writecsv(A/'PAIRED_FAMILY_DIFFERENCES.csv',families)
 # Repeated controls must exactly match v1 scientific outputs, time excluded.
 oldrows=list(csv.DictReader(open(R/'artifacts/spindle-rank-aware-v1-20261025/SPINDLE_V1_PER_TASK_RESULTS.csv')));old={(r['task_id'],r['method'],int(r['K'])):r for r in oldrows};checked=0
 for r in rows:
  if r['method'] not in ['spindle','rank_best','spindle_rank_aware_v1']:continue
  prior=old[r['task_id'],r['method'],r['K']]
  for key in ['SR','ER','proof_SR']:
   assert r.get(key)==(float(prior[key]) if prior[key] else None),(r['run_id'],key)
  for key in ['opened','queries']:
   assert r.get(key)==(int(prior[key]) if prior[key] else None),(r['run_id'],key)
  checked+=1
 (A/'CONTROL_REPLICATION.json').write_text(json.dumps({'checked_cells':checked,'same_scores_opens_queries':True,'new_control_attempts_retained':True},indent=2))
 print(json.dumps({'accounting':accounting,'decision':decision,'summary':[r for r in groups if r['scope']=='all']},indent=2))
if __name__=='__main__':main()

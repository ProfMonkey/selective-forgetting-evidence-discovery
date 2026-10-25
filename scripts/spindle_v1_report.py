"""Complete-cohort development report, pairing and decision; no test-set tuning."""
from pathlib import Path
import sys,json,csv,collections,statistics,hashlib,zipfile
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from spindle_v1_diagnose import trace_stats
O=R/'artifacts/spindle-rank-aware-v1-20261025';D=R/'docs/spindle-rank-aware-v1-20261025'
B=R.parent/'rank-v1-recovery/controlled_data_and_truth_20261025/artifacts/closure-20261024/new-benchmark-v2'
def mean(v):
 v=[x for x in v if x is not None];return statistics.mean(v) if v else None
def csvwrite(path,rows):
 keys=list(dict.fromkeys(k for r in rows for k in r))
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,keys);w.writeheader();w.writerows({k:json.dumps(v,sort_keys=True) if isinstance(v,(dict,list)) else v for k,v in r.items()} for r in rows)
def main():
 D.mkdir(exist_ok=True);plan=json.loads((R/'configs/spindle-rank-aware-v1-20261025/FROZEN_DEVELOPMENT_PLAN.json').read_text());tasks={t['task_id']:t for t in json.loads((B/'TASKS.json').read_text())};truth=json.loads((B/'TRUTH.json').read_text());families=sorted({tasks[t]['family_id'] for t in plan['task_ids']});rows=[];integrity=[]
 for fam in families:
  p=O/'raw'/(fam+'.zip')
  with zipfile.ZipFile(p) as z:
   assert z.testzip() is None
   raw=json.loads(z.read('ROWS.json'));assert raw==json.loads((O/'rows'/(fam+'.json')).read_text())
   for r in raw:
    assert r['split']=='development' and r['family_id']==fam and r['task_id'] in plan['task_ids']
    if r['status']=='EXECUTED_REPLAYED':
     report=json.loads(z.read(r['run_id']+'/report.json'));log=z.read(r['run_id']+'/report.jsonl');assert hashlib.sha256(log).hexdigest()==r['log_sha256']==report['log_sha256'];assert r['independent_replay']['metrics_recomputed'] and report['opened']<=r['K'];assert not report['formal_admission']
   rows+=raw
  integrity.append({'family':fam,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'rows':len(raw)})
 expected={(t,m,k) for t in plan['task_ids'] for m in plan['methods'] for k in plan['K']};actual=[(r['task_id'],r['method'],r['K']) for r in rows];assert len(actual)==len(set(actual))==len(expected) and set(actual)==expected
 assert not any(r['status']=='HARNESS_FAILED' for r in rows),'NO_COHORT_DECISION_WITH_UNRESOLVED_HARNESS_FAILURE'
 feature={}
 for tid in plan['task_ids']:
  tr=truth[tid];fs=[f for v in tr['records'].values() for f in v];reps=[json.dumps(v,sort_keys=True) for v in tr['records'].values()];g=tasks[tid]['goal']
  feature[tid]={'has_alias':any(f['relation']=='alias' for f in fs),'has_inverse':any(f['relation']=='inverse_link' for f in fs),'has_multifact':any(len(v)>1 for v in tr['records'].values()),'has_exact_record_copy':len(reps)!=len(set(reps)),'has_time_offset':any(f['start']!=g['start'] or f['end']!=g['end'] for f in fs),'feature_scope':'offline gold-local authored records; not policy input'}
 for r in rows:r.update(feature[r['task_id']])
 metrics=['SR','ER','proof_SR','opened','queries','acquisition_seconds','pipeline_seconds']
 aggregate=[]
 for m in plan['methods']:
  for k in plan['K']:
   base=[r for r in rows if r['method']==m and r['K']==k]
   groups=[('all','all','all',base)]
   for v in [0,1,2]:groups.append(('variant','all',v,[r for r in base if r['variant']==v]))
   for h in ['chain','multiroute','hub','negative']:
    groups.append(('stratum',h,'all',[r for r in base if r['stratum']==h]))
    for v in [0,1,2]:groups.append(('stratum_variant',h,v,[r for r in base if r['stratum']==h and r['variant']==v]))
   for rc in [0,1,2,3,'4plus']:
    groups.append(('positive_routes',str(rc),'all',[r for r in base if (r['positive_routes']>=4 if rc=='4plus' else r['positive_routes']==rc)]))
   for feat in ['has_alias','has_inverse','has_multifact','has_exact_record_copy','has_time_offset']:
    for flag in [False,True]:groups.append((feat,str(flag),'all',[r for r in base if r[feat]==flag]))
   for scope,h,v,rr in groups:
    pos=[r for r in rr if r['complete'] and r['positive_routes']>0];executed=[r for r in rr if r['status']=='EXECUTED_REPLAYED']
    aggregate.append(dict(method=m,K=k,scope=scope,stratum=h,variant=v,n=len(rr),positive_n=len(pos),applicable_n=len(executed),NA_n=len(rr)-len(executed),**{x:mean(r.get(x) for r in (pos if x in ['SR','ER','proof_SR'] else executed)) for x in metrics},proof_success_rate=mean(float(r['proof_success']) for r in pos),phase_failure_n=sum(r.get('phase1_stop','COMPLETED')!='COMPLETED' or r.get('phase2_stop','COMPLETED')!='COMPLETED' for r in executed)))
 by={(r['task_id'],r['method'],r['K']):r for r in rows};paired=[]
 for tid in plan['task_ids']:
  for k in plan['K']:
   base=by[tid,'spindle',k]
   for m in plan['methods']:
    other=by[tid,m,k];paired.append({k_:base[k_] for k_ in ['task_id','family_id','stratum','variant','positive_routes','complete']}|{'K':k,'method':m,'delta_SR':other['SR']-base['SR'] if other['SR'] is not None and base['SR'] is not None else None,'delta_queries':other.get('queries',0)-base.get('queries',0),'delta_opened':other.get('opened',0)-base.get('opened',0)})
 family_pairs=[]
 for fam in families:
  for k in plan['K']:
   for m in plan['methods']:
    p=[r for r in paired if r['family_id']==fam and r['K']==k and r['method']==m]
    family_pairs.append({'family_id':fam,'method':m,'K':k,'complete_positive_tasks':sum(r['delta_SR'] is not None for r in p),'mean_delta_SR':mean(r['delta_SR'] for r in p),'mean_delta_queries':mean(r['delta_queries'] for r in p)})
 def agg(m,k,scope='all',h='all',v='all'):return next(r for r in aggregate if (r['method'],r['K'],r['scope'],r['stratum'],r['variant'])==(m,k,scope,h,v))
 objective=lambda m:mean([agg(m,8)['SR'],agg(m,16)['SR']])
 candidates=[]
 for m in plan['methods'][-2:]:
  overall=agg(m,4)['SR']-agg('spindle',4)['SR'];sub=[agg(m,4,'stratum_variant',h,v)['SR']-agg('spindle',4,'stratum_variant',h,v)['SR'] for h in ['chain','multiroute','hub','negative'] for v in [0,1,2] if agg(m,4,'stratum_variant',h,v)['SR'] is not None]
  ok=overall>=-.02-1e-12 and min(sub)>=-.10-1e-12 and objective(m)>objective('spindle')+1e-12
  candidates.append({'method':m,'K8_K16_objective':objective(m),'delta_objective':objective(m)-objective('spindle'),'K4_overall_delta':overall,'K4_worst_stratum_variant_delta':min(sub),'passes_preregistered_guard_and_improvement':ok,'query_cost_ratio_K8':agg(m,8)['queries']/agg('spindle',8)['queries'],'query_cost_ratio_K16':agg(m,16)['queries']/agg('spindle',16)['queries']})
 eligible=[c for c in candidates if c['passes_preregistered_guard_and_improvement']]
 def order_candidate(c):
  return (c['K8_K16_objective'],-mean([agg(c['method'],8)['queries'],agg(c['method'],16)['queries']]))
 chosen=max(eligible,key=order_candidate)['method'] if eligible else 'spindle'
 decision={'status':'DEVELOPMENT_SELECTION_ONLY','selected':chosen,'original_objective':objective('spindle'),'candidates':candidates,'no_independent_test_run':True,'no_population_significance_claim':True,'predeclared_rule':plan['selection_rule']}
 csvwrite(O/'SPINDLE_V1_PER_TASK_RESULTS.csv',rows);csvwrite(O/'SPINDLE_V1_ABLATION_RESULTS.csv',aggregate);csvwrite(O/'SPINDLE_V1_TASK_PAIRED_DIFFERENCES.csv',paired);csvwrite(O/'SPINDLE_V1_FAMILY_PAIRED_DIFFERENCES.csv',family_pairs)
 (O/'AGGREGATE.json').write_text(json.dumps(aggregate,indent=2));(O/'DEV_DECISION.json').write_text(json.dumps(decision,indent=2));(O/'RAW_ARCHIVE_MANIFEST.json').write_text(json.dumps(integrity,indent=2))
 acc={'planned':len(expected),'recorded':len(rows),'missing':0,'duplicates':0,'states':dict(collections.Counter(r['status'] for r in rows)),'phase_states':dict(collections.Counter((r.get('phase1_stop','NA')+'/'+r.get('phase2_stop','NA')) for r in rows)),'source_commits':sorted({r['code'] for r in rows}),'family_count':len(families),'task_count':len(plan['task_ids']),'heldout_candidate_runs':0,'all_logs_bound_and_independently_replayed':True,'source_variants_used_only_offline':True}
 (O/'ACCOUNTING.json').write_text(json.dumps(acc,indent=2))
 # Outcome-based case selection is explicitly diagnostic AFTER all experiments.
 cases=[]
 for v in [0,1,2]:
  for m,k in [(m,k) for m in ['rank_best','spindle_hub_v1',*plan['methods'][-2:]] for k in [8,16]]:
   subset=[r for r in paired if r['variant']==v and r['K']==k and r['method']==m and r['delta_SR'] is not None];subset.sort(key=lambda r:(-r['delta_SR'],r['task_id']))
   for row in ([subset[0],subset[-1]] if subset else []):
    if row['delta_SR']==0:continue
    tid=row['task_id'];fam=row['family_id'];details=[]
    with zipfile.ZipFile(O/'raw'/(fam+'.zip')) as z:
     for n in ['spindle',m]:
      r=by[tid,n,k];p=r['run_id']+'/report.json';report=json.loads(z.read(p));ev=[json.loads(line) for line in z.read(p[:-5]+'.jsonl').splitlines()]
      details.append({'method':n,'SR':r['SR'],'ER':r['ER'],'archive':fam+'.zip','report_member':p,**trace_stats(report,ev,truth[tid])})
    cases.append({'selection':'posthoc diagnostic extreme paired gain/loss, not candidate tuning','task_id':tid,'variant':v,'K':k,'stratum':row['stratum'],'contrast':m,'delta_SR':row['delta_SR'],'features':feature[tid],'traces':details})
 (O/'DEVELOPMENT_TRACE_CASES.json').write_text(json.dumps(cases,indent=2))
 # Instrumentation is descriptive; neither branch genealogy nor correlation proves necessity.
 actions=collections.defaultdict(collections.Counter)
 for fam in families:
  with zipfile.ZipFile(O/'raw'/(fam+'.zip')) as z:
   for name in z.namelist():
    if not name.endswith('/report.jsonl'):continue
    report=json.loads(z.read(name[:-6]+'.json'));method=report['identity']['method'];seen=set()
    for line in z.read(name).splitlines():
     e=json.loads(line)
     if e['kind']=='retrieval':actions[method]['retrievals']+=1;actions[method]['dead_retrievals']+=int(not(set(e['ids'])-seen));actions[method]['already_opened_hits']+=sum(x in seen for x in e['ids'])
     elif e['kind']=='exposure':seen.add(e['mid']);actions[method]['body_exposures']+=1
     elif e['kind']=='method_action':
      n=e.get('native',{})
      if n.get('kind')=='candidate_selected':actions[method]['candidate_selections']+=1;actions[method]['adaptive_penalty_selections']+=int(any(w<1 for w in n.get('branch_weights',{}).values()))
      if n.get('kind')=='branch_selected':actions[method]['branch_selections']+=1
 (O/'ACTION_COST_COUNTS.json').write_text(json.dumps(actions,indent=2))
 print(json.dumps({'accounting':acc,'decision':decision,'all_task_positive_SR':[{k:r[k] for k in ['method','K','positive_n','SR','queries','opened']} for r in aggregate if r['scope']=='all']},indent=2))

if __name__=='__main__':main()

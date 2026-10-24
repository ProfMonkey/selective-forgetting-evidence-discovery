"""Read-only independent aggregation, no edits to old reports or frozen scores."""
from pathlib import Path
import json,csv,hashlib,collections,sys,time
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.statistics import bootstrap,fixed_statistic
A=R/'artifacts/recovery-current-20261024';D=R/'docs/recovery-current-20261024';D.mkdir(exist_ok=True)
def csvout(p,rows):
 cols=list(dict.fromkeys(k for r in rows for k in r));f=p.open('w');w=csv.DictWriter(f,cols);w.writeheader();w.writerows(rows);f.close()
def mean(rows,k):
 v=[r[k] for r in rows if r.get(k) is not None];return sum(v)/len(v) if v else None

def main():
 while len(list(A.glob('heldout-worker-*/STATUS.json')))<8:time.sleep(3)
 out=A/'analysis';out.mkdir(exist_ok=False);data=json.loads((A/'new-benchmark/MANIFEST.json').read_text());tasks={t['task_id']:t for t in json.loads((A/'new-benchmark/TASKS.json').read_text())};rows=[]
 for i in range(8):
  p=A/f'heldout-worker-{i}';status=json.loads((p/'STATUS.json').read_text());assert status['recorded']==status['planned']==4500;rr=json.loads((p/'RESULTS.json').read_text())
  for r in rr:
   t=tasks[r['task_id']];r.update(stratum=t['stratum'],variant=t['variant'],truth_complete=t['complete'],positive_routes=t['positive_routes'],split=t['split'],primary_reference=t['complete'] and t['variant']==0 and t['positive_routes']>1,scope='FIXED_NEW_STRUCTURED_BENCHMARK_DESCRIPTIVE')
   if r['status']=='EXECUTED':
    report=json.loads((R/r['report_path']).read_text());r['proof_success']=int(bool(report['positive_claim_observed'])) if t['positive_routes'] else None
    for pol in ['positive','negative']:
     for k,v in report.get('metrics',{}).get(pol,{}).items():
      if k.startswith(('SR_','ER_')):r[pol+'_'+k]=v
     for k,v in report.get('source_metrics',{}).get(pol,{}).items():
      if k.startswith('SC_'):r[pol+'_'+k]=v
   rows.append(r)
 assert len(rows)==len({(r['task_id'],r['method'],r['K']) for r in rows})==36000;csvout(out/'all_methods_per_task_results.csv',rows);summ=[];effects=[];idx={(r['task_id'],r['method'],r['K']):r for r in rows}
 for cohort in ['all_complete_positive','primary_noncopy_multiroute']:
  eligible={t['task_id'] for t in tasks.values() if t['split']=='heldout' and (t['complete'] and t['positive_routes']>0 if cohort=='all_complete_positive' else t['complete'] and t['positive_routes']>1 and t['variant']==0)}
  for method in sorted({r['method'] for r in rows}):
   for K in [4,8,16,32,64]:
    rr=[r for r in rows if r['method']==method and r['K']==K and r['task_id'] in eligible];executed=[r for r in rr if r['status']=='EXECUTED'];summ.append({'cohort':cohort,'method':method,'K':K,'planned_eligible':len(rr),'executed':len(executed),'not_executed':len(rr)-len(executed),'SR':mean(executed,'SR'),'proof_SR':mean(executed,'proof_SR'),'ER':mean(executed,'ER'),'source_SC':mean(executed,'source_SC'),'proof_success':mean(executed,'proof_success'),'opened':mean(executed,'opened'),'queries':mean(executed,'retrieval_calls'),'pipeline_seconds':mean(executed,'pipeline_seconds'),'delivery_replay_seconds':mean(executed,'delivery_replay_seconds'),'domain_caution':'Yen only explicit point-link variant0, do not compare its all-positive subset mean against others full set'})
  for comp in ['recursive','rank_best','bfs_observed']:
   for metric in ['SR','proof_SR']:
    pairs=[{'task':tid,'family':tasks[tid]['family_id'],'stratum':tasks[tid]['stratum'],'difference':idx[tid,'spindle',16][metric]-idx[tid,comp,16][metric]} for tid in sorted(eligible)];b=bootstrap(pairs,10000,20261022);effects.append({'cohort':cohort,'comparison':'spindle-minus-'+comp,'metric':metric,'K':16,'tasks':len(pairs),'families':len({r['family'] for r in pairs}),'difference':fixed_statistic(pairs),'resampling_stability_lower':b['lower'],'resampling_stability_upper':b['upper'],'formal_CI':None,'formal_p':None,'Holm_p':None,'inferential_boundary':'no sign-exchangeability/population-IID/CI-calibration certification; these are descriptive resampling stability bounds, not confirmed confidence intervals'})
 csvout(out/'SUMMARY.csv',summ);csvout(out/'PAIRED_EFFECTS.csv',effects);(out/'SUMMARY.json').write_text(json.dumps(summ,indent=2));(out/'PAIRED_EFFECTS.json').write_text(json.dumps(effects,indent=2));(out/'STATUS.json').write_text(json.dumps({'planned':36000,'recorded':len(rows),'states':dict(collections.Counter(r['status'] for r in rows)),'proofs':sum(r.get('proofs',0) for r in rows),'executed_all_independently_replayed':all(r.get('independent_replay',{}).get('metrics_recomputed') for r in rows if r['status']=='EXECUTED'),'heldout_tasks':240,'heldout_families':80,'primary_tasks':sum(t['split']=='heldout' and t['complete'] and t['variant']==0 and t['positive_routes']>1 for t in tasks.values()),'complete_positive_tasks':sum(t['split']=='heldout' and t['complete'] and t['positive_routes']>0 for t in tasks.values()),'whole_protocol_complete':False},indent=2))
 # Newly derived historical development table. Never overwrite old NA or logs.
 old=json.loads((R/'artifacts/all-methods-20261024/ALIGNED.json').read_text());new=json.loads((A/'paired-replacement/RESULTS.json').read_text());mapping={(r['method'],r['K']):r for r in new};replaced=[];changes=[]
 for oldrow in old:
  r=dict(oldrow);name='paid_yen' if r['method']=='paid_bfs_plus_yen1971' else r['method'];r['old_report_retained']=r['report_path'];r['replacement']=False
  if r['task']=='chain_budget-0' and (name,r['K']) in mapping:
   nr=mapping[name,r['K']];r.update(replacement=True,new_run_id=nr['run_id'],new_report=nr['report_path'],old_proof_score=r.get('positive_SR_route_proof'),positive_SR_route_open=nr['SR'],positive_SR_route_proof=nr['proof_SR'],positive_search_adjusted=nr['SR'],positive_proof_adjusted=nr['proof_SR']);changes.append({'old_report':oldrow['report_path'],'new_report':nr['report_path'],'new_run_id':nr['run_id'],'old_score':oldrow.get('positive_SR_route_proof'),'new_score':nr['proof_SR']})
  replaced.append(r)
 csvout(out/'replacement_development.csv',replaced);(out/'REPLACEMENT_MAPPING.json').write_text(json.dumps(changes,indent=2))
 # Retained original bytes, not just summary values.
 hashes=json.loads((R.parents[1]/'recovered-delivery/unpacked/delivery/SOURCE_AND_RESULT_HASHES.json').read_text());n=0;diff=[]
 for k,h in hashes.items():
  if not k.startswith(('artifacts/','evidence/','docs/')):continue
  p=R/k;n+=1;a=hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
  if a!=h:diff.append({'path':k,'expected':h,'actual':a})
 (out/'HISTORY_PRESERVATION.json').write_text(json.dumps({'checked':n,'unchanged':n-len(diff),'differences':diff},indent=2));assert not diff
 (A/'run_manifest.json').write_text(json.dumps({'plan':'FROZEN_RUN_PLAN.json','workers':[str((A/f'heldout-worker-{i}/FROZEN_MANIFEST.json').relative_to(R)) for i in range(8)],'per_run_index':str((out/'all_methods_per_task_results.csv').relative_to(R)),'all_statuses_retained':True,'replacement_map':str((out/'REPLACEMENT_MAPPING.json').relative_to(R))},indent=2));print('complete',len(rows),flush=True)
if __name__=='__main__':main()

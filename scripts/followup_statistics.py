"""Bounded synthetic diagnostic; prelisted candidates; no heldout or real method ranking."""
from pathlib import Path
import os,json,time,math,hashlib
import numpy as np
from evidence_platform.protocol_r3.statistics_diagnostics import intervals,missing_bounds,signed_null_p

def wilson(b,n):
 z=1.959963984540054;p=b/n;den=1+z*z/n;center=(p+z*z/(2*n))/den;half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den;return [center-half,center+half]

def main():
 config=Path('configs/p0-p1-followup-20261023/STATISTICS_DIAGNOSTIC.json');cfg=json.loads(config.read_text());out=Path(os.environ['FOLLOWUP_OUTPUT_DIR'])
 if out.exists():raise ValueError('NO_OVERWRITE')
 out.mkdir(parents=True);rng=np.random.default_rng(cfg['seed']);allrows=[];summaries=[];start=time.monotonic();designs=[]
 for scenario in cfg['scenario_order']:
  sizes=([1,1,2,2,3,5,6,8],[1,1,2,4]) if scenario.startswith('unequal') else ([1,5],[2,6]) if scenario=='few_zero' else ([4]*12,[4]*8) if scenario=='strong_ICC_zero' else ([2]*12,[2]*8)
  mu=.15 if scenario.endswith('effect') else 0.;cs=.35 if scenario!='strong_ICC_zero' else .4;es=.1 if scenario!='strong_ICC_zero' else .01
  model={'scenario':scenario,'families_by_stratum':list(map(len,sizes)),'tasks_by_stratum':[sum(x) for x in sizes],'sizes':sizes,'mean_effect':mu,'cluster_uniform_halfwidth':cs,'individual_uniform_halfwidth':es,'within_family_ICC':cs**2/(cs**2+es**2),'estimand':'E of full-design fixed-task-weight macro over independent repeated family effects; finite realized-task mean is separately observed, not the CI target','theta':mu,'independence_holds':scenario!='cross_family_dependence'};designs.append(model)
  scenario_results=[]
  for simulation in range(cfg['outer_datasets']):
   if time.monotonic()-start>550:raise TimeoutError('DEVELOPMENT_TIME_GUARD')
   rows=[];common=rng.uniform(-.25,.25) if scenario=='cross_family_dependence' else 0.
   for h,ns in enumerate(sizes):
    for j,n in enumerate(ns):
     cluster=rng.uniform(-cs,cs)
     for k in range(n):
      val=float(mu+common+cluster+rng.uniform(-es,es));assert -1<=val<=1
      rows.append({'task':f'{h}-{j}-{k}','family':f'{h}-{j}','stratum':str(h),'difference':val,'truth_complete':True})
   full_mean=sum(r['difference'] for r in rows)/len(rows)
   observed=[dict(r) for r in rows]
   if scenario=='missing_MNAR':
    for r in observed:
     if r['difference']>.12 and rng.uniform()<.7:r['difference']=None
   if scenario=='incomplete_truth':
    for r in observed:
     if int(r['family'].split('-')[1])%4==0:r['truth_complete']=False
   miss=missing_bounds(observed);complete=[r for r in observed if r['difference'] is not None and r['truth_complete']]
   # Complete-case results are an expressly inadmissible diagnostic in missing cases.
   ci=intervals(complete,cfg['bootstrap_draws_development'],cfg['seed']+simulation)
   pp=signed_null_p(complete,cfg['sign_MC_draws_development'],cfg['seed']+simulation)
   result={'scenario':scenario,'dataset':simulation,'theta':mu,'realized_finite_task_mean':full_mean,'complete_case_mean':ci['estimate'],'missing_audit':miss,'diagnostic_only_complete_case':miss['unknown']>0,'sign_test':pp,'intervals':{}}
   for name in cfg['methods_prelisted']:
    v=ci[name];result['intervals'][name]={'interval':v,'covers_theta':None if v is None else v[0]<=mu<=v[1],'excludes_zero':None if v is None else not v[0]<=0<=v[1],'width':None if v is None else v[1]-v[0]}
   scenario_results.append(result);allrows.append(result)
  summary={'scenario':scenario,'design':model,'candidates':{},'mean_missing_fraction':sum(r['missing_audit']['unknown']/r['missing_audit']['planned_tasks'] for r in scenario_results)/len(scenario_results),'mean_complete_case_bias':sum(r['complete_case_mean']-mu for r in scenario_results)/len(scenario_results),'primary_eligible':scenario not in ('missing_MNAR','incomplete_truth')}
  for name in cfg['methods_prelisted']:
   valid=[r['intervals'][name] for r in scenario_results if r['intervals'][name]['interval'] is not None];b=sum(r['covers_theta'] for r in valid);power=sum(r['excludes_zero'] for r in valid);n=len(valid)
   summary['candidates'][name]={'valid':n,'NA':len(scenario_results)-n,'coverage':b/n,'coverage_binomial_Wilson95':wilson(b,n),'zero_exclusion_rate':power/n,'zero_exclusion_Wilson95':wilson(power,n),'zero_exclusion_interpretation':'power under nonzero effect' if mu else 'type-I diagnostic, validity requires stated assumptions','mean_width':sum(r['width'] for r in valid)/n}
  count=sum(r['sign_test']['p']<=.05 for r in scenario_results);summary['sign_rejection_rate']=count/len(scenario_results);summary['sign_rejection_Wilson95']=wilson(count,len(scenario_results));summaries.append(summary)
  with (out/(scenario+'.json')).open('x') as f:json.dump({'design':model,'runs':scenario_results},f,indent=2)
  print(json.dumps({'scenario':scenario,'coverage':{m:round(s['coverage'],4) for m,s in summary['candidates'].items()}}),flush=True)
 report={'status':'DIAGNOSTIC_NOT_APPROVAL','config':cfg,'config_sha256':hashlib.sha256(config.read_bytes()).hexdigest(),'elapsed_seconds':time.monotonic()-start,'scenarios':summaries,'formal_definition_changed':False,'downloads':False}
 (out/'report.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()

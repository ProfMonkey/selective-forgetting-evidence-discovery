from pathlib import Path
import os,json,random,time,math
import numpy as np
from evidence_platform.protocol_r3.statistics_diagnostics import bootstrap_draws

def main():
 cfg=json.loads(Path('configs/p0-p1-followup-20261023/STATISTICS_SENSITIVITY.json').read_text());out=Path(os.environ['FOLLOWUP_OUTPUT_DIR'])
 if out.exists():raise ValueError('NO_OVERWRITE')
 out.mkdir(parents=True);rng=np.random.default_rng(cfg['seed']);start=time.monotonic();sweep=[];brows=[]
 def rows(G):
  vals=[];n=100//G
  for h in range(2):
   for g in range(G):
    u=rng.uniform(-.35,.35)
    vals.extend({'task':f'{h}-{g}-{i}','family':f'{h}-{g}','stratum':str(h),'difference':float(u+rng.uniform(-.1,.1))} for i in range(n))
  return vals
 for G in cfg['family_counts_per_stratum']:
  sims=[]
  for i in range(cfg['outer_datasets']):
   r=rows(G);draw=bootstrap_draws(r,999,cfg['seed']+i);lo,hi=np.quantile(draw,[.025,.975]);sims.append({'dataset':i,'lower':float(lo),'upper':float(hi),'covers_zero':bool(lo<=0<=hi)})
  sweep.append({'families':2*G,'tasks':200,'coverage':sum(s['covers_zero'] for s in sims)/len(sims),'runs':sims})
 for totalG in cfg['B_sensitivity_total_families']:
  sims=[]
  for i in range(cfg['outer_datasets']):
   r=rows(totalG//2);draw=bootstrap_draws(r,max(cfg['B_values']),cfg['seed']+i)
   bounds={}
   for B in cfg['B_values']:
    lo,hi=np.quantile(draw[:B],[.025,.975]);bounds[str(B)]={'lower':float(lo),'upper':float(hi),'covers_zero':bool(lo<=0<=hi)}
   sims.append({'dataset':i,'B':bounds})
  brows.append({'families':totalG,'tasks':200,'coverage_by_B':{str(B):sum(s['B'][str(B)]['covers_zero'] for s in sims)/len(sims) for B in cfg['B_values']},'runs':sims})
 report={'scope':cfg['status'],'config':cfg,'family_sweep':sweep,'B_sensitivity':brows,'elapsed_seconds':time.monotonic()-start,'formal_plan_changed':False,'warning':'exploratory mechanism run after first diagnostic, not a new confirmatory threshold or cherry-picked replacement'}
 (out/'report.json').write_text(json.dumps(report,indent=2));print([(s['families'],s['coverage']) for s in sweep]);print([(s['families'],s['coverage_by_B']) for s in brows])
if __name__=='__main__':main()

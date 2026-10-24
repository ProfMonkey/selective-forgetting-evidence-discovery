"""Exploratory calibration; no use of retained scores or automatic PASS."""
from pathlib import Path
import json,os,time,math
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np
R=Path(__file__).resolve().parents[1];O=R/'artifacts/restored-execution-20261024/calibration';O.mkdir(parents=True,exist_ok=False);plan={'scope':'EXPLORATORY_IMPLEMENTATION_CALIBRATION_NOT_GRAPH_POPULATION_CERTIFICATE','trials_per_cell':1000,'cells':[[20,199],[20,10000],[80,10000]],'strata':4,'tasks_per_family':3,'seed':2026102425,'true_effect':0,'DGP':'clipped Gaussian family sd.18 + task sd.02;mean per family;fixed equal frozen task stratum weights','quantile':'linear type7','no_retained_scores':True,'automatic_PASS':False};(O/'FROZEN_PLAN.json').write_text(json.dumps(plan,indent=2));rng=np.random.default_rng(plan['seed']);out=[];start=time.monotonic()
for G,B in plan['cells']:
 bounds=[]
 for i in range(1000):
  tasks=np.clip(rng.normal(0,.18,(4,G,1))+rng.normal(0,.02,(4,G,3)),-1,1);fam=tasks.mean(axis=2);means=np.zeros(B)
  for h in range(4):means+=rng.multinomial(G,np.full(G,1/G),size=B).dot(fam[h])/(4*G)
  lo,hi=np.quantile(means,[.025,.975],method='linear');bounds.append([float(lo),float(hi)])
 covered=sum(lo<=0<=hi for lo,hi in bounds);p=covered/1000;z=1.959963984540054;den=1+z*z/1000;center=(p+z*z/2000)/den;half=z*math.sqrt(p*(1-p)/1000+z*z/(4e6))/den;out.append({'families_per_stratum':G,'B':B,'covered':covered,'trials':1000,'coverage':p,'Wilson95_MC':[center-half,center+half],'bounds':bounds});(O/'RESULT.json').write_text(json.dumps({'plan':plan,'cells':out,'elapsed_seconds':time.monotonic()-start,'certification':False},indent=2));print(G,B,p,flush=True)

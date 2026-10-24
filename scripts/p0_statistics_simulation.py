"""Synthetic statistical DEVELOPMENT diagnostic, not research method comparison."""
import os,json,random,time,math
from pathlib import Path
from evidence_platform.protocol_r3.statistics import bootstrap,sign_test,holm,fixed_statistic

def main():
 out=Path(os.environ['P0_OUTPUT_DIR'])
 if out.exists():raise ValueError('NO_OVERWRITE')
 out.mkdir(parents=True);rng=random.Random(2026102307);results=[];started=time.monotonic()
 for label,counts in [('balanced',([2]*12,[2]*8)),('unequal_families',([1,1,2,2,3,5,6,8],[1,1,2,4])),('few_families',([1,5],[2,6]))]:
  replicates=[]
  for simulation in range(100):
   rows=[]
   for h,sizes in enumerate(counts):
    for j,size in enumerate(sizes):
     cluster=rng.uniform(-.35,.35)
     for k in range(size):rows.append({'task':f'{h}-{j}-{k}','family':f'{h}-{j}','stratum':str(h),'difference':cluster+rng.uniform(-.1,.1)})
   ci=bootstrap(rows,1000,2026102307+simulation)
   replicates.append({'dataset':simulation,'n':len(rows),'families':sum(map(len,counts)),'estimate':fixed_statistic(rows),'lower':ci['lower'],'upper':ci['upper'],'covers_known_superpopulation_zero':ci['lower']<=0<=ci['upper']})
  covered=sum(x['covers_known_superpopulation_zero'] for x in replicates);p=covered/100;z=1.959963984540054;d=1+z*z/100
  center=(p+z*z/200)/d;half=z*math.sqrt(p*(1-p)/100+z*z/(4*10000))/d
  results.append({'scenario':label,'covered':covered,'datasets':100,'bootstrap_per_dataset':1000,'coverage':p,'coverage_binomial_wilson95':[center-half,center+half],'replicates':replicates})
 # Independent exact hand count: 2 families equal task weights, differences .2,.4 => 2/4.
 hand=[{'task':'a','family':'A','stratum':'h','difference':.2},{'task':'b','family':'B','stratum':'h','difference':.4}]
 exact=sign_test(hand,mode='exact');assert exact['p']==.5
 mc=sign_test(hand,mode='monte_carlo',draws=1000,seed=20261023);assert mc['p']==(mc['extreme']+1)/1001
 assert holm([.01,.04,.03])==[.03,.06,.06]
 report={'scope':'DEVELOPMENT_SYNTHETIC_NOT_HELDOUT','status':'DIAGNOSTIC_NOT_FORMAL_CALIBRATION_APPROVAL','DGP':'independent symmetric cluster effects plus bounded individual noise; each task superpopulation mean=0; fixed family-size design','limitations':['finite-frozen-task descriptive mean is known; simulated inference target is a repeated-family superpopulation with zero mean','100 datasets gives wide Monte Carlo error','1000 bootstrap used for bounded development simulation, formal candidate remains 10000','no new acceptance threshold, no guarantee for actual unknown data DGP','few families expected unreliable'],'scenarios':results,'exact_hand_check':exact,'mc_formula_check':mc,'elapsed_seconds':time.monotonic()-started}
 (out/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='scenarios'}));print([(s['scenario'],s['coverage']) for s in results])
if __name__=='__main__':main()

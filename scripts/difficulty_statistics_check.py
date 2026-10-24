"""Known-DGP diagnostic for actual eight-mechanism/single-family strata.
Not empirical method significance and not a substitute for real-source design.
"""
from pathlib import Path
import sys,json,random,time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from evidence_platform.protocol_r3.statistics import bootstrap,fixed_statistic,sign_test,holm
out=ROOT/'artifacts/method-diagnosis-20261024/statistical-diagnostic';out.mkdir(exist_ok=False);rng=random.Random(20261024);records=[];start=time.monotonic()
for replicate in range(200):
 global_shift=rng.uniform(-.2,.2);rows=[]
 for f in range(8):
  effect=global_shift+rng.uniform(-.1,.1)
  for task in range(4):rows.append({'task':f'{f}-{task}','family':str(f),'stratum':str(f),'difference':effect+rng.uniform(-.02,.02)})
 interval=bootstrap(rows,199,20261024+replicate);records.append({'replicate':replicate,'estimate':fixed_statistic(rows),'lower':interval['lower'],'upper':interval['upper'],'covered_known_mean_zero':interval['lower']<=0<=interval['upper']})
# The planned large B cannot repair exactly-one-family-per-stratum degeneracy.
large=bootstrap(rows,10000,20261022)
result={'scope':'KNOWN_DGP_DIAGNOSTIC_NOT_REAL_FAMILY_CALIBRATION','actual_mechanism_groups':8,'levels_per_group':4,'families_per_mechanism_stratum':1,'replicates':200,'diagnostic_B':199,'large_B_check':large,'covered':sum(x['covered_known_mean_zero'] for x in records),'coverage':sum(x['covered_known_mean_zero'] for x in records)/200,'zero_width_intervals':sum(x['upper']==x['lower'] for x in records),'true_DGP_mean':0,'formal_CI':None,'formal_p':None,'independent_real_event_families':0,'gate':'BLOCKED','reason':'One cluster per stratum forces zero bootstrap variability; shared generator introduces higher dependence; increasing B does not supply independent events.','seconds':time.monotonic()-start,'no_protocol_change':True}
(out/'DGP_REPLICATES.json').write_text(json.dumps(records,indent=2));(out/'RESULT.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))

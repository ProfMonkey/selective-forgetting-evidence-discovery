from pathlib import Path
import sys,json,sqlite3,hashlib,random,time,collections
from dataclasses import replace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from current_benchmark import RULES,O as B
from evidence_platform.protocol_r3.core import Fact,assemble
from evidence_platform.protocol_r3.statistics import bootstrap
A=R/'artifacts/recovery-current-20261024';T=json.loads((B/'TASKS.json').read_text());G=json.loads((B/'TRUTH.json').read_text());M=json.loads((B/'MANIFEST.json').read_text());families=collections.defaultdict(list)
for t in T:families[t['family_id']].append(t)
assert len(T)==1200 and len(families)==400 and all(len(ts)==3 and len({t['split'] for t in ts})==1 for ts in families.values())
for c in M['corpora'].values():
 p=R/c['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==c['sha256'];db=sqlite3.connect('file:'+str(p.resolve())+'?mode=ro',uri=True);assert db.execute('SELECT count(*) FROM bodies').fetchone()[0]==10000;db.close()
checks=0
for t in T:
 if not t['complete']:continue
 rec=G[t['task_id']]['records'];facts={f.key:f for fs in rec.values() for ff in fs for f in [Fact(**ff)]};sources={Fact(**ff).key:mid for mid,fs in rec.items() for ff in fs};g=Fact(**t['goal'])
 for pol,goal in [('positive',g),('negative',replace(g,polarity=-1))]:
  ps,_=assemble([goal],facts.values(),sources,RULES);assert {frozenset(f.key for f in p.premises) for p in ps}=={frozenset(F) for F in G[t['task_id']][pol]['routes']};checks+=1
(A/'DATA_AUDIT.json').write_text(json.dumps({'tasks':1200,'families':400,'split_tasks':dict(collections.Counter(t['split'] for t in T)),'family_cross_split':0,'N_each_corpus':10000,'corpora':5,'complete_targets':sum(t['complete'] for t in T),'unknown_time_targets':sum(not t['complete'] for t in T),'scalar_exhaustive_vs_antichain_checks':checks,'all_agree':True,'family_IID_certified':False,'scope':'controlled authored graph frame, not natural gold'},indent=2))
rng=random.Random(2026102420);results=[];start=time.monotonic()
for trial in range(100):
 rows=[]
 for h in range(4):
  for fam in range(20):
   cluster=rng.gauss(0,.18)
   for j in range(3):rows.append({'task':f'{h}-{fam}-{j}','family':f'{h}-{fam}','stratum':str(h),'difference':max(-1,min(1,cluster+rng.gauss(0,.02)))})
 b=bootstrap(rows,199,trial);results.append(b['lower']<=0<=b['upper'])
(A/'STATISTICAL_CALIBRATION.json').write_text(json.dumps({'known_DGP':'zero mean Gaussian cluster plus within-family noise, clipped bounds','trials':100,'covered':sum(results),'coverage':sum(results)/100,'bootstrap_per_trial':199,'formal_bootstrap_candidate':10000,'seed':2026102420,'automatic_PASS':False,'reason':'no invented acceptance threshold; does not certify graph sampling or sign-exchangeability','seconds':time.monotonic()-start},indent=2));print('data audit and known-DGP simulation complete')

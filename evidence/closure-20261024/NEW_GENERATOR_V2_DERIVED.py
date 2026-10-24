"""Prospective authored graph families; scalar exhaustive gold, no method outcomes."""
from pathlib import Path
import sys,json,random,sqlite3,hashlib,time,subprocess
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),'/workspace/scratch/771c2e18286c/method-diagnosis-deps']
import networkx as nx
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.access import encode
from evidence_platform.protocol_r3.oracle import minimal_routes,minimal_record_supports
RULES=Rules(frozenset({'link'}),inverse=(('inverse_link','link'),),version='fresh-controlled-explicit-link-v1')
O=R/'artifacts/closure-20261024/new-benchmark-v2'
def build():
 O.mkdir(exist_ok=False);start=time.monotonic();rng=random.Random(2026102438);splitrng=random.Random(2026102439);families=[];buckets={};strata=['chain','multiroute','hub','negative'];draw=0
 spec={'family_target':400,'task_target':1200,'variants':3,'N':10000,'K':[4,8,16,32,64],'generation_seed':2026102438,'split_seed':2026102439,'strata':strata,'split_per_stratum':[60,20,20],'scope':'fresh authored controlled benchmark; no natural fact gold or automatic IID claim','method_scores_read':False,'private_identifier_key_sha256':'73825f8874c2403b65904759a8bc482b0f1c20161a23fa32ccc8a28831268f9e','structure_reused_before_formal_scores':True,'context_repair':'one shared target context; no per-task lookup bucket'};(O/'SPEC.json').write_text(json.dumps(spec,indent=2))
 families=json.loads((R/'artifacts/closure-20261024/new-benchmark/FAMILIES.json').read_text())
 assert len(families)==400
 tasks=[];truth={};corpora={}
 for split in ['development','calibration','heldout']:
  for i,fam in enumerate(f for f in families if f['split']==split):
   corpus=split+'-'+str(i//80);cr=corpora.setdefault(corpus,{})
   for v in range(3):
    tid='task-'+mac([fam['family_id'],v,'closed-private-v2'])[:32];ns=['E'+mac([tid,i])[:18] for i in range(8)];ctx='controlled-world';goal=Fact(ns[0],'link',ns[6],1,0,1,ctx);facts=[]
    for j,(a,b) in enumerate(fam['edges']):
     ff=Fact(ns[a],'link',ns[b],1,0,1,ctx)
     if v==1 and j%3==0:ff=replace(ff,subject=ns[b],relation='inverse_link',object=ns[a])
     if v==1 and fam['draw']%4==0 and j%2==0:ff=replace(ff,start=1,end=2)
     if v==2 and ff.subject==ns[0]:ff=replace(ff,subject=ns[7])
     facts.append(ff)
    if v==2:facts.append(Fact(ns[0],'alias',ns[7],1,0,1,ctx))
    if fam['draw']%3==0:facts.append(replace(goal,polarity=-1))
    records={mac([tid,i,'mid'])[:24]:[ff] for i,ff in enumerate(facts)}
    if v==1:
     ids=list(records);records[ids[0]].extend(records.pop(ids[1]));records[mac([tid,'copy'])[:24]]=list(records[ids[-1]])
    complete=not(fam['draw']%79==0 and v==2)
    if not complete:goal=replace(goal,time_kind='unknown')
    def one(target):
     routes=minimal_routes(facts,[target],RULES) if complete else [];supports=minimal_record_supports(records,[target],RULES) if routes else []
     return {'routes':[sorted(F) for F in routes],'ids':sorted(set().union(*supports)) if supports else [],'complete':complete}
    truth[tid]={'records':{m:[asdict(ff) for ff in fs] for m,fs in records.items()},'groups':{m:'source-'+digest([asdict(ff) for ff in fs]) for m,fs in records.items()},'positive':one(goal),'negative':one(replace(goal,polarity=-1))};cr.update(records)
    for j in range([2,6,12][v]):
     z='Z'+mac([tid,j])[:20];ff=Fact(ns[0],'link',z,1,0,1,ctx) if j%2==0 else Fact(z,'link',ns[6],1,0,1,ctx);cr[mac([tid,j,'noise'])[:24]]=[ff]
    tasks.append({'task_id':tid,'family_id':fam['family_id'],'stratum':fam['stratum'],'split':split,'variant':v,'corpus':corpus,'goal':asdict(goal),'query':ns[0]+' reaches '+ns[6],'endpoints':[ns[0],ns[6]],'complete':complete,'positive_routes':len(truth[tid]['positive']['routes'])})
   if len(tasks)%90==0:print('tasks',len(tasks),flush=True)
 manifests={}
 for name,rs in corpora.items():
  for j in range(10000-len(rs)):rs['bg-'+name+'-'+str(j)]=[Fact('BG'+name+str(j),'link','BT'+name+str(j),1,0,1,'background')]
  p=O/(name+'.sqlite');db=sqlite3.connect(p);db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)');db.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)')
  for mid,fs in rs.items():text=encode(fs);db.execute('INSERT INTO docs VALUES(?,?)',(mid,text));db.execute('INSERT INTO bodies VALUES(?,?)',(mid,text))
  db.commit();db.close();manifests[name]={'path':str(p.relative_to(R)),'N':len(rs),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
 for n,x in [('TASKS.json',tasks),('FAMILIES.json',families),('TRUTH.json',truth)]: (O/n).write_text(json.dumps(x))
 (O/'MANIFEST.json').write_text(json.dumps({**spec,'actual_families':len(families),'actual_tasks':len(tasks),'corpora':manifests,'hashes':{n:hashlib.sha256((O/n).read_bytes()).hexdigest() for n in ['TASKS.json','FAMILIES.json','TRUTH.json']},'rule_fingerprint':RULES.fingerprint,'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'seconds':time.monotonic()-start,'truth':'scalar exhaustive subsets <=12 canonical facts, independently implemented from assembly','family_scope':'role-preserving nonisomorphic cores; rejection sampling, no blanket population IID assertion'},indent=2));print('complete',len(tasks),flush=True)
if __name__=='__main__':build()

"""New single factor on frozen development tasks; no heldout or regeneration."""
from pathlib import Path
import sys,json,sqlite3,hashlib,time
from dataclasses import replace,asdict
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
import difficulty_development as d
from evidence_platform.methods.diagnostic_spindle import DiagnosticSpindleSearch
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.durable_delivery import commit_delivery
from evidence_platform.protocol_r3.scoped_formal import source_fingerprint
base=ROOT/'artifacts/method-diagnosis-20261024/difficulty-v2';out=ROOT/'artifacts/method-diagnosis-20261024/hub-paired-v1';out.mkdir(exist_ok=False);old=json.loads((base/'FROZEN_DEVELOPMENT_MANIFEST.json').read_text());rules=Rules(frozenset({'link'}),version='diagnostic-explicit-point-link-1');db=sqlite3.connect('file:'+str((base/'corpus.sqlite').resolve())+'?mode=ro',uri=True);manifest={'scope':'DEVELOPMENT_PAIRED_SINGLE_FACTOR','source_hash':source_fingerprint(ROOT),'data_hash':old['data_hash'],'input_manifest_hash':hashlib.sha256((base/'FROZEN_DEVELOPMENT_MANIFEST.json').read_bytes()).hexdigest(),'policy':'Penalty from observed degree only, no full-graph degree; fairness unchanged; no throttle/stop','methods':['spindle','spindle_hub_v1'],'K':d.BUDGETS,'primary_K':16};(out/'FROZEN_MANIFEST.json').write_text(json.dumps(manifest,indent=2));rows=[]
for w in old['cases']:
 goal=Fact(**w['goal']);tid=w['metadata']['mechanism']+'-'+str(w['metadata']['level']);records={m:[Fact(**f) for f in fs] for m,fs in w['records'].items()};ref=d.truth_reference(goal,records,rules)
 for K in d.BUDGETS:
  for name in manifest['methods']:
   method=d.MultiFactBridge('spindle')
   if name=='spindle_hub_v1':method.native=DiagnosticSpindleSearch(bridge_priority=0,fact_decoder=method.decode,policy='hub')
   rid=f'{tid}-{name}-K{K}';identity={'task_id':tid,'run_id':rid,'method':name,'config_hash':digest({'name':name,'K':K}),'data_hash':old['data_hash'],'protocol_hash':digest(manifest)};registry=None
   if goal.time_kind=='interval' and goal.end==goal.start+1:registry={'version':'public-refutations-1','target_hash':digest([asdict(goal)]),'rule_fingerprint':rules.fingerprint,'claims':[{'id':'explicit-negative-point','scope':'point','goals':[asdict(replace(goal,polarity=-1))]}]}
   log=out/(rid+'.jsonl');r=execute(db,PublicInput(tid,f'{goal.subject} reaches {goal.object}',(goal.subject,goal.object)),[goal],rules,method,K,0,identity,ref,str(log),registry_path=out/'trusted-runner-registry'/(rid+'.json'),public_refutations=registry,trusted_refutation_hash=digest(registry) if registry else None)
   r['actual_configuration']={'policy':name,'K':K};r['scope']='DEVELOPMENT';dest=out/(rid+'.json')
   if r.get('metrics') is not None:commit_delivery(log,dest,r)
   else:dest.write_text(json.dumps(r,indent=2))
   rows.append({'task':tid,'method':name,'K':K,'status':r.get('status','EXECUTED'),'SR':r.get('reliability',{}).get('positive',{}).get('adjusted',{}).get('search'),'opened':r.get('opened'),'stop':r.get('stop'),'signed_delivery_verified':r.get('metrics') is not None})
(out/'RUNS.json').write_text(json.dumps(rows,indent=2));(out/'RESULT.json').write_text(json.dumps({'runs':len(rows),'unknown_time_blocked':sum(r['status']=='BLOCKED_UNKNOWN_TIME' for r in rows),'development_only':True,'no_independent_confirmatory_inference':True},indent=2));print('hub paired',len(rows))

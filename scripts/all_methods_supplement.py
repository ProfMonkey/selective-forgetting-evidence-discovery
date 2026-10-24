"""Only missing method cells on unchanged development data. Never reruns old cells."""
from pathlib import Path
import sys,json,sqlite3,hashlib,hmac,secrets,subprocess,time,resource,signal
from dataclasses import asdict,replace
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
import difficulty_development as d
from evidence_platform.protocol_r3.all_methods import NAMES,construct,configuration
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.durable_delivery import commit_delivery
from evidence_platform.protocol_r3.scoped_formal import source_fingerprint

def main():
 out=ROOT/'artifacts/all-methods-20261024/supplement-v1';out.mkdir(exist_ok=False)
 base=ROOT/'artifacts/method-diagnosis-20261024/difficulty-v2';mp=base/'FROZEN_DEVELOPMENT_MANIFEST.json';m=json.loads(mp.read_text());assert not set(NAMES)&set(m['methods'])
 db=sqlite3.connect('file:'+str((base/'corpus.sqlite').resolve())+'?mode=ro',uri=True);rules=Rules(frozenset({'link'}),version='diagnostic-explicit-point-link-1');key=secrets.token_bytes(32)
 manifest={'scope':'DEVELOPMENT_ONLY_SUPPLEMENT_MISSING_METHODS','N':10000,'K':d.BUDGETS,'primary_K':16,'methods':{n:configuration(n) for n in NAMES},'seed':0,'random_method_count':0,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'source_fingerprint':source_fingerprint(ROOT),'input_manifest_sha256':hashlib.sha256(mp.read_bytes()).hexdigest(),'data_hash':hashlib.sha256((base/'corpus.sqlite').read_bytes()).hexdigest(),'tasks':32,'planned_units':32*5*len(NAMES),'no_new_heldout':True,'reuse_previous_cells':True,'public_task_id':'prospective HMAC opaque IDs; prior labelled IDs unchanged','shared_stage2':'existing actual method-side deterministic assembler, evaluator never supplements or prunes','limits':{'Port_max_queries':200,'body_K':'4/8/16/32/64','phase_seconds':120,'outer_seconds':180},'cache':'shared SQLite warm cache; no speed superiority claim','resource_measurement':'single process cumulative peak RSS reported per step; not isolated-method peak','key_hex_trusted_runner_only':key.hex()}
 (out/'FROZEN_MANIFEST.json').write_text(json.dumps(manifest,indent=2));rows=[];beg=time.monotonic()
 for ci,w in enumerate(m['cases']):
  tid=w['metadata']['mechanism']+'-'+str(w['metadata']['level']);pid='task-'+hmac.new(key,tid.encode(),'sha256').hexdigest();goal=Fact(**w['goal']);recs={mid:[Fact(**f) for f in fs] for mid,fs in w['records'].items()};ref=d.truth_reference(goal,recs,rules)
  for K in d.BUDGETS:
   order=NAMES[ci%len(NAMES):]+NAMES[:ci%len(NAMES)]
   for name in order:
    rid=f'{tid}-{name}-K{K}';config={**configuration(name),'K':K,'seed':0,'max_queries_common':200};identity={'task_id':pid,'run_id':rid,'method':name,'config_hash':digest(config),'data_hash':manifest['data_hash'],'protocol_hash':digest(manifest)};reg=None
    if goal.time_kind=='interval' and goal.end==goal.start+1:reg={'version':'public-refutations-1','target_hash':digest([asdict(goal)]),'rule_fingerprint':rules.fingerprint,'claims':[{'id':'explicit-negative-point','scope':'point','goals':[asdict(replace(goal,polarity=-1))]}]}
    def guard(*_):raise TimeoutError('OUTER_WALL_180')
    signal.signal(signal.SIGALRM,guard);signal.alarm(180);start=time.monotonic();log=out/(rid+'.jsonl')
    try:
     r=execute(db,PublicInput(pid,f'{goal.subject} reaches {goal.object}',(goal.subject,goal.object)),[goal],rules,construct(name),K,0,identity,ref,str(log),registry_path=out/'trusted-runner-registry'/(rid+'.json'),public_refutations=reg,trusted_refutation_hash=digest(reg) if reg else None)
     r.update(actual_configuration=config,private_task_id=tid,scope='DEVELOPMENT_SUPPLEMENT_NO_CONFIRMATION')
     if r.get('metrics') is not None:commit_delivery(log,out/(rid+'.json'),r)
     else:(out/(rid+'.json')).write_text(json.dumps(r,indent=2))
    except Exception as e:
     r={'identity':identity,'status':'HARNESS_FAILURE','error':repr(e),'metrics':None};(out/(rid+'.failure.json')).write_text(json.dumps(r,indent=2))
    finally:signal.alarm(0)
    row={'task':tid,'method':name,'K':K,'seed':0,'run_id':rid,'report_path':str((out/(rid+'.json')).relative_to(ROOT)),'status':r.get('status','EXECUTED'),'SR_open_adjusted':r.get('reliability',{}).get('positive',{}).get('adjusted',{}).get('search'),'opened':r.get('opened'),'phase1_stop':r.get('phase1_stop'),'phase2_stop':r.get('phase2_stop'),'elapsed_wall_seconds':time.monotonic()-start,'cumulative_process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024};rows.append(row)
    with (out/'PROGRESS.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
   print(json.dumps({'task':tid,'K':K,'processed':len(rows),'seconds':time.monotonic()-beg}),flush=True)
 (out/'RUNS.json').write_text(json.dumps(rows,indent=2));(out/'RESULT.json').write_text(json.dumps({'planned':len(rows),'executed':sum(x['status']=='EXECUTED' for x in rows),'blocked':sum(x['status'].startswith('BLOCKED') for x in rows),'harness_failures':sum(x['status']=='HARNESS_FAILURE' for x in rows),'elapsed_seconds':time.monotonic()-beg,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'formal_runs':0},indent=2))
if __name__=='__main__':main()

from pathlib import Path
import sys,json,tempfile,hashlib,subprocess,os,signal,time,importlib.util
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'));O=R/'artifacts/recovery-current-20261024';E=R/'evidence/recovery-current-20261024'
def fixture(p):
 log=p/'events.jsonl';log.write_text('{"kind":"proof_receipts","hash":"h"}\n');r={'log_sha256':hashlib.sha256(log.read_bytes()).hexdigest(),'checkpoints':{'terminal':{'count':1,'hash':'h'}},'submitted_proofs':[],'receipts':[]};return log,r
if len(sys.argv)>1 and sys.argv[1] in ['before','after']:
 with tempfile.TemporaryDirectory() as td:
  p=Path(td);log,r=fixture(p)
  if sys.argv[1]=='before':
   spec=importlib.util.spec_from_file_location('old',E/'durable_delivery_before.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);state=m.commit_delivery(log,p/'report.json',r);log.write_bytes(b'');assert state['status']!='LOCAL_DURABLE_DELIVERY_CHECKED' or hashlib.sha256(log.read_bytes()).hexdigest()==r['log_sha256'],'FALSE_SUCCESS_AFTER_VERIFIED_TAIL_LOSS'
  else:
   from evidence_platform.protocol_r3.durable_delivery import commit_delivery,verify_delivery
   commit_delivery(log,p/'report.json',r);log.write_bytes(b'');assert verify_delivery(p/'report.json')['status']=='INCOMPLETE'
 print('control passed');sys.exit(0)
if len(sys.argv)>1 and sys.argv[1]=='child':
 p=Path(sys.argv[2]);stage=sys.argv[3];p.mkdir();log,r=fixture(p)
 if stage=='half':log.write_bytes(log.read_bytes()[:10])
 if stage in ['precommit','half','nonzero']:
  if stage=='nonzero':sys.exit(7)
  os.kill(os.getpid(),signal.SIGKILL)
 from evidence_platform.protocol_r3.durable_delivery import commit_delivery
 commit_delivery(log,p/'report.json',r)
 if stage=='postcommit':os.kill(os.getpid(),signal.SIGKILL)
 sys.exit(0)
commands=[]
for mode in ['before','after']:
 cmd=[sys.executable,__file__,mode];r=subprocess.run(cmd,capture_output=True,text=True);(E/('race-v2-'+mode+'.txt')).write_text(r.stdout+r.stderr);commands.append({'command':cmd,'exit_code':r.returncode});assert r.returncode==(1 if mode=='before' else 0)
(O/'RACE_COMMANDS-v2.json').write_text(json.dumps(commands,indent=2));out=O/'fault-campaign-random';out.mkdir(exist_ok=False);rows=[]
from evidence_platform.protocol_r3.durable_delivery import verify_delivery
import random
rng=random.Random(2026102421)
for i in range(64):
 stage=rng.choice(['normal','precommit','half','nonzero','postcommit']);p=out/f'fault-{i}';cmd=[sys.executable,__file__,'child',str(p),stage];r=subprocess.run(cmd,capture_output=True,text=True);actual=verify_delivery(p/'report.json')['status'];expected='VERIFIED_TERMINAL' if stage in ['normal','postcommit'] else 'INCOMPLETE';row={'case':i,'seed':2026102421,'stage':stage,'command':cmd,'exit_code':r.returncode,'actual':actual,'expected':expected,'pass':actual==expected};rows.append(row);assert row['pass']
(O/'FAULT_CAMPAIGN_RANDOM.json').write_text(json.dumps({'controls':64,'passed':sum(r['pass'] for r in rows),'rows':rows},indent=2));print('64 real subprocess controls passed')

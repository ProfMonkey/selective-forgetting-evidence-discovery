"""Finite batches; active SQLite outside synced workspace; durable archive per task.
This is a continuation rerun, not a reconstruction of unavailable original logs.
"""
from pathlib import Path
import sys,os,json,tempfile,subprocess,time,shutil
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from evidence_platform.protocol_r3.runbook import RunBook,digest,validate_checkpoint
A=R/'artifacts/continuation-20261025';C=R/'configs/closure-20261024';OLD=R/'artifacts/closure-20261024/formal';E=R/'evidence/continuation-20261025'
def worker(part):
 import closure_formal
 p=json.loads((OLD/part/'plan.json').read_text())
 with tempfile.TemporaryDirectory(prefix='evidence-active-') as temporary:
  active=Path(temporary);RunBook.create(active/part,p).close();closure_formal.F=active;closure_formal.run(part)
  source=R/'artifacts/closure-20261024/formal-checkpoints'/(part+'.zip');validate_checkpoint(source,digest(p));dest=A/'archives';dest.mkdir(parents=True,exist_ok=True);shutil.move(source,dest/source.name)
  # A compact index survives independently of the active database.
  progress=active/part/'PROGRESS.jsonl'
  if progress.exists():shutil.copy2(progress,dest/(part+'.jsonl'))
  else:(dest/(part+'.jsonl')).write_text(''.join(json.dumps({**c,'status':'NOT_APPLICABLE','index_only':True})+'\n' for c in p['cells']))
def controller(limit=None):
 matrix=json.loads((C/'RUN_MATRIX.json').read_text());parts=sorted({c['partition'] for c in matrix['cells'] if c['partition'].startswith('control-task-')});parts=parts[:limit] if limit else parts
 A.mkdir(exist_ok=True);(A/'archives').mkdir(exist_ok=True);start=time.monotonic();records=[]
 for offset in range(0,len(parts),8):
  jobs=[]
  for part in parts[offset:offset+8]:
   if (A/'archives'/(part+'.zip')).exists():continue
   log=(E/(part+'.txt')).open('ab');p=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'worker',part],cwd=R,env={**os.environ,'PYTHONPATH':str(R/'src')+':'+str(R.parent/'method-diagnosis-deps')},stdout=log,stderr=subprocess.STDOUT);jobs.append((part,p,log))
  uploads=[]
  for part,p,log in jobs:
   code=p.wait();log.close();row={'partition':part,'exit_code':code,'time':time.time(),'archive':str(A/'archives'/(part+'.zip'))};records.append(row)
   with (A/'BATCH_STATUS.jsonl').open('a') as f:f.write(json.dumps(row)+'\n');f.flush();os.fsync(f.fileno())
   if code==0:uploads.append({'local_path':row['archive'],'purpose':'create_library_file','library_artifact_type':'other'})
  if uploads:
   result=subprocess.run([sys.executable,str(R.parent/'recovery25_helpers/library_upload.py')],input=json.dumps({'uploads':uploads}),text=True,capture_output=True)
   receipt=A/('UPLOAD_WAVE_'+str(offset//8)+'.json');receipt.write_text(json.dumps({'exit':result.returncode,'stdout':result.stdout,'stderr':result.stderr}));print('PERSISTED_WAVE',offset//8,'helper_exit',result.returncode,flush=True)
   if result.returncode:raise RuntimeError('STOP_AFTER_UNCERTAIN_PERSISTENCE; retain exact files and do not blindly duplicate uploads')
  print('completed',offset+len(jobs),'of',len(parts),'seconds',time.monotonic()-start,flush=True)
 (A/'CONTROLLER_STATUS.json').write_text(json.dumps({'planned_chunks':len(parts),'records':records,'seconds':time.monotonic()-start,'native_cells':'NOT_STARTED_MODEL_ENVIRONMENT_NOT_RESTORED','original_lost_run_ids':'not fabricated','formal_scope':'new explicitly marked continuation rerun of frozen methods and same checkpoint dataset'},indent=2))
if __name__=='__main__':worker(sys.argv[2]) if sys.argv[1]=='worker' else controller(int(sys.argv[2]) if len(sys.argv)>2 else None)

"""Unchanged official participant adapter, live independent K runs, durable chunks."""
from pathlib import Path
import sys,os,json,sqlite3,time,tempfile,threading,uuid,hashlib,subprocess,shutil,traceback
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
from continuation_live_batch import LiveBatch
from current_matrix import reference,replay
from current_benchmark import RULES
from evidence_platform.protocol_r3.core import Fact,digest
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.native_ircot import NativeBudgetedIRCoT
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.scoped_formal import execute_formal,source_fingerprint
from evidence_platform.protocol_r3.durable_delivery import commit_delivery
from evidence_platform.protocol_r3.runbook import RunBook,validate_checkpoint
A=R/'artifacts/continuation-20261025';C=R/'configs/closure-20261024';B=R/'artifacts/closure-20261024/new-benchmark-v2';KS=[4,8,16,32,64]
def main(mode,worker):
 import torch
 from transformers import AutoTokenizer,T5ForConditionalGeneration
 torch.set_num_threads(2);torch.set_num_interop_threads(1)
 tasks=json.loads((B/'TASKS.json').read_text());truth=json.loads((B/'TRUTH.json').read_text());dm=json.loads((B/'MANIFEST.json').read_text());manifest=json.loads((C/'FROZEN_PROTOCOL.json').read_text());matrix=json.loads((C/'RUN_MATRIX.json').read_text());assert source_fingerprint(R)==manifest['source_fingerprint']
 if mode=='development':tasks=[next(t for t in tasks if t['split']=='development' and t['stratum']=='chain' and t['variant']==0 and t['complete'])]
 else:tasks=[t for i,t in enumerate(t for t in tasks if t['split']=='heldout') if i%2==worker]
 O=A/('native-development' if mode=='development' else 'native-'+str(worker));O.mkdir(exist_ok=False);identity={'model':manifest['model'],'temperature':0,'max_output_tokens':200,'context_limit':6000,'prompt_hash':hashlib.sha256((R/'configs/final-execution-20261023/official-one-demonstration.txt').read_bytes()).hexdigest()};holder={};methods={}
 (O/'ENGINE_BINDING.json').write_text(json.dumps({'engine_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'coalescer_sha256':hashlib.sha256((R/'scripts/continuation_live_batch.py').read_bytes()).hexdigest(),'protocol':digest(manifest),'model':identity,'formal':mode!='development','cache':'none; live simultaneous exact prompt+seed only','original_paper_reproduction':False},indent=2))
 tok=AutoTokenizer.from_pretrained(R.parent/'closure-flan-t5-base',local_files_only=True);model=T5ForConditionalGeneration.from_pretrained(R.parent/'closure-flan-t5-base',local_files_only=True,use_safetensors=True).eval()
 for K in KS:
  def generator(*,prompt,source_ids,seed,identity,port,k=K):
   assert set(source_ids)<=set(port.opened)
   h=holder[k];g=h['batch'].request(k,{'prompt':prompt,'seed':seed,'run_id':h['run_id'],'K':k,'source_ids':list(source_ids)})
   call={**g,'prompt':prompt,'source_ids':list(source_ids),'model':identity}
   with (h['out']/'generations.jsonl').open('a') as f:f.write(json.dumps(call)+'\n');f.flush();os.fsync(f.fileno())
   port.trace(action='provider_model_call',model=identity,prompt_hash=digest(prompt),response_hash=digest(g['text']),source_ids=list(source_ids),physical_generation=g['physical_generation'],shared_live_group=g['group_id'],input_tokens=g['input_tokens'],output_tokens=g['output_tokens'],paid_api_calls=0)
   return g['text']
  methods[K]=NativeBudgetedIRCoT(generator,identity)
 def generate(prompt,seed,requests):
  raw=tok(prompt,return_tensors='pt');n=int(raw.input_ids.shape[1]);assert n<=6000,'CONTEXT_LIMIT_NO_SILENT_TRUNCATION';torch.manual_seed(seed);start=time.monotonic()
  with torch.inference_mode():y=model.generate(**raw,max_length=200,do_sample=False)
  result={'group_id':uuid.uuid4().hex,'text':tok.decode(y[0],skip_special_tokens=True),'input_tokens':n,'output_tokens':int(y.shape[1]),'seconds':time.monotonic()-start}
  with (O/'physical-generations.jsonl').open('a') as f:f.write(json.dumps({**result,'prompt':prompt,'requests':requests})+'\n');f.flush();os.fsync(f.fileno())
  return result
 for index,t in enumerate(tasks):
  cells=[c for c in matrix['cells'] if c['task_id']==t['task_id'] and c['method']=='ircot_official_core_budgeted']
  if mode=='development':cells=[{'cell_id':'development-K'+str(K),'task_id':t['task_id'],'method':'ircot_official_core_budgeted','K':K,'seed':0,'config_hash':digest(identity),'data_hash':dm['corpora'][t['corpus']]['sha256'],'protocol_hash':RULES.fingerprint} for K in KS]
  plan={'version':'native-live-task-1','source_fingerprint':manifest['source_fingerprint'],'parent_frozen_matrix':digest(matrix),'cells':cells};key='native-task-'+t['task_id'];results={};errors=[]
  with tempfile.TemporaryDirectory(prefix='native-evidence-active-') as tmp:
   root=Path(tmp)/key;book=RunBook.create(root,plan);registrations={}
   for cell in cells:
    if cell.get('eligibility_exclusion'):book.not_applicable(cell['cell_id'])
    else:registrations[cell['K']]=book.begin(cell['cell_id'])
   batch=LiveBatch(registrations.keys(),generate)
   def runK(K):
    rid,out=registrations[K];cell=next(c for c in cells if c['K']==K);db=None
    try:
     holder[K]={'batch':batch,'out':out,'run_id':rid};corpus=dm['corpora'][t['corpus']];db=sqlite3.connect('file:'+str((R/corpus['path']).resolve())+'?mode=ro',uri=True);ref=reference(t,truth[t['task_id']]);ref['task_hash']=next((x['task_hash'] for x in manifest['tasks'] if x['task_id']==t['task_id']),None);g=Fact(**t['goal']);reg={'version':'public-refutations-1','target_hash':digest([asdict(g)]),'rule_fingerprint':RULES.fingerprint,'claims':[{'id':'negative-point','scope':'point','goals':[asdict(replace(g,polarity=-1))]}]};ident={k:cell[k] for k in ['task_id','method','config_hash','data_hash','protocol_hash']};ident['run_id']=rid;pub=PublicInput(t['task_id'],t['query'],tuple(t['endpoints']));kwargs={'registry_path':out/'registry.json','public_refutations':reg,'trusted_refutation_hash':digest(reg)}
     if mode=='development':r=execute(db,pub,[g],RULES,methods[K],K,0,ident,ref,str(out/'report.jsonl'),**kwargs)
     else:r=execute_formal(db,pub,[g],RULES,methods[K],K,0,ident,ref,str(out/'report.jsonl'),manifest=manifest,root=R,data_path=R/corpus['path'],**kwargs)
     commit_delivery(out/'report.jsonl',out/'report.json',r);results[K]=r
    except Exception:errors.append({'K':K,'error':traceback.format_exc()})
    finally:
     if db:db.close()
     batch.done(K)
   threads=[threading.Thread(target=runK,args=(K,)) for K in registrations]
   for th in threads:th.start()
   batch.serve()
   for th in threads:th.join()
   corpus=dm['corpora'][t['corpus']];db=sqlite3.connect('file:'+str((R/corpus['path']).resolve())+'?mode=ro',uri=True);ref=reference(t,truth[t['task_id']]);rows=[]
   for K,(rid,out) in registrations.items():
    if K in results:book.execution(rid);book.verify(rid,lambda path:replay(path,db,ref,path.parent/'registry.json'));rows.append({'task_id':t['task_id'],'K':K,'run_id':rid,'SR':results[K]['reliability']['positive']['adjusted']['search'],'phase1_stop':results[K]['phase1_stop'],'phase2_stop':results[K]['phase2_stop']})
    else:book.fail(rid,'INFRASTRUCTURE_THREAD_FAILURE:'+repr(errors))
   db.close();(root/'SUMMARY.json').write_text(json.dumps({'task':t['task_id'],'rows':rows,'errors':errors}));archive=O/(key+'.zip');book.checkpoint(archive,require_complete=not errors);book.close();validate_checkpoint(archive,digest(plan))
  upload=subprocess.run([sys.executable,str(R.parent/'recovery25_helpers/library_upload.py')],input=json.dumps({'uploads':[{'local_path':str(archive),'purpose':'create_library_file','library_artifact_type':'other'}]}),capture_output=True,text=True);receipt={'exit':upload.returncode,'stdout':upload.stdout,'stderr':upload.stderr};(O/(key+'-save.json')).write_text(json.dumps(receipt));assert upload.returncode==0,'PERSISTENCE_OUTCOME_REQUIRES_INSPECTION'
  saved=json.loads(upload.stdout.splitlines()[-1])['results'];assert all(x['status']=='succeeded' for x in saved)
  with (O/'PROGRESS.jsonl').open('a') as f:f.write(json.dumps({'task':t['task_id'],'recorded':len(rows),'errors':errors,'archive':str(archive),'saved':saved})+'\n');f.flush();os.fsync(f.fileno())
  print(mode,worker,index+1,'/',len(tasks),'recorded',len(rows),'errors',len(errors),flush=True)
 (O/'COMPLETED.json').write_text(json.dumps({'tasks':len(tasks),'formal':mode!='development'}))
if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 0)

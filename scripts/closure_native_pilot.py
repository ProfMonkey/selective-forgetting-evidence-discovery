"""Real three-participant official-core adaptation, development data only."""
from pathlib import Path
import sys,os,json,time,sqlite3,hashlib,resource
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',OMP_NUM_THREADS='2',TOKENIZERS_PARALLELISM='false')
from current_benchmark import RULES
from current_matrix import reference,replay
from evidence_platform.protocol_r3.core import Fact,digest
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.native_ircot import NativeBudgetedIRCoT
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.durable_delivery import commit_delivery
from evidence_platform.protocol_r3.scoped_formal import source_fingerprint

def main():
 import torch,transformers
 from transformers import AutoTokenizer,T5ForConditionalGeneration
 torch.set_num_threads(2);torch.set_num_interop_threads(1)
 O=R/'artifacts/closure-20261024/native-core-pilot';O.mkdir(exist_ok=False)
 B=R/'artifacts/closure-20261024/new-benchmark-v2';data=json.loads((B/'MANIFEST.json').read_text());tasks=json.loads((B/'TASKS.json').read_text());truth=json.loads((B/'TRUTH.json').read_text());tasks=[next(t for t in tasks if t['split']=='development' and t['stratum']==h and t['variant']==v and t['complete']) for h,v in [('chain',0),('multiroute',2),('hub',1),('negative',0)]]
 identity={'model_version':'google/flan-t5-base@7bcac572ce56db69c1ea7c8af255c5d7c9672fc2','temperature':0,'context_limit':6000,'max_output_tokens':200,'prompt_sha256':hashlib.sha256((R/'configs/final-execution-20261023/official-one-demonstration.txt').read_bytes()).hexdigest(),'official_commit':NativeBudgetedIRCoT.official_commit,'core':'unchanged author retriever, cot, exit-controller AST','adaptation':'SQLite, paid bodies, model connector, one demonstration, lossless observed-entity renderer; not full paper reproduction'}
 (O/'FROZEN_CONFIG.json').write_text(json.dumps({'tasks':[t['task_id'] for t in tasks],'K':16,'seed':0,'model':identity,'source':source_fingerprint(R),'formal':False},indent=2))
 start=time.monotonic();tok=AutoTokenizer.from_pretrained(R.parent/'closure-flan-t5-base',local_files_only=True);model=T5ForConditionalGeneration.from_pretrained(R.parent/'closure-flan-t5-base',local_files_only=True,use_safetensors=True).eval();calls=[];rows=[];current={}
 def generator(*,prompt,source_ids,seed,identity,port):
  assert set(source_ids)<=set(port.opened)
  raw=tok(prompt,return_tensors='pt');n=raw.input_ids.shape[1]
  if n>6000:raise RuntimeError('CONTEXT_LIMIT_NO_SILENT_TRUNCATION')
  beg=time.monotonic();torch.manual_seed(seed)
  with torch.inference_mode():y=model.generate(**raw,max_length=200,do_sample=False)
  text=tok.decode(y[0],skip_special_tokens=True);call={**current,'prompt':prompt,'text':text,'prompt_hash':digest(prompt),'input_tokens':n,'output_tokens':int(y.shape[1]),'seconds':time.monotonic()-beg,'identity':identity,'paid_source_ids':source_ids,'physical_generation':True};calls.append(call)
  with (O/'generations.jsonl').open('a') as f:f.write(json.dumps(call)+'\n');f.flush();os.fsync(f.fileno())
  port.trace(action='provider_model_call',model=identity,prompt_hash=digest(prompt),response_hash=digest(text),input_tokens=n,output_tokens=int(y.shape[1]),source_ids=list(source_ids),physical_generation=True,paid_api_calls=0)
  return text
 method=NativeBudgetedIRCoT(generator,identity)
 for t in tasks:
  c=data['corpora'][t['corpus']];db=sqlite3.connect('file:'+str((R/c['path']).resolve())+'?mode=ro',uri=True);ref=reference(t,truth[t['task_id']]);g=Fact(**t['goal']);reg={'version':'public-refutations-1','target_hash':digest([asdict(g)]),'rule_fingerprint':RULES.fingerprint,'claims':[{'id':'negative-point','scope':'point','goals':[asdict(replace(g,polarity=-1))]}]};rid='native-dev-'+t['task_id'];rp=O/(rid+'.json');pin=O/'trusted-runner-registry'/(rid+'.json');current.update(run_id=rid,task_id=t['task_id']);before=len(calls);beg=time.monotonic();ident={'run_id':rid,'task_id':t['task_id'],'method':'ircot_official_core_budgeted','config_hash':digest(identity),'data_hash':c['sha256'],'protocol_hash':RULES.fingerprint}
  r=execute(db,PublicInput(t['task_id'],t['query'],tuple(t['endpoints'])),[g],RULES,method,16,0,ident,ref,str(rp.with_suffix('.jsonl')),registry_path=pin,public_refutations=reg,trusted_refutation_hash=digest(reg));commit_delivery(rp.with_suffix('.jsonl'),rp,r);audit=replay(rp,db,ref,pin);row={'run_id':rid,'stratum':t['stratum'],'phase1_stop':r['phase1_stop'],'phase2_stop':r['phase2_stop'],'SR':r['reliability']['positive']['adjusted']['search'],'ER':r['metrics']['positive'].get('ER_fact_open'),'opened':r['opened'],'model_calls':len(calls)-before,'native_stop':r['stop'],'seconds':time.monotonic()-beg,'report':str(rp.relative_to(R)),'replay':audit};rows.append(row);print(json.dumps(row),flush=True)
 (O/'RESULTS.json').write_text(json.dumps(rows,indent=2));(O/'STATUS.json').write_text(json.dumps({'runs':len(rows),'model_calls':len(calls),'total_seconds':time.monotonic()-start,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'formal':False},indent=2))
if __name__=='__main__':main()

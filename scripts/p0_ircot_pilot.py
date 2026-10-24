"""Real pinned FLAN-T5-base CPU development pilot; NOT native paper reproduction.
No paid API, network, heldout task, formal dataset or formal method ranking.
"""
import os,sys,json,time,resource,hashlib,ast,sqlite3
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R.parent/'ircot-cpu-env')]
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',OMP_NUM_THREADS='2',TOKENIZERS_PARALLELISM='false')
resource.setrlimit(resource.RLIMIT_AS,(6*1024**3,6*1024**3));os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
from dataclasses import replace
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.oracle import minimal_routes,minimal_record_supports
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.ircot_adapter import BudgetedIRCoT
from evidence_platform.protocol_r3.pipeline import execute

def main():
 out=Path(sys.argv[1]);out.mkdir(exist_ok=False,parents=True);t=time.monotonic();report={'status':'RUNNING','formal':False,'cost_CNY':0,'original_native_reproduction':False}
 def save():(out/'summary.json').write_text(json.dumps(report,indent=2))
 save()
 try:
  import torch,transformers
  from transformers import AutoTokenizer,T5ForConditionalGeneration
  torch.set_num_threads(2);torch.set_num_interop_threads(1)
  modeldir=R.parent/'flan-t5-base-7bcac572';loadstart=time.monotonic()
  tokenizer=AutoTokenizer.from_pretrained(modeldir,local_files_only=True)
  model=T5ForConditionalGeneration.from_pretrained(modeldir,local_files_only=True,use_safetensors=True).eval()
  report.update(torch=torch.__version__,transformers=transformers.__version__,load_seconds=time.monotonic()-loadstart)
  demonstration=(R/'configs/final-execution-20261023/official-one-demonstration.txt').read_text();calls=[]
  identity={'model_version':'google/flan-t5-base@7bcac572ce56db69c1ea7c8af255c5d7c9672fc2','tokenizer_version':'7bcac572ce56db69c1ea7c8af255c5d7c9672fc2','prompt_hash':digest(demonstration),'context_limit':6000,'temperature':0,'max_output_tokens':200,'backend':'torch2.5.1cpu/transformers4.46.3-port'}
  def generate(*,question,documents,sentences,seed,identity):
   prompt=demonstration+'\n\n'+ '\n\n'.join('Wikipedia Title: '+d['source_id']+'\n'+d['text'] for d in documents)+'\n\nQ: Answer the following question by reasoning step-by-step.\n'+question+'\nA: '+' '.join(sentences)
   return actual(prompt,seed,'interleaved-platform')
  def actual(prompt,seed,scope):
   torch.manual_seed(seed);start=time.monotonic();raw=tokenizer(prompt,return_tensors='pt');n=int(raw.input_ids.shape[1])
   if n>6000:raise ValueError('CONTEXT_LIMIT_NO_SILENT_TRUNCATION')
   with torch.inference_mode():output=model.generate(**raw,max_length=200,do_sample=False)
   text=tokenizer.decode(output[0],skip_special_tokens=True)
   call={'scope':scope,'prompt':prompt,'prompt_hash':digest(prompt),'input_tokens':n,'output_tokens':int(output.shape[1]),'generated_text':text,'seconds':time.monotonic()-start,'seed':seed,'model_identity':identity}
   calls.append(call)
   with (out/'generations.jsonl').open('a') as f:f.write(json.dumps(call)+'\n')
   return text
  # Official repository demonstration context, answer removed. Not original benchmark.
  original=demonstration[:demonstration.rfind('\nA:')]+ '\nA:'
  report['official_prompt_example_output']=actual(original,2026102303,'official-demo-context-completion-not-benchmark')
  dbpath=R/'artifacts/reference-r3/development.sqlite';datahash=hashlib.sha256(dbpath.read_bytes()).hexdigest()
  db=sqlite3.connect('file:'+str(dbpath)+'?mode=ro',uri=True)
  records={mid:[Fact(**json.loads(line)) for line in text.splitlines() if line] for mid,text in db.execute('SELECT mid,text FROM bodies')}
  node=next(n for n in ast.parse((R/'scripts/r3_development.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='cases');ns={'Fact':Fact,'Rules':Rules,'replace':replace};exec(compile(ast.Module(body=[node],type_ignores=[]),'existing-dev-cases','exec'),ns)
  selected=[c for c in ns['cases']() if c['case'] in ('direct','two_hop')];runs=[]
  if len(selected)!=2:raise ValueError('EXACT_TWO_EXPECTED_DEVELOPMENT_CASES')
  for c in selected:
   goals=c['goals'];neg=[replace(goals[0],polarity=-1)] if len(goals)==1 else None;core=[f for fs in c['records'] for f in fs];keys={f.key for f in core};recs={m:fs for m,fs in records.items() if any(f.key in keys for f in fs)}
   def ref(target):
    rs=minimal_routes(core,target,c['rules']) if target else frozenset();sup=minimal_record_supports(recs,target,c['rules']) if target else frozenset()
    return {'routes':rs,'ids':set().union(*sup) if sup else set(),'complete':True}
   reference={'split':'development','records':recs,'groups':{m:'fixture-origin:'+m for m in recs},'positive':ref(goals),'negative':ref(neg),'negative_goals':neg}
   rid='ircot-base-cpu-'+c['task_id'];config={'identity':identity,'K':16,'per_step':6,'max_reason_steps':3,'native_paragraph_cap':15,'development_port':True,'source_hash':digest({str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (R/'src/evidence_platform').rglob('*.py')})}
   runid={'run_id':rid,'task_id':c['task_id'],'method':'ircot-base-cpu-adapted','config_hash':digest(config),'data_hash':datahash,'protocol_hash':hashlib.sha256((R/'evidence/protocols/016-r3.md').read_bytes()).hexdigest()}
   pub=PublicInput(c['task_id'],' and '.join(f'{g.subject} reaches {g.object}' for g in goals),tuple(dict.fromkeys(e for g in goals for e in (g.subject,g.object))))
   result=execute(db,pub,goals,c['rules'],BudgetedIRCoT(generate,identity,per_step=6,max_steps=3,native_paragraph_cap=15),16,2026102303,runid,reference,str(out/(rid+'.jsonl')),registry_path=out/'trusted-runner-registry'/(rid+'.json'))
   result['actual_configuration']=config;(out/(rid+'.json')).write_text(json.dumps(result,indent=2));runs.append({'run_id':rid,'method':'ircot-base-cpu-adapted','case':c['case'],'K':16})
  (out/'runs.json').write_text(json.dumps(runs,indent=2))
  report.update(status='PASS_REAL_MODEL_DEVELOPMENT_PORT',runs=len(runs),model_calls=len(calls),formal_admission=False,scope='real generation with repository demonstration and two structured development tasks; not native benchmark reproduction or strong-baseline formal admission')
 except Exception as e:
  import traceback
  (out/'failure.txt').write_text(traceback.format_exc());report.update(status='FAIL_REAL_MODEL_PILOT',error=repr(e));raise
 finally:
  report.update(seconds=time.monotonic()-t,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024);save();print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()

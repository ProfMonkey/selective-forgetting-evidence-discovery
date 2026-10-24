"""New runs after workspace restoration; NEVER reconstruction of lost results."""
from pathlib import Path
import sys,os,json,time,sqlite3,hashlib,resource
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',OMP_NUM_THREADS='2',TOKENIZERS_PARALLELISM='false')
from current_benchmark import RULES
from current_matrix import make,reference,replay
from evidence_platform.protocol_r3.core import Fact,digest
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.ircot_adapter import BudgetedIRCoT
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.durable_delivery import commit_delivery
from evidence_platform.protocol_r3.scoped_formal import source_fingerprint

def main():
 import torch,transformers
 from transformers import AutoTokenizer,T5ForConditionalGeneration
 torch.set_num_threads(2);torch.set_num_interop_threads(1)
 O=R/('artifacts/closure-20261024/ircot-'+os.environ['IRCOT_VARIANT']);O.mkdir(parents=True,exist_ok=False);B=R/'artifacts/recovery-current-20261024/new-benchmark';data=json.loads((B/'MANIFEST.json').read_text());alltasks=json.loads((B/'TASKS.json').read_text());truth=json.loads((B/'TRUTH.json').read_text());specs=[('chain',0),('multiroute',2),('hub',1),('negative',0)];tasks=[next(t for t in alltasks if t['split']=='development' and t['stratum']==h and t['variant']==v and t['complete']) for h,v in specs];demo=(R/'configs/final-execution-20261023/official-one-demonstration.txt').read_text();identity={'model_version':'google/flan-t5-base@7bcac572ce56db69c1ea7c8af255c5d7c9672fc2','tokenizer_version':'7bcac572ce56db69c1ea7c8af255c5d7c9672fc2','prompt_hash':digest(demo),'context_limit':6000,'temperature':0,'max_output_tokens':200,'torch':torch.__version__,'transformers':transformers.__version__};cfg={'scope':'CONTROLLED_DEVELOPMENT_INTERVENTION_NOT_CONFIRMATION','rendered':os.environ['IRCOT_RENDER']=='1','tasks':[t['task_id'] for t in tasks],'K':[16],'seed':0,'max_steps':int(os.environ['IRCOT_STEPS']),'native_paragraph_cap':15,'per_step':6,'model':identity,'method':'ircot-base-budgeted-adapted','comparators':[],'source_fingerprint':source_fingerprint(R),'body':'actual paid JSON bodies; no hidden reference labels','differences':'SQLite FTS, regex sentence split,one-demo,configuration-specific step cap; NOT native paper full reproduction'};(O/'FROZEN_CONFIG.json').write_text(json.dumps(cfg,indent=2));start=time.monotonic();modeldir=R.parent/'closure-flan-t5-base';tok=AutoTokenizer.from_pretrained(modeldir,local_files_only=True);model=T5ForConditionalGeneration.from_pretrained(modeldir,local_files_only=True,use_safetensors=True).eval();load=time.monotonic()-start;calls=[];rows=[];current={};holder={};dbs={}
 def generator(*,question,documents,sentences,seed,identity):
  port=holder['port'];assert {d['source_id'] for d in documents}<=set(port.opened)
  render=cfg['rendered']; labels=holder['labels']; original_documents=documents
  if render:
   rendered=[]
   for d in documents:
    fs=[json.loads(line) for line in d['text'].splitlines() if line.strip()]
    for f in fs:
     for entity in [f['subject'],f['object']]:
      if entity not in labels:labels[entity]='entity_'+str(len(labels)+1)
    text='\n'.join(labels[f['subject']]+' '+f['relation']+' '+labels[f['object']]+'; polarity='+str(f['polarity'])+'; time=['+str(f['start'])+','+str(f['end'])+'); context='+f['context']+'; time_kind='+f['time_kind'] for f in fs)
    rendered.append({'source_id':d['source_id'],'text':text})
   documents=tuple(rendered)
   def label_text(text):
    for key,value in labels.items():text=text.replace(key,value)
    return text
   question=label_text(question);sentences=tuple(label_text(text) for text in sentences)
  prompt=demo+'\n\n'+'\n\n'.join('Wikipedia Title: '+d['source_id']+'\n'+d['text'] for d in documents)+'\n\nQ: Answer the following question by reasoning step-by-step.\n'+question+'\nA: '+' '.join(sentences);
  if render:prompt='Public rules: positive link is directed and transitive only within matching context and time; inverse_link(X,Y) means link(Y,X); alias must be explicitly supported; negative polarity is separate. Use only observed evidence. Do not invent entity IDs.\n'+prompt
  raw=tok(prompt,return_tensors='pt');n=int(raw.input_ids.shape[1]);assert n<=6000,'NO_SILENT_CONTEXT_TRUNCATION';beg=time.monotonic();torch.manual_seed(seed)
  with torch.inference_mode():y=model.generate(**raw,max_length=200,do_sample=False)
  text=tok.decode(y[0],skip_special_tokens=True);call={**current,'prompt':prompt,'text':text,'prompt_hash':digest(prompt),'input_tokens':n,'output_tokens':int(y.shape[1]),'seconds':time.monotonic()-beg,'model':identity,'paid_source_ids':[d['source_id'] for d in original_documents],'observed_alias_labels':dict(labels) if render else None};calls.append(call)
  with (O/'generations.jsonl').open('a') as f:f.write(json.dumps(call)+'\n');f.flush();os.fsync(f.fileno())
  if render:
   import re
   reverse={value:key for key,value in labels.items()}
   text=re.sub(r'(?i)\bentity[_ ](\d+)\b',lambda m:reverse.get('entity_'+m[1],m[0]),text)
  return text
 class ModelMethod(BudgetedIRCoT):
  def run(self,task,port,K,seed=0):
   holder['port']=port;holder['labels']={x:'entity_'+str(i+1) for i,x in enumerate(task.endpoints)};return super().run(task,port,K,seed)
 for t in tasks:
  corpus=data['corpora'][t['corpus']];p=R/corpus['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==corpus['sha256'];db=dbs.setdefault(t['corpus'],sqlite3.connect('file:'+str(p.resolve())+'?mode=ro',uri=True));ref=reference(t,truth[t['task_id']]);goal=Fact(**t['goal']);pub=PublicInput(t['task_id'],t['query'],tuple(t['endpoints']));reg={'version':'public-refutations-1','target_hash':digest([asdict(goal)]),'rule_fingerprint':RULES.fingerprint,'claims':[{'id':'negative-point','scope':'point','goals':[asdict(replace(goal,polarity=-1))]}]}
  for K in cfg['K']:
   for name in ['ircot-base-budgeted-adapted']+cfg['comparators']:
    rid='closure-'+os.environ['IRCOT_VARIANT']+'-'+t['task_id'][-16:]+'-'+name+'-K'+str(K);current.update(run_id=rid,task_id=t['task_id'],K=K);rp=O/(rid+'.json');pin=O/'trusted-runner-registry'/(rid+'.json');ident={'run_id':rid,'task_id':t['task_id'],'method':name,'config_hash':digest({**cfg,'method':name,'K':K}),'data_hash':corpus['sha256'],'protocol_hash':RULES.fingerprint};beg=time.monotonic();before=len(calls);method=ModelMethod(generator,identity,per_step=6,max_steps=cfg['max_steps'],native_paragraph_cap=15) if name=='ircot-base-budgeted-adapted' else make(name)
    r=execute(db,pub,[goal],RULES,method,K,0,ident,ref,str(rp.with_suffix('.jsonl')),registry_path=pin,public_refutations=reg,trusted_refutation_hash=digest(reg));commit_delivery(rp.with_suffix('.jsonl'),rp,r);audit=replay(rp,db,ref,pin);row={'run_id':rid,'task_id':t['task_id'],'method':name,'K':K,'status':'EXECUTED','phase1_stop':r['phase1_stop'],'phase2_stop':r['phase2_stop'],'SR_search':r['reliability']['positive']['adjusted']['search'],'SR_proof':r['reliability']['positive']['adjusted']['proof'],'ER':r['metrics']['positive'].get('ER_fact_open'),'opened':r['opened'],'queries':r['retrieval_calls'],'model_calls':len(calls)-before,'proofs':audit['proofs'],'independent_replay':True,'seconds':time.monotonic()-beg,'report':str(rp.relative_to(R))};rows.append(row)
    with (O/'PROGRESS.jsonl').open('a') as f:f.write(json.dumps(row)+'\n');f.flush();os.fsync(f.fileno())
    print(name,K,t['stratum'],row['phase1_stop'],flush=True)
 (O/'RESULTS.json').write_text(json.dumps(rows,indent=2));(O/'STATUS.json').write_text(json.dumps({'planned':4,'recorded':len(rows),'model_calls':len(calls),'input_tokens':sum(c['input_tokens'] for c in calls),'output_tokens':sum(c['output_tokens'] for c in calls),'load_seconds':load,'total_seconds':time.monotonic()-start,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'formal':False,'phase_failures':sum(r['phase1_stop']!='COMPLETED' or r['phase2_stop']!='COMPLETED' for r in rows)},indent=2));print('finished',len(rows),flush=True)
if __name__=='__main__':main()

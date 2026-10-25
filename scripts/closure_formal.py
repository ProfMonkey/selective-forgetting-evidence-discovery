"""Prospective fixed controlled benchmark, immutable attempts, no score-selected retry."""
from pathlib import Path
import sys,json,sqlite3,hashlib,os,time,subprocess,traceback
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from current_matrix import METHODS,make,reference,replay
from current_benchmark import RULES
from evidence_platform.protocol_r3.core import Fact,digest
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.scoped_formal import source_fingerprint,execute_formal
from evidence_platform.protocol_r3.durable_delivery import commit_delivery
from evidence_platform.protocol_r3.runbook import RunBook,checkout_guard
A=R/'artifacts/closure-20261024';B=A/'new-benchmark-v2';F=A/'formal';C=R/'configs/closure-20261024'
BUDGETS=[4,8,16,32,64]
def data():return json.loads((B/'MANIFEST.json').read_text()),json.loads((B/'TASKS.json').read_text()),json.loads((B/'TRUTH.json').read_text())
def freeze():
 audit=json.loads((A/'DATA_ADMISSION.json').read_text());assert audit['all_agree'] and audit['family_cross_split']==0 and audit['legacy_public_id_attack_matches']==0 and audit['private_key_commitment_verified']
 suite=json.loads((R/'artifacts/continuation-20261025/full-suite/result.json').read_text());assert suite['exit_status']==0 and suite['failed']==0
 C.mkdir(exist_ok=False);F.mkdir(exist_ok=False)
 dm,tasks,truth=data();held=[t for t in tasks if t['split']=='heldout'];corpus=dm['corpora']['heldout-0'];sf=source_fingerprint(R);code=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
 assert not subprocess.check_output(['git','status','--porcelain','--','src','vendor'],cwd=R,text=True).strip(),'COMMIT_IMPLEMENTATION_BEFORE_FREEZE'
 methods=METHODS+['ircot_official_core_budgeted'];registry=[]
 for n in methods:registry.append({'name':n,'source':code,'deterministic':True,'active_seeds':[0],'random_seed_candidates':[13,17,29],'random_repeats':'NOT_APPLICABLE_NO_STOCHASTIC_COMPONENT','kind':'external_official_core_task_budget_backend_prompt_adaptation' if n.startswith('ircot_') else 'versioned_control_or_ablation','same_assembly':'common method-side minimal proof assembly on legally exposed candidate facts','paper_reproduction':False})
 (C/'METHOD_REGISTRY.json').write_text(json.dumps(registry,indent=2))
 manifest={'version':'scoped-formal-structured-1','scope':'FIXED_STRUCTURED_BENCHMARK_DESCRIPTIVE','source_fingerprint':sf,'source_commit':code,'source_kind':'AUTHORED_EXPLICIT_STRUCTURED_FACTS','authorization':'USER_FINAL_EXECUTION_20261023','authorization_extension':'USER_CLOSURE_EXECUTION_20261024','budgets':BUDGETS,'primary_K':16,'deterministic_seeds':[0],'rule_fingerprint':RULES.fingerprint,'methods':methods,'tasks':[],'corpora':{'heldout':corpus},'inference':'DESCRIPTIVE_ONLY_NO_P_OR_CI','preflight_passed':True,'primary_eligibility':'variant==0 and complete and positive_routes>1; original noncopy multi-route layer unchanged','family_inference':'conditional descriptive family-bootstrap diagnostics only; no IID-population guarantee','model':'google/flan-t5-base@7bcac572ce56db69c1ea7c8af255c5d7c9672fc2','external_budget_matrix':BUDGETS,'created_before_new_heldout_method_results':True,'engineering_limits':{'phase_seconds':120,'queries':200,'FTS_offset':1000,'native_ircot_sentences':10,'native_ircot_paragraphs':15,'native_ircot_generation_tokens':200,'native_ircot_context':6000},'cache':'empty per run; no cross-task/K response cache','tasks':[]}
 for t in held:
  wire={'goals':[t['goal']],'query':t['query'],'endpoints':t['endpoints']};th=digest({'public':wire,'records':truth[t['task_id']]['records'],'rule_fingerprint':RULES.fingerprint});manifest['tasks'].append({'task_id':t['task_id'],'split':'heldout','public_hash':digest(wire),'task_hash':th})
 (C/'FROZEN_PROTOCOL.json').write_text(json.dumps(manifest,indent=2));mh=digest(manifest)
 cells=[]
 for ti,t in enumerate(held):
  for K in BUDGETS:
   for name in methods:
    x={'cell_id':'cell-'+digest([t['task_id'],name,K,0])[:24],'task_id':t['task_id'],'family_id':t['family_id'],'stratum':t['stratum'],'variant':t['variant'],'method':name,'K':K,'seed':0,'config_hash':digest({'method':name,'K':K,'seed':0,'source':sf,'registry':digest(registry)}),'data_hash':corpus['sha256'],'protocol_hash':mh,'partition':('native-'+str(ti%2)) if name.startswith('ircot_') else 'control-task-'+str(ti).zfill(3)}
    if not t['complete']:x['eligibility_exclusion']='UNKNOWN_TIME_REFERENCE_INCOMPLETE_RETAINED_NOT_SCORED'
    elif name=='paid_yen' and t['variant']!=0:x['eligibility_exclusion']='NATIVE_YEN_DOMAIN_NO_ALIAS_INVERSE_MULTIFACT_ADAPTATION'
    cells.append(x)
 plan={'version':'closure-prospective-matrix-1','protocol_hash':mh,'source_commit':code,'source_fingerprint':sf,'cells':cells}
 (C/'RUN_MATRIX.json').write_text(json.dumps(plan,separators=(',',':')))
 (C/'DATA_SPLIT_MANIFEST.json').write_text(json.dumps({'data_manifest':dm,'all_tasks':tasks,'family_isolation':'all 3 variants of each nonisomorphic core in one split','splits':{'development':720,'calibration':240,'heldout':240},'key':'researcher private, unavailable to methods'},indent=2))
 (C/'STATISTICS_PLAN.json').write_text(json.dumps({'primary':'SR_route_open_adjusted_positive','secondary':['SR_route_proof_adjusted_positive','ER_fact_open','SC_id_open','opened','seconds','failure'],'K':BUDGETS,'main_K':16,'primary_eligibility':manifest['primary_eligibility'],'bootstrap':{'B':10000,'seed':20261022,'bundle':'family tasks, methods, K and seeds together','weights':'fixed frozen stratum task counts n_h/n','quantile':'linear type7','confidence':0.95,'status':'descriptive conditional interval, no population coverage certification'},'test':{'two_sided':'abs paired task weighted effect','unit':'whole family sign','exact':'b/2**G when G<=20','MC':'(b+1)/(B+1)','B':100000,'seed':20261022,'assumption':'family paired differences jointly invariant to independent family sign swaps; unverified for deterministic authored benchmark; sensitivity, not confirmatory claim'},'multiplicity':'Holm .05 across predeclared primary mechanism and proof comparisons spindle vs recursive/rank_best/bfs_observed/multisource_bfs/paid_fca/ircot_official_core_budgeted; no novelty or general population claim','failure':'all planned eligible method failures stay in denominator at reliability-adjusted score; missing artifacts NA and distinct invalid state, no complete-case substitution'},indent=2))
 for p in sorted({x['partition'] for x in cells}):RunBook.create(F/p,{**plan,'cells':[x for x in cells if x['partition']==p]}).close()
 (C/'FREEZE_RECEIPT.json').write_text(json.dumps({'time':time.time(),'source_commit':code,'source_fingerprint':sf,'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in C.iterdir() if p.is_file()},'cells':len(cells),'control_cells':36000,'native_cells':1200,'heldout_scores_read_before_freeze':False},indent=2));print('FROZEN',len(cells),flush=True)
def run(partition):
 m=json.loads((C/'FROZEN_PROTOCOL.json').read_text());p=json.loads((F/partition/'plan.json').read_text());checkout_guard(R,p['source_commit']);assert source_fingerprint(R)==p['source_fingerprint'];book=RunBook(F/partition,digest(p));dm,tasks,truth=data();tasks={t['task_id']:t for t in tasks};corpus=dm['corpora']['heldout-0'];db=sqlite3.connect('file:'+str((R/corpus['path']).resolve())+'?mode=ro',uri=True);refs={};rows=[];model=None
 if partition.startswith('native'):
  import torch
  from transformers import AutoTokenizer,T5ForConditionalGeneration
  from evidence_platform.protocol_r3.native_ircot import NativeBudgetedIRCoT
  torch.set_num_threads(2);torch.set_num_interop_threads(1);tok=AutoTokenizer.from_pretrained(R.parent/'closure-flan-t5-base',local_files_only=True);model=T5ForConditionalGeneration.from_pretrained(R.parent/'closure-flan-t5-base',local_files_only=True,use_safetensors=True).eval();identity={'model':m['model'],'tokenizer':m['model'],'prompt_sha256':hashlib.sha256((R/'configs/final-execution-20261023/official-one-demonstration.txt').read_bytes()).hexdigest(),'max_tokens':200,'context_limit':6000,'temperature':0};current={}
  def generator(*,prompt,source_ids,seed,identity,port):
   assert set(source_ids)<=set(port.opened)
   raw=tok(prompt,return_tensors='pt');n=int(raw.input_ids.shape[1]);assert n<=6000,'NO_SILENT_CONTEXT_TRUNCATION';start=time.monotonic();torch.manual_seed(seed)
   with torch.inference_mode():y=model.generate(**raw,max_length=200,do_sample=False)
   text=tok.decode(y[0],skip_special_tokens=True);call={'prompt':prompt,'response':text,'source_ids':list(source_ids),'input_tokens':n,'output_tokens':int(y.shape[1]),'physical_generation':True,'model':identity,'seconds':time.monotonic()-start}
   with (current['directory']/'generations.jsonl').open('a') as f:f.write(json.dumps(call)+'\n');f.flush();os.fsync(f.fileno())
   port.trace(action='provider_model_call',model=identity,prompt_hash=digest(prompt),response_hash=digest(text),input_tokens=n,output_tokens=int(y.shape[1]),source_ids=list(source_ids),physical_generation=True,paid_api_calls=0)
   return text
  method=NativeBudgetedIRCoT(generator,identity)
 def replay_one(path):
  r=json.loads(path.read_text());tid=r['identity']['task_id'];return replay(path,db,getref(tid),path.parent/'registry.json')
 def getref(tid):
  if tid not in refs:
   q=reference(tasks[tid],truth[tid]);q['task_hash']=next(x['task_hash'] for x in m['tasks'] if x['task_id']==tid);refs[tid]=q
  return refs[tid]
 print('RESUME',book.resume_dead(replay_one),flush=True)
 terminal={x['cell_id'] for x in book.accounting()['attempts'] if x['state'] in ('VERIFIED','NOT_APPLICABLE')}
 for i,cell in enumerate(p['cells']):
  cid=cell['cell_id']
  if cid in terminal:continue
  if cell.get('eligibility_exclusion'):book.not_applicable(cid);continue
  rid,out=book.begin(cid);t=tasks[cell['task_id']];rp=out/'report.json';pin=out/'registry.json';g=Fact(**t['goal']);ident={k:cell[k] for k in ['task_id','method','config_hash','data_hash','protocol_hash']};ident['run_id']=rid;reg={'version':'public-refutations-1','target_hash':digest([asdict(g)]),'rule_fingerprint':RULES.fingerprint,'claims':[{'id':'negative-point','scope':'point','goals':[asdict(replace(g,polarity=-1))]}]};start=time.monotonic()
  try:
   if model is not None:current['directory']=out
   result=execute_formal(db,PublicInput(t['task_id'],t['query'],tuple(t['endpoints'])),[g],RULES,method if model is not None else make(cell['method']),cell['K'],cell['seed'],ident,getref(t['task_id']),str(rp.with_suffix('.jsonl')),manifest=m,root=R,data_path=R/corpus['path'],registry_path=pin,public_refutations=reg,trusted_refutation_hash=digest(reg));commit_delivery(rp.with_suffix('.jsonl'),rp,result);book.execution(rid);book.verify(rid,replay_one)
   row={**cell,'run_id':rid,'status':'EXECUTED_REPLAYED','seconds':time.monotonic()-start,'SR':result['reliability']['positive']['adjusted']['search'],'proof_SR':result['reliability']['positive']['adjusted']['proof'],'ER':result['metrics']['positive'].get('ER_fact_open'),'opened':result['opened'],'phase1_stop':result['phase1_stop'],'phase2_stop':result['phase2_stop'],'report':str(rp.relative_to(R)) if rp.is_relative_to(R) else str(rp)}
  except Exception as e:
   (out/'HARNESS_ERROR.txt').write_text(traceback.format_exc());book.fail(rid,type(e).__name__+':'+str(e));row={**cell,'run_id':rid,'status':'HARNESS_FAILED','error':repr(e),'seconds':time.monotonic()-start}
  with (F/partition/'PROGRESS.jsonl').open('a') as f:f.write(json.dumps(row)+'\n');f.flush();os.fsync(f.fileno())
  if i%50==0:print(partition,i+1,'/',len(p['cells']),row['status'],flush=True)
 account=book.accounting();(F/partition/'ACCOUNTING.json').write_text(json.dumps(account));book.checkpoint(A/'formal-checkpoints'/(partition+'.zip'),require_complete=account['evidence_complete']);book.close();print('DONE',partition,account['verified_cells'],account['not_applicable_cells'],len(account['missing_cells']),flush=True)
if __name__=='__main__':freeze() if sys.argv[1]=='freeze' else run(sys.argv[2])

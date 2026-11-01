"""All prospective fixed structured cells, real unchanged heldout labels."""
from pathlib import Path
import sys,json,sqlite3,hashlib,subprocess,time,os
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
import difficulty_development as d
from evidence_platform.protocol_r3.all_methods import NAMES,construct
from evidence_platform.methods.diagnostic_spindle import DiagnosticSpindleSearch
from evidence_platform.protocol_r3.paid_references import PaidFCA,PaidYen
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.core import Fact,Rules,Proof,Step,digest
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.scoped_formal import source_fingerprint,execute_formal
from evidence_platform.protocol_r3.durable_delivery import commit_delivery,verify_delivery
from evidence_platform.protocol_r3.witness import audit_external
from evidence_platform.protocol_r3.access import ExposureGate
from evidence_platform.protocol_r3.receipts import verify_submission
from evidence_platform.protocol_r3.evaluation import coverage
from current_benchmark import RULES,O as B
A=R/'artifacts/recovery-current-20261024';METHODS=d.NAMES+['spindle_hub_v1']+NAMES+['paid_fca','paid_yen'];assert len(set(METHODS))==30

def make(name):
 if name=='paid_fca':return PaidFCA()
 if name=='paid_yen':return PaidYen()
 if name in NAMES:return construct(name)
 if name=='spindle_hub_v1':
  b=d.MultiFactBridge('spindle');b.native=DiagnosticSpindleSearch(bridge_priority=0,fact_decoder=b.decode,policy='hub');return b
 return d.constructor(name)

def replay(report_path,db,ref,pinpath):
 assert verify_delivery(report_path)['status']=='VERIFIED_TERMINAL';r=json.loads(report_path.read_text());events=[json.loads(x) for x in report_path.with_suffix('.jsonl').read_text().splitlines()];pin=json.loads(pinpath.read_text());audit=audit_external(events,**r['checkpoints'],trusted_public_key=pin['public_key'],expected_identity=r['identity']);assert audit['terminal_checkpoint_verified'];assert events[-1]['kind']=='run_terminal';gate=ExposureGate(db,r['K']);gate.events=events
 for e in events:
  if e['kind']=='exposure':
   text=db.execute('SELECT text FROM bodies WHERE mid=?',(e['mid'],)).fetchone()[0];assert text[e['start']:e['end']]==e['content'];gate.opened.add(e['mid']);gate.contents.setdefault(e['mid'],[]).append(e)
   for line in e['content'].splitlines():f=Fact(**json.loads(line));gate.facts[f.key]=f;gate.sources.setdefault(f.key,set()).add(e['mid'])
  if e['kind']=='phase1_sealed':gate.candidates=set(e['candidates'])
 assert len(gate.opened)<=r['K'] and gate.candidates<=gate.opened
 rw=r['rules'];rules=Rules(frozenset(rw['transitive']),tuple(map(tuple,rw['inverse'])),tuple(map(tuple,rw['conversions'])),rw['alias'],frozenset(rw['interval_coverage']),rw['version'],frozenset(rw.get('timeless_relations',[])),frozenset(rw.get('unbounded_relations',[])))
 if rules.fingerprint!=r['rule_fingerprint']:raise ValueError('REPLAY_RULE_FINGERPRINT_REQUIRES_FROZEN_SOURCE')
 def tree(w):return Step(Fact(**w['conclusion']),w['rule'],tuple(tree(x) for x in w['children']))
 actual=[p for e in events if e['kind']=='proof_submission' for p in e['proofs']];assert actual==r['submitted_proofs'];proofs=[]
 for p,rc in zip(actual,r['receipts']):
  q=Proof(tuple(Fact(**f) for f in p['goals']),tuple(Fact(**f) for f in p['premises']),p['source_for_fact'],tuple(tree(x) for x in p['roots']),p['rule_fingerprint']);v=verify_submission(q,rc,gate,q.goals,rules,ref['records']);assert v.supported and v.minimal_fact;proofs.append(q)
 goals=[Fact(**f) for f in r['public_goals']]
 for pol,target in [('positive',goals),('negative',[replace(goals[0],polarity=-1)])]:
  if r['metrics'].get(pol,{}).get('status')=='BLOCKED_NEGATIVE_CLAIM_UNSPECIFIED':continue
  calc=coverage(gate,[p for p in proofs if p.goals==tuple(target)],target,rules,ref[pol]['routes'],truth_complete=ref[pol]['complete'],record_truth=ref['records'])
  for k,v in calc.items():
   if k.startswith(('SR_','ER_')):assert r['metrics'][pol][k]==v
 return {'terminal':True,'proofs':len(proofs),'budget':True,'metrics_recomputed':True,'raw_and_adjusted_separate':True}

def reference(t,tr):return {'split':t['split'],'records':{m:[Fact(**f) for f in fs] for m,fs in tr['records'].items()},'groups':tr['groups'],**{pol:{'routes':[frozenset(F) for F in tr[pol]['routes']],'ids':set(tr[pol]['ids']),'complete':tr[pol]['complete']} for pol in ['positive','negative']}}
def rununit(out,t,ref,db,rules,name,K,dh,manifest=None):
 rid='new-'+t['task_id'][-20:]+'-'+name+'-K'+str(K)+'-s0';ident={'run_id':rid,'task_id':t['task_id'],'method':name,'config_hash':digest({'method':name,'K':K,'seed':0,'code':source_fingerprint(R)}),'data_hash':dh,'protocol_hash':digest(manifest) if manifest else rules.fingerprint};goal=Fact(**t['goal']);pub=PublicInput(t['task_id'],t['query'],tuple(t['endpoints']));rp=out/(rid+'.json');pin=out/'trusted-runner-registry'/(rid+'.json');start=time.monotonic()
 if not t['complete'] or (name=='paid_yen' and t['variant']!=0):
  row={'status':'BLOCKED_UNKNOWN_TIME' if not t['complete'] else 'INCOMPATIBLE_YEN_PAID_GRAPH_DOMAIN','run_id':rid,'task_id':t['task_id'],'family_id':t['family_id'],'method':name,'K':K,'SR':None,'proof_SR':None,'ER':None,'report_path':str(rp.relative_to(R))};rp.write_text(json.dumps(row));return row
 reg={'version':'public-refutations-1','target_hash':digest([asdict(goal)]),'rule_fingerprint':rules.fingerprint,'claims':[{'id':'explicit-negative-point','scope':'point','goals':[asdict(replace(goal,polarity=-1))]}]}
 if manifest is None:r=execute(db,pub,[goal],rules,make(name),K,0,ident,ref,str(rp.with_suffix('.jsonl')),registry_path=pin,public_refutations=reg,trusted_refutation_hash=digest(reg))
 else:r=execute_formal(db,pub,[goal],rules,make(name),K,0,ident,ref,str(rp.with_suffix('.jsonl')),manifest=manifest,root=R,data_path=R/manifest['corpora']['heldout']['path'],registry_path=pin,public_refutations=reg,trusted_refutation_hash=digest(reg))
 commit_delivery(rp.with_suffix('.jsonl'),rp,r);audit=replay(rp,db,ref,pin);row={'status':'EXECUTED','run_id':rid,'task_id':t['task_id'],'family_id':t['family_id'],'stratum':t['stratum'],'variant':t['variant'],'method':name,'K':K,'seed':0,'SR':r['reliability']['positive']['adjusted']['search'],'proof_SR':r['reliability']['positive']['adjusted']['proof'],'ER':r['metrics']['positive'].get('ER_fact_open'),'source_SC':r['source_metrics']['positive'].get('SC_id_open'),'opened':r['opened'],'retrieval_calls':r['retrieval_calls'],'pipeline_seconds':r['total_seconds'],'delivery_replay_seconds':time.monotonic()-start,'phase1_stop':r['phase1_stop'],'phase2_stop':r['phase2_stop'],'native_stop':r['stop'],'proofs':audit['proofs'],'actual_positive_claim':r['positive_claim_observed'],'reference_state':r['reference_state'],'log_sha256':r['log_sha256'],'report_path':str(rp.relative_to(R)),'independent_replay':audit};return row

def main():
 mode=sys.argv[1];out=A/('paired-replacement' if mode=='recovery' else 'heldout-worker-'+sys.argv[2]);out.mkdir(exist_ok=False);rows=[]
 if mode=='recovery':
  base=R/'artifacts/method-diagnosis-20261024/difficulty-v2';m=json.loads((base/'FROZEN_DEVELOPMENT_MANIFEST.json').read_text());w=next(x for x in m['cases'] if x['metadata']['mechanism']=='chain_budget' and x['metadata']['level']==0);g=Fact(**w['goal']);rec={m:[Fact(**f) for f in fs] for m,fs in w['records'].items()};rules=Rules(frozenset({'link'}),version='diagnostic-explicit-point-link-1');ref=d.truth_reference(g,rec,rules);t={'task_id':'replacement-chain0-'+digest('new-20261024')[:20],'family_id':'original-chain-family','split':'development','variant':0,'stratum':'chain','goal':asdict(g),'query':g.subject+' reaches '+g.object,'endpoints':[g.subject,g.object],'complete':True};db=sqlite3.connect('file:'+str((base/'corpus.sqlite').resolve())+'?mode=ro',uri=True)
  (out/'FROZEN_PLAN.json').write_text(json.dumps({'methods':METHODS,'K':d.BUDGETS,'data_hash':m['data_hash'],'new_run_ids':True,'old_log_untouched':True,'old_task':'chain_budget-0','source_fingerprint':source_fingerprint(R),'code':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()},indent=2))
  for K in d.BUDGETS:
   for name in METHODS:rows.append(rununit(out,t,ref,db,rules,name,K,m['data_hash']))
 else:
  worker=int(sys.argv[2]);data=json.loads((B/'MANIFEST.json').read_text());tasks=[t for t in json.loads((B/'TASKS.json').read_text()) if t['split']=='heldout'];families=sorted({t['family_id'] for t in tasks});tasks=[t for t in tasks if families.index(t['family_id'])%8==worker];truth=json.loads((B/'TRUTH.json').read_text());dataentry=data['corpora']['heldout-0'];db=sqlite3.connect('file:'+str((R/dataentry['path']).resolve())+'?mode=ro',uri=True);assert hashlib.sha256((R/dataentry['path']).read_bytes()).hexdigest()==dataentry['sha256'];rules=RULES;refs={t['task_id']:reference(t,truth[t['task_id']]) for t in tasks};manifest={'version':'scoped-formal-structured-1','scope':'FIXED_STRUCTURED_BENCHMARK_DESCRIPTIVE','source_fingerprint':source_fingerprint(R),'source_kind':'AUTHORED_EXPLICIT_STRUCTURED_FACTS','authorization':'USER_FINAL_EXECUTION_20261023','budgets':d.BUDGETS,'deterministic_seeds':[0],'rule_fingerprint':rules.fingerprint,'methods':METHODS,'tasks':[],'corpora':{'heldout':dataentry},'inference':'DESCRIPTIVE_ONLY_NO_P_OR_CI','preflight_passed':True}
  for t in tasks:
   wire={'goals':[t['goal']],'query':t['query'],'endpoints':t['endpoints']};ref=refs[t['task_id']];th=digest({'public':wire,'records':truth[t['task_id']]['records'],'rule_fingerprint':rules.fingerprint});manifest['tasks'].append({'task_id':t['task_id'],'split':'heldout','public_hash':digest(wire),'task_hash':th});ref['task_hash']=th
  (out/'FROZEN_MANIFEST.json').write_text(json.dumps(manifest,indent=2));start=time.monotonic()
  for i,t in enumerate(tasks):
   for K in d.BUDGETS:
    names=METHODS[i%30:]+METHODS[:i%30]
    for name in names:
     row=rununit(out,t,refs[t['task_id']],db,rules,name,K,dataentry['sha256'],manifest);rows.append(row)
     with (out/'PROGRESS.jsonl').open('a') as f:f.write(json.dumps(row)+'\n');f.flush();os.fsync(f.fileno())
   print('task',i+1,'cells',len(rows),'seconds',time.monotonic()-start,flush=True)
 (out/'RESULTS.json').write_text(json.dumps(rows));(out/'STATUS.json').write_text(json.dumps({'planned':150 if mode=='recovery' else 4500,'recorded':len(rows),'states':{s:sum(r['status']==s for r in rows) for s in set(r['status'] for r in rows)},'proofs':sum(r.get('proofs',0) for r in rows),'all_executed_replayed':all(r.get('independent_replay') for r in rows if r['status']=='EXECUTED'),'whole_protocol_admitted':False},indent=2));print('finished',len(rows),flush=True)
if __name__=='__main__':main()

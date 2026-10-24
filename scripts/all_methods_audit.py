"""Read-only old evidence, independently replay only NEW runs, aligned paired analysis."""
from pathlib import Path
import sys,json,csv,sqlite3,hashlib,itertools,collections,zipfile,time
from dataclasses import replace
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
import difficulty_development as d
from evidence_platform.protocol_r3.core import Fact,Proof,Step,Rules,digest
from evidence_platform.protocol_r3.access import ExposureGate
from evidence_platform.protocol_r3.receipts import verify_submission
from evidence_platform.protocol_r3.witness import audit_external
from evidence_platform.protocol_r3.evaluation import coverage
from evidence_platform.protocol_r3.path_truth import record_supports

OUT=ROOT/'artifacts/all-methods-20261024';BASE=ROOT/'artifacts/method-diagnosis-20261024';D=BASE/'difficulty-v2';m=json.loads((D/'FROZEN_DEVELOPMENT_MANIFEST.json').read_text());cases={w['metadata']['mechanism']+'-'+str(w['metadata']['level']):w for w in m['cases']};rules=Rules(frozenset({'link'}),version='diagnostic-explicit-point-link-1');db=sqlite3.connect('file:'+str((D/'corpus.sqlite').resolve())+'?mode=ro',uri=True);refs={};rows=[];counts=collections.Counter();proofexceptions=[]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(name,x):p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2))
def tree(x):return Step(Fact(**x['conclusion']),x['rule'],tuple(tree(v) for v in x['children']))
def flat(report,tid,method,K,reportpath,independent=False):
 w=cases[tid];goal=Fact(**w['goal']);records={mid:[Fact(**f) for f in fs] for mid,fs in w['records'].items()}
 if tid not in refs:refs[tid]=d.truth_reference(goal,records,rules)
 ref=refs[tid];status=report.get('status','EXECUTED');row={'task':tid,'family':w['metadata']['family_id'],'mechanism':w['metadata']['mechanism'],'level':w['metadata']['level'],'method':method,'K':K,'seed':0,'scope':'DEVELOPMENT_ONLY','comparison_group':'LIMITED_DOMAIN_REFERENCE' if method=='paid_bfs_plus_yen1971' else 'L_STRUCTURED_SEARCH_MECHANISMS','status':status,'report_path':str(reportpath.relative_to(ROOT)),'report_sha256':sha(reportpath),'data_hash':m['data_hash'],'metric_version':'r3-unchanged-core-evaluation','truth_complete':goal.time_kind!='unknown','positive_routes':len(ref['positive']['routes']),'independent_replay_this_round':independent}
 if report.get('metrics') is None:return row
 log=reportpath.with_suffix('.jsonl');evs=[json.loads(x) for x in log.read_text().splitlines()];reg=json.loads((reportpath.parent/'trusted-runner-registry'/reportpath.name).read_text());audit=audit_external(evs,**report['checkpoints'],trusted_public_key=reg['public_key'],expected_identity=report['identity']);assert audit['acquisition_log_trusted'];prooftrusted=audit['assembly_log_trusted'];counts['acquisition_seals_read_verified']+=1;counts['terminal_seals_read_verified']+=int(prooftrusted)
 gate=ExposureGate(db,K);gate.events=evs;routes=ref['positive']['routes'];A=B=None;querykeys=[];created=selected=0;prefix=[];sourcehits=collections.Counter();nonref=0;E=set().union(*routes) if routes else set()
 for e in evs:
  if e['kind']=='retrieval':querykeys.append((e['query'],tuple(e['ids'])))
  native=e.get('native',{});created+=native.get('kind')=='branch_created' or e.get('action')=='branch_created';selected+=native.get('kind')=='branch_selected'
  if e['kind']=='exposure':
   text=db.execute('SELECT text FROM bodies WHERE mid=?',(e['mid'],)).fetchone()[0];assert text[e['start']:e['end']]==e['content'];assert e['phase']=='acquisition';gate.opened.add(e['mid']);sourcehits[e['mid']]+=1;gate.contents.setdefault(e['mid'],[]).append(e);ff=[]
   for line in e['content'].splitlines():
    f=Fact(**json.loads(line));ff.append(f);gate.facts[f.key]=f;gate.sources.setdefault(f.key,set()).add(e['mid'])
   if not {f.key for f in ff}&E:nonref+=1
   found=sum(F<=set(gate.facts) for F in routes)
   if routes and A is None and found:A=len(gate.opened)
   if routes and B is None and found==len(routes):B=len(gate.opened)
  if e['kind']=='phase1_sealed':gate.candidates=set(e['candidates'])
 assert len(gate.opened)==report['opened'] and len(gate.opened)<=K and gate.candidates<=gate.opened
 metrics=report['metrics'];verdicts=[]
 if independent:
  assert prooftrusted
  wires=[p for e in evs if e['kind']=='proof_submission' for p in e['proofs']];assert wires==report['submitted_proofs'];assert len(wires)==len(report['receipts']);proofs=[]
  for wire,receipt in zip(wires,report['receipts']):
   pr=Proof(tuple(Fact(**x) for x in wire['goals']),tuple(Fact(**x) for x in wire['premises']),wire['source_for_fact'],tuple(tree(x) for x in wire['roots']),wire['rule_fingerprint']);v=verify_submission(pr,receipt,gate,pr.goals,rules,records);assert v.supported and v.minimal_fact;proofs.append(pr);counts['new_verified_proofs']+=1
  for pol,gs in [('positive',[goal]),('negative',[replace(goal,polarity=-1)])]:
   if metrics[pol].get('status')=='BLOCKED_NEGATIVE_CLAIM_UNSPECIFIED':continue
   calc=coverage(gate,[p for p in proofs if p.goals==tuple(gs)],gs,rules,ref[pol]['routes'],record_truth=records,truth_complete=ref[pol]['complete'])
   for k,v in calc.items():
    if k.startswith(('ER_','SR_')):assert metrics[pol].get(k)==v,(tid,method,K,k,v,metrics[pol].get(k))
   counts['new_metric_groups']+=1
  counts['new_runs_replayed']+=1
 row.update(log_path=str(log.relative_to(ROOT)),log_sha256=sha(log),proof_delivery_status='VERIFIED' if prooftrusted else 'NA_PENDING_ATTRIBUTION_SEALED_SEARCH_PRESERVED',opened=report['opened'],queries=report['retrieval_calls'],seconds=report.get('total_seconds'),phase1_stop=report.get('phase1_stop'),phase2_stop=report.get('phase2_stop'),native_stop=report.get('stop'),A_open=A,B_open=B,after_B=report['opened']-B if B is not None else None,unique_facts=len(gate.facts),nonpositive_reference_body_count=nonref,branch_created=created,branch_selected=selected if ('spindle' in method or 'adaptive' in method) else None,exact_repeated_query_results=len(querykeys)-len(set(querykeys)),reference_complete_claim=report.get('reference_complete_claim',False),observed_support_state=report.get('observed_support_state'),config_hash=report['identity']['config_hash'],protocol_hash=report['identity']['protocol_hash'],public_task_id=report['identity']['task_id'])
 for pol in ('positive','negative'):
  mm=metrics[pol]
  for key in ('SR_route_open','SR_route_pool','SR_route_proof','ER_fact_open','ER_fact_pool','ER_fact_proof'):row[pol+'_'+key]=mm.get(key) if prooftrusted or not key.endswith('_proof') else None
  for name in ('search','proof'):row[pol+'_'+name+'_adjusted']=report.get('reliability',{}).get(pol,{}).get('adjusted',{}).get(name) if prooftrusted or name=='search' else None
  for k,v in report.get('sources',{}).get(pol,{}).items():
   if k.startswith('SC_'):row[pol+'_'+k]=v if prooftrusted or not k.endswith('_proof') else None
 if not prooftrusted:proofexceptions.append(row)
 return row

def main():
 # Read aligned prior runs; DO NOT rerun methods or the old 7560 matrix.
 groups=[(D,json.loads((D/'RUNS.json').read_text()),False),(BASE/'hub-paired-v1',[r for r in json.loads((BASE/'hub-paired-v1/RUNS.json').read_text()) if r['method']=='spindle_hub_v1'],False),(OUT/'supplement-v1',json.loads((OUT/'supplement-v1/RUNS.json').read_text()),True),(OUT/'yen-reference-v1',json.loads((OUT/'yen-reference-v1/RUNS.json').read_text()),True)]
 for folder,rr,ind in groups:
  for r in rr:
   tid=r['task'];name=r['method'];K=r['K'];path=ROOT/r['report_path'] if 'report_path' in r else folder/(r.get('run_id',f'{tid}-{name}-K{K}')+'.json');report=json.loads(path.read_text());rows.append(flat(report,tid,name,K,path,ind))
 assert len({(r['task'],r['method'],r['K'],r['seed']) for r in rows})==len(rows)
 fields=sorted(set().union(*(r.keys() for r in rows)))
 with (OUT/'all_methods_executed_and_domain_results.csv').open('x',newline='') as f:ww=csv.DictWriter(f,fieldnames=fields);ww.writeheader();ww.writerows(rows)
 write('ALIGNED.json',rows);write('INDEPENDENT_REPLAY.json',dict(counts));write('INTEGRITY_EXCEPTIONS.json',proofexceptions)
 summary=[]
 for name in sorted({r['method'] for r in rows}):
  for K in d.BUDGETS:
   rr=[r for r in rows if r['method']==name and r['K']==K];vv=[r for r in rr if r.get('positive_search_adjusted') is not None];pv=[r for r in rr if r.get('positive_proof_adjusted') is not None];bb=[r for r in vv if r['B_open'] is not None]
   summary.append({'method':name,'K':K,'cells':len(rr),'executed':sum(r['status']=='EXECUTED' for r in rr),'status_counts':dict(collections.Counter(r['status'] for r in rr)),'positive_n':len(vv),'positive_proof_n':len(pv),'SR_open_adjusted':sum(r['positive_search_adjusted'] for r in vv)/len(vv) if vv else None,'SR_proof_adjusted':sum(r['positive_proof_adjusted'] for r in pv)/len(pv) if pv else None,'ER_open':sum(r['positive_ER_fact_open'] for r in vv)/len(vv) if vv else None,'mean_open_all_executed':sum(r['opened'] for r in rr if r.get('opened') is not None)/sum(r.get('opened') is not None for r in rr) if any(r.get('opened') is not None for r in rr) else None,'B_reached':len(bb),'mean_B_when_reached':sum(r['B_open'] for r in bb)/len(bb) if bb else None,'mean_after_B_when_reached':sum(r['after_B'] for r in bb)/len(bb) if bb else None,'comparison_group':rr[0]['comparison_group']})
 write('SUMMARY.json',summary)
 paired=[];lookup={(r['task'],r['method'],r['K']):r for r in rows};names=sorted({r['method'] for r in rows if r['comparison_group']=='L_STRUCTURED_SEARCH_MECHANISMS'})
 for K in d.BUDGETS:
  for a,b in itertools.combinations(names,2):
   ct=collections.Counter();diff=[]
   for tid in cases:
    x=lookup[tid,a,K];y=lookup[tid,b,K];u=x.get('positive_search_adjusted');v=y.get('positive_search_adjusted')
    if u is None or v is None:ct['not_comparable']+=1;continue
    ct['paired']+=1;ct['both_full' if u==v==1 else 'only_A_full' if u==1 else 'only_B_full' if v==1 else 'neither_full']+=1;ct['A_higher' if u>v else 'B_higher' if v>u else 'equal']+=1;diff.append(u-v)
   paired.append({'A':a,'B':b,'K':K,**dict(ct),'mean_paired_difference':sum(diff)/len(diff) if diff else None,'p':None,'CI':None,'inference':'fixed development tasks only; no population inference'})
 write('PAIRED_ALL_METHODS.json',paired)
 spindle=[]
 for tid in cases:
  a=lookup[tid,'spindle',16];b=lookup[tid,'recursive',16]
  if a.get('positive_search_adjusted') is not None:spindle.append({'task':tid,'mechanism':a['mechanism'],'spindle':a['positive_search_adjusted'],'recursive':b['positive_search_adjusted'],'difference':a['positive_search_adjusted']-b['positive_search_adjusted'],'A_spindle':a['A_open'],'A_recursive':b['A_open'],'B_spindle':a['B_open'],'B_recursive':b['B_open']})
 write('SPINDLE_RECURSIVE_K16_DIFFERENCES.json',spindle)
 # Historical old CSV read-only pairing, not another independent replay/experiment.
 with (BASE/'OLD_ALIGNED_7560.csv').open() as f:old=list(csv.DictReader(f))
 write('OLD_7560_READ_ONLY_CHECK.json',{'rows':len(old),'sha256':sha(BASE/'OLD_ALIGNED_7560.csv'),'columns':list(old[0]),'methods':sorted({r.get('method','') for r in old}),'action':'read-only existing independently replayed aligned evidence; no matrix rerun'})
 print(json.dumps({'rows':len(rows),'methods':len({r['method'] for r in rows}),'new_replay':dict(counts),'integrity_exceptions':len(proofexceptions)}))
if __name__=='__main__':main()

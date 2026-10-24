"""Independent signed-log replay, exact prefix milestones and bounded feasibility."""
from pathlib import Path
import sys,json,sqlite3,itertools,collections,csv,time,hashlib
from dataclasses import replace
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
import difficulty_development as d
from evidence_platform.protocol_r3.core import Fact,Step,Proof
from evidence_platform.protocol_r3.access import ExposureGate
from evidence_platform.protocol_r3.witness import audit_external
from evidence_platform.protocol_r3.receipts import verify_submission
from evidence_platform.protocol_r3.evaluation import coverage
from evidence_platform.protocol_r3.path_truth import record_supports

out=ROOT/'artifacts/method-diagnosis-20261024/difficulty-v2';manifest=json.loads((out/'FROZEN_DEVELOPMENT_MANIFEST.json').read_text());rows=json.loads((out/'RUNS.json').read_text());cases={f"{w['metadata']['mechanism']}-{w['metadata']['level']}":w for w in manifest['cases']};rules=d.Rules(frozenset({'link'}),version='diagnostic-explicit-point-link-1');db=sqlite3.connect('file:'+str((out/'corpus.sqlite').resolve())+'?mode=ro',uri=True);cache={};counts=collections.Counter();aligned=[];start=time.monotonic()
def tree(w):return Step(Fact(**w['conclusion']),w['rule'],tuple(tree(x) for x in w['children']))
for row in rows:
 tid=row['task'];w=cases[tid];goal=Fact(**w['goal']);recs={m:[Fact(**f) for f in fs] for m,fs in w['records'].items()}
 if tid not in cache:cache[tid]=d.truth_reference(goal,recs,rules)
 ref=cache[tid];report=json.loads((out/(row['run_id']+'.json')).read_text());counts['planned_units']+=1
 if row['status']=='BLOCKED_UNKNOWN_TIME':
  assert report['metrics'] is None;counts['blocked_unknown_time']+=1;aligned.append({**row,'A_open':None,'B_open':None,'after_B':None,'theoretical_SR_ceiling':None,'diagnosis':'UNKNOWN_TIME_NOT_ZERO_SCORE'});continue
 if row['status']!='EXECUTED':counts['harness_failure']+=1;aligned.append({**row,'A_open':None,'B_open':None,'after_B':None,'theoretical_SR_ceiling':None,'diagnosis':'UNVERIFIED_PARTIAL_TRACE'});continue
 events=[json.loads(x) for x in (out/(row['run_id']+'.jsonl')).read_text().splitlines()];registry=json.loads((out/'trusted-runner-registry'/(row['run_id']+'.json')).read_text());audit=audit_external(events,**report['checkpoints'],trusted_public_key=registry['public_key'],expected_identity=report['identity']);assert audit['acquisition_log_trusted'];counts['acquisition_seals']+=1;proof_trusted=audit['assembly_log_trusted'];counts['signatures']+=proof_trusted;counts['terminal_missing_or_corrupt']+=not proof_trusted;gate=ExposureGate(db,row['K']);gate.events=events;routes=ref['positive']['routes'];E=set().union(*routes) if routes else set();A=B=None;Bseq=None;nonref=0;navcreated=navselected=activated=duplicates=0;querykeys=[];prefix=[]
 for ev in events:
  if ev['kind']=='retrieval':querykeys.append((ev['query'],tuple(ev['ids'])))
  native=ev.get('native',{})
  if native.get('kind')=='branch_created':navcreated+=1
  if native.get('kind')=='branch_selected':navselected+=1
  if native.get('kind')=='branch_activated':activated+=1
  if native.get('kind')=='duplicate_result':duplicates+=1
  if ev['kind']=='exposure':
   assert ev['phase']=='acquisition';text=db.execute('SELECT text FROM bodies WHERE mid=?',(ev['mid'],)).fetchone()[0];assert text[ev['start']:ev['end']]==ev['content'];gate.opened.add(ev['mid']);gate.contents.setdefault(ev['mid'],[]).append(ev);fs=[]
   for line in ev['content'].splitlines():
    f=Fact(**json.loads(line));gate.facts[f.key]=f;gate.sources.setdefault(f.key,set()).add(ev['mid']);fs.append(f)
   if not {f.key for f in fs}&E:nonref+=1
   found=sum(F<=set(gate.facts) for F in routes)
   if routes and A is None and found:A=len(gate.opened)
   if routes and B is None and found==len(routes):B=len(gate.opened);Bseq=ev['seq']
   prefix.append({'seq':ev['seq'],'opened':len(gate.opened),'SR_open':found/len(routes) if routes else None})
  if ev['kind']=='phase1_sealed':gate.candidates=set(ev['candidates'])
 assert len(gate.opened)<=row['K'] and gate.candidates<=gate.opened;counts['ledgers']+=1
 wires=report['submitted_proofs'] if proof_trusted else [];
 if proof_trusted:assert [p for ev in events if ev['kind']=='proof_submission' for p in ev['proofs']]==wires
 proofs=[]
 for wire,receipt in zip(wires,report['receipts'] if proof_trusted else []):
  p=Proof(tuple(Fact(**f) for f in wire['goals']),tuple(Fact(**f) for f in wire['premises']),wire['source_for_fact'],tuple(tree(x) for x in wire['roots']),wire['rule_fingerprint']);verdict=verify_submission(p,receipt,gate,p.goals,rules,recs);assert verdict.supported and verdict.minimal_fact;proofs.append(p);counts['proofs']+=1
 for polarity,gs in [('positive',[goal]),('negative',[replace(goal,polarity=-1)])]:
  if report['metrics'][polarity].get('status')=='BLOCKED_NEGATIVE_CLAIM_UNSPECIFIED':continue
  metrics=coverage(gate,[p for p in proofs if p.goals==tuple(gs)],gs,rules,ref[polarity]['routes'],record_truth=recs,truth_complete=ref[polarity]['complete'])
  for key,value in metrics.items():
   if key.startswith(('SR_','ER_')) and (proof_trusted or not key.endswith('_proof')):assert report['metrics'][polarity].get(key)==value
  counts['metric_groups']+=1
 # Exact small-route set-cover ceiling: only unions of minimal route supports
 # need consideration, irrelevant records cannot improve an optimal set.
 states={frozenset()}
 for F in routes:
  ss=record_supports(recs,[F]);states|={s|S for s in list(states) for S in ss}
 ceiling=max((sum(any(S<=s for S in record_supports(recs,[F])) for F in routes)/len(routes) for s in states if len(s)<=row['K']),default=None) if routes else None
 aligned.append({**row,'SR_proof_adjusted':row['SR_proof_adjusted'] if proof_trusted else None,'proof_delivery_status':'VERIFIED' if proof_trusted else 'NA_PENDING_ATTRIBUTION_SEALED_SEARCH_PRESERVED','A_open':A,'B_open':B,'after_B':len(gate.opened)-B if B is not None else None,'unique_facts':len(gate.facts),'queries':report['retrieval_calls'],'nonreference_body_count':nonref,'created_branches':navcreated,'selected_branches':navselected if 'spindle' in row['method'] else None,'activated_branches':activated if '_throttle' in row['method'] or '_combined' in row['method'] else None,'duplicate_result_events':duplicates,'exact_repeated_query_results':len(querykeys)-len(set(querykeys)),'theoretical_SR_ceiling':ceiling,'min_sources_first_route':min((len(s) for s in states if s),default=None),'min_sources_all_routes':min((len(s) for s in states if routes and all(any(S<=s for S in record_supports(recs,[F])) for F in routes)),default=None),'prefix':prefix,'diagnosis':'OFFLINE_MILESTONES_NOT_ONLINE_STOP_SIGNALS'})
(out/'PER_TASK_DIAGNOSIS.json').write_text(json.dumps(aligned));(out/'INDEPENDENT_REPLAY.json').write_text(json.dumps({**counts,'seconds':time.monotonic()-start,'scope':'DEVELOPMENT','no_formal_inference':True},indent=2))
fields=[k for k in aligned[0] if k!='prefix']
with (out/'aligned-metrics.csv').open('x',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');writer.writeheader();writer.writerows(aligned)
summary=[]
for method in d.NAMES:
 for K in d.BUDGETS:
  vs=[r for r in aligned if r['method']==method and r['K']==K];valid=[r for r in vs if r['SR_open_adjusted'] is not None];bb=[r for r in valid if r['B_open'] is not None]
  summary.append({'method':method,'K':K,'planned_tasks':len(vs),'positive_n':len(valid),'SR_open_adjusted':sum(r['SR_open_adjusted'] for r in valid)/len(valid),'mean_open':sum(r['opened'] for r in valid)/len(valid),'B_reached':len(bb),'mean_A_when_reached':sum(r['A_open'] for r in valid if r['A_open'] is not None)/sum(r['A_open'] is not None for r in valid) if any(r['A_open'] is not None for r in valid) else None,'mean_B_when_reached':sum(r['B_open'] for r in bb)/len(bb) if bb else None,'mean_after_B':sum(r['after_B'] for r in bb)/len(bb) if bb else None})
(out/'SUMMARY.json').write_text(json.dumps(summary,indent=2));print(json.dumps(dict(counts)))

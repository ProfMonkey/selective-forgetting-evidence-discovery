from pathlib import Path
import sys,json,sqlite3,collections
from dataclasses import replace
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
import difficulty_development as d
from evidence_platform.protocol_r3.core import Fact,Proof,Step,Rules
from evidence_platform.protocol_r3.access import ExposureGate,encode
from evidence_platform.protocol_r3.witness import audit_external
from evidence_platform.protocol_r3.receipts import verify_submission
from evidence_platform.protocol_r3.evaluation import coverage
base=ROOT/'artifacts/method-diagnosis-20261024';manifest=json.loads((base/'difficulty-v2/FROZEN_DEVELOPMENT_MANIFEST.json').read_text());cases={w['metadata']['mechanism']+'-'+str(w['metadata']['level']):w for w in manifest['cases']};counts={}
def tree(w):return Step(Fact(**w['conclusion']),w['rule'],tuple(tree(x) for x in w['children']))
for folder in ['hub-paired-v1','stop-counterexamples']:
 p=base/folder;c=collections.Counter()
 for f in p.glob('*.json'):
  r=json.loads(f.read_text())
  if 'identity' not in r:continue
  if r.get('status')=='BLOCKED_UNKNOWN_TIME':c['blocked_unknown_time']+=1;continue
  tid=r['identity']['task_id'];events=[json.loads(x) for x in f.with_suffix('.jsonl').read_text().splitlines()];reg=json.loads((p/'trusted-runner-registry'/f.name).read_text());a=audit_external(events,**r['checkpoints'],trusted_public_key=reg['public_key'],expected_identity=r['identity']);assert a['assembly_log_trusted'];c['signatures']+=1
  rw=r['rules'];rules=Rules(frozenset(rw['transitive']),tuple(map(tuple,rw['inverse'])),tuple(map(tuple,rw['conversions'])),rw['alias'],frozenset(rw['interval_coverage']),rw['version']);goals=[Fact(**g) for g in r['public_goals']]
  if folder=='hub-paired-v1':records={m:[Fact(**x) for x in fs] for m,fs in cases[tid]['records'].items()};db=sqlite3.connect('file:'+str(base/'difficulty-v2/corpus.sqlite')+'?mode=ro',uri=True)
  else:
   aa='A'+tid;bb='B'+tid;cc='C'+tid;ff=Fact(aa,'link',bb,1,0,1,'development-counterexample');records={f'{i:03}':[ff] for i in range(20 if tid.startswith('duplicates') else 5)}
   if tid.startswith('late'):records.update({'900':[Fact(aa,'link',cc,1,0,1,'development-counterexample')],'901':[Fact(cc,'link',bb,1,0,1,'development-counterexample')]})
   db=sqlite3.connect(':memory:')
  gate=ExposureGate(db,r['K']);gate.events=events
  for e in events:
   if e['kind']=='exposure':
    text=db.execute('SELECT text FROM bodies WHERE mid=?',(e['mid'],)).fetchone()[0] if folder=='hub-paired-v1' else encode(records[e['mid']]);assert e['content']==text[e['start']:e['end']];gate.opened.add(e['mid']);gate.contents.setdefault(e['mid'],[]).append(e)
    for line in e['content'].splitlines():
     fact=Fact(**json.loads(line));gate.facts[fact.key]=fact;gate.sources.setdefault(fact.key,set()).add(e['mid'])
   if e['kind']=='phase1_sealed':gate.candidates=set(e['candidates'])
  assert len(gate.opened)<=r['K'] and gate.candidates<=gate.opened;c['ledgers']+=1
  assert [x for e in events if e['kind']=='proof_submission' for x in e['proofs']]==r['submitted_proofs'];proofs=[]
  for wire,receipt in zip(r['submitted_proofs'],r['receipts']):
   pr=Proof(tuple(Fact(**x) for x in wire['goals']),tuple(Fact(**x) for x in wire['premises']),wire['source_for_fact'],tuple(tree(x) for x in wire['roots']),wire['rule_fingerprint']);v=verify_submission(pr,receipt,gate,pr.goals,rules,records);assert v.supported and v.minimal_fact;proofs.append(pr);c['proofs']+=1
  ref=d.truth_reference(goals[0],records,rules)
  for pol,gs in [('positive',goals),('negative',[replace(goals[0],polarity=-1)])]:
   if r['metrics'][pol].get('status')=='BLOCKED_NEGATIVE_CLAIM_UNSPECIFIED':continue
   met=coverage(gate,[x for x in proofs if x.goals==tuple(gs)],gs,rules,ref[pol]['routes'],record_truth=records)
   for k,val in met.items():
    if k.startswith(('ER_','SR_')):assert val==r['metrics'][pol].get(k)
   c['metric_groups']+=1
 counts[folder]=dict(c)
(base/'SUPPLEMENTARY_INDEPENDENT_REPLAY.json').write_text(json.dumps(counts,indent=2));print(json.dumps(counts))

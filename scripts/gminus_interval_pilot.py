"""Fresh small DEVELOPMENT runs plus independent persisted-log verification; no formal data."""
import sys,json,sqlite3,hashlib,time,resource
from pathlib import Path
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import Fact,Rules,digest,Proof,Step
from evidence_platform.protocol_r3.access import ExposureGate,encode
from evidence_platform.protocol_r3.baselines import PublicInput,LexicalSearch
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.oracle import minimal_routes
from evidence_platform.protocol_r3.receipts import verify_submission
from evidence_platform.protocol_r3.interval_refutations import targets,verify_counterexample,SEMANTICS,VERSION
from evidence_platform.protocol_r3.refutation_scoring import coverage_alternatives,reference_for_alternatives
from evidence_platform.protocol_r3.evaluation import coverage
from evidence_platform.protocol_r3.witness import audit_external

def main():
 out=Path(sys.argv[1]);out.mkdir(exist_ok=False,parents=True);rows=[];t=time.monotonic()
 source={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((R/'src').rglob('*.py'))}
 counts=dict(runs=0,proofs=0,counterexample_proofs=0,signatures=0,ledgers=0,formal=False)
 for variant in ['inside','left','right-outside','before-outside','conflict','positive-only','unknown','wrong-context','alias-necessary','no-exposure']:
  a=Fact('interval-A','r','interval-B',start=10,end=20);n=replace(a,polarity=-1,start=15,end=16);goals=[a];rules=Rules();fs=[n]
  if variant=='left':fs=[replace(n,start=10,end=11)]
  if variant=='right-outside':fs=[replace(n,start=20,end=21)]
  if variant=='before-outside':fs=[replace(n,start=9,end=10)]
  if variant=='conflict':fs=[a,n]
  if variant=='positive-only':fs=[a]
  if variant=='unknown':fs=[replace(n,time_kind='unknown')]
  if variant=='wrong-context':fs=[replace(n,context='other')]
  if variant=='alias-necessary':fs=[replace(n,subject='interval-X'),Fact('interval-X','alias','interval-A',start=10,end=20)]
  records={'m'+str(i):[f] for i,f in enumerate(fs)};db=sqlite3.connect(':memory:');db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)');db.execute('CREATE TABLE bodies(mid TEXT,text TEXT)')
  for mid,ff in records.items():db.execute('INSERT INTO docs VALUES(?,?)',(mid,encode(ff)));db.execute('INSERT INTO bodies VALUES(?,?)',(mid,encode(ff)))
  reg=dict(version=VERSION,target_hash=digest([asdict(a)]),rule_fingerprint=rules.fingerprint,target_semantics=[SEMANTICS],claims=[dict(id='explicit-universal-A',scope='universal_interval_counterexample',target_index=0)])
  conf=dict(registry_hash=digest(reg),K=0 if variant=='no-exposure' else 8,method='bm25',source_hash=digest(source),scope='DEVELOPMENT_ONLY')
  identity=dict(task_id=variant,run_id=variant,method='gminus-public-bm25',config_hash=digest(conf),data_hash=digest({m:[asdict(f) for f in v] for m,v in records.items()}),protocol_hash=digest({'decision':'Gminus-A','registry_version':VERSION}))
  ref=dict(split='development',records=records,groups={m:m for m in records},positive=dict(routes=minimal_routes(fs,goals,rules),ids=set(records),complete=True),negative=dict(complete=True))
  report=execute(db,PublicInput(variant,'interval-A r interval-B',('interval-A','interval-B')),goals,rules,LexicalSearch(),conf['K'],0,identity,ref,str(out/(variant+'.jsonl')),registry_path=out/'trusted-runner-registry'/(variant+'.json'),public_refutations=reg,trusted_refutation_hash=digest(reg));report['actual_configuration']=conf
  (out/(variant+'.json')).write_text(json.dumps(report,indent=2));(out/(variant+'-input.json')).write_text(json.dumps(dict(goals=[asdict(a)],records={m:[asdict(f) for f in v] for m,v in records.items()},registry=reg),indent=2))
  events=[json.loads(x) for x in (out/(variant+'.jsonl')).read_text().splitlines()];trust=json.loads((out/'trusted-runner-registry'/(variant+'.json')).read_text());audit=audit_external(events,**report['checkpoints'],trusted_public_key=trust['public_key'],expected_identity=identity);assert audit['assembly_log_trusted'];counts['signatures']+=1
  assert next(e for e in events if e['kind']=='public_refutations')['registry_hash']==digest(reg)
  g=ExposureGate(db,conf['K']);g.events=events
  for ev in events:
   if ev['kind']=='exposure':
    g.opened.add(ev['mid']);g.contents.setdefault(ev['mid'],[]).append(ev)
    for line in ev['content'].splitlines():
     f=Fact(**json.loads(line));g.facts[f.key]=f;g.sources.setdefault(f.key,set()).add(ev['mid'])
   if ev['kind']=='phase1_sealed':g.candidates=set(ev['candidates'])
  assert g.candidates<=g.opened and len(g.opened)<=conf['K'];assert g.verify_log();counts['ledgers']+=1
  def tree(w):return Step(Fact(**w['conclusion']),w['rule'],tuple(tree(x) for x in w['children']))
  ps=[]
  for wire,rc in zip(report['submitted_proofs'],report['receipts']):
   p=Proof(tuple(Fact(**x) for x in wire['goals']),tuple(Fact(**x) for x in wire['premises']),wire['source_for_fact'],tuple(tree(x) for x in wire['roots']),wire['rule_fingerprint']);assert any(p.wire() in e.get('proofs',[]) for e in events if e['kind']=='proof_submission')
   if p.goals!=tuple(goals):
    v=verify_counterexample(p,rc,g,reg,goals,rules,trusted_hash=digest(reg),record_truth=records);assert v['universal_refuted'] and not v['negative_everywhere'];counts['counterexample_proofs']+=1
   else:assert verify_submission(p,rc,g,goals,rules,records).supported
   ps.append(p);counts['proofs']+=1
  ts=targets(reg,goals,fs,rules,trusted_hash=digest(reg));nr=reference_for_alternatives(records,ts,rules,True)
  nm=coverage_alternatives(g,[p for p in ps if p.goals!=tuple(goals)],ts,rules,nr['routes'],record_truth=records)
  pm=coverage(g,[p for p in ps if p.goals==tuple(goals)],goals,rules,ref['positive']['routes'],record_truth=records)
  for label,m in [('positive',pm),('negative',nm)]:
   for key,val in m.items():
    if key.startswith(('ER_','SR_')):assert report['metrics'][label][key]==val
  expected='CONFLICT' if variant=='conflict' else 'SUPPORT_ONLY' if variant=='positive-only' else 'REFUTE_ONLY' if variant in ['inside','left','alias-necessary'] else 'NEITHER'
  assert report['observed_support_state']==expected,(variant,report['observed_support_state']);assert report['phase1_stop']==report['phase2_stop']=='COMPLETED'
  rows.append(dict(variant=variant,state=expected,opened=report['opened'],positive=pm,negative=nm));counts['runs']+=1
 counts.update(wall_seconds=time.monotonic()-t,process_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,paid_calls=0)
 (out/'source-fingerprints.json').write_text(json.dumps(source,indent=2));(out/'results.json').write_text(json.dumps(rows,indent=2));(out/'independent-replay.json').write_text(json.dumps(counts,indent=2));print(json.dumps(counts))
if __name__=='__main__':main()

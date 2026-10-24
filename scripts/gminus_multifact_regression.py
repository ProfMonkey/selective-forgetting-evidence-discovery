"""Additional hand-engineered tasks not used in original multi-fact crash; not sampled families."""
import sys,json,sqlite3,hashlib,time
from pathlib import Path
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import Fact,Rules,Proof,Step,digest
from evidence_platform.protocol_r3.access import ExposureGate,encode
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.legacy_bridge import MultiFactBridge
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.oracle import minimal_routes
from evidence_platform.protocol_r3.receipts import verify_submission
from evidence_platform.protocol_r3.witness import audit_external

def main():
 out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);rows=[];counts=dict(tasks=3,methods=3,runs=0,proofs=0,signatures=0,ledgers=0,formal=False,independent_statistical_families=None)
 a=Fact('new-A','link','new-B');b=Fact('new-A','link','new-C');r=Rules(frozenset({'link'}))
 cases=[('conjunctive',[a,b],[[Fact('new-A','alias','new-X'),Fact('new-X','link','new-B')],[Fact('new-A','link','new-Y'),Fact('new-Y','link','new-C')]]),
        ('time-and-polarity',[a],[[replace(a,end=50),replace(a,polarity=-1,start=20,end=21)],[replace(a,start=50),Fact('new-B','link','new-A')]]),
        ('shared-and-duplicate',[a,b],[[Fact('new-A','link','new-X'),Fact('new-X','link','new-B')],[Fact('new-X','link','new-C'),Fact('new-A','link','new-X')]])]
 source={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((R/'src').rglob('*.py'))}
 def tree(w):return Step(Fact(**w['conclusion']),w['rule'],tuple(tree(c) for c in w['children']))
 for name,goals,raw in cases:
  rules=replace(r,interval_coverage=frozenset({'link'})) if name=='time-and-polarity' else r
  records={'m'+str(i):fs for i,fs in enumerate(raw)};fs=[f for v in raw for f in v];db=sqlite3.connect(':memory:');db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)');db.execute('CREATE TABLE bodies(mid TEXT,text TEXT)')
  for m,v in records.items():db.execute('INSERT INTO docs VALUES(?,?)',(m,encode(v)));db.execute('INSERT INTO bodies VALUES(?,?)',(m,encode(v)))
  ref=dict(split='development',records=records,groups={m:m for m in records},positive=dict(routes=minimal_routes(fs,goals,rules),ids=set(records),complete=True),negative=dict(routes=frozenset(),ids=set(),complete=True))
  for method in ['association','recursive','spindle']:
   for K in [4,8,16,32,64]:
    rid=f'{name}-{method}-K{K}';conf=dict(method=method,K=K,seed=0,bridge='r3-all-facts-v2',source_hash=digest(source));identity=dict(task_id=name,run_id=rid,method=method,config_hash=digest(conf),protocol_hash=digest('additional-multifact-regression-1'),data_hash=digest({m:[asdict(f) for f in v] for m,v in records.items()}))
    report=execute(db,PublicInput(name,'new-A reaches new-B and new-C',('new-A','new-B','new-C')),goals,rules,MultiFactBridge(method),K,0,identity,ref,str(out/(rid+'.jsonl')),registry_path=out/'trusted-runner-registry'/(rid+'.json'));report['actual_configuration']=conf
    (out/(rid+'.json')).write_text(json.dumps(report,indent=2));events=[json.loads(x) for x in (out/(rid+'.jsonl')).read_text().splitlines()];trust=json.loads((out/'trusted-runner-registry'/(rid+'.json')).read_text());audit=audit_external(events,**report['checkpoints'],trusted_public_key=trust['public_key'],expected_identity=identity);assert audit['assembly_log_trusted'];counts['signatures']+=1
    g=ExposureGate(db,K);g.events=events
    for e in events:
     if e['kind']=='exposure':
      g.opened.add(e['mid']);g.contents.setdefault(e['mid'],[]).append(e)
      for line in e['content'].splitlines():
       f=Fact(**json.loads(line));g.facts[f.key]=f;g.sources.setdefault(f.key,set()).add(e['mid'])
     if e['kind']=='phase1_sealed':g.candidates=set(e['candidates'])
    assert len(g.opened)<=K and g.candidates<=g.opened and g.verify_log();counts['ledgers']+=1
    for wire,rc in zip(report['submitted_proofs'],report['receipts']):
     p=Proof(tuple(Fact(**x) for x in wire['goals']),tuple(Fact(**x) for x in wire['premises']),wire['source_for_fact'],tuple(tree(x) for x in wire['roots']),wire['rule_fingerprint']);assert any(p.wire() in e.get('proofs',[]) for e in events if e['kind']=='proof_submission');v=verify_submission(p,rc,g,goals,rules,records);assert v.supported and v.minimal_fact;counts['proofs']+=1
    assert report['phase1_stop']==report['phase2_stop']=='COMPLETED'
    rows.append(dict(run_id=rid,task=name,method=method,K=K,opened=report['opened'],phase1=report['phase1_stop'],phase2=report['phase2_stop'],SR=report['metrics']['positive'].get('SR_route_proof')));counts['runs']+=1
 (out/'source-fingerprints.json').write_text(json.dumps(source,indent=2));(out/'runs.json').write_text(json.dumps(rows,indent=2));(out/'independent-replay.json').write_text(json.dumps(counts,indent=2));print(json.dumps(counts))
if __name__=='__main__':main()

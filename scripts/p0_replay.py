"""Independent delivered-log/proof replay using separately pinned runner registry."""
from pathlib import Path
import sys,argparse,json,hashlib,sqlite3,types,ast
from dataclasses import replace,asdict
sys.path.insert(0,str(Path('src').resolve()))
from evidence_platform.protocol_r3.core import Fact,Rules,Proof,Step,digest
from evidence_platform.protocol_r3.access import ExposureGate
from evidence_platform.protocol_r3.witness import audit_external
from evidence_platform.protocol_r3.receipts import verify_submission
from evidence_platform.protocol_r3.evaluation import coverage
from evidence_platform.protocol_r3.provenance_metrics import source_metrics
from evidence_platform.protocol_r3.oracle import minimal_routes,minimal_record_supports

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--directory',required=True);ap.add_argument('--output');a=ap.parse_args();out=Path(a.directory);rows=json.loads((out/'runs.json').read_text());counts={'runs':0,'proofs':0,'signatures':0,'ledger':0,'not_formal':True}
 db=sqlite3.connect('file:'+str(Path('artifacts/reference-r3/development.sqlite').resolve())+'?mode=ro',uri=True)
 records={mid:[Fact(**json.loads(line)) for line in text.splitlines() if line.strip()] for mid,text in db.execute('SELECT mid,text FROM bodies')}
 module=ast.parse(Path('scripts/r3_development.py').read_text());fn=next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=='cases');ns={'Fact':Fact,'Rules':Rules,'replace':replace};exec(compile(ast.Module(body=[fn],type_ignores=[]),'replay-catalog','exec'),ns);catalog={c['task_id']:c for c in ns['cases']()}
 def tree(w,depth=0):
  if depth>128:raise ValueError('PROOF_DEPTH')
  return Step(Fact(**w['conclusion']),w['rule'],tuple(tree(x,depth+1) for x in w['children']))
 for row in rows:
  rid=row['run_id'];p=out/(rid+'.jsonl');b=p.read_bytes();report=json.loads((out/(rid+'.json')).read_text());events=[json.loads(x) for x in b.splitlines()]
  if hashlib.sha256(b).hexdigest()!=report['log_sha256']:raise ValueError('REPORT_LOG_HASH')
  registry=json.loads((out/'trusted-runner-registry'/(rid+'.json')).read_text())
  if report['identity']!=registry['identity']:raise ValueError('IDENTITY')
  assert digest(report['actual_configuration'])==registry['identity']['config_hash']
  audit=audit_external(events,**report['checkpoints'],trusted_public_key=registry['public_key'],expected_identity=registry['identity'])
  assert audit['assembly_log_trusted'];counts['signatures']+=1
  gate=ExposureGate(db,report['K']);gate.events=events
  for e in events:
   if e['kind']=='exposure':
    assert e['phase']=='acquisition';gate.opened.add(e['mid']);gate.contents.setdefault(e['mid'],[]).append(e)
    for line in e['content'].splitlines():
     f=Fact(**json.loads(line));gate.facts[f.key]=f;gate.sources.setdefault(f.key,set()).add(e['mid'])
   if e['kind']=='phase1_sealed':gate.candidates=set(e['candidates'])
  assert len(gate.opened)<=report['K'] and gate.candidates<=gate.opened;counts['ledger']+=1
  rw=report['rules'];rules=Rules(frozenset(rw['transitive']),tuple(map(tuple,rw['inverse'])),tuple(map(tuple,rw['conversions'])),rw['alias'],frozenset(rw['interval_coverage']),rw['version'])
  assert rules.fingerprint==report['rule_fingerprint']
  case=catalog[registry['identity']['task_id']];assert case['rules'].fingerprint==rules.fingerprint and [asdict(g) for g in case['goals']]==report['public_goals']
  assert [p for e in events if e['kind']=='proof_submission' for p in e['proofs']]==report['submitted_proofs']
  parsed_proofs=[]
  assert len(report['submitted_proofs'])==len(report['receipts'])
  for wire,rc in zip(report['submitted_proofs'],report['receipts']):
   assert any(wire in e.get('proofs',[]) for e in events if e['kind']=='proof_submission')
   proof=Proof(tuple(Fact(**g) for g in wire['goals']),tuple(Fact(**f) for f in wire['premises']),wire['source_for_fact'],tuple(tree(w) for w in wire['roots']),wire['rule_fingerprint'])
   v=verify_submission(proof,rc,gate,proof.goals,rules,records);assert v.supported and v.minimal_fact;counts['proofs']+=1;parsed_proofs.append(proof)
  core=[f for fs in case['records'] for f in fs];corekeys={f.key for f in core};core_records={m:fs for m,fs in records.items() if any(f.key in corekeys for f in fs)}
  for label,target in [('positive',case['goals']),('negative',[replace(case['goals'][0],polarity=-1)] if len(case['goals'])==1 else None)]:
   if target is None:continue
   ps=[p for p in parsed_proofs if p.goals==tuple(target)];routes=minimal_routes(core,target,rules)
   m=coverage(gate,ps,target,rules,routes,record_truth=records)
   for k,v in m.items():
    if k.startswith(('ER_','SR_')):assert report['metrics'][label][k]==v,(rid,k)
   supports=minimal_record_supports(core_records,target,rules);ids=set().union(*supports) if supports else set();facts=set().union(*routes) if routes else set()
   sc=source_metrics(gate,ps,target,rules,ids,facts,{mid:'fixture-origin:'+mid for mid in records},record_truth=records)
   for k,v in sc.items():
    if k.startswith('SC_'):assert report['source_metrics'][label][k]==v,(rid,k)
  counts['runs']+=1
 dest=Path(a.output) if a.output else out/'independent-replay.json'
 with dest.open('x') as f:json.dump(counts,f,indent=2)
 print(json.dumps(counts))
if __name__=='__main__':
 import resource,os
 resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3));resource.setrlimit(resource.RLIMIT_CPU,(600,600));os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
 main()

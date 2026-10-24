"""Public registered counterclaims, actual search/submission and independent replay."""
import sys,json,sqlite3,hashlib
from pathlib import Path
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import Fact,Rules,digest,Proof,Step
from evidence_platform.protocol_r3.access import ExposureGate,encode
from evidence_platform.protocol_r3.baselines import PublicInput,LexicalSearch
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.oracle import minimal_routes
from evidence_platform.protocol_r3.receipts import verify_submission
from evidence_platform.protocol_r3.refutation_scoring import coverage_alternatives,reference_for_alternatives
from evidence_platform.protocol_r3.evaluation import coverage
from evidence_platform.protocol_r3.witness import audit_external

def main():
 out=Path(sys.argv[1]);out.mkdir(exist_ok=False,parents=True);rows=[];counts={'runs':0,'proofs':0,'registries':0,'ledger':0,'signatures':0,'formal':False}
 for variant in ['all-conflict','one-refutation','no-refutation','missing-conjunct']:
  a=Fact('public-A','r','public-B',start=7,end=8);b=Fact('public-A','r','public-C',start=7,end=8);goals=[a,b];rules=Rules();facts=[a,b]
  if variant in ['all-conflict','one-refutation']:facts.append(replace(a,polarity=-1))
  if variant=='all-conflict':facts.append(replace(b,polarity=-1))
  if variant=='missing-conjunct':facts=[a]
  records={f'm{i}':[f] for i,f in enumerate(facts)};db=sqlite3.connect(':memory:');db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)');db.execute('CREATE TABLE bodies(mid TEXT,text TEXT)')
  for m,fs in records.items():db.execute('INSERT INTO docs VALUES(?,?)',(m,encode(fs)));db.execute('INSERT INTO bodies VALUES(?,?)',(m,encode(fs)))
  reg={'version':'public-refutations-1','target_hash':digest([asdict(g) for g in goals]),'rule_fingerprint':rules.fingerprint,'claims':[{'id':'registered-'+str(i),'scope':'point','goals':[asdict(replace(g,polarity=-1))]} for i,g in enumerate(goals)]};conf={'registry_hash':digest(reg),'K':8,'method':'bm25'};identity={'task_id':variant,'run_id':variant,'method':'public-bm25','config_hash':digest(conf),'data_hash':digest({m:[asdict(f) for f in fs] for m,fs in records.items()}),'protocol_hash':digest('public-registered-v1')}
  ref={'split':'development','records':records,'groups':{m:m for m in records},'positive':{'routes':minimal_routes(facts,goals,rules),'ids':set(records),'complete':True},'negative':{'complete':True}}
  report=execute(db,PublicInput(variant,'public-A reaches public-B and public-A reaches public-C',('public-A','public-B','public-C')),goals,rules,LexicalSearch(),8,0,identity,ref,str(out/(variant+'.jsonl')),registry_path=out/'trusted-runner-registry'/(variant+'.json'),public_refutations=reg,trusted_refutation_hash=digest(reg));report['actual_configuration']=conf
  (out/(variant+'.json')).write_text(json.dumps(report,indent=2));(out/(variant+'-input.json')).write_text(json.dumps({'goals':[asdict(g) for g in goals],'records':{m:[asdict(f) for f in fs] for m,fs in records.items()},'public_registry':reg},indent=2))
  # Independent delivered-log replay: does not invoke method or assembler.
  events=[json.loads(x) for x in (out/(variant+'.jsonl')).read_text().splitlines()];trust=json.loads((out/'trusted-runner-registry'/(variant+'.json')).read_text());audit=audit_external(events,**report['checkpoints'],trusted_public_key=trust['public_key'],expected_identity=identity);assert audit['assembly_log_trusted'];counts['signatures']+=1
  event=next(e for e in events if e['kind']=='public_refutations');assert event['registry_hash']==digest(reg)==event['registry_hash'];assert event['registry']==reg;counts['registries']+=1
  g=ExposureGate(db,8);g.events=events
  for ev in events:
   if ev['kind']=='exposure':
    g.opened.add(ev['mid']);g.contents.setdefault(ev['mid'],[]).append(ev)
    for line in ev['content'].splitlines():
     f=Fact(**json.loads(line));g.facts[f.key]=f;g.sources.setdefault(f.key,set()).add(ev['mid'])
   if ev['kind']=='phase1_sealed':g.candidates=set(ev['candidates'])
  assert g.candidates<=g.opened and len(g.opened)<=8;counts['ledger']+=1
  def tree(w):return Step(Fact(**w['conclusion']),w['rule'],tuple(tree(x) for x in w['children']))
  ps=[]
  for wire,receipt in zip(report['submitted_proofs'],report['receipts']):
   p=Proof(tuple(Fact(**x) for x in wire['goals']),tuple(Fact(**x) for x in wire['premises']),wire['source_for_fact'],tuple(tree(x) for x in wire['roots']),wire['rule_fingerprint']);assert p.wire() in [w for ev in events if ev['kind']=='proof_submission' for w in ev['proofs']];v=verify_submission(p,receipt,g,p.goals,rules,records);assert v.supported and v.minimal_fact;ps.append(p);counts['proofs']+=1
  targets=[[Fact(**f) for f in c['goals']] for c in reg['claims']];rneg=reference_for_alternatives(records,targets,rules,True);mneg=coverage_alternatives(g,[p for p in ps if p.goals!=tuple(goals)],targets,rules,rneg['routes'],record_truth=records)
  mpos=coverage(g,[p for p in ps if p.goals==tuple(goals)],goals,rules,ref['positive']['routes'],record_truth=records)
  for label,m in [('positive',mpos),('negative',mneg)]:
   for k,v in m.items():
    if k.startswith(('ER_','SR_')):assert report['metrics'][label][k]==v
  rows.append({'variant':variant,'state':report['observed_support_state'],'positive':mpos,'negative':mneg});counts['runs']+=1
 (out/'results.json').write_text(json.dumps(rows,indent=2));(out/'independent-replay.json').write_text(json.dumps(counts,indent=2));print(json.dumps(counts))
if __name__=='__main__':main()

"""Predeclared duplicate-only and late-alternative counterexamples; development.
Construction tests a signal's validity, not selecting heldout winners.
"""
from pathlib import Path
import sys,json,sqlite3
from dataclasses import asdict
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
import difficulty_development as d
from evidence_platform.protocol_r3.access import encode
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.pipeline import execute
out=ROOT/'artifacts/method-diagnosis-20261024/stop-counterexamples';out.mkdir(exist_ok=False);rows=[]
for scenario in ['duplicates-after-only-route','late-alternative-after-duplicates']:
 a='A'+scenario;b='B'+scenario;c='C'+scenario;f=Fact(a,'link',b,1,0,1,'development-counterexample');recs={f'{i:03}':[f] for i in range(20 if scenario.startswith('duplicates') else 5)}
 if scenario.startswith('late'):recs.update({'900':[Fact(a,'link',c,1,0,1,'development-counterexample')],'901':[Fact(c,'link',b,1,0,1,'development-counterexample')]})
 rules=Rules(frozenset({'link'}),version='diagnostic-counterexamples-1');ref=d.truth_reference(f,recs,rules);db=sqlite3.connect(':memory:');db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)');db.execute('CREATE TABLE bodies(mid TEXT,text TEXT)')
 for mid,fs in recs.items():db.execute('INSERT INTO docs VALUES(?,?)',(mid,encode(fs)));db.execute('INSERT INTO bodies VALUES(?,?)',(mid,encode(fs)))
 for i in range(10000-len(recs)):
  text=encode([Fact('BGx'+str(i),'link','BGy'+str(i),1,0,1,'development-counterexample')]);db.execute('INSERT INTO docs VALUES(?,?)',('bg'+str(i),text));db.execute('INSERT INTO bodies VALUES(?,?)',('bg'+str(i),text))
 for name in ['spindle','spindle_stop_v1']:
  rid=scenario+'-'+name;identity={'task_id':scenario,'run_id':rid,'method':name,'config_hash':digest({'name':name,'K':16,'patience':3}),'data_hash':digest({m:[asdict(f) for f in fs] for m,fs in recs.items()}),'protocol_hash':rules.fingerprint};r=execute(db,PublicInput(scenario,f'{a} reaches {b}',(a,b)),[f],rules,d.constructor(name),16,0,identity,ref,str(out/(rid+'.jsonl')),registry_path=out/'trusted-runner-registry'/(rid+'.json'));(out/(rid+'.json')).write_text(json.dumps(r,indent=2));rows.append({'scenario':scenario,'method':name,'opened':r['opened'],'SR':r['metrics']['positive']['SR_route_proof'],'stop':r['stop']})
assert next(r for r in rows if r['scenario'].startswith('late') and r['method']=='spindle_stop_v1')['SR']<1
(out/'RESULT.json').write_text(json.dumps({'scope':'DEVELOPMENT_CONTROLLED_COUNTEREXAMPLE_NOT_CONFIRMATORY','N':10000,'K':16,'rows':rows,'all_original_submissions_retained':True},indent=2));print(json.dumps(rows))

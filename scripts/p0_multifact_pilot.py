"""Native legacy adapters on existing development fixtures, never a formal comparison."""
import os,json,ast,sqlite3,hashlib,time
from pathlib import Path
from dataclasses import replace
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.oracle import minimal_routes,minimal_record_supports
from evidence_platform.protocol_r3.baselines import METHODS,PublicInput
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.legacy_bridge import MultiFactBridge as LegacyBridge
import resource
resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
METHODS={name:(lambda n=name:LegacyBridge(n)) for name in ('direct','association','recursive','spindle')}

def main():
 out=Path(os.environ['FOLLOWUP_OUTPUT_DIR'])
 if out.exists():raise ValueError('NO_OVERWRITE')
 out.mkdir(parents=True);dbpath=Path('artifacts/reference-r3/development.sqlite');datahash=hashlib.sha256(dbpath.read_bytes()).hexdigest();assert datahash=='bd88a624e318fefc6a09aa0775e2459f1688299b661eeb465018495399bd20df'
 db=sqlite3.connect('file:'+str(dbpath.resolve())+'?mode=ro',uri=True);records={mid:[Fact(**json.loads(line)) for line in text.splitlines() if line] for mid,text in db.execute('SELECT mid,text FROM bodies')}
 f=next(n for n in ast.parse(Path('scripts/r3_development.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='cases');ns={'Fact':Fact,'Rules':Rules,'replace':replace};exec(compile(ast.Module(body=[f],type_ignores=[]),'existing-cases','exec'),ns)
 cases=ns['cases']();sourcehash=digest({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('src/evidence_platform').rglob('*.py')});rows=[];start=time.monotonic()
 for name,ctor in METHODS.items():
  for c in cases:
   goals=c['goals'];neg=[replace(goals[0],polarity=-1)] if len(goals)==1 else None;core=[f for fs in c['records'] for f in fs];keys={f.key for f in core};recs={mid:fs for mid,fs in records.items() if any(f.key in keys for f in fs)}
   def ref(target):
    rs=minimal_routes(core,target,c['rules']) if target else frozenset();sup=minimal_record_supports(recs,target,c['rules']) if target else frozenset()
    return {'routes':rs,'ids':set().union(*sup) if sup else set(),'complete':True}
   reference={'split':'development','records':recs,'groups':{m:'fixture-origin:'+m for m in recs},'positive':ref(goals),'negative':ref(neg),'negative_goals':neg}
   for K in (4,8,16,32,64):
    rid=f'{name}-{c["task_id"]}-K{K}';config={'method':name,'parameters':{'native':{k:('r3-json-all-facts-v1' if callable(v) else v) for k,v in ctor().native.__dict__.items()},'bridge_name':name},'source_hash':sourcehash,'K':K,'seed':20261023}
    identity=dict(run_id=rid,task_id=c['task_id'],method=name,config_hash=digest(config),protocol_hash=hashlib.sha256(Path('evidence/protocols/016-r3.md').read_bytes()).hexdigest(),data_hash=datahash)
    public=PublicInput(c['task_id'],' and '.join(f'{g.subject} reaches {g.object}' for g in goals),tuple(dict.fromkeys(e for g in goals for e in (g.subject,g.object))))
    r=execute(db,public,goals,c['rules'],ctor(),K,20261023,identity,reference,str(out/(rid+'.jsonl')),registry_path=out/'trusted-runner-registry'/(rid+'.json'))
    assert r['opened']<=K
    if r['phase1_stop']=='COMPLETED':assert r['log_audit']['assembly_log_trusted']
    if c['case']=='multi_target':assert 'NEGATIVE_UNJUDGED' in r['observed_support_state']
    r['actual_configuration']=config;(out/(rid+'.json')).write_text(json.dumps(r,indent=2));rows.append({'run_id':rid,'method':name,'case':c['case'],'K':K,'state':r['observed_support_state'],'phase1_stop':r['phase1_stop'],'proofs':len(r['submitted_proofs'])})
 (out/'runs.json').write_text(json.dumps(rows,indent=2));summary={'status':'PASS_DEVELOPMENT_SELECTIVE' if all(r['phase1_stop']=='COMPLETED' for r in rows) else 'PARTIAL_DEVELOPMENT_MIXED','runs':len(rows),'cases':[c['case'] for c in cases],'purpose':'all paid facts parser; unchanged native policy; 20 existing development cases, not independent statistical families or formal ranking','elapsed_seconds':time.monotonic()-start,'formal':False};(out/'summary.json').write_text(json.dumps(summary,indent=2));print(summary)
if __name__=='__main__':main()

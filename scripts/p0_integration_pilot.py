"""Read old approved development fixture; run common pipeline, never heldout."""
import os,sys,json,sqlite3,hashlib,ast,time,resource
from pathlib import Path
from dataclasses import replace
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.oracle import minimal_routes,minimal_record_supports
from evidence_platform.protocol_r3.baselines import METHODS,PublicInput
from evidence_platform.protocol_r3.pipeline import execute

def main():
 out=Path(os.environ['P0_OUTPUT_DIR'])
 if out.exists():raise ValueError('NO_OVERWRITE')
 out.mkdir(parents=True);fixture=Path('artifacts/reference-r3/development.sqlite');data_hash=hashlib.sha256(fixture.read_bytes()).hexdigest()
 if data_hash!='bd88a624e318fefc6a09aa0775e2459f1688299b661eeb465018495399bd20df':raise ValueError('FIXTURE_HASH')
 module=ast.parse(Path('scripts/r3_development.py').read_text());fn=next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=='cases')
 ns={'Fact':Fact,'Rules':Rules,'replace':replace};exec(compile(ast.Module(body=[fn],type_ignores=[]),'historical-cases','exec'),ns)
 catalog=ns['cases']();sourcehash=digest({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('src/evidence_platform/protocol_r3').glob('*.py')})
 gold={r['task_id']:r for r in json.loads(Path('artifacts/reference-r3/development-truth.json').read_text())}
 allrows=[];t=time.monotonic()
 db=sqlite3.connect(f'file:{fixture.resolve()}?mode=ro',uri=True)
 # Evaluator-only corpus view, not passed to methods or Port.
 records={mid:[Fact(**json.loads(line)) for line in text.splitlines() if line.strip()] for mid,text in db.execute('SELECT mid,text FROM bodies')}
 for name,constructor in METHODS.items():
  for case in catalog:
   goals=case['goals'];negative=[replace(goals[0],polarity=-1)] if len(goals)==1 else None
   core=[f for row in case['records'] for f in row];corekeys={f.key for f in core};case_records={m:fs for m,fs in records.items() if any(f.key in corekeys for f in fs)}
   routes=frozenset(frozenset(x) for x in gold[case['task_id']]['reference_routes']);assert routes==minimal_routes(core,goals,case['rules'])
   nr=minimal_routes(core,negative,case['rules']) if negative else frozenset()
   def ref(rs):return {'routes':rs,'ids':set().union(*(set(s) for s in minimal_record_supports(case_records,goals if rs is routes else negative,case['rules']))) if rs else set(),'complete':True}
   reference={'split':'development','records':case_records,'groups':{m:'fixture-origin:'+m for m in case_records},'positive':ref(routes),'negative':ref(nr),'negative_goals':negative}
   for K in (4,8,16,32,64):
    rid=f'{name}-{case["task_id"]}-K{K}';identity={'run_id':rid,'task_id':case['task_id'],'method':name,'config_hash':digest({'method':name,'constructor_config':constructor().__dict__,'implementation':sourcehash,'K':K,'seed':20261023,'stage_seconds':120,'max_queries':200,'permission':'L_structured_development','assembler':'typed-rules-2-timefix'}),'data_hash':data_hash,'protocol_hash':hashlib.sha256(Path('evidence/protocols/016-r3.md').read_bytes()).hexdigest()}
    public=PublicInput(case['task_id'],' and '.join(f'{g.subject} reaches {g.object}' for g in goals),tuple(dict.fromkeys(e for g in goals for e in (g.subject,g.object))))
    row=execute(db,public,goals,case['rules'],constructor(),K,20261023,identity,reference,str(out/(rid+'.jsonl')),registry_path=out/'trusted-runner-registry'/(rid+'.json'))
    row['actual_configuration']={'method':name,'constructor_config':constructor().__dict__,'implementation':sourcehash,'K':K,'seed':20261023,'stage_seconds':120,'max_queries':200,'permission':'L_structured_development','assembler':'typed-rules-2-timefix'}
    assert digest(row['actual_configuration'])==identity['config_hash']
    assert row['log_audit']['assembly_log_trusted'] and row['opened']<=K
    assert all(v['supported'] and v['minimal_fact'] for v in row['verdicts'])
    (out/(rid+'.json')).write_text(json.dumps(row,indent=2));allrows.append({'run_id':rid,'method':name,'case':case['case'],'K':K,'opened':row['opened'],'ledger':row['log_audit'],'proofs':len(row['submitted_proofs'])})
 from evidence_platform.protocol_r3.provenance_metrics import negative_output_bounds
 fpr=[]
 for name in METHODS:
  for K in (4,8,16,32,64):
   cells=[json.loads((out/(r['run_id']+'.json')).read_text()) for r in allrows if r['method']==name and r['K']==K]
   fpr.append({'method':name,'K':K,'bounds':negative_output_bounds([{'task_id':r['identity']['task_id'],'truth_complete':r['reference_state']!='UNJUDGED_CONJUNCTIVE_NEGATION','reference_state':r['reference_state'],'positive_claim_observed':r['positive_claim_observed'],'output_complete_trusted':r['output_complete_trusted']} for r in cells])})
 (out/'negative-output-bounds.json').write_text(json.dumps(fpr,indent=2))
 (out/'runs.json').write_text(json.dumps(allrows,indent=2))
 assert hashlib.sha256(fixture.read_bytes()).hexdigest()==data_hash
 summary={'scope':'DEVELOPMENT_ONLY_INTEGRATION_NOT_RANKING','runs':len(allrows),'methods':list(METHODS),'cases':len(catalog),'K':[4,8,16,32,64],'fixture_records':len(records),'failures':0,'elapsed_seconds':time.monotonic()-t,'rss_high_water_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'data_hash':data_hash,'formal_admission':False,'external_model_calls':0,'source_group_semantics':'synthetic fixture labels, no claim of real-world independence','model_reproduction':False,'OS_cache':'not flushed','preprocessing':'reused immutable fixture; prior cost separate'}
 (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
if __name__=='__main__':main()

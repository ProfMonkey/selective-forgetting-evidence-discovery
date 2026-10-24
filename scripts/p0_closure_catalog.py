"""Audit actual EXISTING development tasks. No formal data generation."""
import os,sys,json,sqlite3,ast,hashlib,time,random
from pathlib import Path
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.oracle import minimal_routes,minimal_record_supports
from evidence_platform.protocol_r3.statistics_diagnostics import intervals,signed_null_p

def main():
 out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);start=time.monotonic();dbpath=R/'artifacts/reference-r3/development.sqlite';datahash=hashlib.sha256(dbpath.read_bytes()).hexdigest();db=sqlite3.connect('file:'+str(dbpath)+'?mode=ro',uri=True)
 records={m:[Fact(**json.loads(x)) for x in text.splitlines() if x] for m,text in db.execute('SELECT mid,text FROM bodies')};texts=dict(db.execute('SELECT mid,text FROM bodies'))
 node=next(n for n in ast.parse((R/'scripts/r3_development.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='cases');templatehash=digest(ast.dump(node));ns={'Fact':Fact,'Rules':Rules,'replace':replace};exec(compile(ast.Module(body=[node],type_ignores=[]),'known-dev-cases','exec'),ns);catalog=[]
 for c in ns['cases']():
  core=[f for fs in c['records'] for f in fs];keys={f.key for f in core};entities={e for f in core for e in (f.subject,f.object)};selected={m:fs for m,fs in records.items() if any(f.key in keys for f in fs)}
  leaked=[m for m,fs in records.items() if m not in selected and any(e in entities for f in fs for e in (f.subject,f.object))];complete=not leaked
  targets=c['goals'];routes=minimal_routes(core,targets,c['rules']);supports=minimal_record_supports(selected,targets,c['rules']);truth={'routes':[sorted(x) for x in routes],'record_minimal_supports':[sorted(x) for x in supports],'completeness':'COMPLETE_FINITE_COMPONENT' if complete else 'INCOMPLETE_PARTITION','partition_counterexamples':leaked,'finite_no_new_entities':True,'rule_fingerprint':c['rules'].fingerprint}
  row={'task_id':c['task_id'],'family_id':'development-generator-'+templatehash[:20],'template_id':templatehash,'family_justification':'all are deterministic variations of one cases() generator; no independently sampled template population is documented','core_id':digest(sorted(keys)),'fact_keys':sorted(keys),'facts':[asdict(f) for f in core],'source_event_ids':['fixture-event:'+m for m in selected],'source_groups':{m:'fixture-origin:'+m for m in selected},'source_records':{m:{'sha256':hashlib.sha256(texts[m].encode()).hexdigest(),'text':texts[m]} for m in selected},'depends_on':[],'stratum':'existing-structured-development','difficulty_labels':[c['case']],'goals':[asdict(f) for f in targets],'rules':{'transitive':sorted(c['rules'].transitive),'version':c['rules'].version},'truth':truth,'truth_complete':complete,'truth_version':'read-only-oracle-component-1','corpus_id':datahash,'data_hash':datahash,'generator_version':templatehash,'split':'development','formal_eligible':False,'data_source':'existing project-generated synthetic fixture, no third-party dataset downloaded','license_status':'project synthetic fixture; repository ownership retained; not a public dataset licensing claim'};catalog.append(row)
 (out/'catalog.json').write_text(json.dumps(catalog,indent=2));(out/'dependencies.json').write_text(json.dumps({'family_groups':{'development-generator-'+templatehash[:20]:[r['task_id'] for r in catalog]},'shared_source_groups':{},'unknown_dependencies':'no external sampling frame, template-level dependence conservatively retained','formal_split':None},indent=2))
 # Fixed BEFORE generating any Monte Carlo data. Does not inspect method effects.
 design={'version':'actual-development-design-diagnostic-1','catalog_hash':digest(catalog),'families':1,'tasks':len(catalog),'stratum_weights':{'existing-structured-development':1},'outer':200,'bootstrap_B':999,'seed':2026102319,'effects':[0,.15],'DGP':'U_g~Uniform[-.35,.35], epsilon_i~Uniform[-.1,.1], d=effect+U_g+epsilon_i; independent hypothetical family draw, not estimated from retained outcomes','ICC':.35**2/(.35**2+.1**2),'target':'hypothetical future-family task-weighted mean; actual finite catalog description separately','cross_family_dependence':'only one documented family, no evidence for wider independent sampling','missing':'none in primary hypothetical diagnostic; incomplete rows excluded from confirmatory point, never treated as negative','formal_scheme_changed':False}
 (out/'calibration-design.json').write_text(json.dumps(design,indent=2));rng=random.Random(design['seed']);raw=[]
 for effect in design['effects']:
  for rep in range(design['outer']):
   u=rng.uniform(-.35,.35);rows=[{'task':str(i),'family':'g','stratum':'existing-structured-development','difference':effect+u+rng.uniform(-.1,.1)} for i in range(design['tasks'])];v=intervals(rows,999,rep+design['seed']);p=signed_null_p(rows,1999,rep+design['seed']);raw.append({'effect':effect,'rep':rep,'mean':v['estimate'],'intervals':v,'p':p})
 (out/'calibration-raw.json').write_text(json.dumps(raw,indent=2));summary=[]
 for effect in design['effects']:
  rs=[r for r in raw if r['effect']==effect];entry={'effect':effect,'outer':len(rs),'sign_rejection_rate':sum(r['p']['p']<.05 for r in rs)/len(rs),'intervals':{}}
  for m in ['percentile_current','basic_candidate','CR1_t_welch_candidate','bounded_Hoeffding_candidate']:
   valid=[r for r in rs if r['intervals'][m] is not None];entry['intervals'][m]={'applicable_reps':len(valid),'coverage':sum(r['intervals'][m][0]<=effect<=r['intervals'][m][1] for r in valid)/len(valid) if valid else None,'mean_width':sum(r['intervals'][m][1]-r['intervals'][m][0] for r in valid)/len(valid) if valid else None}
  summary.append(entry)
 report={'status':'PARTIAL_ACTUAL_DEVELOPMENT_CATALOG_FORMAL_BLOCKED','actual_development_tasks':len(catalog),'documented_conservative_family_components':1,'independently_sampled_family_count':None,'formal_tasks':0,'complete_reference_tasks':sum(r['truth_complete'] for r in catalog),'split_60_20_20_feasible_on_this_catalog':False,'reason':'one shared generator component cannot be split; no independent natural annotation or new-family sampling frame','calibration':summary,'seconds':time.monotonic()-start,'formal':False}
 (out/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()

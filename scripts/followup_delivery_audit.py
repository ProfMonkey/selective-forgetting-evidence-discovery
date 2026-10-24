"""Read-only local handoff audit. No experiments, network, or readiness mutation."""
import argparse,ast,hashlib,json,re,subprocess,time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def load(path):return json.loads((ROOT/path).read_text())
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args()
 out=Path(args.output);out.mkdir(parents=True,exist_ok=False)
 checks=[]
 def check(name,ok,detail):
  checks.append({'check':name,'status':'PASS' if ok else 'FAIL','detail':detail})
 start=time.monotonic()
 C='configs/p0-p1-followup-20261023/'
 hashes=load(C+'SOURCE_FINGERPRINTS.json')['files']
 bad=[p for p,h in hashes.items() if not (ROOT/p).is_file() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
 check('source_fingerprints',not bad,{'checked':len(hashes),'mismatches':bad})
 old=load('evidence/followup-20261023/UNCHANGED_PROTOCOL_AND_STATISTICS.json')
 bad=[r['file'] for r in old if hashlib.sha256((ROOT/r['file']).read_bytes()).hexdigest()!=r['sha256']]
 check('original_protocol_and_official_statistics_unchanged',not bad,{'checked':len(old),'mismatches':bad})
 hashes=load('evidence/followup-20261023/EXECUTION_HASHES.json')
 bad=[p for p,h in hashes.items() if not (ROOT/p).is_file() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
 check('preserved_execution_hashes',not bad,{'checked':len(hashes),'mismatches':bad})
 mapping=load(C+'RULE_CODE_TEST_MAPPING.json');nodes={}
 for path in {r.split('::')[0] for m in mapping for r in m['tests']}:
  tree=ast.parse((ROOT/path).read_text())
  nodes[path]={c.name+'::'+f.name for c in tree.body if isinstance(c,ast.ClassDef) for f in c.body if isinstance(f,ast.FunctionDef)}
 errors=[];count=0
 for m in mapping:
  log=(ROOT/m['actual_evidence']).read_text()
  for ref in m['tests']:
   path,cls,method=ref.split('::');count+=1
   if cls+'::'+method not in nodes[path] or not re.search(r'^'+re.escape(method)+r' .* \.\.\. ok$',log,re.M):errors.append(ref)
  if m['overall_rule_status']!='PARTIAL':errors.append(m['rule_id']+':unearned overall PASS')
 check('rule_tests_exist_and_pass_in_saved_log',not errors,{'mapped_tests':count,'errors':errors})
 unit=(ROOT/'artifacts/p0-p1-followup-20261023/targeted-delivery.txt').read_text()
 suite=load('artifacts/p0-p1-followup-20261023/full-suite-delivery/result.json')
 replay=load('artifacts/p0-p1-followup-20261023/selective-pipeline-delivery/independent-replay.json')
 check('documented_development_counts',bool('Ran 119 tests' in unit and suite['collected']==281 and suite['failed']==0 and replay=={'runs':30,'proofs':40,'signatures':30,'ledger':30,'not_formal':True}),{'specialized':119,'full_suite':suite,'replay':replay})
 gates=load(C+'REMAINING_READINESS_GATES.json');missing=[]
 for g in gates:
  if not g.get('evidence'):missing.append(g['gate_id'])
  for path in g.get('evidence',[]):
   if not (ROOT/path).is_file():missing.append(path)
 check('all_gate_evidence_paths_resolve',not missing,{'gates':len(gates),'missing':missing})
 methods=load(C+'METHOD_INTEGRATION_MATRIX.json')
 check('no_false_formal_method_admission',all(m['formal_admitted'] is False for m in methods),{'methods':len(methods),'formal_admitted':sum(m['formal_admitted'] for m in methods)})
 tree=load('configs/formal-preparation/DATA_SPLIT_MANIFEST.json')
 def find_empty(x):
  if isinstance(x,dict):return all(not v for k,v in x.items() if k=='task_ids') and all(find_empty(v) for v in x.values())
  if isinstance(x,list):return all(find_empty(v) for v in x)
  return True
 check('formal_task_ids_remain_empty',find_empty(tree),'candidate metadata only; not a generated or frozen split')
 report={'status':'PASS_DELIVERY_EVIDENCE' if all(c['status']=='PASS' for c in checks) else 'FAIL_DELIVERY_EVIDENCE','checks':checks,'seconds':time.monotonic()-start,'examined_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'scope':'document/evidence binding only, not semantic completeness, statistical calibration or formal admission','formal':False}
 (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print(json.dumps(report,ensure_ascii=False,indent=2))
 if report['status'].startswith('FAIL'):raise SystemExit(1)
if __name__=='__main__':main()

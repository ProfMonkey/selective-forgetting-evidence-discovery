"""Independent all-corpus connected-component truth check, including interference."""
from pathlib import Path
import sys,json,sqlite3,collections,time
from dataclasses import replace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from current_benchmark import RULES
from evidence_platform.protocol_r3.core import Fact,assemble
A=R/'artifacts/continuation-20261025';B=R/'artifacts/closure-20261024/new-benchmark-v2';tasks=json.loads((B/'TASKS.json').read_text());truth=json.loads((B/'TRUTH.json').read_text());manifest=json.loads((B/'MANIFEST.json').read_text());corpora={};checks=0;largest=0;fail=[];start=time.monotonic()
for name,c in manifest['corpora'].items():
 db=sqlite3.connect('file:'+str((R/c['path']).resolve())+'?mode=ro',uri=True);edges=collections.defaultdict(set);fs={};sources={};byentity=collections.defaultdict(set)
 for mid,text in db.execute('SELECT mid,text FROM bodies'):
  for line in text.splitlines():
   f=Fact(**json.loads(line));fs[f.key]=f;sources[f.key]=mid;edges[f.subject].add(f.object);edges[f.object].add(f.subject);byentity[f.subject].add(f.key);byentity[f.object].add(f.key)
 corpora[name]=(edges,fs,sources,byentity);db.close()
for t in tasks:
 if not t['complete']:continue
 edges,fs,sources,byentity=corpora[t['corpus']];seen=set();front=list(t['endpoints'])
 while front:
  e=front.pop()
  if e in seen:continue
  seen.add(e);front.extend(edges[e]-seen)
 keys=set().union(*(byentity[e] for e in seen));largest=max(largest,len(keys));goal=Fact(**t['goal'])
 for polarity,g in [('positive',goal),('negative',replace(goal,polarity=-1))]:
  proofs,operations=assemble([g],[fs[k] for k in keys],sources,RULES);actual={frozenset(f.key for f in p.premises) for p in proofs};expected={frozenset(f) for f in truth[t['task_id']][polarity]['routes']}
  if actual!=expected:fail.append({'task':t['task_id'],'polarity':polarity,'extra':len(actual-expected),'missing':len(expected-actual)})
  checks+=1
out={'checks':checks,'largest_component_facts':largest,'all_actual_corpus_distractors_included':True,'independent_antichain_matches_frozen_scalar_gold':not fail,'failures':fail,'seconds':time.monotonic()-start,'method_results_not_used':True};(A/'FULL_CORPUS_TRUTH_AUDIT.json').write_text(json.dumps(out,indent=2));print(out,flush=True);assert not fail

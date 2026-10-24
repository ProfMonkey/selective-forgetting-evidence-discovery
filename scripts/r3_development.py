"""20 structured DEVELOPMENT tasks on 10k records; no heldout or model calls."""
from pathlib import Path
from dataclasses import asdict,replace
from collections import deque
import sqlite3,json,time,hashlib,resource,unittest,sys,os,runpy
from evidence_platform.protocol_r3.core import Fact,Rules,assemble,digest
from evidence_platform.protocol_r3.access import ExposureGate,encode,BodyLimit
from evidence_platform.protocol_r3.evaluation import coverage,verify_proof,support_state,adjust
from evidence_platform.protocol_r3.oracle import minimal_routes,minimal_record_supports

OUT=Path(os.environ.get('R3_OUTPUT_DIR','artifacts/r3-development'));OUT.mkdir(parents=True,exist_ok=True)

def cases():
 result=[]
 names=['direct','two_hop','long_chain','two_routes','shared_routes','multi_target','alias','non_support_navigation','missing','reverse','wrong_type','time_mismatch','same_name','false_meeting','refute_only','conflict','public_entity','delayed_chain','duplicate','multi_fact']
 for i,name in enumerate(names):
  A,X,B,Y,P,D=[f't{i:02d}{c}' for c in ['A','X','B','Y','P','D']];r=f'rel{i:02d}'
  f=lambda s,o,**kw:Fact(s,r,o,**kw)
  q=f(A,B);goals=[q];rules=Rules(frozenset({r}));records=[[f(A,X)],[f(X,B)]]
  expected=1
  if name=='direct':records=[[q]]
  if name=='long_chain':
   nodes=[A]+[f't{i:02d}H{j}' for j in range(7)]+[B];records=[[f(a,b)] for a,b in zip(nodes,nodes[1:])]
  if name=='two_routes':records += [[f(A,Y)],[f(Y,B)]];expected=2
  if name=='shared_routes':records=[[f(A,X)],[f(X,Y)],[f(Y,B)],[f(X,P)],[f(P,B)]];expected=2
  if name=='multi_target':goals.append(f(A,D));records.append([f(X,D)])
  if name=='alias':records=[[Fact(A,'alias',P)],[f(P,X)],[f(X,B)]]
  if name=='non_support_navigation':records.insert(0,[Fact(A,'navigate',P)])
  if name=='missing':records=[[f(A,X)]];expected=0
  if name=='reverse':records=[[f(B,X)],[f(X,A)]];expected=0
  if name=='wrong_type':records=[[Fact(A,'employment',X)],[Fact(X,'project',B)]];expected=0
  if name=='time_mismatch':records=[[f(A,X,end=50)],[f(X,B,start=50)]];expected=0
  if name=='same_name':records=[[f(A+'other_entity',X)],[f(X,B)]];expected=0
  if name=='false_meeting':records=[[f(A,X)],[f(B,X)]];expected=0
  if name=='refute_only':records=[[replace(q,polarity=-1)]];expected=0
  if name=='conflict':records.append([replace(q,polarity=-1)])
  if name=='public_entity':records += [[Fact(X,'irrelevant',f't{i:02d}Distractor{j}')] for j in range(4)]
  if name=='delayed_chain':
   nodes=[A]+[f't{i:02d}Late{j}' for j in range(9)]+[B];records=[[f(a,b)] for a,b in zip(nodes,nodes[1:])]
  if name=='duplicate':records.insert(0,[f(A,X)])
  if name=='multi_fact':records=[[f(A,X),Fact(P,'irrelevant',D)],[f(X,B)]]
  result.append({'task_id':f'dev-{i:02d}','case':name,'goals':goals,'rules':rules,'records':records,'expected_positive_routes':expected})
 return result


def acquire(public_goals,gate):
 """Interface-only recursive fixture client, not an admitted research baseline."""
 todo=deque((e,0) for g in public_goals for e in (g.subject,g.object));queried=set();seen_entities=set(e for e,_ in todo)
 while todo and len(gate.opened)<gate.budget:
  query,offset=todo.popleft()
  if (query,offset) in queried:continue
  queried.add((query,offset));hits=gate.search(query,20,offset)
  for hit in hits:
   mid=hit['memory_id']
   if mid in gate.opened:continue
   if len(gate.opened)>=gate.budget:break
   text=gate.open(mid)
   for line in text.splitlines():
    try:f=Fact(**json.loads(line))
    except (ValueError,TypeError):continue
    for entity in (f.subject,f.object):
     if entity not in seen_entities:seen_entities.add(entity);todo.append((entity,0))
  if len(hits)==20 and offset+20<=1000:todo.append((query,offset+20))
 gate.seal(sorted(gate.opened))
 return 'BODY_LIMIT' if len(gate.opened)==gate.budget else 'FRONTIER_EXHAUSTED'


def run():
 start=time.monotonic();suite=unittest.defaultTestLoader.discover('tests/r3');capture=(OUT/'unit-tests.txt').open('w')
 result=unittest.TextTestRunner(stream=capture,verbosity=2).run(suite);capture.close()
 if not result.wasSuccessful():raise RuntimeError('DEVELOPMENT_UNIT_FAILURE')
 legacy=runpy.run_path('tests/test_evaluation_contract.py');legacy_passed=[]
 for name in sorted(legacy):
  if name.startswith('test_') and callable(legacy[name]):legacy[name]();legacy_passed.append(name)
 dbpath=OUT/'development.sqlite'
 if dbpath.exists():raise RuntimeError('REFUSE_OVERWRITE_DEVELOPMENT_DB')
 db=sqlite3.connect(dbpath);db.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)');db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)')
 all_cases=cases();all_records={};core_entities=set();gold={};pre=time.monotonic()
 for c in all_cases:
  subset={}
  for j,fs in enumerate(c['records']):
   mid=digest({'event':f"{c['task_id']}-{j}",'body':encode(fs)})[:24]
   subset[mid]=fs;all_records[mid]=fs
   for f in fs:core_entities.update([f.subject,f.object])
  c['source_records']=subset
 for j in range(10000-len(all_records)):
  fs=[Fact(f'bg{j}Left','background',f'bg{j}Right')]
  assert not {fs[0].subject,fs[0].object}&core_entities
  all_records[digest({'background':j})[:24]]=fs
 assert len(all_records)==10000
 dataset_hash=hashlib.sha256()
 with (OUT/'development-records.jsonl').open('w') as data:
  for mid,fs in sorted(all_records.items()):
   text=encode(fs);data.write(json.dumps({'mid':mid,'text':text})+'\n');dataset_hash.update((mid+text).encode())
   db.execute('INSERT INTO bodies VALUES(?,?)',(mid,text));db.execute('INSERT INTO docs VALUES(?,?)',(mid,text))
 db.commit();pre_elapsed=time.monotonic()-pre
 truth_start=time.monotonic()
 for c in all_cases:
  fs=[f for values in c['source_records'].values() for f in values]
  ref=minimal_routes(fs,c['goals'],c['rules'])
  assert len(ref)==c['expected_positive_routes'],(c['case'],len(ref))
  refs_neg=minimal_routes(fs,[replace(g,polarity=-1) for g in c['goals']],c['rules']) if len(c['goals'])==1 else frozenset()
  # Independent full-visibility assembler must exactly agree with exhaustive oracle.
  byfact={f.key:mid for mid,values in c['source_records'].items() for f in values}
  ps,_=assemble(c['goals'],fs,byfact,c['rules'],deadline=time.monotonic()+120)
  assert {frozenset(f.key for f in p.premises) for p in ps}==set(ref),c['case']
  gold[c['task_id']]={'routes':ref,'negative_routes':refs_neg,'id_supports':minimal_record_supports(c['source_records'],c['goals'],c['rules'])}
 truth_elapsed=time.monotonic()-truth_start
 runs=[]
 for c in all_cases:
  for K in (4,8,16,32,64):
   since=time.monotonic();events=OUT/f"{c['task_id']}-K{K}.jsonl";gate=ExposureGate(db,K,events)
   stop=acquire(c['goals'],gate);phase1=time.monotonic()-since;stage2=time.monotonic()
   proofs,ops=assemble(c['goals'],gate.candidate_facts(),gate.source_map(),c['rules'],deadline=gate.deadline)
   negative_goals=[replace(g,polarity=-1) for g in c['goals']]
   negative_proofs,negative_ops=assemble(negative_goals,gate.candidate_facts(),gate.source_map(),c['rules'],deadline=gate.deadline)
   gate.submit(proofs+negative_proofs)
   for p in proofs+negative_proofs:
    v=verify_proof(p,gate,c['rules'],c['source_records']);assert v.supported and v.minimal_fact,(c['case'],v)
   m=coverage(gate,proofs,c['goals'],c['rules'],gold[c['task_id']]['routes'],record_truth=c['source_records'])
   negative_reference=minimal_routes([f for values in c['source_records'].values() for f in values],negative_goals,c['rules'])
   negative_metrics=coverage(gate,negative_proofs,negative_goals,c['rules'],negative_reference,record_truth=c['source_records'])
   id_supports=gold[c['task_id']]['id_supports'];reference_ids=set().union(*id_supports) if id_supports else set()
   m['ER_id_open']=len(reference_ids&gate.opened)/len(reference_ids) if reference_ids else None
   m['SR_id_pool']=sum(S<=gate.candidates for S in id_supports)/len(id_supports) if id_supports else None
   assert gate.verify_log();assert len(gate.opened)<=K
   row={'task_id':c['task_id'],'case':c['case'],'K':K,'scope':'development_only','method':'interface_recursive_client_not_formal_baseline','phase1_stop':stop,'phase2_stop':'ASSEMBLY_COMPLETE','opened_unique':len(gate.opened),'retrieval_calls':gate.calls,'analysis_candidate_derivations':ops+negative_ops,'reference_routes':len(gold[c['task_id']]['routes']),'reference_state':support_state(bool(gold[c['task_id']]['routes']),bool(gold[c['task_id']]['negative_routes'])),'phase1_seconds':phase1,'phase2_seconds':time.monotonic()-stage2,'metrics':m,'negative_metrics':negative_metrics,'ledger_terminal_hash':gate.events[-1]['hash'],'events':len(gate.events)}
   row['adjusted']=adjust(m['SR_route_open'],m['SR_route_proof'],truth_applicable=bool(gold[c['task_id']]['routes']))
   runs.append(row)
   assert time.monotonic()-start<600,'BATCH_WALL_LIMIT'
 (OUT/'metrics.json').write_text(json.dumps(runs,indent=2,ensure_ascii=False))
 serial=[]
 for c in all_cases:
  ref=gold[c['task_id']]
  serial.append({'task_id':c['task_id'],'case':c['case'],'goals':[asdict(x) for x in c['goals']],'rule_fingerprint':c['rules'].fingerprint,'reference_routes':[sorted(F) for F in ref['routes']],'reference_support_ids':[sorted(S) for S in ref['id_supports']],'complete_scope':'structured development component under declared rules','background_partition_certificate':'all background entities disjoint from all task entities; rules do not create entities; no background aliases'})
 (OUT/'development-truth.json').write_text(json.dumps(serial,indent=2))
 report={'purpose':'development_interface_acceptance_not_formal_experiment','source_commit':'ba04e5cb3660da968fb8a667be2431a1ba9496d7','unit_tests_run':result.testsRun,'legacy_test_functions_passed':legacy_passed,'unit_failures':len(result.failures),'unit_errors':len(result.errors),'development_tasks':len(all_cases),'records':len(all_records),'budgets':[4,8,16,32,64],'task_budget_runs':len(runs),'all_submitted_proofs_independently_checked':True,'all_full_visibility_reference_routes_cross_checked':True,'index_and_generation_seconds':pre_elapsed,'truth_enumeration_and_cross_check_seconds':truth_elapsed,'elapsed_seconds':time.monotonic()-start,'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'database_bytes':dbpath.stat().st_size,'external_model_calls':0,'gpu_used':False,'heldout_access':False,'isolation':'cooperative_structured_client_not_hostile_sandbox','formal_protocol_acceptance':False,'remaining':['natural_language_extraction_and_alias_equivalence_adjudication','free_text_time_extraction_and_ambiguous_date_adjudication','arbitrary_semantic_summary_entailment_and_hostile_certificate_validation','S_tier_native_system_integration','real_OS_OOM_and_multi_process_fault_campaign','statistical_interval_coverage_simulation_and_final_numeric_configuration','all_competitive_method_admissions_and_formal_sample_split']}
 (OUT/'report.json').write_text(json.dumps(report,indent=2));db.close();print(json.dumps(report,indent=2))

if __name__=='__main__':run()

"""Actual NetworkX Yen on legally acquired graph. Development reference only.
BFS navigation + Yen route enumeration is an explicit adapter, not native QA.
"""
import sys,json,sqlite3,hashlib,inspect,time,itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),'/workspace/scratch/771c2e18286c/method-diagnosis-deps']
import networkx as nx
from evidence_platform.protocol_r3.access import ExposureGate
from evidence_platform.protocol_r3.baselines import ObservedGraphSearch,PublicInput,Port
from evidence_platform.protocol_r3.core import Fact,Rules,assemble,digest
from evidence_platform.protocol_r3.receipts import bind_receipts,verify_submission
from evidence_platform.protocol_r3.evaluation import coverage
from evidence_platform.protocol_r3.witness import RunnerWitness,audit_external
from evidence_platform.protocol_r3.oracle import minimal_routes
out=ROOT/'artifacts/method-diagnosis-20261024/yen-pilot-v3';out.mkdir(exist_ok=False)
b=ROOT/'artifacts/scoped-formal-20261023/graph-frame-v1';tasks=json.loads((b/'TASKS.json').read_text());truth=json.loads((b/'EVALUATOR_TRUTH.json').read_text());db=sqlite3.connect('file:'+str(b/'development.sqlite')+'?mode=ro',uri=True);rules=Rules(frozenset({'link'}),version='scoped-explicit-link-transitive-point-1');runs=[]
for task in [t for t in tasks if t['split']=='development' and t['routes_positive']>1][:3]:
 tid=task['task_id'];goal=Fact(**task['public']['goals'][0]);recs={m:[Fact(**f) for f in fs] for m,fs in truth[tid]['records'].items()};identity={'task_id':tid,'run_id':'yen-'+tid,'method':'paid-BFS-plus-Yen1971','config_hash':digest({'K':16,'nx':nx.__version__}),'protocol_hash':rules.fingerprint,'data_hash':hashlib.sha256((b/'development.sqlite').read_bytes()).hexdigest()};gate=ExposureGate(db,16,str(out/(tid+'.jsonl')));w=RunnerWitness(identity);beg=time.monotonic();search=ObservedGraphSearch('bfs').run(PublicInput(tid,task['public']['query'],tuple(task['public']['endpoints'])),Port(gate),16)
 gate.seal(search['candidates']);seal=w.capture(gate,'acquisition');graph=nx.DiGraph();edgefacts={}
 for f in gate.candidate_facts():
  if f.polarity==1 and f.relation=='link' and f.context==goal.context and f.start<=goal.start and f.end>=goal.end:graph.add_edge(f.subject,f.object);edgefacts[f.subject,f.object]=f
 paths=list(itertools.islice(nx.shortest_simple_paths(graph,goal.subject,goal.object),1001));assert len(paths)<=1000
 proofs=[]
 for path in paths:
  fs=[edgefacts[a,b] for a,b in zip(path,path[1:])];ps,_=assemble([goal],fs,gate.source_map(),rules);proofs.extend(ps)
 gate.event('published_algorithm_paths',algorithm='Yen1971_NetworkX3.5',paths=paths,permission='PAID_C_ONLY');receipts=[bind_receipts(p,gate) for p in proofs];gate.submit(proofs);terminal=w.capture(gate,'terminal');vs=[verify_submission(p,rc,gate,[goal],rules,recs) for p,rc in zip(proofs,receipts)];assert all(v.supported and v.minimal_fact for v in vs);audit=audit_external(gate.events,seal=seal,terminal=terminal,trusted_public_key=w.public_key,expected_identity=identity);assert audit['assembly_log_trusted'];reference=minimal_routes([f for v in recs.values() for f in v],[goal],rules);score=coverage(gate,proofs,[goal],rules,reference,record_truth=recs);assert score['SR_route_proof']==1
 row={'identity':identity,'N':10000,'K':16,'opened':len(gate.opened),'queries':gate.calls,'paths':paths,'actual_submitted_proofs':[p.wire() for p in proofs],'receipts':receipts,'verdicts':[v.__dict__ for v in vs],'metrics':score,'elapsed_seconds':time.monotonic()-beg,'formal_admission':False,'native_stage':'NetworkX actual Yen function','adapted_stage':'BFS paid evidence acquisition; source/target graph from C; proof serialization','full_paper_QA_reproduction':False,'checkpoints':{'seal':seal,'terminal':terminal},'public_key':w.public_key}
 (out/(tid+'.json')).write_text(json.dumps(row,indent=2));runs.append(row)
meta={'networkx_version':nx.__version__,'source_file':inspect.getfile(nx.shortest_simple_paths.__wrapped__),'source_sha256':hashlib.sha256(Path(inspect.getfile(nx.shortest_simple_paths.__wrapped__)).read_bytes()).hexdigest(),'license':'BSD-3-Clause; https://github.com/networkx/networkx/blob/networkx-3.5/LICENSE.txt','paper':'Yen1971 DOI10.1287/mnsc.17.11.712','runs':len(runs),'proofs':sum(len(r['actual_submitted_proofs']) for r in runs),'status':'EXECUTED_DEVELOPMENT_REFERENCE_NOT_STRONG_BASELINE_ADMISSION'}
(out/'RESULT.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta))

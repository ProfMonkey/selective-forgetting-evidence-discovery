"""Real Yen path algorithm on paid C, explicitly limited-domain system reference."""
from pathlib import Path
import sys,json,sqlite3,itertools,time,hashlib,hmac,secrets,resource,subprocess
from dataclasses import asdict,replace
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts'),'/workspace/scratch/771c2e18286c/method-diagnosis-deps']
import networkx as nx
import difficulty_development as d
from evidence_platform.protocol_r3.access import ExposureGate
from evidence_platform.protocol_r3.baselines import PublicInput,Port,ObservedGraphSearch
from evidence_platform.protocol_r3.core import Fact,Rules,assemble,digest
from evidence_platform.protocol_r3.receipts import bind_receipts,verify_submission
from evidence_platform.protocol_r3.evaluation import coverage,support_state
from evidence_platform.protocol_r3.witness import RunnerWitness,audit_external
from evidence_platform.protocol_r3.durable_delivery import commit_delivery

def main():
 base=ROOT/'artifacts/method-diagnosis-20261024/difficulty-v2';out=ROOT/'artifacts/all-methods-20261024/yen-reference-v1';out.mkdir(exist_ok=False);m=json.loads((base/'FROZEN_DEVELOPMENT_MANIFEST.json').read_text());db=sqlite3.connect('file:'+str((base/'corpus.sqlite').resolve())+'?mode=ro',uri=True);rules=Rules(frozenset({'link'}),version='diagnostic-explicit-point-link-1');key=secrets.token_bytes(32);plan={'scope':'DEVELOPMENT_LIMITED_DOMAIN_SYSTEM_REFERENCE','method':'paid_bfs_plus_yen1971','networkx':nx.__version__,'N':10000,'K':d.BUDGETS,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'data_hash':m['data_hash'],'stage1':'unchanged ObservedGraphSearch(bfs), same200queries and K','stage2':'actual networkx.shortest_simple_paths on paid sealed C; actual path proofs, no gold-informed search','restrictions':'point link target, no alias premises; no claim of full-protocol or modern QA reproduction','max_paths':1000,'key_hex_trusted_runner_only':key.hex()};(out/'FROZEN_MANIFEST.json').write_text(json.dumps(plan,indent=2));rows=[];beg=time.monotonic()
 for w in m['cases']:
  tid=w['metadata']['mechanism']+'-'+str(w['metadata']['level']);pid='task-'+hmac.new(key,tid.encode(),'sha256').hexdigest();goal=Fact(**w['goal']);recs={mid:[Fact(**f) for f in fs] for mid,fs in w['records'].items()};fs=[f for facts in recs.values() for f in facts]
  reason='BLOCKED_UNKNOWN_TIME' if goal.time_kind=='unknown' else 'INCOMPATIBLE_INTERVAL_TARGET' if goal.end!=goal.start+1 else 'INCOMPATIBLE_ALIAS' if any(f.relation=='alias' for f in fs) else None
  for K in d.BUDGETS:
   rid=f'{tid}-paid_bfs_plus_yen1971-K{K}';dest=out/(rid+'.json')
   if reason:
    r={'status':reason,'task':tid,'method':'paid_bfs_plus_yen1971','K':K,'metrics':None};dest.write_text(json.dumps(r));rows.append(r);continue
   identity={'task_id':pid,'run_id':rid,'method':'paid_bfs_plus_yen1971','config_hash':digest({'K':K,'plan':plan}),'data_hash':m['data_hash'],'protocol_hash':rules.fingerprint};gate=ExposureGate(db,K,str(out/(rid+'.jsonl')));runner=RunnerWitness(identity);reg=out/'trusted-runner-registry'/(rid+'.json');reg.parent.mkdir(exist_ok=True);reg.write_text(json.dumps({'identity':identity,'public_key':runner.public_key}));start=time.monotonic();acquisition=ObservedGraphSearch('bfs').run(PublicInput(pid,f'{goal.subject} reaches {goal.object}',(goal.subject,goal.object)),Port(gate),K,0);gate.seal(acquisition['candidates']);seal=runner.capture(gate,'acquisition');g=nx.DiGraph();edgefacts={}
   for f in gate.candidate_facts():
    if f.relation=='link' and f.polarity==1 and f.context==goal.context and f.start<=goal.start and f.end>=goal.end:g.add_edge(f.subject,f.object);edgefacts[f.subject,f.object]=f
   try:paths=list(itertools.islice(nx.shortest_simple_paths(g,goal.subject,goal.object),1001))
   except (nx.NetworkXNoPath,nx.NodeNotFound):paths=[]
   cutoff=len(paths)>1000;paths=paths[:1000];proofs=[]
   for path in paths:
    used=[edgefacts[a,b] for a,b in zip(path,path[1:])];ps,_=assemble([goal],used,gate.source_map(),rules);proofs.extend(ps)
   negative=[replace(goal,polarity=-1)];neg,_=assemble(negative,gate.candidate_facts(),gate.source_map(),rules);proofs.extend(neg);gate.event('published_algorithm_paths',algorithm='NetworkX3.5_Yen1971',paths=paths,cutoff=cutoff);receipts=[bind_receipts(p,gate) for p in proofs];gate.submit(proofs);gate.event('proof_receipts',receipts=receipts);terminal=runner.capture(gate,'terminal');verdicts=[verify_submission(p,rc,gate,p.goals,rules,recs) for p,rc in zip(proofs,receipts)];assert all(v.supported and v.minimal_fact for v in verdicts);assert audit_external(gate.events,seal=seal,terminal=terminal,trusted_public_key=runner.public_key,expected_identity=identity)['assembly_log_trusted'];ref=d.truth_reference(goal,recs,rules);metrics={}
   for pol,gs in [('positive',[goal]),('negative',negative)]:metrics[pol]=coverage(gate,[p for p in proofs if p.goals==tuple(gs)],gs,rules,ref[pol]['routes'],record_truth=recs)
   r={'identity':identity,'task':tid,'method':'paid_bfs_plus_yen1971','scope':'DEVELOPMENT_LIMITED_DOMAIN_SYSTEM_REFERENCE','K':K,'seed':0,'opened':len(gate.opened),'retrieval_calls':gate.calls,'candidate_ids':sorted(gate.candidates),'stop':acquisition['stop'],'phase1_stop':'COMPLETED','phase2_stop':'PATH_COUNT_TRUNCATED' if cutoff else 'COMPLETED','reference_complete_claim':False,'formal_admission':False,'metrics':metrics,'submitted_proofs':[p.wire() for p in proofs],'receipts':receipts,'verdicts':[v.__dict__ for v in verdicts],'checkpoints':{'seal':seal,'terminal':terminal},'log_sha256':hashlib.sha256((out/(rid+'.jsonl')).read_bytes()).hexdigest(),'total_seconds':time.monotonic()-start,'rules':{'transitive':['link'],'inverse':[],'conversions':[],'alias':True,'interval_coverage':[],'version':rules.version},'public_goals':[asdict(goal)],'paths':paths,'path_count_truncated':cutoff,'status':'EXECUTED','reliability':{'positive':{'adjusted':{'search':metrics['positive']['SR_route_open'],'proof':None if cutoff else metrics['positive']['SR_route_proof']}},'negative':{'adjusted':{'search':metrics['negative']['SR_route_open'],'proof':None if cutoff else metrics['negative']['SR_route_proof']}}}}
   commit_delivery(out/(rid+'.jsonl'),dest,r);rows.append({'task':tid,'method':r['method'],'K':K,'status':'EXECUTED','run_id':rid,'report_path':str(dest.relative_to(ROOT))})
 (out/'RUNS.json').write_text(json.dumps(rows,indent=2));(out/'RESULT.json').write_text(json.dumps({'units':len(rows),'executed':sum(r['status']=='EXECUTED' for r in rows),'incompatible':sum(r['status']!='EXECUTED' for r in rows),'seconds':time.monotonic()-beg,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'formal':False},indent=2));print((out/'RESULT.json').read_text())
if __name__=='__main__':main()

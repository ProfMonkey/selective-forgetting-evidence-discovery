"""Independent antichain cross-check + admission checks; no method scores read."""
from pathlib import Path
import sys,json,sqlite3,hashlib,collections
from dataclasses import replace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),'/workspace/scratch/771c2e18286c/method-diagnosis-deps']
import networkx as nx
from evidence_platform.protocol_r3.core import Fact,assemble,digest
from current_benchmark import RULES
A=R/'artifacts/closure-20261024';B=A/'new-benchmark-v2';T=json.loads((B/'TASKS.json').read_text());G=json.loads((B/'TRUTH.json').read_text());M=json.loads((B/'MANIFEST.json').read_text());F=json.loads((B/'FAMILIES.json').read_text());old=json.loads((R/'artifacts/recovery-current-20261024/new-benchmark/FAMILIES.json').read_text());buckets={};previous=0
for origin,fs in [('old',old),('new',F)]:
 for f in fs:
  graph=nx.DiGraph();graph.add_nodes_from(range(7));graph.add_edges_from(f['edges'])
  for n in graph:graph.nodes[n]['role']='source' if n==0 else 'target' if n==6 else 'internal'
  key=nx.weisfeiler_lehman_graph_hash(graph,node_attr='role');group=buckets.setdefault(key,[])
  if origin=='new':assert not any(nx.is_isomorphic(graph,g,node_match=lambda a,b:a['role']==b['role']) for g in group),'OLD_OR_NEW_ISOMORPH_COLLISION'
  group.append(graph)
families=collections.defaultdict(list)
for t in T:families[t['family_id']].append(t)
assert len(T)==1200 and len(families)==400 and all(len(ts)==3 and len({t['split'] for t in ts})==1 for ts in families.values())
for c in M['corpora'].values():
 p=R/c['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==c['sha256'];db=sqlite3.connect('file:'+str(p.resolve())+'?mode=ro',uri=True);assert db.execute('SELECT count(*) FROM bodies').fetchone()[0]==10000;db.close()
checks=0;legacy_guess_matches=0;contexts=set();owners={}
for t in T:
 rec=G[t['task_id']]['records'];facts={f.key:f for fs in rec.values() for ff in fs for f in [Fact(**ff)]};entities={e for f in facts.values() for e in [f.subject,f.object]};guessed={'E'+digest([t['task_id'],i])[:18] for i in range(8)};legacy_guess_matches+=len(guessed&entities)
 for e in entities:
  if e in owners:assert owners[e]==t['task_id'],'CROSS_TASK_ENTITY_COLLISION'
  owners[e]=t['task_id']
 contexts.add(t['goal']['context'])
 if not t['complete']:continue
 sources={Fact(**ff).key:mid for mid,fs in rec.items() for ff in fs};g=Fact(**t['goal'])
 for pol,goal in [('positive',g),('negative',replace(g,polarity=-1))]:
  ps,_=assemble([goal],facts.values(),sources,RULES);assert {frozenset(f.key for f in p.premises) for p in ps}=={frozenset(F) for F in G[t['task_id']][pol]['routes']};checks+=1
 if checks%200==0:print('checked',checks,flush=True)
assert legacy_guess_matches==0 and contexts=={'controlled-world'}
key=R/'artifacts/closure-20261024/private/identifier-key.bin';assert hashlib.sha256(key.read_bytes()).hexdigest()==M['private_identifier_key_sha256']
out={'tasks':1200,'families':400,'split_tasks':dict(collections.Counter(t['split'] for t in T)),'family_cross_split':0,'N_each_corpus':10000,'role_preserving_isomorphism_collisions_old_and_new':0,'complete_targets':sum(t['complete'] for t in T),'unknown_time_retained':sum(not t['complete'] for t in T),'exhaustive_scalar_vs_independent_antichain_checks':checks,'all_agree':True,'legacy_public_id_attack_matches':legacy_guess_matches,'shared_context_no_task_partition':list(contexts),'private_key_commitment_verified':True,'method_scores_read':False,'natural_gold_not_claimed':True,'source_fingerprint_note':'generated before formal freeze, wrapper and derived source separately retained'};(A/'DATA_ADMISSION.json').write_text(json.dumps(out,indent=2));print(out,flush=True)

"""Exact core isomorphism + shared mechanism dependency, not name-based IID."""
from pathlib import Path
import sys,json,itertools,hashlib
sys.path[:0]=['/workspace/scratch/771c2e18286c/method-diagnosis-deps']
import networkx as nx
root=Path('.');out=root/'artifacts/method-diagnosis-20261024/difficulty-v2';m=json.loads((out/'FROZEN_DEVELOPMENT_MANIFEST.json').read_text());tasks=m['cases'];parents=list(range(len(tasks)));edges=[]
def find(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
def union(a,b):parents[find(a)]=find(b)
def graph(t):
 g=nx.MultiDiGraph();goal=t['goal'];facts={json.dumps(f,sort_keys=True):f for fs in t['records'].values() for f in fs}.values()
 for f in facts:
  for node in [f['subject'],f['object']]:g.add_node(node,role=('s' if node==goal['subject'] else '')+('o' if node==goal['object'] else ''))
  g.add_edge(f['subject'],f['object'],signature=json.dumps({k:f[k] for k in ['relation','polarity','start','end','context','time_kind']},sort_keys=True))
 return g
G=[graph(t) for t in tasks]
for i,j in itertools.combinations(range(len(tasks)),2):
 why=[]
 if tasks[i]['metadata']['mechanism']==tasks[j]['metadata']['mechanism']:why.append('SHARED_GENERATION_MECHANISM')
 gi=tasks[i]['goal'];gj=tasks[j]['goal'];gsame=all(gi[k]==gj[k] for k in ['relation','polarity','start','end','context','time_kind'])
 if gsame and nx.is_isomorphic(G[i],G[j],node_match=nx.algorithms.isomorphism.categorical_node_match('role',''),edge_match=nx.algorithms.isomorphism.categorical_multiedge_match('signature','')):why.append('ISOMORPHIC_CANONICAL_PREMISE_CORE')
 if why:union(i,j);edges.append({'i':i,'j':j,'reasons':why})
components={}
for i,t in enumerate(tasks):components.setdefault(find(i),[]).append(t['metadata']['mechanism']+'-'+str(t['metadata']['level']))
r={'tasks':32,'nominal_mechanisms':8,'lower_level_dependency_components':len(components),'components':list(components.values()),'edges':edges,'upper_level_shared_procedural_generator_components':1,'independently_sampled_real_source_families':0,'development_only':True,'no_heldout_created':True,'split1200_60_20_20_status':'BLOCKED_NOT_PADDED_WITH_NAME_VARIANTS'}
(out/'FAMILY_DEPENDENCY_AUDIT.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if k not in ['edges','components']}))

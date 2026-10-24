"""Explicit paid-pool author FCA kernel and paid-graph Yen assembly reference."""
from pathlib import Path
import sys,itertools
from .baselines import ObservedGraphSearch
from .core import assemble
class PaidFCA:
 def run(self,task,port,K,seed=0):
  root=str(Path(__file__).resolve().parents[3]/'vendor/bfr')
  if root not in sys.path:sys.path.insert(0,root)
  from bfr import run_bfr
  ids=[];offset=0
  while len(ids)<K and offset<=1000:
   hits=port.search(task.query,min(20,K-len(ids)),offset)
   if not hits:break
   ids.extend(h['memory_id'] for h in hits);offset+=len(hits)
  mem=[{'memory_id':m,'session_id':task.task_id,'date':'','timestamp':'','speaker':'','content':port.open(m)} for m in ids[:K]]
  if not mem:return {'candidates':[],'stop':'EMPTY_PAID_POOL'}
  r=run_bfr(task.query,mem,method='FCA-MS',question_id=task.task_id,gold_answer='',max_set_size=min(K,6),requirements=[{'requirement_id':str(i),'description':e,'type':'public_entity'} for i,e in enumerate(task.endpoints)])
  c=r['final_evidence_ids'];assert set(c)<=set(port.opened)
  port.trace(action='official_FCA_paid_pool',commit='b55139dc1e4ea0e8aa817992af74d11955ecbfa8',pool=ids,selected=c,full_corpus_completion=False)
  return {'candidates':c,'stop':'PAID_POOL_FCA_COMPLETE'}
class PaidYen:
 def run(self,task,port,K,seed=0):return ObservedGraphSearch('bfs').run(task,port,K,seed)
 def assemble_proofs(self,goals,visible,sources,rules):
  dep='/workspace/scratch/771c2e18286c/method-diagnosis-deps'
  if dep not in sys.path:sys.path.insert(0,dep)
  import networkx as nx
  g=goals[0];graph=nx.DiGraph();edges={}
  for f in visible:
   if f.polarity==1 and f.relation==g.relation and f.context==g.context and f.covers(type(f)(f.subject,f.relation,f.object,1,g.start,g.end,g.context,g.time_kind)):
    graph.add_edge(f.subject,f.object);edges.setdefault((f.subject,f.object),[]).append(f)
  try:paths=list(itertools.islice(nx.shortest_simple_paths(graph,g.subject,g.object),1001))
  except (nx.NetworkXNoPath,nx.NodeNotFound):paths=[]
  if len(paths)>1000:raise ValueError('YEN_OUTPUT_LIMIT_NOT_COMPLETE')
  result={};ops=0
  for path in paths:
   for fs in itertools.product(*(edges[a,b] for a,b in zip(path,path[1:]))):
    ps,n=assemble(goals,fs,sources,rules);ops+=n
    for p in ps:result[frozenset(f.key for f in p.premises)]=p
  return list(result.values()),ops

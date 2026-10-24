"""Exact independent path enumeration for explicit positive point-link graphs.
No assembler calls. Restrict applicability; fallback scalar oracle elsewhere.
This implements existing entailment, not an expanded inference rule.
"""
from .core import Fact
from itertools import product

def routes(facts,goals,rules):
 if len(goals)!=1 or rules.inverse or rules.conversions or rules.interval_coverage:raise ValueError('UNSUPPORTED_PATH_DOMAIN')
 goal=goals[0];facts=list({f.key:f for f in facts}.values())
 if goal.relation!='link' or any(f.time_kind!='interval' or f.start is None or f.end is None for f in facts):raise ValueError('UNSUPPORTED_PATH_DOMAIN')
 if goal.start is None or goal.end!=goal.start+1 or goal.time_kind!='interval' or any(f.relation!='link' for f in facts):raise ValueError('UNSUPPORTED_PATH_DOMAIN')
 if rules.transitive!=frozenset({'link'}):raise ValueError('UNSUPPORTED_PATH_RULES')
 if goal.polarity<0:return frozenset(frozenset({f.key}) for f in facts if f.covers(goal))
 graph={}
 for f in facts:
  if f.polarity==1 and f.context==goal.context and f.time_kind!='unknown' and f.start<=goal.start and f.end>=goal.end:graph.setdefault(f.subject,[]).append(f)
 found=[]
 def dfs(node,visited,keys):
  for f in graph.get(node,[]):
   if f.object==goal.object:found.append(frozenset(keys+[f.key]))
   elif f.object not in visited:dfs(f.object,visited|{f.object},keys+[f.key])
 dfs(goal.subject,{goal.subject},[])
 # Declared support is nonempty; reflexive cycles do not self-prove new targets.
 return frozenset(F for F in found if not any(G<F for G in found))

def record_supports(records,fact_routes):
 choices={}
 for mid,fs in records.items():
  for f in fs:choices.setdefault(f.key,[]).append(mid)
 supports={frozenset(ms) for route in fact_routes for ms in product(*(choices[k] for k in sorted(route)))}
 return frozenset(S for S in supports if not any(T<S for T in supports))

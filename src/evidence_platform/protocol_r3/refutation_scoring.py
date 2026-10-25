"""Same fact/route coverage definitions for an explicitly registered OR family.
No negative claim is inferred from absent positive evidence. Evaluator-only truth.
"""
from .oracle import entails,minimal_routes,minimal_record_supports
from .evaluation import verify_proof,ratio

def _uncached_reference_for_alternatives(records,targets,rules,complete):
 facts=[f for fs in records.values() for f in fs];routes=set();supports=set()
 for target in targets:
  routes.update(minimal_routes(facts,target,rules));supports.update(minimal_record_supports(records,target,rules))
 routes={F for F in routes if not any(G<F for G in routes)};supports={F for F in supports if not any(G<F for G in supports)}
 return {'routes':frozenset(routes),'ids':set().union(*supports) if supports else set(),'complete':complete}

# Trusted evaluator cache only. It is never passed to a search method or Port.
from functools import lru_cache

@lru_cache(maxsize=512)
def _reference_cache(records,targets,rules,complete):
 result=_uncached_reference_for_alternatives(dict(records),targets,rules,complete)
 return result['routes'],frozenset(result['ids']),result['complete']

def reference_for_alternatives(records,targets,rules,complete):
 key=tuple(sorted((mid,tuple(sorted(fs,key=lambda f:f.key))) for mid,fs in records.items()))
 routes,ids,flag=_reference_cache(key,tuple(tuple(t) for t in targets),rules,complete)
 return {'routes':routes,'ids':set(ids),'complete':flag}

def coverage_alternatives(gate,proofs,targets,rules,routes,*,truth_complete=True,record_truth=None):
 if not truth_complete:return {'scope':'INCOMPLETE_REFERENCE',**{x:None for x in ['ER_fact_open','ER_fact_pool','ER_fact_proof','SR_route_open','SR_route_pool','SR_route_proof']}}
 E=set().union(*routes) if routes else set();accepted=set();verdicts=[]
 for p in proofs:
  if tuple(p.goals) not in [tuple(t) for t in targets]:raise ValueError('UNREGISTERED_NEGATIVE_PROOF')
  v=verify_proof(p,gate,rules,record_truth);verdicts.append(v.__dict__)
  minimal_or=all(not any(entails([f for f in p.premises if f.key!=drop.key],target,rules) for target in targets) for drop in p.premises)
  if v.supported and v.minimal_fact and minimal_or:accepted.add(frozenset(f.key for f in p.premises))
 if accepted-set(routes):raise ValueError('UNJUDGED_VALID_PENDING_REFERENCE_UPDATE')
 opened=set(gate.facts);pool={f.key for f in gate.candidate_facts()};prooffacts=set().union(*accepted) if accepted else set()
 def found(keys):return sum(F<=keys and any(entails([gate.facts[k] for k in F],t,rules) for t in targets) for F in routes)
 result={'scope':'COMPLETE_REFERENCE','ER_fact_open':ratio(len(opened&E),len(E)),'ER_fact_pool':ratio(len(pool&E),len(E)),'ER_fact_proof':ratio(len(prooffacts&E),len(E)),'SR_route_open':ratio(found(opened),len(routes)),'SR_route_pool':ratio(found(pool),len(routes)),'SR_route_proof':ratio(len(accepted&set(routes)),len(routes)),'proof_verdicts':verdicts}
 if any(e['kind']=='UNJUDGED_CONTENT' for e in gate.events):
  for key in ['ER_fact_open','ER_fact_pool','SR_route_open','SR_route_pool']:result[key]=None
  result['scope']='UNJUDGED_VISIBLE_CONTENT'
 if not gate.verify_log():
  for key in result:
   if key.startswith(('ER_','SR_')):result[key]=None
  result['scope']='UNVERIFIABLE_LOG'
 return result

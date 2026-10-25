from evidence_platform.protocol_r3.core import Fact,Rules
from evidence_platform.protocol_r3.refutation_scoring import reference_for_alternatives,_uncached_reference_for_alternatives,_reference_cache

def test_evaluator_cache_exact_and_mutation_isolated():
 a=Fact('a','link','b');b=Fact('b','link','c');g=Fact('a','link','c');rs=Rules(frozenset({'link'}));records={'m':[a,b]}
 _reference_cache.cache_clear();expected=_uncached_reference_for_alternatives(records,[[g]],rs,True)
 first=reference_for_alternatives(records,[[g]],rs,True);assert first==expected
 first['ids'].clear();assert reference_for_alternatives(records,[[g]],rs,True)==expected
 assert _reference_cache.cache_info().hits==1
 assert reference_for_alternatives(records,[[g]],rs,False)['complete'] is False
 assert reference_for_alternatives({'m':[a]},[[g]],rs,True)['routes']==frozenset()

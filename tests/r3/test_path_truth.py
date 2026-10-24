import unittest,random
from evidence_platform.protocol_r3.core import Fact,Rules
from evidence_platform.protocol_r3.path_truth import routes,record_supports
from evidence_platform.protocol_r3.oracle import minimal_routes,minimal_record_supports
class PathTruthTests(unittest.TestCase):
 def test_exhaustive_agrees_small_random_graphs(self):
  rng=random.Random(20261024);r=Rules(frozenset({'link'}));goal=Fact('0','link','4',1,0,1)
  for _ in range(40):
   edges=rng.sample([(str(a),str(b)) for a in range(5) for b in range(5) if a!=b],6)
   fs=[Fact(a,'link',b,1,0,1) for a,b in edges];self.assertEqual(routes(fs,[goal],r),minimal_routes(fs,[goal],r))
 def test_long_chain_not_truncated(self):
  fs=[Fact(str(i),'link',str(i+1),1,0,1) for i in range(20)];r=Rules(frozenset({'link'}));self.assertEqual(routes(fs,[Fact('0','link','20',1,0,1)],r),frozenset({frozenset(f.key for f in fs)}))
 def test_sources_multifact_duplicates(self):
  a=Fact('a','link','b',1,0,1);b=Fact('b','link','c',1,0,1);recs={'a':[a],'ab':[a,b],'b':[b]};r=Rules(frozenset({'link'}));goal=[Fact('a','link','c',1,0,1)];self.assertEqual(record_supports(recs,routes([a,b],goal,r)),minimal_record_supports(recs,goal,r))
 def test_integrated_large_domain(self):
  fs=[Fact(str(i),'link',str(i+1),1,0,1) for i in range(20)];r=Rules(frozenset({'link'}));gs=[Fact('0','link','20',1,0,1)];recs={str(i):[f] for i,f in enumerate(fs)}
  self.assertEqual(minimal_routes(fs,gs,r),routes(fs,gs,r));self.assertEqual(minimal_record_supports(recs,gs,r),frozenset({frozenset(recs)}))
 def test_explicit_stricter_cap_preserved(self):
  fs=[Fact('a','link','b',1,0,1),Fact('b','link','c',1,0,1)]
  with self.assertRaises(ValueError):minimal_routes(fs,[Fact('a','link','c',1,0,1)],Rules(frozenset({'link'})),max_facts=1)
 def test_nonlink_goal_rejected(self):
  with self.assertRaises(ValueError):routes([Fact('a','link','b',1,0,1)],[Fact('a','other','b',1,0,1)],Rules(frozenset({'link'})))
 def test_timeless_outside_declared_fast_domain(self):
  with self.assertRaises(ValueError):routes([Fact('a','link','b',time_kind='timeless')],[Fact('a','link','b',1,0,1)],Rules(frozenset({'link'})))
 def test_alias_rejected(self):
  with self.assertRaises(ValueError):routes([Fact('a','alias','b',1,0,1)],[Fact('a','link','b',1,0,1)],Rules(frozenset({'link'})))
if __name__=='__main__':unittest.main()

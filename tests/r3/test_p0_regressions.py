import unittest,sqlite3,json
from dataclasses import replace
from evidence_platform.protocol_r3.core import Fact,Rules,assemble
from evidence_platform.protocol_r3.oracle import entails,minimal_routes
from evidence_platform.protocol_r3.evaluation import verify_proof
from evidence_platform.protocol_r3.access import ExposureGate,encode
from evidence_platform.protocol_r3.reliability import score_run

class TimeRegressions(unittest.TestCase):
 def test_unknown_goal_must_not_be_covered(self):
  a=Fact('A','r','B');q=replace(a,time_kind='unknown')
  self.assertFalse(a.covers(q));self.assertFalse(entails([a],[q],Rules()))
  self.assertFalse(assemble([q],[a],{a.key:'m'},Rules())[0])
 def test_timeless_placeholder_does_not_block_combination(self):
  a=Fact('A','r','X',start=0,end=1,time_kind='timeless');b=Fact('X','r','B',start=10,end=20,time_kind='timeless')
  q=Fact('A','r','B',start=30,end=40);r=Rules(frozenset({'r'}),timeless_relations=frozenset({'r'}))
  self.assertTrue(entails([a,b],[q],r));self.assertEqual(len(minimal_routes([a,b],[q],r)),1)
  self.assertEqual(len(assemble([q],[a,b],{a.key:'a',b.key:'b'},r)[0]),1)
 def test_no_default_seal_trust(self):
  with self.assertRaises(ValueError):score_run(1,1)

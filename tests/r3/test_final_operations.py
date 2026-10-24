import unittest
from dataclasses import asdict,replace
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.approved_operations import check_reviews,evaluate_refutations

class FinalOperationsTests(unittest.TestCase):
 def test_refutation_missing_is_not_negative(self):
  p=Fact('a','link','b',start=10,end=11);r=Fact('b','link','c',start=10,end=11)
  reg={'version':'public-refutations-1','target_hash':digest([asdict(p),asdict(r)]),'claims':[{'id':'not-p','scope':'point','goals':[asdict(replace(p,polarity=-1))]}]}
  self.assertFalse(evaluate_refutations(reg,[p,r],[p],Rules(),trusted_hash=digest(reg))['negative_supported'])
  self.assertTrue(evaluate_refutations(reg,[p,r],[p,replace(p,polarity=-1)],Rules(),trusted_hash=digest(reg))['negative_supported'])
 def test_interval_point_not_promoted(self):
  p=Fact('a','r','b',start=0,end=10)
  reg={'version':'public-refutations-1','target_hash':digest([asdict(p)]),'claims':[{'id':'x','scope':'interval','goals':[asdict(replace(p,polarity=-1,start=5,end=6))]}]}
  with self.assertRaisesRegex(ValueError,'INTERVAL_REFUTATION_POLICY_REQUIRED'):evaluate_refutations(reg,[p],[],Rules(),trusted_hash=digest(reg))
 def test_registry_pin_required(self):
  with self.assertRaisesRegex(ValueError,'REFUTATION_PIN'):evaluate_refutations({},[],[],Rules(),trusted_hash='bad')
 def test_independent_review_agree(self):
  row={'version':'independent-review-1','item_hash':'abc','annotation_version':'a1','reviews':[{'reviewer_id':'a','decision':'SUPPORTED'},{'reviewer_id':'b','decision':'SUPPORTED'}],'fixture':True}
  self.assertEqual(check_reviews(row,trusted_hash=digest(row))['decision'],'SUPPORTED')
 def test_disagreement_requires_third(self):
  row={'version':'independent-review-1','item_hash':'abc','annotation_version':'a1','reviews':[{'reviewer_id':'a','decision':'SUPPORTED'},{'reviewer_id':'b','decision':'UNJUDGED'}],'fixture':True}
  self.assertEqual(check_reviews(row,trusted_hash=digest(row))['decision'],'UNJUDGED')
  row['adjudication']={'reviewer_id':'c','decision':'UNJUDGED','reason':'cannot locate'}
  self.assertEqual(check_reviews(row,trusted_hash=digest(row))['status'],'ADJUDICATED')
 def test_same_reviewer_not_independent(self):
  row={'version':'independent-review-1','item_hash':'abc','annotation_version':'a1','reviews':[{'reviewer_id':'a','decision':'SUPPORTED'},{'reviewer_id':'a','decision':'SUPPORTED'}]}
  with self.assertRaisesRegex(ValueError,'DISTINCT'):check_reviews(row,trusted_hash=digest(row))

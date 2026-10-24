import unittest
from evidence_platform.protocol_r3.approved_operations import check_reviews
from evidence_platform.protocol_r3.core import digest
class HumanEvidenceTests(unittest.TestCase):
 def test_different_strings_do_not_certify_actual_humans(self):
  row={'version':'independent-review-1','item_hash':'x','annotation_version':'v','reviews':[{'reviewer_id':'one','decision':'SUPPORTED'},{'reviewer_id':'two','decision':'SUPPORTED'}]}
  self.assertFalse(check_reviews(row,trusted_hash=digest(row))['real_annotation_evidence'])

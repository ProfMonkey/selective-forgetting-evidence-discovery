import unittest
from evidence_platform.protocol_r3.preparation import dependency_components
class FollowupDependencyTests(unittest.TestCase):
 def test_cross_stratum_dependency_cannot_be_silently_merged(self):
  rows=[{'task_id':'a','family_id':'f1','stratum':'s1','depends_on':['b']},{'task_id':'b','family_id':'f2','stratum':'s2'}]
  with self.assertRaisesRegex(ValueError,'CROSS_STRATUM'):dependency_components(rows)
 def test_empty_and_missing_formal_catalog_is_blocked(self):
  from evidence_platform.protocol_r3.preparation import audit_formal_catalog
  self.assertEqual(audit_formal_catalog([],expected_tasks=1200)['status'],'BLOCKED_EMPTY_FORMAL_CATALOG')
  self.assertEqual(audit_formal_catalog([{'task_id':'t'}])['status'],'BLOCKED_MISSING_METADATA')
 def test_unknown_dependency_and_cross_block(self):
  with self.assertRaisesRegex(ValueError,'UNKNOWN_DEPENDENCY'):dependency_components([{'task_id':'a','family_id':'f','depends_on':['missing']}])
  with self.assertRaisesRegex(ValueError,'CROSS_CORPUS_BLOCK_ID'):dependency_components([{'task_id':'a','family_id':'f','corpus_block_id':'b1'},{'task_id':'b','family_id':'f','corpus_block_id':'b2'}])
 def test_shared_event_cannot_leak_across_split(self):
  from evidence_platform.protocol_r3.preparation import validate_no_leak
  rows=dependency_components([{'task_id':'a','family_id':'f1','source_event_ids':['s'],'split':'development'},{'task_id':'b','family_id':'f2','source_event_ids':['s'],'split':'heldout'}])
  with self.assertRaises(ValueError):validate_no_leak(rows)

 def test_secondary_layer_labels_do_not_split_family(self):
  rows=dependency_components([{'task_id':'a','family_id':'f','stratum':'fixed-master','layer':'main'},{'task_id':'b','family_id':'f','stratum':'fixed-master','layer':'stress'}])
  self.assertEqual(rows[0]['family_id'],rows[1]['family_id'])
  self.assertEqual({r['layer'] for r in rows},{'main','stress'})

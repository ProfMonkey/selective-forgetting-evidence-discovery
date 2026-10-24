import unittest
from evidence_platform.protocol_r3.final_design import validate_split_dependencies,quota_plan
class ApprovedSplitTests(unittest.TestCase):
 def test_exact_approved_target(self):
  self.assertEqual(quota_plan()['totals'],[720,240,240])
 def test_ood_remains_absent_from_development(self):
  row=next(x for x in quota_plan()['layers'] if x['stratum']=='structural_ood')
  self.assertEqual(row['target_tasks'],[0,16,48])
 def test_shared_corpus_is_not_alone_a_dependency(self):
  rows=[{'task_id':'a','family_id':'f1','core_id':'c1','source_event_ids':['e1'],'depends_on':[],'stratum':'x','split':'development','corpus_id':'same'},{'task_id':'b','family_id':'f2','core_id':'c2','source_event_ids':['e2'],'depends_on':[],'stratum':'x','split':'heldout','corpus_id':'same'}]
  self.assertTrue(validate_split_dependencies(rows))
  rows[1]['source_event_ids']=['e1']
  with self.assertRaisesRegex(ValueError,'LEAK'):validate_split_dependencies(rows)
 def test_unknown_dependency_rejected(self):
  with self.assertRaisesRegex(ValueError,'UNKNOWN_DEPENDENCY'):validate_split_dependencies([{'task_id':'a','family_id':'f','stratum':'x','depends_on':['absent'],'split':'development'}])

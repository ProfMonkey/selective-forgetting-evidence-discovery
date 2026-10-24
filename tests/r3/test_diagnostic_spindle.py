import unittest
from evidence_platform.methods.diagnostic_spindle import DiagnosticSpindleSearch
from evidence_platform.protocol_r3.legacy_bridge import MultiFactBridge
from types import SimpleNamespace
class MechanismTests(unittest.TestCase):
 def test_hub_policy(self):
  self.assertEqual(DiagnosticSpindleSearch(policy="hub").policy,"hub")
 def test_invalid_policy(self):
  with self.assertRaises(ValueError):DiagnosticSpindleSearch(policy='gold')
 def test_zero_patience_rejected(self):
  with self.assertRaises(ValueError):DiagnosticSpindleSearch(policy='stop',patience=0)
 def test_original_bridge_priority_preserved(self):
  self.assertEqual(MultiFactBridge('spindle').native.bridge_priority,0)
 def test_no_gold_parameter(self):
  self.assertNotIn('reference',DiagnosticSpindleSearch.__init__.__code__.co_varnames)
if __name__=='__main__':unittest.main()

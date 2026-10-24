import unittest
from evidence_platform.protocol_r3.final_gate import permit_start
class FinalGateTests(unittest.TestCase):
 def test_empty_cannot_open(self):
  with self.assertRaises(PermissionError):permit_start([])
 def test_partial_cannot_open(self):
  rows=[{'id':i,'status':'PASS','evidence':['a']} for i in range(1,11)];rows[4]['status']='PARTIAL'
  with self.assertRaises(PermissionError):permit_start(rows)
 def test_no_evidence_cannot_open(self):
  rows=[{'id':i,'status':'PASS','evidence':[]} for i in range(1,11)]
  with self.assertRaises(PermissionError):permit_start(rows)
 def test_schema_pass_not_actual_approval(self):
  rows=[{'id':i,'status':'PASS','evidence':['a']} for i in range(1,11)]
  self.assertTrue(permit_start(rows))

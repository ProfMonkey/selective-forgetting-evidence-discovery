import unittest,tempfile,json,sqlite3
from pathlib import Path
from evidence_platform.protocol_r3.scoped_formal import validate_admission,sha,source_fingerprint
from evidence_platform.protocol_r3.core import Rules,digest
from evidence_platform.protocol_r3.pipeline import execute

class ScopedAdmissionTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);(self.root/'src').mkdir();self.db=self.root/'db';self.db.write_text('fixed corpus');self.rules=Rules(frozenset({'link'}));self.ref={'split':'heldout','task_hash':'taskpin','positive':{'complete':True},'negative':{'complete':True}}
  self.m={'version':'scoped-formal-structured-1','scope':'FIXED_STRUCTURED_BENCHMARK_DESCRIPTIVE','source_fingerprint':source_fingerprint(self.root),'source_kind':'AUTHORED_EXPLICIT_STRUCTURED_FACTS','authorization':'USER_FINAL_EXECUTION_20261023','budgets':[4,8,16,32,64],'deterministic_seeds':[0],'rule_fingerprint':self.rules.fingerprint,'methods':['direct'],'tasks':[{'task_id':'fresh','split':'heldout','task_hash':'taskpin'}],'corpora':{'heldout':{'sha256':sha(self.db)}},'inference':'DESCRIPTIVE_ONLY_NO_P_OR_CI','preflight_passed':True}
 def tearDown(self):self.temp.cleanup()
 def call(self):return validate_admission(self.m,root=self.root,task='fresh',rules=self.rules,method='direct',K=16,seed=0,data_path=self.db,reference=self.ref)
 def test_scoped_accept(self):self.assertEqual(self.call()['manifest_hash'],digest(self.m))
 def test_incomplete_truth(self):
  self.ref['positive']['complete']=False
  with self.assertRaisesRegex(PermissionError,'INCOMPLETE_TRUTH'):self.call()
 def test_no_natural_waiver(self):
  self.m['source_kind']='NATURAL_TEXT'
  with self.assertRaisesRegex(PermissionError,'NATURAL_REVIEW'):self.call()
 def test_source_pin(self):
  (self.root/'src/a.py').write_text('changed')
  with self.assertRaisesRegex(PermissionError,'SOURCE_CHANGED'):self.call()
 def test_data_pin(self):
  self.db.write_text('tampered')
  with self.assertRaisesRegex(PermissionError,'DATA_HASH'):self.call()
 def test_no_dev_relabel(self):
  self.ref['split']='development'
  with self.assertRaisesRegex(PermissionError,'HELDOUT'):self.call()
 def test_method_pin(self):
  self.m['methods']=[]
  with self.assertRaisesRegex(PermissionError,'METHOD_RULE'):self.call()
 def test_no_p_values_waiver(self):
  self.m['inference']='SIGNIFICANT'
  with self.assertRaisesRegex(PermissionError,'UNSUPPORTED_INFERENCE'):self.call()
 def test_private_bypass_rejected(self):
  with self.assertRaisesRegex(PermissionError,'USE_SCOPED_FORMAL_ENTRY'):execute(_formal_context={})
 def test_missing_preflight(self):
  self.m['preflight_passed']=False
  with self.assertRaisesRegex(PermissionError,'PREFLIGHT'):self.call()
if __name__=='__main__':unittest.main()

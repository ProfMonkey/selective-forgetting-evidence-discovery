import copy,unittest
from certificates import make_certificate,verify_certificate,make_completeness_attestation,exhaustive_minimal_supports,digest
class CertificateTests(unittest.TestCase):
 def setUp(self):
  self.records={"direct":["a","b"],"left":["a","x"],"right":["x","b"]}
  self.exact=[["direct"],["left","right"]]
  self.cert=make_certificate(self.records,"a","b",self.exact)
 def test_complete_within_declared_finite_domain(self):
  r=verify_certificate(self.cert);self.assertEqual(r["status"],"COMPLETE");self.assertFalse(r["world_complete"])
 def test_missing_minimal_route_is_incomplete(self):self.assertEqual(verify_certificate(make_certificate(self.records,"a","b",[["direct"]]))["status"],"INCOMPLETE")
 def test_invalid_support_id_is_incomplete(self):self.assertEqual(verify_certificate(make_certificate(self.records,"a","b",[["ghost"]]))["status"],"INCOMPLETE")
 def test_nonminimal_support_is_incomplete(self):self.assertEqual(verify_certificate(make_certificate(self.records,"a","b",[["direct"],["direct","left"]]))["status"],"INCOMPLETE")
 def test_duplicate_support_is_incomplete(self):self.assertEqual(verify_certificate(make_certificate(self.records,"a","b",[["direct"],["direct"],["left","right"]]))["status"],"INCOMPLETE")
 def test_duplicate_source_records_are_distinct_supports(self):
  r={"s1":["a","b"],"s2":["a","b"]};self.assertEqual(verify_certificate(make_certificate(r,"a","b",[["s1"],["s2"]]))["supports"],[["s1"],["s2"]])
 def test_unsupported_rules_unknown(self):self.assertEqual(verify_certificate(make_certificate(self.records,"a","b",self.exact,rules="arbitrary_rules_v9"))["status"],"UNKNOWN")
 def test_ambiguous_domain_unknown(self):self.assertEqual(verify_certificate(make_certificate(self.records,"a","b",self.exact,domain_label=""))["status"],"UNKNOWN")
 def test_missing_or_corrupt_certificate_unknown(self):
  self.assertEqual(verify_certificate(None)["status"],"UNKNOWN");c=copy.deepcopy(self.cert);c["claimed_supports"]=[["direct"]];self.assertEqual(verify_certificate(c)["status"],"UNKNOWN")
 def test_enumerator_early_stop_unknown(self):self.assertEqual(verify_certificate(make_certificate(self.records,"a","b",self.exact,enumeration_complete=False))["status"],"UNKNOWN")
 def test_access_budget_exhaustion_unknown(self):self.assertEqual(verify_certificate(self.cert,access_budget_exhausted=True)["status"],"UNKNOWN")
 def test_repeated_record_inside_support_is_invalid(self):self.assertEqual(verify_certificate(make_certificate(self.records,"a","b",[["direct","direct"],["left","right"]]))["status"],"INCOMPLETE")
 def test_budget_or_scale_limit_unknown(self):
  r={f"r{i}":[f"n{i}",f"n{i+1}"] for i in range(17)};c=make_certificate(r,"n0","n17",[[f"r{i}" for i in range(17)]])
  self.assertEqual(verify_certificate(c,max_records=16)["status"],"UNKNOWN")
 def test_valid_trusted_attestation_mechanism_b(self):
  key=b"test-only-trust-root-key-not-for-production";c=copy.deepcopy(self.cert);c["completeness_attestation"]=make_completeness_attestation(self.records,c["domain_label"],key)
  c["certificate_sha256"]=digest({k:v for k,v in c.items() if k!="certificate_sha256"})
  self.assertEqual(verify_certificate(c,trusted_issuer_key=key,require_trusted_attestation=True)["status"],"COMPLETE")
 def test_forged_attestation_unknown(self):
  key=b"trust-root";c=copy.deepcopy(self.cert);c["completeness_attestation"]=make_completeness_attestation(self.records,c["domain_label"],b"attacker-key")
  c["certificate_sha256"]=digest({k:v for k,v in c.items() if k!="certificate_sha256"})
  self.assertEqual(verify_certificate(c,trusted_issuer_key=key,require_trusted_attestation=True)["status"],"UNKNOWN")
 def test_hash_is_not_completeness_attestation(self):self.assertEqual(verify_certificate(self.cert,require_trusted_attestation=True)["status"],"UNKNOWN")
 def test_scope_mismatch_in_trusted_attestation_unknown(self):
  key=b"trust-root";c=copy.deepcopy(self.cert);c["completeness_attestation"]=make_completeness_attestation(self.records,"other-scope",key)
  c["certificate_sha256"]=digest({k:v for k,v in c.items() if k!="certificate_sha256"})
  self.assertEqual(verify_certificate(c,trusted_issuer_key=key,require_trusted_attestation=True)["status"],"UNKNOWN")
 def test_no_supporting_route_can_be_complete_in_closed_domain(self):
  r=verify_certificate(make_certificate({"noise":["x","y"]},"a","b",[]));self.assertEqual(r["status"],"COMPLETE");self.assertEqual(r["supports"],[])
 def test_reflexive_query_needs_nonempty_cycle(self):
  records={"ab":["a","b"],"ba":["b","a"]};self.assertEqual(exhaustive_minimal_supports(records,"a","a"),[["ab","ba"]])
  self.assertEqual(verify_certificate(make_certificate(records,"a","a",[["ab","ba"]]))["status"],"COMPLETE")
if __name__=="__main__":unittest.main(verbosity=2)

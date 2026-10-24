import unittest,math
from evidence_platform.protocol_r3.statistics import bootstrap,fixed_statistic
from evidence_platform.protocol_r3.statistics_diagnostics import intervals,bootstrap_draws,missing_bounds,signed_null_p
class FollowupStatisticsTests(unittest.TestCase):
 def rows(self):return [dict(task=f'{h}{f}{i}',family=f'{h}{f}',stratum=h,difference=d) for h,f,n,d in [('h1','a',1,1),('h1','b',3,0),('h2','c',2,0),('h2','d',4,1)] for i in range(n)]
 def test_fast_draws_match_original_percentile_same_rng(self):
  rows=self.rows();a=bootstrap(rows,199,17);b=intervals(rows,199,17)
  self.assertAlmostEqual(a['lower'],b['percentile_current'][0]);self.assertAlmostEqual(a['upper'],b['percentile_current'][1])
 def test_missing_and_incomplete_not_complete_case_formal_point(self):
  r=[{'difference':.3,'truth_complete':True},{'difference':None,'truth_complete':True},{'difference':.9,'truth_complete':False}]
  x=missing_bounds(r);self.assertEqual(x['unknown'],2);self.assertIsNone(x['confirmatory_point']);self.assertAlmostEqual(x['identification_interval'][0],-1.7/3)
 def test_candidate_bounds_and_hand_p(self):
  rows=[dict(task='a',family='a',stratum='h',difference=.2),dict(task='b',family='b',stratum='h',difference=.4)]
  x=intervals(rows,99,7);self.assertEqual(x['bounded_Hoeffding_candidate'],[-1.,1.]);self.assertGreaterEqual(x['CR1_t_welch_candidate'][1],.3)
  self.assertEqual(signed_null_p(rows,99,7)['p'],.5)
 def test_one_family_per_layer_t_interval_unavailable(self):
  rows=[dict(task='a',family='a',stratum='h1',difference=.2),dict(task='b',family='b',stratum='h2',difference=.4)]
  self.assertIsNone(intervals(rows,99,7)['CR1_t_welch_candidate'])

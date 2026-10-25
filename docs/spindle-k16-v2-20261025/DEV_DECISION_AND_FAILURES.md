# 失败与拒绝记录

主方法运行无HARNESS_FAILED。离线取证复现脚本首次比较Counter整数键和JSON字符串键，触发AssertionError；原forensics-reproduction.txt保留。对比较双方做JSON规范化后统计完全一致，原取证和实验分数不改。

四项合法候选均未通过运行前保留条件；无公平轮两项仅诊断，不擅自转正。不存在为提高得分挑重跑、删任务或改真值。

{
  "first_stage": {
    "selected": "spindle_rank_aware_v1",
    "scope": "DEVELOPMENT_ONLY",
    "candidates": [
      {
        "method": "spindle_best_rank_v2",
        "K16_SR": 0.9346776483953423,
        "K16_delta_vs_v1": -0.005935813689292746,
        "K4_delta": -0.04513395815582695,
        "K8_delta": -0.09624159803086246,
        "worst_low_budget_subgroup_delta": -0.5222222222222221,
        "eligible_by_frozen_rule": false,
        "K16_query_ratio": 1.0124763705103972,
        "K16_acquisition_time_ratio": 1.0116457081197605
      },
      {
        "method": "spindle_capped_rrf_v2",
        "K16_SR": 0.940613462084635,
        "K16_delta_vs_v1": 0.0,
        "K4_delta": 0.0,
        "K8_delta": 0.0,
        "worst_low_budget_subgroup_delta": 0.0,
        "eligible_by_frozen_rule": false,
        "K16_query_ratio": 1.0,
        "K16_acquisition_time_ratio": 1.004632929887554
      },
      {
        "method": "spindle_overlap_rrf_v2",
        "K16_SR": 0.940613462084635,
        "K16_delta_vs_v1": 0.0,
        "K4_delta": 0.0,
        "K8_delta": 0.0,
        "worst_low_budget_subgroup_delta": 0.0,
        "eligible_by_frozen_rule": false,
        "K16_query_ratio": 1.0,
        "K16_acquisition_time_ratio": 1.008543135002583
      }
    ],
    "diagnostic_no_fair_methods_not_eligible": [
      "spindle_rrf_no_fair_diagnostic_v2",
      "spindle_best_no_fair_diagnostic_v2"
    ],
    "no_new_heldout_runs": true,
    "no_population_inference": true
  },
  "age_extension": {
    "selected": "spindle_rank_aware_v1",
    "scope": "DEVELOPMENT_ONLY",
    "candidates": [
      {
        "method": "spindle_age_fair_v2",
        "K16_SR": 0.9237621887721291,
        "K16_delta_vs_v1": -0.01685127331250591,
        "K4_delta": -0.010953327653128841,
        "K8_delta": -0.030881378396288905,
        "worst_low_budget_subgroup_delta": -0.10106382978723405,
        "eligible_by_frozen_rule": false,
        "K16_query_ratio": 1.0031505986137366,
        "K16_acquisition_time_ratio": 1.0072326054045015
      }
    ],
    "diagnostic_no_fair_methods_not_eligible": [],
    "no_new_heldout_runs": true,
    "no_population_inference": true
  }
}

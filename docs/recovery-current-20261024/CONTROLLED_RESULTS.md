# 实际新保留结果（不是全协议确认性结果）

预先固定主参考层（48任务，K16）：Spindle搜索SR=1.0000，Recursive=1.0000，固定任务宏平均差=0.0000。该主比较没有观察到纺锤体覆盖优势；不能把辅助层或低预算的有利结果替换为主结论。两者均达到饱和，说明这一主预算/结构层区分能力不足，而非证明两种方法在所有任务中等价。这不是显著性结论，也不证明超过原生强论文系统。

{
  "planned": 36000,
  "recorded": 36000,
  "states": {
    "EXECUTED": 35055,
    "INCOMPATIBLE_YEN_PAID_GRAPH_DOMAIN": 795,
    "BLOCKED_UNKNOWN_TIME": 150
  },
  "proofs": 41638,
  "executed_all_independently_replayed": true,
  "heldout_tasks": 240,
  "heldout_families": 80,
  "primary_tasks": 48,
  "complete_positive_tasks": 170,
  "whole_protocol_complete": false
}

| cohort | method | K | planned_eligible | executed | SR | proof_SR | ER | opened |
|---|---|---|---|---|---|---|---|---|
| all_complete_positive | association | 16 | 170 | 170 | 0.5417 | 0.5417 | 0.7471 | 10.7647 |
| all_complete_positive | bfs_observed | 16 | 170 | 170 | 0.6510 | 0.6510 | 0.8114 | 13.9412 |
| all_complete_positive | bm25 | 16 | 170 | 170 | 0.2318 | 0.2318 | 0.5623 | 11.1059 |
| all_complete_positive | direct | 16 | 170 | 170 | 0.2318 | 0.2318 | 0.5623 | 11.1059 |
| all_complete_positive | paid_fca | 16 | 170 | 170 | 0.2318 | 0.0000 | 0.5623 | 11.1059 |
| all_complete_positive | paid_yen | 16 | 170 | 60 | 1.0000 | 1.0000 | 1.0000 | 11.0333 |
| all_complete_positive | rank_best | 16 | 170 | 170 | 0.9377 | 0.9377 | 0.9784 | 13.9412 |
| all_complete_positive | recursive | 16 | 170 | 170 | 0.8175 | 0.8175 | 0.9276 | 13.9412 |
| all_complete_positive | rrf_public | 16 | 170 | 170 | 0.2318 | 0.2318 | 0.5623 | 11.1059 |
| all_complete_positive | spindle | 16 | 170 | 170 | 0.8812 | 0.8812 | 0.9592 | 13.9412 |
| primary_noncopy_multiroute | association | 16 | 48 | 48 | 0.8429 | 0.8429 | 0.9436 | 10.1042 |
| primary_noncopy_multiroute | bfs_observed | 16 | 48 | 48 | 1.0000 | 1.0000 | 1.0000 | 10.9583 |
| primary_noncopy_multiroute | bm25 | 16 | 48 | 48 | 0.4267 | 0.4267 | 0.6253 | 6.8542 |
| primary_noncopy_multiroute | direct | 16 | 48 | 48 | 0.4267 | 0.4267 | 0.6253 | 6.8542 |
| primary_noncopy_multiroute | paid_fca | 16 | 48 | 48 | 0.4267 | 0.0000 | 0.6253 | 6.8542 |
| primary_noncopy_multiroute | paid_yen | 16 | 48 | 48 | 1.0000 | 1.0000 | 1.0000 | 10.9583 |
| primary_noncopy_multiroute | rank_best | 16 | 48 | 48 | 1.0000 | 1.0000 | 1.0000 | 10.9583 |
| primary_noncopy_multiroute | recursive | 16 | 48 | 48 | 1.0000 | 1.0000 | 1.0000 | 10.9583 |
| primary_noncopy_multiroute | rrf_public | 16 | 48 | 48 | 0.4267 | 0.4267 | 0.6253 | 6.8542 |
| primary_noncopy_multiroute | spindle | 16 | 48 | 48 | 1.0000 | 1.0000 | 1.0000 | 10.9583 |

表内覆盖指标为0—1的小数，乘100即百分比；all_complete_positive为全部完整正例，primary_noncopy_multiroute为预先固定的无副本多路线主参考层。所有方法/预算完整表在analysis/SUMMARY.csv；每任务状态表、实际日志、证明与来源俱全。Yen全体层仅报告其适用子集，不与全体直接排名。

| cohort | comparison | metric | tasks | difference | resampling_stability_lower | resampling_stability_upper |
|---|---|---|---|---|---|---|
| all_complete_positive | spindle-minus-recursive | SR | 170 | 0.0637 | 0.0320 | 0.0967 |
| all_complete_positive | spindle-minus-recursive | proof_SR | 170 | 0.0637 | 0.0320 | 0.0967 |
| all_complete_positive | spindle-minus-rank_best | SR | 170 | -0.0565 | -0.0874 | -0.0263 |
| all_complete_positive | spindle-minus-rank_best | proof_SR | 170 | -0.0565 | -0.0874 | -0.0263 |
| all_complete_positive | spindle-minus-bfs_observed | SR | 170 | 0.2302 | 0.1964 | 0.2638 |
| all_complete_positive | spindle-minus-bfs_observed | proof_SR | 170 | 0.2302 | 0.1964 | 0.2638 |
| primary_noncopy_multiroute | spindle-minus-recursive | SR | 48 | 0.0000 | 0.0000 | 0.0000 |
| primary_noncopy_multiroute | spindle-minus-recursive | proof_SR | 48 | 0.0000 | 0.0000 | 0.0000 |
| primary_noncopy_multiroute | spindle-minus-rank_best | SR | 48 | 0.0000 | 0.0000 | 0.0000 |
| primary_noncopy_multiroute | spindle-minus-rank_best | proof_SR | 48 | 0.0000 | 0.0000 | 0.0000 |
| primary_noncopy_multiroute | spindle-minus-bfs_observed | SR | 48 | 0.0000 | 0.0000 | 0.0000 |
| primary_noncopy_multiroute | spindle-minus-bfs_observed | proof_SR | 48 | 0.0000 | 0.0000 | 0.0000 |

上述界限是描述性重采样稳定性结果；formal_CI/p/Holm均为null，不能据此宣布统计显著。

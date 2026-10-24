# 统计配置与限制

FROZEN_RUN_PLAN.json在保留成绩前固定K16主、五档预算、SR主/ER与来源/成本辅、三对照及search/proof共6项Holm族；家族完整捆绑，层权重固定原适用任务n_h/n。Bootstrap候选10000、MC候选100000、seed20261022承接原STATISTICS_PLAN，精确p=b/M、MC=(b+1)/(B+1)。

本轮先固定有限新benchmark的描述性比较，未伪造全协议冻结。无符号交换性依据不输出正式p；去同构拒绝抽样的总体独立性不自动成立。种子0用于确定性方法，未把三次相同结果冒充独立随机样本；完整原随机矩阵仍不能称已完成。

已知DGP校准实际结果：
```json
{
  "known_DGP": "zero mean Gaussian cluster plus within-family noise, clipped bounds",
  "trials": 100,
  "covered": 90,
  "coverage": 0.9,
  "bootstrap_per_trial": 199,
  "formal_bootstrap_candidate": 10000,
  "seed": 2026102420,
  "automatic_PASS": false,
  "reason": "no invented acceptance threshold; does not certify graph sampling or sign-exchangeability",
  "seconds": 3.9204018240000096
}
```

100次仅覆盖90次，不把这个不利结果包装为校准PASS。采用199次开发重采样没有替换原10000候选；没有据此暗改协议统计方法/阈值。新结果可给固定任务配对差与明确标注的重采样稳定性界限，不当成已校准CI或显著性证据。缺失、未知真值、方法失败与不兼容各自保留状态，不以丢弃失败提高均值。

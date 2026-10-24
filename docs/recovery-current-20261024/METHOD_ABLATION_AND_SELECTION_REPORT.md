# 消融与选择

新保留成绩前固定28个已有搜索配置及FCA/Yen，保留原版Spindle/Recursive，不以保留分数选择最终版本。包括bridge、方向、强制略过某次访问、停止nav4/nav8/entity8、cache/novelty调度、节流/组合/hub等。强制略过访问是诊断干预，不声称在线知道该访问价值。

相同预算覆盖与相同覆盖成本分开。早停省打开数必须同时检查漏检；非参考来源不是自动无用，可能提供必要导航。表中每项变体和全部K都报告，不仅保留胜出项；未经开发/校准验证并冻结的候选不授予确认性创新地位。

历史开发表新派生版本有REPLACEMENT_MAPPING.json，旧缺尾NA保留。新家族没有重新使用旧32任务，旧开发差异仅来自单长链时不扩大成普遍优势。新结果以analysis/SUMMARY.csv为准，所有不利结果同样列出。

实际K64里程碑（A/B只供事后评价，不能给在线停止器）：
```json
[
  {
    "method": "spindle",
    "positive_tasks": 170,
    "A_reached": 170,
    "B_reached": 170,
    "mean_A_on_reached": 8.729411764705882,
    "mean_B_on_reached": 11.523529411764706,
    "mean_C": 16.105882352941176,
    "mean_B_to_C_on_reached": 4.58235294117647,
    "mean_nonreference_body_opens": 10.541176470588235
  },
  {
    "method": "recursive",
    "positive_tasks": 170,
    "A_reached": 170,
    "B_reached": 170,
    "mean_A_on_reached": 9.864705882352942,
    "mean_B_on_reached": 12.51764705882353,
    "mean_C": 16.105882352941176,
    "mean_B_to_C_on_reached": 3.588235294117647,
    "mean_nonreference_body_opens": 10.541176470588235
  }
]
```
非参考正文访问只是观察分类，不自动证明可以删除该动作。

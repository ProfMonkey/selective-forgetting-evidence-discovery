# 新数据核查

{
  "tasks": 1200,
  "families": 400,
  "split_tasks": {
    "development": 720,
    "calibration": 240,
    "heldout": 240
  },
  "family_cross_split": 0,
  "N_each_corpus": 10000,
  "corpora": 5,
  "complete_targets": 1196,
  "unknown_time_targets": 4,
  "scalar_exhaustive_vs_antichain_checks": 2392,
  "all_agree": true,
  "family_IID_certified": false,
  "scope": "controlled authored graph frame, not natural gold"
}

五个10000条语料与1200任务是不同计数；400家族每个3变体，开发720/校准240/保留240，同家族不跨划分。角色保持去同构在成绩前进行；不同拓扑不自动证明超总体IID。真值由独立标量子集穷举生成，后与反链组装核对。每任务上下文隔离，噪声实体只连接一边且不与核心重叠，不能新增目标路线。

包含多路线、共享边、分支、alias、inverse、多事实正文、副本、循环、时间不交、正反冲突、负例及未知时间。核心7节点至多12规范事实，不宣称包含任意超长链或自然语言歧义金标准；旧10/16/18/20长链压力任务继续保留为开发证据，未改名为新保留任务。

来源为本项目生成的显式结构化事实，不虚构外部自然来源或AI独立金标准。完整原语料/事实/来源/route/hash/split在new-benchmark；本轮没有自然语言模型审核调用，历史21项审核按原版本保留。原计划自然语言部分未删除，未裁定仍是总体门禁限制。

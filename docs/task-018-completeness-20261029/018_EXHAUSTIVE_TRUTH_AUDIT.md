# 018_EXHAUSTIVE_TRUTH_AUDIT — 独立穷举结果

独立 oracle 位于 research/task-018/finite_oracle.py，不导入生产 generator、oracle、path_truth 或 verifier。对每个记录子集从原始事实重新做闭包，枚举所有有效子集并按严格包含关系最小化；记录级支持与事实级路线分开。这里枚举有限支持子集，不枚举可能无限多种形状的语法 proof tree，也不声称实现全部待批 D01 规则组合。

## 实际执行

环境：Python 3.13.5、Linux x86_64、标准库。命令：cd research/task-018 && python -m unittest -v；python run_audit.py > ../RESULTS.json。17 项测试全部通过；原始测试输出在 research/TEST_RUN.txt，机器结果在 research/RESULTS.json。

|检查|结果|
|---|---:|
|3 节点有向图（含自环）|512|
|每图非反身目标|6|
|图—目标组合|3,072|
|子集—目标检查|118,098|
|子集穷举与简单路径枚举差异|0|
|独立重建模板|12/12 PASS|
|单元测试|17/17 PASS|

模板包括 direct、multi_hop、multi_end、alternative、redundant、false_meeting、same_name、alias、reverse、cycle、contradiction、missing。测试覆盖重复来源、共享中间事实、alias 链、合取、包含极小不等于最短、逆关系、转换、时间拼接/缺口、未知时间、情境和正反冲突。

## 真值边界

生产 oracle.py 在不超过 12 个事实/记录时使用子集穷举；超过限制时转到只支持单目标 link、有限已知时间区间、link 传递且无 inverse/conversion/interval-coverage 的 path_truth.py，越界失败关闭。生成器 task_block 手写支持模板；validate 只检查 gold_memory_ids 与 supports 并集一致，不能证明支持有效、最小或完整。

最小反例：若事实同时含直接支持 {direct} 和路径 {left,right}，只登记 direct 仍会通过并集检查，但真值不完整。这证明 validator 条件不足，不证明当前 12 个模板实际漏路线。私有仓库无法本地克隆且 CI 被禁止，所以没有直接执行生产 generate()；模板结果不冒充完整生产数据集的端到端核验。

历史事件日志的限制见 018_HISTORY_LOG_AUDIT.md：当前 Git tree 没有原始确认 events.jsonl 或四个 raw confirmation ZIP，故历史数据只做了摘要/哈希级审计。

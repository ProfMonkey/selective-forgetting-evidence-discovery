# 018_EXHAUSTIVE_TRUTH_AUDIT — 独立穷举结果

## 方法与边界

research/task-018/finite_oracle.py 是 stdlib-only 独立 oracle，不导入生产 generator、oracle、path_truth 或 verifier。对每个选定记录子集从原始事实重新做闭包，再枚举全部有效子集并按严格包含关系最小化。事实级支持族与记录级支持族分别计算。

这里穷举的是有限支持子集，不是递归规则下所有语法 proof tree；后者可能有无限多种形状。该 oracle 实现明确的有限规则片段，不声称覆盖待批 D01 的所有组合。

## 实际结果

环境：Python 3.13.5，Linux x86_64，标准库，无网络依赖。

命令：
    cd research/task-018
    python -m unittest -v
    python run_audit.py > ../RESULTS.json

17 项 unittest 全部通过。完整输出在 research/TEST_RUN.txt，机器结果在 research/RESULTS.json。

| 检查 | 结果 |
|---|---:|
| 3 节点有向图（含自环） | 512 |
| 每图非反身有序目标 | 6 |
| 图—目标组合 | 3,072 |
| 子集—目标检查 | 118,098 |
| 子集穷举 vs. 简单路径枚举 | 0 差异 |
| 独立重建的生成器模板 | 12/12 PASS |
| 单元测试 | 17/17 PASS |

模板覆盖 direct、multi_hop、multi_end、alternative、redundant、false_meeting、same_name、alias、reverse、cycle、contradiction、missing；每个 fixture 额外包含 4 条无关记录。额外测试覆盖重复来源、共享中间事实、alias 链、合取、包含极小非最短、逆关系、转换、时间边界、未知时间、情境、正反冲突。

## 反例与结论

最小反例见 research/task-018/counterexamples.json。truth 若只保存 {direct}，而事实域还包含 a→x、x→b，则完整最小支持族是 { {direct}, {left,right} }。生产 validate 的并集一致性检查仍会通过，但这只是验证器能力不足的证据，不是当前模板错误的证据。

重要限制：私有仓库无法在本地运行生产 generate()；GitHub Actions 明确禁止。因此我们静态阅读源码并独立重建 12 个模板进行语义检查，没有把结果冒充完整生产数据集的直接端到端核验。尚未覆盖自然语言抽取、所有 D01 规则组合、所有多事实/时间/alias 组合以及大规模真值全量重算。

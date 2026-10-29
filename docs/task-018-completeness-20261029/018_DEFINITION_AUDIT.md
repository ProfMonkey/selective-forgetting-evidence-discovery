# 018_DEFINITION_AUDIT — 定义追溯与实现边界

审计基准：d7af8b31c24a95bb07521088850827cc16cd3f10；父提交：78ba6a359c9c0ab5b7630ea147e9735c5f21be23。

## 结论

D01-R00 与 R01–R16 仍是待正式批准草案。010 只明确批准了“包含关系最小”方向；015、016-r3 明确说明，同意将 16 条规则纳入草案不等于正式批准规则包或冻结整体协议。

最小支持是包含关系极小，不是全局最短。记录级支持 G_id 与规范事实路线 H 分开计算；同一事实的不同来源不会自动创造新事实路线，但来源 ID 仍用于访问和审计。正向证明有效、参考域内支持族完整、底层世界完整是三个不同谓词。

## 文件与代码版本

| 对象 | 固定 blob SHA | 审计作用 |
|---|---|---|
| evidence/protocols/010.txt | cd294c34b1f4f1527ba88f9b84c01a5e41cc5d1e | 已批准原则、待定事项；P055 记录级包含极小 |
| evidence/protocols/011.txt | ea4004a5e0813f5abd486630d722f84c539355a9 | 规则细化、ID/事实/来源区分、真值方案 |
| evidence/protocols/014.txt | b04b481e70e7b9bef6236525af3a53006d749bd4 | D01-R00 与 R01–R16；P004 明确待正式批准 |
| evidence/protocols/015.txt | 236f1a2f53a6be85725de31aca8ecd78c2c590b0 | D01 形式化核查、D02 路线定义仍待批 |
| evidence/protocols/016-r3.md | 94ce5935c51a0c48a5c39207660407341aac165e | AP 状态、冻结阻塞项 |
| src/evidence_platform/generator.py | 66b1c2af1cb770523053425b935f0bfc2d135af3 | 12 类硬编码模板；validate 的语义检查边界 |
| src/evidence_platform/protocol_r3/core.py | 3346befe05ae9e6ae8776e19bfec285f1daf40de | Fact/Rules、闭包、时间、alias |
| src/evidence_platform/protocol_r3/oracle.py | 82c89538a56c0c77cdf144a8d29d1f1331414824 | ≤12 小核心的标量闭包和子集穷举 |
| src/evidence_platform/protocol_r3/path_truth.py | 57bd910457de48aa4ca3f440e191071b628bb719 | 受限路径枚举器 |
| src/evidence_platform/protocol_r3/evaluation.py | 1cee298bc9565e9a92f6b65c06f4bf604343442e | proof 核验、SR/ER |
| src/evidence_platform/protocol_r3/provenance_metrics.py | 0f1f996a06feae16281016d6c94252deeac7797c | ID、事实、来源、proof 分开计分 |

## R00–R16 追溯摘要

| 规则 | 草案约束 | 实现/测试 | 主要边界 |
|---|---|---|---|
| R00 | 固定并公开规则/版本 | Rules fingerprint；proof rule fingerprint | 哈希一致不证明语料完整 |
| R01 | 显式、有限、单调 | core.py、oracle.py | 不是一般自然语言推理 |
| R02 | 合取子目标全部满足 | oracle.entails；test_10_interval_and_conjunction | 不能平均子目标成功率 |
| R03 | 传递按关系类型授权 | Rules.transitive；test_01_type | 通用 link 不自动传递 |
| R04 | 逆关系显式声明 | unary；test_11_inverse_conversion | 不等于反驳命题 |
| R05 | alias 显式且有来源 | consequences；test_03_alias、test_R05_necessary_alias | alias 来源必须计入证明 |
| R06 | 关系转换显式声明 | unary；test_11_inverse_conversion | 不允许凭图连通推导 |
| R07 | 目标时点有效期 | Fact.covers、test_09_time | 时间精度/时区需固定 |
| R08 | 区间完整覆盖 | R08 proof 检查、区间测试 | 左闭右开、拼接语义必须统一 |
| R09 | 未知时间不默认全时段 | time_kind unknown、test_09_time | 缺失时间不等于 timeless |
| R10 | 支持非空、有来源 | 子集从 size=1 开始、test_13_cycle_empty | 有来源的非空循环与空路径不同 |
| R11 | 循环不能自证 | SOURCE 叶、test_R11_no_circular_self_proof | 图有环不等于 proof 无效 |
| R12 | 正反分开推导 | polarity、support_state、test_12_conflict | 缺少正向不自动成为反向 |
| R13 | 目标歧义显式保存 | pipeline alternatives、歧义测试 | 不能事后挑有利解释 |
| R14 | 记录级包含极小 | minimal_record_supports、test_02_sources | 依赖规则单调性 |
| R15 | 记录最小性/事实路线分开 | 两个 oracle API、test_proof_minimality_separate_and_no_salvage | 副本会影响 ID 口径，不自动增加路线 |
| R16 | 来源、跨度、规则链可追溯 | source_for_fact、UNEXPOSED_PREMISE 检查 | 全量跨度追溯依赖 receipt/log 接口 |

## 真值生成器审计发现

generator.py 的 task_block 直接写入 supports；validate 检查哈希、split、对齐、任务数，以及 gold_memory_ids 是否等于 supports 的并集。它不会重新证明每个支持有效、包含极小、无遗漏或没有错误合并。

反例见 research/task-018/counterexamples.json：目标 a link b 同时有直接支持 {direct} 和路径支持 {left,right}。只登记 direct 的 truth 仍会通过“gold IDs 等于支持并集”检查。该反例证明 validator 条件不足，不证明现有 12 个模板实际漏路线。

oracle.py 对不超过 12 个事实/记录使用穷举。超过限制时转入 path_truth.py；后者只支持单目标、link、有已知有限时间区间、link 传递且无 inverse/conversion/interval-coverage 的窄域，越界会失败关闭。不能把它说成全 D01 规则包的通用完备求解器。

evaluation.coverage 依赖外部 reference_routes 和 truth_complete 声明；helper 本身不证明真值完整。小核心 oracle 的正确性也不证明底层语料完整。

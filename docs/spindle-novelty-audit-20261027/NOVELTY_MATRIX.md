# 创新性对照矩阵与正式任务定义

结论：目前最有价值的是可审计的问题/评价平台，而非一个已被强证据证明优于现有文献的新搜索算法。以下“候选贡献”只表示值得继续验证，不代表已确立首创性。论文编号与准确链接见 [文献审计](LITERATURE_REVIEW.md)。

## 以真实代码为准

固定源码版本 `78ba6a359c9c0ab5b7630ea147e9735c5f21be23`。入口：

- [术语契约](https://github.com/ProfMonkey/selective-forgetting-evidence-discovery/blob/78ba6a359c9c0ab5b7630ea147e9735c5f21be23/src/evidence_platform/contracts/terminology.md)。
- [边界调度](https://github.com/ProfMonkey/selective-forgetting-evidence-discovery/blob/78ba6a359c9c0ab5b7630ea147e9735c5f21be23/src/evidence_platform/methods/spindle_scheduling_v3.py)：`observed_boundary_states`、图/查询 revision、1.5 对 1.0 权重、RRF 常数 60、每 4 次 fairness。
- [v1](https://github.com/ProfMonkey/selective-forgetting-evidence-discovery/blob/78ba6a359c9c0ab5b7630ea147e9735c5f21be23/src/evidence_platform/methods/spindle_rank_aware.py)、[Rank-best 与协议基线](https://github.com/ProfMonkey/selective-forgetting-evidence-discovery/blob/78ba6a359c9c0ab5b7630ea147e9735c5f21be23/src/evidence_platform/protocol_r3/baselines.py)。
- [访问契约](https://github.com/ProfMonkey/selective-forgetting-evidence-discovery/blob/78ba6a359c9c0ab5b7630ea147e9735c5f21be23/src/evidence_platform/protocol_r3/access.py)、[评价](https://github.com/ProfMonkey/selective-forgetting-evidence-discovery/blob/78ba6a359c9c0ab5b7630ea147e9735c5f21be23/src/evidence_platform/protocol_r3/evaluation.py)、[来源指标](https://github.com/ProfMonkey/selective-forgetting-evidence-discovery/blob/78ba6a359c9c0ab5b7630ea147e9735c5f21be23/src/evidence_platform/protocol_r3/provenance_metrics.py)。

[源码绑定清单](../../evidence/spindle-novelty-audit-20261027/SOURCE_READ_BINDING.json) 记录 17 个读取对象：16 个与最新 Git blob 一致；本地旧 `witness.py` 不同，差异为 capture 的可选性能 flush，外部验证函数 `audit_external` 与最新版本 AST 相同。这里没有把不一致伪装成一致，也没有重新执行旧策略来替代原始日志。

## 正式评价单位

给定目标 q，令 R⁺(q) 是满足类型、时间、上下文和极性规则、可推出 q 的**包含极小事实键集合**的完整参考族；O 是运行中实际暴露的事实。E 是所有参考支持集的并集。

`ER = |O ∩ E| / |E|`。

`SR = (1 / |R⁺|) Σ[F∈R⁺] 1[F ⊆ O 且 entails(F,q)]`。

SR 是完整路线的覆盖比例，既不是“发现任意一条即可”，也不是“只有全部找到才得 1 分”的二值指标。空集、不完整真值与未知状态必须按协议处理为 NA，不能计作失败或满分。参考外有效证明触发 `UNJUDGED_VALID_PENDING_REFERENCE_UPDATE`，不能直接当错误。

例如参考族为 `{ {a,b}, {a,c} }`，O₁={a,b} 与 O₂={b,c} 的 ER 同为 2/3，但 SR 分别为 1/2 和 0。该区别解释为什么单路优化目标不足以**保证**全部替代支持被发现；它不证明所有多路径方法一定失败。ToG、MDR、BGR 已经处理多个路径，必须比较其实际目标与停止规则。

路线按事实集合去重，不按遍历顺序数路径；同一事实的多个来源副本不自动形成不同事实路线。因此事实 SR=100% 不能推断所有来源记录已找到，更不能推断删除已完成。

## 逐项矩阵

| 类别 | 本项目实际内容 | 已覆盖的直接先例 | 判断 | 当前证据与缺口 |
|---|---|---|---|---|
| 平台/协议 | 部分观察、唯一正文访问 K、查询权限、证明验证、原始事件和外部签名链 | 受限检索、可追溯证据、L22 行为审计；通用日志技术 | 有用的集成与可复现资产；候选研究贡献 | 真实代码与历史运行支持契约执行；尚缺自然任务和外部用户验证 |
| 方法 | 双端点种子与观察图边界优先 | L08 BGR、L12 双向搜索、L02/03 图导航 | 一项具体启发式，非首次双向搜索 | 边界由已观察事实构造而非完整图；没有完备/最优/预算近似证明 |
| 方法 | RRF 跨分支融合及 1.5 权重 | L11 RRF；L07/L13 覆盖调度 | 已有组件的组合；不足以独立支撑强创新 | 同状态评分重算说明局部选序原因；确认 K16 联合主要区间跨 0 |
| 方法 | fairness、分页、去重正文计费 | 标准调度与检索工程 | 实现/访问公平性，不是新搜索理论 | 必须保留；不能把公共评估器加速算成搜索相对优势 |
| 任务/指标 | 完整最小支持族覆盖 SR 与事实 ER 分离 | L23 多证据组、L10 完整 gold chain、L15 来源代数、L16 resilience | 特定访问模型下的评价契约可能有价值；并非发明证据集 | 需要严格对照已有组召回、真值枚举完整性与来源副本维度 |
| 任务/指标 | K 为实际暴露的去重正文数量，而非最终 reader top-k | L01 已有固定段落预算；L07 节点预算 | 更明确的预算口径，非首次预算检索 | 查询、索引、token 长度不由 K 覆盖；不能宣称完整计算成本统一 |
| 图记忆 | 图更新、alias、共享事实、来源记录 | L04–06；当前 HippoRAG 来源感知 delete；L19 | 已有充分先例 | 尚无证明本项目记忆维护机制更强 |
| 遗忘 | 搜索支持路线，作为删除前证据发现 | L15–18、L20 GraphSU、L21 GONE、L22 | 前置发现研究；没有可靠遗忘结果 | 未执行完整删除、效用保持、反向/多跳攻击及参数泄漏评估 |
| 实验工程 | frozen manifest、家族去重、审计签名、故障保留、运行优化 | 实验可复现实践 | 工程可信度，不能替代科学贡献 | 已有独立确认与恢复证据；合成生成器外推有限 |

## 边界优先到底与双向搜索差在哪里

经典双向搜索通常在给定图上以距离/启发值调度两端扩展，以找一条最短路为目标，具备相应理论假设。本项目知道目标两端，图却只随正文打开逐渐揭示；`observed_boundary_states` 根据观察图的两端可达信息为查询标记边界，影响候选的加权融合，并不等于搜索已知全图上的最短路径。它也不是严格 MM 的替代实现。这个访问模型差异值得研究，但“已知两端”本身也是相对开放域 QA 的优势，应在论文中明示。

## 为什么 K 有价值但还不够

实际不可逆正文暴露适合隐私审计或昂贵证据读取，唯一正文计费可以防止重复收费。为比较离线全图 RAG，必须分别声明 L/D/S 等访问轨道、索引构建和检索元数据可见范围。将原生全图方法强行剥夺其图再称胜利不公平；给予本方法免费图结构却给对照计费也不公平。正文长度、查询/分页、LLM token、离线索引成本应另报，不能拿相同 K 当作相同总资源。

## 与真正选择性遗忘的距离

已知全部最小支持集时，使目标不再可导出可转化为命中这些支持集的问题，但必须考虑来源副本、共享事实保留、索引/缓存/摘要/参数残留及规则推导。L15/16 已有理论基础，L20/21 已做实际遗忘。当前实验只证实预算内发现了多少证据，没有证明删除成功、保留效用或模型分布等价。有限 K 下，两个尚未读取部分不同的数据库可产生完全相同观察，其中一个仍藏有支持路线；没有索引完整性或封闭世界假设，就不能签发无条件“已找齐”证书。签名证明记录未被篡改，不证明未见数据不存在。

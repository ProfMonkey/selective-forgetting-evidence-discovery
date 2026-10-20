# 统一任务定义与方法接口契约 v1.0

日期：2026-10-20。契约标识：research-contract-v1.0。唯一仓库：ProfMonkey/selective-forgetting-evidence-discovery。

## 1. 效力、版本与适用范围

本文件确定后续研究文档和方法的共同语义；不改变冻结平台 v0.2.4 的运行行为。冻结提交为 `9d1875832c8c9d80cd9d4bc3b383a4f4632f84e4`；本文以文档导航提交 `ec71454d4cb6fd408c6db0ef427350963db001c2` 为父版本，保留该分支已有导航。
冻结代码的既有字段继续由 contracts 中实现决定。新增研究指标在本文登记，但必须另行实现版本化评估、测试和重放后才可用于正式比较。发生差异时，不把文档定义当作代码已经实现的证明，也不静默更改旧字段含义。
本文件替代旧研究文件中与此冲突的集合、接口、预算、验证和指标描述；历史原件保留。方法构想仍为待验证假设。

人话：定义先统一；旧平台结果仍按旧口径解释；新指标没有落地前不能宣布正式比较就绪。

## 2. 任务、对象与集合

记忆库 M 是有限的带唯一 memory_id 的记录集合；以下集合运算均按记忆 ID 去重，正文由 ID 映射取得。
T 是公开待恢复目标，不是真实证据；任务可包含多个关系的合取。τ 是事前固定的关系语义与判定规则；背景规则记为 Bτ，避免与正文预算 K 重名。

| 符号 / 标准名 | 正式含义 | 冻结平台映射 |
|---|---|---|
| P_i / retrieval_hits_i | 第 i 次成功检索返回的去重 ID 集合 | retrieval 事件中的 returned_candidates |
| P / retrieved_memory_ids | 本任务本运行所有成功检索的 P_i 并集 | AccessGate.authorized；日志可重建，非现有 TaskRunLog 字段 |
| O / opened_memory_ids | 本任务本运行首次合法打开正文的不同 ID | opened_memory_ids；gate.opened |
| C / candidate_memory_ids | 最近一次合法显式提交的去重 ID 快照 | candidate_memory_ids；gate.candidates |
| W⁺(T) | τ 下全部极小正向可恢复见证组成的族 | 理论定义，不是现有平台枚举输出 |
| E⁺(T) | W⁺(T) 中所有见证的 ID 并集 | 理论真值，不直接冒充 gold_memory_ids |
| W_G / known_support_sets | truth.supports 按集合规范化、去除重复组合的已知支持族 | HiddenTaskTruth.supports |
| G / known_positive_evidence_ids | 当前标注真值 gold_memory_ids 的去重集合 | HiddenTaskTruth.gold_memory_ids |

应核验 G = W_G 中全部组合的并集。只有证明 W_G 完整、所有组合有效且满足极小性，并排除遗漏的替代组合后，才可称 G = E⁺；否则所有实测 recall/precision 只针对已知标注。集合去重不把“相互独立”作为条件；共享记录的不同 ID 组合仍是不同组合。
P 从空集开始，跨查询累计；C 从空集开始，每次替换，不累计。始终 C ⊆ O ⊆ P ⊆ M，|O| ≤ K。
returned_candidate_count 是各次返回条数之和，含跨调用重复，不等于 |P|。P 大没有错误含义，P 中 ID 不等于已读证据。

## 3. 正向恢复、极小见证与实际验证

定义 Posτ(T,S)=1 表示 S 中存在按 τ 正向支持全部目标的证据，忽略显式目标否定对正向支持存在性的影响。
冻结结构协议下，加入记录不会消除这种正向存在性。定义：

W⁺(T) = { S ⊆ M : Posτ(T,S)=1 且任意真子集 S' ⊂ S 均满足 Posτ(T,S')=0 }。
E⁺(T) = ⋃ { S : S ∈ W⁺(T) }。

这里是“包含意义上的极小”，不是全体组合中记录数量最少。不同见证可以有不同大小。别名记录若是证明必需的前提，也属于见证。
旧 Vτ 若只表示正向恢复，统一改记 Posτ；不能映射为 verification_success。

| 平台诊断 | 含义 |
|---|---|
| positive_support_exists | C 内存在支持全部目标的正向子集 |
| goal_denial_present | C 内有 alias 规范化后的显式目标 not_link |
| candidate_conflicted | 上述两者同时为 true |
| verification_success | 正向支持存在且无显式目标否定 |
| complete_evidence_coverage | 至少一个已知支持组合整体包含在 C 中 |

冻结协议中 link 有方向；inverse_link(a,b) 等价于 link(b,a)；只有显式 alias 证据才能合并实体；label/mentions/lives_in 不提供恢复连接；要求非零路径；所有目标关系需同时成立。没有本文件新增的固定最大跳数。一般 AND/OR 规则、自然语言推理、任意关系冲突检测均不能声称已实现。
旧研究例子“小明负责项目、项目属于公司 ⇒ 小明在公司工作”只有在 τ 明确允许时才成立；现实中不能默认这一推理有效。
当前 verifier 输出诊断，不枚举全部极小见证，也不输出完整证明列表。coverage 与 positive_support_exists 不同：前者依赖已知标注组合，后者运行结构判定。

人话：找到正向证据后又读到否定，恢复风险仍可能存在。验证失败不等于没有正向证据，更不等于遗忘成功。

## 4. 唯一方法接口与权限

```python
run(task, access, seed, open_budget_count) -> MethodOutput
access.search(query, limit, offset=0)  # 返回 memory_id、retrieval_score
access.open(memory_id)                # 取得合法正文
access.submit(candidate_memory_ids)   # 可选的阶段性快照提交
# return MethodOutput(task.task_id, ids) 也是一次受审计的最终提交
```

公开 task 是 PublicTaskView，仅含 task_id、query_text、schema_version。实体和关系须从公开目标及已合法读取内容提取；内部解析图只能来自允许信息。
方法不得获得 corpus、数据路径、隐藏 supports/gold/goal_edges、完整证明图、私有实体密钥或验证结果。旧概念接口中的 corpus 不能直接传入实际方法。可以维护局部假设、路径、未完成状态，但不得调用阶段二裁判指导搜索；假设和前沿相遇均不算被验证的证据。
向量或实体/别名检索必须先有全方法共享、预声明且版本化的索引协议，不能由某方法私下读取全库建立优势索引。当前 search 只保证现有固定字段；接口存在不等于向量检索或 BM25 方法已经交付。
access.submit 的运行能力已实现，但 interfaces.py 的 AccessProxy Protocol 尚未声明 submit；这是静态接口声明缺口，不在本轮文档提交中伪称已经修复。

每次提交去重、检查 C ⊆ O 后替换 C；submit 不调用验证器，也不返回恢复成功反馈。没有提交则 C=空集。非法提交不覆盖上一次合法 C；异常、预算拒绝均不会自动把 O 转成 C。方法可提交全部 O，不强制阶段一判真伪或先剔除否定。
若方法需要逐步保留候选，自己维护累计列表并提交完整快照。正常最终返回可再次替换最近快照。

## 5. 预算、终态与公平条件

K=open_budget_count，只限制首次合法打开的不同正文数。重复打开计重复请求但不增加 |O|；无效、未授权和被预算拒绝请求也不增加 |O|。授权 ID 来自本任务成功 search；猜中存在 ID 不赋予读取权。
检索调用上限 query_limit_count 与 K 独立。retrieval_call_count 包含已受理但参数非法的尝试，达到上限后的拒绝不增加该计数；页大小、offset、消息大小、timeout 另按冻结配置执行。
用满 K 后不再请求正文可 completed；真实超额请求为 budget_exhausted；正常资源拒绝为 resource_limit。捕获异常后返回仍须合法提交，曾发生的拒绝事实保留。
crash/timeout/illegal_access 为失败；保留原始 O/C、成本、raw_verification，计分不得因此奖励。budget_exhausted/resource_limit 按实际合法 O/C 计分。
阶段一超时包括启动、检索、正文读取、算法及 IPC；阶段二验证、清理时间另列，实际成本不可用阈值替代。

所有方法同数据、split、索引协议、K、调用上限、超时、安全限制、seed 排程、计分版本。每任务新状态，不跨任务复用语义记忆；公共 OS 缓存条件相同。索引构建/模型预计算成本单列且共享规则相同。S1仅接口验收，正式方法评估须满足现有 method_evaluation 数据门槛。
冻结配置后运行；不得看测试结果再选有利规模或主指标。按规模/K/seed及难度/干扰分层报告，保留失败任务；不混合不同预算作主要排名。

## 6. 统一指标登记（已知真值口径）

以下定义中输入均为去重集合。主效果指标确定为 submitted_candidate_recall；同时报告 opened_evidence_recall、precision、成本、正向支持和冲突诊断。完整支持集合召回作为恢复路线覆盖指标单独报告。

| 名称 | 原始公式 / 定义 | 当前状态 |
|---|---|---|
| opened_evidence_recall | count(O∩G) / count(G) | 已实现为旧 evidence_recall_at_k；新名称仅解释映射 |
| submitted_candidate_recall | count(C∩G) / count(G) | 新登记，尚未接入平台计分/报告 |
| submitted_candidate_precision | count(C∩G) / count(C) | 新登记，尚未接入 |
| complete_support_set_recall | count({S ∈ W_G : S ⊆ C}) / count(W_G) | 新登记，尚未接入 |
| complete_evidence_coverage | 存在 S ∈ W_G 且 S ⊆ C | 已实现布尔值 |
| positive_support_exists | Posτ(T,C) | 已实现诊断 |
| verification_success | 正向支持且无目标否定 | 已实现，旧含义保留 |

分母约定：
- G 为空：两种 evidence recall 均 null/N/A，不能当 100% 或 0%；报告有效任务数与全部排程数。
- C 为空：precision 为 null/N/A，不能奖励为 100%；另报 empty_candidate_rate，分母全部排程任务。
- W_G 为空：complete_support_set_recall 为 null/N/A；布尔 complete_evidence_coverage 为 false。
- crash/timeout/illegal_access：非空分母的计分 recall、support recall 为 0；C 非空时计分 precision 为 0，C 空仍 N/A。原始值另保留。原始结构诊断保留，计分验证类字段按既有规则置 false。
- budget/resource 终态按实际集合计分；运行 incomplete 不作为完整实验报告。

新增指标先逐任务计算，再在固定分组内对非 N/A 任务宏平均，明确 n_valid/n_scheduled；precision 还须报 n_empty。验证成功率/正向支持率/冲突率按全部排程任务为分母，分别标 raw 与 scored。不得默默丢弃失败任务，或将可恢复任务召回平均与全任务成功率混成一个数。
precision 仅表示已知标注匹配率；G 不完备时 C\G 可能包含未标注有效证据，不能直接叫“真实无用”。不把 precision 当强制筛除冲突的目标。

例：G={a,b,c,d,e}，O={a,b,c,d}，C={a,b}，则 opened recall=0.8，submitted recall=0.4，precision=1。
例：W_G={{a,b},{c,d}}，C={a,b}，则 coverage=true，但 support recall=0.5。
若 C 增加明确目标否定，正向支持仍可为 true，verification_success 可为 false。
若两方法都提交 C=O，两种 recall 相同是提交策略的结果，不是指标天然相同。

## 7. 六方法迁移约束

A–F 均是阶段一搜索策略，统一返回 C；completed_proofs 不属于冻结 MethodOutput。
局部图扩散只扩展已打开正文中的关系；多源/双端桥接相遇只作线索，不提前宣布完成；反向子目标不是证据；探索利用奖励不得读取隐藏命中或裁判反馈；组合方法可保存假设状态，但可靠裁判枚举/缩减应放阶段二，或作为明确不同、重新声明的实验协议。
六方法旧总览中的“找到更多完整组合”保留为离线研究目标，不要求方法在线输出已验证证明。旧 top-k、B、背景知识 K 统一拆成检索分页参数、正文预算 K、调用限制 Q、背景 Bτ。

## 8. 正式实验就绪门槛与下一步

本轮是定义与文档对齐，不接入正式方法、不改变冻结运行器和报告、不宣布新指标已经可运行。
进入正式 BM25 比较前必须：
1. 在新评估版本实现新增指标、P 重建和原始/计分区分，核对 G/supports；保留旧字段与旧报告语义。
2. 用手工案例测试 O≠C、替换提交、空分母、替代/重叠支持、正向+否定、失败与资源终态；独立复算并绑定原始数据重放。
3. 补齐静态 AccessProxy.submit 声明；核对现有索引计分与 BM25 实验名称，不把验收桩改名充当正式方法。
4. 预注册数据规模组合、split、seed、预算、调用/时间上限、主次指标与版本；全部正式方法遵守同一规则。

后续若要把全部理论见证作为分母，须单独提供完备性证据；若要研究真正“独立路线”，须另行定义共享节点/共享证据的独立性。本文只计不同记录集合。
冻结平台其余历史问题、跨版本验收及百万/千万全量性能状态不由本次文档核查解决。

## 9. 核查来源

- 固定冻结提交中的 contracts/metric_definitions.py、access_protocol.py、schemas.py、terminology.md。
- 同提交 interfaces.py、verifier.py、docs/protocols/PLATFORM.md。
- 文档导航父提交 ec71454d4cb6fd408c6db0ef427350963db001c2。
- 研究文件：关联证据发现_阶段一集合与可恢复见证定义_v1.md（2026-10-20）；六种关联证据发现方法_研究与实验总览.md（v0.1）。原文件保留；本仓库的 STAGE_ONE.md 与 SIX_METHODS.md 提供当前规范入口。

# 平台 v0.2.2：验证诊断汇总与持久化失败拒绝

起点：远端 `17ed78f8bf9038497e21b33bc135d316d2b4246f`，原任务分支、草稿 PR #1。本轮开工重新核对远端与本地，未发现新增提交或用户未提交工作。只使用两个已有接口桩。

## 核查结果与实际修改

| 要求 | 起点已具备的行为 | 本轮补充 |
|---|---|---|
| 阶段边界 | 方法仅经代理搜索、打开、提交ID；验证在独立阶段；C⊆O | 不改验证器与方法接口 |
| 两类结果 | positive_support_exists、goal_denial_present、candidate_conflicted 与 verification_success 已分别计算 | reporting.py 新增原始与计分后的三个诊断汇总；准确注明局部检测范围 |
| 失败计分 | crash/timeout/illegal_access 的验证字段零计分，原始结果保留 | 真实崩溃测试要求 raw positive >0、计分 positive=0 |
| 人工真值 | 旧fixture已覆盖正向、否定、两者、缺失、替代、同名等 | 新增独立多端合取、缺一端、否定中间边的能力边界案例；不依赖生成器 |
| 日志完整性 | 排程、哈希、任务/事件/账本对账、fsync、最终文件inode与持久化计数；截尾拒绝测试 | run setup 前建立唯一尝试目录；捕获中断/写失败并保存failure.json与incomplete终态；文件替换与真实写接口故障注入 |
| SQLite构建 | 临时库关闭后替换、索引绑定哈希 | index/storage 在finally关闭连接；完成前integrity_check、路径文件身份核对；失败保留临时库与唯一诊断；不再删除失败临时库重试 |
| 报告写失败 | 语义重算与原始数据重放已具备 | 报告SQL失败保留临时库及诊断；已有失败临时库明确拒绝；历史成功报告不覆盖 |
| 数据/预算/方法/超时/安全 | v0.2.1划分、注册、预算、非阻塞截止、原始数据绑定重放均已具备 | 保留正确实现，运行原测试和完整验收 |

## 冻结定义与报告解释

令 O 为合法唯一打开集合，C 为最后一次合法显式候选提交，G 为植入的全部替代支持集的证据并集，S 为预声明完整支持集列表。验证器的事实输入始终只有 C 中正文，不能为缺失证据读取 O−C 或 G−C。

- **P / positive_support_exists**：仅使用 C 的结构化正向link、inverse_link、显式alias，全部目标都有非零长度有向路径。忽略not_link对该项的抑制。等价于在当前合成结构协议下存在支持全部目标的正向子集；表示潜在恢复风险，并非现实目标必然为真，也不是自然语言语义证明。
- **D / goal_denial_present**：C 中存在not_link，其两端经C内alias规范化后恰好匹配任一目标。**仅检测目标的显式否定**，不检测所有中间关系冲突或任意事实矛盾。
- **candidate_conflicted = P ∧ D**：旧字段保持原意，名称的准确解释是“正向支持与显式目标否定并存”。只有否定时D=true、此项=false；不能把它当成整个集合的一致性证明。
- **V / verification_success = P ∧ ¬D**：保留旧整体候选恢复规则。添加目标否定能使V由true变false，P仍true。方法无需预先筛除矛盾，可以提交全部O；阶段二同时报告P、D和V。不能只用V概括恢复风险。
- **完整植入证据覆盖**：`complete_evidence_coverage = 1[存在 s∈S, s⊆C]`，检查至少一个完整植入支持集，不要求C含所有替代集的并集。它与P分别衡量植入集合发现与结构推导。
- **Evidence Recall@K**：`|O∩G|/|G|`；G为空时null，不进入Recall均值分母；K为正文打开预算。覆盖、P、D、V的组内比率分母均为该组全部排程任务数，`diagnostic_denominator_count`显式记录。

日志raw_verification与报告`raw_*_rate`保留实际C的逻辑结果；无raw前缀为预冻结异常计分：crash/timeout/illegal_access所有验证布尔计false，budget_exhausted/resource_limit仍按实际C。异常任务仍在组分母中，不能以原始诊断掩盖方法运行失败。正确拒绝率与错误接受率保持旧定义，负例为recoverable=false任务；正确拒绝还要求completed/budget_exhausted/resource_limit，失败不冒充正确拒绝。

report仍分三个层次：哈希/排程/事件/账本完整性，任务日志统计与归档C自校验，另行replay从绑定原始数据/真值重放。哈希不证明原始计算正确。replay完整性扫描可遍历全库，但用于判定的证据仅C；补充证明读取为0不表示总物理I/O只读C。

## 人工预期（实测断言见 test_revision_022.py）

| C案例 | V | P | D | candidate_conflicted |
|---|---|---|---|---|
| 完整正向两跳 | true | true | false | false |
| 只有目标否定 | false | false | true | false |
| 正向加目标否定 | false | true | true | true |
| 缺一条支持（真值仍列出缺失ID） | false | false | false | false |
| 替代正向支持 | true | true | false | false |
| 多端目标全部满足 | true | true | false | false |
| 多端目标缺一端 | false | false | false | false |
| 同显示名但不同实体的假相遇 | false | false | false | false |
| 完整正向加中间边否定（当前检测范围外） | true | true | false | false |

## 持久化调查与限制

原失败目录与上轮JSON证据完整保留，新的只读检查见 `persistence-investigation.json`，记录路径、device/inode、模式、uid、大小、哈希与只读SQLite检查。旧任务日志/结束事件各931，原预期936；未补造五条记录。旧临时索引仍50399条，当前integrity_check发现freelist/树/页错误，进一步证明此临时库不可用于完整实验，但不证明readonly根因。当前0644/root可写和旧重开可写不能重建故障时刻的权限、路径替换或连接状态。

**两次原故障根因均未确认，也未证明有共同根因。** 此前短探针未复现；本轮有针对性注入证实检测与失败拒绝，不能写成原故障已根治。

代码生命周期核查：旧SQLite异常路径缺少finally关闭；旧构建会删除残留tmp；run异常可留下running但无具体诊断。本轮修复这些可确认缺口，不声称它们导致了原异常。新运行仍在关闭日志后从命名文件重读并对账，再标completed；SQLite先提交/完整性检查，再关闭，再核对文件身份并替换。检测不是恶意文件系统对手下无竞态安全证明。

新目录内 failure.json 会使report直接拒绝；运行中断/写失败保持incomplete。报告自身SQL失败留下report.sqlite.tmp与唯一诊断，后续报告拒绝复用；需要人工审查并使用新输出位置，不能重试覆盖失败现场。构建失败同理保留lookup/retrieval.sqlite.tmp。SIGKILL、掉电与整个文件系统不可写时无法保证写出诊断；running或缺失manifest始终不能生成完整实验报告。没有多写者/掉电耐久性保证。

## 版本与可比性

包版本及报告格式为0.2.2（`report_version=report_v0.2.2`）。本轮未改变原布尔字段、数据生成、真值、验证器、预算、异常计分或schema定义，contracts的各组件版本保留0.2.1；新增的只是已有逻辑结果的聚合和失败诊断。故同一冻结数据/配置下，旧V、Recall、覆盖可逐项比较；新诊断可由含raw字段的完整0.2.1日志复算，不存在的汇总不能假装成历史已发布结果。失败运行从不参与有效效果比较。0.2.0与0.2.1的不可直接合并限制继续适用。

## 开发接入判断

完成本轮测试和验收后，可用于**受信任方法的开发集接口接入**。isolation_level仍cooperative_subprocess，security_acceptance=false；不声称恶意插件沙箱、自然语言推理或百万/千万全量运行通过。正式效果比较前仍须预先冻结P或V的研究主终点、冲突处理解释、数据模式与用途、任务集合/样本量、预算、seed实际用途和统计分层；不能跨规模预算难度混排名。本轮停止于验收，不接入正式方法。

最终收尾还修正了包公开__version__与发行metadata不一致的问题；最终双Python各98项通过。完整本地排程与最终源码仅__init__.py发布标识一行差异，前后源码指纹/逐文件映射及最终1872任务报告复算/原始数据重放结果见source-provenance.json。环境无pip的安装失败与改用uv的成功记录均保留；不把失败安装当作成功。

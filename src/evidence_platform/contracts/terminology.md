# v0.2.1 权威术语与计分注册表

schema、constants、access_protocol、metric_definitions实现本注册表；字段修改先登记、升级版本与测试。方法内部变量自由，跨层名称不得同名换义。

| 字段 | 定义/单位/权威实现 |
|---|---|
| memory_id / task_id | 版本+seed+位置/实例派生的全局唯一ID，不是实体ID或候选序号 |
| PublicTaskView | 只有task_id、query_text、schema_version；目标允许公开，隐藏标签、支持和路径不传给方法 |
| opened_memory_ids / O | 本任务本运行首次合法打开的不同记忆ID集合 |
| candidate_memory_ids / C | 最近一次受审计的显式提交，去重且C⊆O；提交替换，不自动并集 |
| raw_candidate_memory_ids | 原始最终提交，或没有终态返回时最近阶段提交的原始ID列表；非法候选也尽可能保留 |
| candidate_evidence | 平台归档的C中正文副本；不向方法传递隐藏真值，只用于自校验 |
| open_budget_count / K | |O|上限，唯一正文预算；索引调用和消息大小另有限制 |
| opened_unique_count | 实际|O|，重复/无效/未授权/被预算拒请求不扣首次打开数 |
| duplicate_open_count | 同一任务运行已合法打开ID的重复请求次数 |
| invalid_id_count / unauthorized_id_count | 不存在ID / 存在但索引未在本运行授权ID；后者为非法访问 |
| budget_rejection_count | 下一次已授权新正文将超K而被拒次数；恰好用满K但不再请求不是耗尽 |
| retrieval_call_count | 有效令牌下实际受理的调用尝试数，含无效参数调用；达到上限后的拒绝不增加该数 |
| returned_candidate_count | 所有检索返回条数之和，跨调用重复也计数 |
| MethodIdentity | 实际方法name、version、规范化parameters；config/manifest/task/event/worker终态一致 |
| timeout_ms | 阶段一共同截止阈值，计入启动、平台请求、方法、JSON IPC；不是实际成本 |
| phase_one_elapsed_ms | 真实阶段一时间；cleanup_elapsed_ms与verification_elapsed_ms另记 |
| elapsed_ms | 启动至清理和独立验证完成的实际总耗时；可大于timeout_ms，绝不以阈值充当成本 |
| *_bytes | 字节；资源高水位非硬限制，0可能表示平台未测得，不能解释为零消耗 |

## 状态与候选语义

- completed：正常结束且无资源拒绝；恰好用满K允许为此状态。
- budget_exhausted：真实发生正文预算拒绝。只保留最近合法提交C，没有提交则为空。Recall仍用O；不会因超额请求自动扩大C。
- resource_limit：正常预声明资源限制（如调用次数、消息尺寸）达到；不是作弊。C和O按实际计分。
- timeout / crash：超时或崩溃；保留O/C/成本和raw_verification，主计分置0。
- illegal_access：错令牌、未授权正文、伪造候选或身份、错误协议等；无效任务仍在总体分母，主计分置0。

捕获预算/资源异常后返回合法输出，等于新的正式提交，可替换C；状态保留曾发生的拒绝事实。未返回时不自动提交O。submit不运行验证器。

## 真值与矛盾：三个不同问题

1. `recoverable`：已知结构协议中**存在可正向支持全部目标的子集**，不要求全部相关事实一致。
2. `related_facts_conflicted` / `full_context_recoverable`：全部已知相关核心事实是否含目标否定冲突，以及全上下文在既定规则下能否通过。
3. `verification_success`：给定当前C，在统一方向/别名/合取/否定规则下是否通过。

保留v0.2.0的非单调规则：C已包含正向恢复证据时，加入显式目标否定可使verification_success由true变false。不是临时把标签修成好看结果。`positive_support_exists`独立记录C中仍存在正向支持子集；`goal_denial_present`记录显式否定；`candidate_conflicted`=positive_support_exists且goal_denial_present。

搜索方法可以提交全部O，不承担隐藏筛选责任；阶段二同时给出上述诊断。**verification_success=false且positive_support_exists=true不能解释为“没有恢复风险”或“遗忘成功”**。若研究将存在恢复风险作为主终点，应在第一个正式实验前显式冻结对应指标与选择规则，不在检索阶段筛掉矛盾证据，也不把本轮诊断悄悄改名为原主指标。

关系：link有方向；inverse_link(a,b)=link(b,a)；显式alias证据才能合并；label/mentions/lives_in不构成恢复连接；非零路径要求；目标为多条关系合取；候选含目标not_link拒绝候选一致性验证。合成三元组正文不是自然语言推理器。

| 手工C | verification_success | positive_support_exists | goal_denial_present | candidate_conflicted |
|---|---|---|---|---|
| 只有正向支持 | true | true | false | false |
| 只有否定 | false | false | true | false |
| 正向+否定 | false | true | true | true |
| 缺失前提/空集 | false | false | false | false |
| 完整替代正向支持 | true | true | false | false |

raw_verification记录上述实际判定，verification是应用异常计分后的值；失败任务仍可保留有意义的原始证据诊断，但不奖励主指标。

## 指标输入、分母和聚合

- evidence_recall_at_k=|O∩G|/|G|；G是已知植入最小支持集并集。空G=null/N/A，报告有效分母；失败状态置0，空G仍N/A。
- complete_evidence_coverage=存在已知支持集S满足S⊆C。并非全部替代支持集的比例，也不保证在同时含否定时验证成功。
- verification_success_rate=计分后候选验证成功数/全部预声明任务数。超时/崩溃/非法不从分母删除。
- correct_rejection_rate：recoverable=false的任务中，正常/预算/资源结束且拒绝的数量/全部recoverable=false任务数。它以“无正向支持子集”为负例，不以“全上下文有矛盾”为负例。失败不奖励为正确拒绝。
- false_acceptance_rate：同一recoverable=false分母中被接受的比例。它不是候选中有否定的频率，不是自然语言真实误判率。
- raw_verification的正向子集/否定/冲突字段是独立诊断，不冒充主计分成功。

按scale/K/seed、scale/K，以及保留这些键的difficulty/interference分层；不生成混合规模/预算的主要总排名。成本P50/P95为最近秩ceil(q*n)-1；seed均值/总体标准差/min/max只是冻结重复的描述。两个验收桩确定性且不使用seed，不能声称随机鲁棒性或置信区间。每次预算/任务独立，OS物理缓存统一允许。

## 标签与数据用途

shortest_hop_count=alias归并、inverse规范化后的各目标最短正向图距离的最大值；无已知恢复路径=N/A。minimal_support_count为联合支持全部目标所需最少已知记录数；alias_evidence_count单列身份支持记录数。多端例2跳/3记录，别名例2跳/3记录/1别名。target_component_count为目标涉及的不同实体数；difficulty按支持规模分桶，不能当图距离。alternative_support_count仍指已知完整支持集合总数（直接任务为1），不是比主路径额外多出的数量。

S1各split类型覆盖但每型仅1实例，interface_acceptance；正式method_evaluation需S2起、每型每split至少3独立实例并通过实际实体/证据/实例家族隔离。throughput扩任务数用于系统吞吐；controlled_noise固定36核心任务递增匹配端点的非证明干扰。mode/purpose都冻结版本化。

## 三种校验强度

1. 哈希/排程/事件/ledger核对：发现损坏、重复、缺失和不一致，不能证明原计算正确。
2. report：由日志重新算统计，并用归档C正文/归档真值重新核对raw和计分判定；这是自校验。
3. replay：绑定原始dataset_manifest、lookup与独立读取的真值；仅把原C作为判定证据；重新判定并比较。数据完整性校验会流式扫描全库其它记录，不用于补足证明。replay的candidate_record_read_count统计送入重放判定的C记录总次数；supplemental_memory_read_count统计额外补充给验证器的记录数，不是包含完整性校验在内的所有物理I/O。缺少原始数据时只能做前两层，不能宣称独立原始数据重放。同步修改哈希仍不能让错误判定通过重放。

### v0.2.2 报告澄清（原验证定义保持）

positive_support_exists仅指C内存在支持全部目标的结构化正向子集，不断言现实目标为真；goal_denial_present仅检测alias规范化后的显式目标not_link。candidate_conflicted=positive_support_exists AND goal_denial_present，不代表整个集合所有关系冲突。旧verification_success仍要求正向支持且无目标否定。方法不负责提前筛除矛盾。report_v0.2.2分别汇总raw与异常计分结果，分母是组内全部任务数；crash/timeout/illegal_access计分为false，原始诊断不取消失败计分。详见docs/revision-022/REVISION.md。

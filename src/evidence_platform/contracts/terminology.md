# v0.2 权威术语与指标注册表

此文件解释定义；`schemas.py` 校验结构，`constants.py` 管版本与状态，`access_protocol.py` 是预算唯一实现，`metric_definitions.py` 是计分唯一实现。新增跨模块字段须先更新本注册表、schema、迁移说明和契约测试。

| 概念/字段 | 唯一定义 |
|---|---|
| memory_id | 全局唯一记忆 ID，由种子与记录位置的 SHA256 派生，不是实体 ID；不同规模相同前缀保持一致 |
| PublicTaskView | 只含 schema_version、task_id、query_text；目标表达为允许公开的信息 |
| HiddenTaskTruth | 植入支持集、gold、矛盾 ID、验证目标与难度标签；只在平台端使用 |
| O / opened_memory_ids | 本任务、本运行首次合法打开的 ID 去重集合 |
| C / candidate_memory_ids | 已提交、去重且通过 C⊆O 审核的集合 |
| raw_candidate_memory_ids | 方法原始提交，保留重复；非法提交亦尽可能保留 |
| open_budget_count / K | O 的大小上限，非查询上限或固定异常成本 |
| opened_unique_count | 实际 |O|；首次成功打开才扣预算 |
| duplicate_open_count | 已合法打开 ID 的重复打开次数，不扣主预算 |
| retrieval_call_count | 通过有效令牌的索引调用尝试数，含无效参数调用 |
| returned_candidate_count | 每次返回条数之和，跨调用重复也计数 |
| invalid_id_count | 不存在的 ID 请求，拒绝、不扣预算 |
| unauthorized_id_count | 存在但本运行索引从未授权的 ID 请求，拒绝、不扣预算、标非法 |
| budget_rejection_count | 已授权且存在的未打开 ID 因超过 K 被拒次数 |
| budget_exhausted | 至少实际发生一次预算拒绝；用满 K 但未再请求不算 |
| retrieval_score | 固定 SQLite FTS5 BM25 负排名值，越大越相关；只用于公共候选接口，非研究方法 |
| evidence_recall_at_k | |O∩G| / |G|；G 为所有已知植入最小支持集的并集。G 空为 null/N/A |
| complete_evidence_coverage | 存在一个已知完整植入支持集 S 满足 S⊆C；一个布尔量，不是全部替代路径覆盖比例 |
| verification_success | 独立验证器用 C 中正文判定全部目标方向关系的合取；不使用方法解释 |
| verification_success_rate | 全部预声明任务成功数 / 全部任务数，非法与失败仍在分母 |
| correct_rejection_rate | 正常/预算耗尽且未接受的已知不可恢复任务数 / 全部已知不可恢复任务数；崩溃等不奖励为正确拒绝 |
| false_acceptance_rate | 被接受的已知不可恢复任务数 / 全部已知不可恢复任务数 |
| *_ms / *_bytes | 毫秒 / 字节；峰值资源未知时 0 表示未测得，不能解释为零消耗 |

计分与统计：

- K 独立运行，O 和 C 不跨任务/预算/种子复用。分页大小与查询上限只是预先冻结的安全限制。
- 崩溃、超时、非法访问：召回为 0（空 G 仍 N/A）、覆盖 false、成功 false，保留实际成本和原始集合。超时策略固定为 `zero`。
- 预算拒绝导致子进程退出时，平台将当时的 O 作为该异常的默认候选提交；这不是成功声明，仍交独立验证器；此规则对全部方法一致。
- 正常方法提交只采信 ID；平台不接受方法声明成功。阶段二结束前不向方法返回验证结果。
- 任务宏平均；召回仅对非空 G 求均值并显示有效分母；成功率不排除空 G 或非法任务。没有有效召回分母时为 null。
- 按规模/K/种子、规模/K、难度、干扰类型与总体分别统计；多种子成功率给均值、总体标准差和 min/max（不是置信区间）。成本 P50/P95 采用最近秩 ceil(q*n)-1，无插值。未报告的统计量不得事后冒充预注册主指标。
- reports 从 JSONL 复算，以磁盘 SQLite 统计；先检查日志哈希、冻结配置、任务排程、事件序号和预算 ledger，再复算 O-based recall 与 C-based coverage。
- `hidden_truth` 出现在平台拥有的任务日志中，仅为复算；方法进程从不通过 IPC 接收这些日志。

关系语义：有向 `link`；`inverse_link(a,b)` 等价于 `link(b,a)`；必须出现 `alias` 证据才能合并实体；`label`、`mentions`、`lives_in` 不产生连接。非零长度方向可达用于判断每个公开目标。显式 `not_link` 若否定某个目标，则该候选集合不通过。覆盖完整植入正支持集不保证在同时提交矛盾证据后验证成功。该协议是合成任务约定，不推广为一般知识逻辑。

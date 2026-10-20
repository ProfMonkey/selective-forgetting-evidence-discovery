# v0.1 → v0.2 迁移与变更

本轮以用户提供的两份校正版 v0.2 文件为权威。实际目标仓库为 `ProfMonkey/selective-forgetting-evidence-discovery`，不是旧 `echo-trace`；没有向旧仓库读写。目标仓库确实已有草稿 PR #1（经 API 核实，非假设），本轮沿用其任务分支 `work/platform-foundation-v0-1` 更新，不合并、关闭或强推。

保留 v0.1 源码与8个回归测试，代码移至 `evidence_platform.legacy`。旧手工样本与 `docs/plans/` 作为历史资料保留，不能覆盖本版协议。当前运行器不导入 legacy。

| v0.1 字段/行为 | v0.2 |
|---|---|
| Memory.id / Task.id | MemoryRecord.memory_id / PublicTaskView.task_id |
| unique_opened | BudgetLedger.opened_unique_count |
| query_count | retrieval_call_count |
| contributor_recall（候选集） | evidence_recall_at_k（合法打开集O） |
| found_any_proof / proof_coverage | verification_success / complete_evidence_coverage，后者明确是任意完整支持集覆盖布尔值 |
| public.json / truth.json 整体内存 | 分片JSONL + 磁盘lookup / FTS5 / 按需真值 |
| shared_project_same_id_v1 | 有向可达、合取、显式别名、逆关系、否定阻断的合成协议 |
| 1000/5000 | 五档正式规模，S1/S2/S3实际验收 |

这些是不同语义，不支持旧日志同名换义或旧结果直接横向比较。保留 legacy loader 明确读取 schema=1；v0.2 loader 拒绝旧版本。要迁移数据应显式重生成并冻结新实验，而非替换字段名称后冒充可比数据。

工程选择：Python 3.11；stdlib dataclass递归schema校验；JSONL分片；SQLite B树/FTS5；spawn+IPC合作执行；原子分片生成恢复；不提供实验运行恢复。严格OS隔离未达标如实报告，未以普通子进程替代安全结论。

提交方式：此工作环境的普通 Git HTTPS 没有可用认证，源码经已连接 GitHub API 从已确认目标分支取得；本地初始化了与远端来源对应的快照，再进行可测试修改。远端发布使用原任务分支最新提交为父提交，树/提交API提交并非强推。运行manifest的git_commit是本地工作提交，source_sha256提供源码内容指纹；与最终远端提交的映射见交付记录。没有声称本地快照具有完整远端历史。

# v0.2.0 → v0.2.1（本轮修正）

参考远端71e0a25，开始时重新核对PR #1仍为草稿、未合并，分支无新提交；本地无用户未提交改动。沿用该项目与原PR，不操作echo-trace。

数据/schema/访问/指标/索引/真值/验证器记录统一升到v0.2.1。新增数据模式与用途、实例覆盖/重叠审计、明确hop标签；旧checkpoint不能续接新生成器。旧数据与日志在原目录保留，不重写历史数字。

| 内容 | v0.2.0 | v0.2.1 |
|---|---|---|
| S1划分 | 每种只有1实例，各split类型不同 | 每种3独立实例，各split各1；仍是接口样本 |
| C预算异常 | 自动取全部O | 最近一次显式合法提交；未提交为空 |
| 查询调用上限 | illegal_access | resource_limit，真实越权另记 |
| 方法配置 | 只允许Dummy，运行器固定工厂 | 受控注册器：名称/版本/参数/实际身份核对 |
| 超时 | 父进程同步I/O可拖过deadline | 可终止I/O服务+非阻塞有界JSON；分开记录清理/验证耗时 |
| 复算 | recall/覆盖重算，成功布尔直接汇总 | 归档C自校验；另用原始数据/真值绑定重放 |
| 矛盾 | 存在正向子集为recoverable，但全C含否定会拒绝 | 保留此非单调verification语义；新增positive_support_exists、candidate_conflicted、goal_denial_present及全相关事实真值 |
| 规模解释 | 任务数与文件增长 | throughput明确仅吞吐；controlled_noise固定任务单独增加竞争 |

这不是旧结果的补标标签：数据分配、预算异常C与状态规则改变，不能与旧结果直接合并或横向排名。候选验证的基础关系语义保留；新增诊断不替换verification_success，不临时用“好看”的指标定义成功。

历史docs/acceptance与docs/examples/s1-review属于v0.2.0，当前schema拒绝，若需原样复算应使用参考提交；当前样例位于docs/revision-021/examples。新模式与字段先登记注册表，再由方法使用。

## 0.2.1 → 0.2.2

见[修正记录](revision-022/REVISION.md)。保留所有0.2.1组件协议与既有验证字段定义，新增report_v0.2.2原始/计分诊断汇总。相同数据配置的旧指标可逐项比较；失败运行不可并入有效结果。SQLite/报告残留tmp改为保留并拒绝自动复用；不要删除历史失败现场后原地重试，应使用新的输出目录。整盘不可写、SIGKILL与掉电不保证诊断落盘，未完成manifest仍拒绝报告。

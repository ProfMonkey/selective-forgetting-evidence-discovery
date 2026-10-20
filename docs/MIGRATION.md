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

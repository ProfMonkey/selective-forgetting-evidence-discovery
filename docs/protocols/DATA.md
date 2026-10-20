# v0.2.1 数据与恢复协议

生成器、数据、schema、truth与运行协议更新为v0.2.1；旧分片、checkpoint和结果保留，当前读取器明确拒绝旧版本，不做同名字段偷换。

## 划分、用途与泄漏审计

保留12种主要类型。第一个1000条块中每种有3个独立实例，按实例分到development/validation/heldout_test；后续每块每种新增1个实例，按类型/块轮换划分。S1每划分每种1个、S2每种每划分4个、S3每种每划分34个。任务数分别36、144、1224。

实例拥有独立实体命名空间、记忆ID和instance_family_id。非推理公共hub也按split分开，不让公共实体偷偷跨划分连接任务。抽象任务模板有意共享，用于各划分类型覆盖；不声称模板泛化验收。

`split_audit.json`包含split×task_type计数、缺失列表和警告；task/evidence/instance-family元数据重叠检查，并逐片读取结构化正文核对实体元数据、证据归属与实际跨split实体重叠。不能只检查task_id或相信生成器的实体清单。声明的实例家族只表达本生成协议中的关系，不证明所有外部来源都已无泄漏。

用途显式记录：interface_acceptance允许小样本；method_evaluation要求S2起、throughput模式、每主要类型每划分至少3个实例且无重叠。门槛不等于充分统计功效或论文级真实性。S1即使类型完整，仍因每种仅1个实例明确限制为验收样本。

## 两个不同生成模式

| mode | 核心任务 | 增大规模时改变什么 | 可以解释什么 |
|---|---|---|---|
| throughput | 每块增加任务；第1块补足3划分覆盖 | 全库/任务数/索引与日志工作量增加；固定任务局部结构基本不变 | 系统吞吐扩展；不能直接解释抗噪性 |
| controlled_noise | 固定第1块的36个核心任务、目标、支持与划分 | 单独增加含公开目标端点的非证明记录 | 可控词面候选竞争，不是自然语言同义/语义鲁棒性 |

mode与purpose都进入生成配置哈希/checkpoint/manifest。不同模式的噪声策略独立记录，不静默替换实验定义。`competition_audit.json`仅平台审计，测量公开目标端点匹配的实际文档数；该无限计数接口不暴露给方法。

结构化事实仍直接编码在正文中：`描述前缀 | [subject, relation, object]`。前缀中英变化不是真实同义改写。controlled_noise使用含端点的非证明文本，不能被验证器解释为新的link。没有扩展到真实自然语言数据工程。

## 标签

shortest_hop_count = 在显式alias归并、inverse规范化后，每个目标最短正向路径长度的最大值；不可恢复为N/A，绝不拿支持记录条数代替图跳数。minimal_support_count = 同时支持全部目标所需的最少已知记录数；alias_evidence_count单列别名支持记录数。

人工例：A→X→B 且 Z→B，最长最短路径2、联合最小支持3；A→X，X≡Y，Y→B，图跳数2、支持记录3、alias1。target_component_count为目标涉及的不同实体数。difficulty继续以支持规模分桶，不能解释为图距离。

recoverable仍是存在正向支持子集，不是全相关事实一致；related_facts_conflicted和full_context_recoverable单列，详见本轮语义说明。gold只涵盖已知植入支持，并不声称现实关联证据穷举。

## 分片和恢复

canonical JSONL分片（默认257条）、磁盘lookup/FTS5、流式校验与原子checkpoint沿用。checkpoint绑定新版本、模式、用途、规模、seed和分片大小；恢复前核对已提交片哈希、序号与计数，错误配置或篡改拒绝。写临时片→rename→flush/fsync的checkpoint临时文件→replace；不支持多写者并发，也不承诺全部文件系统断电元数据持久性。

S4/S5仅真实生成各前514条，验证分两次与一次写入2片的内容/状态一致并拒绝篡改；完整小样本恢复另测。没有百万/千万全量性能结论。manifest的任务清单与分片目录仍随规模增长，非严格常数内存；后端与服务进程启动成本须实测。

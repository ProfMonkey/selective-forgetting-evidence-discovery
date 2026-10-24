# 正式数据、真值与依赖审查

状态：研发收尾与审批材料。所有既有A/B和单项审批状态保留；D01规则包、D13和整体协议未冻结。新增建议未获批准，不启动正式数据或正式方法比较。

## 实际状态
正式task_ids=[]、generator_version=null、corpus_id_list=[]，这些不是生成失败后丢失的结果，而是正式样本/设计尚未批准且数据未生成。1200是候选总量，不是已完成数据。evidence-audit-v1实际重新验算五层配额：主结构160/160/320，压力64/64/128，结构OOD0/16/48，自然半真实30/30/60，公共多跳30/30/60，合计开发284/验证300/保留616。

这些配额只是待批设计。尚无正式family/core/source_event/depends_on目录，无法证明整族分配可满足全部精确层配额；不能用划分器存在替代可行性证书。复用20案例10k SQLite只用于开发，不将其塞进正式1200任务。

## 真实代码问题与修复
原dependency_components合并跨stratum依赖后未当场报错；新增先失败回归保存在dependency-first-failure.txt，本轮修复为CROSS_STRATUM_DEPENDENCY_REQUIRES_REVIEW。明确corpus_block冲突同样拒绝。缺失依赖ID拒绝，不从空依赖字段猜“无依赖”。同一family跨不同任务标签必须整族保留；layer作为次要标签不自动构成冲突，不能为了配额拆族。测试覆盖跨层标签但同主stratum的合法保留、跨真正block冲突和共享来源跨split。

新audit_formal_catalog要求task/family/core、source_event_ids、depends_on、stratum/layer/corpus、truth_complete/truth_version/data_hash/generator_version齐全。空目录BLOCKED，缺元数据BLOCKED；即使元数据通过，也仅叫METADATA_VALID，不叫真值完备认证。

## 新发现的待定实现约束
现有validate_no_leak还强制“整个corpus_id不得跨split”。010/011/016明确要求整族隔离与缓存隔离，但未找到同等明确的整库排他批准条款；同一背景语料含独立任务时，这比family隔离更强。它可能与现有逐层配额不兼容，目前目录为空不能断言一定矛盾。

本轮保留该旧函数，不偷偷放宽；也不把它冒充已批准研究规则。待定FUP-DATA：推荐主机制比较按family/core/source依赖隔离，允许共享固定L语料/索引但缓存逐运行隔离；另做预先声明的整库OOD/跨语料分析。备选是坚持整库排他，但必须联合设计语料分配与配额并重新证明可行。二者不能通过看测试分数来选。

## 真值边界
结构层完整参考需要冻结有限R、全部来源事实与alias/时间、穷举完成或独立可核查分解证书。超operations/time/proof保护线时标TRUNCATED/INCOMPLETE，保留难任务不删除；完整分母主召回NA，不用部分参考冒充全量。有效新路线不在参考族须保留unjudged_valid_pending与统一版本更新，而不是直接算假。自然语言、公开QA支持标注不是全部替代路线完整真值。

## 数据许可证已核查与仍缺项目
HotpotQA官网明确数据与处理Wikipedia为CC BY-SA4.0：https://hotpotqa.github.io/ 。MuSiQue官方README声明数据CC BY4.0、仓库LICENSE同类：https://github.com/StonyBrookNLP/musique 。这些许可事实不等于具体下载版本/派生数据/上游文本许可证全部审核完成；本轮没有下载这些正式数据。原Hotpot仓库LICENSE路径404不能被写成“无许可”，已改从正式项目主页核查；证据保存。

## 进入任务目录审批前的必需证据
1. 最终数量与层配额、所有种子命名空间及corpus/split政策；所有候选仍待定案。
2. 元数据任务清单、依赖闭包及跨split/跨block审计、配额整族分配可行性证书。
3. 语料来源/许可证/版本/hash，来源组及copy_group、规范事实与必要alias映射。
4. 逐任务正反路线/记录最小族、时间/情境、完备/截断状态、独立交叉核验与保护线。
5. 保留数据生成与访问授权；在此之前保留任务ID为空且正式门禁关闭。


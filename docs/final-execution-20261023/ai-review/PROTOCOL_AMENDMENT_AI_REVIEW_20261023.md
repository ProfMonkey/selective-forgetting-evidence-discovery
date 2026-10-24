# 撤销强制真人流程，启用透明AI证据审核

本轮为前瞻性协议修订、AI复核与开发验证。非正式算法比较，未冻结整个协议。历史材料原样保留。

## 已生效决定

**真人初审、第三真人裁决和真人摘要核验今后不属于R13/R16强制准入条件。** 用户本轮明确授权，来源原文完整副本`evidence/ai-review-20261023/EXECUTION_AUTHORIZATION.md` §0.1–0.3；不重复请求批准。实际历史人数仍0，不倒填，不将AI改称真人。撤销审核者类型要求，没有撤销歧义、来源、真值、权限、质量和统计门禁。

本轮增量协议`ai-evidence-review-1`，core.digest指纹`25666347060f27533e313506d5b59284bdc6e09cdd4b6355bb5e6604ea7f8bda`；实际文件字节hash另存AI_REVIEW_POLICY_HASH.json。010/011/014/015/016原件及旧gminus报告/门禁不修改。D01原始B、其余既定A、包含最小、alias成本、事实路线与来源身份、SR主ER辅、最小实际提交、正反分开、Gminus A及N/K等保持原选择，不把本修订记成整个协议正式批准。

## 旧→新准确映射

|旧依据/位置|旧要求/作用|前瞻性替代|历史处理|
|---|---|---|---|
|approved_operations.check_reviews，independent-review-1|两位不同reviewer_id、分歧第三人|新AIReviewRegistry，审查类型/来源/span/prompt/model/output/版本/pin及程序核验|旧函数仍仅供历史版本回放，不迁移旧记录为AI已通过|
|summary_receipts，independently_adjudicated_entailment|旧独立审核记录|ai_reviewed_entailment_v1与AI registry，合法来源/逐事实审查/确定性核验|AI政策活动时遇旧审核证书明确MIGRATE，不再要求补真人；旧政策回放仍保留旧检查|
|gminus FORMAL_GATES旧3|真人0使原流程阻塞|新2检查AI链路，新3检查AI质量/来源/真值|旧BLOCKED原文保持，不追改历史PASS|
|014 P096–P101（R13）、P114–P119（R16）；016 §2.1/支持状态|歧义不能择优，来源链可追溯|全部保留；AI解释在运行前pin，未裁定保留AMBIGUOUS/UNJUDGED|这些规则本身不因换AI而放宽|
|011 P367自然文本层|“两个标注者独立提出支持、极性、时间与路线，再裁决”；另有“至少30为人工核查的真实或半真实来源改写”|其中审核者/人工核查方式由本授权的R13/R16 AI证据审核替代；真实/半真实来源要求、数量、来源许可、困难组合不删减|旧120层与原数字保留；最新全局60/20/20候选分配须检查与这些约束兼容，不把未冻结的层内算术表当实际数据|

P367的真人措辞属于本轮撤销的内容审核方式，不作为另一个隐藏真人门槛；其真实来源/难度/数量要求仍是数据设计约束。若后续发现不属于本次R13/R16审核方式的独立条款，应精确定位，不以“真人0”笼统阻塞。

## 正式执行条款

1. 每个审核记录标AI_SINGLE_REVIEW、AI_RECHECK、DETERMINISTIC_VERIFICATION或UNJUDGED。单模型重复不称独立审查，不报告不存在的人工一致性。
2. 输入保存完整原文/版本/双hash口径、精确Python字符[start,end)跨度、目标、规范事实、上下文、时态/量词/极性、候选解释、理由、模型/prompt及原始输出、异常和重试历史。审核输入拒绝方法名、成绩、gold路线、保留标签及预期胜负字段，包括嵌套字段。
3. hash仅证明内容绑定。结构化引文及受控英语由独立程序核验；不受控自然文本没有可验证支持时保持未裁定。AI判断不能自行变为独立金标准。
4. 当前Work精确部署revision、采样参数、完整隐藏提示均不可得，记录null与实际接口，不编造API或完全可复现性。自然语言正式模型锁定/质量门禁不得因此改PASS。
5. R13解释在搜索前固定，歧义不能按搜索结果选解释；R16逐原子事实核验，不因正文包含多余事实就判证明冗余，仍按方法实际premise核验最小性。
6. 默认L/D接口无语义摘要访问；S须明确配置、合法来源、K账本、预暴露审核、实际submit和独立verifier。审核器私下看到的来源不免费暴露给搜索方法；未核实摘要不进入方法输入/事实池。
7. UNJUDGED/AMBIGUOUS/UNKNOWN不自动计成功或错误，继续原NA/失败分母与污染处理；不悄悄删困难样本。正式保留前锁版本，不能据测试成绩改提示/标签。
8. 论文披露RULE_GENERATED、AI_REVIEWED、SOURCE_ATTESTED/EXTERNAL_DATASET/UNKNOWN的实际来源；没有发生不得写human annotated/two independent annotators/expert adjudication。

## 迁移与回滚

新运行清单显式绑定policy_hash、AI证书hash和新pipeline版本；旧cert不得静默升级。回放旧运行使用其旧源码/规则/证书版本，不覆盖旧raw/adjusted。回滚只改变未来配置指针，不删新/旧审计记录。当前只完成开发域启用，不批准未知模型、资源数值或整个协议冻结。

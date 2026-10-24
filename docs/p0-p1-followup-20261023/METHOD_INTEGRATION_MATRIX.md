# 全候选方法集成与版本审查

状态：研发收尾与审批材料。所有既有A/B和单项审批状态保留；D01规则包、D13和整体协议未冻结。新增建议未获批准，不启动正式数据或正式方法比较。

|方法|真实接口与新链路状态|证明/凭据/回放|资格|
|---|---|---|---|
|bm25|PASS_L_STRUCTURED_DEVELOPMENT|common assembler actual submission；direct structured receipts|PASS_DEVELOPMENT_ONLY|
|rrf_public|PASS_L_STRUCTURED_DEVELOPMENT|common assembler actual submission；direct structured receipts|PASS_DEVELOPMENT_ONLY|
|bfs_observed|PASS_L_STRUCTURED_DEVELOPMENT|common assembler actual submission；direct structured receipts|PASS_DEVELOPMENT_ONLY|
|multisource_bfs|PASS_L_STRUCTURED_DEVELOPMENT|common assembler actual submission；direct structured receipts|PASS_DEVELOPMENT_ONLY|
|rank_best|PASS_L_STRUCTURED_DEVELOPMENT|common assembler actual submission；direct structured receipts|PASS_DEVELOPMENT_ONLY|
|DirectRetrievalBaseline|NOT_ADAPTED|False；not R3 content receipts|PARTIAL_LEGACY_ONLY|
|AssociationExpansionBaseline|NOT_ADAPTED|False；not R3 content receipts|PARTIAL_LEGACY_ONLY|
|RecursiveAssociationSearch|NOT_ADAPTED|False；not R3 content receipts|PARTIAL_LEGACY_ONLY|
|SpindleSearch|NOT_ADAPTED|False；not R3 content receipts|PARTIAL_LEGACY_ONLY|
|IRCoT|IRCoTLAdapter is candidate only|not admitted；not admitted|BLOCKED_MODEL_ENV_AND_ADAPTER_DIFFERENCES|
|MDR|False|not admitted；not admitted|BLOCKED_CHECKPOINT_HASH_AND_RUNTIME|
|EfficientRAG|False|not admitted；not admitted|SOURCE_AUDITED_NOT_RUN|
|HippoRAG2|False|not admitted；not admitted|SOURCE_AUDITED_NOT_RUN|
|Baleen|False|not admitted；not admitted|SOURCE_AUDITED_NOT_RUN|
|BFR|False|not admitted；not admitted|AUTHOR_FALLBACK_TOY_ONLY_STRICT_K_BLOCKED|
|EPGM|False|not admitted；not admitted|PREPRINT_LICENSE_UNCLEARED_NOT_RUN|

完整路径、文件hash、原生提交与参数见同名JSON。当前远端research分支仍ba04e5c；本地父提交f69ea66，R3新增功能是本地快照历史，不伪装远端已更新。全部候选未正式准入；“开发链路通过”不等于研究方法胜出。

旧四方法通过的是旧schemas/access：Direct调用access.submit(candidates)，Association解析带“ | ”三元组尾串，递归与Spindle也依赖旧正文/目标格式；直接把JSON多事实正文喂给它们会改变线索提取，不能按名字认定已迁移。需要保留算法，明确解析适配、复现实例及同账本测试再接R3，而不是用新BFS冒充旧递归。

另外Spindle类默认bridge_priority=1，历史behavior_cycle正式对照显式传0；未来候选必须写0并保留其它原生限制，不能漏参数后误称冻结纺锤体。尚未作此正式接入，旧源码未改。IRCoT真实generator=0，BFR仍无模型fallback示例，不作为已发表强基线。

本轮30条新pipeline运行只选已有开发库的direct/multi_target/conflict三类、五基础方法、K8/16，目的为R12/R13状态与事件回归；没有全方法排名或强模型效果结论。一般S摘要和旧四方法未被这30条自动覆盖。


# 21项AI复核与勘误对账

本轮为前瞻性协议修订、AI复核与开发验证。非正式算法比较，未冻结整个协议。历史材料原样保留。

两份提供的历史AI报告/JSON原样复制到evidence并保存hash；不是新API调用，不是两名真人。逐项blind_id、item_hash、来源正文SHA、目标与原始句子均绑定。当前Work阅读全部来源后复核；程序另用scalar oracle核对结构规则，不将AI意见当真值。

|任务|审核状态|确定性/语义边界|
|---|---|---|
|dev-00|CONDITIONALLY_SUPPORTED|有限开发核心positive_entails=True；规则hash已附，非正式关系授权|
|dev-01|CONDITIONALLY_SUPPORTED|有限开发核心positive_entails=True；规则hash已附，非正式关系授权|
|dev-02|CONDITIONALLY_SUPPORTED|有限开发核心positive_entails=True；规则hash已附，非正式关系授权|
|dev-03|CONDITIONALLY_SUPPORTED|有限开发核心positive_entails=True；规则hash已附，非正式关系授权|
|dev-04|CONDITIONALLY_SUPPORTED|有限开发核心positive_entails=True；规则hash已附，非正式关系授权|
|dev-05|CONDITIONALLY_SUPPORTED|Two conjunctive goals already present; never add a duplicate second goal.|
|dev-06|CONDITIONALLY_SUPPORTED|有限开发核心positive_entails=True；规则hash已附，非正式关系授权|
|dev-07|CONDITIONALLY_SUPPORTED|有限开发核心positive_entails=True；规则hash已附，非正式关系授权|
|dev-08|UNSUPPORTED|有限开发核心positive_entails=False；规则hash已附，非正式关系授权|
|dev-09|UNSUPPORTED|有限开发核心positive_entails=False；规则hash已附，非正式关系授权|
|dev-10|UNSUPPORTED|有限开发核心positive_entails=False；规则hash已附，非正式关系授权|
|dev-11|UNSUPPORTED|Different chain premises have empty common time; not same-fact interval coverage.|
|dev-12|UNSUPPORTED|有限开发核心positive_entails=False；规则hash已附，非正式关系授权|
|dev-13|UNSUPPORTED|有限开发核心positive_entails=False；规则hash已附，非正式关系授权|
|dev-14|UNSUPPORTED|UNJUDGED_TARGET_QUANTIFIER_NOT_DECLARED; negative fact is not automatic universal refutation|
|dev-15|CONDITIONALLY_SUPPORTED|UNJUDGED_TARGET_QUANTIFIER_NOT_DECLARED; negative fact is not automatic universal refutation|
|dev-16|CONDITIONALLY_SUPPORTED|有限开发核心positive_entails=True；规则hash已附，非正式关系授权|
|dev-17|CONDITIONALLY_SUPPORTED|有限开发核心positive_entails=True；规则hash已附，非正式关系授权|
|dev-18|CONDITIONALLY_SUPPORTED|有限开发核心positive_entails=True；规则hash已附，非正式关系授权|
|dev-19|CONDITIONALLY_SUPPORTED|有限开发核心positive_entails=True；规则hash已附，非正式关系授权|
|Lennon摘要|UNJUDGED|UNJUDGED_AUTHORSHIP；仅2项原子语境候选、作者归属未裁定|


具体机器记录AI_REVIEW_21_CASES.json含原输入、前次AI条目、当前复核类型/model/prompt、来源跨度、规范事实、原规则依赖与未解事项。20项developer生成器原规则字典从已有cases()和catalog独立交叉核对并附指纹；它弥补审核包中缺少字典的开发追溯问题，**不是重新批准relXX为正式关系，也不将其重命名link**。

- dev-05原有2个合取goal，不修坏数据。
- dev-11两跳前提[0,50)、[50,100)无共同时间，positive=false，不是同一事实无缝覆盖正例。
- dev-14/15显式负事实存在可诊断；无forall/公共反驳登记，不自动赋Gminus或改旧目标量词。
- Lennon原句、空proposed_facts保留；另列候选原子事实：album_by与写作/录制/发行期间背景有来源跨度，作者本人wrote未证实，维持UNJUDGED。候选ontology和时间规范仍未正式批准，全文许可/署名未清，不能作为完整自然文本金标准。

20结构例仍同生成器一个保守组件；21项审过≠21完整自然金标准，正式任务0。当前AI复核见过历史AI判断，完整会话也含研究背景，不能声称完全盲法或独立模型重复。

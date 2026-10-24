# R12/R13/R16实现、标注与验收

状态：P0闭环开发证据；非正式比较结果。历史报告与失败不覆盖。

## R12：公共登记真正进入pipeline
依据014 P090—095、015 F1/F4、016 §5.8/§6及本轮时点登记授权。pipeline.execute新增public_refutations/trusted_refutation_hash；验证target hash、规则fingerprint、claim IDs、方向/时间/情境和scope，在搜索前记录public_refutations事件，将固定JSON放入PublicInput.refutations_json。方法只得到公开登记和窄Port，不得到reference、评估器truth或目标标签。此为合作式Python接口，未声称防恶意反射的进程安全隔离。

公共登记字段采用白名单，额外reference_routes等字段在搜索前拒绝，避免把私有参考内容塞进公开JSON。搜索只执行一次、共用同一K账本。阶段二共同组装器只使用C中实际可见前提，分别组装正向与已登记反向证明，再实际submit；独立verify_submission核对来源跨度/非循环推导/最小性。评价侧在方法返回后建立各登记反驳的参考族并按OR的包含关系最小规范事实集合去重；来源替换不增路线。ER仍为参考事实并集覆盖，SR仍为完整路线覆盖，不用事实数冒充路线数。多反驳来源覆盖同时采用已存在的SC_id/SC_visible定义，按同一允许目标族核对。

public-pipeline-temporal-final实际4运行、6证明、4固定登记、4账本和签名独立回放：CONFLICT、单反驳、无反驳、缺合取前提分别保留。public-scoring的6个集成测试核对登记公开、reference字段不可见、pin不符先拒绝、区间未定义先拒绝。旧无公共登记的negative_goals开发路径仍保留，但报告明确标LEGACY_EVALUATOR_CONFIGURATION_NOT_FORMAL，不能冒充正式公开配置。小核心参考枚举超过12事实/12记录时拒绝不完整真值，不冒充全库找齐。

代码：pipeline.py、refutation_scoring.py、provenance_metrics.py、baselines.PublicInput；测试test_p0_public_pipeline.py及原推理/时间/循环契约。新公共回放脚本p0_public_pilot.py不调用方法或组装器重造证明，只从已交付事件恢复暴露和提交，独立核验及复算。时点支持范围PASS；区间与正式全域仍BLOCKED/PARTIAL。

## R13：实际人员与流程分开
依据014 P096—101、015 P063和已批准独立双人/第三人方案。human-handoff-v1内两份不同顺序的初审包、blind ID/item hash、原文/来源、独立响应模板、身份登记与裁决表齐全；每份响应要求实际reviewer、独立性声明、时区明确时间、理由、解释、跨度和版本。初审包不含算法输出/方法名称/参考路线。负责人维护private_mapping，不交初审人员。

真实初审0、真实第三人裁决0。环境没有实际人类标注能力/人员登记，本轮没有对外发送邀请。不同字符串/AI人格不认证真人，新增回归已修复旧flag漏洞。自由文本解释全集仍未完成，结构化状态测试不代替自然语言全流程。21项只是可直接交付的流程材料，不是完成21项标注或正式数据。

## R16：摘要链真实范围
依据014 P114—119、015 F6、016 §4/§7及摘要独立复核方向。已有SummaryRegistry绑定原文hash/跨度、规范fact key、摘要实际content hash、两份审核/第三人记录及版本，连接到实际提交前提与receipt。UNSUPPORTED/UNJUDGED/缺复核/内容或跨度变化不获可信语义凭据；原文核验读取只在评价侧，不免费送给搜索。来源冲突保留正反两份，过度概括不能靠有效hash通过。

真实一般摘要人工核验0。已有结构化逐字链、模拟独立审核链的测试通过；实际自然文本抽取—人工事实—来源链仍PARTIAL，未新造人名或语义标签。标注包附一份真实已有官方提示原文及待核候选摘要，默认UNJUDGED，出处和许可待发布审计保留。

## 区间反驳最小决策材料（没有替用户选择）
正向R08仍要求目标整段覆盖。A：明确登记“某个反例见证可作为整段全称目标的G−”，须提交目标内见证时刻/子区间、原子反驳、时间/情境/来源；需新R12见证规则和负路线真值枚举。B：仅把覆盖整个目标区间的显式反向主张计入G−，局部反例只作局部冲突诊断；更严格且会漏掉全称命题的局部逻辑反例，但不引入见证量词。两者对G−含义/分母/测试不同，不能由工程方默选。当前行为继续安全拒绝；不删除区间任务或把歧义/未知改0。

最终时点门禁另检查所有合取子目标具有相同[start,end)，不同单位时点也拒绝SAME_POINT_TARGET_REQUIRED。400方法及模型运行对应ec2774源码快照；该门禁补丁之后没有假称重跑模型，而由新时点集成回归和全套测试验证。

当前真实命令：development_checks.py unit --output artifacts/p0-closure-20261023/unit-temporal-final.txt，退出0，152项通过；完整测试314项、退出0。首次失败与修复后输出均保留；测试数不是语义全域证明。

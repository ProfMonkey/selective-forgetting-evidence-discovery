# 三项规则真实验收边界

状态：最终一次性执行授权下的真实开发交付；正式门禁未全部通过，不是正式实验结果。

## R12
新增public-refutations-1登记结构：绑定正目标规范列表hash、反驳命题ID、显式负前提、scope和冻结登记hash。只有同一时点、关系/方向/情境相容的预登记原子反驳允许求证；任何未证明子目标都不触发否定。区间scope拒绝INTERVAL_REFUTATION_POLICY_REQUIRED，不将局部反例泛化为整段。空登记不自动生成反驳。

这是单独的独立诊断接口，还未把完整反驳族、路线并集/去重、显式公共负目标与pipeline的组装/评分全面连接。旧pipeline的negative_goals仍在reference结构中，由共同组装器消费；不能仅凭它的EXPLICIT_PUBLIC_CLAIM标签就宣称正式公共登记已满足。该新发现保持正式权限/语义门禁PARTIAL，不能偷偷把reference给搜索方法。

## R13
独立审核记录要求两位不同reviewer_id、item_hash、annotation_version；分歧没有第三人时UNJUDGED，有第三人须不同身份且记录理由。既有解释列表逐解释核验、不挑最好、未知与歧义分离保留。test夹具中的fixture-a/b/c只是测试角色，实际人类标注0。来源hash或不同字符串ID不能证明真实人员独立；实际流程需登记人员与独立初审记录并由第三人裁决。自动自由文本合理解释枚举仍未完成，不排除困难任务来换PASS。

## R16
在原逐字结构化引用外，新增independently_adjudicated_entailment证书路径。外部可信根钉住证书；证书同时绑定source_hash、span_hash、fact_key及实际摘要content_hash，引用两人/第三人复核记录。UNSUPPORTED、UNJUDGED、无复核、变换事实或摘要内容均不得获可信蕴含凭据。摘要暴露仍只含实际呈现的规范事实，来源跨度是核验侧读取，不免费给搜索端。

这验证了人工语义判定结果的保存、绑定与拒绝机制，不证明这些判定内容本身正确。实际一般摘要人工核验0；自然正文→抽取事实→参考真值→暴露→提交的全链仍需真实标注验收，因此R16总体PARTIAL。来源冲突不使另一方合法证明自动失效；正反分开核验。

对应测试：tests/r3/test_final_operations.py、test_final_summary_reviews.py及原test_followup_rules.py。第一次缺模块/语义路径失败日志保留，随后实现通过。不能把结构化模拟角色当作真实双人标注。

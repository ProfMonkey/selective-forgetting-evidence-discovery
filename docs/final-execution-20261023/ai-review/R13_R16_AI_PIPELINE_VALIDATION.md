# AI审核链路：实际开发验证

本轮为前瞻性协议修订、AI复核与开发验证。非正式算法比较，未冻结整个协议。历史材料原样保留。

## 实现与权限

ai_review.py新增严格pin/input/source/span/prompt/target/model/history/status检查及review子门禁；claims.py的check_reviewed_interpretation在pipeline调用方法前固定解释与证书；summary_receipts.py新增AI证书路径，旧人工版本隔离；baselines.py的ReviewedSummaryPort仅供显式S层使用，先核验再暴露，所有来源过K账本。new final_gate.permit_start_ai_review拒绝质量缺口和空正式清单，不读human计数作为条件。

完整代码权限为合作式窄接口，不声称可阻止任意Python反射。参考、source_reader和审核证书不传入PublicInput/默认Port；方法只看到付费合法暴露内容。S摘要重复读取不重复消耗唯一来源K。空来源映射、未经授权或阶段二摘要请求拒绝；审核不能借预处理免费泄露全文。

## 实际运行与回放

pipeline-policy-final：7开发运行、4实际证明、7签名/账本及证明独立回放，0付费API。包含支持、显式负字面主张、极性不匹配、缺来源、K0、重复摘要、搜索前AI解释登记。显式负目标测试证明的是该负字面命题，不自动反驳未声明forall的正向区间。

证书复用本轮Work真实记录的受控探针判断；model revision未知，formal_eligible=false；语义支持由独立受控语法和scalar verifier再查。它不是任意自然英语蕴含系统。评估器没有替方法补证明或缩冗余后补分。

本轮195项R3、357项全套测试通过。新增25个测试方法涵盖缺真人迁移/质量不豁免、有效及篡改/缺字段/错源/跨度/极性/实体/冲突/未知/许可/模型pin、嵌套gold泄漏、候选与家族准入、S/L隔离、摘要空来源泄漏、阶段二污染边界、实际submit与最小proof、旧审核回放。旧统计/失败/NA/保留隔离测试随全套重跑；不是另造正式保留任务。

先红日志first-red.txt和legacy-migration-first-red.txt保留，后者发现活动AI政策仍落入旧缺人工记录分支，已改为明确MIGRATE而非补真人。当前语义未知/缺证据继续拒判，撤销的只是人类类型条件。

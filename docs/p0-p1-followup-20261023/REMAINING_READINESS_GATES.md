# 剩余门禁及最小审批顺序

状态：研发收尾与审批材料。所有既有A/B和单项审批状态保留；D01规则包、D13和整体协议未冻结。新增建议未获批准，不启动正式数据或正式方法比较。

|门禁|条件|状态|责任方|下一步|需审批|
|---|---|---|---|---|---|
|R12|明确完整合取反驳与时间量词|PARTIAL|researcher + engineer|批准反驳命题备选登记并据此实现|是|
|R13|固定公开解释清单/解析器与裁决版本|PARTIAL|annotation + engineer|结构化测试已过；自由文本解释与解析配置待填|是|
|R16|一般摘要事实蕴含与完整来源证书|PARTIAL|annotation + engineer|逐字结构化链已过；一般语义未裁决|是|
|STATS|明确推断对象/独立家族设计与统计风险处置|PARTIAL|researcher + statistician|保留原定义；审核全部候选和功效/覆盖证据|是|
|MODEL_RESOURCE|真实论文后端下载/资源批准|BLOCKED|researcher|选择IRCoT base/large CPU端口申请或MDR备选；新阈值未启用|是|
|STRONG_BASELINE|原生/明确适配的真实模型双验收|BLOCKED|engineer after resource approval|模型复现0，正式强准入0|技术执行|
|METHODS|全部正式候选同账本与证明链|PARTIAL|engineer|五基础已过；旧四方法/S/真实强模型未接全|技术执行|
|CATALOG|正式家族/语料/真值目录与许可|BLOCKED|researcher + data engineer|候选1200未生成，审批政策和参数后审计目录|是|
|CORPUS_POLICY|额外整库排他约束的协议地位|PARTIAL|researcher|保留旧实现，比较family隔离与整库隔离设计|是|
|DEV_REGRESSION|专项及全套本地开发回归|PASS|engineer|119专项、281全套；旧500绑定已审查，30选择性新运行|技术执行|
|FREEZE|全部条款/参数/源码/证据一致且明确整体批准|BLOCKED|researcher|不得由单项A或测试通过自动替代|是|
|FORMAL_START|正式数据生成及比较启动授权|BLOCKED|researcher|本轮未授权未运行|是|

## 已可直接采纳的技术事实
281项全套测试、119专项测试的实际日志；旧500条日志身份/配置/签名/账本检查；30新链路回归；固定模型文件体积与commit、MDR不可变hash仍缺。技术事实不需要研究者重复投票，亦不等于研究方案批准。

## 只提交真正剩余的决定
先定FUP-R12反驳备选与区间语义；明确R13解析/标注配置和R16一般摘要裁决来源；同时选择资源申请A/B/C。数据方面只处理实际参数及整库约束新问题，不重选D02—D08 A。统计先明确有限任务描述与家族超总体推广的解释、独立家族设计，再决定是否把候选区间纳入正式方案；当前接口/正式10000候选不动。

模型及语义可分别推进，资源阻塞不停止其它代码工作。审批后由工程侧做真实强基线与全候选适配、正式目录审计和统计预定验收；这些完成后才是最后冻结审批和正式数据/比较启动。

原configs/formal-preparation/FORMAL_READINESS.json六项false原样保留。本轮未批准新参数、未启动正式比较、未用保留结果选方案。D01原始B、其它A与AP单项状态没有被重编号或扩大。

## 信任根核查
旧500条公钥registry由可信运行器在方法运行前写入，绑定identity；本轮从独立registry读公钥，而非接受方法自附公钥。配置hash、日志hash与事件计数都逐份核对，既存363证明的完整核验结果只引用上一独立replay，不冒充本轮重新核验。registry与report都能被同一恶意进程改写时仍需外部不可变锚/隔离，当前没有这个安全保证。源码包SHA可作交付完整性锚，不能替代来源语义正确性。


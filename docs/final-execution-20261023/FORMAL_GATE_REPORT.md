# 十项正式门禁与自动启动判定

状态：最终一次性执行授权下的真实开发交付；正式门禁未全部通过，不是正式实验结果。

|门禁|条件|状态|证据|未闭合原因|
|---|---|---|---|---|
|1|R00及全部适用推理/权限/真值规则|PARTIAL|docs/final-execution-20261023/D01_CONFORMANCE_FINAL.md|区间反驳、正式类型/解析规则包及部分原审批题文仍不完整；不能整体冻结|
|2|R12/R13/R16正式范围/标注流程|PARTIAL|docs/final-execution-20261023/R12_R13_R16_VALIDATION.md|真实独立双人/第三人标注0；一般自然语言全链和pipeline公共反驳登记未接全|
|3|统计校准/主比较/多重比较|BLOCKED|docs/final-execution-20261023/STATISTICAL_CALIBRATION_FINAL.md|已定推广目标，未获匹配正式设计的可靠校准；主方法/对照声明族未固定|
|4|正式规模/家族图/划分/真值|BLOCKED|configs/final-execution-20261023/DATA_SPLIT_PLAN.json|1200候选，实际目录及独立家族未知；不得在其它门禁前生成正式数据|
|5|全部正式方法/至少一强基线准入|PARTIAL|configs/final-execution-20261023/METHOD_ADMISSION_MATRIX.json；artifacts/final-execution-20261023/ircot-real-v2/independent-replay.json|真实模型已运行，严格强准入0；旧三关联类多事实明确失败|
|6|访问/证明/日志/指标端到端|PARTIAL|artifacts/final-execution-20261023/legacy-replay-v1/independent-replay.json；artifacts/final-execution-20261023/ircot-real-v2/independent-replay.json|开发范围通过；正式自然语言/阶段污染/全权限仍未全域验收|
|7|方法/模型/依赖/种子/资源/清单冻结|PARTIAL|configs/final-execution-20261023/CPU_ENVIRONMENT_LOCK.txt；configs/final-execution-20261023/FORMAL_RUN_MANIFEST.json|模型已固定，正式方法/提示/主比较和完整任务清单未冻结|
|8|保留隔离/失败/重跑规则|PARTIAL|docs/final-execution-20261023/DATA_TRUTH_SPLIT_AUDIT.md；artifacts/final-execution-20261023/legacy-replay-v1/SELECTION.json|失败历史保留；正式split/隔离执行证据尚不存在|
|9|免费现有资源及安全余量|PARTIAL|artifacts/final-execution-20261023/model-download-v1/report.json；artifacts/final-execution-20261023/ircot-real-v2/summary.json|已执行CPU开发范围资源实测通过；完整正式矩阵耗时/索引资源仍须复核，因此正式资源门禁保持PARTIAL|
|10|报告/日志/版本产物路径|PASS|docs/final-execution-20261023/FINAL_DELIVERY.md；configs/final-execution-20261023/SOURCE_INDEX.json|文件与失败原始日志保留；不替代其它门禁|

实际调用permit_start结果：FORMAL_START_BLOCKED:1,2,3,4,5,6,7,8,9。AP10-8条件未满足，正式启动NO。门禁9保持PARTIAL：开发资源实测不能替代整个正式矩阵的资源准入。没有把NA或未知改成PASS。

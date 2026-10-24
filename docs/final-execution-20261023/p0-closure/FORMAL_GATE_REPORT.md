# 十项门禁与条件启动

状态：P0闭环开发证据；非正式比较结果。历史报告与失败不覆盖。

|#|条件|状态|实际证据|阻塞原因|
|---:|---|---|---|---|
|1|R00及全部适用规则闭合|PARTIAL|artifacts/p0-closure-20261023/public-pipeline-temporal-final/independent-replay.json|R12时点执行/计分已接通；区间G−量词仍未授权，真实自然解析未验收|
|2|R12/R13/R16及真实标注|PARTIAL|artifacts/p0-closure-20261023/human-handoff-v1/manifest.json；artifacts/p0-closure-20261023/unit-temporal-final.txt|真实初审/裁决/摘要核验均0；标注材料已齐|
|3|适用统计校准/主要声明|BLOCKED|artifacts/p0-closure-20261023/catalog-v1/calibration-design.json；artifacts/p0-closure-20261023/catalog-v1/report.json|单组件不足推广；正式抽样框和主比较未冻结|
|4|正式任务/家族/真值/split|BLOCKED|artifacts/p0-closure-20261023/catalog-v1/catalog.json；artifacts/p0-closure-20261023/catalog-v1/dependencies.json|实际20开发任务/1保守组件，正式0，三份家族划分不可能|
|5|方法接入及强基线正式准入|PARTIAL|artifacts/p0-closure-20261023/method-pilot-delivery/independent-replay.json；artifacts/p0-closure-20261023/ircot-controls-real-delivery/independent-replay.json|多事实技术失败已修；IRCoT原生/适配正式范围未验收，强正式准入0|
|6|权限/预算/证明/日志全链|PARTIAL|artifacts/p0-closure-20261023/method-pilot-delivery/independent-replay.json；artifacts/p0-closure-20261023/public-pipeline-temporal-final/independent-replay.json|400开发+4公共登记回放通过，非自然语言/全权限正式全域验收|
|7|全部配置/种子/资源/清单固定|PARTIAL|configs/final-execution-20261023/p0-closure/METHOD_ADMISSION_MATRIX.json；artifacts/p0-closure-20261023/ircot-delivery-repeat-comparison.json|模型及适配已绑定，正式方法/数据/声明族未冻结|
|8|保留隔离/失败分母/重跑|PARTIAL|artifacts/p0-closure-20261023/catalog-v1/report.json；artifacts/final-execution-20261023/legacy-pilot-v1/runs.json|原失败保留，正式heldout不存在，不能用全开发目录冒充|
|9|完整正式矩阵资源安全|PARTIAL|artifacts/p0-closure-20261023/ircot-controls-real-delivery/summary.json|当前CPU运行资源通过，整个正式矩阵没有定义和实测，不把局部RSS当总成本|
|10|数据/配置/日志/版本路径可用|PASS|evidence/p0-closure-20261023/DELIVERY_BINDING_AUDIT.json|路径与hash审计、原失败与本地bundle交付；不是其它门禁的替代|

实际调用permit_start拒绝：FORMAL_START_BLOCKED:1,2,3,4,5,6,7,8,9。没有新增NA豁免、缩小目标或修改门禁。AP10-8保留条件授权，当前不生成正式数据、不启动第一阶段，十万/百万不运行。PASS仅产物完整性项，不把文档存在当科学验收。命令/退出码与执行证据见EVIDENCE_COMMANDS.json和DELIVERY_BINDING_AUDIT.json。

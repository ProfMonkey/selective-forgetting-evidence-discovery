# 日志验收范围

原故障注入矩阵、128子进程活动及401全量测试来自恢复的历史交付，仅作对应旧版本证据，不称本轮重新跑过。src未改。

本轮实际定向6项IRCoT/交付检查与4项统计检查均通过，原stdout保存evidence。每个新开发单元执行commit_delivery后独立replay：来源正文跨度、C⊆O、K、签名、actual proof submission、收据和指标重算。实际逐单元状态见CSV，不用程序返回就宣称找全。
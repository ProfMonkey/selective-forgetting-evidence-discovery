# P0-03 实际端到端开发验收

状态：仅开发验收与审批候选；不批准D01规则包、D13、正式参数或协议冻结。保留全部既有A/B，不编造AP12原题。

新增pipeline.execute统一搜索Port、暴露Gate、候选封存、共同组装器、显式proof提交、内容receipts、独立核验、正反ER/SR、SC来源指标、分阶段raw/adjusted以及持久化events/report。方法只接收PublicInput与Port，不接收reference。运行器评估阶段另读真值。

最终运行500条：5基础方法×20历史开发案例×5档K，复用原10,000记录开发SQLite，SHA256 bd88a624e318fefc6a09aa0775e2459f1688299b661eeb465018495399bd20df。总耗时11.210秒，整个开发进程高水位RSS 39047168字节，失败0。这里没有比较谁赢，也没有论文显著性结论。此前v1/v2原始日志保留。

每次运行保存JSONL、完整proof、前提跨度凭据、独立公钥与签名checkpoint、运行配置身份、source/route/fact指标及阶段状态。checkpoints的信任根另由运行器registry保存；不能从被测方法拿公钥自证。replay脚本逐份验证落盘日志、报告哈希、签名、实际配置、目标与K账本，重新核验363套证明并从原始暴露事实独立重算每个ER/SR/SC值。错误访问、组装失败、篡改日志的集成单测证明不能凭修改汇总数字拿分。

目前覆盖L层5项结构化基础候选，旧Direct/Association/Recursive/Spindle没有冒名改造成新协议方法；IRCoT缺模型，S系统未完整迁移，所以“全平台所有候选”仍PARTIAL。原始上游验证器文件未改；protocol_r3发展版时间语义明确升版本，新旧结果分开，不追溯重算旧分数。


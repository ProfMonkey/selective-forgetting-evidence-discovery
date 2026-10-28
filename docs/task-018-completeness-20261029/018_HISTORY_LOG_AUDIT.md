# 018_HISTORY_LOG_AUDIT — 历史确认原始日志可用性

## 核查结论

基准提交 d7af8b31c24a95bb07521088850827cc16cd3f10 的递归 Git tree 共 1,107 个路径，没有任何 events.jsonl，也没有四个原始确认归档 boundary_v3_confirmation_20261026_raw_part_01.zip 至 part_04.zip。唯一受跟踪的 .jsonl 是 evidence/recovery-current-20261024/RESOURCE_SAMPLES.jsonl，记录内存/磁盘采样，不是搜索事件日志。

所以本轮核对了历史汇总、恢复说明、manifest 和哈希清单，但没有把“有日志哈希”冒充“已重读原始事件”。原始事件内容级审计仍待恢复原件。

## 已核对来源

|来源|可核验事实|限制|
|---|---|---|
|docs/boundary-v3-confirmation-20261026/HISTORY_RECOVERY.md|说明历史数据在独立 ZIP/检查点中，记录恢复和暴露范围|不是逐条事件内容|
|VALIDATION.json|planned/recorded 21,600；actual 21,540；NA 60；missing/duplicates 0；240 家族；独立 replay 21,540|汇总声明不能替代事件重算|
|K16_RESULTS.csv|720 任务汇总 SR/ER/proof 指标|无法重建每次候选/打开事件|
|PRIMARY_RESULTS.json|两个 K=16 主要差值及 97.5% 区间|两区间均跨 0|
|CONFIRMATION_ARCHIVE_VERIFICATION.json|四个外层 ZIP 哈希；家族归档数 66+65+67+42=240|ZIP 字节不在当前 Git tree，无法本轮重新解压|
|EVIDENCE_MANIFEST.json|审计 CSV/JSON 的字节数与 SHA-256|manifest 不包含原始事件内容|
|P0_EXECUTION_LOG_HASHES.json|大型路径→SHA-256 清单，引用历史 events.jsonl 等 artifacts|多数被引用文件不在当前 Git tree；哈希不能复原内容|

历史 K=16 结果：boundary-priority-v3 SR 0.94334，rank-aware-v1 0.93506；差值 0.00828，97.5% 区间 [-0.00134, 0.01994]。对 rank_best 差值 0.01455，区间 [-0.00696, 0.03555]。两区间都跨 0；既有结果范围标注为结构化合成确认，不是自然语言完整世界验证。

## 影响

历史证据部分只能标为“摘要/哈希级审计完成，原始事件内容级审计待恢复原件”。下一次必须恢复原件 ZIP 或 immutable event archives，并核对 SHA-256；不得从 summary 反向生成日志，也不得把重跑结果冒充原始记录。任务 018 未重跑确认实验、未使用已暴露确认集调参。

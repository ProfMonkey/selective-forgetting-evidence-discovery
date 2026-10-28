# 019_HISTORY_LOG_AUDIT — 历史原始日志恢复核查

## 结果：目标原件未恢复；摘要和哈希清单仍可用

目标文件：历史确认 events.jsonl，以及 boundary_v3_confirmation_20261026_raw_part_01.zip 至 part_04.zip。

已检查：
1. 任务 018 基准提交的完整递归 Git tree：没有上述文件。唯一受跟踪 .jsonl 为 evidence/recovery-current-20261024/RESOURCE_SAMPLES.jsonl，属于资源采样。
2. GitHub commits-by-path API 对 artifacts/boundary-v3-confirmation-20261026/events.jsonl 和 boundary_v3_confirmation_20261026_raw_part_01.zip 均返回空列表。
3. evidence/P0_EXECUTION_LOG_HASHES.json 存在，blob SHA 402fea09880a34250aefa1b04169f66012fa756b，6048 行、约 905 KB，声明范围为 development-only。它列出历史 artifact 路径和 SHA-256，但哈希不能恢复内容，也不能代替确认事件。
4. EVIDENCE_MANIFEST.json 和 CONFIRMATION_ARCHIVE_VERIFICATION.json 保留历史汇总与外层 ZIP 哈希声明；对应 ZIP 不在当前 Git tree。CONFIRMATION_ARCHIVE_VERIFICATION.json 自身在 EVIDENCE_MANIFEST 中登记的 SHA-256 为 000b920614933977d9ef8700266618d033868a24ca8c2bcc315eeb351649f4dc。
5. 当前会话挂载文件只有任务 018 研究包；Google Drive 按原始 ZIP 名、events.jsonl confirmation 20261026、旧数据 ZIP 名搜索未找到；项目 Files 搜索也未找到。
6. 本地 clone 因 DNS 失败。本轮未触发 Actions、未生成或替代历史数据。

## 已核实的外层归档哈希（来自历史 manifest；未能对原件重新计算）

| 原始归档 | 历史记录的 SHA-256 | 声明的家族归档数 |
|---|---|---:|
| boundary_v3_confirmation_20261026_raw_part_01.zip | a2da94f4009cc226c8d735361cac30e3c655d4264f3aeaca8cc7eeba9b5dc95e | 66 |
| boundary_v3_confirmation_20261026_raw_part_02.zip | f3914a5fb4442ad776ff8e4779313e2b8401adb3ab057a70212b31369a767676 | 65 |
| boundary_v3_confirmation_20261026_raw_part_03.zip | 87a017c624c152ee19564d19db8be7f0f29cff53dc7fc59ec4bf2f7f5426b2b8 | 67 |
| boundary_v3_confirmation_20261026_raw_part_04.zip | 8be76b0574e4714bd61c4f0afee5e6081d33793b0f0aa7fa87ed9860aa4a1650 | 42 |

历史 manifest 合计声明 240 个 family archives，范围写为 ARCHIVE_HASH_CHECK_NOT_NEW_EXPERIMENT。这些是此前文件记录的哈希，不是本轮对 ZIP 字节的重新校验；原件不在可访问位置，因此不能声称 CRC、内层文件或哈希已在本轮重新验证。

## 能支持 / 不能支持

可支持：历史报告记录过确认实验摘要；manifest/哈希清单曾声明 ZIP 哈希；已有汇总可作为历史报告的摘要级证据。

不能支持：重新解压并核验 ZIP；逐事件核对候选、打开、预算、停止原因和提交；从原始事件重新计算 SR/ER/proof；确认汇总与每条事件完全一致。

缺失不等于零错误，也不自动证明历史实验无效。需要用户提供原始四个 ZIP（最好附原始 SHA-256 清单），或提供原先存放它们的可访问目录/云盘链接。恢复后先验哈希再逐事件审计，不得从摘要重造日志。

# 只读复核与证据入口

本次审计基准 `78ba6a359c9c0ab5b7630ea147e9735c5f21be23`，日期2026-10-27。没有新搜索、训练、正式计时实验或CI；只读取已保存结果、正式论文与源代码。

## 原始交付定位

以下链接为原始保存对象；不把本轮导出当成原始运行日志。

- [原确认证据ZIP](https://chatgpt.com/library?file_id=libfile_96f9212392fc8191abefc744c2af5002&account_id=personal)
- [原始日志part01](https://chatgpt.com/library?file_id=libfile_f542570484488191abdc8327af5eb7a7&account_id=personal)
- [part02](https://chatgpt.com/library?file_id=libfile_e256e9b94ae4819186a5d7d2d405e8f8&account_id=personal)
- [part03](https://chatgpt.com/library?file_id=libfile_b472b0ad56548191b9ac4ac014ad8a2a&account_id=personal)
- [part04](https://chatgpt.com/library?file_id=libfile_2893e4f1414c819183b66a2b31c3cca3&account_id=personal)

将证据ZIP的 `experiment/analysis/PER_TASK_RESULTS.csv`、`experiment/dataset/{TASKS,TRUTH}.json` 与根 `RAW_ARCHIVES_FINAL.json` 复制到独立 metadata 目录，先按该ZIP的 `DELIVERY_CONTENTS.json` 验证，不改原包。脚本只需要这四个metadata文件。四个 raw_part ZIP 置于只读 raw 目录；脚本逐个验证240家族包哈希。

开发原材料来自此前公开交付：`artifacts/search-cost-20261027/development-attempt0/ROWS.json`、其 `runs/` 下的 `report.json/report.jsonl/registry.json`，及当时开发数据 `TASKS.json/TRUTH.json`。必须使用原运行；不能运行策略重造。缺少原材料时明确失败，不补造。

## 复核命令

Python 3.12，安装该仓库锁定依赖（只需解析/cryptography，无需模型和服务）。以下环境变量指向已经准备的只读材料；输出必须是新的目录，脚本用 `open('x')` 阻止覆盖。

```bash
export SPINDLE_AUDIT_SOURCE=/absolute/checkout-at-78ba6a3
export SPINDLE_AUDIT_META=/absolute/restored-confirmation-metadata
export SPINDLE_AUDIT_RAW=/absolute/original-four-raw-zips
export SPINDLE_AUDIT_DEV=/absolute/preserved-development-attempt0
export SPINDLE_AUDIT_DATA=/absolute/preserved-development-dataset
export SPINDLE_AUDIT_OUTPUT=/absolute/new-audit-output
python scripts/spindle_novelty_evidence_audit.py
python scripts/spindle_novelty_decision_audit.py "$SPINDLE_AUDIT_OUTPUT"
```

第一次脚本得到10,060配对、420组、13案例、78日志核验；第二次得到26个任务预算对、22个首次选择分歧；使用原历史状态的一步评分，不产生反事实后续轨迹。输出 JSON 的字段顺序/空白不作为科学差异，应比较规范化内容。失败关闭断言保护重复单元、哈希、身份、公钥、暴露权限/唯一计费、预算和SR/ER。

本轮实际首次运行用的是保留开发交付源码；`SOURCE_READ_BINDING.json` 披露与最新源码的整文件差异以及外部验证函数相同的边界。最新源码复核应继续核对同一清单，不能忽略差异。

## 审计导出，而非原始日志替代物

`evidence/spindle-novelty-audit-20261027/AUDIT_DETAILS.zip` 包含 `PAIRED_TASKS.csv`、`TRACE_WITNESSES.json` 和全部紧凑JSON证据。TRACE保存原日志哈希、run_id、事实增量、完整证明、原选择事件和边界状态；完整原始事件仍在上列原始ZIP。

仓库同时提交分组统计、转移、案例选择、决定见证、代码绑定与完成收据，方便直接阅读。`EVIDENCE_MANIFEST.json` 验证导出文件字节和SHA-256，`PAPER_PDF_HASHES.json` 标识实际解析的正式PDF。版权论文PDF不重新分发；文献文档给原始URL、版本与已读章节。

本轮不修改生产实现，因此不重复运行完整算法测试套件来冒充新方法证据。检查是：现存签名与指标重算、一步评分独立重算、文档相对链接、交付文件哈希、远端父提交及仅新增路径、Actions未运行。

证据导出ZIP SHA-256：`9062f7eef806f323973c3732c323cf1766dbfe3fa95e3c966f8c129587e1bdcd`。

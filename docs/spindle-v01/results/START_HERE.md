# 先读这里：本轮实际完成范围

已完成五批工作及完整的1万、10万、100万条数据库实验。有效运行 48 个，任务记录 3672 条。每个规模使用36个独立测试目标，每种方法每目标从空状态运行 K=4/8/16/512；不是百万个任务，也没有打开全部百万条正文。

验证集选择的纺锤体配置是 **no_bridge**，即 `['SpindleSearch', '0.1.0', {'bridge_priority': 0}]`。独立测试表中 spindle 指这一冻结配置；development 的 spindle 是原始桥接优先级开启配置。两者不能混淆。旧 Direct、Association、Recursive 文件保持原样。

本地测试：145 passed in 49.53s。最终所有有效运行通过日志账本、哈希、检查点和绑定原始数据复算；原始日志与封存副本一致。远端 CI 不在本地验收结论内。

前两轮曾出现任务/事件日志变短或写入中的日志被替换，因审计失败而排除；替换来源仍未证实。没有修改预期哈希掩盖问题。最终修订轮使用逐任务不可变归档及日志原子发布，全部从头执行方法，并每次结束后封存结果；具体见 invalid_round_audit.json。另修复了纺锤体前沿重算可能重置线索深度的问题，并增加保护上限回归测试。

## 阅读顺序

1. summary.md：四种方法各预算、各规模结果。
2. mechanism_report.md / paired_ablations.csv：失败机制、组件消融及真实禁止动作重跑。
3. figures/：独立预算曲线、事后前缀曲线和规模成本曲线。
4. metrics.csv / threshold_costs.csv：任务级指标、首次达标和额外访问；未达到标记 not_reached，负例 not_applicable。
5. docs/spindle-v01/METHOD.md：定义与流程图。
6. manifest.json、archive_integrity.json、prefix_integrity.json：版本和完整性证据。

## 文件包内容及复现

本包包含完整有效运行日志、候选正文、结果、封存副本对应内容、代码、测试和数据生成配方。为控制体积，**没有打包完整百万条正文或 SQLite 索引**；这些已实际生成并验收，保留于原运行目录。dataset_recipes/ 包含数据指纹、控制参数、原私钥和核心一万条样本。

在解压目录安装代码后，可重建完全相同的语料：

```powershell
python -m pip install -e .
python -m scripts.reproduce_spindle_data --recipes dataset_recipes --output datasets
```

脚本逐数据集检查原语料 manifest 哈希。索引二进制哈希受 SQLite 版本影响，会另外报告是否一致；正式运行时的绑定原数据复算已通过。若只需某个规模，可追加 --scale 1000000。

环境及代码信息在各 run_manifest.json，方法身份及参数在 frozen_config.json；所有研究结论限于显式三元组的可控合成任务，不代表自然语言泛化。

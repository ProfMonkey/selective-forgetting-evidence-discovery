# 四批研究工具与运行说明

本升级基于 `work/baseline-spec-v0-1` 的 `7c77dce73f9d440eace8e7618123bfd38f51fbdd`。
保留 Direct、Association 的代码与版本。递归搜索是用于诊断和消融的规则实现，
尚不主张新颖性、论文贡献或自然语言推理能力。

## 一次运行四批

在项目根目录执行（Windows PowerShell 与 Linux 均可）：

```text
python -m pip install -r requirements-test.lock
python -m pip install --no-build-isolation -e .
python -m scripts.research_cycle --root artifacts/research-cycle-002
```

输出目录必须不存在；程序拒绝覆盖已有实验。默认执行完整测试与契约检查。
后续研究轮次可用 `--seed-base 20261031` 更换开发 seed；验证、测试依次采用 +1、+2。
失败时保存 `cycle_failure.json`，保留已有日志；修复后使用新的输出目录。
只有已另行完成检查时才使用 `--skip-tests`，其使用会记录在验收结果中。

四批是顺序执行的四个验收点，不是同时混合修改：

1. 平台：完整测试、契约检查、数据验证、Direct 从头运行两次、账本审计和原始数据绑定复算。
2. 摸底：开发集全量扫描、独立最小支持集合枚举、允许高预算的合法搜索。
3. 压缩：同数据同预算比较旧基线与三个诊断规则版本，验证集选择规则。
4. 验证：先保存代码哈希与选型文件，再生成新 seed 的 10k 数据；固定方法完成独立测试。

`gates.json` 记录实际通过的批次；只有全部完成才产生 `completion.json`。
结束前会再次检查所有此前运行的文件哈希、日志检查点并从绑定数据复算，
以发现初次验收后发生的归档变化；任一失配会中止最终验收，不改写期望哈希。
本次两轮交付还包含 archive_integrity.json 和 reconciliation.json，记录最终检查及异常重跑。
没有远程 CI 通过状态时，本地测试通过不能表述为 GitHub CI 通过。

## 优先查看哪些文件

| 文件 | 用途 |
|---|---|
| `REPORT.md` | 跨方法、跨预算的总表及解释边界 |
| `all_metrics.csv` | 原始分组指标，含 group_kind、规模、预算、seed、类型与分母 |
| `all_cases.csv` | 逐任务遗漏位置、实际访问数、停止原因、正向支持与否定 |
| `coverage_cost.csv` | 达到指定完整支持集召回的最小实测平均访问成本 |
| `reference/reference.md`、`reference.json` | 全量诊断结果、支持集合与枚举完成状态 |
| `method_freeze.json` | 验证集选型、参数、冻结源代码哈希 |
| `run_index.json` | 自动记录每次运行目录，避免手工抄运行 ID |
| `*-preprocessing.json` | 生成、统一索引的时间与存储成本 |
| `results_manifest.json` | 汇总文件的哈希绑定 |
| `archive_integrity.json`、`reconciliation.json` | 所有有效运行的最终复核、原始异常与替代运行 |

每个运行目录还包含 `summary.md`、`metrics.csv`、`cases.csv`、`trace.csv`、
`export_manifest.json`，以及原平台的完整 `events.jsonl`、`tasks.jsonl`、
冻结配置、清单、检查点和 `verification_replay.json`。
任何正常完成的 `run` 现在都会自动生成可读汇总。

不要将不同 `group_kind` 的行再次混合平均；同一个任务会出现在多个分组里。
负例没有支持证据时召回是空值，分母为零，不能解释为搜索失败。
`verification_success`、正向支持、显式否定和完整支持集覆盖各有独立语义。

## 单独调用

```text
python -m evidence_platform.cli summarize artifacts/已有运行目录
python -m evidence_platform.cli diagnose artifacts/datasets/1000 --output artifacts/reference-001 --split development
python -m evidence_platform.cli replay artifacts/已有运行目录 --datasets artifacts/datasets
```

诊断前需完成数据验证和索引建立。诊断 CLI 不提供测试集选项。
全量诊断从正文建立结构分量并枚举包含极小的正向支持集，之后才与标签比较；
超出默认 18 条相关结构事实的分量明确返回 `component_cap`，不冒充完成。
支持集合是正向参考；`contradiction` 在完整正文中可能无法通过最终验证。

## 搜索、消融与成本

`RecursiveAssociationSearch` 只读取公开目标、合法检索结果和已打开正文。
从目标检索取得少量种子；拆分公开端点查询，按查询轮转逐条打开；
解析已打开正文中的 `link`、`inverse_link`、`alias` 实体继续扩展。
已打开结果会跳过并向后补位，不重复扣正文预算。
没有在线真值、证明图或验证器反馈，也不会从诊断结果加载策略输入。

诊断器单独运行；其输出留在研究侧。现有隔离属于合作式子进程，
不能宣称它是抵御任意恶意 Python 的安全沙箱。

单因素消融为 `recursive=0` 与 `relation_filter=0`；端点拆分、轮转和补位
共同构成诊断实现，本轮没有隔离三者的单独效果。
所有新规则仍提交全部已打开正文，所以精度下降的问题不一定已解决。

停止原因区分预算达到、可见前沿耗尽、查询数保护、深度保护与索引偏移上限。
完整语料允许访问不代表必须全部打开；可见前沿耗尽也不证明全库证据完备。
完整动作日志始终保留。返回消息中的辅助父线索元数据受 128 条／16k 字符限制，
超出会明确标记截断；不能把没有父线索元数据的访问误判为没有导航作用。

轨迹角色是事后描述。`observed_navigation` 表示某实体后来实际用于查询，
并非该记录不可替代；`other_opened` 也不等于已证明浪费。
真正的必要性分析需删除／替换规则后重新运行，不能直接裁剪旧轨迹当新实验。

检索调用数、正文访问数、耗时、索引和全量诊断成本分开报告。
`coverage_cost.csv` 仅比较已测预算，不插值推断。

## 本轮证据边界与可复现性

开发/验证为 1k controlled_noise，最终测试为 10k throughput；
最终结果只能在测试数据内部与同条件基线比较。
开发到测试同时变化了规模和生成模式，不应归因为某一个因素。
测试采用未参与选择的新 seed、实体与任务实例，但仍是同一组十二类模板。
`alternative` 与 `redundant` 目前结构相同。
单个测试数据 seed 不支持统计显著性、跨模板泛化或百万规模性能结论。

同一 seed 不能固定新目录中的随机私有实体密钥。精确重放应保留原数据、
checkpoint 与哈希绑定的清单；不要将私有密钥放入公开评测包。
既有 `replay` 只复算验证与指标；从头复跑策略应使用相同数据和冻结配置执行新 `run`。

若查看本轮测试后修改方法，本轮测试数据即参与开发；下一轮应更换保留数据。

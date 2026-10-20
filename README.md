# selective-forgetting-evidence-discovery

Research infrastructure for indirect evidence discovery in long-term memory selective forgetting.

## 当前版本：平台 v0.2.4（私有实体 ID 与耐久日志）

目标仓库：**ProfMonkey/selective-forgetting-evidence-discovery**（Private）。任务分支：`work/platform-foundation-v0-1`，已有草稿 PR #1。本版只修正平台和验收接口，未接入或排名正式搜索算法。

搜索方法只做阶段一召回，独立验证器在阶段一结束后裁判。O 为合法打开集合，C 为最近一次显式提交的合法候选集合，始终 C⊆O；冻结字段 evidence_recall_at_k 用 O，覆盖与验证用 C。后续研究主指标使用 C 的新口径，尚未接入冻结评估；见 [统一契约 v1.0](docs/research/UNIFIED_CONTRACT_v1.md)。异常不会把 O 自动变成 C。

v0.2.4 进一步修复了可由公开 seed 枚举的实体 ID，并改为私有密钥派生；同时将日志改为任务级耐久提交和报告端检查点链复核。生成 v0.2.4 数据时，若要在另一目录精确重建，必须保存私有 `--identifier-key-file`，不得把它交给方法或放入公开数据包。详见 [v0.2.4 修正记录](docs/revision-024/REVISION.md)。v0.2.3 记录保留在 [revision-023](docs/revision-023/REVISION.md)。

`positive_support_exists`报告C内正向支持子集；`goal_denial_present`仅检测显式目标否定；`candidate_conflicted`为两者并存，不代表全局关系冲突检查。报告分别汇总原始诊断和异常零计分结果，旧`verification_success`不改义。

## 从零运行

```bash
python3.11 -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell： .venv\Scripts\Activate.ps1
python -m pip install -r requirements-test.lock
python -m pip install --no-build-isolation -e .
python -m pytest -q
python scripts/contract_lint.py
python scripts/acceptance_revision.py --root artifacts/acceptance-022-001
```

Python 3.11/3.12，stdlib运行时，SQLite FTS5；不需要GPU、Docker、外部数据库或模型服务。验收根目录必须不存在；旧数据和日志不会被覆盖。

新验收脚本真实生成/校验/索引 S1/S2/S3，按配置执行两个注册验收桩，复算统计并绑定原始数据重放验证；重跑 S4/S5 前514条恢复；再实际检验固定36任务、递增相关干扰的单独模式。它不生成百万/千万全库，也不把两个桩的指标作排名。

逐步运行（先创建 artifacts 目录）：

```bash
evidence-platform generate 1000 --output generated/021/1000
evidence-platform generate 10000 --output generated/021/10000
evidence-platform generate 100000 --output generated/021/100000
evidence-platform validate generated/021/1000
evidence-platform index generated/021/1000
evidence-platform index generated/021/10000
evidence-platform index generated/021/100000
evidence-platform freeze configs/acceptance.json --output artifacts/frozen-021.json
evidence-platform run artifacts/frozen-021.json --datasets generated/021 --output artifacts/runs-021
# 将 RUN_ID 替换为实际输出的目录名
evidence-platform report artifacts/runs-021/RUN_ID
evidence-platform replay artifacts/runs-021/RUN_ID --datasets generated/021
```

`report` = 日志核对 + 统计复算 + 归档候选正文自校验；`replay` = 与原始数据、真值和版本绑定的独立验证重放，且只以 C 中正文作判定证据（数据完整性校验另行扫描全库）。不能把只核对哈希称为证明原计算正确。

## 数据用途和模式

- `--purpose interface_acceptance`（默认）：小样本与系统吞吐验收。S1三个划分各有12种类型、每种1个独立实例，覆盖完整仍不等于足以评估方法。
- `--purpose method_evaluation`：需S2起且每种类型每划分至少3个独立实例；不满足时拒绝。满足覆盖门槛也不自动成为论文级数据。
- `--mode throughput`（默认）：任务数随数据块增长，用于系统吞吐；固定任务周围的竞争不会随全库记录数自动增长。
- `--mode controlled_noise`：固定36个核心任务与实体，单独增加匹配目标端点的非证明干扰；模式单独进入版本化配置。属于合成结构竞争，不是自然语言鲁棒性。

示例：

```bash
evidence-platform generate 10000 --purpose method_evaluation --output generated/evaluation-s2
evidence-platform generate 10000 --mode controlled_noise --output generated/noise-s2
evidence-platform plan 10000000
evidence-platform generate 10000000 --output generated/s5-prefix-021 --stop-after-shards 1
evidence-platform generate 10000000 --output generated/s5-prefix-021 --stop-after-shards 1
```

每个完整数据集保存 `split_audit.json`：split×task_type覆盖、缺失警告、实际正文中的实体/证据/实例家族跨划分重叠检查。固定noise模式使用允许的公共目标词造成候选竞争，不产生新的证明关系。

## 方法注册

目前注册两个确定性接口桩：`DummySearchMethod@1.0.0` 和 `TailAcceptanceStub@1.0.0`。后者参数 `offset_count` 控制从第几个公开候选开始。它们不使用seed，重复seed不是随机鲁棒性证据。

配置明确填写 `method_name`、`method_version`、`method_parameters`。注册信息位于 `methods/registry.py`，新方法正常只需新增实现、登记工厂/版本/参数范围及测试，无需改预算、验证器、运行器或报告规则。未知名称、版本、参数和实际执行身份不一致会明确失败。

## 使用范围与文档

仍为 **cooperative_subprocess**，`security_acceptance=false`；只允许受信任研究代码。没有严格文件系统沙箱。独立 I/O 服务和截止时间解决本轮实测的阻塞，但不是恶意插件安全隔离，也不是实时操作系统保证。

- [本轮交付与逐项结论](docs/DELIVERY.md)
- [v0.2.4 实体 ID 与耐久日志修复](docs/revision-024/REVISION.md)
- [v0.2.3 已确认协议修复](docs/revision-023/REVISION.md)
- [完整修正说明、语义与验收证据](docs/revision-021/REVISION.md)
- [权威术语与指标](src/evidence_platform/contracts/terminology.md)
- [架构与接口](docs/protocols/PLATFORM.md)、[数据](docs/protocols/DATA.md)、[安全](docs/protocols/SECURITY.md)
- [版本迁移](docs/MIGRATION.md)

`docs/acceptance/`、`docs/examples/s1-review/` 和 `artifacts/final-acceptance/` 属于保留的 v0.2.0 记录，不能用当前schema冒充重放。旧原型在 `evidence_platform.legacy`。当前结果与旧协议不直接混合比较。


---

## 科研项目文档导航

需要快速了解文档分类、研究进展编号（001、002、003……）、新窗口接手资料和当前未决事项，请先阅读 **[科研项目文档导航](docs/README.md)**。

这份导航补充说明研究资料如何组织；平台技术协议、版本修订与验收材料仍以本仓库 `docs/` 下的对应文件和固定提交为准。个人本地工作区的 `code/`、`docs/` 分类不代表仓库源代码目录结构需要改变。

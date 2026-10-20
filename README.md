# selective-forgetting-evidence-discovery

Research code and experiments for discovering indirect evidence in LLM long-term memory selective forgetting.

## 平台 v0.2

本仓库为未来搜索方法提供统一的数据、权限、预算、真值、独立验证、日志与指标协议。
**当前只有 DummySearchMethod 接口验收桩，没有正式搜索方法，也没有方法排名。**

目标仓库：`ProfMonkey/selective-forgetting-evidence-discovery`（保持 Private）。
Windows 正式工作目录：`D:\codex58\selective-forgetting-evidence-discovery\`。

本轮权威要求保存在 [正式规格](docs/specifications/platform-specification-v02.md) 与 [实施提示词](docs/specifications/implementation-prompt-v02.md)。旧原型保存在 `src/evidence_platform/legacy/`，不进入 v0.2 运行器。

## 从零运行

需要 Python **3.11**（也测试了 3.12）、SQLite FTS5，以及 Git。无需 GPU、Docker、网络数据库或模型服务。

```bash
python3.11 -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell 改用： .venv\Scripts\Activate.ps1
python -m pip install -r requirements-test.lock
python -m pip install --no-build-isolation -e .
python -m pytest -q
python scripts/contract_lint.py
```

一次执行全部三档验收（会新建目录，拒绝覆盖）：

```bash
python scripts/acceptance.py --root artifacts/acceptance-001
```

该命令实际生成 1,000 / 10,000 / 100,000 条记录，流式校验并构建磁盘索引；冻结两个 K 和两个种子，执行 1,776 个独立 Dummy 任务，重算报告；再对百万/千万**目标计划的前 514 条**验证恢复一致性和篡改拒绝。最后两档不是全量性能实测。

逐步命令：

```bash
evidence-platform generate 1000 --output generated/1000
evidence-platform generate 10000 --output generated/10000
evidence-platform generate 100000 --output generated/100000
evidence-platform validate generated/1000
evidence-platform validate generated/10000
evidence-platform validate generated/100000
evidence-platform index generated/1000
evidence-platform index generated/10000
evidence-platform index generated/100000
python -c "from pathlib import Path; Path('artifacts').mkdir(exist_ok=True)"
evidence-platform freeze configs/acceptance.json --output artifacts/frozen.json
evidence-platform run artifacts/frozen.json --datasets generated --output artifacts/runs
# 将 RUN_ID 替换成上一条命令输出的实际目录名
evidence-platform report artifacts/runs/RUN_ID
```



百万/千万计划与小样本恢复：

```bash
evidence-platform plan 1000000
evidence-platform plan 10000000
evidence-platform generate 1000000 --output generated/s4-prefix --stop-after-shards 1
evidence-platform generate 1000000 --output generated/s4-prefix --stop-after-shards 1
evidence-platform generate 10000000 --output generated/s5-prefix --stop-after-shards 1
evidence-platform generate 10000000 --output generated/s5-prefix --stop-after-shards 1
```

重复命令从上一个已提交 checkpoint 继续，每次再写一片；不带 `--stop-after-shards` 会继续生成完整目标规模，请注意磁盘空间。完整恢复一致性由测试中的 1,000 条样本检验；两种大计划仅检验前缀，不能据此声称百万/千万已通过全量性能验收。

## 必读文档

- [协议、架构与接口](docs/protocols/PLATFORM.md)
- [术语与指标权威注册表](src/evidence_platform/contracts/terminology.md)
- [安全边界与剩余风险](docs/protocols/SECURITY.md)
- [数据与恢复格式](docs/protocols/DATA.md)
- [版本迁移与变更](docs/MIGRATION.md)
- [本轮验收和交付记录](docs/DELIVERY.md)

**安全验收未达严格沙箱标准。** 方法确实在独立子进程运行，接口由平台代理、令牌按任务隔离，方法没有通过参数获得真值或数据路径；但宿主未对方法进程配置独立文件系统权限。manifest 如实写入 `cooperative_subprocess` 和 `security_acceptance=false`，不得把该模式用于恶意插件的安全比较。v0.2 验证器只实现合成关系协议，不能代替自然语言推理判定。

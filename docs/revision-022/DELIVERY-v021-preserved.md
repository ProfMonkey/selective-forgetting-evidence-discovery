# 平台 v0.2.1 修正交付报告

本轮在现有 `ProfMonkey/selective-forgetting-evidence-discovery` 项目修正，沿用 `work/platform-foundation-v0-1` 和草稿 PR #1；参考远端提交71e0a25，开始时重新核对状态，无额外远端提交或本地用户改动。保持Private，不操作echo-trace、不强推、不合并。

## 逐项结论

| 要求 | 结论 |
|---|---|
| 数据划分 | 复现原S1三个split各缺8种类型；新S1每split每型1实例、S2为4、S3为34，实际核心实体/证据/实例家族跨split重叠为0；S1仍限接口验收 |
| 矛盾与恢复 | 保留旧非单调候选验证规则；显式区分存在正向子集、全相关事实冲突与当前C判定，不擅改recoverable；增加子集/否定/冲突诊断 |
| 方法注册 | 受控名称、版本、参数校验与实例化；配置、manifest、任务、事件和worker身份核对；两个行为不同的验收桩切换成功 |
| 超时 | 复现旧250ms阈值下约856/875ms同步阻塞；改为可终止I/O服务+有界非阻塞JSON；新350ms慢服务探针含清理约352ms，后续任务正常 |
| O/C异常语义 | 取消超预算自动O→C；保留最近显式合法提交，未提交为空；恰好满、超额、捕获后返回、异常退出均有测试 |
| 资源上限 | 查询上限与大消息为resource_limit，真实越权仍illegal_access；不把合法资源耗尽当作弊 |
| 验证重放 | 区分哈希核对、统计复算/归档C自检、原始数据绑定重放；同步修改哈希后错误结论仍被拒绝；只打开C |
| 规模与标签 | throughput只作系统吞吐；独立controlled_noise固定36任务增加词面竞争；修正多端/别名的图跳数与支持条数混淆；不宣称自然语言同义检索 |
| 安全与复现 | cooperative_subprocess / security_acceptance=false；不使用seed的验收桩不作随机鲁棒性证据；无跨规模/K的主要总排名 |
| 新发现的日志持久化 | 首轮936发出、931持久化，report已拒绝；补终态fsync、文件身份、持久化条数及事件对账；故障注入要求incomplete，失败记录保留 |

逐项文件、测试名称、复现分类和语义细节见 [REVISION.md](revision-021/REVISION.md)。权威定义见 [terminology.md](../src/evidence_platform/contracts/terminology.md)。

## 测试与实际验收

Python 3.11.17、3.12.14各 **78 passed、0 failed、0 skipped**。包括原有51项及新增划分/实体泄漏、身份/参数、慢服务/启动、部分/大/错误IPC、候选阶段提交、资源上限、原始验证重放、更新哈希后的错误判定、日志尾部丢失拒绝等测试。另独立手工事实fixture扩展验证了正向、否定、两者同时、缺失、替代与别名预期。

| 档位 | 实际记忆数 | 任务总数 | 每split任务数 | 每类型每split实例数 | 完整生成+校验+索引+竞争审计约耗时 |
|---|---:|---:|---:|---:|---:|
| S1 | 1,000 | 36 | 12 | 1 | 0.64秒 |
| S2 | 10,000 | 144 | 48 | 4 | 4.89秒 |
| S3 | 100,000 | 1,224 | 408 | 34 | 47.46秒 |

用途interface_acceptance；K=[2,10]，seed=[20261020]，heldout_test。每个桩936任务，两桩共 **1,872** 个独立运行。两组日志的实际持久化计数与排程一致，统计复算逐字相等，原始数据/真值/版本绑定重放全部一致；分别读取C内3,432和2,964条记录，用于验证判定的C外补充证据为0（完整性校验仍流式扫描数据集，不把扫描到的其它正文交给验证器）。配置切换导致936条轨迹改变，证明注册选择生效，不作方法优劣比较。

| 桩 | 原始run_id |
|---|---|
| DummySearchMethod@1.0.0 | deeb91f68f774b7490466b53905f28f3 |
| TailAcceptanceStub@1.0.0 | b64c92f7742342b591b4687fdf2781a9 |

最终真实执行根目录：`/tmp/evidence-v021-acceptance-54a118c/`；随后所有文件逐个SHA256核对后复制到项目的 **`artifacts/revision-021-complete/`**。relocation.json记录原始与归档路径。轻量元数据进入Git：`docs/revision-021/acceptance/`；完整三档数据与两组原始JSONL保留在artifacts归档，未纳入Git。

完整可复算小样例：`docs/revision-021/examples/s1-review/`，12任务。它带归档C正文，可做统计与自校验；原始数据重放需要另指向对应的原始S1数据，不能因样例带历史replay记录便宣称当前目录独自包含完整原始数据。

S4/S5均真实写入前两片共514条，分两次恢复与一次写入哈希一致，篡改片被拒；完整1000条恢复无重漏测试通过。计划任务数12,024 / 120,024，未生成完整百万/千万，未声称其全量性能。

独立controlled_noise三档均实际生成/校验/建索引。核心36任务与划分完全相同；端点匹配文档数范围分别 **21～33、271～283、2,771～2,783**。throughput中S1共享任务的匹配数在S2/S3保持不变。这确认“全库变大”与“局部检索竞争变强”是不同自变量，而不是对正式方法的抗噪结论。

验收主进程高水位35,807,232字节；记录了构建与方法进程的各自高水位，未测全部进程同时总峰值，也没有硬内存配额。时间/内存不是跨环境性能保证。

## 已实际执行的主要命令

```bash
# 先在参考v0.2.0代码状态执行
PYTHONPATH=src:. ../.venv311/bin/python -m pytest -q
PYTHONPATH=src:. ../.venv311/bin/python scripts/reproduce_v020.py
# 修正后双版本测试
PYTHONPATH=src:. ../.venv311/bin/python -m pytest -q
PYTHONPATH=src:. ../.venv/bin/python -m pytest -q
../.venv311/bin/python scripts/contract_lint.py
# 最终完整验收；新根目录，不覆盖旧记录
PYTHONPATH=src:. ../.venv311/bin/python scripts/acceptance_revision.py --root /tmp/evidence-v021-acceptance-54a118c
# 归档后复算/原始数据重放（RUN_ID替换为上述实际ID）
../.venv311/bin/evidence-platform report artifacts/revision-021-complete/runs/RUN_ID
../.venv311/bin/evidence-platform replay artifacts/revision-021-complete/runs/RUN_ID --datasets artifacts/revision-021-complete/datasets
../.venv311/bin/evidence-platform report docs/revision-021/examples/s1-review
```

`.venv311`和`.venv`分别是本次3.11/3.12环境；从零命令见README，不要求用户复制环境路径。当前requirements-test.lock未改，运行时仍无第三方依赖。

## 保留的失败与未确定根因

1. `artifacts/revision-021-acceptance/`：首轮Dummy预声明936，日志持久化931，report拒绝。原始文件未补写、未冒充成功。证据rejected-run.json。
2. `artifacts/revision-021-final/`：100k索引中途SQLite报告只读；重新打开可写，短时句柄探针未复现，**根因未确认**。证据index-failure.json。最终改在独立临时输出目录完整执行，再校验复制回项目；这是本环境的实测处理，不宣称已证明问题完全由宿主导致。

原v0.2.0成功/失败数据与文档仍保留；本轮失败未静默丢弃。终态检查保证检测到不完整日志时拒绝，不保证所有系统故障下永不丢写。

## 版本、来源与剩余边界

本轮全部协议v0.2.1。真实完整验收的本地源码提交 **54a118c**，源码指纹 **1cdb0e5271c75ae72b8bc06651a3e2dc757cc5487f39ecc9157183de8dddac9b**。文件级对应证据见source-provenance.json；最终远端提交与CI状态记录在PR说明和交付消息，发布时逐Git blob核对本地内容。普通Git HTTPS没有可用认证，沿用已连接API创建以最新远端为父的提交并非强推。

新旧数据、预算异常C与状态计分规则已改变，**不直接混合比较**。候选验证非单调关系语义保留，诊断新增并不等于擅改研究主终点。

未实现严格OS沙箱、恶意派生进程防护、实验运行断点恢复、掉电/并发写入耐久性保证、百万/千万全量性能和真实自然语言推理。当前注册参数用整型范围校验演示；若首个正式方法需其它参数类型，应先扩公共schema与注册声明测试，不能绕过校验或自行改预算/裁判。

受信任首个方法可在开发集按注册接口接入。正式效果比较前需冻结主终点（尤其存在正向子集的恢复风险与候选一致性是不同问题）、数据模式与统计方案；S1和固定36任务的controlled_noise仍只用于验收。严格沙箱不足阻碍恶意插件安全比较，但不阻碍受信任开发接口工作。

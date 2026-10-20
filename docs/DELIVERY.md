# 平台 v0.2.2 核查与交付

仅修改ProfMonkey/selective-forgetting-evidence-discovery，沿用work/platform-foundation-v0-1与草稿PR #1。起点及推送前重新核对远端17ed78f8bf9038497e21b33bc135d316d2b4246f，未发现用户额外提交或未提交工作。未操作echo-trace，未强推、合并或变更可见性。上一版交付原文保存在[DELIVERY-v021-preserved.md](revision-022/DELIVERY-v021-preserved.md)。

## 已有能力与实际修改

已有正向支持、目标否定、二者并存与旧恢复判定计算均正确，阶段一/二边界、O/C预算、注册器、非阻塞截止、数据隔离、归档自检和原始数据重放已有测试。本轮保留这些实现。

实际修改：

- reporting.py：增加raw与异常计分后的正向支持率、显式目标否定率、二者并存率；明确全任务分母，保留旧恢复成功率/Recall/覆盖。
- execution.py、persistence.py：setup起就保留独立尝试目录；中断/写入失败保存诊断并标incomplete，报告拒绝。
- index.py、storage.py：异常路径finally关闭连接；发布前SQLite完整性与文件身份检查；保留失败临时库及诊断，拒绝原地覆盖重试。report SQL失败同样保留临时库和诊断。
- tests/test_revision_022.py：独立人工预期、raw/计分崩溃汇总、文件替换/中断/写失败/SQLite只读/报告只读测试；复用原截尾拒绝测试。
- README、协议、迁移及revision-022记录：澄清当前只检测目标显式not_link，不能声称全部关系一致；记录调查、复算与版本证据。包发布标识统一0.2.2；组件协议仍0.2.1。

## 人工案例与指标

[九例预期与实测](revision-022/manual-case-results.json)全部一致，包括完整正向、否定单独、正向加否定、缺失一条、替代支持、多端全部/缺一端、同名假相遇和当前范围外的中间边否定。详细四列布尔表及公式见[REVISION.md](revision-022/REVISION.md)。正向加否定实测P=true、D=true、candidate_conflicted=true、V=false；缺失C证据时不会从真值列出的ID补读来凑证明。

P只是当前合成结构协议的潜在恢复风险，不断言现实目标为真。candidate_conflicted=P∧D，只覆盖目标显式否定，并非全局一致性检查。方法可提交全部O，无提前筛矛盾义务。raw诊断不取消crash/timeout/illegal_access零计分；真实崩溃测试要求raw正向支持率>0而计分率=0。

例如本轮Dummy、S1、K=10、seed=20261020这一独立组：P=8/12、V=7/12、D与二者并存均1/12；不与其他规模/预算混合，不作桩效果排名。

## 两次历史持久化异常

[调查证据](revision-022/persistence-investigation.json)保留原失败路径、权限/uid/device/inode/大小/哈希和只读检查。原目录与文件哈希复核未变：

| 历史现场 | 本轮事实与未决事项 |
|---|---|
| 预期936、持久化931 | 当前任务日志与task_end仍各931；未补造缺失5条；原故障根因未确认 |
| SQLite readonly | 旧临时库仍50399条；本轮只读integrity_check发现freelist/树/页错误，不能作为有效索引；当前权限及过去重开可写不能还原当时状态，readonly根因未确认 |

两者是否同因仍未知。代码核查确认的异常连接未关闭、缺少运行诊断、失败tmp被删除等缺口已加固；没有证据将它们认定为历史根因。[故障注入诊断](revision-022/fault-injection-results.json)证明截尾、文件替换、中断、写失败、SQLite不可写可被拒绝，**不等于原故障已根治**。SIGKILL、掉电、整个文件系统不可写时不能保证诊断落盘；未完成manifest仍不能生成完整报告。

## 测试与一次完整本地验收

完整命令、初始与最终测试输出、开发期测试编排失败和环境安装失败均保留于[COMMANDS.md](revision-022/COMMANDS.md)。Python3.11/3.12契约检查通过。最终Python3.11.17为98 passed/52.67s，Python3.12.14为98 passed/56.06s；0 failed、0 skipped。对应final测试输出保留，初期97项输出也保留。

全新目录 `/tmp/evidence-v022-acceptance`，一次完整生成与搜索排程：

| 数据档 | 实际记录 | 任务数 | 每split任务数 |
|---|---:|---:|---:|
| S1 | 1000 | 36 | 12 |
| S2 | 10000 | 144 | 48 |
| S3 | 100000 | 1224 | 408 |

全部完成生成、校验、建索引。K=[2,10]，seed=[20261020]，heldout_test，两个已有桩各936任务（总1872），全为completed；每桩持久化日志、task_end、排程、事件/账本审计均936，详见[对账记录](revision-022/acceptance/run-reconciliation.json)。两桩936条打开轨迹不同，只证明配置切换有效。

两份report复算相等，绑定原始数据/真值/验证器版本的replay全部一致，C内读取分别3432/2964，C外补充证明读取0（完整性扫描仍遍历数据）。S4/S5各514条前缀恢复哈希相等，篡改拒绝；未声称全量百万/千万通过。原脚本的独立controlled_noise模式检查也通过，未增加正式方法。

全部949个产物文件已逐文件哈希验证后归档到：

`/workspace/scratch/21b6407fe524/selective-forgetting-evidence-discovery/artifacts/revision-022-complete`

轻量可审查副本：[acceptance_record.json](revision-022/acceptance/acceptance_record.json)、各桩的冻结配置/排程/manifest/report/replay、三档数据/索引manifest与覆盖表均在revision-022/acceptance。完整任务正文与事件在上述归档目录；GitHub CI也上传独立完整验收artifact。没有覆盖旧验收目录。

本地完整排程使用checkout44a9173，包源码指纹见[source-provenance.json](revision-022/source-provenance.json)。收尾发现公开__version__及已安装包metadata仍旧；本轮venv无pip，原pip安装命令失败，已明确记录并用uv --no-build-isolation --no-deps重新安装0.2.2。完整排程后包源码仅变更__init__.py的一行发布标识，算法/协议/执行路径均未改。版本对齐后对最终源码再跑双Python测试、契约检查，并对两桩全部1872任务再次复算/绑定重放；原始与最终源码逐文件映射及结果保留。没有为这一行元数据变化重跑数据生成和搜索排程，最终提交的标准CI另从干净环境执行完整验收。

## 版本、CI与可接入条件

report_v0.2.2新增聚合，旧V/Recall/覆盖定义与0.2.1一致，同一数据配置下可逐项比较；失败运行不混入有效结果。旧数据/真值/schema/预算/验证器组件版本不变；0.2.0与0.2.1不可直接合并的限制继续适用。

最终远端SHA、精确提交对应CI结果与链接在[PR #1交付记录](https://github.com/ProfMonkey/selective-forgetting-evidence-discovery/pull/1)绑定；不会拿17ed的旧绿灯证明新提交。推送后的观察结果也保存在完整本地归档github-ci-status.json。PR保持draft、未合并。

当前可用于受信任方法的开发集接口接入；本轮到此停止，不接入正式搜索。正式效果比较前须冻结P或V主终点、冲突解释、模式/用途、任务集合与样本量、预算、seed用途和统计分层。cooperative_subprocess/security_acceptance=false保持，不声称恶意插件安全隔离、自然语言检索或百万/千万全量性能通过。历史持久化根因未确认是持续调查限制，正式研究还需根据运行环境验证持久化可靠性。

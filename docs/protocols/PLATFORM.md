# 架构、接口与冻结实验

平台 v0.2.0 的跨层定义仅位于 `src/evidence_platform/contracts/`。方法内部的启发式不受命名限制；进入日志与指标的概念必须用注册表。

| 模块 | 输入 → 输出/例子 | 修改边界与验证 |
|---|---|---|
| generator.py | size,seed,shard_size → dataset_manifest.json；`generate(root,1000)` | 变更须升级 dataset/generator/template/truth；恢复与序列测试 |
| storage.py | memory_id → MemoryRecord；`store.get(mid)` | 不向方法传此对象；ID查找/流式读取测试 |
| index.py | query,limit,offset → memory_id,retrieval_score | 固定数据集级索引；禁止读取 truth；篡改与确定性测试 |
| contracts/access_protocol.py | token,operation,args → 合法正文或拒绝 | 预算与授权唯一实现；方法不可覆盖 |
| interfaces.py / methods/dummy.py | PublicTaskView,AccessProxy,seed,K → MethodOutput | 新方法正常仅新增方法文件、配置、测试；当前配置只允许 Dummy |
| worker.py | 公开 task、按运行令牌 → IPC 消息 | spawn 新进程；合作式而非 OS 沙箱 |
| verifier.py | C 中正文、隐藏目标 → VerificationResult | 候选结束后运行；不额外打开任何正文；穷举小样例验证 |
| execution.py | 冻结配置、数据根目录 → 唯一 run 目录 | 平台持有数据/索引/真值/日志；禁止方法改结果 |
| audit.py / reporting.py | JSONL、manifest、schedule → 复算 report.json | 事件与ledger核对、分母/异常规则统一；重复日志拒绝 |

契约实例：

```python
from evidence_platform.contracts.schemas import MethodOutput
output = MethodOutput(task_id="t_public", candidate_memory_ids=["m_opened"])
assert MethodOutput.from_dict(output.to_dict()) == output
```

未来方法实现 `run(task, access, seed, open_budget_count)`，通过 `access.search` 分页获取候选，通过 `access.open` 读正文；最终只返回 MethodOutput。注册新方法前需要扩大配置的明确允许列表、更新注册表和 CI 测试；不能反射式加载任意模块路径。Search-only 固定索引，End-to-end 是未来另一个实验类型，本版拒绝该类型，不能混排。

冻结配置包括规模、K、种子、划分、索引可见字段、超时、查询安全上限、计分与聚合。canonical JSON（排序键、紧凑分隔、UTF8、末尾换行）SHA256 生成后才能运行；拒绝配置哈希不匹配及未知字段。数据/索引/lookup 哈希先验证，所有组合进入排程。正式输出目录随机 UUID，新建且不覆盖。

开发集可调试；验证集可选超参数；留出测试只用于冻结后评价。看过测试结果后改方法/规则必须建立新实验版本。当前 Dummy 测试只验收接口，不形成研究结论。旧实验与新协议不直接比较。

每次运行包含 `frozen_config.json`、`task_schedule.json`、`run_manifest.json`、`tasks.jsonl`、`events.jsonl`、`report.json`。日志按任务流式 flush，不宣称支持实验中断恢复；中断 manifest 留在 running，report 拒绝把部分日志作为完整结果。生成恢复是独立功能。

相同配置可复现数据、公开检索排序和协议行为；不要求 UUID、时间戳、资源耗时逐字相同。OS 物理 I/O 缓存统一允许，不跨任务复用方法正文缓存或语义状态。所有正文读取成本以首次合法打开记账，实际系统调用数不等于 K。

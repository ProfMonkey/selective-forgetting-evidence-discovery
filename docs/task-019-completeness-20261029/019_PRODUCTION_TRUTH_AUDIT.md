# 019_PRODUCTION_TRUTH_AUDIT — 生产真值独立验证

## 状态：未完成端到端验证；已完成真实源码核查和可复现运行器

基准提交：060b1aa59813a06befdee814406c329cf683cf7e。生产源码 Git blob SHA：generator.py 66b1c2af1cb770523053425b935f0bfc2d135af3；oracle.py 82c89538a56c0c77cdf144a8d29d1f1331414824；path_truth.py 57bd910457de48aa4ca3f440e191071b628bb719；evaluation.py 1cee298bc9565e9a92f6b65c06f4bf604343442e。

## 源码审计

- generator.task_block() 对 12 种模板直接写入 supports 与 gold_memory_ids，不是在生成后独立重算完整支持族。
- generator.validate() 检查 gold_memory_ids == union(supports)、任务对齐、哈希、split 和 ID 顺序；不证明每条支持有效、包含极小或无遗漏。
- oracle.minimal_routes() 对最多 12 个事实做子集穷举；超限后转入 path_truth.routes()。
- path_truth.routes() 只支持单目标、link、已知有限时间区间、纯 link 图、传递规则恰为 {link}，且无 inverse/conversion/interval-coverage。超出时失败关闭，不能宣称通用规则完备。

## 实际执行尝试

运行器：research/task-019/run_production_truth_audit.py。命令：

    python research/task-019/run_production_truth_audit.py

当前执行容器只有任务 018 研究包，没有仓库 src/ 生产包；git clone https://github.com/ProfMonkey/selective-forgetting-evidence-discovery.git 因 DNS 失败（Could not resolve host: github.com）。真实运行器返回 BLOCKED_IMPORT、退出码 2；stderr 为 ModuleNotFoundError: No module named 'src.evidence_platform'。本轮没有生成生产数据，也没有把人工重建的模板冒充生产输出。现场位于 research/task-019/local_attempt/，含 stdout、stderr、参数、环境和哈希清单。

在完整仓库根目录运行后，脚本将直接调用生产 generator.generate() 生成 1,000 条合成 interface-acceptance 数据，运行 generator.validate()，再用任务 018 独立 oracle 对每个任务重算。它保存参数、数据、stdout/stderr、退出码、manifest 与文件哈希，并拒绝覆盖既有输出目录。

## 结论

生产参考真值尚未被本轮实际独立重算。已证明 validator 的检查条件不足以证明完整性，但不能据此断言现有 12 个模板实际存在错误。需在完整仓库环境执行运行器并检查不支持规则组合。该合成数据不是确认性实验。

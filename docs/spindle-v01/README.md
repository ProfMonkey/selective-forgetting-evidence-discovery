# 五批研究运行入口

```powershell
python -m pip install -e .
python -m pip install -r requirements-test.lock
python -m scripts.spindle_cycle --root artifacts/spindle-cycle-001
```

输出目录必须不存在。流程依次完成：平台与可控数据、方法定义、1万高预算及逐前缀评估、开发消融与验证冻结、独立测试及10万/100万规模扩展。每级重查此前全部日志哈希、账本和绑定数据复算；任一失败停止并留下 failure.json，不宣布完成。

数据为单独的 mechanism_controlled_v1 模式：108个固定核心任务，开发/验证/测试各36个，12类每类每拆分3个实例。背景扩展保持第一万条的全部记录不变，真实生成完整百万条语料与索引；不表示运行了百万个目标任务。数据私钥保留在 checkpoint.json，复现实例应保留该文件或原始数据。

1万条开发集单因素改变干扰、链长、路径数、分支、环、重复，固定其余参数。当前四方法使用相同公开权限与平台资源上限，但旧方法自身保护不重构。完整支持参考由声明式链构造，与小分量独立子集枚举交叉核查，并通过全语料流式验证排除额外结构化证据。

输出以 summary.md、metrics.csv、group_metrics.csv、threshold_costs.csv、cases.md、manifest.json 为入口。每个 runs 目录保留原始 tasks/events、逐前缀曲线、候选正文、角色分类、停止原因和哈希。内存为 IPC 边界采样的进程峰值，时间含子进程和日志开销，不冒充纯算法微基准。

只承诺本机实际运行的规模，不外推亿级；独立测试结束后不据其结果修改冻结规则。方法定义见 METHOD.md。

研究批次使用 scripts/chunked_execution.py 作为持久化适配器：沿用平台 execute_task 的权限、预算和独立验证，每个任务结束后一次性原子发布不可变 bundle，再在全部完成后原子发布 tasks/events 流。它避免长时间对已发布文件追加写，保留原平台追加式执行器及其检测，不改变三种旧方法。bundle 和标准日志分别哈希、最终复算；额外归档内存及耗时单独记录。

本次实际完成结果见 [研究结论](results/FINDINGS.md) 与 [完整汇总](results/summary.md)，最大规模为100万条。实验包包含完整日志与重建配方，不附大索引二进制。

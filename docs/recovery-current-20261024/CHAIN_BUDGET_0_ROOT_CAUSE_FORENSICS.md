# 历史链任务取证

旧JSONL 163条、71626字节，最后phase1_sealed；少proof_submission、proof_receipts。包含两条候选尾事件的内存字节SHA为`4727c1848658ee2d9c29e0146a1903fc20ad5ae6dd22dd273f1eec497274e0b4`，与原报告预期完全一致；末哈希与独立信任注册表签名匹配。没有保存候选JSONL，没有补写原件。

**定位：完整日志图像形成并被哈希之后，最早可检查前缀副本留存之前。** 精确历史进程/外部删除动作无法从证据唯一确定。实证复现的直接软件缺陷是可变活文件与旧完成状态脱钩，而不是算法从未提交。B3允许区分此边界，不把新注入的截尾动作冒充历史调用栈。

| 假设 | 状态 | 依据 |
|---|---|---|
| 算法证明提交前退出 | REJECTED_WITH_EVIDENCE | 原全文哈希和独立签名都与包含两条尾事件的内存候选完全匹配，原报告与候选证明相符 |
| 仅在内存产生未写出 | REJECTED_WITH_EVIDENCE | 源程序关闭日志后读取实际文件算全文SHA，完整图像已可读；物理介质耐久性另论 |
| 未flush/close | REJECTED_WITH_EVIDENCE | 源程序with关闭后读全文hash；缺fsync是耐久性缺口，不能据此认定历史断电 |
| 最后写入时中断 | UNRESOLVED | 完整图像已哈希排除从未形成完整图像，但后续持久化/复制的具体中断无历史信号证据 |
| 覆盖/截断 | CONFIRMED | 旧单文件可变且旧完成状态不会随截尾失效；真实旧函数临时副本复现。具体历史截断者未知 |
| 任务异常被吞 | REJECTED_WITH_EVIDENCE | 不支持原证明未生成；原报告阶段已完成与认证完整图像一致，不推断所有OS异常 |
| 半行被忽略 | REJECTED_WITH_EVIDENCE | 现存163条均完整JSON且末尾换行，无半行 |
| 提前hash或hash后变动 | CONFIRMED | 源码hash在写入关闭之后；预期完整SHA与现存前缀SHA不同，证明完整图像至留存前缀间发生变动 |
| 打包/复制/解压丢尾 | UNRESOLVED | 当前检查有效ZIP副本均相同前缀；不能唯一定位更早传输动作 |
| SQLite双提交竞争 | REJECTED_WITH_EVIDENCE | 历史SQLite是只读语料，没有原事件事务账本；新账本错误另行注入 |
| run_id冲突 | UNRESOLVED | 旧外层独占目录有保护；底层日志a模式不独占存在软件缺口，不能据此宣称历史确实重名 |
| 退出码/信号误报 | UNRESOLVED | 历史没有完整OS信号日志；新控制实际记录0/7/-9，不伪造历史exit |
| OS/外部存储 | UNRESOLVED | 当前Linux环境不能替代历史机器证据；不猜杀毒/Windows故障 |
| 完成标记与活文件脱钩 | CONFIRMED | 旧完成报告在实际活日志丢尾后仍显示已交付；缺独立副本及消费/归档复验。before失败after通过 |

取证原件、mtime、末行、每行解析、hash见artifacts/recovery-current-20261024/FORENSICS.json；ZIP副本见ARCHIVE_FORENSICS.json。当前实际检查的旧ZIP均按CRC结果记录，不套用其他未留存环境的损坏状态。

原163条及历史NA保留；新配对30配置×5K=150个新ID运行，55份实际证明独立重放。影响范围限定于旧chain_budget-0的证明交付，仍对其全部方法/K配对重跑，而非只补胜出方法；派生表保留新旧映射，不把新分数回填旧文件。

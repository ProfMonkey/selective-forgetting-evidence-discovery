# 缺失日志取证

状态：本轮已执行的统一开发比较；不是全新确认性实验。原A/B、D01=B、link授权、包含最小、SR主ER辅及所有失败规则不改。

原chain_budget-0-spindle-K16当前71626字节/163事件，最后phase1_sealed；seal163有效，terminal声明165。原报告log_sha256=4727c1848658ee2d9c29e0146a1903fc20ad5ae6dd22dd273f1eec497274e0b4；当前和两个旧ZIP中的字节sha256=bfb4a4d87e2bdaf91da79a2e30fab4dbeca4fd84ba60e8bdfd26c2691b5de101，三个副本相同且ZIP CRC读取成功。不是重新解压即可补回的缺项。缺失的是末尾2条事件；无法判定未写、曾写后丢失还是底层持久化异常。没有文件系统原始写入/对象版本，根因继续UNKNOWN。

本轮额外发现：旧TERMINAL_DELIVERY_FAILURE.json的original_delivery_log_sha256字段误放当前日志hash。这里用原报告与实际字节重新区分，**只补充勘误，不修改该历史文件**。取证JSON给出两个ZIP路径、成员名、字节和哈希。

保留可独立验证阶段一SR；proof raw/adjusted NA_PENDING_ATTRIBUTION，未伪造0/1、未拼造事件、未重跑同名任务。新单元全部通过fsync+日志哈希+终点计数+原子报告交付和独立签名重放；这只能降低未来风险，不证明历史根因已修复。

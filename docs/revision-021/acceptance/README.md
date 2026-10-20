# v0.2.1 真实验收元数据

本目录保存两组936任务验收的配置、manifest、排程、报告与已执行的原始数据重放记录，以及三档数据/划分/候选竞争元数据。完整原始数据与JSONL位于项目artifacts/revision-021-complete，不进入Git。因此不能对本元数据目录运行report冒充完整复算。

可审查的完整12任务小样例位于../examples/s1-review。`evidence-platform report docs/revision-021/examples/s1-review`可以重新统计并自校验归档C；只有另外提供相同原始数据和真值的replay才是原始数据独立重放。历史verification_replay.json仅记录创建时已经执行的重放，不表示当前样例包含全库原始数据。

全部为接口/吞吐验收，不是正式搜索方法比较；确定性桩不使用seed。

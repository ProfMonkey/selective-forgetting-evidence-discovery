# 三档全量验收的轻量记录

`acceptance_record.json`、三档 dataset manifest、冻结配置、run manifest、任务排程和汇总报告来自同一次真实 1,776 任务验收。完整生成数据和全量 tasks/events JSONL 不进入 Git；它们仍保留在本次工作目录 artifacts 下。

此目录是**元数据归档**，缺少全量原始日志，不能对本目录运行 report 冒充复算。执行 `python scripts/acceptance.py --root artifacts/new-acceptance` 会重新生成数据和完整日志并自动复算。

可直接审查和复算的完整轻量闭环位于 `docs/examples/s1-review/`（16任务、两预算、两种子）：

```bash
evidence-platform report docs/examples/s1-review
```

本轮验收都是 Dummy 接口测试，不是正式搜索能力比较。

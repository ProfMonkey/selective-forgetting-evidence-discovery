# 恢复完成（2026-10-27）

原始运行已恢复并通过全部交付/家族归档哈希核验；没有重跑搜索。归档修复5项专项通过，完整测试533项通过。两个证据包均已保存，见[DELIVERY.json](DELIVERY.json)；独立重放见[REPRODUCE.md](REPRODUCE.md)。候选不合格的结论保持不变。

以下为中断时的历史交接记录，仅保留过程证据，其“未完成”状态已经解除。

---

# 环境恢复与未完成交付

## 当前状态

研究运行、筛选与最终完整性检查已完成；候选不合格，保留v1。新的完整证据包没有成功保存。REPORT.md/RESULTS_OBSERVED.json是实际工具输出的持久记录，不是原始日志替代。

原工作目录：
`/workspace/scratch/b51595a2d348/search-cost-20261027`

必须先恢复和保留：

- `artifacts/search-cost-20261027/development-attempt0/ROWS.json`
- `artifacts/search-cost-20261027/development-attempt0/raw/*.zip`：240个，合计454,990,820字节。
- `artifacts/search-cost-20261027/development-attempt0/runs/`：含14380个执行单元的签名日志、报告、公钥注册、不可变对象、SQLite账本及COST。
- `artifacts/search-cost-20261027/DEVELOPMENT_SUMMARY.json`
- `artifacts/search-cost-20261027/TASK_RESULTS.csv`
- `artifacts/search-cost-20261027/FINAL_INTEGRITY.json`
- `evidence/search-cost-shared-credit-20261027/SUBGROUP_RESULTS.csv`：240个分层单元。
- `artifacts/search-cost-20261027/components/`、`recheck/`、`failures/`及所有pstats来源。
- `/workspace/scratch/b51595a2d348/cost-full-tests-final.log`：已观测532通过。
- 归档修复后的测试可能未完成，不得标为通过。

原始已验收历史输入仍有持久版本：Library文件libfile_5c1266c3c8bc81918bd3d818664f755b，SHA256 bedf03aa274666da9792cc1623dd3caa2fe7b92401a92b7b67ab71603aec7636。它不包含本轮新14380单元，不可冒充本轮归档。

## 恢复原环境后

先检查所有原文件与FINAL_INTEGRITY和COMPLETE中240家族ZIP的SHA。保留每份失败/部分归档；遇到已有不同字节文件拒绝覆盖。不要因为当前不可访问就宣称原始数据已持久保存或确定丢失。

```bash
export PYTHONPATH=/workspace/scratch/b51595a2d348/runtime-deps:.:src:scripts
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pytest -q tests/test_search_cost_diagnostics.py
python -m pytest -q
python scripts/contract_lint.py
python scripts/search_cost_package.py
```

search_cost_package.py为后缀错误的修复版本：自动枚举实际根文件，检查PROGRESS.jsonl等必需项。不减少任何日志。该修复代码和新增回归已保存在分支，但云环境断开使运行验证未完成。测试通过后再打包；如存在历史/部分输出，先保留现场，再用新命名完成交付，不能删除或覆盖失败证据。按Library技能保存两个归档并记录实际文件ID及SHA，最后提交完整证据索引。不要启动确认实验或调新参数。

## 若只能启用全新环境

先取得原始数据包与冻结代码c951cb9e41c33b54d3dc6b2bec7bf5947ea242dc，验证数据/源码/方案哈希，保留原先结果记录。若能恢复原始240家族ZIP，应独立重放，而不是重跑搜索替代原件。

若原始本轮字节无法恢复，任何重新执行必须明确标注为“新复现批次”，不可写成“找回历史原始运行”。使用独立输出目录、同720个已暴露开发任务/五预算/四方法/seed0/既定顺序与筛选门槛；不重新挑任务、改参数、接触确认集或选择最快重试。新生成日志和耗时不作为本轮历史原件。已有结论是候选失败，不得靠复现批次改写既定准入条件。


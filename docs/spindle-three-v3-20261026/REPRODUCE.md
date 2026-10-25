# 复现

仅development；需要Python3.12、pytest8.3.5、cryptography50.0.2、networkx3.4.2、numpy2.3.5。原始development数据包从既有下载索引取得，解压至仓库同级dev-inputs，保持artifacts/closure-20261024/new-benchmark-v2相对结构；不得加载heldout库。配置记录全部输入哈希。研究者TRUTH/TASKS只由受信运行器和评估器读取，方法只有公开输入与访问代理。

```bash
python3 -m pip install --no-build-isolation --no-deps -e .
python3 -m pytest -q
python3 scripts/spindle_three_v3_development.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 scripts/spindle_three_v3_analysis.py
python3 scripts/spindle_three_v3_trace_audit.py
V3_REPRODUCTION=1 V3_OUTPUT=/absolute/repo/artifacts/spindle-three-v3-20261026/reproduction-after-matrix python3 scripts/spindle_three_v3_development.py
python3 scripts/spindle_three_v3_reproduction.py
python3 scripts/spindle_three_v3_case_report.py
python3 scripts/spindle_three_v3_delivery.py
```

运行器拒绝覆盖已有家族归档。独立重跑使用新的V3_OUTPUT目录，显式标明新尝试；不能挑成绩重跑或覆盖首次失败。分析需要本轮raw/rows及PRIOR_V2_PER_TASK_RESULTS.csv（原v2报告包evidence/PER_TASK_RESULTS.csv），均在结果交付包/原始分卷中。原始source执行提交在RUN_SOURCE_BINDING.json，远端发布提交树一致但提交身份不同；GitHub SOURCE_HISTORY.bundle保留本地实际运行提交，须先有base5a4132c对象再fetch。

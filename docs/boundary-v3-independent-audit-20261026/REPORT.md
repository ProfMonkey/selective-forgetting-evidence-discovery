# 边界优先 v3：新环境独立实现核验

日期：2026-10-26（Asia/Shanghai）。本轮为工程正确性核验，不是独立性能确认。

## 固定对象

唯一仓库 ProfMonkey/selective-forgetting-evidence-discovery。
源分支 work/spindle-three-scheduling-v3-20261026。
固定发布提交 d4ab62e9e8605a3883626f2de301e245b8f1ecfe。
本轮独立分支 work/boundary-v3-independent-audit-20261026。
未修改搜索方法、参数、真值、指标或历史实验结果；未加载旧heldout/calibration数据。

## 实际执行结果

Python 3.12 环境，pytest 8.3.5，cryptography 50.0.2，NetworkX 3.4.2。新工作区经认证GitHub文件读取取得src/tests与项目元数据；不是完整git克隆，不能声称已还原完整历史或全部819文件。本轮所取134个文件没有逐blob哈希核验；方法与相关测试按固定SHA读取。

1. 既有v3/v1相关测试：56 passed。
2. 扩展至搜索、真实访问门、多事实、公开两阶段流水线、独立证明案例、可靠性、路线真值、耐久交付：108 passed。
3. 新独立测试：3 passed。
4. 上述合并执行：111 passed in 10.64s。不是全库488项测试重跑。

新增测试采用NetworkX SCC condensation作为独立边界判定实现，而非调用生产函数作oracle：

- 穷举4节点全部4096种无自环有向图，每图3种左右集合（含两侧重叠）、额外未知节点，共12288组边界映射对照。
- 固定seed2026102602，2000张1至24节点随机有向图，包含自环、左右重叠、未知节点；全部对照一致。
- 固定seed2026102603，300组随机排名/重复候选/正文图，K轮换0/1/4/8/16/32/64；在相同排名下扰动原始检索分数与seed，打开序列一致，唯一打开不超预算、查询不超上限、提交是已打开子集。

这些图和调度场景不是720个旧开发任务，也不是新独立性能样本；不计算或冒充SR/ER优势。

## 命令

```bash
python -m pip install pytest==8.3.5 cryptography==50.0.2 networkx==3.4.2
python -m pip install --no-build-isolation --no-deps -e .
python -m pytest -q tests/test_boundary_v3_independent_20261026.py tests/test_spindle_scheduling_v3.py tests/test_spindle_rank_aware.py tests/test_spindle_cycle.py tests/r3/test_p0_multifact.py tests/r3/test_p0_public_pipeline.py tests/r3/test_p0_independent_cases.py tests/r3/test_provenance_reliability.py tests/r3/test_path_truth.py tests/r3/test_durable_delivery.py
```

## 失败与恢复记录

最初环境无pytest，安装后相关56项通过。扩大测试范围时误用了不存在的tests/test_body_facts.py与tests/test_protocol_r3.py路径，该命令收集失败、0项运行；改用真实tests/r3路径后108项通过。未改代码以掩盖测试失败。直接git clone与git代理读取均因无交互认证失败，改用已有认证GitHub读取通道。

## 研究结论与剩余工作

本轮没有发现所检查的边界SCC语义、预算、唯一打开与原始分数独立性错误。不能从这些检查推出论文级方法优势，也没有覆盖所有输入或全库集成配置。

此前开发报告K16：边界版94.857%、v1 94.061%、Rank-best94.640%；这些是旧结果，不能当成本轮新实验。相对Rank-best约+0.217个百分点，描述性区间跨0。

用户要求的新独立任务性能确认尚未执行。必须先落实未参与开发的新任务家族，核对与所有已暴露家族的结构去重，固定数据、五档K、对照、参数、终点、分层、统计与资源约束，再运行。不能把旧development重跑、旧已暴露heldout或换ID的相同图包装成独立确认。当前工作区未取得历史FAMILIES/完整数据包，故本轮未声称结构去重或新确认集准备完成。没有运行新增性能矩阵、没有新SR/ER结果。

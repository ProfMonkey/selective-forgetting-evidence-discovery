# 边界优先 v3 运行优化验收（2026-10-26）

**结论：修复缓存后，正确性验收通过；本次配对实验没有证明整体耗时有效下降。**

## 版本、数据和冻结方案

唯一仓库 `ProfMonkey/selective-forgetting-evidence-discovery`，交付分支 `work/boundary-v3-runtime-optimization-20261026`。远端输入HEAD为 `1ab4405073f59bc7e59bc1027edd8df986a8b431`，完整原始冻结策略为 `91330f64a16ae0ef3675198112277de3a2b1df99`。后者逐字节保存在测试fixture，不是只替换优化模块中的SCC函数。四方法使用同一当前权限门、证明验证器和公共流水线；Rank-aware v1、Rank-best未修改。完整实现哈希见 configs/boundary-v3-runtime-acceptance-20261026/SOURCE_HASHES.json。

远端886个blob核验：882本地精确匹配，2个有意修改的策略/测试文件，2个历史Git bundle未在本次工作副本物化；无未核验的历史Python文件混入运行，远端bundle不删除。

PLAN在测量之前冻结，SHA256为 `6c420c3453e920ba6fd8e658bc12e4fa7dab73ab58cae6934b6d116d37f9dbbc`。每层chain、multiroute、hub、negative各取排序前两个完整development家族，每家族3变体，共8家族24任务；不是按结果或速度选样。K=4/8/16/32/64，四方法，四次非剖析重复，预先固定四行Williams交替顺序，每方法两次预热。共1,920次计时；另240次cProfile剖析（每层首家族的全部变体）。同一主机、同一进程串行、CPU0固定、BLAS/OMP=1，Python3.12.14，AMD EPYC 9V74，SQLite只读。环境记录随交付保存。

使用已暴露development原始数据，仅诊断运行效率和语义，**不是新确认实验或方法优越性证据**。数据来自已保存的controlled_data_and_truth_20261025.zip（Library ID libfile_b3cd67846ae48191861fabad20f9c7f4），按DATA_INVENTORY校验11个文件，没有重新生成。原ZIP随证据包inputs提供；家族/种子/真值/原生成时间以原manifest为准。冻结方案绑定TASKS/FAMILIES/TRUTH及development数据库SHA256，运行前强制验证。未覆盖历史确认结果，未调用付费服务。

## 修复和测试

输入版本新增测试5通过、相关测试98通过、完整套件515通过。但完整冻结实现差分发现缓存失效漏洞：重复边不改变边集合，却可能让此前被max_depth挡住的查询通过较浅来源进入cursor。仅按graph_revision缓存会遗漏新查询边界状态。修复为(graph_revision, query_revision)，每个真正新增cursor递增查询修订号。权重、参数、预算、排名/浮点求和顺序与指标未变。

失败种子2026102611、case18、完整反例和修复前源码均保留。增加固定反例和500组完整冻结策略逐事件差分；保留四节点穷举、2,000随机图及图变化/缓存重用测试。最终专项10 passed in 0.88s，完整套件520 passed in 59.61s，contract_lint退出0；原始测试输出在evidence和证据包。

另修复验收工具schema错误：最初引用不存在的negative_claim_observed，改为真实observed_support_state，并比较全部正负实际提交证明；增加回归，失败目录保留。

交付后全文件审计还发现旧尝试10份活动JSONL尾部缺失；相应不可变交付对象完整，SHA256及签名匹配。已确认的流程缺口是run级初次验证后缺少整批完成前复验，导致副本后来变化仍被标为COMPLETE。修复为完成日志只读、整批最终verify_delivery和SHA256核验，增加交付后损坏回归，完整重跑原冻结顺序。**导致那10份活动副本改变的具体进程或底层文件系统机制尚未定位，不能声称底层根因已全部查明。** 原受损副本与不可变完整对象原样保存在failures/live-log-attempt0，不覆盖或补造。旧批次不计入通过结果。实际资源还包括旧2,160次运行和预热、首次schema失败；没有重跑完整21,600单元确认矩阵。

## 独立一致性验收

最终2,160次测量/剖析运行交付核验通过；2,844份证明支持且事实最小。冻结/优化540对（计时480、剖析60）精确相等：正文打开次序、完整查询/返回ID、查询数、唯一正文数、候选提交、全部正负指标/可靠性/来源指标、真实证明内容及实际主张结果。全部native policy trace也540对逐事件相等；独立运行身份/密钥不同，不要求签名日志字节相同。

NetworkX从合法观察日志独立重建SCC、可达性、边界、RRF和公平轮次，1,080次运行、12,950次选择通过。全部方法无重复正文计费、无K越界、无ACCESS_VIOLATION/BODY_LIMIT，终点签名可信，正文内容及SR/ER独立重放重算通过。完整报告、JSONL、注册公钥、检查点、不可变对象和SQLite交付账本均保留。

## 实际计时

表为execute平均墙钟毫秒，包含完整签名日志和公共评估；完整持久交付及独立重放另在TIMING_SUMMARY报告。每个单元24任务×4次。配对加速比：先每任务四次取中位数，再对旧/新比值取任务中位数；不等于均值之比。大于1才表示变快。区间按8个家族为簇，在四层内重采样10,000次，seed2026102612；变体和重复不当作独立样本。仅为此小样本的描述性计时区间。

| K | 冻结v3 ms | 优化v3 ms | Rank-aware v1 ms | Rank-best ms | 配对加速比 [家族95%区间] |
|---:|---:|---:|---:|---:|---|
| 4 | 34.544 | 44.199 | 43.466 | 26.037 | 1.0138 [0.9761, 1.0383] |
| 8 | 39.034 | 39.152 | 36.065 | 21.404 | 1.0082 [0.9807, 1.0171] |
| 16 | 83.854 | 84.132 | 73.626 | 63.010 | 1.0001 [0.9947, 1.0036] |
| 32 | 103.601 | 102.415 | 89.171 | 63.368 | 1.0080 [0.9832, 1.0385] |
| 64 | 103.469 | 102.118 | 88.839 | 62.609 | 1.0034 [0.9876, 1.0243] |

主要K=16：83.854→84.132ms，配对加速1.0001×，区间覆盖1。K=4平均34.544→44.199ms有长尾回退，不能只展示中位数而隐去。所有预算区间均覆盖1，不能宣称整体性能优势。

| K | 旧/新SR相同 | 旧/新ER相同 | 平均唯一正文 | 平均查询 |
|---:|---:|---:|---:|---:|
| 4 | 0.157407 | 0.355291 | 4.0000 | 3.9167 |
| 8 | 0.453704 | 0.635317 | 8.0000 | 6.5000 |
| 16 | 0.944444 | 0.984127 | 14.4583 | 10.8333 |
| 32 | 1.000000 | 1.000000 | 16.7500 | 13.3750 |
| 64 | 1.000000 | 1.000000 | 16.7500 | 13.3750 |

SR为正向adjusted search，ER为正向ER_fact_open；空分母保持NA，平均仅包含适用任务。四方法全部统计及完整交付耗时见TIMING_SUMMARY，逐次任务见TASK_RESULTS.csv，全部正负指标和证明见原始报告。

## 模块剖析

每方法60次剖析累计秒数。累计锚点含子调用；检索和正文含自身日志，日志含JSON/fsync；这些列重叠，不能相加。原始pstats保留全部调用者、自耗时、累计时间、次数。剖析时间不作为非剖析加速比。

| 方法 | 边界图 | RRF score | 检索含日志 | 正文含日志 | 日志event | verify_proof |
|---|---:|---:|---:|---:|---:|---:|
| frozen_boundary | 0.108920 | 0.015638 | 0.312905 | 0.353978 | 2.647314 | 0.217547 |
| optimized_boundary | 0.058500 | 0.015348 | 0.314223 | 0.350311 | 2.631454 | 0.218015 |
| rank_aware_v1 | 0.000000 | 0.013297 | 0.298804 | 0.339100 | 2.165509 | 0.213739 |
| rank_best | 0.000000 | 0.000000 | 0.341988 | 0.364982 | 1.309699 | 0.214205 |

优化版剖析总8.034s：边界图0.0585s（0.73%），RRF score 0.01535s（0.19%），日志event2.631s（32.75%），其中fsync排他self2.203s；SQLite self0.0772s，JSON全局self0.8758s。边界锚点相对旧0.1089s约下降46.3%，不能理解为总运行加速46.3%。其余显著开销含参考真值/指标中的entails、closure、consequences和数据类/哈希。verify_proof不包含所有真值计算。PROFILE_SUMMARY列出了各方法top self函数。

研究了重复weight/score调用，但评分核心不到0.2%，全部消除也无法实质降低总耗时，未引入缺乏收益支持的额外实现改动。日志逐事件写入、fsync、哈希、完整候选状态与签名是当前审计合同的一部分；没有删事件/状态/证据，也没有通过批量fsync改变逐事件持久性。当前主要剩余瓶颈是持久日志及公共求解/评估；本轮不修改其语义或持久性。不开发新搜索策略或重复重构已通过代码。

## 交付与复现

代码、回归、冻结配置和本报告位于交付Git分支。原始证据包提供完整新旧运行、所有失败现场、CSV、pstats、完整交付对象、测试日志和原输入ZIP；INVENTORY.json记录每文件SHA256。包哈希和持久下载链接见同目录DELIVERY.json。

Python3.12.14干净检出下，先解压证据包inputs中的数据ZIP，设置DATA指向含TASKS/FAMILIES/TRUTH/SQLite的目录：

```bash
python -m pip install pytest==8.3.5 networkx==3.4.2 cryptography==50.0.2 numpy==2.3.5
python -m pip install --no-build-isolation -e .
python -m pytest -q tests/test_boundary_v3_runtime_optimization.py tests/test_boundary_v3_runtime_harness.py
python -m pytest -q
python scripts/contract_lint.py
mkdir -p artifacts/runtime-acceptance-20261026
cp configs/boundary-v3-runtime-acceptance-20261026/PLAN.json artifacts/runtime-acceptance-20261026/PLAN.json
export BOUNDARY_RUNTIME_DATA="$DATA"
export PYTHONPATH=src:scripts
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python scripts/boundary_v3_runtime_acceptance.py profile-before
python scripts/boundary_v3_runtime_acceptance.py timing
python scripts/boundary_v3_runtime_summarize.py
```

各命令必须等待完成；输出目录已存在就拒绝覆盖。重放已交付证据可直接用原数据/原签名独立验证；新执行产生新身份和签名，期望相同的是策略事件、证明和指标，不是签名字节或墙钟时间。数据与方案哈希不匹配强制终止。提交不创建PR/合并，不改工作流；工作流仅main push/PR触发，提交带[skip ci]，交付后核验本分支CI运行数仍为0。

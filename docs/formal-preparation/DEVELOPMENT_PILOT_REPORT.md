# 开发接入与复现检查报告

状态：DEVELOPMENT_ONLY。正式保留测试未访问，没有新方法胜负排名、p值或正式方法比较矩阵。

## 实际结果

- 46项unittest检查通过（原R3的26项保留，新增20项准备/基线/凭据检查），失败0、错误0。另2项旧指标函数回归通过，旧contract_lint退出0。
- 五真实算法 × 20开发案例 × K=4/8/16/32/64 × 两次独立运行 = **1000次开发运行**；不是1000个独立任务。500组同方法同任务同K重放的访问顺序、证明和日志哈希完全一致。
- 每次新建SQLite只读连接、Gate/方法状态，无跨K正文缓存；OS页缓存未清空，不声称严格冷启动。
- 每次验证：唯一打开ID≤K、候选⊆已开、证明来源⊆候选；正文只在获取阶段暴露；逐行哈希链与末端长度一致；提交证明有实际内容事件/跨度凭据；正反有效/事实最小分别核验。
- 共同结构化解析/组装器只使用C中已暴露事实，不读参考真值。评价器在提交后读取旧开发参考。Port不提供数据库/隐藏标签接口；Python反射不属于已证明的安全隔离。
- 参考与语料复用此前R3开发fixture，未生成正式数据。数据库SHA256：bd88a624e318fefc6a09aa0775e2459f1688299b661eeb465018495399bd20df。
- 实测总耗时15.621秒；进程高水位RSS 29126656字节（约27.78 MiB）。这是整进程高水位，不是逐方法峰值。逐次获取/组装耗时和检索次数保存在runs.json，无聚合胜负排行。
- 同一共享索引的构建成本沿用旧报告：数据+索引0.177338678秒、SQLite5390336字节；不能把共享构建重复算成每方法独立构建。正式目标/模型数据不同，需重新资源剖析。
- 外部模型调用0、费用0、GPU无；执行进程2CPU affinity、2GiB地址空间、CPU600秒；每阶段Gate120秒。本脚本批次600秒在run边界检查，不是独立墙钟杀进程监督器。输出本轮规模远低2GiB，未声称实时硬磁盘配额或真实OOM已验。

## 官方方法检查

BFR上游提交b55139dc1e4ea0e8aa817992af74d11955ecbfa8的examples/toy_bfr.py原样执行成功，5条作者开发示例记忆，无网络/模型。原始输出及耗时在bfr-author-toy.txt。使用作者声明的hashed BoW +本地TF-IDF fallback，不是其完整benchmark复现；未经过本平台K代理，**不得列同K公平通过**。

IRCoT真实模型未运行；新适配器在缺少真实生成器时抛MissingGenerator并被测试，未用固定句桩冒充模型。EfficientRAG/MDR/HippoRAG2/Baleen/EPGM均未运行，见文献准入表。

## 保留的首次与最终记录

pilot/为首轮1000次开发运行，未覆盖。复核发现多目标反驳不应机械将全部子目标反向，且独立核验的expected target应来自运行任务而非proof自报。因此pilot-final/重新执行相同开发清单：多目标负向标NEGATION_RULE_UNSPECIFIED、原子反向继续核验；目标检查使用明确任务目标。旧记录可追溯保留，不用新结果抹掉旧语义缺口。没有利用保留测试修改。

## 未覆盖与不能声称的内容

真实OS OOM/磁盘故障、未知污染依赖、完整L/D/S模型系统、自然语言事实识别/别名/时间、完整D01形式语言、任意大核心真值、统计区间覆盖率均未通过本轮验收。结构化开发背景与核心隔离，只能支持接口正确性，不能代表密集干扰上的方法泛化。

## 复查命令

```bash
PYTHONPATH=src python -m unittest discover -s tests/r3 -v
PYTHONPATH=src python scripts/contract_lint.py
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OPENBLAS_NUM_THREADS=2 python vendor/bfr/examples/toy_bfr.py
PYTHONPATH=src R3_FIXTURE_DIR=artifacts/reference-r3 PILOT_OUTPUT_DIR=artifacts/new-pilot python scripts/preparation_pilot.py
```

最后一条仅开发模式，输出目录必须新建；交付包提供reference-r3开发fixture。资源限制与禁网执行命令见scripts/development_checks.py；不要运行作者reproduce.sh（其可能自动调参/访问作者测试），本轮未运行该脚本。没有运行旧全套162项pytest：环境没有pytest，只运行了上述可执行检查。

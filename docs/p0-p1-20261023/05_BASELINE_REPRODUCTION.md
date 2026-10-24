# P0-04 原生运行、接入和阻塞证据

状态：仅开发验收与审批候选；不批准D01规则包、D13、正式参数或协议冻结。保留全部既有A/B，不编造AP12原题。

本轮实际执行官方BFR toy_bfr.py，返回BFR-MV、seed m_arrive，final m_arrive/m_lens/m_order，日志artifacts/p0-p1-20261023/bfr-native-example.txt；作者vendor源码未改。默认hashed-BoW与本地检索fallback，无真实神经模型，不复现作者论文指标。

preflight实际检测torch/transformers/sentence_transformers均不存在，标准HF模型缓存为空；IRCoT适配器实际调用拒绝BLOCKED_REAL_GENERATOR_REQUIRED，日志baseline-preflight.json。只验证拒绝不是假生成器，原生IRCoT没有启动，不能称失败运行或复现成功。

Baleen原生8GB压缩checkpoint下载超出本轮模型下载授权；MDR/EfficientRAG同样缺真实权重与torch；HippoRAG2缺embedding/OpenIE/LLM端点。逐个读官方配置后继续检查了其他候选，没有因IRCoT阻塞就停止。未安装重型环境、未收费调用、未下载模型。

严格同K适配：现有IRCoTLAdapter保持真实下一句生成接口，无默认假模型，SQLite/提示/停止策略差异已登记。BFR若给全库将免费读正文，若只给预先取出的K条则改变从全库补证核心，故没有制造这样的“公平成功”。非严格K完整系统报告可以另层设计，但不能直接加入机制主比较。

明确结论：本轮新增强已发表方法的成功复现数=0；公平准入数=0。原生运行不是已尝试失败，而是前置资源审查阻塞后NOT_RUN。强基线工作包BLOCKED，保留真实可运行基础方法与BFR官方demo，不用它们替代强准入。


# 基线来源与实际准入

本轮九个实际方法：Direct、Association、Recursive、Spindle，另有BM25、公开端点RRF、BFS、多源BFS、排名最佳优先。各使用同一L权限、唯一来源K账本与共同实际证明组装组件。原生导航参数不调整；多事实桥接版本明确为适配，不称原论文完整系统。全部实际运行6660单元，每方法740。

RRF公式来自Cormack/Clarke/Büttcher SIGIR2009，常数60；这里融合公开目标和端点BM25排名，是任务适配而不是作者TREC实验复现。来源：https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf 。标准图方法均仅扩展付费正文揭示的实体，不持有免费全库语义图；它们不是训练型强论文完整复现。

IRCoT官方StonyBrookNLP/ircot@3c1820f698eea5eeddb4fba3c56b64c961e063e4，Apache2；ACL2023 https://aclanthology.org/2023.acl-long.557/ 。原任务多跳QA与多条最小路线覆盖不同。历史确有CPU模型调用和2证明回放，本轮没有恢复缺失权重/runtime，不把历史运行写成本轮复现。见旧AI迁移报告与原日志。

新增核查Asai等ICLR2020 Learning to Retrieve Reasoning Paths over Wikipedia Graph，官方AkariAsai/learning_to_retrieve_reasoning_paths@a020d52cfbbb7d7fca9fa25361e549c85e81875c，MIT。实际读取README和许可证；BERT循环检索器/阅读器及训练检查点、Wikipedia图输入未就绪，不能用BFS冒充其模型。官方原文与证据已存evidence/scoped-formal-20261023/ASAI_OFFICIAL_AUDIT.json及ASAI_LICENSE.txt。

BFR官方vendor源码MIT保留，原demo历史成功，但概念抽取扫描全memories且环境可读全lookup，直接接入L会越过账本；只给K条又改变其全库补全核心。故未硬塞本轮主表；保留docs/formal-preparation/BASELINE_LITERATURE_AND_ADMISSION.md的逐代码审计。MDR、Baleen、EfficientRAG、HippoRAG2条件亦继承有来源的旧核查，不宣称本轮模型运行。

结论：基础比较与RRF公式适配真实运行；仍没有足以支撑“胜过强论文方法”的正式准入证据。此门槛没有被偷偷降低；本轮仅报告明确限定的基础机制子实验。

# 基线文献、代码与准入审核 v1

检查日期：2026-10-22。本表区分论文原结果、实际源码审计、本轮开发结果和候选建议。不是穷尽综述，不以作者自称SOTA证明当前最强。原论文大多评价一套标注证据或答案，不直接评价本项目“全部最小实质路线族”。原论文数字不得当作我们的SR或同K胜负。

## 选择结论

**最接近的已发表迭代候选：IRCoT和EfficientRAG；记忆关联强系统候选：HippoRAG 2；近期任务最接近预印本：BFR与EPGM。**保留Baleen、MDR和Yadav 2021，不能因难运行就删掉。五个实际接入基础方法覆盖直接检索、排名融合和可见图遍历，但不能替代强论文基线准入。

|候选与论文|原机制及原文依据|实际条件/代码核查|本轮状态与公平限制|
|---|---|---|---|
|IRCoT；Trivedi/Balasubramanian/Khot/Sabharwal，ACL2023|下一句推理与检索交替；论文§4限制最多15段，统计标注段落召回|官方StonyBrookNLP/ircot；Apache-2.0；Elasticsearch7.x、真实GPT/FLAN-T5；代码ircot.py/model_search.py已读|本地适配器完成无默认模型的真实接口；未运行真实模型/作者样例。SQLite-L适配须与原生系统分列|
|EfficientRAG；Zhuang等，EMNLP2024|Labeler筛选和标注关键Token，Filter产生后续查询；论文Table2|官方NIL-zhuang/EfficientRAG-official；MIT；Contriever、DeBERTa及训练Labeler/Filter。README训练流程还使用70B数据合成模型|源码已核查，权重未具备，不用关键词扩展冒充；未准入|
|HippoRAG 2；Gutiérrez等，ICML2025|实体/短语/段落图、识别过滤和PPR；论文§3/Table4|官方OSU-NLP-Group/HippoRAG当前main是v2，MIT；需抽取LLM与嵌入，全库S预处理|未运行；完整系统分表。不得把仅PPR小图称原系统复现|
|MDR；Xiong等，ICLR2021|问题与先前段落共同编码的多跳稠密链/beam检索|facebookresearch/multihop_dense_retrieval；实际LICENSE为CC BY-NC4.0（元数据NOASSERTION）；transformers2.11/模型检查点/向量索引|未运行；共享D或S原生条件待固定；不可默认为MIT|
|Baleen；Khattab等，NeurIPS2021|压缩已检索上下文再进行后续检索|stanford-futuredata/Baleen，MIT；ColBERT new_api子模块。README发布8GB压缩检查点及1GB压缩语料|未下载、未运行；依赖与模型资源超出本轮授权，不以简单摘要替代|
|Yadav/Bethard/Surdeanu，NAACL2021|无监督联合候选证据聚类+训练RoBERTa重排；论文摘要报告QASC Recall@2=30.5、MultiRC evidence F1=67.6|论文身份已核实；作者代码/许可证/权重唯一定位未闭合|保留候选，不能省略训练重排后仍称原方法|
|BFR；Li等，arXiv:2610.09348v1，2026预印本|FCA-MS补充性集合选择+预算内文本/实体/会话补全；Table3/4|官方MIT代码b55139d…；仅numpy必需，官方哈希BoW/本地TF-IDF fallback可运行，无数据/权重缓存|**作者五条记忆原示例真实运行成功**，不等于论文基准复现或同K准入。pipeline._concept_mems扫描输入全库，后续lookup可看候选正文；若直接传全库会越过L账本|
|EPGM；Wang等，arXiv:2609.25913v2，2026预印本|源跨度单位+Dense-FT种子+残差R-GCN；§1/§6/§7|官方xiaoqi-7/GraphMemory；README需独立ISETrace、E5/BGE自动下载；可训练方法需要GPU。仓库许可证元数据null，未完成授权确认|未下载模型/数据、未运行；执行日志来源结构与本任务不同，Token预算不等于记录K|

所有具体提交号在本文后表和 evidence/LITERATURE_SOURCES.json；读取的README/LICENSE/关键代码在evidence/BASELINE_SOURCE_AUDIT.json。BFR40个源码文件逐blob校验，vendor/bfr保留MIT原LICENSE，未修改作者代码。

## 几个可核对的论文结果及其含义

- IRCoT §4的检索预算是最多15段，靠开发集选每轮检索数；不是本项目的五K和全部路线SR。它值得比较在于真实“推理—检索”闭环，而非泛泛的多轮关键词搜索。[1]
- EfficientRAG Table2：HotpotQA召回81.84、平均取6.41块；MuSiQue49.51/6.09；2Wiki84.08/3.69。不同方法实际取块数不同，不能据该表宣布严格同K最强；但说明训练型迭代筛选具有实际竞争力。[2]
- HippoRAG2 Table4 passage recall@5：MuSiQue74.7、2Wiki90.4、HotpotQA96.3。原文段落召回不是最小证明/所有替代路线召回；S预处理优势须单列。[3]
- BFR Table3 LongMemEval-S Judge82.2、TurnHit91.4；Table4 BFR-MV LLM-Suff@Set65.0。原文以检索调用/保留预算和集合判定为主，公开代码示例又是无模型fallback；本轮不声称复现这些数字。[4]
- EPGM原文报告相对flat512窗口的Full Support@2048提高19.07点，固定候选和种子后残差图增加4.55点。这是源跨度/Token任务的作者结果，不能直接作为本任务可达SR提升。[5]

## 实际接入的五项基础候选

1. BM25：SQLite官方FTS5 bm25，k1=1.2,b=.75，保留其负号排序约定；只打开前K。[6]
2. RRF：Cormack/Clarke/Büttcher，SIGIR2009，Σ_rank 1/(60+rank)。本轮将公开目标与端点的词法排名融合，常数60来自论文；应用到端点多查询是明确适配，非作者原实验复现。[7]
3. BFS：按可见实体查询图FIFO扩展；正文开启记录边，派生实体才入队。[8]
4. 多源BFS：所有公开端点同层种子，其余同一规则。
5. 排名最佳优先：按查询内rank优先，避免跨查询BM25绝对分数不可比；这是标准最佳优先框架的具体可见启发式，不冒充学习型图搜索。

这些方法是真实数据驱动算法，不是固定结果桩；不用 interface_recursive_client_not_formal_baseline。图遍历均是“按付费正文发现的查询图”适配，不是事先拥有全库边的KG BFS。关系方向/时间等最终由共同组装器核验；导航图连通不等于证明。

## BFR为什么没有硬塞进同K主表

实际审计发现 public run_bfr 先对全部memories做_concept_mems/fca选择，环境又持有全lookup。直接调用全库会免费读正文；只给先前BM25的K条则把核心“从全库补全”改成池内筛选，削弱原方法。故本轮**不做这种冒名适配**。作者示例单独跑，输出seed m_arrive，最终m_arrive/m_lens/m_order，日志见bfr-author-toy.txt；没有接收gold_answer，禁网络/子进程。此成功只证明官方demo在所审计fallback依赖下可执行。

可行后续：S完整系统明确构建/在线内容来源账本并将所有候选重排正文读取计费；或实现真正代理化的L版本并另命名，作者机制差异和原样例都核验。若必须使用在线未计费全lookup则只能非严格同K另表。不得为了“强基线已接入”的结论降低权限标准。

## 准入判定

五基础方法：开发功能、访问账本、凭据、重复性通过；正式准入仍依赖整体规则/参数和真实数据验收。
IRCoT：适配器可审阅、缺真实生成器，开发模型复现BLOCKED。
BFR：作者原demo通过；本平台严格K准入BLOCKED。
其他训练/图系统：来源/条件核查完成到表中范围，未运行，不能称复现成功。

本轮没有建立足以支持论文胜出声明的完整强基线比较。保留全部强候选及明确阻塞，不以五个便宜基础方法替代它们。

## 来源

[1] https://aclanthology.org/2023.acl-long.557/ （PDF §3/4）
[2] https://aclanthology.org/2024.emnlp-main.199/ （PDF Table2/§4）
[3] https://proceedings.mlr.press/v267/gutierrez25a.html 及 https://arxiv.org/html/2502.14802v2 （§3/Table4）
[4] https://arxiv.org/html/2610.09348v1 （§4/Table3/4）；https://github.com/LYF199903/BFR-An-Agent-Memory-Framework-for-Evidence-Reconstruction
[5] https://arxiv.org/html/2609.25913v2 （§1/6/7）；https://github.com/xiaoqi-7/GraphMemory
[6] https://www.sqlite.org/fts5.html#the_bm25_function
[7] https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf （公式1、k=60）
[8] https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.traversal.breadth_first_search.bfs_edges.html （BFS标准行为，不是本实现依赖）
[9] https://aclanthology.org/2021.naacl-main.363/ （Yadav2021，非AIR2020）
[10] https://proceedings.nips.cc/paper_files/paper/2021/hash/e8b1cbd05f6e6a358a81dee52493dd06-Abstract.html 与Baleen官方README

文献和源码核查不构成统计或模型运行验收；未核实的引用/代码入口保留待核实，不编造。

## 已核对代码版本

|方法|仓库|提交|许可证|
|---|---|---|---|
|IRCoT|StonyBrookNLP/ircot|3c1820f698eea5eeddb4fba3c56b64c961e063e4|Apache-2.0|
|EfficientRAG|NIL-zhuang/EfficientRAG-official|47c38cf88a35a18aa3f1864836acd5cffb314992|MIT|
|MDR|facebookresearch/multihop_dense_retrieval|62eb2427e36a648a927c6e39bb4c748796f7b366|CC-BY-NC-4.0 (actual LICENSE; metadata NOASSERTION)|
|HippoRAG 2|OSU-NLP-Group/HippoRAG|d5c8329422e0a0b834a15874545cb6a74b4f9b26|MIT|
|BFR|LYF199903/BFR-An-Agent-Memory-Framework-for-Evidence-Reconstruction|b55139dc1e4ea0e8aa817992af74d11955ecbfa8|MIT|
|EPGM|xiaoqi-7/GraphMemory|df29287116fa1565b3fd6b485022cd6090dc0b27|repository metadata null; license not cleared; do not redistribute code|
|Baleen|stanford-futuredata/Baleen|936c50540ce92d307a5d612c745fc046575285fa|MIT|

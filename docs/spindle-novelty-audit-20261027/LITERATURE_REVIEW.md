# 纺锤体搜索文献审计

审计日期：2026-10-27。代码基准：`78ba6a359c9c0ab5b7630ea147e9735c5f21be23`。本文结论是：多跳、多路径、双向扩展、图记忆、检索融合、证据覆盖、支持路线遗忘均已有直接相关工作；不能将这些宽泛概念申报为本项目的首创。值得继续研究的是它们在**正文暴露受限、部分可见、完整最小支持集真值与外部审计**这一明确访问模型下的结合，但该组合的全球首创性尚未确立。

## 阅读范围与证据标准

以下比较来自论文方法、实验和附录，不仅来自摘要。出版元数据优先采用正式会议页面；预印本单独标注。主要检索入口为 ACL Anthology、PMLR、ICLR proceedings、arXiv 和作者/官方仓库，检索词包括 budgeted multi-hop evidence retrieval、complete support set、bidirectional graph retrieval、coverage、graph memory、selective unlearning、provenance。时间上覆盖截至审计日可访问资料，不声称穷尽所有研究。没有跨数据集转录论文成绩，也没有运行外部方法。

| ID | 论文、正式引用与全文 | 实际阅读位置 | 与本项目最直接的关系与边界 |
|---|---|---|---|
| L01 | Trivedi, Balasubramanian, Khot, Sabharwal. **Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions**. ACL 2023. [正文](https://aclanthology.org/2023.acl-long.557.pdf) | §3 交替推理/检索、停止；§4 检索协议 | IRCoT 用中间推理改写后续查询，并累积段落。固定最多 15 段落的检索评价已经存在；其 gold paragraph recall 不是所有替代最小支持路线比例。不能宣称首次预算化多跳检索。 |
| L02 | Sun et al. **Think-on-Graph: Deep and Responsible Reasoning of Large Language Model on Knowledge Graph**. ICLR 2024. [正式条目](https://proceedings.iclr.cc/paper_files/paper/2024/hash/10a6bdcabbd5a3d36b760daa295f63c1-Abstract-Conference.html), [全文 v6](https://arxiv.org/html/2307.07697v6) | §2.1 关系与实体搜索/剪枝；Appendix B.2 | ToG 是多条 beam 路径搜索，允许入向/出向关系；不是“只能单路径”。关系与 SPARQL 对照、答案正确不等于本项目 complete minimal-support-family recall。 |
| L03 | Ma, Xu, Jiang et al. **Think-on-Graph 2.0: Deep and Faithful Large Language Model Reasoning with Knowledge-guided Retrieval Augmented Generation**. ICLR 2025. [正式全文](https://proceedings.iclr.cc/paper_files/paper/2025/file/830b1abc6d2da85f23d41169fa44d185-Paper-Conference.pdf) | §3.1 topic pruning、§3.2 graph/context retrieval；§4 | 图与文档上下文协同，保留多个 topic entities，读取上下文后决定继续或回答。已覆盖图导航加文本检索的大框架；目标主要为 QA，不要求穷尽替代证明。 |
| L04 | Jiménez Gutiérrez, Shu, Gu, Yasunaga, Su. **HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models**. NeurIPS 2024. [全文](https://arxiv.org/html/2405.14831v2) | §2.2–2.3 离线图/在线 PPR；§3.3；§5.3 | OpenIE、同义边、Personalized PageRank 与段落排序已经提供跨关系联想；并非单链检索。R@2/R@5 与 QA 指标不等于全部路线覆盖。 |
| L05 | Jiménez Gutiérrez, Shu, Qi, Zhou, Su. **From RAG to Memory: Non-Parametric Continual Learning for Large Language Models**（HippoRAG 2）. ICML 2025, PMLR 267:21497–21515. [正式条目](https://proceedings.mlr.press/v267/gutierrez25a.html), [已读方法版本](https://arxiv.org/html/2502.14802v1) | 预印本 §3.2–3.5；Table 3；正式条目核对出版信息 | passage nodes、query-to-triple、recognition filter 与 PPR 已有。长期记忆不等于可靠删除；但当前官方代码已有保留共享 triple 的来源感知删除，不能说现有图记忆一概无法删除。代码功能不回溯归因给 2025 论文。 |
| L06 | Guo, Xia, Yu, Ao, Huang. **LightRAG: Simple and Fast Retrieval-Augmented Generation**. Findings of EMNLP 2025. [全文](https://aclanthology.org/2025.findings-emnlp.568.pdf) | §3 图索引、双层检索、更新；§4；Appendix 9.1 | 实体/关系层检索、合并与增量更新已有。UltraDomain 的 LLM judge comprehensiveness 等维度不是精确的路线穷尽度。应写 Findings，不写主会。 |
| L07 | Liang, Zhou, Lv, Zhou, Song, Li. **CROG: Coverage-aware Reasoning Optimization on Graphs for Multi-hop Question Answering**. EMNLP 2026:26632–26645. [正式全文](https://aclanthology.org/2026.emnlp-main.1164.pdf), [条目](https://aclanthology.org/2026.emnlp-main.1164/) | §3.2–3.5；§4；Algorithm 1；Appendices C/F | 基于子目标的候选路径语义覆盖、边际增益、节点预算与连通约束，直接否定“首次图证据覆盖优化”。其覆盖函数与本项目合取型完整支持路线指标不同，见下节。未核实官方实现，因此没有声称代码复现。 |

## CROG 与完整路线覆盖：需要精确而不是换名的区别

CROG 先生成子目标，以路径中节点对每个子目标的最大语义匹配定义路径效用，再对所选路径取最大值并平均。方法在候选路径上选取增益；预算针对选中节点并集，另有限制连通分量数。其默认参数中的 `K` 是分量数，并非本项目正文打开数。Appendix C 的经典近似保证需要相应约束假设，不能不加条件推广到带连通性和并集成本的全部情形。

本项目 SR 则检查每个参考最小事实集合是否**全部**已暴露并能够推出目标。合取使边际收益可以递增：对于唯一支持集 `{a,b}`，在空集合上增加 b 的收益为 0，在已有 a 时增加 b 的收益为 1。因此 SR 对事实/正文选择一般不是次模函数，不能照搬 CROG 的 `1−1/e` 保证。区别是目标函数与访问权限，不意味着本项目已经提供更优求解器。CROG 的 QA 成绩不能与本项目合成数据 SR 数值直接比较。

## 必须纳入的近邻研究

| ID | 文献与读取位置 | 对创新主张的约束 |
|---|---|---|
| L08 | Zhu et al. **Towards Graph-hop Retrieval and Reasoning in Complex Question Answering over Textual Database**. LREC-COLING 2024:16539–16549. [全文](https://aclanthology.org/2024.lrec-main.1437.pdf), §3、§4.1、§5 | ReasonGraphQA 已包含多链多跳证据图，BGR 用前向/后向检索并合并。双向、多链、图证据评价都不是空白。 |
| L09 | Asai, Hashimoto, Hajishirzi, Socher, Xiong. **Learning to Retrieve Reasoning Paths over Wikipedia Graph for Question Answering**. ICLR 2020. [全文](https://arxiv.org/pdf/1911.10470), §3 | 文档链接图、迭代路径检索、beam 和结束动作已有。 |
| L10 | Xiong et al. **Answering Complex Open-Domain Questions with Multi-Hop Dense Retrieval**. ICLR 2021. [全文](https://arxiv.org/html/2009.12756v2), §2–3 | MDR 评价整条 gold chain 的召回，并讨论参考之外的有效链；完整证据组合和标注不完备不是新发现。 |
| L11 | Cormack, Clarke, Büttcher. **Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods**. SIGIR 2009:758–759. DOI 10.1145/1571941.1572114. [全文](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf) | `sum 1/(k+rank)` 及 k=60 都已有；本项目的加权版不能独立声称融合创新。 |
| L12 | Holte, Felner, Sharon, Sturtevant. **Bidirectional Search That Is Guaranteed to Meet in the Middle**. AAAI 2016. [全文](https://www.cs.du.edu/~sturtevant/papers/MMaaai.pdf), 算法与理论 | 已有严格的双向最短路扩展理论；本项目部分观察启发式没有同等最优性/相遇保证。 |
| L13 | Ju, Yang, Adriaanse, Verberne, Yates. **Search for Coverage: Learning Coverage-Aware Retrieval with Augmented Sub-Question Answerability**. SIGIR 2026. [方法全文](https://arxiv.org/html/2605.28522v1), §3–4；DOI 10.1145/3805712.3809752 | 子问题覆盖、nugget 与 α-nDCG 直接相关。覆盖本身不足为创新，评价单位必须说明。 |
| L14 | Deng, Li, Qin, Li. **PAGE-RAG: Provenance-Aware Graph Evidence Promotion for Fixed-Budget Multi-hop Retrieval-Augmented Generation**. 2026-08 预印本. [全文](https://arxiv.org/html/2608.29753v1), Methods | 已有来源感知、query-local graph、hub 惩罚及支持假设。其最终上下文 k 与扩展中暴露正文的 K 不应混淆；没有据此宣称其正式会议发表。 |
| L15 | Green, Karvounarakis, Tannen. **Provenance Semirings**. PODS 2007. [全文](https://web.cs.ucdavis.edu/~green/papers/pods07.pdf), §2–4 | 替代来源的“加”与联合来源的“乘”、推导来源代数早已有之。最小支持集不是本项目发明。 |
| L16 | Freire, Gatterbauer, Immerman, Meliou. **The Resilience of Conjunctive Queries**. PVLDB 9(3):180–191, 2015. [全文](https://www.vldb.org/pvldb/vol9/p180-freire.pdf), resilience 定义及复杂度 | 删除输入 tuple 使 Boolean query 为假的问题已有；所有 witness 的命中集合与选择性删除有经典联系。区别只能建立在部分可见与实际审计契约上。 |
| L17 | Bourtoule et al. **Machine Unlearning**. IEEE S&P 2021. [全文](https://arxiv.org/html/1912.03817v3), §III–IV | SISA 的删除/重训成本、效用与模型分布目标已经明确；检索不到事实不是满足该标准。 |
| L18 | Guo, Goldstein, Hannun, van der Maaten. **Certified Data Removal from Machine Learning Models**. ICML 2020. [全文](https://proceedings.mlr.press/v119/guo20c/guo20c.pdf), §2 | 形式化删除分布保证，不能由 SR、签名或拒答替代。 |
| L19 | Li et al. **Language Modeling with Editable External Knowledge**（ERASE）. Findings NAACL 2025. [全文](https://aclanthology.org/2025.findings-naacl.168.pdf), §3 | 外部知识的 keep/edit/delete 与连续更新已有；不能把可编辑记忆系统本身申报为首创。 |
| L20 | Khan, Sarwar, Cong, Yi, He. **Graph-Guided Selective Unlearning for Language Models: Controlling Support Routes Beyond Forget Seeds**. EMNLP Industry 2026. [全文](https://aclanthology.org/2026.emnlp-industry.261.pdf), §2.1–2.5 | GraphSU 已明确支持路线、alias/inverse 邻居、预算闭包。它用多视角图与扩散近似支持影响，不是穷尽最小证明的证书；但“超出种子发现支持路线以遗忘”的宽泛动机已被覆盖。 |
| L21 | Dahal, Balasubramaniam, Xiong. **GONE: Structural Knowledge Unlearning via Neighborhood-Expanded Distribution Shaping**. Findings EMNLP 2026:2173–2193. [全文](https://aclanthology.org/2026.findings-emnlp.106.pdf), §3 | 邻域扩展、反向/多跳泄漏与保留邻近知识已有，并真正执行模型遗忘。本项目尚未达到该阶段。 |
| L22 | Raeesi, Roed. **Auditing Forgetting in Limited Memory Language Models**. 2026-07 预印本. [全文](https://arxiv.org/pdf/2607.00605), §3 | 已拆分检索通道与参数通道，并检验 alias/noise/collision 和行为日志。审计也不能宽泛声称首次。 |
| L23 | Thorne, Vlachos, Christodoulopoulos, Mittal. **FEVER: a Large-scale Dataset for Fact Extraction and VERification**. NAACL 2018. [全文](https://aclanthology.org/N18-1074.pdf), [正式规则](https://fever.ai/2018/task.html) | FEVER 已有多个可接受证据组，命中其中一个完整组即可；本项目对全部参考最小组取覆盖比例，聚合目标不同而非首次完整证据组。 |
| L24 | Yang et al. **HotpotQA: A Dataset for Diverse, Explainable Multi-hop Question Answering**. EMNLP 2018. [全文](https://aclanthology.org/D18-1259.pdf), 数据与评价 | Supporting-fact EM/F1 与多跳支持评价已有，不能将“评价证据而非仅答案”作为首创。 |
| L25 | Wang, Zhu, Ye, Zhou. **When Machine Unlearning Meets Retrieval-Augmented Generation (RAG): Keep Secret or Forget Knowledge?**. [已读版本](https://arxiv.org/html/2410.15267v2), 问题定义与方法概述 | RAG 行为约束/保密控制不自动等于参数删除或全部来源消除；本审计不将其行为结果转述为 certified removal。 |

## 代码核对：论文与当前实现分开

以下 commit 固定到审计时读取版本。文件 SHA-256 与仓库版本见 [EXTERNAL_CODE_BINDING.json](../../evidence/spindle-novelty-audit-20261027/EXTERNAL_CODE_BINDING.json)。没有运行第三方模型，也没有宣称完全复现这些论文。

- IRCoT：[`participant_qa.py`](https://github.com/StonyBrookNLP/ircot/blob/3c1820f698eea5eeddb4fba3c56b64c961e063e4/commaqa/inference/participant_qa.py)，检查中间推理到检索请求的传递。
- ToG：[`main_wiki.py`](https://github.com/DataArcTech/ToG/blob/7ccbb92e17579f934bb778386230de47eca0ab67/ToG/main_wiki.py)，检查 width/depth 配置，不能描述为单路。
- ToG 2：[`main_tog2.py`](https://github.com/DataArcTech/ToG-2/blob/1906be62b8f234612b8f1d18d652b9280a056353/ToG-2/main_tog2.py)，检查检索入口与上下文设置。
- HippoRAG：[`HippoRAG.py`](https://github.com/OSU-NLP-Group/HippoRAG/blob/d5c8329422e0a0b834a15874545cb6a74b4f9b26/src/hipporag/HippoRAG.py)，`delete` 的来源映射、共享 triple 保留和旧图失败关闭。它直接反驳“其他图系统删除时完全不考虑共享来源”。
- LightRAG：[`operate.py`](https://github.com/HKUDS/LightRAG/blob/aaebfe1bb8d55deb6a4304d357a3bf4c92fcd40a/lightrag/operate.py)，检查来源 ID 与重建路径；当前实现功能不等于原论文已完整论证。

CROG 的 PDF 在网页阅读器失败后，通过原始正式 PDF 下载并抽取全文完成阅读；没有以摘要代替。四份需本地解析的 PDF 哈希记录在 `PAPER_PDF_HASHES.json`。本审计没有把未找到代码说成不存在代码，也没有把未验证的近邻工作说成已被严格击败。

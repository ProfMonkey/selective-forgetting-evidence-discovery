# 外部论文方法：事实、执行与准入

状态：本轮已执行的统一开发比较；不是全新确认性实验。原A/B、D01=B、link授权、包含最小、SR主ER辅及所有失败规则不改。

| 候选 | 出处 | 固定代码 | 许可 | 状态/具体阻塞 |
|---|---|---|---|---|
| IRCoT | ACL2023 https://aclanthology.org/2023.acl-long.557/ | StonyBrookNLP/ircot@3c1820f698eea5eeddb4fba3c56b64c961e063e4 | Apache-2.0 | BLOCKED: torch/transformers and real FLAN checkpoint absent. Historical CPU base adaptation is not current native large/ES reproduction; previous actual exit1 preserved. |
| MDR | ICLR2021 https://openreview.net/forum?id=EMHoBG0avc1 | facebookresearch/multihop_dense_retrieval@62eb2427e36a648a927c6e39bb4c748796f7b366 | CC-BY-NC-4.0 | BLOCKED: trained query/doc checkpoints, embedding index and runtime unavailable; no sparse proxy advertised as dense model. |
| EfficientRAG | EMNLP2024 https://aclanthology.org/2024.emnlp-main.199/ | NIL-zhuang/EfficientRAG-official@47c38cf88a35a18aa3f1864836acd5cffb314992 | MIT | BLOCKED: README re-read: Contriever and DeBERTa base plus trained Labeler/Filter checkpoints, PyTorch. Synthesized training data release is not release of trained task checkpoints. No inference model fabricated. |
| HippoRAG2 | ICML2025 https://proceedings.mlr.press/v267/gutierrez25a.html | OSU-NLP-Group/HippoRAG@d5c8329422e0a0b834a15874545cb6a74b4f9b26 | MIT | BLOCKED: actual implementation and pyproject read; torch2.5.1/transformers4.45.2/igraph unavailable. LLM+embedding and full-corpus graph are S, not free L information. No paid endpoints or large model download. |
| Baleen | NeurIPS2021 https://proceedings.nips.cc/paper_files/paper/2021/hash/e8b1cbd05f6e6a358a81dee52493dd06-Abstract.html | stanford-futuredata/Baleen@936c50540ce92d307a5d612c745fc046575285fa | MIT | BLOCKED: official README re-read; ColBERT and large checkpoints/index absent; no compression heuristic passed off as trained system. |
| BFR | 2026 preprint https://arxiv.org/abs/2610.09348 | LYF199903/BFR-An-Agent-Memory-Framework-for-Evidence-Reconstruction@b55139dc1e4ea0e8aa817992af74d11955ecbfa8 | MIT | BLOCKED: author fallback toy success is historical only; full memory concept/lookup scans violate L if uncharged; no native full-S certified source ledger. Not established published venue. |
| EPGM | 2026 preprint https://arxiv.org/abs/2609.25913 | xiaoqi-7/GraphMemory@df29287116fa1565b3fd6b485022cd6090dc0b27 | UNVERIFIED_LICENSE | BLOCKED: license not cleared, ISETrace/model/trained R-GCN conditions unresolved; source-span Token budget not record K. No source redistribution. |
| AIR | ACL2020 https://aclanthology.org/2020.acl-main.414/ | vikas95/AIR-retriever@114740b26c8a6da96c2e693d4587ca893d29fb14 | UNVERIFIED_LICENSE | BLOCKED: official source inspected last turn, license unresolved and real GloVe100d/NLTK resources unavailable; no fake embeddings. |
| Yadav_joint_2021 | NAACL2021 https://aclanthology.org/2021.naacl-main.363/ | 未唯一定位@NA | UNVERIFIED | BLOCKED: paper verified: joint evidence clusters plus trained RoBERTa. Unique official repo/license/checkpoint not established; do not conflate AIR2020. |
| PullNet | EMNLP-IJCNLP2019 https://aclanthology.org/D19-1242/ | 未唯一定位@NA | UNVERIFIED | BLOCKED: paper verified: learned graph CNN expansion and answer extraction. Author code/checkpoint not uniquely resolved. Guessed language/pullnet path returned404; no confirmed implementation in inspected tree. Not a claim no code exists anywhere. |

本轮重新只读官方固定README六份，并读HippoRAG固定实现、pyproject及MIT LICENSE；精确来源正文和远端版本在evidence/all-methods-20261024。默认环境torch/transformers/igraph/NLTK/spaCy缺失，numpy可用。IRCoT上轮实际启动exit1保留，未为重复证明同一缺依赖重跑；没有生成调用。EfficientRAG的训练数据下载不等于训练后权重；不下载70B数据合成模型。

新增更接近图前沿的PullNet：Sun/Bedrax-Weiss/Cohen，EMNLP-IJCNLP2019；论文真实使用学习型graph CNN决定扩展并抽取答案，不是FIFO。官方唯一代码定位未闭合，所猜language/pullnet路径404保留；不能断言作者未开源，也不能给它编MIT。Yadav2021原文是联合证据簇+训练RoBERTa，与AIR2020区分。

真实可运行的经典路径论文参考Yen1971已扩展到95格：NetworkX3.5官方实现，BSD3，代码tag4fa222d2fb157e1b7f8c753c9f92e5907d1ddeb4；DOI10.1287/mnsc.17.11.712。搜索完全沿用付费BFS，因此同95格打开数和search SR逐格一致；不能把它当新的强检索增益，亦不能把17个适用正例均值与主表27题均值相比。路径逐条实际assemble并submit，独立核验器不替它填证据。

现代已发表论文方法在本平台全协议强基线正式准入仍0。BFR/EPGM是相关预印本，不能冒充已确认发表。普通BFS/BM25/RRF属通用控制；RRF公式有SIGIR2009论文来源，但本应用的端点融合适配不是原论文实验复现，更不自动证明强。解除条件在机器inventory逐项列出：获得合法固定权重/运行时；适配真实正文代理；公开L/D/S和输出契约；完成不泄漏的开发验证。

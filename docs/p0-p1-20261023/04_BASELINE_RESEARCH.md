# P0-04 强竞争基线核查

状态：仅开发验收与审批候选；不批准D01规则包、D13、正式参数或协议冻结。保留全部既有A/B，不编造AP12原题。

本轮重新读取6个官方仓库固定提交README，完整响应与hash见evidence/P0_BASELINE_READS_20261023.json；此前关键实现与LICENSE审计继续保留evidence/BASELINE_SOURCE_AUDIT.json及BFR_SOURCES.json。不可把README条件核查说成模型运行。

|方法|发表/官方来源|固定提交|真实依赖及本轮结论|
|---|---|---|---|
|IRCoT|Trivedi等 ACL2023；https://aclanthology.org/2023.acl-long.557/|3c1820f698eea5eeddb4fba3c56b64c961e063e4|Apache-2.0；Flan-T5或OpenAI生成器、原生Elasticsearch；缺框架/模型，BLOCKED|
|Baleen|Khattab等 NeurIPS2021；https://arxiv.org/abs/2101.00436|936c50540ce92d307a5d612c745fc046575285fa|MIT；ColBERT子模块、检索/condensing checkpoint；README标8GB压缩，未下载，BLOCKED|
|EfficientRAG|Zhuang等 EMNLP2024；https://aclanthology.org/2024.emnlp-main.199/|47c38cf88a35a18aa3f1864836acd5cffb314992|MIT；PyTorch、Contriever/DeBERTa、训练checkpoint；数据构建示例有LLaMA调用，不能误说每轮都需大模型，BLOCKED|
|MDR|Xiong等 ICLR2021；facebookresearch/multihop_dense_retrieval|62eb2427e36a648a927c6e39bb4c748796f7b366|实际LICENSE CC-BY-NC-4.0；预训练dense检索checkpoint、向量语料，BLOCKED|
|HippoRAG2|Gutiérrez等 ICML2025；https://proceedings.mlr.press/v267/gutierrez25a.html|d5c8329422e0a0b834a15874545cb6a74b4f9b26|MIT；OpenIE、embedding、在线LLM、PPR；全库S预处理与L分表，BLOCKED|
|BFR|Li等 arXiv:2610.09348v1；未核实同行评审发表|b55139dc1e4ea0e8aa817992af74d11955ecbfa8|MIT；官方无模型fallback示例可执行；全库概念化/lookup越过L权限，严格K BLOCKED|

官方库依次为StonyBrookNLP/ircot、stanford-futuredata/Baleen、NIL-zhuang/EfficientRAG-official、facebookresearch/multihop_dense_retrieval、OSU-NLP-Group/HippoRAG、LYF199903/BFR-An-Agent-Memory-Framework-for-Evidence-Reconstruction。公开论文的QA/段落召回不能直接解释成本研究全部路线SR。IRCoT/训练型迭代检索/多跳dense都保留为强候选，不因为运行困难替换为BFS。BFR是相关预印本，不满足“已发表强基线”自身门槛。

优先推进IRCoT已有公开Flan-T5配置与已写适配接口，次选MDR的真实checkpoint；这不是最强排名。最小资源申请应先批准指定权重与依赖下载，在固定开发任务单进程测量后才定正式资源；不直接购买服务器或扩大现有内存保护线。


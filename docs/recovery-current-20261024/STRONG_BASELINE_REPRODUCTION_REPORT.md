# 外部基线：真实执行范围

原始文献/代码/许可与精确commit逐项保留在docs/all-methods-20261024/STRONG_PAPER_BASELINE_REPORT.md及configs/all-methods-20261024/ALL_METHODS_INVENTORY.json；本轮补充官方固定源码和实际命令PAPER_ATTEMPTS.json、MDR_ENCODER_ATTEMPT.json。没有用原论文QA成绩冒充本实验SR。

**实际新增可行适配：**作者BFR代码b55139dc（MIT）run_bfr(method=FCA-MS)，只输入共同BM25已付费K池，gold_answer空、需求仅公开端点、max_set_size=min(K,6)，关闭全库completion。它真正运行官方选择核，但不等于原BFR完整系统或已发表强基线复现。BFR是2026预印本，不能冒充已确认会议发表。

Yen实际使用NetworkX3.5的shortest_simple_paths，只对已付费BFS图枚举并由方法侧实际组装/提交证明。它是结构化组装参考，不是检索增益；在alias/inverse变体不谎称完整适用，所有不兼容单元留在清单。它的子集均值不能与其他方法的全体均值比较。

IRCoT（Trivedi等ACL2023，https://aclanthology.org/2023.acl-long.557/ ，官方StonyBrookNLP/ircot@3c1820f698eea5eeddb4fba3c56b64c961e063e4，Apache2）：CPU依赖torch2.5.1+cpu、transformers4.46.3已实际安装；离线真实启动到tokenizer本地路径缺失，退出1，0次模型生成。官方模型固定revision元数据可读，raw README探测HTTP200，resolve路径有壁钟超时。约1GB权重下载被自动审批明确拒绝，理由为已有禁止未经另行授权下载大型模型的指令。没有绕过拒绝、没有宣称本轮模型实跑成功。已取得元数据不等于模型可用。

MDR（ICLR2021，facebookresearch/multihop_dense_retrieval@62eb2427e36a648a927c6e39bb4c748796f7b366，CC-BY-NC4）：实际作者模块导入退出0，仅定义类；随后实际作者RobertaRetriever在离线模式初始化编码器失败，退出1，没有训练权重/向量索引/前向打分，不冒充复现成功。

EfficientRAG（EMNLP2024，NIL-zhuang/EfficientRAG-official@47c38cf88a35a18aa3f1864836acd5cffb314992，MIT）：官方树定位src/efficientrag_retrieve.py，实际入口启动缺spaCy退出1；原方法还依赖训练后的Labeler/Filter及Contriever条件，不能以一个未训练代理冒充。

其他AIR、HippoRAG2、Baleen、EPGM、PullNet等原审计差异继续保留，未静默删除。原生全协议强基线准入仍未完成；当前FCA适配不能单独证明超过现代强论文系统。免费权重许可不自动等于已有下载授权；必须如实保留这一外部执行边界。

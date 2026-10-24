# 已发表方法真实核查与开发执行

|方法|来源/固定实现|本轮实际状态|严格强基线准入|
|---|---|---|---|
|IRCoT ACL2023|Trivedi等，https://aclanthology.org/2023.acl-long.557/；StonyBrookNLP/ircot@3c1820f698eea5eeddb4fba3c56b64c961e063e4，Apache2|实际重读官方README；旧Flan-base CPU调用属历史，本轮0生成；已有适配端口离线启动实际失败，ModuleNotFoundError: torch，退出1|未准入；base/large、SQLite/ES、regex/spaCy、示例及steps差异保留；QA不等于完整路线枚举|
|MDR ICLR2021|https://openreview.net/forum?id=EMHoBG0avc1；facebookresearch/multihop_dense_retrieval@62eb2427e36a648a927c6e39bb4c748796f7b366|实际重读README与LICENSE，CC-BY-NC4；双编码器检查点和索引未就绪|未运行；不以关键词搜索冒充稠密模型|
|AIR ACL2020|Yadav/Bethard/Surdeanu，https://aclanthology.org/2020.acl-main.414/；vikas95/AIR-retriever@114740b26c8a6da96c2e693d4587ca893d29fb14|实际读README/检索源码；需GloVe100d、MultiRC、词形还原资源，根目录无LICENSE且repo license null|未运行；不擅自发布未授权源码或用假向量替代原模型|
|Yen1971|Management Science DOI10.1287/mnsc.17.11.712；NetworkX3.5，BSD3；commit4fa222d2fb157e1b7f8c753c9f92e5907d1ddeb4|真实官方库在3个旧开发多路线任务上执行，8证明，全部路线找到|经典图算法开发参考；不是现代QA强模型，也不是作者原实验复现|

Yen与“多条路径发现”直接相近，调用的是networkx.shortest_simple_paths，不是接口桩。输入图只来自BFS经预算Port打开并封存的C；先获取再原生Yen枚举、再实际提交路径证明，N10000/K16，同一账本。适配点是付费正文导航、类型/时间筛选和证明序列化；原生Yen假定已有图，不等于解决未知图的预算分配。它不能覆盖alias、拼接、合取等整个主协议，故不硬塞全任务公平主表。

原生函数元数据最初指到了装饰器文件，另有实际simple_paths.py哈希补证，未伪装原字段正确。运行时现场签名核查通过，但公钥只存在该参考报告、没有独立登记pin，严格长期可信来源仍不满足；这也是不升级准入的原因。两个接线错误RUN_BINDING/Port先失败后修复，失败目录/输出保留，不计成功。

BFR旧官方例与全库扫描越L权限风险维持，未改核心硬接；标准BFS/RRF等不是“已复现强论文方法”。本轮正式强论文基线准入数 **0**；可执行经典论文算法参考 **1**，实际3运行。未付费、未下载大模型；NetworkX仅小依赖，pip安装报告含包hash。

MDR会议信息在交付前与官方README BibTeX和OpenReview EMHoBG0avc1重新核对，确定为ICLR2021；并非EMNLP。IRCoT本轮加载失败证据在ircot-offline-attempt/summary.json和failure.txt，精确旧模型目录及CPU环境目录不存在，未自动联网下载。

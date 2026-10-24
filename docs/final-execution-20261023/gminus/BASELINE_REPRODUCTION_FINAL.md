# 竞争基线：原生、适配、回放及准入分别报告

状态：开发验证与只读审计；不是正式比较，不宣称协议整体冻结。原始文件、审批选择、失败和旧运行保持不变。

## IRCoT

论文：[Trivedi等，ACL2023](https://aclanthology.org/2023.acl-long.557/)，DOI10.18653/v1/2023.acl-long.557。本轮重新核对ACL元数据与官方固定README：StonyBrookNLP/ircot@3c1820f698eea5eeddb4fba3c56b64c961e063e4，Apache2许可及base配置沿上一轮固定审计。README副本在evidence/gminus-20261023/IRCOT_OFFICIAL_README.txt。论文任务是交替检索/推理的多跳QA，不能把其答案准确率视为本研究完整路线覆盖。

已授权本地模型google/flan-t5-base@7bcac572ce56db69c1ea7c8af255c5d7c9672fc2，tokenizer同revision；本轮再次读权重计算sha256，1dfb70afdcedceb9f9fae2f9b68e004ad934361fb35b9b2bd50b45ea90790fc8，990345061字节。无新权重下载、无新模型生成或付费调用。

上一轮真实运行4轮×2开发任务=8任务执行/28模型调用；实际独立任务仅2。最终delivery 2运行/2证明/7调用，本轮从持久化日志重新独立验证2签名、2账本、2证明，不伪称重新生成。历史执行source是ec2774b0c865a88c4def52a978ae8d76650e560d，不把它标为本轮新src执行。

|状态|判断|
|---|---|
|官方原生全流程与基准复现|NOT_RUN|
|真实本地CPU生成|历史PASS（受控开发）|
|R3预算机制适配|结构开发PASS，正式范围PARTIAL|
|持久化证明/账本独立回放|本轮2/2通过|
|强论文基线正式公平准入|未完成，不算PASS|

适配差异仍显式存在：Flan-base不是论文Flan-large；SQLite替代ES；regex替代spaCy句切；单示例替代完整few-shot；开发steps3而候选10；现代CPU依赖替代原环境。每轮6候选、原生总段落cap15与实际K两者同时计，正文最多min(K,15)，相同K不要求用完。模型调用/token和预处理另计，公共示例不能包含测试truth。共同第二阶段组装与verifier约束方法实际提交，不由评价器补分。

最小后续工程：固定适配prompt/reader/句切/检索/停止的准确规范，补足其实际适用域的开发审计与模型差异对照，明确正式候选身份；在这些完成前不以两个简单任务冒充强准入。是否要官方原生对照和更大模型需要单独资源依据，当前不擅自下载。

## MDR替代核查

本轮重读[官方README](https://github.com/facebookresearch/multihop_dense_retrieval/tree/62eb2427e36a648a927c6e39bb4c748796f7b366)，固定commit62eb2427e36a648a927c6e39bb4c748796f7b366；许可按已有固定LICENSE审计。需训练后的q/doc checkpoint、其下载文件hash及适用许可、旧依赖/CUDA与CPU适配；当前没有这些权重，不把任意RoBERTa基础权重称为复现MDR。未下载其他大模型。当前第二强论文正式准入0。不能因难接入偷偷换弱方法宣称准入已完成。

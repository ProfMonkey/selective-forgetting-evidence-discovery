# 强论文基线：可一次审批的资源申请

状态：研发收尾与审批材料。所有既有A/B和单项审批状态保留；D01规则包、D13和整体协议未冻结。新增建议未获批准，不启动正式数据或正式方法比较。

## 核对结果：仍未复现真实模型
IRCoT（ACL2023）官方提交`3c1820f698eea5eeddb4fba3c56b64c961e063e4`，Apache-2.0；确有base和large两套官方HotpotQA配置。本轮只读取代码、固定模型元数据和MDR HEAD，模型运行0、权重下载0。原有large仍是未批准候选，绝不是原论文已冻结且已复现的后端。

**新发现：**官方llm_server/serve.py中编码输入直接`.cuda()`，不能仅因Flan可在CPU加载就说原生服务CPU可运行；它还使用revision=main，原生tokenizer未钉commit。本申请中的固定revision是现在的可复现候选，不是声称知道作者2023年使用的权重提交。

## 申请选项（全部待批准）

|选项|模型/固定revision|核实的选择性文件总量|建议开发包络|说明|
|---|---|---:|---|---|
|A 推荐低资源首选|google/flan-t5-base，`7bcac572ce56db69c1ea7c8af255c5d7c9672fc2`；tokenizer同revision|993,567,070字节，约0.994GB|单进程、2CPU、6GiB地址空间、宿主可用RAM约6—8GiB、磁盘8GiB；单任务1200秒、批3600秒，费用0|官方base配置的CPU端口，须披露device适配，不冒充原生CUDA服务|
|B 保留原large候选|google/flan-t5-large，`0613663d0d48ea86ba8cb3d7a44f0f65dc596a2a`；tokenizer同revision|3,135,890,073字节，约3.136GB|12GiB地址空间、宿主可用RAM约12—16GiB、磁盘16GiB；其余先同A候选|更大模型加载/上下文峰值未测，16GB整机未必能同时满足OS与服务|
|C MDR备选|官方提交`62eb2427e36a648a927c6e39bb4c748796f7b366`；q/doc checkpoint未有可信不可变hash|两编码器HEAD合计1,002,008,790字节|原生候选GPU显存8GiB、RAM8—12GiB、磁盘8—16GiB、2CPU、并发1，均未测/未批|真实checkpoint指纹仍BLOCKED；不能用RoBERTa基础权重代替已训练检索器|

A/B仅在用户批准后才能扩大现有2GiB/600秒包络；本轮没有实际使用这些新数值。推荐A与保留B均未自动成为正式方法配置。A是新增推荐，不自动把原large候选换成base。若只同意继续现有资源，保持不下载模型、强基线继续BLOCKED。

A/B总网络量估计分别1.5—3.0GB、3.8—6.0GB，包含CPU运行库/框架和tokenizer、权重，不含全Wikipedia或大型数据包。仅权重/配套文件体积有API证据；框架范围是工程估算，未通过安装测量，不是保证峰值。模型safetensors与PyTorch bin不能重复都下；旧Transformers兼容safetensors需先核查，否则用已列SHA256的官方bin替代并披露大小差异。模型卡Apache-2.0，不收API费用；本机电力/网络不视作已测费用。服务器/GPU租用不包含在本申请。

## 原版依赖与环境
官方IRCoT requirements：torch>=1.7且!=1.12.0；Transformers Git `8637316e5e94ba0a2493e5df7846f2f23f46eaef`；accelerate0.15.0；protobuf3.19.0；typing_extensions<4.6.0；spaCy3.4.1；Elasticsearch Python7.9.1、原服务7.10.2。其余未锁版本仍待解析，不能装latest后自称原版复现。建议隔离Python3.10、CPU torch1.13.1作候选锁；当前平台Python3.12不直接塞旧依赖。该环境未创建，完整wheel锁未验证，预计量有不确定范围。

MDR官方requirements固定Transformers2.11.0；源码还需torch与faiss，原eval脚本将query encoder放CUDA。README的HNSW是CPU索引检索选项，不等于编码器已CPU化。RoBERTa基础tokenizer可固定`e2da8e2f811d1448a5b465c236feacd80ffbac7b`，但q/doc二进制只有URL/size/ETag/Last-Modified；ETag不是SHA256。必须先获准下载后验hash、检查checkpoint架构与原模型兼容，才可建立真正冻结版本。代码仓库LICENSE为CC-BY-NC-4.0，基础RoBERTa MIT；外链checkpoint无独立许可元数据，下载前仍需确认适用条款。

## 官方开发命令与适配差异
以下只作批准后的步骤，不在本轮运行；不用--eval_test。
```bash
MODEL_NAME=flan-t5-base uvicorn serve:app --port 8010 --app-dir llm_server
python runner.py ircot flan-t5-base hotpotqa predict --prompt_set 1 --best
```
第一条原命令需要CUDA；CPU端口应单独版本修改设备放置并锁model/tokenizer revision。runner默认读取dev_subsampled，不能把官方dev转成我们已保留测试。只为开发复现准备独立公开开发夹具；下载许可/文件清单先审核，不启动全wiki流程。

|组件|官方配置|当前平台候选|影响|
|---|---|---|---|
|检索|Elasticsearch BM25，每轮6，global_max_num_paras15|SQLite FTS5；当前IRCoT候选perstep2、step10|排序/候选数/原生上限不同，必须版本化；共同K不能悄悄取消15原生上限|
|提示|官方gold_with_2_distractors_context_cot_qa_flan_t5，多示例按配置过滤|当前新写提示、结构化Fact正文|上下文不同，当前候选不是官方完整复现；官方提示已读取/hash保存|
|生成|model_tokens_limit6000、max_length200、逐句生成|候选context2048/output128|截断/输出预算影响，要批准并报告敏感性|
|停止|官方answer is可带或不带冒号；15段控制|现有adapter正则要求冒号、native-answer-stop并另有轮次上限|确有行为差异；真实运行前应定版对齐或明确另名，不能只换名字称保真|
|解析|title/paragraph/pids|JSON规范事实与memory_id|记录边界不同，必须证明同K与内容账本映射|

以上差异没有为了赢而静默修复或隐藏。原生完整系统和L机制适配分表；S/D索引预处理成本与正文暴露另计。

## 开发验收条件
模型与tokenizer revision/hash齐全；真实原生或明确CPU端口的开发命令运行；保存实际生成文本/调用/Token/时间/RSS；官方示例流程与本平台例分别通过；逐项核对retrieval/reason/stop；全部正文经Gate、证明必须实际提交；真实强基线准入在这些完成前仍0。

来源：官方固定提交README、llm_server/serve.py、base_configs与requirements，见evidence/FOLLOWUP_SOURCE_READS_20261023.json和BASE_CONFIG_SOURCE_READS.json；模型API快照和MDR HEAD在evidence/followup-20261023。论文来源：https://aclanthology.org/2023.acl-long.557/ 。


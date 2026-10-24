# IRCoT-base真实运行与正式准入分界

状态：最终一次性执行授权下的真实开发交付；正式门禁未全部通过，不是正式实验结果。

## 来源与模型
IRCoT：Harsh Trivedi、Niranjan Balasubramanian、Tushar Khot、Ashish Sabharwal，Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions，ACL2023，10014—10037，DOI10.18653/v1/2023.acl-long.557，https://aclanthology.org/2023.acl-long.557/ 。官方仓库StonyBrookNLP/ircot固定3c1820f698eea5eeddb4fba3c56b64c961e063e4，Apache2。旧官方读取证据保持；本轮重新核查ACL来源。

实际模型/tokenizer：google/flan-t5-base@7bcac572ce56db69c1ea7c8af255c5d7c9672fc2。选择下载8份必需文件共993,580,447字节，含README/license；只一份safetensors，SHA256=1dfb70afdcedceb9f9fae2f9b68e004ad934361fb35b9b2bd50b45ea90790fc8。下载前可用磁盘31,331,221,504字节；逐文件size、LFS SHA256或Git blob固定验证。模型文件不重复装入源码ZIP，以下载脚本/manifest精确恢复。

## 实际结果
v1选择器用了不存在的multi_hop标签，实际只有1条任务；scope说明误写two，不能据此声称跑过两条。原v1不覆盖，v2改为现有two_hop并明确断言案例数，实际2任务、7次真实生成（含一次官方提示示例）。v2耗时81.014秒，加载0.512秒，峰值RSS1,726,799,872字节。独立回放2运行/2证明/2账本通过；v1另有1条回放通过。没有用输出是否正确宣称原论文指标复现。

## 必须保留的差异
这是CPU开发适配，原生论文完整复现NOT_RUN、强论文严格公平正式准入0。Torch2.5.1+cpu、Transformers4.46.3、tokenizers0.20.3、sentencepiece0.2.0、safetensors0.4.5，与官方2023依赖不同。运行时实际依赖锁及两次pip元数据重复清理记录保留；不能称旧原生环境已经运行。

只截取官方仓库一条demonstration，非配置选定全部few-shot；官方示例是提供上下文的生成检查，不是HotpotQA dev全流程。平台SQLite FTS5替代Elasticsearch；当前adapter per_step2/max_reason_steps3/context2048/输出128，与官方每轮6/global15/context6000/output200不同；当前句子后处理及answer-is冒号解析尚未对齐。配置更小只为开发链路，不可混入严格同K正式主比较。模型tokenizer提示超过model_max_length512时曾发出警告，实际未报错；未据此宣称长上下文效果等价。日志中有实际input/output token、完整提示和生成，未静默截断。

原生IRCoT也只以QA找到答案为主要停止目标，和发现全部多套支持路线不同；要正式比较须冻结明确适配身份、证明组装规范及敏感性，而不是强迫它变成我们的搜索方法。当前只能称“真实模型驱动的IRCoT候选CPU适配运行”，不是已通过正式强基线。

命令：python scripts/final_model_download.py（不可覆盖旧目录）；python scripts/final_ircot_pilot.py artifacts/UNIQUE/ircot；python scripts/p0_replay.py --directory artifacts/UNIQUE/ircot --output artifacts/UNIQUE/ircot/independent-replay.json。

## 资源与其它候选
仅下载IRCoT-base；MDR、Flan-large和其它模型未下载，费用0，无云/API。CPU安装使用独立ircot-cpu-env，运行6GiB地址空间/2CPU，主机cgroup8GiB内存；不是在用户Windows电脑上实际运行，不能把本环境峰值保证到ThinkBook。MDR checkpoint hash/环境/额外模型下载不在本轮授权，保持BLOCKED。其他候选沿已有真实源码许可审计，不冒充已运行。

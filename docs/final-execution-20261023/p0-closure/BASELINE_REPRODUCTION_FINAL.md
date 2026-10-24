# IRCoT适配、真实运行与公平准入

状态：P0闭环开发证据；非正式比较结果。历史报告与失败不覆盖。

## 重新核查
官方IRCoT README、base配置与LICENSE在commit3c1820f698eea5eeddb4fba3c56b64c961e063e4重新只读获取，原论文为Trivedi等ACL2023 Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions，DOI10.18653/v1/2023.acl-long.557；已有论文/依赖审计保留。模型google/flan-t5-base及tokenizer revision7bcac572ce56db69c1ea7c8af255c5d7c9672fc2重新核对现存文件hash，safetensors SHA256 1dfb70afdcedceb9f9fae2f9b68e004ad934361fb35b9b2bd50b45ea90790fc8，990345061字节，Apache2模型卡仍存在。本轮无新增权重下载。

## 本轮实际改进与运行
BudgetedIRCoT明确r3机制适配版本：每轮6正文候选、原生总段落cap15已恢复；K只约束实际唯一来源打开，实际最多min(K,15)，K64不偷偷解除原生15上限。答案检测允许answer is有/无冒号；保留实际完整生成与选取句子的trace。共同Port/Gate计费，来源和proof由阶段二实际提交，再独立核验，不由评价器补全。

CPU生成context6000/output总长200；开发max_steps3（原候选10）及仅一条官方demonstration保留为未闭合差异。句子regex与官方spaCy不同，SQLite FTS5与Elasticsearch不同，现代Torch/Transformers与2023依赖不同；没有装未获批的其他模型来伪造spaCy原生条件。旧max_new_tokens128与新max_length200的变化明确记录。一般自然正文、官方完整few-shot/reader/检索服务与原生任务流程仍未端到端复现。

本轮4次开发试跑各2任务/7模型调用（含官方示例），共8任务执行/28调用；delivery是最终源码hash绑定版本，耗时97.567秒、峰值RSS1,824,362,496字节。v1/v2用于固定种子重复，v3补source hash，delivery补公共登记字段白名单回归后的源码绑定；逐调用prompt hash/token/输出一致：True。四轮日志均保存，不能当8独立任务/家族。各轮2证明、签名、账本独立回放通过。

## 五个不同状态
|事项|状态|证据或原因|
|---|---|---|
|原论文原生复现|NOT_RUN|CUDA/2023依赖/ES/完整prompt与原生评测未复现|
|CPU真实模型运行|PASS（开发范围）|3轮生成原始jsonl、模型hash、资源报告|
|R3预算机制适配|PASS（当前结构化工程范围）|BudgetedIRCoT，K4/8/16/32/64 cap单元检查|
|独立回放与重复|PASS（开发范围）|各轮replay及repeat-comparison|
|严格公平正式准入|PARTIAL，未准入|原生适配差异/正式配置/自然文本范围/主对照仍未冻结|

同K表示相同合法来源额度，不要求方法一定用完；原生早停可保留，但不能称为找到全部路线。模型调用/token不与K混为同一成本，均记录。预置离题demonstration须作为公开方法配置/预处理另报，不得含当前测试真值。旧2任务7次记录已复核，不称完整复现。最小官方示例目前只是官方原文提示生成组件检查，不是官方native runner全流程。

MDR固定62eb2427e36a648a927c6e39bb4c748796f7b366的README/LICENSE亦重新获取。原生需要训练后q/doc checkpoint与旧Transformer/CUDA；这些不是当前已下载的Flan-base且外链权重指纹/许可/CPU适配仍有缺口。本轮未授权其它大型模型，未下载、不把RoBERTa基础模型当MDR已训练检索器。其他候选沿既有源码审计；第二强基线正式准入0。

因此不把“真实生成成功”扩大为强论文正式准入。最接近可用的是本CPU机制适配；需完成公开固定的prompt/reader/停止/索引适配规范、原生示例对照与足量适用域开发审计后，才可将强基线门禁改PASS。费用0、无云/API。

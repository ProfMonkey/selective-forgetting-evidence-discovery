"""Evidence-backed follow-up documents; no original protocol mutations."""
from pathlib import Path
import json,hashlib,ast,inspect,platform
D=Path('docs/p0-p1-followup-20261023');C=Path('configs/p0-p1-followup-20261023');A=Path('artifacts/p0-p1-followup-20261023')
def put(path,text):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text if isinstance(text,str) else json.dumps(text,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
 D.mkdir(exist_ok=True);C.mkdir(exist_ok=True)
 stats=json.loads((A/'statistics-v1/report.json').read_text());sens=json.loads((A/'design-sensitivity-v1/report.json').read_text());full=json.loads((A/'full-suite-delivery/result.json').read_text());audit=json.loads((A/'evidence-audit-v1/report.json').read_text());res=json.loads((C/'BASELINE_RESOURCE_REQUEST.json').read_text());pilot=json.loads((A/'selective-pipeline-delivery/summary.json').read_text())
 preamble='状态：研发收尾与审批材料。所有既有A/B和单项审批状态保留；D01规则包、D13和整体协议未冻结。新增建议未获批准，不启动正式数据或正式方法比较。\n\n'
 def doc(name,title,text):put(D/name,'# '+title+'\n\n'+preamble+text+'\n')
 mapping=[]
 for rule,src,impl,classes,boundary in [('R12','014 P090—095；015 P018—020/P031—033；016-r3 §5.8/§6','claims.judged_state；pipeline.execute；evaluation.support_state/oracle.entails',['RemainingClaimsTests.test_R12_unproved_conjunct_is_not_refutation','RemainingClaimsTests.test_R12_explicit_negative_and_conflict'],'原子显式正反/冲突、合取正向可核验；完整合取反驳映射及区间量词未定'),('R13','014 P096—101；015 P063；016-r3 §6与D06','claims.check_interpretation/diagnose_interpretations；pipeline.execute',['RemainingClaimsTests.test_R13_per_interpretation_no_best_of','RemainingClaimsTests.test_R13_public_selection_fixed_and_unknown','RemainingClaimsTests.test_pipeline_does_not_merge_ambiguity_unknown_negative'],'显式解释集合/条件诊断/公开预选/未知门禁通过；自然语言合理解释集合未生成'),('R16','014 P114—119；015 P024—026/P034—036；016-r3 §4/§7','summary_receipts.SummaryRegistry；receipts.bind_receipts/verify_submission',['SummaryChainTests.test_R16_summary_exact_quote_with_multiple_origins','SummaryChainTests.test_R16_missing_or_self_approved_certificate','SummaryChainTests.test_R16_partial_summary_does_not_certify_unseen_fact','SummaryChainTests.test_R16_origin_changed_span_or_conflicting_polarity','SummaryChainTests.test_R16_negative_quote_not_positive_entailment','SummaryChainTests.test_R16_general_semantic_derivation_unjudged'],'有独立预置hash的结构化逐字摘要来源链通过；任意自然语言蕴含/多步语义派生仍未实现')]:
  mapping.append({'rule_id':'D01-'+rule,'source':src,'implementation':impl,'tests':['tests/r3/test_followup_rules.py::'+t.replace('.', '::', 1) for t in classes],'command':'python scripts/development_checks.py unit --output artifacts/NEW-DIR/tests.txt','actual_evidence':str(A/'targeted-delivery.txt'),'test_scope_status':'PASS','overall_rule_status':'PARTIAL','boundary':boundary,'approval':'original D01=B retained; package DRAFT_PENDING_FORMAL_APPROVAL'})
 put(C/'RULE_CODE_TEST_MAPPING.json',mapping)
 doc('D01_REMAINING_RULES.md','R12、R13、R16真实收尾范围','''## 原文与实现逐项核对

|条款|原文位置|本轮已实现并通过|仍未闭合|
|---|---|---|---|
|R12|014 P090—095；015 F1/F4；016 §5.8|显式正反证明独立；合取正向须全部满足；未证明不变成反驳；未规定反驳时报告NEGATIVE_UNJUDGED|q=p∧r的反向主张究竟如何从¬p/¬r生成；区间否定的量词|
|R13|014 P096—101；015 P063|公开固定解释列表逐解释条件诊断，不取最好结果；公开预选必须匹配目标；UNKNOWN、AMBIGUOUS、NEITHER、REFUTE_ONLY、CONFLICT分别保留|自由文本的全部合理解释集合、解析器/裁决流程、数据标注|
|R16|014 P114—119；015 F6；016 §4/§7|结构化摘要实际可见事实→摘要事件→固定证书→原文记录hash及精确跨度→事实规范键；来源与正反分别核验|一般自然语言摘要蕴含、非逐字派生、复杂证书DAG尚未实现|

完整规则—代码—测试映射见configs/p0-p1-followup-20261023/RULE_CODE_TEST_MAPPING.json。原始98项未重复开发，新专项总119项通过；全套281项通过。三条规则总体仍PARTIAL，不能把11个新语义测试通过写成三条全域PASS。

## R12：不能用缺失作反驳
现有assemble仅对明确给出的目标合取求证明；oracle对显式负事实独立求证。原pipeline在未提供反向定义时仍可能输出NEITHER/SUPPORT_ONLY，暗示反向已裁决。本轮将其改为POSITIVE_NOT_ESTABLISHED_NEGATIVE_UNJUDGED或POSITIVE_SUPPORTED_NEGATIVE_UNJUDGED，保留旧v2结果，运行器升integrated-development-3-claims。

例如只有p，没有r：不能支持p∧r，也没有¬p/¬r，反驳未建立。若p、r及¬p均有合法来源，正向支持与明确给定的¬p证明都有效；但“¬p属于整个目标的反驳族”仍需公开反驳规则登记，不能悄悄在运行器生成。

**新审批项FUP-R12（未批准）：**
- A（推荐）：为每个公开目标冻结“反驳命题备选列表”。时点合取p∧r可以明确登记¬p或¬r，各自一套完整反向证明即可；负路线按最小规范前提集合去重。区间目标必须另行写明反向时点/区间及量词，不默认任一小片段或全区间的否定。
- B：只认可单独登记的整个目标反向命题，不由子目标反证推出；更简单但需额外标注，且与常见合取反驳习惯不同。
待批准条款候选：『负向路线仅对应冻结的公开反驳备选命题；对未登记的合取或时间量词不自动产生负向族。未支持任何子目标不构成反驳。』A的OR/时间登记尚未进入生产规则；本轮只实现已明确的独立证明与未知状态。

## R13：解释条件与自然语言解析分开
public-interpretations-1包含parser_version、全部alternatives及公开selected_id；hash须在运行前固定。没有公开选择的多解释目标返回AMBIGUOUS且不发单一目标成绩；条件诊断逐解释列出，不按结果选择。目标未知与时间未知有不同门禁。旧reference里的非公开解释状态不能擅自控制搜索，缺公开解释清单时拒绝。

保留解释/不挑最好解释/按解释单列是既有原则，不要求重选。新增待定的是解析器和标注配置：推荐先用独立双人解析+分歧裁决，在开发阶段核查并冻结公开目标解释清单，之后再评估自动解析器；自动方法的模型、提示、代价、裁决准则另批。不能把手工显式解释夹具称为自然语言解释器完成。

## R16：证书确实核查什么
SummaryRegistry只接收受信标注/运行器钉住的证书hash，不从方法自报公钥建立信任。证书绑定summary_id、fact_key、source_id、data_hash、整条来源hash、原文[start,end)与span_hash。核验器在独立评价侧读取来源，不把整条来源偷偷发给搜索方法。正文跨度使用现有Python字符位置，与原直接凭据一致；不存在的来源、变化的hash、错误跨度、不同极性及摘要未显示的事实均拒绝。

本实现仅支持exact_structured_quote这一技术表达能力；这不是新增研究条款的批准：原文跨度必须可解析为同一规范Fact。semantic_kind=free_text_entailment返回未裁决，不能靠签字或hash证明语义本身成立；证书hash只能证明身份/完整性。两个来源可分别有同一事实，路线仍只有一条。候选删除某来源后不能再用其凭据；多来源摘要仍逐来源计预算。

一般摘要的推荐待批方案：固定版本的独立人工蕴含标注，逐事实列原文及必要跨度、关系/时间/情境、alias与依赖链；双人一致或第三人裁决，无法定位则UNJUDGED。此为后续资源/实现方案，不是已经完成的标注或任意摘要验收。
''')
 old=json.loads(Path('artifacts/p0-p1-20261023/statistics-v1/report.json').read_text())
 oldtable='|旧情景|家族数|任务数|原100组覆盖率|Wilson95%|\n|---|---:|---:|---:|---|\n'
 for s in old['scenarios']:
  r=s['replicates'][0];oldtable+=f"|{s['scenario']}|{r['families']}|{r['n']}|{s['coverage']:.0%}|{s['coverage_binomial_wilson95']}|\n"
 table='|本轮情景|G/N|当前百分位|basic候选|CR1-t候选|Hoeffding候选|\n|---|---|---:|---:|---:|---:|\n'
 for s in stats['scenarios']:
  g=sum(s['design']['families_by_stratum']);n=sum(s['design']['tasks_by_stratum']);vals=s['candidates'];table+='|'+s['scenario']+'|'+f'{g}/{n}'+'|'+ '|'.join(f"{vals[m]['coverage']:.2%}" for m in ('percentile_current','basic_candidate','CR1_t_welch_candidate','bounded_Hoeffding_candidate'))+'|\n'
 power='|情景|当前区间排零率|CR1-t排零率|符号检验拒绝率|\n|---|---:|---:|---:|\n'
 for s in stats['scenarios']:
  if s['scenario'] in ('balanced_zero','unequal_zero','balanced_effect','unequal_effect','cross_family_dependence','missing_MNAR'):power+=f"|{s['scenario']}|{s['candidates']['percentile_current']['zero_exclusion_rate']:.2%}|{s['candidates']['CR1_t_welch_candidate']['zero_exclusion_rate']:.2%}|{s['sign_rejection_rate']:.2%}|\n"
 sensitivity='固定每层100任务，总N=200，只改变家族数：\n\n|总家族数|当前区间覆盖|\n|---:|---:|\n'+''.join(f"|{s['families']}|{s['coverage']:.1%}|\n" for s in sens['family_sweep'])
 sensitivity+='\n同一数据集、同一种子嵌套抽样：\n\n|G|B199|B999|B4999|\n|---:|---:|---:|---:|\n'+''.join(f"|{s['families']}|"+'|'.join(f"{s['coverage_by_B'][str(b)]:.1%}" for b in (199,999,4999))+'|\n' for s in sens['B_sensitivity'])
 doc('STATISTICAL_COVERAGE_DIAGNOSIS.md','统计覆盖风险：原因、候选与待批准取舍',oldtable+'''\n## 旧DGP到底是什么
两层分别12/8、8/4、2/2家族；任务规模分别40、36、14。每个任务差d=U_g+ε_i，其中U~Uniform[-.35,.35]、ε~Uniform[-.1,.1]独立，理论家族内相关为.35²/(.35²+.1²)=0.9245。家族规模预先给定、与随机效应独立，期望任务宏均值为0。100个外层样本下，95%覆盖率的标准误约2.2个百分点（若真为95%），所以91%或93%不够精确；76%的风险不能当成波动无视。二项区间只是误差说明，不是修复。

**重要估计对象边界：**正式点统计仍为冻结任务的等任务宏平均，层权重固定n_h/n。若所有冻结任务及指定重复已经观测，这个有限集合的实际均值是已知描述量。旧“是否覆盖0”模拟检验的是重复生成家族的超总体期望，不是覆盖这个已知实际均值。要做超总体推广，需要明确家族抽样/独立性与目标人口；要只谈固定任务集，Bootstrap可报告重采样稳定性，不能自动改叫未来任务95%保证。此处没有替换既有点估计或权重，推断解释需正式定案。

## 本轮预先列出的开发比较
9情景各400外层数据集；每组999次开发Bootstrap，符号MC1999（G≤12完整穷举），全部候选共同使用同一数据。代码、配置和每组输出均保留。所有正式B10000/MC100000候选及主指标保持不动。999/1999只是本轮开发计算设置，不是新正式批准数值。

当前百分位采用原statistics.bootstrap的同一族抽样与固定权重；加速实现与原函数在相同Python RNG下逐分位一致的单测通过。basic使用同组分位反射。CR1-t是本项目的比率估计残差线性化+Welch自由度候选，不冒充已完成CR2/wild-bootstrap校准。Hoeffding是独立有界家族下的保守候选；本轮没有实现wild cluster bootstrap，不宣称文献方法已全部复现。

'''+table+'''\n原始诊断JSON的primary_eligible字段仅表示该模拟是否完整观测，不是正式准入；cross_family_dependence仍违反独立性，全部运行均为DIAGNOSTIC_NOT_APPROVAL。missing_MNAR和incomplete_truth两行刻意展示“直接删失/删不完整任务后的错误完整病例诊断”，不是可进入正式分析的方案；这些情况下正式点结论仍NA，报告计划任务分母与识别界。cross_family_dependence故意破坏家族间独立，四种候选都不能据此宣称有效；即使Hoeffding在此小模拟覆盖100%，其理论假设仍不成立。

## 公式与假设
令U_hg=Σ_i∈g d_i，n_hg为家族任务数，θ_h=Σ_g U_hg/n_h。候选V_h=G_h/(G_h−1) Σ_g(U_hg−θ_h n_hg)²/n_h²；V=Σ_h α_h²V_h。Welch df=V²/Σ_h[(α_h²V_h)²/(G_h−1)]，区间θhat±t_df·sqrt(V)。每层少于两家族时此候选NA；这不是精确小样本保证。

独立家族均值X_g∈[-1,1]、固定w_g=n_g/n时，自行推导Hoeffding半径sqrt(2 log(2/.05)Σw_g²)。它面向Σw_g E[X_g]，不是对固定观察均值制造不确定性；家族依赖下不保证。全部候选截到[-1,1]是已知差值参数域，在本开发范围未改变任何正式公式。

'''+power+'''\n零均值情景排零率是Ⅰ类错误诊断；非零μ=.15情景排零率是功效诊断。CR1-t在balanced有改善但不均衡仍欠覆盖，不能宣布通用修复。Hoeffding区间很宽，非零效应功效为0；“覆盖100%”不是充分理由采用。4家族双侧穷举最小p≥2/16=.125，5%阈值下不可能拒绝，不应把零拒绝率说成有检验能力。

## 控制机制与B敏感性（后续探索性，单独版本保留）
读到首批诊断后另行预列了全部家族数与B组合，运行前保存STATISTICS_SENSITIVITY.json；不作为新的确认性检验或挑选最优门槛。

'''+sensitivity+'''\n各200外层样本，不同家族数的数据不是完全相同随机样本。4家族增加B到4999仍约70%，说明至少该设计中计算重复不足不是主要成因；家族数增加影响更大。不能据此把20或50私自定成正式门槛，也不能因某一点更漂亮选择族数。N固定的对照帮助区分“更多任务”与“更多独立家族”。

## 建议与审批选项
- 推荐：保留已选统计接口，在数据设计阶段增加真正独立家族、审计共源/跨家族依赖，并先明确超总体推断目标。少族困难任务保留，分层报告，不删除以抬高覆盖。统计风险目前PARTIAL。
- 备选：CR1-t只作预声明敏感性报告；更换为主要区间须另批且需要更广校准，当前不建议直接替换百分位。
- 备选：独立性确有依据时用有界保守区间表达不确定性，代价是宽度和低功效；家族不独立时仍不能使用其保证。
- 仅有限冻结任务描述：报告配对任务宏差、失败/缺失识别界与稳定性，不使用未经证明的泛化显著性措辞；这是推断解释选择，不篡改SR/ER定义。

理论依据：Cameron与Miller(2015)第VI节说明少簇下方差低估和推断问题，未给本任务的自动保证：https://cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2015.pdf 。有界候选的技术起点为Hoeffding(1963)：https://doi.org/10.1080/01621459.1963.10500830 。本文公式与适用范围是本项目的明确候选推导，不称文献直接验证了本实现。
''')
 base=res['primary_recommended_low_resource_option'];large=res['original_large_candidate_preserved'];mdr=res['MDR_backup']
 doc('BASELINE_RESOURCE_REQUEST.md','强论文基线：可一次审批的资源申请',f'''## 核对结果：仍未复现真实模型
IRCoT（ACL2023）官方提交`{base['official_code_commit']}`，Apache-2.0；确有base和large两套官方HotpotQA配置。本轮只读取代码、固定模型元数据和MDR HEAD，模型运行0、权重下载0。原有large仍是未批准候选，绝不是原论文已冻结且已复现的后端。

**新发现：**官方llm_server/serve.py中编码输入直接`.cuda()`，不能仅因Flan可在CPU加载就说原生服务CPU可运行；它还使用revision=main，原生tokenizer未钉commit。本申请中的固定revision是现在的可复现候选，不是声称知道作者2023年使用的权重提交。

## 申请选项（全部待批准）

|选项|模型/固定revision|核实的选择性文件总量|建议开发包络|说明|
|---|---|---:|---|---|
|A 推荐低资源首选|google/flan-t5-base，`{base['model_revision']}`；tokenizer同revision|{base['selected_download_bytes']:,}字节，约0.994GB|单进程、2CPU、6GiB地址空间、宿主可用RAM约6—8GiB、磁盘8GiB；单任务1200秒、批3600秒，费用0|官方base配置的CPU端口，须披露device适配，不冒充原生CUDA服务|
|B 保留原large候选|google/flan-t5-large，`{large['model_revision']}`；tokenizer同revision|{large['selected_download_bytes']:,}字节，约3.136GB|12GiB地址空间、宿主可用RAM约12—16GiB、磁盘16GiB；其余先同A候选|更大模型加载/上下文峰值未测，16GB整机未必能同时满足OS与服务|
|C MDR备选|官方提交`{mdr['official_commit']}`；q/doc checkpoint未有可信不可变hash|两编码器HEAD合计1,002,008,790字节|原生候选GPU显存8GiB、RAM8—12GiB、磁盘8—16GiB、2CPU、并发1，均未测/未批|真实checkpoint指纹仍BLOCKED；不能用RoBERTa基础权重代替已训练检索器|

A/B仅在用户批准后才能扩大现有2GiB/600秒包络；本轮没有实际使用这些新数值。推荐A与保留B均未自动成为正式方法配置。A是新增推荐，不自动把原large候选换成base。若只同意继续现有资源，保持不下载模型、强基线继续BLOCKED。

A/B总网络量估计分别1.5—3.0GB、3.8—6.0GB，包含CPU运行库/框架和tokenizer、权重，不含全Wikipedia或大型数据包。仅权重/配套文件体积有API证据；框架范围是工程估算，未通过安装测量，不是保证峰值。模型safetensors与PyTorch bin不能重复都下；旧Transformers兼容safetensors需先核查，否则用已列SHA256的官方bin替代并披露大小差异。模型卡Apache-2.0，不收API费用；本机电力/网络不视作已测费用。服务器/GPU租用不包含在本申请。

## 原版依赖与环境
官方IRCoT requirements：torch>=1.7且!=1.12.0；Transformers Git `8637316e5e94ba0a2493e5df7846f2f23f46eaef`；accelerate0.15.0；protobuf3.19.0；typing_extensions<4.6.0；spaCy3.4.1；Elasticsearch Python7.9.1、原服务7.10.2。其余未锁版本仍待解析，不能装latest后自称原版复现。建议隔离Python3.10、CPU torch1.13.1作候选锁；当前平台Python3.12不直接塞旧依赖。该环境未创建，完整wheel锁未验证，预计量有不确定范围。

MDR官方requirements固定Transformers2.11.0；源码还需torch与faiss，原eval脚本将query encoder放CUDA。README的HNSW是CPU索引检索选项，不等于编码器已CPU化。RoBERTa基础tokenizer可固定`{mdr['backbone_revision']}`，但q/doc二进制只有URL/size/ETag/Last-Modified；ETag不是SHA256。必须先获准下载后验hash、检查checkpoint架构与原模型兼容，才可建立真正冻结版本。代码仓库LICENSE为CC-BY-NC-4.0，基础RoBERTa MIT；外链checkpoint无独立许可元数据，下载前仍需确认适用条款。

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
''')
 methods=[]
 from evidence_platform.protocol_r3.baselines import METHODS
 for name,ctor in METHODS.items():
  path='src/evidence_platform/protocol_r3/baselines.py';methods.append({'method':name,'source':path,'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'native_version':'local candidate','Port_Gate_pipeline':'PASS_L_STRUCTURED_DEVELOPMENT','explicit_proof':'common assembler actual submission','spans':'direct structured receipts','replay':'prior 500 raw signatures/ledger audited; 30 changed-pipeline runs checked','status':'PASS_DEVELOPMENT_ONLY','formal_admitted':False,'parameters':ctor().__dict__})
 for name,path,ver in [('DirectRetrievalBaseline','direct_retrieval.py','1.0.0'),('AssociationExpansionBaseline','association_expansion.py','1.0.0'),('RecursiveAssociationSearch','recursive_association.py','0.1.0'),('SpindleSearch','spindle.py','0.1.0')]:
  p=Path('src/evidence_platform/methods')/path;methods.append({'method':name,'source':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'native_version':ver,'native_interface':'run(task,access,seed,open_budget_count), MethodOutput candidate IDs','Port_Gate_pipeline':'NOT_ADAPTED','explicit_proof':False,'spans':'not R3 content receipts','replay':'old-schema regressions only, no new-protocol replay','status':'PARTIAL_LEGACY_ONLY','formal_admitted':False})
 for name,commit,status in [('IRCoT','3c1820f698eea5eeddb4fba3c56b64c961e063e4','BLOCKED_MODEL_ENV_AND_ADAPTER_DIFFERENCES'),('MDR','62eb2427e36a648a927c6e39bb4c748796f7b366','BLOCKED_CHECKPOINT_HASH_AND_RUNTIME'),('EfficientRAG','47c38cf88a35a18aa3f1864836acd5cffb314992','SOURCE_AUDITED_NOT_RUN'),('HippoRAG2','d5c8329422e0a0b834a15874545cb6a74b4f9b26','SOURCE_AUDITED_NOT_RUN'),('Baleen','936c50540ce92d307a5d612c745fc046575285fa','SOURCE_AUDITED_NOT_RUN'),('BFR','b55139dc1e4ea0e8aa817992af74d11955ecbfa8','AUTHOR_FALLBACK_TOY_ONLY_STRICT_K_BLOCKED'),('EPGM','df29287116fa1565b3fd6b485022cd6090dc0b27','PREPRINT_LICENSE_UNCLEARED_NOT_RUN')]:
  methods.append({'method':name,'native_commit':commit,'Port_Gate_pipeline':'IRCoTLAdapter is candidate only' if name=='IRCoT' else False,'explicit_proof':'not admitted','spans':'not admitted','status':status,'formal_admitted':False})
 put(C/'METHOD_INTEGRATION_MATRIX.json',methods)
 table='|方法|真实接口与新链路状态|证明/凭据/回放|资格|\n|---|---|---|---|\n'
 for m in methods:table+=f"|{m['method']}|{m['Port_Gate_pipeline']}|{m.get('explicit_proof')}；{m.get('spans')}|{m['status']}|\n"
 doc('METHOD_INTEGRATION_MATRIX.md','全候选方法集成与版本审查',table+'''\n完整路径、文件hash、原生提交与参数见同名JSON。当前远端research分支仍ba04e5c；本地父提交f69ea66，R3新增功能是本地快照历史，不伪装远端已更新。全部候选未正式准入；“开发链路通过”不等于研究方法胜出。

旧四方法通过的是旧schemas/access：Direct调用access.submit(candidates)，Association解析带“ | ”三元组尾串，递归与Spindle也依赖旧正文/目标格式；直接把JSON多事实正文喂给它们会改变线索提取，不能按名字认定已迁移。需要保留算法，明确解析适配、复现实例及同账本测试再接R3，而不是用新BFS冒充旧递归。

另外Spindle类默认bridge_priority=1，历史behavior_cycle正式对照显式传0；未来候选必须写0并保留其它原生限制，不能漏参数后误称冻结纺锤体。尚未作此正式接入，旧源码未改。IRCoT真实generator=0，BFR仍无模型fallback示例，不作为已发表强基线。

本轮30条新pipeline运行只选已有开发库的direct/multi_target/conflict三类、五基础方法、K8/16，目的为R12/R13状态与事件回归；没有全方法排名或强模型效果结论。一般S摘要和旧四方法未被这30条自动覆盖。
''')
 quota=json.loads(Path('configs/formal-preparation/DATA_SPLIT_MANIFEST.json').read_text())
 doc('DATA_TRUTH_AUDIT.md','正式数据、真值与依赖审查','''## 实际状态
正式task_ids=[]、generator_version=null、corpus_id_list=[]，这些不是生成失败后丢失的结果，而是正式样本/设计尚未批准且数据未生成。1200是候选总量，不是已完成数据。evidence-audit-v1实际重新验算五层配额：主结构160/160/320，压力64/64/128，结构OOD0/16/48，自然半真实30/30/60，公共多跳30/30/60，合计开发284/验证300/保留616。

这些配额只是待批设计。尚无正式family/core/source_event/depends_on目录，无法证明整族分配可满足全部精确层配额；不能用划分器存在替代可行性证书。复用20案例10k SQLite只用于开发，不将其塞进正式1200任务。

## 真实代码问题与修复
原dependency_components合并跨stratum依赖后未当场报错；新增先失败回归保存在dependency-first-failure.txt，本轮修复为CROSS_STRATUM_DEPENDENCY_REQUIRES_REVIEW。明确corpus_block冲突同样拒绝。缺失依赖ID拒绝，不从空依赖字段猜“无依赖”。同一family跨不同任务标签必须整族保留；layer作为次要标签不自动构成冲突，不能为了配额拆族。测试覆盖跨层标签但同主stratum的合法保留、跨真正block冲突和共享来源跨split。

新audit_formal_catalog要求task/family/core、source_event_ids、depends_on、stratum/layer/corpus、truth_complete/truth_version/data_hash/generator_version齐全。空目录BLOCKED，缺元数据BLOCKED；即使元数据通过，也仅叫METADATA_VALID，不叫真值完备认证。

## 新发现的待定实现约束
现有validate_no_leak还强制“整个corpus_id不得跨split”。010/011/016明确要求整族隔离与缓存隔离，但未找到同等明确的整库排他批准条款；同一背景语料含独立任务时，这比family隔离更强。它可能与现有逐层配额不兼容，目前目录为空不能断言一定矛盾。

本轮保留该旧函数，不偷偷放宽；也不把它冒充已批准研究规则。待定FUP-DATA：推荐主机制比较按family/core/source依赖隔离，允许共享固定L语料/索引但缓存逐运行隔离；另做预先声明的整库OOD/跨语料分析。备选是坚持整库排他，但必须联合设计语料分配与配额并重新证明可行。二者不能通过看测试分数来选。

## 真值边界
结构层完整参考需要冻结有限R、全部来源事实与alias/时间、穷举完成或独立可核查分解证书。超operations/time/proof保护线时标TRUNCATED/INCOMPLETE，保留难任务不删除；完整分母主召回NA，不用部分参考冒充全量。有效新路线不在参考族须保留unjudged_valid_pending与统一版本更新，而不是直接算假。自然语言、公开QA支持标注不是全部替代路线完整真值。

## 数据许可证已核查与仍缺项目
HotpotQA官网明确数据与处理Wikipedia为CC BY-SA4.0：https://hotpotqa.github.io/ 。MuSiQue官方README声明数据CC BY4.0、仓库LICENSE同类：https://github.com/StonyBrookNLP/musique 。这些许可事实不等于具体下载版本/派生数据/上游文本许可证全部审核完成；本轮没有下载这些正式数据。原Hotpot仓库LICENSE路径404不能被写成“无许可”，已改从正式项目主页核查；证据保存。

## 进入任务目录审批前的必需证据
1. 最终数量与层配额、所有种子命名空间及corpus/split政策；所有候选仍待定案。
2. 元数据任务清单、依赖闭包及跨split/跨block审计、配额整族分配可行性证书。
3. 语料来源/许可证/版本/hash，来源组及copy_group、规范事实与必要alias映射。
4. 逐任务正反路线/记录最小族、时间/情境、完备/截断状态、独立交叉核验与保护线。
5. 保留数据生成与访问授权；在此之前保留任务ID为空且正式门禁关闭。
''')
 gates=[
 ('R12','明确完整合取反驳与时间量词','PARTIAL','researcher + engineer','批准反驳命题备选登记并据此实现',True),
 ('R13','固定公开解释清单/解析器与裁决版本','PARTIAL','annotation + engineer','结构化测试已过；自由文本解释与解析配置待填',True),
 ('R16','一般摘要事实蕴含与完整来源证书','PARTIAL','annotation + engineer','逐字结构化链已过；一般语义未裁决',True),
 ('STATS','明确推断对象/独立家族设计与统计风险处置','PARTIAL','researcher + statistician','保留原定义；审核全部候选和功效/覆盖证据',True),
 ('MODEL_RESOURCE','真实论文后端下载/资源批准','BLOCKED','researcher','选择IRCoT base/large CPU端口申请或MDR备选；新阈值未启用',True),
 ('STRONG_BASELINE','原生/明确适配的真实模型双验收','BLOCKED','engineer after resource approval','模型复现0，正式强准入0',False),
 ('METHODS','全部正式候选同账本与证明链','PARTIAL','engineer','五基础已过；旧四方法/S/真实强模型未接全',False),
 ('CATALOG','正式家族/语料/真值目录与许可','BLOCKED','researcher + data engineer','候选1200未生成，审批政策和参数后审计目录',True),
 ('CORPUS_POLICY','额外整库排他约束的协议地位','PARTIAL','researcher','保留旧实现，比较family隔离与整库隔离设计',True),
 ('DEV_REGRESSION','专项及全套本地开发回归','PASS','engineer','119专项、281全套；旧500绑定已审查，30选择性新运行',False),
 ('FREEZE','全部条款/参数/源码/证据一致且明确整体批准','BLOCKED','researcher','不得由单项A或测试通过自动替代',True),
 ('FORMAL_START','正式数据生成及比较启动授权','BLOCKED','researcher','本轮未授权未运行',True)]
 machine=[dict(gate_id=i,condition=c,status=s,owner=o,next_step=n,needs_user_approval=u) for i,c,s,o,n,u in gates];gate_evidence={
 'R12':['D01_REMAINING_RULES.md','acceptance-evidence/unit-tests.txt'],
 'R13':['D01_REMAINING_RULES.md','acceptance-evidence/unit-tests.txt'],
 'R16':['D01_REMAINING_RULES.md','acceptance-evidence/unit-tests.txt'],
 'STATS':['STATISTICAL_COVERAGE_DIAGNOSIS.md','acceptance-evidence/statistics-summary.json','acceptance-evidence/sensitivity-summary.json'],
 'MODEL_RESOURCE':['BASELINE_RESOURCE_REQUEST.md'],
 'STRONG_BASELINE':['BASELINE_RESOURCE_REQUEST.md','METHOD_INTEGRATION_MATRIX.md'],
 'METHODS':['METHOD_INTEGRATION_MATRIX.md','acceptance-evidence/independent-replay.json'],
 'CATALOG':['DATA_TRUTH_AUDIT.md','acceptance-evidence/prior-audit.json'],
 'CORPUS_POLICY':['DATA_TRUTH_AUDIT.md'],
 'DEV_REGRESSION':['acceptance-evidence/full-suite.json','acceptance-evidence/unit-tests.txt','acceptance-evidence/independent-replay.json'],
 'FREEZE':['REMAINING_READINESS_GATES.md'],
 'FORMAL_START':['REMAINING_READINESS_GATES.md']}
 for gate in machine:gate['evidence']=[str(D/path) for path in gate_evidence[gate['gate_id']]]
 put(C/'REMAINING_READINESS_GATES.json',machine)
 table='|门禁|条件|状态|责任方|下一步|需审批|\n|---|---|---|---|---|---|\n'+''.join(f"|{i}|{c}|{s}|{o}|{n}|{'是' if u else '技术执行'}|\n" for i,c,s,o,n,u in gates)
 doc('REMAINING_READINESS_GATES.md','剩余门禁及最小审批顺序',table+'''\n## 已可直接采纳的技术事实
281项全套测试、119专项测试的实际日志；旧500条日志身份/配置/签名/账本检查；30新链路回归；固定模型文件体积与commit、MDR不可变hash仍缺。技术事实不需要研究者重复投票，亦不等于研究方案批准。

## 只提交真正剩余的决定
先定FUP-R12反驳备选与区间语义；明确R13解析/标注配置和R16一般摘要裁决来源；同时选择资源申请A/B/C。数据方面只处理实际参数及整库约束新问题，不重选D02—D08 A。统计先明确有限任务描述与家族超总体推广的解释、独立家族设计，再决定是否把候选区间纳入正式方案；当前接口/正式10000候选不动。

模型及语义可分别推进，资源阻塞不停止其它代码工作。审批后由工程侧做真实强基线与全候选适配、正式目录审计和统计预定验收；这些完成后才是最后冻结审批和正式数据/比较启动。

原configs/formal-preparation/FORMAL_READINESS.json六项false原样保留。本轮未批准新参数、未启动正式比较、未用保留结果选方案。D01原始B、其它A与AP单项状态没有被重编号或扩大。

## 信任根核查
旧500条公钥registry由可信运行器在方法运行前写入，绑定identity；本轮从独立registry读公钥，而非接受方法自附公钥。配置hash、日志hash与事件计数都逐份核对，既存363证明的完整核验结果只引用上一独立replay，不冒充本轮重新核验。registry与report都能被同一恶意进程改写时仍需外部不可变锚/隔离，当前没有这个安全保证。源码包SHA可作交付完整性锚，不能替代来源语义正确性。
''')
 doc('FINAL_DELIVERY.md','P0–P1剩余缺口收尾交付',f'''## 本轮实际结果
- R12：未定义反向时不再假称NEITHER/SUPPORT_ONLY；保留NEGATIVE_UNJUDGED。完整合取反驳规则仍待批准，PARTIAL。
- R13：显式多解释条件诊断、公开选择匹配、未知/歧义分离通过；自由文本解释器没有完成，PARTIAL。
- R16：结构化摘要到独立证书、原文hash/跨度/事实键的核验路径已实现；一般自然语言蕴含没有完成，PARTIAL。
- 统计：9情景×400组、四种区间候选及符号检验；另做固定N与B探索性敏感性。未改变原点估计、冻结权重、正式B10000/MC100000、Holm或主指标。候选不是已经采用的新方案。
- 资源：IRCoT base/large模型与tokenizer revision、下载文件SHA/体积明确；MDR两个编码器只做HEAD，二进制hash仍缺。真实模型运行0、强论文公平准入0。
- 全候选：五基础L链路可执行；旧Direct/Association/Recursive/Spindle只是旧schema，不能按名字算新接口通过。
- 正式数据：1200候选五层配额算术通过；正式任务0、目录/依赖/真值/版本待补，split未完成。发现额外corpus排他约束需说明审批地位。

## 实际验收
专项**119项通过**。完整pytest最终**{full['collected']}项通过、失败0**，{full['seconds']:.2f}秒，进程RSS高水位{full['peak_rss_bytes']}字节；使用隔离临时合成夹具，旧测试内部的heldout_test/freeze标签仅为测试接口，不是正式研究保留任务或协议冻结。

首轮全套收集失败是新启动器缺repo根路径；第二轮33失败+6错误主要由启动器缺__main__保护导致multiprocessing重复执行，另有本地包metadata未安装；修正启动器并在独立测试目录安装本项目后最终通过。原失败日志完整保留，不改测试预期，不用重跑掩盖记录。依赖新增为小型pytest及其依赖/本项目测试安装，不是重型模型环境。

30条选择性pipeline回归覆盖三类既有开发案例×五基础×K8/16，约{pilot['elapsed_seconds']:.3f}秒；为本轮行为改变而运行，独立回放逐份核验本轮40份证明、30份签名与账本，并复算指标，没有重跑全部500。旧500条绑定与363证明数审计通过；上一完整proof/指标replay仍引用原记录。

跨stratum依赖不报错的先失败用例保留，修复后通过；多标签同族仍合法保留。stat/corpus/semantic问题没有靠删场景、调阈值或伪造真值解决。

## 下一步需要研究者决定什么
资源申请优先A：官方IRCoT-base CPU端口（约0.994GB指定文件，整体网络约1.5—3GB估计、2CPU/并发1/6GiB地址空间/磁盘8GiB/单任务1200秒/批3600秒，全部待批准）。B保留large；C是checkpoint hash仍缺的MDR。不是请求购买服务器，费用申请0。本轮新包络未启用。

FUP-R12、解析/摘要标注方案、统计推断解释/数据家族设计、corpus隔离政策及原AP10具体数值等在各分项文件提供推荐与备选。无需重选已经确定A/B。最终冻结与正式启动仍BLOCKED。

## 操作与版本
唯一仓库保持ProfMonkey/selective-forgetting-evidence-discovery。起点本地f69ea66d30ccc4d053ed13d44b185dc9851ca51a；当前独立分支work/p0-p1-followup-20261023。远端work/trace-diagnosis-v0-1仍ba04e5cb3660da968fb8a667be2431a1ba9496d7，10分支与7草稿PR只读核对。不推送、不触发CI、不强推/合并/改可见性。

没有付费、没有模型权重下载、没有正式数据生成、没有正式实验、没有整体冻结。只下载元数据/响应头和小型测试依赖。模型资源估计不是实际模型测量。

复查命令（输出换新目录）：
```bash
python scripts/development_checks.py unit --output artifacts/NEW/unit.txt
python scripts/development_checks.py followup-statistics --output artifacts/NEW/statistics
python scripts/development_checks.py followup-sensitivity --output artifacts/NEW/sensitivity
python scripts/development_checks.py followup-pipeline --output artifacts/NEW/pipeline
python scripts/followup_full_tests.py artifacts/NEW/full-suite
```
full_tests使用../followup-test-deps隔离测试依赖；移交后按锁文件安装测试依赖并设置路径，不声称跨平台已验收。其Linux resource/affinity守卫沿原2GiB、2CPU、600秒包络；模型新申请数值从未运行。
''')
 put(D/'README.md','# 收尾交付阅读顺序\n\n先读FINAL_DELIVERY与REMAINING_READINESS_GATES，再查D01、统计、资源和方法/数据分项。机器映射在configs/p0-p1-followup-20261023；原始运行在artifacts/p0-p1-followup-20261023。原016与既有协议未覆盖。\n')
 put(C/'SOURCE_FINGERPRINTS.json',{'scope':'local follow-up candidate, not approved/frozen','files':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path('src/evidence_platform/protocol_r3').glob('*.py'))},'prior_commit':'f69ea66d30ccc4d053ed13d44b185dc9851ca51a'})
 print('documents',len(list(D.glob('*.md'))),'methods',len(methods))
if __name__=='__main__':main()

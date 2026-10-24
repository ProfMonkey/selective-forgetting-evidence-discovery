"""Evidence-backed final status; never manufactures tasks, annotations or PASS gates."""
from pathlib import Path
import json,hashlib,re,subprocess
from dataclasses import asdict
R=Path.cwd();D=R/'docs/final-execution-20261023';C=R/'configs/final-execution-20261023';A=R/'artifacts/final-execution-20261023';D.mkdir(exist_ok=True)
def load(p):return json.loads(Path(p).read_text())
def put(p,value):Path(p).write_text(value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2))
def doc(name,title,text):put(D/name,'# '+title+'\n\n状态：最终一次性执行授权下的真实开发交付；正式门禁未全部通过，不是正式实验结果。\n\n'+text.rstrip()+'\n')
def main():
 from evidence_platform.protocol_r3.final_design import quota_plan
 from evidence_platform.protocol_r3.final_gate import permit_start
 approved=load(C/'APPROVAL_RECORD.json');model=load(A/'model-download-v1/report.json');pilot=load(A/'ircot-real-v2/summary.json');replay=load(A/'ircot-real-v2/independent-replay.json');legacy=load(A/'legacy-pilot-v1/runs.json');lr=load(A/'legacy-replay-v1/independent-replay.json');full=load(A/'full-suite-delivery/result.json')
 unit=(A/'unit-ood-after.txt').read_text();count=int(re.search(r'Ran (\d+) tests',unit).group(1));start='6faaeff8abe392d334f368a284770e3d0b3f2196'
 sources={str(p):{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in [*Path('evidence/protocols').glob('*'),Path('evidence/final-execution-20261023/AUTHORIZATION.md')] if p.is_file()};put(C/'SOURCE_INDEX.json',sources)
 doc('FINAL_PROTOCOL_STATUS.md','最终协议与审批状态','''## 本轮新增已记录决定
六项方向与AP10-1—AP10-8全部按新提示词记录为已确认，不再向用户重复询问。AP10记录、授权原文及hash在configs/final-execution-20261023/APPROVAL_RECORD.json和evidence/final-execution-20261023/AUTHORIZATION.md。历史016、014原文保留原历史状态，不将它们改写成过去已经整体批准。

- D01原始B及其他既有A保留；具体条款仍以014/015/016及真实审批记录为准。
- 1200是候选任务目标；全局split 60/20/20；确定性1次，随机3次；K16为主要，4/8/32/64全部为次要。
- 推断目标为新独立任务家族上的任务加权平均配对效果，固定测试集描述另报；现有正式统计实现与固定层权重不改。
- IRCoT-base免费必需权重已获授权并实际下载；不再写“模型下载待批”。MDR及其他模型权重未获本轮授权，未下载。
- AP10-8为十门禁全通过后的条件启动授权，不是门禁通过证明。整体协议未冻结，N十万/百万仍不运行。

## 已解决与未解决
R12时点原子反驳登记校验与未证明不等于否定已补实现；区间量词不能从本次原则批准中猜造。R13与R16已补独立复核记录、分歧第三人裁决、来源跨度/事实/摘要绑定接口；真实双人标注记录0，不能由AI伪造人员和判断。一般自然语言端到端数据标注及解析仍未验收。

原旧配置要求整个corpus不能跨split的额外限制保持历史可读；新final_design.validate_split_dependencies按本轮已明确的家族/core/source_event/depends_on规则检查，不能仅同corpus就认定泄漏。同库索引权限与跨split缓存仍须另验。

协议R00公开规则/解析/时间/正式关系字典、完整正式目标反驳表、最终方法与主对照声明尚未冻结。没有把“实现接口”扩大为规则全域通过。
''')
 base=load('configs/formal-preparation/RULE_CONFORMANCE_MATRIX.json');matrix=[]
 lines='|规则|原文与实现|实际测试证据|开发范围|正式状态/边界|\n|---|---|---|---|---|\n'
 for row in base:
  rid=row['rule_id'];original_tests=row['tests'];names=re.findall(r'test_[A-Za-z0-9_]+',original_tests);found=[n for n in names if re.search(r'^'+re.escape(n)+r' .* \.\.\. ok$',unit,re.M)]
  extra=''
  if rid.endswith('R12'):extra='approved_operations.evaluate_refutations；test_refutation_missing_is_not_negative/test_interval_point_not_promoted'
  if rid.endswith('R13'):extra='approved_operations.check_reviews；test_independent_review_agree/test_disagreement_requires_third'
  if rid.endswith('R16'):extra='summary_receipts.SummaryRegistry；test_reviewed_natural_span/test_valid_hash_unsupported_does_not_entail'
  m={**row,'approval':'original choices retained; latest operational choices confirmed, not whole-package freeze','actual_evidence':'artifacts/final-execution-20261023/unit-ood-after.txt','tests_found_in_latest_log':found,'tested_scope':'PASS' if found else 'PARTIAL','status':'PARTIAL','additional_implementation':extra,'formal_boundary':'structured development tested; final rule/target/annotation/domain package and full formal admission not completed'};matrix.append(m)
  lines+=f"|{rid}|{row['source']}；{row['implementation']}|{original_tests}；最新日志匹配{len(found)}项|{m['tested_scope']}|PARTIAL；正式包/数据范围待闭合|\n"
 put(C/'D01_CONFORMANCE_FINAL.json',matrix)
 doc('D01_CONFORMANCE_FINAL.md','R00—R16最终符合性矩阵',lines+'\n不是17条全域均已验收。原文逐字摘录、测试命中清单、新接口及边界见同名JSON；源文件指纹见SOURCE_INDEX.json。专项测试实际'+str(count)+'项通过，不能以数量替代语义覆盖。\n')
 doc('R12_R13_R16_VALIDATION.md','三项规则真实验收边界','''## R12
新增public-refutations-1登记结构：绑定正目标规范列表hash、反驳命题ID、显式负前提、scope和冻结登记hash。只有同一时点、关系/方向/情境相容的预登记原子反驳允许求证；任何未证明子目标都不触发否定。区间scope拒绝INTERVAL_REFUTATION_POLICY_REQUIRED，不将局部反例泛化为整段。空登记不自动生成反驳。

这是单独的独立诊断接口，还未把完整反驳族、路线并集/去重、显式公共负目标与pipeline的组装/评分全面连接。旧pipeline的negative_goals仍在reference结构中，由共同组装器消费；不能仅凭它的EXPLICIT_PUBLIC_CLAIM标签就宣称正式公共登记已满足。该新发现保持正式权限/语义门禁PARTIAL，不能偷偷把reference给搜索方法。

## R13
独立审核记录要求两位不同reviewer_id、item_hash、annotation_version；分歧没有第三人时UNJUDGED，有第三人须不同身份且记录理由。既有解释列表逐解释核验、不挑最好、未知与歧义分离保留。test夹具中的fixture-a/b/c只是测试角色，实际人类标注0。来源hash或不同字符串ID不能证明真实人员独立；实际流程需登记人员与独立初审记录并由第三人裁决。自动自由文本合理解释枚举仍未完成，不排除困难任务来换PASS。

## R16
在原逐字结构化引用外，新增independently_adjudicated_entailment证书路径。外部可信根钉住证书；证书同时绑定source_hash、span_hash、fact_key及实际摘要content_hash，引用两人/第三人复核记录。UNSUPPORTED、UNJUDGED、无复核、变换事实或摘要内容均不得获可信蕴含凭据。摘要暴露仍只含实际呈现的规范事实，来源跨度是核验侧读取，不免费给搜索端。

这验证了人工语义判定结果的保存、绑定与拒绝机制，不证明这些判定内容本身正确。实际一般摘要人工核验0；自然正文→抽取事实→参考真值→暴露→提交的全链仍需真实标注验收，因此R16总体PARTIAL。来源冲突不使另一方合法证明自动失效；正反分开核验。

对应测试：tests/r3/test_final_operations.py、test_final_summary_reviews.py及原test_followup_rules.py。第一次缺模块/语义路径失败日志保留，随后实现通过。不能把结构化模拟角色当作真实双人标注。
''')
 previous=(Path('docs/p0-p1-followup-20261023/STATISTICAL_COVERAGE_DIAGNOSIS.md')).read_text()
 doc('STATISTICAL_CALIBRATION_FINAL.md','统计校准最终判定','''AP10-5本轮明确超总体推广目标，之前“推断对象待选择”不再要求用户重复选择；固定保留集的已知描述均值仍另报。Bootstrap固定原任务层权重、家族整体配对、任务内种子先平均；精确符号检验b/M，Monte Carlo(b+1)/(B+1)，Holm声明族不改。生产statistics.py未修改。

现有预列9情景×400组的原始输出仍为本轮校准依据，不为显示完成重复跑同一批。少家族/不均衡/家族间依赖/MNAR风险没有消失；不能选最好看的候选顶替正式方案。以400组看few_zero当前percentile .65、CR1-t .9175；unequal_effect当前.8575、CR1-t .885。Hoeffding宽且功效低，独立家族假设失效时也无保证。没有适用且已预定验收通过的候选覆盖正式设计，因此推断门禁BLOCKED。

Bootstrap10000、MC100000等既有候选数值保留原状态；本轮选定指标/估计目标并未自动批准未定参数、主比较对象或接受阈值。没有正式p值、没有显著性胜负。后续需真实家族分布/分层权重/独立抽样框、固定可接受校准准则，再进行匹配设计的校准。

以下完整承接上一开发诊断（历史“待选推断对象”描述已由本轮AP10-5覆盖；数值/原始输出不改）：\n\n'''+previous)
 doc('BASELINE_REPRODUCTION_FINAL.md','IRCoT-base真实运行与正式准入分界',f'''## 来源与模型
IRCoT：Harsh Trivedi、Niranjan Balasubramanian、Tushar Khot、Ashish Sabharwal，Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions，ACL2023，10014—10037，DOI10.18653/v1/2023.acl-long.557，https://aclanthology.org/2023.acl-long.557/ 。官方仓库StonyBrookNLP/ircot固定3c1820f698eea5eeddb4fba3c56b64c961e063e4，Apache2。旧官方读取证据保持；本轮重新核查ACL来源。

实际模型/tokenizer：google/flan-t5-base@7bcac572ce56db69c1ea7c8af255c5d7c9672fc2。选择下载8份必需文件共{model['expected_bytes']:,}字节，含README/license；只一份safetensors，SHA256=1dfb70afdcedceb9f9fae2f9b68e004ad934361fb35b9b2bd50b45ea90790fc8。下载前可用磁盘{model['disk_before']:,}字节；逐文件size、LFS SHA256或Git blob固定验证。模型文件不重复装入源码ZIP，以下载脚本/manifest精确恢复。

## 实际结果
v1选择器用了不存在的multi_hop标签，实际只有1条任务；scope说明误写two，不能据此声称跑过两条。原v1不覆盖，v2改为现有two_hop并明确断言案例数，实际2任务、{pilot['model_calls']}次真实生成（含一次官方提示示例）。v2耗时{pilot['seconds']:.3f}秒，加载{pilot['load_seconds']:.3f}秒，峰值RSS{pilot['peak_rss_bytes']:,}字节。独立回放{replay['runs']}运行/{replay['proofs']}证明/{replay['ledger']}账本通过；v1另有1条回放通过。没有用输出是否正确宣称原论文指标复现。

## 必须保留的差异
这是CPU开发适配，原生论文完整复现NOT_RUN、强论文严格公平正式准入0。Torch2.5.1+cpu、Transformers4.46.3、tokenizers0.20.3、sentencepiece0.2.0、safetensors0.4.5，与官方2023依赖不同。运行时实际依赖锁及两次pip元数据重复清理记录保留；不能称旧原生环境已经运行。

只截取官方仓库一条demonstration，非配置选定全部few-shot；官方示例是提供上下文的生成检查，不是HotpotQA dev全流程。平台SQLite FTS5替代Elasticsearch；当前adapter per_step2/max_reason_steps3/context2048/输出128，与官方每轮6/global15/context6000/output200不同；当前句子后处理及answer-is冒号解析尚未对齐。配置更小只为开发链路，不可混入严格同K正式主比较。模型tokenizer提示超过model_max_length512时曾发出警告，实际未报错；未据此宣称长上下文效果等价。日志中有实际input/output token、完整提示和生成，未静默截断。

原生IRCoT也只以QA找到答案为主要停止目标，和发现全部多套支持路线不同；要正式比较须冻结明确适配身份、证明组装规范及敏感性，而不是强迫它变成我们的搜索方法。当前只能称“真实模型驱动的IRCoT候选CPU适配运行”，不是已通过正式强基线。

命令：python scripts/final_model_download.py（不可覆盖旧目录）；python scripts/final_ircot_pilot.py artifacts/UNIQUE/ircot；python scripts/p0_replay.py --directory artifacts/UNIQUE/ircot --output artifacts/UNIQUE/ircot/independent-replay.json。

## 资源与其它候选
仅下载IRCoT-base；MDR、Flan-large和其它模型未下载，费用0，无云/API。CPU安装使用独立ircot-cpu-env，运行6GiB地址空间/2CPU，主机cgroup8GiB内存；不是在用户Windows电脑上实际运行，不能把本环境峰值保证到ThinkBook。MDR checkpoint hash/环境/额外模型下载不在本轮授权，保持BLOCKED。其他候选沿已有真实源码许可审计，不冒充已运行。
''')
 methods=load('configs/p0-p1-followup-20261023/METHOD_INTEGRATION_MATRIX.json')
 for m in methods:
  if m['method'] in ['DirectRetrievalBaseline','AssociationExpansionBaseline','RecursiveAssociationSearch','SpindleSearch']:
   m.update(latest_adapter='src/evidence_platform/protocol_r3/legacy_bridge.py',latest_runs='artifacts/final-execution-20261023/legacy-pilot-v1',latest_replay='artifacts/final-execution-20261023/legacy-replay-v1/independent-replay.json',status='PARTIAL_DEVELOPMENT_ADAPTER',formal_admitted=False)
  if m['method']=='IRCoT':m.update(status='PARTIAL_REAL_CPU_MODEL_DEVELOPMENT',real_model_runs=2,real_generation_calls=pilot['model_calls'],model_revision='7bcac572ce56db69c1ea7c8af255c5d7c9672fc2',evidence='artifacts/final-execution-20261023/ircot-real-v2',formal_admitted=False)
 put(C/'METHOD_ADMISSION_MATRIX.json',methods)
 doc('METHOD_ADMISSION_MATRIX.md','全部方法准入最终状态','''|方法组|本轮实际状态|正式资格|
|---|---|---|
|五基础|已有119/281等历史验收；本轮全套回归覆盖|结构化L开发通过，非论文强基线|
|Direct|原类通过Port桥接，direct/two_hop/multi_fact共3运行|开发范围通过，尚未全正式任务验收|
|Association/Recursive/Spindle|原算法类不改，single-fact序列化桥接；各2正常/1多事实明确TECH_ERROR|PARTIAL，不删除困难任务；Spindle bridge_priority=0保留|
|IRCoT-base|真实CPU模型2任务7生成且独立回放|PARTIAL；原生完整复现未做，严格主比较未准入|
|MDR及其他文献候选|已有论文/源码审计保留，无真实模型运行|BLOCKED/NOT_RUN；不弱化替换|

12条旧方法开发记录中3条多事实失败保留在原runs.json；独立回放目录只选择9条COMPLETED并保留SELECTION.json，不能把9/9回放当12/12方法成功。来源/候选经统一Gate，原生候选ID提交由共同组装器实际产生证明，再独立核验；不会由评价器修补证明。

桥接保留单条结构化Fact的原实体/关系字符串，无隐藏alias/真值规范化；旧算法对非link类型的导航过滤依然是原机制，没有为了提高结果把任意类型改名link。因此它们在一般类型、多事实下的正式适用性需后续明确适配，不能凭名称与旧结果准入。所有源码配置hash、参数、原生版本、旧状态及新证据在同名JSON，正式准入数仍0。
''')
 plan=quota_plan();put(C/'DATA_SPLIT_PLAN.json',plan)
 doc('DATA_TRUTH_SPLIT_AUDIT.md','正式任务、家族、真值与划分审计','''1200目标与全局60/20/20已确认，不重复审批。算术目标720/240/240。保留五层任务总数640/256/64/120/120，保留结构OOD开发0、验证16、测试48，不误把全局比例当每层比例。其余分层分配只是可行候选，实际家族图未存在，不能宣布正式可行或完成split。

候选表在DATA_SPLIT_PLAN.json：结构422/125/93，压力154/51/51，结构OOD0/16/48，自然72/24/24，公共72/24/24。若完整依赖组件无法满足，就按授权保持门禁，不能拆家族或丢难题。

实际正式任务0、实际独立家族数未知、正式真值0、正式split未建立。未生成保留任务或使用保留结果调参。1200个实例无法单独证明统计精度；需要真实组件大小/抽样框/家族数及按实配校准。现有开发模板20类不等于1200独立家族；不能把变体当独立样本。

新validate_split_dependencies按family/core/source_event/depends_on闭包拒绝跨split，未知依赖拒绝；同corpus不是自动依赖，但索引、缓存及预处理权限仍需核对。隔离规则单元例不是正式目录审计。

完整真值须保留有限规则穷举完成证据、别名/时间/关系/来源域、所有最小规范事实路线、记录级最小支持分别核查；时间/数量上限触发则INCOMPLETE/TRUNCATED，不能NEITHER。自然语料还需独立标注和数据许可/具体版本，尚缺。HotpotQA CC-BY-SA4、MuSiQue CC-BY4的既有核查保留，不等于已获所有派生材料完整标注与来源许可审计。

由于语义/标注/统计/强基线门禁未全部通过，本轮不提前生成正式数据。这样遵守AP10-8先验收再生成，不是遗漏已经批准的目标比例。
''')
 # Every gate links evidence without pretending schema existence proves truth.
 gates=[
 (1,'R00及全部适用推理/权限/真值规则','PARTIAL',['docs/final-execution-20261023/D01_CONFORMANCE_FINAL.md'],'区间反驳、正式类型/解析规则包及部分原审批题文仍不完整；不能整体冻结'),
 (2,'R12/R13/R16正式范围/标注流程','PARTIAL',['docs/final-execution-20261023/R12_R13_R16_VALIDATION.md'],'真实独立双人/第三人标注0；一般自然语言全链和pipeline公共反驳登记未接全'),
 (3,'统计校准/主比较/多重比较','BLOCKED',['docs/final-execution-20261023/STATISTICAL_CALIBRATION_FINAL.md'],'已定推广目标，未获匹配正式设计的可靠校准；主方法/对照声明族未固定'),
 (4,'正式规模/家族图/划分/真值','BLOCKED',['configs/final-execution-20261023/DATA_SPLIT_PLAN.json'],'1200候选，实际目录及独立家族未知；不得在其它门禁前生成正式数据'),
 (5,'全部正式方法/至少一强基线准入','PARTIAL',['configs/final-execution-20261023/METHOD_ADMISSION_MATRIX.json','artifacts/final-execution-20261023/ircot-real-v2/independent-replay.json'],'真实模型已运行，严格强准入0；旧三关联类多事实明确失败'),
 (6,'访问/证明/日志/指标端到端','PARTIAL',['artifacts/final-execution-20261023/legacy-replay-v1/independent-replay.json','artifacts/final-execution-20261023/ircot-real-v2/independent-replay.json'],'开发范围通过；正式自然语言/阶段污染/全权限仍未全域验收'),
 (7,'方法/模型/依赖/种子/资源/清单冻结','PARTIAL',['configs/final-execution-20261023/CPU_ENVIRONMENT_LOCK.txt','configs/final-execution-20261023/FORMAL_RUN_MANIFEST.json'],'模型已固定，正式方法/提示/主比较和完整任务清单未冻结'),
 (8,'保留隔离/失败/重跑规则','PARTIAL',['docs/final-execution-20261023/DATA_TRUTH_SPLIT_AUDIT.md','artifacts/final-execution-20261023/legacy-replay-v1/SELECTION.json'],'失败历史保留；正式split/隔离执行证据尚不存在'),
 (9,'免费现有资源及安全余量','PARTIAL',['artifacts/final-execution-20261023/model-download-v1/report.json','artifacts/final-execution-20261023/ircot-real-v2/summary.json'],'已执行CPU开发范围资源实测通过；完整正式矩阵耗时/索引资源仍须复核，因此正式资源门禁保持PARTIAL'),
 (10,'报告/日志/版本产物路径','PASS',['docs/final-execution-20261023/FINAL_DELIVERY.md','configs/final-execution-20261023/SOURCE_INDEX.json'],'文件与失败原始日志保留；不替代其它门禁')]
 grows=[dict(id=i,condition=c,status=s,evidence=e,blocker=b) for i,c,s,e,b in gates];put(C/'FORMAL_GATES.json',grows)
 try:permit_start(grows);allowed=True
 except PermissionError as e:allowed=False;denial=str(e)
 manifest={'schema':'conditional-formal-plan-1','authorization_source':approved['source'],'N':10000,'K':[4,8,16,32,64],'primary_K':16,'secondary_K':[4,8,32,64],'candidate_tasks':1200,'split_ratio':[.6,.2,.2],'deterministic_repetitions':1,'random_repetitions':3,'seed_plan':{'data_generation':2026102301,'split':2026102302,'method_random':[2026102303,2026102304,2026102305],'statistics_bootstrap':20261022,'statistics_MC':20261022},'seed_plan_state':'explicit operational plan, frozen only after all gate evidence and final source/model/task manifest binding','task_ids':[],'method_configs':[],'run_ids':[],'start_permitted':allowed,'status':'BLOCKED','reason':denial,'cannot_execute_empty_manifest':True,'required_per_run':['task_id','family_id','stratum','split','N','K','method_commit','model_revision','prompt_hash','config_hash','data_hash','rule_hash','algorithm_seed','attempt','budget_ledger','exposure_receipts','submitted_proofs','independent_verdicts','raw','adjusted','failure_scope','time_RSS_disk','paired_window'],'generated_formal_data':False};put(C/'FORMAL_RUN_MANIFEST.json',manifest)
 table='|门禁|条件|状态|证据|未闭合原因|\n|---|---|---|---|---|\n'+''.join(f"|{i}|{c}|{s}|{'；'.join(e)}|{b}|\n" for i,c,s,e,b in gates)
 doc('FORMAL_GATE_REPORT.md','十项正式门禁与自动启动判定',table+'\n实际调用permit_start结果：'+denial+'。AP10-8条件未满足，正式启动NO。门禁9保持PARTIAL：开发资源实测不能替代整个正式矩阵的资源准入。没有把NA或未知改成PASS。\n')
 # Explicit non-result marker rather than fabricated formal report.
 doc('FORMAL_EXPERIMENT_REPORT.md','正式实验未运行说明','状态NOT_RUN：十项门禁未全部PASS。正式数据0、正式运行0、正式p值0。此文件仅为交付占位说明，不是正式结果报告；无方法胜负、无正式显著性声明、无N十万/百万运行。')
 doc('FINAL_DELIVERY.md','最终一次性执行交付',f'''## 实际结果
1. 六项方向、AP10八项选择已落实为真实审批记录；原始A/B未改，整体未冻结。
2. R12补登记时点反驳接口，R13/R16补两人/第三人审查记录和自然正文语义证书绑定；原文未定义的区间反驳与真实人工标注仍PARTIAL，不能虚构。
3. 统计沿用全部9情景/400组证据与敏感性；适用校准没有通过，生产定义/权重/Holm未改。禁止正式显著性/强推广声称。
4. 已免费下载并校验唯一获准Flan-T5-base；CPU适配v2实际2任务/{pilot['model_calls']}次生成/2套证明独立回放。真实模型链路完成，原生完整复现NOT_RUN，正式强准入0。
5. 原四类已桥接，12任务运行：9完成/3多事实TECH_ERROR；9证明独立回放。失败不删除，三关联类不因此正式准入。五基础及其它候选状态明列。
6. 1200仍目标候选，正式任务0、实际家族未知、真值未生成、split未建立；全局60/20/20目标配置已改720/240/240且保留OOD不入开发。
7. 十门禁仅工程产物路径1项PASS，其余PARTIAL/BLOCKED；正式实验未启动，不能伪装完成。
8. 无正式运行指纹，因为运行0；存在模型revision/hash、开发配置/日志/证明/签名/账本和可恢复脚本。
9. 费用0、只下载获准base权重及CPU依赖，无其它模型、无云/API、无GitHub推送、无CI。

## 测试与命令
专项最新{count}项通过（unit-ood-after.txt）；全套最新{full['collected']}项、失败{full['failed']}、{full['seconds']:.3f}秒，RSS{full['peak_rss_bytes']:,}字节，见full-suite-delivery/result.json。首次红灯日志以及多事实真实失败保留，不用新输出覆盖。此前281项是历史证据，不假称每一轮重新开发。

```bash
python scripts/development_checks.py unit --output artifacts/UNIQUE/unit.txt
python scripts/followup_full_tests.py artifacts/UNIQUE/full-suite
python scripts/final_ircot_pilot.py artifacts/UNIQUE/ircot
python scripts/p0_replay.py --directory artifacts/UNIQUE/ircot --output artifacts/UNIQUE/ircot/replay.json
FOLLOWUP_OUTPUT_DIR=artifacts/UNIQUE/legacy PYTHONPATH=src python scripts/final_legacy_pilot.py
PYTHONPATH=src python scripts/final_execution_documents.py
```

脚本输出目录都须全新；原模型下载脚本不覆盖既有模型目录。CPU依赖在独立目录，锁文件与下载计划/安装原始日志保留。模型权重不塞进86MB级源码包，按固定清单重取；未假称跨平台环境验收。

## Git与操作
本轮起点{start}，独立分支work/final-execution-20261023。远端重新只读核对：10分支，7开draftPR，研究分支ba04e5cb3660da968fb8a667be2431a1ba9496d7；CI配置存在pull_request自动触发。未推送，提供本地提交与bundle。历史为本地快照导入，不是完整上游克隆。所有最后提交号以交付VERSION.json为准。

## 最小解除顺序
先提供真实独立解释/摘要标注与区间反驳定义；工程侧将公共反驳登记、全部事实解析与自然文本暴露—证明链接全。冻结有竞争力的真实IRCoT适配并完成官方示例流程/敏感性及同K准入；确定新方法/主要对照/声明族。准备真实家族目录元数据和匹配设计校准；这些通过后才能按AP10-8生成正式数据、封存split和启动五档比较。已批准的AP10比例/重复/主要K/免费base权限不需重问。
''')
 print('docs',len(list(D.glob('*.md'))),'formal_allowed',allowed,'unit',count,'full',full['collected'])
if __name__=='__main__':main()

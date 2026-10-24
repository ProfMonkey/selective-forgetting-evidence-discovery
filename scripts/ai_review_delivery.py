"""Generate versioned amendment/documents from actual development evidence only."""
from pathlib import Path
import sys,json,hashlib,shutil
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import digest
from evidence_platform.protocol_r3.ai_review import assess_review_readiness
from evidence_platform.protocol_r3.final_gate import permit_start_ai_review

def main():
 D=R/'docs/final-execution-20261023/ai-review';C=R/'configs/final-execution-20261023/ai-review';E=R/'evidence/ai-review-20261023';A=R/'artifacts/ai-review-20261023'
 for p in [D,C,E]:p.mkdir(exist_ok=True,parents=True)
 load=lambda p:json.loads(p.read_text())
 put=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2))
 auth=R.parents[1]/'upload/关联证据发现研究_取消真人审核改为AI证据审核_协议修订与后续一站式执行提示词_20261023(1).md';shutil.copyfile(auth,E/'EXECUTION_AUTHORIZATION.md')
 prompt=(C/'AI_REVIEW_PROMPT.md').read_text();policy={'version':'ai-evidence-review-1','human_requirement':'REMOVED','allowed_prompt_hashes':[digest(prompt)],'allowed_model_hashes':[],'validated_modes':['structured_fact','controlled_sentence_v1']};put(C/'AI_REVIEW_POLICY.json',policy)
 put(C/'AI_REVIEW_POLICY_HASH.json',{'core_digest':digest(policy),'sha256_file':hashlib.sha256((C/'AI_REVIEW_POLICY.json').read_bytes()).hexdigest()})
 inpkeys=['source_id','source_version','source_hash','spans','target','normalized_facts','context','tense','quantifier','polarity','alternatives','summary_content_hash','language_mode']
 schema={'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:association-evidence:ai-review:1','type':'object','additionalProperties':False,'required':['version','policy_hash','input','input_hash','review_provenance_type','model','prompt_hash','output','scope','license_status','created_at','review_history'],'properties':{'version':{'const':'ai-evidence-review-1'},'policy_hash':{'type':'string'},'input':{'type':'object','required':inpkeys,'additionalProperties':False,'properties':{k:{} for k in inpkeys}},'input_hash':{'type':'string'},'review_provenance_type':{'enum':['AI_SINGLE_REVIEW','AI_RECHECK','DETERMINISTIC_VERIFICATION','UNJUDGED']},'model':{'type':'object','required':['interface','model_id','deployment_revision','settings'],'properties':{'interface':{'type':'string'},'model_id':{'type':'string'},'deployment_revision':{'type':['string','null']},'settings':{'type':'object'}}},'prompt_hash':{'type':'string'},'output':{'type':'object','required':['decision','reason','fact_decisions'],'properties':{'decision':{'enum':['SUPPORTED','UNSUPPORTED','UNJUDGED','AMBIGUOUS','CONFLICT']},'reason':{'type':'string','minLength':1},'fact_decisions':{'type':'array'}}},'scope':{'enum':['development','formal_candidate']},'license_status':{'type':'string'},'created_at':{'type':'string'},'review_history':{'type':'array','minItems':1}}}
 schema['properties']['input']['properties'].update({'source_id':{'type':'string'},'source_version':{'type':'string'},'source_hash':{'type':'string'},'spans':{'type':'array','minItems':1,'items':{'type':'object','additionalProperties':False,'required':['start','end','quote','hash'],'properties':{'start':{'type':'integer','minimum':0},'end':{'type':'integer','minimum':1},'quote':{'type':'string'},'hash':{'type':'string'}}}},'normalized_facts':{'type':'array'},'alternatives':{'type':'array'},'language_mode':{'enum':['structured_fact','controlled_sentence_v1','unrestricted_text']}})
 put(C/'AI_REVIEW_EVIDENCE_SCHEMA.json',schema)
 put(C/'AI_REVIEW_POLICY_STATUS.json',{'approval':'USER_EXPLICIT_PROSPECTIVE_AMENDMENT','human_requirement':'REMOVED','legacy_human_records_preserved':True,'natural_language_quality':'NOT_YET_VALIDATED','model_deployment_revision':None,'all_protocol_frozen':False,'AI_is_not_independent_gold':True,'schema_semantic_checks':'AIReviewRegistry.check plus source/span and deterministic verifier; JSON shape alone never authenticates source or entailment'})
 v=load(A/'reconciled-delivery/AI_REVIEW_21_CASES.json');shutil.copyfile(A/'reconciled-delivery/AI_REVIEW_21_CASES.json',D/'AI_REVIEW_21_CASES.json');shutil.copyfile(A/'reconciled-delivery/DEVELOPMENT_RULE_DICTIONARY.json',C/'DEVELOPMENT_RULE_DICTIONARY.json')
 full=load(A/'full-suite-policy-final/result.json');unit=(A/'unit-policy-final.txt').read_text();assert 'Ran 195 tests' in unit and unit.rstrip().endswith('OK');assert full['collected']==357 and full['failed']==0 and full['exit_status']==0
 commands=[('unit-first-red','PYTHONPATH=src python -m unittest discover -s tests/r3 -p test_ai_review.py',1,'artifacts/ai-review-20261023/first-red.txt'),('legacy-migration-first-red','PYTHONPATH=src python -m unittest discover -s tests/r3 -p test_ai_review.py',1,'artifacts/ai-review-20261023/legacy-migration-first-red.txt'),('unit-final','python scripts/development_checks.py unit --output artifacts/ai-review-20261023/unit-policy-final.txt',0,'artifacts/ai-review-20261023/unit-policy-final.txt'),('full-final','PYTHONPATH=/workspace/scratch/771c2e18286c/followup-test-deps python scripts/followup_full_tests.py artifacts/ai-review-20261023/full-suite-policy-final',0,'artifacts/ai-review-20261023/full-suite-policy-final/result.json'),('reconcile','PYTHONPATH=src python scripts/ai_review_reconcile.py artifacts/ai-review-20261023/reconciled-delivery',0,'artifacts/ai-review-20261023/reconciled-delivery/AI_REVIEW_21_CASES.json'),('quality-prepare','PYTHONPATH=src python scripts/ai_review_quality_controls.py prepare artifacts/ai-review-20261023/quality-controls-v1',0,'artifacts/ai-review-20261023/quality-controls-v1/review_inputs.json'),('quality-score','PYTHONPATH=src python scripts/ai_review_quality_controls.py score artifacts/ai-review-20261023/quality-controls-v1',0,'artifacts/ai-review-20261023/quality-controls-v1/quality_report.json'),('AI-pipeline','PYTHONPATH=src python scripts/ai_review_pipeline_pilot.py artifacts/ai-review-20261023/pipeline-policy-final',0,'artifacts/ai-review-20261023/pipeline-policy-final/independent-replay.json'),('Gminus','PYTHONPATH=src python scripts/gminus_interval_pilot.py artifacts/ai-review-20261023/gminus-policy-final',0,'artifacts/ai-review-20261023/gminus-policy-final/independent-replay.json'),('multifact','PYTHONPATH=src python scripts/gminus_multifact_regression.py artifacts/ai-review-20261023/multifact-policy-final',0,'artifacts/ai-review-20261023/multifact-policy-final/independent-replay.json'),('IRCoT-replay','PYTHONPATH=src python scripts/p0_replay.py --directory artifacts/p0-closure-20261023/ircot-controls-real-delivery --output artifacts/ai-review-20261023/ircot-historical-replay.json',0,'artifacts/ai-review-20261023/ircot-historical-replay.json')]
 put(C/'EVIDENCE_COMMANDS.json',[dict(id=i,command=c,exit_code=x,evidence=e,scope='DEVELOPMENT_OR_READ_ONLY') for i,c,x,e in commands])
 ev={'policy_active':True,'evidence_complete':False,'quality_validated':False,'model_locked':False,'license_checked':False,'heldout_isolated':False}
 checked=assess_review_readiness(ev);put(C/'AI_REVIEW_READINESS.json',{'current_formal_scope_assessment':checked,'evidence':ev,'human_initial_reviews':0,'human_adjudications':0,'human_summary_verifications':0,'counts_are_historical_only_not_admission_conditions':True})
 gdata=[(1,'R00/R01–R16及Gminus适用域','PARTIAL','Gminus结构秒域回归通过；正式规则包、自然解释及任务类型授权仍未整体冻结。','artifacts/ai-review-20261023/gminus-policy-final/independent-replay.json'),(2,'R13/R16新AI协议与执行链','PARTIAL','真人要求REMOVED；21项复核和7运行链路已执行；一般自然语言解释/摘要域尚未验证。','artifacts/ai-review-20261023/pipeline-policy-final/independent-replay.json'),(3,'AI质量/独立性/来源及语义真值','BLOCKED','24受控规则探针只有21可评分、0错误、3拒判；一般文本可靠性NA，作者归属及许可仍未裁定，Work精确模型修订不可得。','artifacts/ai-review-20261023/quality-controls-v1/quality_report.json'),(4,'适用正式家族的统计校准','BLOCKED','仍只有一个保守模板组件，无正式抽样框；原单组件模拟不能支持超总体推断。','artifacts/p0-closure-20261023/catalog-v1/report.json'),(5,'正式任务/独立家族/真值/划分','BLOCKED','20既有开发任务，独立抽样家族数未知，正式任务0、split0；候选准备可独立推进但元数据条件尚缺。','artifacts/ai-review-20261023/candidate-preparation-audit.json'),(6,'强论文基线及方法公平准入','PARTIAL','IRCoT历史真实生成与本轮2证明回放；原生及严格正式准入未完成。','artifacts/ai-review-20261023/ircot-historical-replay.json'),(7,'访问/预算/暴露/证明/最小性/日志/指标','PARTIAL','新195专项、357全测及7+10+45最终开发运行通过；不是全部自然文本正式范围验收。','artifacts/ai-review-20261023/full-suite-policy-final/result.json'),(8,'方法/模型/prompt/种子/分母及清单冻结','PARTIAL','版本化开发policy/脚本和原始证据齐备；正式数据/模型部署pin/适用域与全manifest仍缺。','configs/final-execution-20261023/ai-review/FORMAL_RUN_MANIFEST.json'),(9,'全正式矩阵免费资源安全余量','PARTIAL','当前容器全测及小型链路实测通过，未定义完整正式矩阵；恢复包不含模型权重/runtime。','artifacts/ai-review-20261023/full-suite-policy-final/result.json'),(10,'路径/原始证据/版本/hash完整性','PASS','来源包和历史证据不覆盖；本轮完整性审计、原始日志/证书及本地bundle可追溯。','evidence/ai-review-20261023/DELIVERY_BINDING_AUDIT.json')]
 gates=[dict(id=i,condition=n,status=s,reason=r,evidence=[e]) for i,n,s,r,e in gdata]
 put(C/'FORMAL_GATES.json',{'version':'ai-review-amendment-10-gates-1','human_requirement':'REMOVED','prior_version':'configs/final-execution-20261023/gminus/FORMAL_GATES.json','mapping':[{'old_gate':1,'new_gate':1},{'old_gate':2,'new_gate':1,'note':'Gminus retains scoped PASS, no longer separate top-level gate'},{'old_gate':3,'new_gate':[2,3],'note':'replace people prerequisite with AI workflow plus quality; historical status unchanged'},*({'old_gate':i,'new_gate':i} for i in range(4,11))],'gates':gates,'formal_start_permitted':False})
 mf=load(R/'configs/final-execution-20261023/gminus/FORMAL_RUN_MANIFEST.json');mf.update(schema='ai-review-amendment-conditional-formal-plan-1',admission_guard='evidence_platform.protocol_r3.final_gate.permit_start_ai_review',review_policy_hash=digest(policy),review_evidence=ev,human_requirement='REMOVED',start_permitted=False,status='BLOCKED',reason='AI review quality, actual formal sampling frame/statistics/strong baseline/full configuration not ready; no human-count condition',new_authorization='evidence/ai-review-20261023/EXECUTION_AUTHORIZATION.md',task_ids=[],run_ids=[],generated_formal_data=False,formal_protocol_frozen=False,candidate_preparation_distinct=True)
 try:permit_start_ai_review(gates,mf,policy)
 except PermissionError as error:mf['actual_guard_result']=str(error)
 else:raise AssertionError('Formal run must remain blocked')
 put(C/'FORMAL_RUN_MANIFEST.json',mf)
 methods=load(R/'configs/final-execution-20261023/gminus/METHOD_ADMISSION_MATRIX.json')
 for m in methods:m['review_policy_change_does_not_grant_admission']=True
 put(C/'METHOD_ADMISSION_MATRIX.json',methods)
 header='本轮为前瞻性协议修订、AI复核与开发验证。非正式算法比较，未冻结整个协议。历史材料原样保留。\n\n'
 def doc(n,title,b): (D/(n+'.md')).write_text('# '+title+'\n\n'+header+b)
 doc('PROTOCOL_AMENDMENT_AI_REVIEW_20261023','撤销强制真人流程，启用透明AI证据审核',f'''## 已生效决定

**真人初审、第三真人裁决和真人摘要核验今后不属于R13/R16强制准入条件。** 用户本轮明确授权，来源原文完整副本`evidence/ai-review-20261023/EXECUTION_AUTHORIZATION.md` §0.1–0.3；不重复请求批准。实际历史人数仍0，不倒填，不将AI改称真人。撤销审核者类型要求，没有撤销歧义、来源、真值、权限、质量和统计门禁。

本轮增量协议`ai-evidence-review-1`，core.digest指纹`{digest(policy)}`；实际文件字节hash另存AI_REVIEW_POLICY_HASH.json。010/011/014/015/016原件及旧gminus报告/门禁不修改。D01原始B、其余既定A、包含最小、alias成本、事实路线与来源身份、SR主ER辅、最小实际提交、正反分开、Gminus A及N/K等保持原选择，不把本修订记成整个协议正式批准。

## 旧→新准确映射

|旧依据/位置|旧要求/作用|前瞻性替代|历史处理|
|---|---|---|---|
|approved_operations.check_reviews，independent-review-1|两位不同reviewer_id、分歧第三人|新AIReviewRegistry，审查类型/来源/span/prompt/model/output/版本/pin及程序核验|旧函数仍仅供历史版本回放，不迁移旧记录为AI已通过|
|summary_receipts，independently_adjudicated_entailment|旧独立审核记录|ai_reviewed_entailment_v1与AI registry，合法来源/逐事实审查/确定性核验|AI政策活动时遇旧审核证书明确MIGRATE，不再要求补真人；旧政策回放仍保留旧检查|
|gminus FORMAL_GATES旧3|真人0使原流程阻塞|新2检查AI链路，新3检查AI质量/来源/真值|旧BLOCKED原文保持，不追改历史PASS|
|014 P096–P101（R13）、P114–P119（R16）；016 §2.1/支持状态|歧义不能择优，来源链可追溯|全部保留；AI解释在运行前pin，未裁定保留AMBIGUOUS/UNJUDGED|这些规则本身不因换AI而放宽|
|011 P367自然文本层|“两个标注者独立提出支持、极性、时间与路线，再裁决”；另有“至少30为人工核查的真实或半真实来源改写”|其中审核者/人工核查方式由本授权的R13/R16 AI证据审核替代；真实/半真实来源要求、数量、来源许可、困难组合不删减|旧120层与原数字保留；最新全局60/20/20候选分配须检查与这些约束兼容，不把未冻结的层内算术表当实际数据|

P367的真人措辞属于本轮撤销的内容审核方式，不作为另一个隐藏真人门槛；其真实来源/难度/数量要求仍是数据设计约束。若后续发现不属于本次R13/R16审核方式的独立条款，应精确定位，不以“真人0”笼统阻塞。

## 正式执行条款

1. 每个审核记录标AI_SINGLE_REVIEW、AI_RECHECK、DETERMINISTIC_VERIFICATION或UNJUDGED。单模型重复不称独立审查，不报告不存在的人工一致性。
2. 输入保存完整原文/版本/双hash口径、精确Python字符[start,end)跨度、目标、规范事实、上下文、时态/量词/极性、候选解释、理由、模型/prompt及原始输出、异常和重试历史。审核输入拒绝方法名、成绩、gold路线、保留标签及预期胜负字段，包括嵌套字段。
3. hash仅证明内容绑定。结构化引文及受控英语由独立程序核验；不受控自然文本没有可验证支持时保持未裁定。AI判断不能自行变为独立金标准。
4. 当前Work精确部署revision、采样参数、完整隐藏提示均不可得，记录null与实际接口，不编造API或完全可复现性。自然语言正式模型锁定/质量门禁不得因此改PASS。
5. R13解释在搜索前固定，歧义不能按搜索结果选解释；R16逐原子事实核验，不因正文包含多余事实就判证明冗余，仍按方法实际premise核验最小性。
6. 默认L/D接口无语义摘要访问；S须明确配置、合法来源、K账本、预暴露审核、实际submit和独立verifier。审核器私下看到的来源不免费暴露给搜索方法；未核实摘要不进入方法输入/事实池。
7. UNJUDGED/AMBIGUOUS/UNKNOWN不自动计成功或错误，继续原NA/失败分母与污染处理；不悄悄删困难样本。正式保留前锁版本，不能据测试成绩改提示/标签。
8. 论文披露RULE_GENERATED、AI_REVIEWED、SOURCE_ATTESTED/EXTERNAL_DATASET/UNKNOWN的实际来源；没有发生不得写human annotated/two independent annotators/expert adjudication。

## 迁移与回滚

新运行清单显式绑定policy_hash、AI证书hash和新pipeline版本；旧cert不得静默升级。回放旧运行使用其旧源码/规则/证书版本，不覆盖旧raw/adjusted。回滚只改变未来配置指针，不删新/旧审计记录。当前只完成开发域启用，不批准未知模型、资源数值或整个协议冻结。
''')
 cases='|任务|审核状态|确定性/语义边界|\n|---|---|---|\n'
 for r in sorted(v['entries'],key=lambda x:x.get('task_id') or 'zz'):
  det=r.get('deterministic_check',{});note=r.get('correction') or r.get('Gminus_status') or ('有限开发核心positive_entails='+str(det['positive_entails'])+'；规则hash已附，非正式关系授权' if det else 'UNJUDGED_AUTHORSHIP；仅2项原子语境候选、作者归属未裁定')
  cases+=f"|{r.get('task_id') or 'Lennon摘要'}|{r['review_status']}|{note}|\n"
 doc('AI_REVIEW_21_CASES_RECONCILED','21项AI复核与勘误对账','''两份提供的历史AI报告/JSON原样复制到evidence并保存hash；不是新API调用，不是两名真人。逐项blind_id、item_hash、来源正文SHA、目标与原始句子均绑定。当前Work阅读全部来源后复核；程序另用scalar oracle核对结构规则，不将AI意见当真值。

'''+cases+'''

具体机器记录AI_REVIEW_21_CASES.json含原输入、前次AI条目、当前复核类型/model/prompt、来源跨度、规范事实、原规则依赖与未解事项。20项developer生成器原规则字典从已有cases()和catalog独立交叉核对并附指纹；它弥补审核包中缺少字典的开发追溯问题，**不是重新批准relXX为正式关系，也不将其重命名link**。

- dev-05原有2个合取goal，不修坏数据。
- dev-11两跳前提[0,50)、[50,100)无共同时间，positive=false，不是同一事实无缝覆盖正例。
- dev-14/15显式负事实存在可诊断；无forall/公共反驳登记，不自动赋Gminus或改旧目标量词。
- Lennon原句、空proposed_facts保留；另列候选原子事实：album_by与写作/录制/发行期间背景有来源跨度，作者本人wrote未证实，维持UNJUDGED。候选ontology和时间规范仍未正式批准，全文许可/署名未清，不能作为完整自然文本金标准。

20结构例仍同生成器一个保守组件；21项审过≠21完整自然金标准，正式任务0。当前AI复核见过历史AI判断，完整会话也含研究背景，不能声称完全盲法或独立模型重复。
''')
 doc('R13_R16_AI_PIPELINE_VALIDATION','AI审核链路：实际开发验证','''## 实现与权限

ai_review.py新增严格pin/input/source/span/prompt/target/model/history/status检查及review子门禁；claims.py的check_reviewed_interpretation在pipeline调用方法前固定解释与证书；summary_receipts.py新增AI证书路径，旧人工版本隔离；baselines.py的ReviewedSummaryPort仅供显式S层使用，先核验再暴露，所有来源过K账本。new final_gate.permit_start_ai_review拒绝质量缺口和空正式清单，不读human计数作为条件。

完整代码权限为合作式窄接口，不声称可阻止任意Python反射。参考、source_reader和审核证书不传入PublicInput/默认Port；方法只看到付费合法暴露内容。S摘要重复读取不重复消耗唯一来源K。空来源映射、未经授权或阶段二摘要请求拒绝；审核不能借预处理免费泄露全文。

## 实际运行与回放

pipeline-policy-final：7开发运行、4实际证明、7签名/账本及证明独立回放，0付费API。包含支持、显式负字面主张、极性不匹配、缺来源、K0、重复摘要、搜索前AI解释登记。显式负目标测试证明的是该负字面命题，不自动反驳未声明forall的正向区间。

证书复用本轮Work真实记录的受控探针判断；model revision未知，formal_eligible=false；语义支持由独立受控语法和scalar verifier再查。它不是任意自然英语蕴含系统。评估器没有替方法补证明或缩冗余后补分。

本轮195项R3、357项全套测试通过。新增25个测试方法涵盖缺真人迁移/质量不豁免、有效及篡改/缺字段/错源/跨度/极性/实体/冲突/未知/许可/模型pin、嵌套gold泄漏、候选与家族准入、S/L隔离、摘要空来源泄漏、阶段二污染边界、实际submit与最小proof、旧审核回放。旧统计/失败/NA/保留隔离测试随全套重跑；不是另造正式保留任务。

先红日志first-red.txt和legacy-migration-first-red.txt保留，后者发现活动AI政策仍落入旧缺人工记录分支，已改为明确MIGRATE而非补真人。当前语义未知/缺证据继续拒判，撤销的只是人类类型条件。
''')
 q=load(A/'quality-controls-v1/quality_report.json')
 doc('AI_ANNOTATION_RISK_AND_BIAS_AUDIT','AI审核质量、偏倚与披露边界','''## 本轮实际检查

28项当前Work审核探针：24受控语法项有独立形式账本+scalar oracle金标准；21项作出可比较判断，错误0/21，拒判3/24=12.5%。4项不受控探针涉及代词/作者/过去与现在/未授权传递，标AMBIGUOUS、UNJUDGED、UNSUPPORTED、UNSUPPORTED；没有独立自然语义金标准，准确率NA。输出CONFLICT频率0/28仅是单次输出状态频率，不是审查者间分歧率；不存在独立第二模型，模型间分歧/一致性NA。

这些数字仅反映可枚举的极简受控语法；同模板换名不增加独立样本量，不能宣称已证明一般NL高准确率。Work判断文件与私有控制账本分离，先写审核输出再由独立scalar规则对账；作者仍知道设计意图，完整盲化未保证。不是正式保留测试或超总体可靠性证明。

## 来源与循环自证

|材料|真实来源/作用|不可声称|
|---|---|---|
|20结构开发任务|项目生成器、冻结开发规则、独立scalar有限核验|20独立家族或真实文本金标准|
|21项原AI记录及本轮复核|AI_SINGLE_REVIEW/AI_RECHECK，来源hash/跨度可审计|独立真人、独立模型仲裁|
|24控制项|RULE_GENERATED账本、独立程序对账|一般自然英语外部金标准|
|Lennon原文|官方IRCoT提示内维基派生文本，来源commit/span已知|全文版权/作者归属已核实|
|IRCoT适配|历史Flan-base真实生成|官方原生复现或正式强准入|

审核与被评方法在接口权限上隔离不等于统计独立。当前Work部署/训练版本不公开，历史IRCoT用Google Flan-base；不能据厂商不同保证训练数据/判断偏差独立。AI自评不作真值，未知标签保留；不能以AI偏好选择路线或删掉难题。

## 拒判和论文范围

不受控自然文本即便AI说SUPPORTED，hash正确也不能通过本轮程序独立证明语义；当前receipt路径保持UNJUDGED。可准确报告受控规则域的开发结果，自然摘要为探索性未裁定，不将原计划自然层偷偷删除或正式缩域以隐藏失败。若以后正式结论只覆盖规则域，须在设计与审批状态中明确，并继续披露未验证范围。

未知许可、源作者归属、量词/时间、必要前提不完整或歧义都不能提升为完整gold。置信与一致性参数未定，不自行设通过阈值；目前formal quality NOT_YET_VALIDATED。
''')
 doc('BASELINE_ADMISSION_FOLLOWUP','基线与模型资源接续','''本轮重新只读核对StonyBrookNLP/ircot@3c1820f698eea5eeddb4fba3c56b64c961e063e4的README/LICENSE，MDR@62eb2427e36a648a927c6e39bb4c748796f7b366的README，原文副本与hash保留。IRCoT是交替检索与CoT的多跳QA方法，并非完整支持路线枚举器；适配差异仍有Flan-base/large、SQLite/ES、regex/spaCy、单例/完整few-shot、开发steps3/候选10。

历史真实生成4轮×2任务/28调用保留。最终2运行/2证明/2签名/账本本轮重新回放成功；**本轮无新模型生成/API**，不把回放称重新复现。原生完整复现NOT_RUN、开发适配已有真实证据、严格公平正式准入仍PARTIAL；审核政策变化不授予基线准入。

当前工作区曾回到6faa早期快照，已从用户保存的32,653,727字节完整ZIP和Git bundle恢复b9d33ac到独立目录。旧目录未动；包不含模型权重与CPU运行时，不伪称它们仍在当前环境。未经新资源核查不下载其他模型。MDR训练q/doc checkpoint/旧依赖/许可及公平索引仍缺，无原生运行。

新多事实回归：3工程案例×3关联方法×5K=45运行、45证明回放；每方法15次，原生导航/调度不改，身份r3-all-facts-v2。不能将规则方法或接口客户端叫作强论文对照。强论文正式准入目前0；缺口在适用域复现/固定配置/公平证据，不在真人数量。
''')
 doc('DATA_TRUTH_SPLIT_AUDIT','候选准备与正式比较分离','''本轮实际重新读取catalog和source_records，20现有development任务/10000旧开发正文，1保守模板依赖组件；独立抽样家族数未知。正式任务0、正式truth0、正式split0。Lennon是1个自然摘要提案，不增加结构任务或独立家族。

candidate_preparation.inspect_candidates已实现独立的准备元数据检查；允许准备流程先于正式比较完成，但要求实际来源/许可/依赖/真值/审查范围证据。对现有20项运行后eligible=0；它们仍是development且没有正式独立抽样框/许可凭据/一般审查范围。该结果不因human0拒绝，也不冒充不能继续准备的死锁。

下一步可以提供可审计来源/许可/事件与模板关系的候选目录，再核验依赖闭包与真值，建立家族隔离后做统计校准。不能用新family名字或随机种子给现有模板变体制造独立性；不能把formal gates未通过解释成禁止一切候选元数据准备。

候选目标仍1200、全局60/20/20、N10000、K4/8/16/32/64、确定1/随机3；N100k/1m暂缓。旧quota_plan是算术候选，不是已实现/冻结split。011 P367等真实来源/跨段与数量约束需在正式抽样框中逐项对账：例如旧自然层保留≥30的来源约束与某候选层内24的分配不能同时直接宣称达标，须在全局比例下形成兼容实际清单，不擅自删除来源要求。当前无实际正式清单，未用保留成绩选择分配。
''')
 doc('STATISTICAL_SCOPE_AND_RESOURCES','统计、成本与资源结论范围',f'''生产statistics.py、固定任务宏平均/层权重、家族整体配对、种子内平均、Holm、精确b/M、MC(b+1)/(B+1)未改。K16主、其他K次的研究者选择按本轮明确授权保留。没有正式矩阵，因此不报告显著性胜负。

单组件历史诊断仍不支持未来家族推广：percentile/basic覆盖0/200、宽0；CR1-t在G<2不适用；Hoeffding宽2、单族符号p1。未改变家族设计不重复同模拟，不通过增加B掩盖缺少独立家族。固定现有任务的描述性结果与未来家族推断分开；AI质量不确定性不能当作已经校准的标签噪声分布。

本轮全套357项，退出0，{full['seconds']:.3f}秒，峰值RSS {full['peak_rss_bytes']}字节；7链路运行约0.033秒，RSS约21.6MB。这些是当前Linux容器测量，不是用户16GB Windows笔记本或完整正式矩阵实测。没有模型权重/运行时重建或新生成，模型旧1.824GB只作历史记录。

预处理审查、真值枚举、索引与在线搜索/组装分别计成本；本轮Work对话审核的精确模型Token/推理时间不可得记NA，不编造成0算力成本。0的是付费API/云租赁/新增权重下载费用。正式源/方法/资源矩阵未建立，不能估计安全余量或擅定阈值。一次性/在线/可选部署摊销仍按原协议单列。
''')
 table='|门禁|状态|实际原因|\n|---|---|---|\n'+'\n'.join(f"|{g['id']} {g['condition']}|{g['status']}|{g['reason']}|" for g in gates)
 doc('FORMAL_GATE_REPORT','新十项门禁：不再以真人0自动阻塞',table+'''\n
真人要求REMOVED是已生效的政策；AI evidence quality仍NOT_YET_VALIDATED。两者不同。门禁1PASS、6PARTIAL、3BLOCKED；Gminus子范围仍已通过，新门禁1是更大范围，不能将排序变化误读为其回归失败。

机器表、旧→新映射、每项证据在configs同名子目录。新guard实际拒绝质量缺口/空manifest，start_permitted=false。允许合规候选准备，不允许在保留集跑正式算法矩阵。缺口是实际家族/数据/来源真值、AI语义质量/模型锁定、统计、强基线和完整配置资源，不再是缺两名真人。
''')
 doc('FINAL_DELIVERY','AI审核政策迁移与开发验收：最终交付',f'''## 一、实际完成

1. **真人初审已不属于未来准入要求**，第三真人裁决/真人摘要核验同样撤销。历史真实人数0仅作历史记录，不作为新门禁条件。旧协议、空表、审查日志和失败全部保留；未要求重批该决定。
2. 新AI协议/机器schema/证书/来源跨度/模型prompt元数据/质量子门禁已实现；默认L/D接口不读摘要，S按K、来源与审核先验证后暴露，方法实际提交后独立核验，评估器不补证明。活动AI政策遇旧人工证书要求显式迁移，而非补真人。
3. 全部21项旧AI材料与原blind_id、hash、来源、目标对账；dev-05两个goal原样、dev-11时间交集空、dev-14不自动forall；Lennon作者身份UNJUDGED，原句/空proposed_facts保留，另列原子事实候选，不冒充完整gold。
4. **195项R3、357项全套测试通过，0失败，退出0**；先红及旧审核分支迁移首红均保留。7链路新运行/4证明/7签名账本回放、10 Gminus回归/6证明、45多事实工程回归/45证明通过。最终新执行62次，不是62独立样本；中间重复试跑另存，不纳入最终样本数。
5. 28个Work审核探针中，24有独立规则账本，21可评分/0错误、3拒判（12.5%）；4自然语义探针无金标准，准确率NA。不能外推一般文本高准确率，也不称独立模型复核。Work部署revision/参数不可得如实null；脚本没有调用模型API。
6. IRCoT固定官方来源重查；2历史真实运行/2证明重新回放。原生NOT_RUN、正式强准入未完成，当前强论文正式准入0。没有用此政策变更自动给基线加准入。
7. 实际已有开发目录20任务/一个保守组件，独立抽样家族数未知；正式任务0、split0。候选准备与正式比较已分开实施元数据检查，但不能把旧开发目录改名为正式集。统计推广证据仍不够。

## 二、十项门禁与未启动原因

{table}

正式实验**NOT_RUN**；没有正式胜负/显著性结论。取消真人已经落地，现阶段未通过的是AI一般语义可靠性/可固定模型配置、来源许可与真实独立家族/真值/split、适用统计校准和强论文准入/完整资源配置；不能再用“需要两位真人”解释本轮停止。

## 三、版本与运行

独立分支work/ai-evidence-review-20261023；恢复起点b9d33acae63425c25b0da85cb4fc8258fb488d30。原本旧工作目录6faa未动，从用户保存包与Git bundle恢复历史，最终实际完整commit见交付VERSION.json/本地bundle。上游研究分支仍ba04e5cb3660da968fb8a667be2431a1ba9496d7，7草稿PR，既有最近CI39528649491为failure。本轮只读获取、不推送、不触发CI、不合PR、不操作echo-trace。

测试命令/退出码：EVIDENCE_COMMANDS.json。最终全套{full['seconds']:.3f}秒，RSS {full['peak_rss_bytes']}字节；容器资源不是用户电脑实测。付费API0、云租赁0、新大模型权重下载0；Work审核实际发生但精确token/模型推理成本NA，不能写成0计算开销。

## 四、余下最小工作

- 在实际可固定的审核部署/提示和适用范围上取得可信质量证据；当前结构程序可验收，自由文本作者/时态/量词等保持未裁定。无需重选取消真人。
- 先准备来源许可和依赖可审计的候选抽样框，满足真实来源/难度约束，再做家族隔离与完整truth。不能从20同模板变体造1200独立族。
- 完成至少一个强论文方法的适用域公平准入与正式配置；当前回放不等于原生复现。
- 基于实际家族设计验证既定统计、完整矩阵资源、安全余量及版本绑定。所有门禁真实通过后继续按已有条件授权执行N10000/K五档，不扩大规模。

## 五、交付内容

新协议修订、policy/schema、全部21项机器JSON与逐项报告、AI链路与风险审计、候选准备/基线/统计资源接续、旧新门禁映射、正式manifest、原始JSONL/证书/hash、源码差异与Git bundle。新schema检查证明格式/来源一致性；一般自然语义正确性仍未获独立证明。没有把建议写成已正式验收的结论。
''')
 (D/'FORMAL_EXPERIMENT_STATUS.json').write_text(json.dumps({'status':'NOT_RUN','formal_tasks':0,'formal_runs':0,'human_requirement':'REMOVED','reason':mf['reason']},indent=2))
 landing=R/'docs/final-execution-20261023/README.md';s=landing.read_text();pointer='\n\n2026-10-23 AI审核政策前瞻性修订：[ai-review/FINAL_DELIVERY.md](ai-review/FINAL_DELIVERY.md)。真人要求已撤销；历史gminus的相关阻塞仅属旧政策快照，其他科学门禁仍按新报告执行。\n';landing.write_text(s+pointer if pointer not in s else s)
 print('written',len(list(D.glob('*.md'))),'reports; human requirement REMOVED; formal BLOCKED')
if __name__=='__main__':main()

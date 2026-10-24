"""P0 closure report from actual evidence; no new formal experiment authority."""
from pathlib import Path
import json,hashlib,re,math,subprocess
R=Path.cwd();A=R/'artifacts/p0-closure-20261023';D=R/'docs/final-execution-20261023/p0-closure';C=R/'configs/final-execution-20261023/p0-closure'
def load(p):return json.loads(Path(p).read_text())
def put(p,x):Path(p).parent.mkdir(parents=True,exist_ok=True);Path(p).write_text(x if isinstance(x,str) else json.dumps(x,ensure_ascii=False,indent=2))
def doc(n,t,x):put(D/n,'# '+t+'\n\n状态：P0闭环开发证据；非正式比较结果。历史报告与失败不覆盖。\n\n'+x.rstrip()+'\n')
def main():
 from evidence_platform.protocol_r3.final_gate import permit_start
 full=load(A/'full-suite-temporal-final/result.json');catalog=load(A/'catalog-v1/report.json');meta=load(A/'catalog_metadata_audit.json');pilot=load(A/'ircot-controls-real-delivery/summary.json');repeat=load(A/'ircot-delivery-repeat-comparison.json');replay=load(A/'method-pilot-delivery/independent-replay.json');pub=load(A/'public-pipeline-temporal-final/independent-replay.json');human=load(A/'human-handoff-v1/manifest.json');unit=(A/'unit-temporal-final.txt').read_text();n=int(re.search(r'Ran (\d+) tests',unit).group(1))
 doc('FINAL_PROTOCOL_STATUS.md','审批、版本与剩余语义', '''本轮起点2e8c2a2600839cbe44ca5e87f873606e3c5ffd16，经实际核对工作区干净。独立分支work/p0-closure-20261023。远端只读重新读取10分支、7开草稿PR和CI配置，研究分支仍ba04e5cb3660da968fb8a667be2431a1ba9496d7；本地导入历史不是完整上游克隆。

D01原始B与其他既有A、D13和AP10-1—AP10-8原样保留。本轮没有重新审批已确认方案。1200是候选目标，60/20/20按依赖家族隔离；K16主、其余4/8/32/64次，确定性1/随机3；新家族任务加权平均配对效应为推广目标，固定测试集另述。十万/百万仍不运行。整体协议未冻结。

R12时点公共登记已接入同一真实pipeline、来源/事实/路线覆盖及独立验证，不再只是诊断函数。区间反驳仍缺明确的G−量词规则，拒绝INTERVAL_REFUTATION_POLICY_REQUIRED；正向R08完整覆盖不被改成“某时刻存在”。R13/R16准备了21项盲化实际材料，但真实人员初审/裁决/摘要核验仍0，不以角色字符串充数。

发现并修正：check_reviews之前可因缺少fixture标志便把两个字符串ID标成real_annotation_evidence=True。本轮一律不由结构校验器认证真实人员，默认False；真实人身份/独立性必须有外部负责人核验与登记。可信证书根不等于hash能证明语义正确。

METHOD解析hook属于明确版本化的输入适配，原默认序列化保留；没有把任意类型改名link、改变规则/候选提交/预算定义。正式统计实现statistics.py、016及历史批准原文未修改。''')
 doc('R12_R13_R16_VALIDATION.md','R12/R13/R16实现、标注与验收',f'''## R12：公共登记真正进入pipeline
依据014 P090—095、015 F1/F4、016 §5.8/§6及本轮时点登记授权。pipeline.execute新增public_refutations/trusted_refutation_hash；验证target hash、规则fingerprint、claim IDs、方向/时间/情境和scope，在搜索前记录public_refutations事件，将固定JSON放入PublicInput.refutations_json。方法只得到公开登记和窄Port，不得到reference、评估器truth或目标标签。此为合作式Python接口，未声称防恶意反射的进程安全隔离。

公共登记字段采用白名单，额外reference_routes等字段在搜索前拒绝，避免把私有参考内容塞进公开JSON。搜索只执行一次、共用同一K账本。阶段二共同组装器只使用C中实际可见前提，分别组装正向与已登记反向证明，再实际submit；独立verify_submission核对来源跨度/非循环推导/最小性。评价侧在方法返回后建立各登记反驳的参考族并按OR的包含关系最小规范事实集合去重；来源替换不增路线。ER仍为参考事实并集覆盖，SR仍为完整路线覆盖，不用事实数冒充路线数。多反驳来源覆盖同时采用已存在的SC_id/SC_visible定义，按同一允许目标族核对。

public-pipeline-temporal-final实际{pub['runs']}运行、{pub['proofs']}证明、{pub['registries']}固定登记、{pub['ledger']}账本和签名独立回放：CONFLICT、单反驳、无反驳、缺合取前提分别保留。public-scoring的6个集成测试核对登记公开、reference字段不可见、pin不符先拒绝、区间未定义先拒绝。旧无公共登记的negative_goals开发路径仍保留，但报告明确标LEGACY_EVALUATOR_CONFIGURATION_NOT_FORMAL，不能冒充正式公开配置。小核心参考枚举超过12事实/12记录时拒绝不完整真值，不冒充全库找齐。

代码：pipeline.py、refutation_scoring.py、provenance_metrics.py、baselines.PublicInput；测试test_p0_public_pipeline.py及原推理/时间/循环契约。新公共回放脚本p0_public_pilot.py不调用方法或组装器重造证明，只从已交付事件恢复暴露和提交，独立核验及复算。时点支持范围PASS；区间与正式全域仍BLOCKED/PARTIAL。

## R13：实际人员与流程分开
依据014 P096—101、015 P063和已批准独立双人/第三人方案。human-handoff-v1内两份不同顺序的初审包、blind ID/item hash、原文/来源、独立响应模板、身份登记与裁决表齐全；每份响应要求实际reviewer、独立性声明、时区明确时间、理由、解释、跨度和版本。初审包不含算法输出/方法名称/参考路线。负责人维护private_mapping，不交初审人员。

真实初审{human['real_first_reviews']}、真实第三人裁决{human['real_adjudications']}。环境没有实际人类标注能力/人员登记，本轮没有对外发送邀请。不同字符串/AI人格不认证真人，新增回归已修复旧flag漏洞。自由文本解释全集仍未完成，结构化状态测试不代替自然语言全流程。21项只是可直接交付的流程材料，不是完成21项标注或正式数据。

## R16：摘要链真实范围
依据014 P114—119、015 F6、016 §4/§7及摘要独立复核方向。已有SummaryRegistry绑定原文hash/跨度、规范fact key、摘要实际content hash、两份审核/第三人记录及版本，连接到实际提交前提与receipt。UNSUPPORTED/UNJUDGED/缺复核/内容或跨度变化不获可信语义凭据；原文核验读取只在评价侧，不免费送给搜索。来源冲突保留正反两份，过度概括不能靠有效hash通过。

真实一般摘要人工核验{human['real_summary_verifications']}。已有结构化逐字链、模拟独立审核链的测试通过；实际自然文本抽取—人工事实—来源链仍PARTIAL，未新造人名或语义标签。标注包附一份真实已有官方提示原文及待核候选摘要，默认UNJUDGED，出处和许可待发布审计保留。

## 区间反驳最小决策材料（没有替用户选择）
正向R08仍要求目标整段覆盖。A：明确登记“某个反例见证可作为整段全称目标的G−”，须提交目标内见证时刻/子区间、原子反驳、时间/情境/来源；需新R12见证规则和负路线真值枚举。B：仅把覆盖整个目标区间的显式反向主张计入G−，局部反例只作局部冲突诊断；更严格且会漏掉全称命题的局部逻辑反例，但不引入见证量词。两者对G−含义/分母/测试不同，不能由工程方默选。当前行为继续安全拒绝；不删除区间任务或把歧义/未知改0。

最终时点门禁另检查所有合取子目标具有相同[start,end)，不同单位时点也拒绝SAME_POINT_TARGET_REQUIRED。400方法及模型运行对应ec2774源码快照；该门禁补丁之后没有假称重跑模型，而由新时点集成回归和全套测试验证。

当前真实命令：development_checks.py unit --output artifacts/p0-closure-20261023/unit-temporal-final.txt，退出0，{n}项通过；完整测试{full['collected']}项、退出{full['exit_status']}。首次失败与修复后输出均保留；测试数不是语义全域证明。''')
 rows=load(A/'method-pilot-delivery/runs.json');table='|方法|K|phase1|SR_route_proof正向|实际正文|\n|---|---:|---|---:|---:|\n'
 for row in rows:
  if row['case']=='multi_fact':
   rr=load(A/'method-pilot-delivery'/(row['run_id']+'.json'));table+=f"|{row['method']}|{row['K']}|{rr['phase1_stop']}|{rr['metrics']['positive']['SR_route_proof']}|{rr['opened']}|\n"
 doc('MULTIFACT_FAILURE_ROOT_CAUSE.md','三种多事实失败根因与修复', '''## 根因与首次失败
原始证据：artifacts/final-execution-20261023/legacy-pilot-v1中association/recursive/spindle的multi_fact报告与jsonl。共同错误为MULTIFACT_LEGACY_PARSER_NOT_ADMITTED；发生在已付费open后、候选提交前，属于桥接序列化适用域错误，不是预算超限、实体归并、搜索推理、组装或verifier错误。三条TECH_ERROR历史保留，不因9条成功回放而移除。

## 最小修改
- methods/body_facts.py保留原“ | JSON三元组”默认解码，并允许显式fact_decoder hook。
- Association只在原种子正文中按正文顺序读取所有事实的实体；新打开的扩展正文仍不产生第二轮cue，ceil(K/2)不变。
- Recursive仍沿原队列/轮转/深度/关系过滤，只对当前正文每条三元组执行原扩展逻辑。
- Spindle仍保留双端、directional、fairness、depth、关系过滤和bridge_priority=0；每条已呈现事实依次进入原关系处理。图相遇仍不代表目标真值或停止。
- MultiFactBridge直接传已付费原JSON正文，完整事实解析且不重命名关系；一次来源记录仍一次唯一预算。忽略时间/极性作为旧式导航线索不等于在证明中忽略；证明/评分仍用完整Fact与独立规则。一般自然文本不是这个解析器的已验收域。

新适配身份必须标r3-all-facts-v2；不能把它当成历史旧二进制原封不动。旧LegacyBridge拒绝多事实的行为保留为历史兼容，正式候选采用明确版本的新桥。标准proof最小性/冗余/来源与阶段污染回归仍运行。

## 回归与独立工程案例
先写test_p0_multifact.py并保留缺类失败；第一次实现后测试错误地要求旧Association一定找回第二条，它的原排序/去重可以使预算未填满。按检索规则核对后将断言改为完整解析/不多计费/不伪造候选，没有为了强制召回改变搜索算法，原失败保留。

另外test_p0_independent_cases.py使用4组未用于原始调试的手写工程案例×3方法×K0/1/2/4，涵盖多事实合取、共享路线、alias、环、冲突及时间不相交；48个子场景全部完成、预算/签名可信、实际证明核验通过。它们不是48个独立统计家族。无效凭据、冗余证明、阶段二违规及歧义门禁使用同轮全套中的原契约，未删除困难任务。

修复后20现有开发类型×4方法×五档预算共400运行，phase1失败0；独立回放400份签名/账本、262份实际证明及指标通过。method-pilot-v1为首轮，v2及delivery补齐源码hash和最终回归绑定，均保留；重复运行不增加独立任务或家族数。此为工程回归，不能声称推广或论文胜负。

''' +table+'''\n上表仅原失败multi_fact开发案例；各档均SR=1且打开2来源。其他类型可能无参考真值/SR为NA或搜索未覆盖，完成≠满召回。完整20类型结果/失败分母在原runs和报告，不只展示好看行。修复提交号由交付VERSION.json锚定，源码差异与本地bundle同时交付。''')
 doc('BASELINE_REPRODUCTION_FINAL.md','IRCoT适配、真实运行与公平准入',f'''## 重新核查
官方IRCoT README、base配置与LICENSE在commit3c1820f698eea5eeddb4fba3c56b64c961e063e4重新只读获取，原论文为Trivedi等ACL2023 Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions，DOI10.18653/v1/2023.acl-long.557；已有论文/依赖审计保留。模型google/flan-t5-base及tokenizer revision7bcac572ce56db69c1ea7c8af255c5d7c9672fc2重新核对现存文件hash，safetensors SHA256 1dfb70afdcedceb9f9fae2f9b68e004ad934361fb35b9b2bd50b45ea90790fc8，990345061字节，Apache2模型卡仍存在。本轮无新增权重下载。

## 本轮实际改进与运行
BudgetedIRCoT明确r3机制适配版本：每轮6正文候选、原生总段落cap15已恢复；K只约束实际唯一来源打开，实际最多min(K,15)，K64不偷偷解除原生15上限。答案检测允许answer is有/无冒号；保留实际完整生成与选取句子的trace。共同Port/Gate计费，来源和proof由阶段二实际提交，再独立核验，不由评价器补全。

CPU生成context6000/output总长200；开发max_steps3（原候选10）及仅一条官方demonstration保留为未闭合差异。句子regex与官方spaCy不同，SQLite FTS5与Elasticsearch不同，现代Torch/Transformers与2023依赖不同；没有装未获批的其他模型来伪造spaCy原生条件。旧max_new_tokens128与新max_length200的变化明确记录。一般自然正文、官方完整few-shot/reader/检索服务与原生任务流程仍未端到端复现。

本轮4次开发试跑各2任务/7模型调用（含官方示例），共8任务执行/28调用；delivery是最终源码hash绑定版本，耗时{pilot['seconds']:.3f}秒、峰值RSS{pilot['peak_rss_bytes']:,}字节。v1/v2用于固定种子重复，v3补source hash，delivery补公共登记字段白名单回归后的源码绑定；逐调用prompt hash/token/输出一致：{repeat['same_prompts_tokens_and_outputs']}。四轮日志均保存，不能当8独立任务/家族。各轮2证明、签名、账本独立回放通过。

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

因此不把“真实生成成功”扩大为强论文正式准入。最接近可用的是本CPU机制适配；需完成公开固定的prompt/reader/停止/索引适配规范、原生示例对照与足量适用域开发审计后，才可将强基线门禁改PASS。费用0、无云/API。''')
 methods=load('configs/final-execution-20261023/METHOD_ADMISSION_MATRIX.json')
 for m in methods:
  if m['method'] in ['DirectRetrievalBaseline','AssociationExpansionBaseline','RecursiveAssociationSearch','SpindleSearch']:m.update(latest_adapter_version='r3-all-facts-v2',latest_source='src/evidence_platform/protocol_r3/legacy_bridge.py::MultiFactBridge',latest_evidence='artifacts/p0-closure-20261023/method-pilot-delivery',status='PASS_STRUCTURED_DEVELOPMENT_NOT_FORMAL',formal_admitted=False,domain='all actual exposed structured facts; original link/inverse_link/alias navigation filters retained, not general natural text')
  if m['method']=='IRCoT':m.update(latest_adapter='BudgetedIRCoT',status='PARTIAL_REAL_MODEL_NOT_FORMALLY_ADMITTED',latest_evidence='artifacts/p0-closure-20261023/ircot-controls-real-delivery',actual_model_revision='7bcac572ce56db69c1ea7c8af255c5d7c9672fc2',formal_admitted=False)
 put(C/'METHOD_ADMISSION_MATRIX.json',methods)
 doc('METHOD_ADMISSION_MATRIX.md','全部候选准入与适用域', '''旧Direct/Association/Recursive/Spindle的历史版本与失败保留。新增r3-all-facts-v2明确为解析适配；阶段一各方法共同Gate，阶段二共同组装器是方法管线的一部分，最终actual submit可追溯。既有五基础开发方法仍是结构化L客户端，不伪装强论文基线。IRCoT真实CPU机制适配仍不等于原生复现。MDR/EfficientRAG/HippoRAG2/Baleen/BFR/EPGM保留实际源码/许可/模型阻塞，不假称已运行。

本轮400方法开发运行0技术失败，262实际证明回放通过；自然文本、不同权限S/D及正式适用域尚未全验收，所有候选formal_admitted仍False。三关联方法对typed关系的原生导航限制明确分层报告，不修改为link来提高覆盖。没有删multi_fact或小K任务，旧3失败仍在历史分母中。

同名JSON保留各候选旧身份、源commit/hash并补最新适配、日志路径、范围与状态；正式准入0。未来主比较须统一任务分母和信息权限；受限原生系统独立报告，不和一般方法混成一个无说明总分。''')
 caltable='|效应|方法|可用外层数|覆盖率|平均宽度|\n|---:|---|---:|---:|---:|\n'
 for scene in catalog['calibration']:
  for name,v in scene['intervals'].items():caltable+=f"|{scene['effect']}|{name}|{v['applicable_reps']}|{v['coverage']}|{v['mean_width']}|\n"
 doc('DATA_TRUTH_SPLIT_AUDIT.md','实际目录、真值与隔离审计',f'''本轮建立的是现存实际开发库的可审计目录，不新生成正式任务。已有数据库{meta['actual_existing_development_corpus_records']}条正文，hash/来源/原文/目标/规则/规范事实/core/source event/source group/模板/依赖/真值均写入catalog-v1/catalog.json。实际开发任务{catalog['actual_development_tasks']}，正式任务0；这些数据早已用于开发，不转成保留测试。

20任务均来自同一个cases()开发生成器。保守用同一个template hash合并为1个已记录依赖组件，避免将namespace变化、长链、duplicate等变体算作独立抽样家族。这不是证明所有未来同模板样本必然统计相关；而是当前没有独立模板/数据来源抽样框，不能从这些工程变体推出新家族总体结论。真实独立抽样家族数未知，不冒充1个已随机抽样家族或20个独立家族。

20任务的有限核心真值均经独立scalar穷举；分别保存最小规范事实路线与记录级最小支持。逐任务检查其它库记录是否与核心共享实体，当前反例0；规则不创造新实体，从而现有合成分区完整性有可核查证书。该证书只适用于已检查库/规则/目标，不把“搜索没找到”当完整负例，不扩展到真实自然语言。

所有20任务仍为development，1个组件不可能按家族分成60/20/20，实际没有validation/heldout，也没有720/240/240正式清单。1200/60/20/20目标保留，不拆家族/删难题/制造变体充数。正式自然数据许可、独立人物审核、sampling frame与依赖证据仍缺。标注包中的官方提示原文许可与派生标注发布须核查，已有数据集license不自动认证所有派生内容。

机器文件：catalog.json、dependencies.json、report.json、catalog_metadata_audit.json。未知跨家族依赖不默认为空；这里只声明同生成器保守组件，未来需真实独立数据/事件来源与模板关系证据。新正式任务目录门禁仍BLOCKED。''')
 doc('STATISTICAL_CALIBRATION_FINAL.md','按实际开发依赖设计的统计诊断', '''原9情景/400组等历史输出未覆盖；本轮不重跑完全相同模拟。先读实际catalog并固定calibration-design.json：1个保守组件、20任务、1层、固定层权重1，未来家族期望与固定测试集描述区分。随后独立种子2026102319、每效应200外层、B999、效应0/.15，U~Uniform[-.35,.35]、ε~Uniform[-.1,.1]，ICC约.9245。这个DGP是公开假设诊断，不从保留成绩拟合，不声称是真实数据效应。

''' +caltable+'''
单家族重采样重复抽同一组件，百分位与basic区间宽0，对假设总体均值覆盖0/200，Wilson95%约[0,0.01885]；这是失效证据，不能靠B增至10000修复。CR1-t因G<2不适用，记NA而非0。Hoeffding独立家族候选返回[-1,1]宽2，覆盖1但没有区分效应的功效；仅一个家族的双侧符号检验p=1，拒绝率0。缺失/不完整truth、跨家族依赖的历史压力结果继续保留，不借完整场景掩盖；当前catalog20核心truth完整，不凭空估计实际MNAR率。

当前正式sampling frame仍不存在，不能把本开发诊断叫“正式设计校准通过”。没有已冻结且获支持的通过阈值/独立家族数，也没有主方法/对照声明族最终冻结；正式统计门禁BLOCKED。固定任务描述、完整真值可计算的ER/SR及识别界可作为开发报告，不做正式显著性或强推广。生产statistics.py、固定任务权重、Holm、精确b/M、MC(b+1)/(B+1)、原10000/100000候选均未改。''')
 gates=[
 (1,'R00及全部适用规则闭合','PARTIAL','R12时点执行/计分已接通；区间G−量词仍未授权，真实自然解析未验收',['artifacts/p0-closure-20261023/public-pipeline-temporal-final/independent-replay.json']),
 (2,'R12/R13/R16及真实标注','PARTIAL','真实初审/裁决/摘要核验均0；标注材料已齐',['artifacts/p0-closure-20261023/human-handoff-v1/manifest.json','artifacts/p0-closure-20261023/unit-temporal-final.txt']),
 (3,'适用统计校准/主要声明','BLOCKED','单组件不足推广；正式抽样框和主比较未冻结',['artifacts/p0-closure-20261023/catalog-v1/calibration-design.json','artifacts/p0-closure-20261023/catalog-v1/report.json']),
 (4,'正式任务/家族/真值/split','BLOCKED','实际20开发任务/1保守组件，正式0，三份家族划分不可能',['artifacts/p0-closure-20261023/catalog-v1/catalog.json','artifacts/p0-closure-20261023/catalog-v1/dependencies.json']),
 (5,'方法接入及强基线正式准入','PARTIAL','多事实技术失败已修；IRCoT原生/适配正式范围未验收，强正式准入0',['artifacts/p0-closure-20261023/method-pilot-delivery/independent-replay.json','artifacts/p0-closure-20261023/ircot-controls-real-delivery/independent-replay.json']),
 (6,'权限/预算/证明/日志全链','PARTIAL','400开发+4公共登记回放通过，非自然语言/全权限正式全域验收',['artifacts/p0-closure-20261023/method-pilot-delivery/independent-replay.json','artifacts/p0-closure-20261023/public-pipeline-temporal-final/independent-replay.json']),
 (7,'全部配置/种子/资源/清单固定','PARTIAL','模型及适配已绑定，正式方法/数据/声明族未冻结',['configs/final-execution-20261023/p0-closure/METHOD_ADMISSION_MATRIX.json','artifacts/p0-closure-20261023/ircot-delivery-repeat-comparison.json']),
 (8,'保留隔离/失败分母/重跑','PARTIAL','原失败保留，正式heldout不存在，不能用全开发目录冒充',['artifacts/p0-closure-20261023/catalog-v1/report.json','artifacts/final-execution-20261023/legacy-pilot-v1/runs.json']),
 (9,'完整正式矩阵资源安全','PARTIAL','当前CPU运行资源通过，整个正式矩阵没有定义和实测，不把局部RSS当总成本',['artifacts/p0-closure-20261023/ircot-controls-real-delivery/summary.json']),
 (10,'数据/配置/日志/版本路径可用','PASS','路径与hash审计、原失败与本地bundle交付；不是其它门禁的替代',['evidence/p0-closure-20261023/DELIVERY_BINDING_AUDIT.json'])]
 machine=[dict(id=i,condition=c,status=s,reason=r,evidence=e,command='see EVIDENCE_COMMANDS.json',exit_code=0 if i in [1,2,5,6,7,10] else None) for i,c,s,r,e in gates];put(C/'FORMAL_GATES.json',machine)
 try:permit_start(machine);allowed=True;reason='ALL_PASS'
 except PermissionError as err:allowed=False;reason=str(err)
 prev=load('configs/final-execution-20261023/FORMAL_RUN_MANIFEST.json');manifest={**prev,'schema':'p0-closure-conditional-formal-plan-1','start_permitted':allowed,'reason':reason,'actual_formal_tasks':0,'documented_existing_development_tasks':20,'documented_development_components':1,'independent_formal_families':None,'status':'BLOCKED','new_authorization':'evidence/p0-closure-20261023/EXECUTION_AUTHORIZATION.md','task_ids':[],'method_configs':[],'run_ids':[]};put(C/'FORMAL_RUN_MANIFEST.json',manifest)
 table='|#|条件|状态|实际证据|阻塞原因|\n|---:|---|---|---|---|\n'+''.join(f"|{i}|{c}|{s}|{'；'.join(e)}|{r}|\n" for i,c,s,r,e in gates)
 doc('FORMAL_GATE_REPORT.md','十项门禁与条件启动',table+'\n实际调用permit_start拒绝：'+reason+'。没有新增NA豁免、缩小目标或修改门禁。AP10-8保留条件授权，当前不生成正式数据、不启动第一阶段，十万/百万不运行。PASS仅产物完整性项，不把文档存在当科学验收。命令/退出码与执行证据见EVIDENCE_COMMANDS.json和DELIVERY_BINDING_AUDIT.json。\n')
 doc('FORMAL_EXPERIMENT_REPORT.md','正式实验NOT_RUN说明','正式任务0、正式运行0、正式p值0。此文件只是状态说明，不是正式结果报告。必要门禁未全部PASS，因此不生成N=10000正式语料或保留测试，不进行正式方法胜负声明。现有10000条开发库不是本轮新生成正式数据。')
 doc('FINAL_DELIVERY.md','剩余P0闭环交付与十二项回答',f'''## 本轮实做结果
1. R12公共反驳登记已接真实pipeline、组装/submit/verifier/ER/SR/SC；4条运行6证明独立回放。支持显式同一时点原子反驳；区间未定义安全拒绝，互斥选项已给，无擅自选择。
2. R13真实初审0、第三人裁决0；21项独立盲化交付材料已准备，人员登记/时间/理由/哈希/裁决模板齐全，未发送他人消息。
3. R16真实自然摘要人工核验0；已有逐字与可信审核记录绑定链通过开发测试；语义本身/真实人员不由hash或ID字符串认证。
4. 三方法多事实根因是桥接只允许一事实。新增解码hook+MultiFactBridge后400运行均完成、262证明独立回放；原3失败全部保留。另48工程子场景通过，不冒充统计独立家族。
5. IRCoT原生复现NOT_RUN；CPU适配实际4轮×2任务、28模型调用；batch6/cap15/context6000/output200/可选冒号已对齐，steps3/单demonstration/regex/SQLite/现代依赖差异明确。各轮独立回放，固定提示/token/输出重复一致，严格公平正式准入仍未完成。
6. 第二强基线正式准入0。MDR官方固定README/许可重查，但训练checkpoint/旧CUDA/许可及未授权其它大模型仍限制；没有下载RoBERTa替代假称MDR成功。
7. 建立真实现有开发目录：10000正文、20任务、1保守模板依赖组件；实际独立抽样家族数未知，20完整有限核心truth；均为development。正式任务/真值/split0，不造1200独立家族。
8. 按该依赖设计重新固定并运行统计诊断：单组件percentile/basic覆盖0/200、CR1-t NA、Hoeffding宽2，不能通过推广校准；不改既定估计目标、权重或统计规则。
9. 十项门禁仅产物路径/证据完整性PASS，其余PARTIAL/BLOCKED；逐项文件、命令和原因已列。
10. 正式实验未启动，无正式N/K运行指纹；已批准N10000/K4/8/16/32/64、1200候选、60/20/20、确定1/随机3全部保留。
11. 本轮独立分支work/p0-closure-20261023。专项{n}通过；全套{full['collected']}通过、0失败、退出0，{full['seconds']:.3f}秒，RSS{full['peak_rss_bytes']:,}字节。完整提交号在交付VERSION.json与本地bundle，起点2e8c2a2600839cbe44ca5e87f873606e3c5ffd16。首次红灯和修复后日志均保留。方法/模型实际执行源码快照ec2774与最终同一时点拒绝补丁明确分开，见EXECUTED_MODEL_AND_METHOD_SOURCE_EC2774.json。
12. 本轮模型权重复用已校验本地Flan-base，没有新模型或外部数据下载；只读取公开代码/许可。费用0，不推送GitHub，不触发CI，不租服务器、不调用付费API、不更改可见性或操作echo-trace。

## 最小解除工作（不重问已有A/B/AP10）
- 研究者明确区间G−选择，并安排两位实际不同初审人员和必要第三人；标注包可直接交付，不能让我编身份替代。
- 数据侧建立来自可审计独立事件/来源的候选抽样框和家族元数据；不把当前20模板变体变成独立样本。完整truth/许可/依赖与目标split必须先审计。
- 工程侧在正式范围内完成IRCoT公共prompt/reader/检索/停止等明确适配与原生示例对照，冻结强对照与新方法、主要声明；当前真实开发运行不是正式准入。
- 根据真实家族分布固定适用校准标准并验证；所有正式配置/资源/隔离门禁通过后自动执行AP10-8，无须重批已经批准的选项。

可复跑命令：
```bash
python scripts/development_checks.py unit --output artifacts/UNIQUE/unit.txt
FOLLOWUP_OUTPUT_DIR=artifacts/UNIQUE/methods PYTHONPATH=src python scripts/p0_multifact_pilot.py
PYTHONPATH=src python scripts/p0_replay.py --directory artifacts/UNIQUE/methods --output artifacts/UNIQUE/methods/replay.json
PYTHONPATH=src python scripts/p0_public_pilot.py artifacts/UNIQUE/public
python scripts/p0_closure_catalog.py artifacts/UNIQUE/catalog
python scripts/p0_annotation_package.py artifacts/UNIQUE/handoff
python scripts/p0_ircot_pilot.py artifacts/UNIQUE/ircot
python scripts/followup_full_tests.py artifacts/UNIQUE/full-suite
```
每次输出必须是新目录。当前catalog/annotation脚本有明确现有开发输入路径，迁移后按README/数据指纹恢复；不读取正式保留结果。
''')
 commands=[{'command':'python scripts/development_checks.py unit --output artifacts/p0-closure-20261023/unit-temporal-final.txt','exit_code':0,'tests':n,'evidence':'artifacts/p0-closure-20261023/unit-temporal-final.txt'},{'command':'python scripts/followup_full_tests.py artifacts/p0-closure-20261023/full-suite-temporal-final','exit_code':full['exit_status'],'tests':full['collected'],'seconds':full['seconds'],'evidence':'artifacts/p0-closure-20261023/full-suite-temporal-final/result.json'},{'command':'FOLLOWUP_OUTPUT_DIR=artifacts/p0-closure-20261023/method-pilot-delivery PYTHONPATH=src python scripts/p0_multifact_pilot.py','exit_code':0,'runs':400,'evidence':'artifacts/p0-closure-20261023/method-pilot-delivery/summary.json'},{'command':'python scripts/p0_replay.py --directory artifacts/p0-closure-20261023/method-pilot-delivery --output artifacts/p0-closure-20261023/method-pilot-delivery/independent-replay.json','exit_code':0,'evidence':'artifacts/p0-closure-20261023/method-pilot-delivery/independent-replay.json'},{'command':'python scripts/p0_public_pilot.py artifacts/p0-closure-20261023/public-pipeline-temporal-final','exit_code':0,'evidence':'artifacts/p0-closure-20261023/public-pipeline-temporal-final/independent-replay.json'},{'command':'python scripts/p0_ircot_pilot.py artifacts/p0-closure-20261023/ircot-controls-real-delivery','exit_code':0,'evidence':'artifacts/p0-closure-20261023/ircot-controls-real-delivery/summary.json'}];put(C/'EVIDENCE_COMMANDS.json',commands)
 print('P0 reports',len(list(D.glob('*.md'))),'formal_start',allowed,'unit',n,'suite',full['collected'])
if __name__=='__main__':main()

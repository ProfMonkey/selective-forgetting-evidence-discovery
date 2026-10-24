from pathlib import Path
import json,csv,shutil,subprocess,hashlib
R=Path(__file__).resolve().parents[1];A=R/'artifacts/restored-execution-20261024';D=R/'docs/restored-execution-20261024';D.mkdir(exist_ok=True);E=R/'evidence/restored-execution-20261024';S=R/'docs/recovery-current-20261024'
def j(p):return json.loads(p.read_text())
def w(n,t):(D/n).write_text(t,encoding='utf8')
status=j(A/'paid-development/STATUS.json');rows=j(A/'paid-development/RESULTS.json');nat=j(A/'natural-source/AUDIT.json');cal=j(A/'calibration/RESULT.json');ai=j(A/'candidate-ai-review/STATUS.json');model=j(R.parent/'restored-flan-t5-base-7bcac572/DOWNLOAD_MANIFEST.json');source=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();fail=sum(x['phase1_stop']!='COMPLETED' or x['phase2_stop']!='COMPLETED' for x in rows);calls=status['model_calls']+ai['actual_model_calls']
with (D/'per_task_results.csv').open('w') as f:q=csv.DictWriter(f,fieldnames=list(rows[0]));q.writeheader();q.writerows(rows)
for n in ['PROTOCOL_CODE_TEST_TRACEABILITY.csv','ALL_METHODS_INVENTORY_AND_FAIRNESS.csv']:
 rs=list(csv.DictReader((S/n).open()));fields=list(rs[0])+['restored_execution_current_evidence','restored_execution_scope']
 for x in rs:
  x['restored_execution_current_evidence']='Historical matrix preserved; current targeted checks6 IRCoT/delivery+4 statistics; actual new80 development results separately indexed'
  x['restored_execution_scope']='No blanket recertification; original status describes its historical source commit'
  if 'ircot' in x.get('method','').lower():x['restored_execution_current_evidence']='Pinned FLAN-T5-base physically downloaded and20 actual budgeted dev units; NOT original full native reproduction'
 with (D/n).open('w') as f:q=csv.DictWriter(f,fieldnames=fields);q.writeheader();q.writerows(rs)
w('FINAL_ROOT_CAUSE_AND_FIX_REPORT.md','''# 恢复与根因边界

本次续接时实际磁盘为c5d4449分支快照，未发现此前对话提到的remaining-gates分支/目录/模型。不能从对话数字编造原始日志，具体环境差异原因未查明。第一次编译命令因文件缺失退出1，未把它写成测试通过。

从已保存交付包恢复f4b1029935d1a6ef59bb6e619ef82a1c8e80b537，ZIP SHA256=1ee6e121a9d46e9f8f0deb77d091654744388f132192ddcbafd43c77790b35d5，CRC检查通过。独立目录恢复Git bundle与固定输入；原目录不改、旧实验不覆盖。新增运行均为restored-dev-*，是实际新开发运行，不是找回旧结果。

此前84单元/81调用/406测试/720搜索/3000模拟的对话摘要不能作为本次可复核证据；除非对应原件恢复，均不纳入本次统计。本次新记录与这些数字严格分离。已先保存source checkpoint，最终再次保存完整证据，避免仅留瞬时工作区。

旧日志耐久性修复按原提交及原故障证据承接；未重复开发src，不伪造历史删尾者调用栈。''')
w('LOGGING_FAILURE_INJECTION_REPORT.md','''# 日志验收范围

原故障注入矩阵、128子进程活动及401全量测试来自恢复的历史交付，仅作对应旧版本证据，不称本轮重新跑过。src未改。

本轮实际定向6项IRCoT/交付检查与4项统计检查均通过，原stdout保存evidence。每个新开发单元执行commit_delivery后独立replay：来源正文跨度、C⊆O、K、签名、actual proof submission、收据和指标重算。实际逐单元状态见CSV，不用程序返回就宣称找全。''')
w('FLAN_T5_BASE_IRCOT_REPRODUCTION_REPORT.md',f'''# 本次可验证的FLAN-T5/IRCoT执行

模型google/flan-t5-base@7bcac572ce56db69c1ea7c8af255c5d7c9672fc2，8文件全部官方Git blob/LFS核验，权重990345061字节，SHA256=1dfb70afdcedceb9f9fae2f9b68e004ad934361fb35b9b2bd50b45ea90790fc8；Apache2。torch2.5.1+cpu、transformers4.46.3、safetensors0.4.5、sentencepiece0.2.0，隔离环境。权重在仓库外，不进入Git。

本次{status['recorded']}单元，其中20个真实模型适配，60个递归/纺锤体/rank_best；4个固定开发任务×K4/8/16/32/64，seed0。实际{status['model_calls']}模型调用，输入{status['input_tokens']}、输出{status['output_tokens']}Token，{status['total_seconds']:.6f}秒，进程峰值{status['peak_rss_bytes']}字节，异常阶段{fail}。资源非冷缓存隔离速度排名。

预算适配差异：SQLite FTS、公开结构化目标/实际付费JSON正文、regex首句、原官方one-demo、每步6段、最多3步、15段原生cap、context6000、输出200、温度0。3步是开发上限，不是官方默认十步。Tokenizer>512警告原样保留，没有静默截断；运行成功不证明原模型/提示配置等价。

正例单元SR数值以CSV为准；即使为0，也不能称原论文系统被击败。原IRCoT是QA，原生输出不是最小路线集合。本适配使用共同方法侧组装/提交接口，仅基于已付费候选，独立评估器不补证/删冗余奖励。

此前对话提到官方核心组件13调用及十步4单元记录未在当前环境恢复，不作为本次复现成功证据。当前可核验范围就是上述预算开发适配；未原生完整复现官方CLI/ES/语料/few-shot系统。''')
w('STRONG_BASELINE_REPRODUCTION_REPORT.md','''# 外部基线事实与准入

新核对ACL原文页面：https://aclanthology.org/2023.acl-long.557/ ，Trivedi、Balasubramanian、Khot、Sabharwal，ACL2023。IRCoT交替使用CoT句与检索，论文QA/检索指标不是本研究SR_route；其Flan-T5-large实验不能冒充本次base配置。官方仓库https://github.com/StonyBrookNLP/ircot；本项目历史核查pin3c1820f698eea5eeddb4fba3c56b64c961e063e4。

本次base预算适配实际端到端执行，真实生成/检索/停止/候选/方法侧证明/独立回放，不是接口桩。但它不构成原生完整系统或充分竞争力准入。

MDR及EfficientRAG保留历史真实依赖/权重失败记录，不把类导入当前向复现。Efficient官方https://github.com/NIL-zhuang/EfficientRAG-official ，历史pin47c38cf88a35a18aa3f1864836acd5cffb314992，训练Labeler/Filter/索引尚未实际具备。本轮未下载未获授权的大模型或付费服务。此前对话中的入口v6成功记录未恢复，因此不作当前验收证据。

BFR FCA作者核属于付费池选择适配及2026预印本；Yen是已见图组装参考，均不称现代强论文完整系统。原文/许可/实现差异历史表整体保留，新增状态单独附列。官方raw README本次网页抓取失败也保留为未取得，不填成功。

强系统正式公平准入仍未完成；本次已从无法加载模型推进到真实预算适配，而不是宣称所有候选已合格。''')
w('NATURAL_LANGUAGE_EVIDENCE_AND_TRUTH_AUDIT.md',f'''# 实际来源与审核

HotpotQA官方页面https://hotpotqa.github.io/ 明示CC-BY-SA4.0。本次从hotpotqa/hotpot_qa固定revision实际下载distractor validation parquet，官方LFS核验，27452575字节、SHA256=c20b638ca82b21d04fe12e14ff417ad05153d4d215a65de54497fca4e972f7c6；revision与元数据在SOURCE_MANIFEST。

实际{nat['questions']}题、{nat['references']}参考引用、{nat['valid_spans']}可定位跨度、{len(nat['invalid'])}无效引用。qid5ae61bfd5542992663a4f261的Jimmy Butler (basketball)第902句越界；保留原文和invalid项，不猜正确位置。每条有效引用记录码点与UTF8双坐标。支持标题共享分量{nat['support_title_components']}，不是独立事件证明，不把题号直接当家族。

{ai['actual_model_calls']}次实际单模型候选审核，原文/来源/跨度/问题/模型/版本/原始prompt/output/Token/政策哈希均留存；全部UNJUDGED，正式准入0。不冒充独立模型或真人金标；不要求真人审核。作者QA支持句不等于冻结D01下所有最小规范事实路线的穷尽真值，typed目标解释未认证，自然SR的完整参考分母仍未建立。来源审计完成不等于自然语义门禁通过。''')
w('BENCHMARK_FAMILY_AND_TRUTH_AUDIT.md','''# 家族与受控范围

恢复旧400去同构核心/1200任务及冻结split，逐开发数据库哈希与原MANIFEST对账；没有重新划分或把开发改名保留。原36000清单实际CSV读取为35055 EXECUTED、795图域不兼容、150未知时间；只读恢复，没有重跑。历史41638份重放是历史报告证据，本轮未重复全部重放。

原48主K16任务差值0不改；170辅助结果不替换主层。新增只读元数据审计180个非保留主层任务，对应目标context实际正文9—13条。它支持K16主层易饱和的解释，但不等于重新执行720搜索，也不证明全局算法等价。

去同构不等于自然IID。原controlled真值不与自然QA标注混成同一完整层。任何新困难任务/方法必须在新开发端预先定义并保留新验证，不依据已看保留结果挑子集或参数。本次没有新增正式确认数据。''')
ct='\n'.join(f"- G/层={c['families_per_stratum']},B={c['B']}: {c['covered']}/{c['trials']}={c['coverage']:.3%}; Wilson Monte Carlo范围{c['Wilson95_MC']}" for c in cal['cells'])
w('STATISTICAL_PREREGISTRATION_AND_CALIBRATION.md','''# 统计与新校准

D16既有家族捆绑、任务内种子平均、方法/K/运行配对、冻结任务分层权重、Holm比较族不变。精确双侧p=全部允许家族交换中极端组合数/全部组合数；Monte Carlo p=(b+1)/(B+1)。实际4项统计测试通过，不等于覆盖率已校准。

本次新模拟先写FROZEN_PLAN，不读保留分数：4层，每家族3任务，Gaussian家族sd.18/任务sd.02，截断[-1,1]，真效应0，固定层权重、Type7分位数，seed2026102425；每格1000次，共3000次。

'''+ct+'''

这是明确DGP的实现诊断，不是实际图家族IID/交换性证明。没有预先批准通过阈值，不作automatic_PASS。Monte Carlo不确定性不能冒充方法效应CI；未出新总体显著性/Holm结论。固定已观测任务宏平均本身可精确计算，不需要IID；需要条件的是总体外推/p/CI。该缺口不撤销已有受限结构化运行，也不因自然语言未准入而阻止已合格结构单元。''')
w('METHOD_ABLATION_AND_SELECTION_REPORT.md','''# 方法选择边界

冻结方法与所有历史消融保留；本次没有根据保留集改桥接、停止规则或任务阈值。4开发任务上的真实模型适配只检验权限/接口/资源，不能作为充分消融或最强基线胜负证据。三步/JSON/模型大小/检索器和组装边界必须披露。原主效果0不变；没有新方法已表现确认性优势，因此不编造新确认胜负。''')
w('FORMAL_GATE_MATRIX.md',f'''# 可复核门禁

|门禁|状态|证据|
|---|---|---|
|源交付恢复|通过|226944013字节ZIP、SHA256/CRC及f4b1029 bundle|
|授权模型|通过|8文件官方哈希、实际CPU生成|
|开发适配|实际执行|{status['recorded']}单元，{status['model_calls']}模型调用，失败阶段{fail}；独立回放|
|开发测试|通过限定范围|6接口/交付+4统计，不称全协议验收|
|自然来源|部分完成|7405题18005引用，1invalid保留|
|自然完整路线金标|未建立|4候选AI仍UNJUDGED，不是独立金标|
|强论文原生全系统|未完成|本次是公开披露的预算适配|
|总体统计推断|未认证|3000新模拟不证明实际图抽样条件|
|旧结构化矩阵|已恢复描述范围|36000记录不改、不重跑|
|新的完整确认性矩阵|NOT_RUN|无具备全范围准入且有待确认改进的新方法；不重命名旧结果|
|整个任务|未完成|不把开发证据、模型下载或文档完整冒充全部科研门禁闭合|

原定义、预算、D01—D17/AP与真人取消选择均未擅自修改。未推送/合并/CI/付费/扩规模。''')
manifest={'branch':'work/restored-execution-20261024','base':'f4b1029935d1a6ef59bb6e619ef82a1c8e80b537','source_commit':source,'scope':'DEVELOPMENT_AFTER_RESTORE_NOT_NEW_CONFIRMATION','model_download':model,'development':status,'candidate_ai_review':ai,'total_current_model_calls':calls,'new_calibration_trials':3000,'tests':{'interfaces_delivery':6,'statistics':4,'formal_acceptance':False},'unrestored_prior_counts_not_combined':True,'no_src_changes':True,'no_CI_no_push':True,'commands':['restored-ircot-env/bin/python scripts/resumed_development.py','restored-ircot-env/bin/python scripts/resumed_natural_source.py','restored-ircot-env/bin/python scripts/resumed_natural_review.py','restored-ircot-env/bin/python scripts/resumed_calibration.py','python scripts/resumed_context_audit.py'],'independent_replay_function':'scripts/current_matrix.py::replay','prerequisites':'restore bundle+fixed benchmark into fresh folder; model pinned download outside repo; exact ENVIRONMENT_LOCK; scripts output exist_ok=False to preserve history'};(D/'run_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
w('FINAL_DELIVERY.md',f'''# 恢复后实际执行交付（2026-10-24）

已完成可复核恢复和新的开发验证，但没有宣布整个科研任务完成。

- 恢复正式仓库历史f4b1029935d1a6ef59bb6e619ef82a1c8e80b537，新分支work/restored-execution-20261024；模型运行源提交af0c17bddaefd3abce58ebfbfc0aee9dfea2b914。最终交付提交见VERSION.json，不覆盖旧工作区。
- 真实授权FLAN-T5-base：8文件官方哈希校验。新增{status['recorded']}开发单元，{status['model_calls']}搜索模型调用；另{ai['actual_model_calls']}候选AI审核，总{calls}调用。没有把调用数当独立任务数。
- 10项定向检查通过；{fail}异常阶段原样保留。逐任务CSV、实际生成、账本、签名、收据、方法实际提交证明、独立重算均交付。没有再跑旧36000矩阵。
- 自然来源实际7405题、18005引用、1越界保留；4模型审核UNJUDGED。3000新模拟结果在统计报告；未伪造自然完整金标或正式显著性。
- 新元数据诊断180非保留主层任务，目标context仅9—13条正文；旧主K16两方法100%、差值0保持，不改用辅助层制造主优势。

## 证据恢复说明

上一段所报84/81/406/720等记录当前未恢复，不能当作本次原始证据。上述数字均取自本次新目录和新run_id；两批不混算、不补写日志。具体工作区差异原因尚未查明。已经先保存代码检查点，再保存本交付全部实际原件；原恢复ZIP与旧版本不改。

## 尚未完成

原生现代论文完整系统与任务匹配准入、自然D01完整路线真值/合格语义审核、总体统计解释条件，以及可确认的新方法优势仍不具备。本次三步base/结构化JSON适配不等于IRCoT原论文复现，不能凭其分数宣称战胜原方法。固定结构化描述结果仍可诚实报告；整体确认NOT_RUN不冒充成功。

## 复核

先核SHA256SUMS与Git bundle → VERSION/manifest → 逐任务CSV/独立replay → raw生成与付费源 → invalid自然跨度 → 候选审核UNJUDGED → 模拟冻结计划/3000区间。旧历史日志、失败、NA、审批状态均保留。

复现脚本输出目录拒绝覆盖；请在干净恢复副本运行，固定数据库按manifest恢复，模型按revision下载。所有脚本/配置/原始证据在包内，权重不进Git。当前没有可诚实宣称的CCF录用保证、自然泛化或强系统胜出结论。
''')
print('reports generated',status['recorded'],calls)

"""Build reviewable candidate documents from audited sources and DEV evidence."""
from pathlib import Path
import json,hashlib,re,sys,platform,sqlite3
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'docs/formal-preparation';CFG=ROOT/'configs/formal-preparation'
DOC.mkdir(parents=True,exist_ok=True);CFG.mkdir(parents=True,exist_ok=True)
def write(name,text): (DOC/name).write_text(text.strip()+'\n')
def config(name,value): (CFG/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
summary=json.loads((ROOT/'artifacts/preparation-dev/pilot-final/summary.json').read_text())
source=json.loads((ROOT/'evidence/LITERATURE_SOURCES.json').read_text())['sources']
impl_hash=hashlib.sha256(''.join(str(p.relative_to(ROOT))+H(p) for p in sorted((ROOT/'src/evidence_platform/protocol_r3').glob('*.py'))).encode()).hexdigest()
status={'schema_version':'formal-preparation-candidate-1','rules_accepted':False,'parameters_approved':False,'data_authorized':False,'methods_admitted':False,'protocol_frozen':False,'experiment_authorized':False,'development_only':True}
config('FORMAL_READINESS.json',status)
layer_counts={'structured_main':[160,160,320],'stress':[64,64,128],'structural_ood':[0,16,48],'natural_semireal':[30,30,60],'public_multihop':[30,30,60]}
split={'version':'split-candidate-1','status':'PENDING_APPROVAL_NOT_GENERATED','source':'011 P276/P341/P344/P366-P368 in local paragraph extraction; 016-r3 AP10/§11.1','N_per_corpus':10000,'K':[4,8,16,32,64],'candidate_total_tasks':1200,'layer_task_quotas_development_validation_heldout':layer_counts,'split_totals':[284,300,616],'corpus_generation_seeds_candidate':[2026102201,2026102202,2026102203,2026102204,2026102205],'split_seed_candidate':20261023,'algorithm_seeds_candidate':[13,17,29],'bootstrap_seed_candidate':20261022,'namespace_separation':True,'family_definition':'dependency components of shared source events/core variants; not algorithm/K/seed IDs','stratum':'corpus_block_id x family_design_class','allocator':'split_exact_task_quotas per predeclared allocation stratum; global dependency and corpus checks after allocation','allocation_infeasible':'BLOCK; never split families or select by outcome','family_size_variation':'quotas are task targets, not family quotas; exact feasibility awaits actual metadata catalog','public_dataset_candidates':['HotpotQA','MuSiQue'],'dataset_revisions':None,'licenses':None,'task_ids':[],'generator_version':None,'corpus_id_list':[],'truth_complete_by_layer':{'structured_main':'only if exhaustive closure / valid decomposition certificate completes','stress':'same requirement; truncated retained in incomplete stratum','structural_ood':'same requirement','natural_semireal':'annotation coverage unless independently certified complete','public_multihop':'annotation coverage; not presumed complete'},'formal_generation_allowed':False}
config('DATA_SPLIT_MANIFEST.json',split)
configs=[]
for mid in ('bm25','rrf_public','bfs_observed','multisource_bfs','rank_best'):
 c={'schema_version':'method-candidate-1','method_id':mid,'adapter_version':'0.1.0','status':'DEVELOPMENT_CHECKED_NOT_FORMALLY_ADMITTED','implementation':'src/evidence_platform/protocol_r3/baselines.py','implementation_source_hash':impl_hash,'upstream_project_commit':'ba04e5cb3660da968fb8a667be2431a1ba9496d7','model':None,'model_na_reason':'deterministic lexical/observed-graph algorithm, no language model','provider':None,'model_revision':None,'tokenizer':'SQLite unicode61 for index; Fact JSON parser for opened body','prompt_version':None,'temperature':None,'context_length':None,'max_model_calls':0,'external_calls':0,'index':'shared R3 lexical SQLite FTS5; ID+score only','sqlite_version':sqlite3.sqlite_version,'bm25':{'k1':1.2,'b':.75,'score_order':'SQLite negative bm25 ascending then memory_id'},'permission_tier':'L','semantic_preprocessing':False,'page_size':20,'max_offset':1000,'max_queries':200,'max_depth':32 if mid in ('bfs_observed','multisource_bfs','rank_best') else None,'rrf_constant':60 if mid=='rrf_public' else None,'K':[4,8,16,32,64],'seed_candidate':13,'deterministic_repetitions_candidate':1,'development_replay_count':2,'stage_deadline_seconds_development':120,'formal_resource_limits':None,'proof_assembler':'common R3 assemble; visible C only; operation_limit=100000/proof_limit=1000 DEVELOPMENT ONLY','candidate_pool':'actual opened IDs; no truth feedback','stop':'budget, observed window/frontier exhaustion, query/depth/offset limit; never claims complete corpus coverage','tie_break':'deterministic rank/depth/discovery order/ID; see source','cost_reporting':['preprocessing I','online search Q1','online assembly Q2','process high-water RSS','storage','I/T+Q for T=1,10,100,1000'],'config_hash_rule':'SHA256 canonical JSON excluding any stored config_hash'}
 configs.append(c);config(mid+'.json',c)
ircot={'schema_version':'method-candidate-1','method_id':'ircot_l_candidate','status':'BLOCKED_REAL_MODEL_AND_NATIVE_EXAMPLE_CHECK','paper':'https://aclanthology.org/2023.acl-long.557/','official_repo':source[0]['repo'],'official_commit':source[0]['commit'],'license':'Apache-2.0','adapter':'src/evidence_platform/protocol_r3/ircot_adapter.py','core':'question retrieval -> real next-sentence generation from paid documents -> sentence retrieval -> native answer stop','candidate_model':'google/flan-t5-large','candidate_reason':'paper evaluates this family; keep published reasoning mechanism; smaller base model is an explicit resource alternative','provider':'local weights if separately authorized','model_revision':None,'weights_sha256':None,'tokenizer_revision':None,'prompt_path':'configs/formal-preparation/ircot-prompt-candidate.txt','prompt_status':'NEW_ADAPTATION_NOT_APPROVED_NOT_AUTHOR_REPRODUCTION','prompt_sha256':None,'temperature_candidate':0,'context_tokens_candidate':2048,'max_output_tokens_candidate':128,'max_reason_steps_candidate':10,'per_step_k_candidates':[2,4,6,8],'per_step_k_development_default':2,'stop_variant':'native-answer-stop; coverage variant not silently substituted','online_K':[4,8,16,32,64],'permission_tier':'L for shared lexical adapter; native index is Elasticsearch BM25 and separately checked','model_calls_executed':0,'native_reproduction':False,'formal_admission':False,'blocked':['weights unavailable and download unauthorized','runtime/model/tokenizer/revision/prompt not frozen','original public-example execution not done','resource profile not available','SQLite versus Elasticsearch retrieval adaptation must be reported']}
config('ircot_l_candidate.json',ircot)
(CFG/'ircot-prompt-candidate.txt').write_text('Candidate prompt, not approved and not an author prompt reproduction.\nGiven the public question, actually exposed source documents and previous reasoning sentences, produce exactly one next reasoning sentence. If ready to answer, use the literal marker "answer is:". Do not treat parametric knowledge as source evidence.\n')
ircot['prompt_sha256']=H(CFG/'ircot-prompt-candidate.txt');config('ircot_l_candidate.json',ircot)
config('METHOD_CONFIGS.json',{'status':'CANDIDATE','runnable_development_methods':[c['method_id'] for c in configs],'blocked_paper_adapter':'ircot_l_candidate.json','legacy_methods':'retain original files; typed multi-fact adaptation not yet admitted','native_systems':'source-audited in BASELINE_LITERATURE_AND_ADMISSION.md, not passed by substitution','implementation_source_hash':impl_hash})
config('STATISTICS_CANDIDATE.json',{'status':'PENDING_FINAL_CONFIGURATION_APPROVAL','primary_metric':'SR_route_proof_adjusted_positive; mechanism SR_route_pool separately','primary_K_candidate':16,'all_K':[4,8,16,32,64],'eligible_primary':'predeclared complete-reference noncopy multi-route layer','task_estimand':'equal task macro mean, original frozen stratum weights n_h/n','bootstrap_replicates_candidate':10000,'bootstrap_seed_candidate':20261022,'confidence_candidate':.95,'quantile_candidate':'linear interpolation (type 7), not finally approved','exact_max_families_candidate':20,'monte_carlo_draws_candidate':100000,'monte_carlo_seed_candidate':20261022,'test':'two-sided absolute weighted mean, whole-family signs','exact_p':'b_exact / 2**G','MC_p':'(b_MC+1)/(B+1)','tie_tolerance_development_only':1e-12,'multiplicity':'Holm FWER .05 on all predeclared confirmatory claims, mechanism/system in same family','claim_registry':[],'claim_registry_status':'BLOCKED new method/main comparator not selected','calibration_status':'NOT_VALIDATED'})
config('RUN_MANIFEST.json',{'version':'run-candidate-1','status':'BLOCKED_PENDING_FORMAL_ADMISSION','formal_runs':[],'task_source':'DATA_SPLIT_MANIFEST.json task_ids currently empty','matrix':'each eligible admitted method x approved task x K x algorithm_seed; each K fresh state','run_id':'candidate- + first20 SHA256(task_id,family_id,split,K,seed,method,config_hash,data_hash)','required_fields':['experiment_id','task_id','family_id','corpus_id','bootstrap_stratum','split','truth_version','rule_hash','data_hash','method_version','config_hash','K','algorithm_seed','native_limits','common_limits','triggered_limit','attempt_number','first_attempt_id','paired_window','events_path','proof_path','raw_path','verified_path','stats_path'],'preflight_gate_file':'FORMAL_READINESS.json','run_gate':'preparation.require_formal_ready; candidate manifest is not permission','retry':'first attempt immutable; same frozen config, new attempt ID; confirmed infrastructure window reruns whole affected pairing; method failures retained in planned denominator','preserved_first_attempts':['artifacts/preparation-dev/pilot','artifacts/preparation-dev/pilot-final'],'authorization':status})
write('DATA_SPLIT_MANIFEST.md',r'''
# 数据划分候选方案 v1

状态：准备为可审批配置；未生成、未冻结1200个正式任务。机器配置见 configs/formal-preparation/DATA_SPLIT_MANIFEST.json。

|层|开发|验证|保留|合计|依据/真值条件|
|---|---:|---:|---:|---:|---|
|结构主层|160|160|320|640|011主层表，五个语料生成区组；完整枚举/分解证书|
|困难压力|64|64|128|256|011 16标签×16核心；困难类型全部保留|
|结构分布外|0|16|48|64|011明确为验证16/保留48，不能机械改成25/25/50|
|自然及半真实|30|30|60|120|双标注裁决；无完整证书只报标注覆盖|
|公开多跳适配|30|30|60|120|HotpotQA/MuSiQue各60；版本/许可/抽样ID待核查|
|总计|284|300|616|1200|均为候选目标数量，非已生成事实|

推荐保留011原目录，而不是为了凑整齐比例改掉分布外层。普通层采用任务数25/25/50；总比例约23.67/25/51.33%。理由：留足独立测试，开发和验证职责分离，承接原方案；不是功效保证。备选为资源测量后统一减少数量，仍保留所有类型并重新审批样本方案，不能依据保留成绩删题。

候选语料种子2026102201—2026102205；候选划分种子20261023；算法种子13/17/29；统计种子20261022。数字只是可重现候选，不影响研究定义，不是已批准参数。统计种子承接016/011；其他具体数字为本轮建议，选择依据是命名空间分离和固定而非看结果挑选，备选任意预先冻结独立整数。

## 家族防泄漏实施

1. 先建立共同来源事件、核心事实结构和改写/干预变体的依赖连通分量，得到全局family_id；N/K/算法/重复不属于family身份。
2. 将整个家族分到一个split；共享正文或事件导致跨家族依赖时先合并，不能用改名规避。同形模板的泛化限制另设拓扑签名；结构分布外的验证/保留拓扑族也隔离。
3. metadata-only分配器 split_exact_task_quotas 按预定种子排序家族，用任务数量配额整体装箱；不使用任何方法得分。因家族大小不同导致配额不可达时直接阻塞；不得拆家族或静默换样本。计算保护触发与数学不可达分开。
4. split_families 是通用按家族比例的辅助函数，不能冒充任务数精确配额。正式方案优先精确任务配额分配器，并对全局family、corpus进行交叉检查。
5. 每个split有独立正文库、实体/事件命名空间和受控密钥；结构主层原候选是五区组×三split=15个N10k库，不是把N10k理解为全项目总条数。其他层的库构造与共享计划仍待资源测量定案。
6. 数据目录需保存 generator_commit、corpus_seed、family_id、stratum、split_seed、task_id、truth_complete、参考证书及原始来源。正式ID不得编码题类、难度或支持归属。旧R3的t00等开发实体只能用于接口验证。
7. 完整真值需所有规则相关区域枚举闭合/可验证分解；保护线触发即INCOMPLETE，困难任务保留到不完整层，不挑有利题替换。文本及公开任务默认仅标注参考覆盖；不能用原支持段落自动断言全部最小路线完整。
8. 当前task_ids/corpus_id_list均为空；原始审批细化题文仍缺。真实任务清单、family依赖与拓扑独立性尚未有数据可验，必须在正式生成获批后另验，不能由分配器单测代替。
''')
write('METHOD_CONFIGS.md',r'''
# 方法配置候选 v1

机器配置：configs/formal-preparation/*.json；所有候选状态显式标记，未冻结。

|方法|规则与适配|运行状态|原生限制与共同保护线|
|---|---|---|---|
|bm25|单次公开目标BM25排序，按K打开；SQLite FTS5实现，不是Elasticsearch原版OneR|开发真实运行|实现默认参数k1=1.2,b=.75；分页/调用为开发保护线|
|rrf_public|对公开目标及公开端点排名作RRF，常数60；未打开前只用ID/排名|开发真实运行|原论文常数60；有限检索窗口是适配限制，另记截断|
|bfs_observed|付费正文产生实体查询，FIFO按查询发现层扩展|开发真实运行|不是全库KG-BFS；深度限制是开发保护|
|multisource_bfs|全部公开端点作为深度0种子，按FIFO展开|开发真实运行|同上；不以两侧相遇停止|
|rank_best|优先较高的查询内排名，平局深度/发现顺序/ID|开发真实运行|可见图最佳优先的具体启发式，不冒充论文学习型图检索|
|ircot_l_candidate|真实生成器产生下一句推理再检索，保留native answer stop|无模型，禁止默认假生成器|per_step=2/4/6/8为论文候选；预算K另计，不能混淆|
|原Direct/Association/Recursive/Spindle|原文件按远端blob保留|新版正文适配未准入|旧单三元组尾部解析及link导航不能直接宣称符合新版关系表|

五个可运行方法全用L权限、同一词法服务、空在线缓存、同一K与共同组装器。结构JSON事实属于正文；检索仅返回ID和分数。Port只向合作式方法提供search/open/trace，不提供db/facts/truth。Python反射与文件系统并未强隔离，不能称恶意代码沙箱。

共同开发保护线：页20，最大offset1000、检索200、图深32，阶段各120秒，组装操作100000、证明1000；单进程2线程/2GiB地址空间。它们仅是本轮开发配置，不能提升为正式共同上限。所有方法用相同适用限制，BM25无图深则NA；原生系统限制另列。相同K不要求耗尽K。超时/保护线/窗口耗尽/异常均不可叫参考找全。

IRCoT推荐先用论文支持的FLAN-T5系列本地模型做原生公开样例检查，再接L适配器；候选large更接近公开实验，base是显式资源备选。当前没有权重、tokenizer/revision、模型资源授权和最终prompt，故未运行。候选prompt、温度0、上下文2048、输出128、推理10步只供审批；不是作者原配置。不能用实体扩展伪装IRCoT，也不能以固定推理句桩宣称复现。

配置记录：模型不适用的确定性方法填null并给原因；模型方法缺版本则BLOCKED，不填“latest”。检索索引、解析器、组装器、提示、分词器、共同限制和原生限制均需哈希。完整系统/S预处理与L机制表分开；仅新增方法增加资源绝不准入。

预处理I与在线Q1/Q2分别记时间、内存、存储、检索、调用和Token；可辅助报告I/T+Q，T∈{1,10,100,1000}。分列峰值，不能随意相加峰值内存或把摊销改成正文K减免。
''')
write('STATISTICAL_ANALYSIS_PLAN.md',r'''
# 统计分析候选方案 v1

状态：承接既有单项选择；数值/主要声明/样本设计仍待最终批准，协议未冻结。未对本轮开发基线计算胜负、显著性或论文结论。

## 目标与指标

完整参考非副本多路线任务的SR_route为主要效果；机制分析报告SR_route_pool，显式端到端报告SR_route_proof，两者不互代。可靠性调整成绩与raw诊断分列。正向/反向分开，冲突单列，未知/不完整真值不得填0进入完整召回主结论。辅助ER_fact、ER_id、SR_id、SC_id、SC_visible、正文打开、检索/计算/Token、时间、内存、预处理、失败率全部按适用分母报告。来源覆盖及ID覆盖不当作实质路线覆盖。

主要确认候选：N10k、K16、非副本多路线完整结构层。K16仍为候选；K4/8/16/32/64全曲线保留，其他K默认次要描述/探索，不在看测试后升级确认声明。新方法和主对照尚未选定，claim_registry为空，确认分析BLOCKED。不能把本轮基础基线中的开发最佳者直接按测试成绩选为主对照。

## 配对、失败与估计目标

任务i/方法m/K先按预定R_m取种子均值 y_imK=(1/R_m)Σ_r y_imKr；确定性1次、随机3次均为候选。重复不算独立任务，单次预算各为K，不能拼接正文。

d_i=y_new,i,K−y_base,i,K，Δ=(1/n)Σ_i d_i。同一计划任务、K及种子配对。preparation.paired_differences拒绝重复单元、未解决缺失、元数据不符、不完备参考；接口支持逐方法种子计划和planned_tasks；正式分析必须传冻结任务清单，防止两方法都缺失的任务被无声删除。

确认的方法故障按已批准adjusted=0留在计划分母；日志损坏raw可为NA、adjusted在确认归责时可为0。未知归责保留NA_pending并阻塞完整确认点结论，报告[已知分数和/n,(已知和+未知数)/n]。公共基础设施无效窗口统一整组配对重排，首次记录不删。负例FPR未知输出报[f/n,(f+u)/n]和u/n，不把失败归零当作FPR=0。负例为完整真值REFUTE_ONLY/NEITHER；CONFLICT/AMBIGUOUS排除，空分母NA。

## 家族Bootstrap

family=(来源/核心/变体依赖分量)，唯一分层h=(corpus_block,family_design_class)。家族跨标签整族保留；跨区组依赖未解决则BLOCKED。层内等概率有放回抽原家族数量G_h次。抽到的家族包含所有任务、方法、K和重复；所有比较使用相同倍数b_g，不将重复抽中家族去重。

原冻结任务数n_h和n保持不变：α_h=n_h/n。
Δ_h*=Σ_{i∈I_h} b_family(i)d_i / Σ_{i∈I_h} b_family(i)。
Δ*=Σ_h α_h Δ_h*。
不能改用重采样后任务占比。任务等权不等于家族等权，也不等于分层等权。

10000次Bootstrap、95%百分位区间、统计种子20261022承接原候选。当前线性分位(type7)和浮点并列容差1e-12是开发实现，正式数值配置须定案。单测检验固定权重手算值，不等于置信区间覆盖率已校准；开发模拟、少家族退化、家族相关性和区组敏感性仍待验收。五区组候选各报及leave-one-block-out仅支持固定区组条件推断。

## 精确检验与Monte Carlo

统计量T=Σ_h α_h(1/n_h)Σ_{i∈I_h} d_i，双侧极端程度|T|。每个家族整体乘同一个s_g∈{−1,+1}，等价于整族交换新旧方法标签，全部任务/K/重复一起交换。需要家族层交换对称/符号不变假设，均值为0不足以保证；观察性方法比较不是自动随机化试验，假设无依据时不作该p值声明。

若G≤20（候选），穷举全部M=2^G个允许组合：p=b_exact/M；包含观测组合、按达到或超过极端程度计数，不能加1。
否则使用既定候选B=100000次独立均匀随机符号，p=(b_MC+1)/(B+1)。MC种子候选20261022；记录抽样方式、容差和实际B。历史A011-P269/011原文仍保留，执行按r2勘误区分两公式，不追溯改写原文。

## 多重比较和报告

机制与系统两项主要声明及所有额外确认性主张组成同一预列比较族，Holm FWER .05；没有通过单项核验/适用性的不制造p值。额外新版本/对照都须在看测试前列入，不仅校正显著的比较。普通95%区间非同时区间。所有K曲线与失败/NA分母报告。探索性结构、时间、路线共享、副本、负例分析明确标记。

## 验收与尚待配置

已执行：任务内均值(含故障0)、缺失配对拒绝、家族不拆、固定权重手算、精确p=.25、MC加1与Holm小例。
未验收：正式族定义、真实数据分母、同一bootstrap倍数跨全部K的分析管线、真实重复计划的清单联验、CI覆盖模拟、少族稳健性、最终声明族。禁止从“接口函数通过”直接宣告正式统计方案通过。
''')
write('RUN_MANIFEST.md',r'''
# 正式运行清单候选与准入门槛

configs/formal-preparation/RUN_MANIFEST.json为空正式运行清单，含必需字段和输出模板；空是因为正式任务/参数尚未授权生成，不是遗漏。preparation.make_run可从获批任务元数据生成稳定run ID；require_formal_ready在六项许可不足时拒绝执行。本轮未设置任何正式许可为true。

执行次序：文档准备→适用规则与开发证据验收→参数审批→方法准入→协议冻结→正式数据/实验单独授权。状态不能互代。

每项正式run须绑定：task/family/corpus/split/stratum、数据/真值/规则/指标哈希、方法提交和配置、K、算法种子、共同/原生保护线、首次attempt与重跑配对窗口，以及事件、内容凭据、候选、证明、raw、独立核验、adjusted和统计路径。证明显式提交记录与凭据单独持久化；无凭据不计正式证明成绩。

## 执行前逐项勾选

- [ ] D01包及D13按真实状态完成必要正式审批，AP12原件追溯闭合或研究者明确处理不可恢复证据；不重选原A/B。
- [ ] 每条适用规则具有实现、边界测试、独立语义证据，未支持规则不默默删除任务。
- [ ] 正式family依赖、层配额、split种子/任务清单与语料隔离审计。
- [ ] 完整参考证书；截断/不完整层单列；正反/合取反驳解释明确。
- [ ] 强论文方法的真实模型/权重/许可证/版本/提示与原生例复现；同权限适配通过。
- [ ] K五档、模型重复、共同保护线、原生限制、时间/内存/磁盘/调用限制全部定案。
- [ ] raw/adjusted/NA/污染依赖/基础设施窗口/重跑流程端到端故障注入通过。
- [ ] 正式统计目标、主要K及声明族批准；聚类/缺失/分位数/数值规格验收。
- [ ] 模型/方法不读隐藏真值；内容与缓存隔离；所有组件来源计费。
- [ ] 冻结指纹及独立实验启动许可齐全；禁止靠编辑报告绕过。

首次失败记录不可覆盖。修复后新attempt绑定旧ID、原因、配置与代码差异；不能以重跑成功替换方法首次失败主成绩。基础设施无效须独立归责且整窗配对处理；方法自身崩溃/真实OOM不能包装为受控停止。

开发运行清单在 artifacts/preparation-dev/pilot-final/runs.json：1000条全是development，用于接入与重复性检查，不是正式比较表。
''')
# Complete original-rule matrix, with scope-qualified outcomes (not blanket PASS).
raw014=(ROOT/'evidence/protocols/014.txt').read_text().splitlines()
rules=[]
testmap={0:'test_R00_wrong_rule_fingerprint',1:'test_R01_monotonic_finite_no_explosion',2:'test_R02_missing_conjunct / test_10_interval_and_conjunction',3:'test_01_type',4:'test_11_inverse_conversion',5:'test_03_alias',6:'test_11_inverse_conversion',7:'test_R07_second_domain_point_boundary / test_21_time_codec',8:'test_10_interval_and_conjunction',9:'test_09_time / test_22_time_boundaries',10:'test_R10_no_source_proof / test_13_cycle_empty',11:'test_R11_cycle_has_no_arbitrary_support',12:'test_12_conflict',13:'test_12_conflict (state only)',14:'test_R14_inclusion_minimal_not_shortest / test_20_record_minimality',15:'test_02_sources / test_20_record_minimality',16:'test_R16_receipt_exact_span_and_wrong_goal'}
# Resolve actual existing names, avoiding guessed IDs in evidence.
test_names=re.findall(r'def (test_\w+)\(', (ROOT/'tests/r3/test_contracts.py').read_text())
testmap[7]='test_R07_second_domain_point_boundary; time codec checks: '+', '.join(n for n in test_names if 'time' in n or 'dst' in n)
testmap[9]='test_09_time; '+', '.join(n for n in test_names if 'time' in n or 'dst' in n)
for n in range(17):
 rid=f'D01-R{n:02}'
 i=next(i for i,l in enumerate(raw014) if rid+'｜' in l)
 title=raw014[i].split('｜',1)[1]
 quote=raw014[i+1].split(': ',1)[1]
 impl='core.py/Rules,closure,assemble; oracle.py/entails'
 if n==0:impl='core.py/Rules.fingerprint; evaluation.verify_proof'
 if n in (4,6):impl='core.py/unary; oracle.entails'
 if n==5:impl='core.py/consequences(alias); access.sources; receipts.bind_receipts'
 if n in (7,8,9):impl='core.py/combine,goal_options; time_codec.py; oracle.entails'
 if n==12:impl='evaluation.support_state; development atomic +/- proofs'
 if n==13:impl='evaluation.support_state(ambiguous flag) only'
 if n in (14,15):impl='oracle.minimal_routes,minimal_record_supports; evaluation.verify_proof'
 if n==16:impl='receipts.bind_receipts,verify_submission; access.exposure events'
 gap='结构化开发域通过；正式关系/解析/版本包仍待批准与真实数据验收。'
 conclusion='通过（仅结构化开发契约）'
 if n==7:gap='秒级点由[t,t+1)测试；原生instant目标、模糊时间与完整元数据未接入。';conclusion='部分通过'
 if n==9:gap='unknown/timeless分离已测；明确无界端点及关系字典授权未完整实现。';conclusion='部分通过'
 if n==12:gap='原子目标正反分开且冲突不使正证明失效；合取反驳规则未定义，不取所有子目标反向作为默认。';conclusion='部分通过'
 if n==13:gap='只能接收外部ambiguous标志；未实现目标多解释集合、裁决和条件证明接口。';conclusion='部分通过'
 if n==16:gap='结构JSON实际片段凭据已接入新pilot；旧方法/S摘要凭据与独立可信封存未完整接入。';conclusion='部分通过'
 rules.append({'rule_id':rid,'title':title,'source':'014.txt '+raw014[i].split(': ',1)[0]+' and following paragraph; 015 F1-F6; 016-r3 §2.1','original':quote,'approval':'D01=B retained; specific rule package DRAFT_PENDING_FORMAL_APPROVAL per current user instruction','implementation':impl,'tests':testmap[n],'evidence':'artifacts/preparation-dev/unit-tests-final.txt (46 checks total; no full-D01 certification)','conclusion':conclusion,'gap':gap,'repair':'保留已过契约；补上缺口对应实现、独立反例与正式配置哈希后再验收。'})
dspec=[
('D01','011 P01/R1;014 R00-R16;015 F1-F6;016 §2','B；16实质规则仍待正式批准','core/oracle/time_codec/receipts','R00—R16逐条见上','部分通过','目标歧义、时间元数据、类型字典和全部关系规则正式包未验收。'),
('D02','011 P02;015 RTE1—RTE5;016 §3','A；细化A保留','core.Fact.key;oracle.minimal_routes','test_02_sources/test_03_alias/test_08_er','部分通过','结构事实/alias路线可测；自然等价、完整细化原题来源未闭合。'),
('D03','011 第二节/P02;016 §3.3','A；细化A保留','Fact.key;source maps','test_02_sources/test_20_record_minimality','部分通过','同源幂等写入、copy_group/provenance_group多源映射未实现全生命周期。'),
('D04','011 P03/P088-P099;016 §4','A；五项细化A保留','gate.seal/submit;core.assemble;receipts','test_07_redundancy/test_R16_receipt_exact_span_and_wrong_goal;1000开发run','部分通过','新开发链完整；原生交替系统/旧方法新版正文适配未验收。'),
('D05','011 P04a/b;016 §5.7/5.8;AP01','A；AP01单项批准','evaluation.coverage/source_coverage/fpr_bounds','test_08_er/test_16_fpr_source','部分通过','SC_visible/多来源组、正反所有辅指标全链报表不完整；不完整参考返回模式待统一。'),
('D06','011 P04b;014 R12/R13;016 §6','A','support_state;atomic negproofs','test_12_conflict;负向开发证明核验','部分通过','原子支持状态可测；多解释/合取反驳和任务级FPR自动分母未全实现。'),
('D07','011 P05;016 §7.1','A','ExposureGate.expose_many/search','test_04_fragment/test_05_atomic/test_23_s_summary_counts_only_visible','部分通过','唯一ID/片段/原子批量可测；任意语义派生证书及多组件集成未验收。'),
('D08','011 P06;016 §7.2/7.3;AP08','A','Port;fresh per-run gate;trusted offline summary fixture','test_proxy_rejects_unretrieved_and_stage2;500重放','部分通过','L合作式隔离已测；D嵌入服务/S原生系统与恶意插件隔离没有实现。'),
('D09','011 P08;016 §8','A','5方法共享L gate及组装器；配置分表','pilot-final/summary.json','部分通过','没有新方法主比较、原生系统同K比较及模型控制实证。'),
('D10','011 P07/P07b/T1-T5;016 §8','A','baselines.py;ircot_adapter.py;vendor/bfr','46检查、500重放；BFR官方toy输出','部分通过','五基础基线开发接入通过；强论文方法未达到同权限正式准入。'),
('D11','011 P10a/P276/P341/P344/P366-P368;016 §10','A；1200候选非实物','DATA_SPLIT_MANIFEST.json;split_exact_task_quotas','test_exact_task_quotas_do_not_split_unequal_families','准备完成/数据未生成','任务数量、真实family、文本标注与公开许可未定案；未生成正式数据。'),
('D12','011 P10b/P373/P381;016 §10','A','oracle.minimal_routes;previous full visibility crosscheck','前R3 20案例完整真值证书；test_17_truncation','部分通过','独立小核心≤12；任意高分支全库枚举/分解、文本真值并未完成。'),
('D13','用户后续分阶段决定；016 AP10/§10.1','第一阶段N10k，五K；分阶段方案仍待正式批准','candidate configs;formal gate','test_formal_gate_and_manifest_hash','候选准备完成/正式阻塞','K16主分析、数量、split、重复和逐档规模未批准；100k/1m不运行。'),
('D14','011 P09b;016 §10.2;AP09','A程序；开发包络仅本轮已授权','resource launch;environment.json;per-run timers','pilot-final/summary;previous R3 preprocessing report','部分通过','只测开发CPU/进程RSS；无正式模型、GPU/I/O冷缓存和各方法独立峰值/正式上限。'),
('D15','011 P11a/b;016 §9/AP03-06','A；故障方向已选','evaluation.adjust;log hash chain;immutable attempt folders','test_14_log/test_15_adjust;first/final pilot retained','部分通过','旧adjust的pollution_known未使用；未知范围依赖闭包、跨阶段日志局部可信保留及真实OOM端到端未验收。'),
('D16','011 P12a/b;016 §11.1/11.2;统计勘误','A方向；数值配置仍候选','statistics.py;preparation.paired_differences','test_18_fixed_weights/test_19_p_holm/test_task_seed_mean_and_failure_in_denominator','部分通过','CI覆盖校准、全K共用倍数分析、真实重复清单联验、正式声明族未验收。'),
('D17','011 P12b/P451-P453;016 §13','A冻结门槛','FORMAL_READINESS.json;require_formal_ready','test_formal_gate_and_manifest_hash','门槛拒绝通过/整体未冻结','至少规则、参数、强基线、数据许可、完整测试及启动许可仍未闭合。')]
for rid,src,ap,impl,test,res,gap in dspec:rules.append({'rule_id':rid,'title':rid,'source':src,'original':'见evidence/protocols/011.txt相应条款与016-r3相应章节；具体摘录索引见PROTOCOL_SOURCE_INDEX.md','approval':ap,'implementation':impl,'tests':test,'evidence':'见相应原始测试/运行记录；未运行完整旧162项pytest','conclusion':res,'gap':gap,'repair':'按缺口逐项补齐；数值和研究取舍保留审批；不改已选A/B。'})
aptext=[('指标','coverage/source_coverage','test_08_er/test_16_fpr_source','SC_visible与多来源组辅指标未全接入'),('时间','time_codec','time/DST开发用例','完整自然时间元数据/无界/解释待验收'),('OOM','evaluation.adjust','test_15_adjust','仅计分分支，真实OS故障注入未做'),('日志','gate.verify_log;adjust','test_14_log','真实写盘丢失与阶段局部完整性待测试'),('污染','gate拒绝;adjust','test_06_boundaries','pollution_known未实际传播，未知污染闭包未实现'),('负例未知','fpr_bounds','test_16_fpr_source','任务级未知输出归责聚合未接入'),('统计','statistics/preparation','test_18_fixed_weights/test_19_p_holm/test_task_seed_mean_and_failure_in_denominator','仅软件手算，不是区间覆盖校准'),('预处理权限','gate/Port;cost report','summary/500 replay','D/S原生条件未准入'),('资源程序','development launch','本轮资源报告','正式资源上限未批准，不能外推开发数值'),('样本重复','split configs','family allocation tests','真实任务/样本/主K/重复仍候选'),('内容接口','receipts','test_R16_receipt_exact_span_and_wrong_goal','模型/提示/权重未固定'),('历史追溯','016附录E、010/011/014/015','原件/Library两次搜索；未取得缺失题文','不可编造未找到的细化选项'),('成本摊销','docs cost split','previous report plus pilot timing','仅离线I+在线Q分列，无真实部署T测量')]
for n,(title,impl,test,gap) in enumerate(aptext,1):
 rules.append({'rule_id':f'AP{n:02}','title':title,'source':'016-r3审批总账/AP节及用户本轮明确约束','original':title,'approval':'AP01单项批准' if n==1 else 'AP12保留原A选择，原件追溯待闭合' if n==12 else 'A方向按r3原记录；具体参数/实现不等同冻结','implementation':impl,'tests':test,'evidence':'已执行范围见日志，未执行项明确标记','conclusion':'待核实原件' if n==12 else '部分通过','gap':gap,'repair':'保留选择；只补所列实现、原件或参数审批。'})
config('RULE_CONFORMANCE_MATRIX.json',rules)
lines=['# 规则符合性矩阵 v1','', '这是开发域审查，不是协议全量通过证书。D01规则包仍为待正式批准草案；通过仅指所列结构化开发契约，不自动授权正式实验。46项检查通过不等于每条规则全域实现。', '', '|规则ID|来源及原文|审批状态|实现位置|测试/证据|结论|具体缺口与修复|','|---|---|---|---|---|---|---|']
for r in rules:
 vals=[r['rule_id'],r['source']+'；“'+r['original']+'”',r['approval'],r['implementation'],r['tests']+'；'+r['evidence'],r['conclusion'],r['gap']+' 修复：'+r['repair']]
 lines.append('|'+ '|'.join(v.replace('|','/').replace('\n',' ') for v in vals)+'|')
lines+=['','## AP12细化选择逐项承接','', 'D02七项、D03四项、D04五项及D05—D08细化均保留A，不重新出题。015只提供原编号D02-1/2/3及RTE1—5，不能据此拼成七项。016附录E的16个未闭合槽位继续原样保留，不给它们发明新规则ID。完整映射与原始题文仍缺，不能将这些未知项标为已验收。','', '技术测试取证：tests/r3/test_contracts.py和test_preparation.py；artifacts/preparation-dev/unit-tests-final.txt；pilot-final/summary.json及1000条日志。已读取89个远端文件并验证Git blob SHA；非完整仓库镜像，未读取旧保留结果作调参。']
write('RULE_CONFORMANCE_MATRIX.md','\n'.join(lines))
# Source index keeps source extraction numbering distinct from historical appendix tags.
write('PROTOCOL_SOURCE_INDEX.md',r'''
# 原文、审批和实现的出处索引

源文件SHA256在 evidence/protocols/SOURCE_MANIFEST.json。docx段落抽取保存在010/011/014/015.txt；本地P编号是按word/document.xml正文段落顺序抽取，仅作本轮定位，不冒充016附录A原有A011-P269等历史标签。遇到编号差异以标题及逐字内容共同定位。

|规则|原文具体位置|后续承接|
|---|---|---|
|D01|011 P054/P062/P064/P065；014 R00—R16逐条；015 F1—F6|016 §2.1—2.3；通用link旧文由后续类型授权补充约束|
|D02/D03|011 P071/P079/P081/P082；015 P042-P063、D02-1/2/3|016 §3及附录E；七/四项原题未齐|
|D04|011 P088/P092-P099；010 P063-P069|016 §4；五项细化原题未齐|
|D05/D06|011 P105起SR/ER、负例章节；014 R12/R13；015 F1/F4|016 §5/6、§5.7/5.8；AP01/06|
|D07/D08|011 正文访问/预处理与缓存章节P05/P06|016 §7/§12.1；AP08/11/13|
|D09/D10|011 P263-P271、决策D09/D10|016 §8；原生与适配分列|
|D11|011 P276/P341/P344/P366-P368|016 AP10/§10；1200未生成、未冻结|
|D12|011 P373/P377/P381-P386|016 §10；不完整参考不得当全真值|
|D13/D14|011 P392及P09b；016 AP09/10与§10|以本轮用户重述为准：D13仍待正式批准、N10k五K、其他规模暂缓|
|D15|011 P11a/b及016 §9、AP03—06、§9.5|首次失败、raw/adjusted/NA/归责保持边界|
|D16|011 P448-P455；016 §11.1/11.2及附录F历史摘录|执行精确b/M与MC加1；历史摘录不改写|
|D17|011 P451-P453/P455；016 §13|不以单项A、开发通过、技术可行代替整体冻结|

AP01—13状态以016开头审批总账加本轮用户明确约束为依据，未重建无法访问的对话原件。AP02按r3上下文A记录保留其原始证据边界；不新增一次投票。

本轮再次对Library以“D02 七项 细化 审批”“D03 四项 D04 五项 审批”及简短D02/D04搜索，均未返回结果；不能据此断言文件不存在。当前r3的Library文本读取亦无可读正文，故使用已上传同名159460字节文件作实际内容核对，哈希登记。现有010/011/014/015全文均已重新抽取核对。没有捏造遗失的题目、选择或批准日期。

## 尚未闭合的细化记录

D02七个原细化槽位：A全部保留，七槽原题一一映射待核实；015原D02-1/2/3题文可定位，不能认定就是七项中的哪三槽。
D03四个原细化槽位：A全部保留，四槽题文和原编号待核实。
D04五个原细化槽位：A全部保留，五槽题文和原编号待核实。
D05—D08细化：均A保留，原题数量、逐条编号和选项待核实，不编造数量。

缺口是历史资料追溯，不是要求研究者再次选择A/B。能据现有明确正文实现的边界已实现；依赖缺失细化原文的全量符合性不得宣告闭合。
''')
# Full native candidate registry; unavailable fields are never invented.
native=[]
for s in source:
 if s['title'] in ('BM25','RRF','BFS'):continue
 native.append({'method_id':s['title'],'paper':s['paper'],'repo':s.get('repo'),'repo_commit':s.get('commit'),'license':s.get('license'),'status':'SOURCE_AUDITED_NOT_FORMALLY_ADMITTED','model_provider':None,'model_version':None,'tokenizer':None,'prompt':None,'temperature':None,'context_limit':None,'weights_sha256':None,'allowed_tier_candidate':'S' if s['title'] in ('HippoRAG 2','BFR','EPGM') else 'L/D adaptation after verification; native separately','online_K':[4,8,16,32,64],'formal_limits':None,'repetition_candidate':3,'seed_candidates':[13,17,29],'external_calls_executed':0,'admission_blockers':'See literature table; do not run without real dependencies, legal metadata, permission and cost audit','native_example_status':'AUTHOR_FIVE_MEMORY_DEMO_PASSED_NOT_BENCHMARK' if s['title']=='BFR' else 'NOT_RUN'})
config('NATIVE_METHOD_CANDIDATES.json',native)
write('BASELINE_LITERATURE_AND_ADMISSION.md',r'''
# 基线文献、代码与准入审核 v1

检查日期：2026-10-22。本表区分论文原结果、实际源码审计、本轮开发结果和候选建议。不是穷尽综述，不以作者自称SOTA证明当前最强。原论文大多评价一套标注证据或答案，不直接评价本项目“全部最小实质路线族”。原论文数字不得当作我们的SR或同K胜负。

## 选择结论

**最接近的已发表迭代候选：IRCoT和EfficientRAG；记忆关联强系统候选：HippoRAG 2；近期任务最接近预印本：BFR与EPGM。**保留Baleen、MDR和Yadav 2021，不能因难运行就删掉。五个实际接入基础方法覆盖直接检索、排名融合和可见图遍历，但不能替代强论文基线准入。

|候选与论文|原机制及原文依据|实际条件/代码核查|本轮状态与公平限制|
|---|---|---|---|
|IRCoT；Trivedi/Balasubramanian/Khot/Sabharwal，ACL2023|下一句推理与检索交替；论文§4限制最多15段，统计标注段落召回|官方StonyBrookNLP/ircot；Apache-2.0；Elasticsearch7.x、真实GPT/FLAN-T5；代码ircot.py/model_search.py已读|本地适配器完成无默认模型的真实接口；未运行真实模型/作者样例。SQLite-L适配须与原生系统分列|
|EfficientRAG；Zhuang等，EMNLP2024|Labeler筛选和标注关键Token，Filter产生后续查询；论文Table2|官方NIL-zhuang/EfficientRAG-official；MIT；Contriever、DeBERTa及训练Labeler/Filter。README训练流程还使用70B数据合成模型|源码已核查，权重未具备，不用关键词扩展冒充；未准入|
|HippoRAG 2；Gutiérrez等，ICML2025|实体/短语/段落图、识别过滤和PPR；论文§3/Table4|官方OSU-NLP-Group/HippoRAG当前main是v2，MIT；需抽取LLM与嵌入，全库S预处理|未运行；完整系统分表。不得把仅PPR小图称原系统复现|
|MDR；Xiong等，ICLR2021|问题与先前段落共同编码的多跳稠密链/beam检索|facebookresearch/multihop_dense_retrieval；实际LICENSE为CC BY-NC4.0（元数据NOASSERTION）；transformers2.11/模型检查点/向量索引|未运行；共享D或S原生条件待固定；不可默认为MIT|
|Baleen；Khattab等，NeurIPS2021|压缩已检索上下文再进行后续检索|stanford-futuredata/Baleen，MIT；ColBERT new_api子模块。README发布8GB压缩检查点及1GB压缩语料|未下载、未运行；依赖与模型资源超出本轮授权，不以简单摘要替代|
|Yadav/Bethard/Surdeanu，NAACL2021|无监督联合候选证据聚类+训练RoBERTa重排；论文摘要报告QASC Recall@2=30.5、MultiRC evidence F1=67.6|论文身份已核实；作者代码/许可证/权重唯一定位未闭合|保留候选，不能省略训练重排后仍称原方法|
|BFR；Li等，arXiv:2610.09348v1，2026预印本|FCA-MS补充性集合选择+预算内文本/实体/会话补全；Table3/4|官方MIT代码b55139d…；仅numpy必需，官方哈希BoW/本地TF-IDF fallback可运行，无数据/权重缓存|**作者五条记忆原示例真实运行成功**，不等于论文基准复现或同K准入。pipeline._concept_mems扫描输入全库，后续lookup可看候选正文；若直接传全库会越过L账本|
|EPGM；Wang等，arXiv:2609.25913v2，2026预印本|源跨度单位+Dense-FT种子+残差R-GCN；§1/§6/§7|官方xiaoqi-7/GraphMemory；README需独立ISETrace、E5/BGE自动下载；可训练方法需要GPU。仓库许可证元数据null，未完成授权确认|未下载模型/数据、未运行；执行日志来源结构与本任务不同，Token预算不等于记录K|

所有具体提交号在本文后表和 evidence/LITERATURE_SOURCES.json；读取的README/LICENSE/关键代码在evidence/BASELINE_SOURCE_AUDIT.json。BFR40个源码文件逐blob校验，vendor/bfr保留MIT原LICENSE，未修改作者代码。

## 几个可核对的论文结果及其含义

- IRCoT §4的检索预算是最多15段，靠开发集选每轮检索数；不是本项目的五K和全部路线SR。它值得比较在于真实“推理—检索”闭环，而非泛泛的多轮关键词搜索。[1]
- EfficientRAG Table2：HotpotQA召回81.84、平均取6.41块；MuSiQue49.51/6.09；2Wiki84.08/3.69。不同方法实际取块数不同，不能据该表宣布严格同K最强；但说明训练型迭代筛选具有实际竞争力。[2]
- HippoRAG2 Table4 passage recall@5：MuSiQue74.7、2Wiki90.4、HotpotQA96.3。原文段落召回不是最小证明/所有替代路线召回；S预处理优势须单列。[3]
- BFR Table3 LongMemEval-S Judge82.2、TurnHit91.4；Table4 BFR-MV LLM-Suff@Set65.0。原文以检索调用/保留预算和集合判定为主，公开代码示例又是无模型fallback；本轮不声称复现这些数字。[4]
- EPGM原文报告相对flat512窗口的Full Support@2048提高19.07点，固定候选和种子后残差图增加4.55点。这是源跨度/Token任务的作者结果，不能直接作为本任务可达SR提升。[5]

## 实际接入的五项基础候选

1. BM25：SQLite官方FTS5 bm25，k1=1.2,b=.75，保留其负号排序约定；只打开前K。[6]
2. RRF：Cormack/Clarke/Büttcher，SIGIR2009，Σ_rank 1/(60+rank)。本轮将公开目标与端点的词法排名融合，常数60来自论文；应用到端点多查询是明确适配，非作者原实验复现。[7]
3. BFS：按可见实体查询图FIFO扩展；正文开启记录边，派生实体才入队。[8]
4. 多源BFS：所有公开端点同层种子，其余同一规则。
5. 排名最佳优先：按查询内rank优先，避免跨查询BM25绝对分数不可比；这是标准最佳优先框架的具体可见启发式，不冒充学习型图搜索。

这些方法是真实数据驱动算法，不是固定结果桩；不用 interface_recursive_client_not_formal_baseline。图遍历均是“按付费正文发现的查询图”适配，不是事先拥有全库边的KG BFS。关系方向/时间等最终由共同组装器核验；导航图连通不等于证明。

## BFR为什么没有硬塞进同K主表

实际审计发现 public run_bfr 先对全部memories做_concept_mems/fca选择，环境又持有全lookup。直接调用全库会免费读正文；只给先前BM25的K条则把核心“从全库补全”改成池内筛选，削弱原方法。故本轮**不做这种冒名适配**。作者示例单独跑，输出seed m_arrive，最终m_arrive/m_lens/m_order，日志见bfr-author-toy.txt；没有接收gold_answer，禁网络/子进程。此成功只证明官方demo在所审计fallback依赖下可执行。

可行后续：S完整系统明确构建/在线内容来源账本并将所有候选重排正文读取计费；或实现真正代理化的L版本并另命名，作者机制差异和原样例都核验。若必须使用在线未计费全lookup则只能非严格同K另表。不得为了“强基线已接入”的结论降低权限标准。

## 准入判定

五基础方法：开发功能、访问账本、凭据、重复性通过；正式准入仍依赖整体规则/参数和真实数据验收。
IRCoT：适配器可审阅、缺真实生成器，开发模型复现BLOCKED。
BFR：作者原demo通过；本平台严格K准入BLOCKED。
其他训练/图系统：来源/条件核查完成到表中范围，未运行，不能称复现成功。

本轮没有建立足以支持论文胜出声明的完整强基线比较。保留全部强候选及明确阻塞，不以五个便宜基础方法替代它们。

## 来源

[1] https://aclanthology.org/2023.acl-long.557/ （PDF §3/4）
[2] https://aclanthology.org/2024.emnlp-main.199/ （PDF Table2/§4）
[3] https://proceedings.mlr.press/v267/gutierrez25a.html 及 https://arxiv.org/html/2502.14802v2 （§3/Table4）
[4] https://arxiv.org/html/2610.09348v1 （§4/Table3/4）；https://github.com/LYF199903/BFR-An-Agent-Memory-Framework-for-Evidence-Reconstruction
[5] https://arxiv.org/html/2609.25913v2 （§1/6/7）；https://github.com/xiaoqi-7/GraphMemory
[6] https://www.sqlite.org/fts5.html#the_bm25_function
[7] https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf （公式1、k=60）
[8] https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.traversal.breadth_first_search.bfs_edges.html （BFS标准行为，不是本实现依赖）
[9] https://aclanthology.org/2021.naacl-main.363/ （Yadav2021，非AIR2020）
[10] https://proceedings.nips.cc/paper_files/paper/2021/hash/e8b1cbd05f6e6a358a81dee52493dd06-Abstract.html 与Baleen官方README

文献和源码核查不构成统计或模型运行验收；未核实的引用/代码入口保留待核实，不编造。
''')
with (DOC/'BASELINE_LITERATURE_AND_ADMISSION.md').open('a') as f:
 f.write('\n## 已核对代码版本\n\n|方法|仓库|提交|许可证|\n|---|---|---|---|\n')
 for s in source:
  if s.get('repo'):f.write('|'+ '|'.join([s['title'],s['repo'],s.get('commit') or '待核实',s.get('license','待核实')])+'|\n')
write('DEVELOPMENT_PILOT_REPORT.md',f'''
# 开发接入与复现检查报告

状态：DEVELOPMENT_ONLY。正式保留测试未访问，没有新方法胜负排名、p值或正式方法比较矩阵。

## 实际结果

- 46项unittest检查通过（原R3的26项保留，新增20项准备/基线/凭据检查），失败0、错误0。另2项旧指标函数回归通过，旧contract_lint退出0。
- 五真实算法 × 20开发案例 × K=4/8/16/32/64 × 两次独立运行 = **{summary['independent_runs']}次开发运行**；不是1000个独立任务。{summary['paired_identical_replays']}组同方法同任务同K重放的访问顺序、证明和日志哈希完全一致。
- 每次新建SQLite只读连接、Gate/方法状态，无跨K正文缓存；OS页缓存未清空，不声称严格冷启动。
- 每次验证：唯一打开ID≤K、候选⊆已开、证明来源⊆候选；正文只在获取阶段暴露；逐行哈希链与末端长度一致；提交证明有实际内容事件/跨度凭据；正反有效/事实最小分别核验。
- 共同结构化解析/组装器只使用C中已暴露事实，不读参考真值。评价器在提交后读取旧开发参考。Port不提供数据库/隐藏标签接口；Python反射不属于已证明的安全隔离。
- 参考与语料复用此前R3开发fixture，未生成正式数据。数据库SHA256：{summary['fixture_sha256']}。
- 实测总耗时{summary['elapsed_seconds']:.3f}秒；进程高水位RSS {summary['process_peak_rss_bytes']}字节（约{summary['process_peak_rss_bytes']/1024**2:.2f} MiB）。这是整进程高水位，不是逐方法峰值。逐次获取/组装耗时和检索次数保存在runs.json，无聚合胜负排行。
- 同一共享索引的构建成本沿用旧报告：数据+索引0.177338678秒、SQLite5390336字节；不能把共享构建重复算成每方法独立构建。正式目标/模型数据不同，需重新资源剖析。
- 外部模型调用0、费用0、GPU无；执行进程2CPU affinity、2GiB地址空间、CPU600秒；每阶段Gate120秒。本脚本批次600秒在run边界检查，不是独立墙钟杀进程监督器。输出本轮规模远低2GiB，未声称实时硬磁盘配额或真实OOM已验。

## 官方方法检查

BFR上游提交b55139dc1e4ea0e8aa817992af74d11955ecbfa8的examples/toy_bfr.py原样执行成功，5条作者开发示例记忆，无网络/模型。原始输出及耗时在bfr-author-toy.txt。使用作者声明的hashed BoW +本地TF-IDF fallback，不是其完整benchmark复现；未经过本平台K代理，**不得列同K公平通过**。

IRCoT真实模型未运行；新适配器在缺少真实生成器时抛MissingGenerator并被测试，未用固定句桩冒充模型。EfficientRAG/MDR/HippoRAG2/Baleen/EPGM均未运行，见文献准入表。

## 保留的首次与最终记录

pilot/为首轮1000次开发运行，未覆盖。复核发现多目标反驳不应机械将全部子目标反向，且独立核验的expected target应来自运行任务而非proof自报。因此pilot-final/重新执行相同开发清单：多目标负向标NEGATION_RULE_UNSPECIFIED、原子反向继续核验；目标检查使用明确任务目标。旧记录可追溯保留，不用新结果抹掉旧语义缺口。没有利用保留测试修改。

## 未覆盖与不能声称的内容

真实OS OOM/磁盘故障、未知污染依赖、完整L/D/S模型系统、自然语言事实识别/别名/时间、完整D01形式语言、任意大核心真值、统计区间覆盖率均未通过本轮验收。结构化开发背景与核心隔离，只能支持接口正确性，不能代表密集干扰上的方法泛化。

## 复查命令

```bash
PYTHONPATH=src python -m unittest discover -s tests/r3 -v
PYTHONPATH=src python scripts/contract_lint.py
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OPENBLAS_NUM_THREADS=2 python vendor/bfr/examples/toy_bfr.py
PYTHONPATH=src R3_FIXTURE_DIR=artifacts/reference-r3 PILOT_OUTPUT_DIR=artifacts/new-pilot python scripts/preparation_pilot.py
```

最后一条仅开发模式，输出目录必须新建；交付包提供reference-r3开发fixture。资源限制与禁网执行命令见scripts/development_checks.py；不要运行作者reproduce.sh（其可能自动调参/访问作者测试），本轮未运行该脚本。没有运行旧全套162项pytest：环境没有pytest，只运行了上述可执行检查。
''')
write('FORMAL_EXPERIMENT_READINESS.md',r'''
# 正式实验准入报告：候选准备完成，正式启动仍阻塞

这次交付完成了可审查的规则矩阵、数据/方法/统计/运行候选配置，以及五基础基线的真实开发接入；**不满足“全部规则验收且强论文基线同K准入完成”这一整体标准**，不能报告两个工作包全量闭合。

|状态|实际判断|证据|
|---|---|---|
|文档准备|已形成版本化可审批材料|本目录及configs/formal-preparation|
|适用规则全量符合性|未通过；结构开发契约部分通过|完整规则矩阵，含所有R00-R16/D01-D17/AP01-13|
|数据划分/参数正式批准|没有自动取得|候选1200/配额/种子/重复/主K均标待批，task_ids空|
|基础算法开发接入|5项通过开发检查|46单测、1000运行、500重放|
|强论文方法同权限准入|未完成|IRCoT缺模型；BFR原demo通过但全库扫描不满足L同K；其他条件见文献表|
|统计分析整体验收|未完成|公式/手算通过；区间校准及真实族定义/完整分析管线未验证|
|协议冻结/正式运行许可|均未设置|FORMAL_READINESS.json六门槛false，调用会拒绝|

## 已有与新增工作

旧R3的26项检查、2旧指标回归及100开发运行作为已存在证据保留，未重写旧验证器。新增20项针对性检查、真实基础基线和正文凭据、family配额/配对/清单门禁。旧代码89文件重新按远端blob读取校验；原源快照未覆盖。

## 集中阻塞清单（不重选已明确的A/B）

### 研究者需要定案的配置与取舍

- 本轮用户明确仍待正式批准的D01规则包、D13方案按原状态保留，不因“全部A”视为整体冻结。
- 样本配额/家族与语料计划、候选种子、重复次数、K16主要确认候选、主要比较与多重比较族。
- 最终模型/权重/提示/上下文/资源上限；当前开发包络不可直接升级正式模型资源许可。
- S原生系统在线暴露如何映射严格K；不能映射者另表，不删掉强系统，也不给免费读取特权。

### 可自行继续核实/实现的技术工作

- 实现目标多解释与原生时点/无界时间元数据，D01全规则语言与声明字典一致；明确合取反驳，不能擅自发明逻辑。
- 来源组/SC_visible与正反全辅指标、日志/污染局部完整性和调整分数链路。
- 真正模型条件下IRCoT/其他强方法原样例与平台适配核验；旧Spindle新版正文/规则适配另命名。
- 真值完整证书、family依赖与真实数据独立性；统计完整家族共用倍数分析与开发覆盖模拟。
- 真实故障和资源剖析：OS OOM、公共故障、冷启动/磁盘I/O、各模型独立峰值等。

### 需补原始资料/客观资源

- AP12的D02七项/D03四项/D04五项及D05-D08细化原题仍未找到，保留全部A，不重投、不编造。
- Git克隆认证不可用；已通过只读连接取89个必要源码/测试/接口文件。若要把本地提交进入正式远端历史，需要有效Git传输/推送通道并检查CI影响。
- 真实模型/训练权重在本环境不具备；本轮禁止大型下载、付费调用和GPU采购，未越界。

## 下一步真正需要发生的顺序

先按矩阵补齐明确技术缺口并取得缺失审批原文；同时一次审核候选参数和模型资源方案。随后完成至少一项最接近已发表方法的真实模型/公平准入，不以基础算法替代。用开发集完成全部规则/故障/统计验收，登记正式冻结指纹，再取得正式数据生成与实验启动授权。以上未完成前，不启动保留数据或正式矩阵。
''')
write('APPROVAL_DECISIONS_CANDIDATE.md',r'''
# 本轮可一次审核的候选决定（非重新投A/B）

1. **任务数量及split：**推荐承接011的1200候选和五层配额，总开发284/验证300/保留616。结构分布外仍0/16/48；完整family配额若不可达则阻塞而非拆族。理由是保留原困难目录及测试容量；风险是真值/标注和模型资源可能不够。备选按开发资源报告统一分期，不删困难类。正式条款候选：“按获批元数据家族完整分配，五层数量与来源版本在保留生成前冻结；不可达配额须重新报批。”
2. **种子及重复：**语料五种子2026102201—05、split20261023、算法13/17/29，确定性1次/随机3次。数字是本轮具体建议，非已批准。理由是分离随机来源；备选其他预固定值，不能按成绩挑。风险是种子数量不代表真实独立性。条款：“算法重复先任务内平均，所有计划种子含确认失败纳入；同family不跨split。”
3. **主要声明：**推荐保留原候选N10k/K16/非副本多路线结构层；机制SR_route_open_adjusted，系统SR_route_proof_adjusted，两声明同Holm族，pool为独立阶段诊断。其他K全曲线。风险是机制改进未必提高proof；备选预先指定另一主要K，不能看测试后换。条款：“最终K及比较族在测试前一次确定，open/pool/proof不混同。”
4. **统计数值配置：**10000次家族Bootstrap及100000次MC承接候选；统计种子20261022、95%百分位/线性分位和容差仍需技术核验及最终记录。风险少族退化/交换假设不成立。备选无p值、仅区间和描述，须预先声明。条款：“精确p=b/M，MC p=(b+1)/(B+1)，整族配对、固定层任务权重；软件通过不视为假设或覆盖率通过。”
5. **模型与公平接入：**建议IRCoT真实FLAN-T5系列作为优先L论文候选；模型large/base和实际revision/资源先测候选。保留EfficientRAG、HippoRAG2/BFR等强候选。BFR不接受未计费全库lookup进入L；S分表并补账本。风险是原生模型/权重与训练数据不可得；备选可复现同类强方法但须说明匹配原因，不能换成弱桩。未获模型/资源授权前不下载、不调用。
6. **正式资源：**本轮仅记录已授权开发范围，不提出冒称实测的正式阈值。正式模型安全包络应按真实硬件与阶段成本一次定案。基础CPU结果不保证模型可运行。

已选D01=B及所有A保持，不要求再回答；D01具体规则包/D13整体批准状态、缺失原件和正式参数分别登记，不自动改变。机器配置仍全部candidate，研究者批准后才可按批准范围更新状态。
''')
# Prevent drift from original primary metric and exact test names in generated documents.
for p in DOC.glob('*.md'):
 s=p.read_text().replace('机制分析报告SR_route_pool','机制主分析沿用SR_route_open_adjusted，SR_route_pool作为独立诊断').replace('test_23_s_summary_counts_only_visible','test_23_s_summary_counts_only_visible')
 p.write_text(s)
sp=json.loads((CFG/'STATISTICS_CANDIDATE.json').read_text());sp['primary_metric']={'mechanism':'SR_route_open_adjusted_positive','system':'SR_route_proof_adjusted_positive','pool':'separate_stage_diagnostic'};config('STATISTICS_CANDIDATE.json',sp)
print(json.dumps({'documents':sorted(p.name for p in DOC.glob('*.md')),'configs':sorted(p.name for p in CFG.glob('*.json')),'matrix_rows':len(rules),'status':'CANDIDATE_NOT_FROZEN'},ensure_ascii=False,indent=2))

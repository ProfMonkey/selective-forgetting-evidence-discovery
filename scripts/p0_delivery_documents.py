"""Create P0/P1 development evidence reports; never edits original protocol files."""
from pathlib import Path
import json,hashlib,platform,os,subprocess,importlib.metadata,time
ROOT=Path('.');D=Path('docs/p0-p1-20261023');C=Path('configs/p0-p1-20261023');A=Path('artifacts/p0-p1-20261023')
def write(p,obj):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2) if not isinstance(obj,str) else obj,encoding='utf-8')
def main():
 D.mkdir(exist_ok=True);C.mkdir(exist_ok=True)
 summary=json.loads((A/'integration-delivery/summary.json').read_text());stat=json.loads((A/'statistics-v1/report.json').read_text())
 source_hash=hashlib.sha256(''.join(str(p)+hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path('src/evidence_platform/protocol_r3').glob('*.py'))).encode()).hexdigest()
 prior='ca908a48a861ab704a4066fc06ebd39ddf9be9ec';remote='ba04e5cb3660da968fb8a667be2431a1ba9496d7'
 header='状态：仅开发验收与审批候选；不批准D01规则包、D13、正式参数或协议冻结。保留全部既有A/B，不编造AP12原题。\n\n'
 def doc(n,title,text):write(D/n,'# '+title+'\n\n'+header+text+'\n')
 doc('01_FIX_REPORT.md','P0-01 三类修复与边界','''## 真实反例先于修复
`artifacts/p0-p1-20261023/pre-fix-regressions.txt`记录67项检查中3项失败：unknown目标被已知区间覆盖；两条timeless占位区间不交导致合法组合失败；缺封存证据仍默认可信。修复后同一回归保留并通过。没有删掉失败日志。

## 时间
core.Fact.covers拒绝unknown目标，timeless占位规范为[0,1)而不参与有效期交集；combine中双timeless保持timeless。显式无界区间用None表示边界，只有time_codec.fact_fields(kind='unbounded')可将输入缺边界解释为无界，普通interval缺边界拒绝。不可将未知结束时间推成永久。
instant与calendar_date是公开输入编码，进入规范推理域后为UTC秒级左闭右开区间；时点为[t,t+1)，日期按本地午夜至次日午夜，保留原始输入由调用配置负责。DST不确定/不存在必须拒绝，允许显式fold。相邻区间只在Rules.interval_coverage授权时拼接。情境/极性/关系类型约束保留。
推理器、独立标量oracle和证明核验器分别增加手算预期断言；不是仅要求三者彼此一致。规则版本改为development-typed-rules-2-timefix，旧结果不改写。自由文本时间解析仍未实现；未知目标保守BLOCKED，不发明存在量词时间解释。

## 封存
score_run默认不再信任封存。新增RunnerWitness，由运行器持有Ed25519私钥，方法Port不拿密钥。封存绑定run/task/method/config/protocol/data、阶段、事件计数和哈希、来源暴露事件指纹。独立公钥注册表用于持久日志复核；不能相信方法附送的自签公钥。缺失、伪造、异运行、截尾和篡改均检查。阶段二损坏保留独立封存的阶段一；阶段一污染使下游无效。
这是合作式Python运行器的证据认证，不是恶意同进程反射/任意文件读写的安全沙箱，也不保证硬盘fsync/断电恢复。

## 来源
SC_id公式与参考U保持原样。SC_visible在多来源记录中改用独立固定的fact-source-attribution-1证书，以(mid,fact_key)->来源组确定实际可见归属；证书hash须由受信标注清单预先钉住。无证书且记录只有单来源组时归属唯一；多来源缺失或不可信归属时可见指标NA，不删除来源组掩盖问题。
例：合并记录涉及G1/G2，a来自G1、z来自G2，只见a且E_ref={a}，SC_id=1而SC_visible=1/2。不是把整条记录G2也奖励给a。候选只计保留内容；proof只计实际提交且符合相应最小性的来源。来源替换不改事实路线。该证书实现限可信结构化标注，任意自然语言摘要蕴含仍未验收。

## 证据
新增测试见test_p0_regressions.py、test_p0_conformance.py；最终汇总unit-delivery.txt（98项）。真实受限Python MemoryError两案例重跑保留在real-memory-faults-v2，不能称宿主OOM-kill/CUDA OOM通过。
''')
 rules=[]
 starts=[('R00','018','024'),('R01','024','030'),('R02','030','036'),('R03','036','042'),('R04','042','048'),('R05','048','054'),('R06','054','060'),('R07','060','066'),('R08','066','072'),('R09','072','078'),('R10','078','084'),('R11','084','090'),('R12','090','096'),('R13','096','102'),('R14','102','108'),('R15','108','114'),('R16','114','120')]
 names=['版本','显式单调','合取','类型传递','逆关系','必要别名','类型转换','时点','区间','未知时间','非空根基','循环','正反分离','歧义','记录最小','两种最小','来源链']
 for (rid,a,b),name in zip(starts,names):
  status='BLOCKED' if rid=='R00' else 'PARTIAL' if rid in ('R12','R13','R16') else 'PASS'
  scope='正式公开冻结未发生；开发指纹检查通过' if rid=='R00' else '原子正反/冲突通过；合取反驳无已批准完整语义' if rid=='R12' else '明确歧义状态与保守拒绝通过；自由文本解释集合未实现' if rid=='R13' else '结构化直接正文跨度通过；一般S摘要来源链未完成' if rid=='R16' else '限定显式结构化开发语义通过；不是规则包正式批准'
  rules.append({'rule_id':'D01-'+rid,'source':f'evidence/protocols/014.txt P{a}至P{int(b)-1:03d}','name':name,'approval':'D01=B; 规则包待正式批准','technical_status':status,'test':'tests/r3/test_p0_conformance.py::D01Acceptance.'+next(n.name for cls in __import__('ast').parse(Path('tests/r3/test_p0_conformance.py').read_text()).body if isinstance(cls,__import__('ast').ClassDef) and cls.name=='D01Acceptance' for n in cls.body if isinstance(n,__import__('ast').FunctionDef) and n.name.startswith('test_'+rid+'_')),'scope':scope})
 write(C/'D01_CONFORMANCE.json',rules)
 table='|规则|原文定位|技术状态|实现与边界|\n|---|---|---|---|\n'+''.join(f"|{r['rule_id']}|{r['source'].split('014.txt ')[1]}|{r['technical_status']}|{r['scope']}|\n" for r in rules)
 doc('02_D01_CONFORMANCE.md','P0-02 R00及R01—R16逐条验收',table+'''\n完整原文保留在evidence/protocols/014.txt；015衔接与016-r3不得用本表摘要替换。每条正反例在D01Acceptance同编号测试，源码core.py/oracle.py/evaluation.py/receipts.py，时间补time_codec.py，R13状态support_state与pipeline保守门禁。JSON表给出完整测试方法名；Markdown表是规则定位摘要。

计数：16条实质规则中13条在限定结构化域技术PASS，R12/R13/R16三条PARTIAL；R00治理BLOCKED。因此D01整体PARTIAL，不得说全16条完整正式通过。R00只检查指纹不等于已履行冻结；R12不能将所有合取项翻转后当反驳；R13不能事后选最有利解释；R16不能用已通过JSON正文凭据替代任意摘要来源核验。
''')
 doc('03_INTEGRATION_REPORT.md','P0-03 实际端到端开发验收',f'''新增pipeline.execute统一搜索Port、暴露Gate、候选封存、共同组装器、显式proof提交、内容receipts、独立核验、正反ER/SR、SC来源指标、分阶段raw/adjusted以及持久化events/report。方法只接收PublicInput与Port，不接收reference。运行器评估阶段另读真值。

最终运行{summary['runs']}条：5基础方法×20历史开发案例×5档K，复用原10,000记录开发SQLite，SHA256 {summary['data_hash']}。总耗时{summary['elapsed_seconds']:.3f}秒，整个开发进程高水位RSS {summary['rss_high_water_bytes']}字节，失败0。这里没有比较谁赢，也没有论文显著性结论。此前v1/v2原始日志保留。

每次运行保存JSONL、完整proof、前提跨度凭据、独立公钥与签名checkpoint、运行配置身份、source/route/fact指标及阶段状态。checkpoints的信任根另由运行器registry保存；不能从被测方法拿公钥自证。replay脚本逐份验证落盘日志、报告哈希、签名、实际配置、目标与K账本，重新核验363套证明并从原始暴露事实独立重算每个ER/SR/SC值。错误访问、组装失败、篡改日志的集成单测证明不能凭修改汇总数字拿分。

目前覆盖L层5项结构化基础候选，旧Direct/Association/Recursive/Spindle没有冒名改造成新协议方法；IRCoT缺模型，S系统未完整迁移，所以“全平台所有候选”仍PARTIAL。原始上游验证器文件未改；protocol_r3发展版时间语义明确升版本，新旧结果分开，不追溯重算旧分数。
''')
 doc('04_BASELINE_RESEARCH.md','P0-04 强竞争基线核查','''本轮重新读取6个官方仓库固定提交README，完整响应与hash见evidence/P0_BASELINE_READS_20261023.json；此前关键实现与LICENSE审计继续保留evidence/BASELINE_SOURCE_AUDIT.json及BFR_SOURCES.json。不可把README条件核查说成模型运行。

|方法|发表/官方来源|固定提交|真实依赖及本轮结论|
|---|---|---|---|
|IRCoT|Trivedi等 ACL2023；https://aclanthology.org/2023.acl-long.557/|3c1820f698eea5eeddb4fba3c56b64c961e063e4|Apache-2.0；Flan-T5或OpenAI生成器、原生Elasticsearch；缺框架/模型，BLOCKED|
|Baleen|Khattab等 NeurIPS2021；https://arxiv.org/abs/2101.00436|936c50540ce92d307a5d612c745fc046575285fa|MIT；ColBERT子模块、检索/condensing checkpoint；README标8GB压缩，未下载，BLOCKED|
|EfficientRAG|Zhuang等 EMNLP2024；https://aclanthology.org/2024.emnlp-main.199/|47c38cf88a35a18aa3f1864836acd5cffb314992|MIT；PyTorch、Contriever/DeBERTa、训练checkpoint；数据构建示例有LLaMA调用，不能误说每轮都需大模型，BLOCKED|
|MDR|Xiong等 ICLR2021；facebookresearch/multihop_dense_retrieval|62eb2427e36a648a927c6e39bb4c748796f7b366|实际LICENSE CC-BY-NC-4.0；预训练dense检索checkpoint、向量语料，BLOCKED|
|HippoRAG2|Gutiérrez等 ICML2025；https://proceedings.mlr.press/v267/gutierrez25a.html|d5c8329422e0a0b834a15874545cb6a74b4f9b26|MIT；OpenIE、embedding、在线LLM、PPR；全库S预处理与L分表，BLOCKED|
|BFR|Li等 arXiv:2610.09348v1；未核实同行评审发表|b55139dc1e4ea0e8aa817992af74d11955ecbfa8|MIT；官方无模型fallback示例可执行；全库概念化/lookup越过L权限，严格K BLOCKED|

官方库依次为StonyBrookNLP/ircot、stanford-futuredata/Baleen、NIL-zhuang/EfficientRAG-official、facebookresearch/multihop_dense_retrieval、OSU-NLP-Group/HippoRAG、LYF199903/BFR-An-Agent-Memory-Framework-for-Evidence-Reconstruction。公开论文的QA/段落召回不能直接解释成本研究全部路线SR。IRCoT/训练型迭代检索/多跳dense都保留为强候选，不因为运行困难替换为BFS。BFR是相关预印本，不满足“已发表强基线”自身门槛。

优先推进IRCoT已有公开Flan-T5配置与已写适配接口，次选MDR的真实checkpoint；这不是最强排名。最小资源申请应先批准指定权重与依赖下载，在固定开发任务单进程测量后才定正式资源；不直接购买服务器或扩大现有内存保护线。
''')
 doc('05_BASELINE_REPRODUCTION.md','P0-04 原生运行、接入和阻塞证据','''本轮实际执行官方BFR toy_bfr.py，返回BFR-MV、seed m_arrive，final m_arrive/m_lens/m_order，日志artifacts/p0-p1-20261023/bfr-native-example.txt；作者vendor源码未改。默认hashed-BoW与本地检索fallback，无真实神经模型，不复现作者论文指标。

preflight实际检测torch/transformers/sentence_transformers均不存在，标准HF模型缓存为空；IRCoT适配器实际调用拒绝BLOCKED_REAL_GENERATOR_REQUIRED，日志baseline-preflight.json。只验证拒绝不是假生成器，原生IRCoT没有启动，不能称失败运行或复现成功。

Baleen原生8GB压缩checkpoint下载超出本轮模型下载授权；MDR/EfficientRAG同样缺真实权重与torch；HippoRAG2缺embedding/OpenIE/LLM端点。逐个读官方配置后继续检查了其他候选，没有因IRCoT阻塞就停止。未安装重型环境、未收费调用、未下载模型。

严格同K适配：现有IRCoTLAdapter保持真实下一句生成接口，无默认假模型，SQLite/提示/停止策略差异已登记。BFR若给全库将免费读正文，若只给预先取出的K条则改变从全库补证核心，故没有制造这样的“公平成功”。非严格K完整系统报告可以另层设计，但不能直接加入机制主比较。

明确结论：本轮新增强已发表方法的成功复现数=0；公平准入数=0。原生运行不是已尝试失败，而是前置资源审查阻塞后NOT_RUN。强基线工作包BLOCKED，保留真实可运行基础方法与BFR官方demo，不用它们替代强准入。
''')
 doc('06_FAIRNESS_AUDIT.md','权限与公平性开发审计','''5基础方法本轮均通过同一Port/Gate/pipeline，L层共享SQLite FTS5检索仅ID与分数，正文逐来源计K，阶段二禁止新增正文/检索，候选属于已打开集合，证明来自候选实际暴露事实。每个K从零启动。参考真值仅在方法结束后交独立评价路径，不进入搜索接口。

共同开发限制沿既有包络：地址空间2GiB、CPU两核、单进程并发1、CPU批次600秒、每阶段120秒、结果目录2GiB监测。现有Gate调用偏移1000、单页≤100、查询Port200及方法原生page20等分别记录；它们是保护/原生截断，不能宣称搜完全库。实际stop码和计数逐run报告。墙钟外部硬监督/磁盘硬配额与恶意进程隔离不在本轮通过范围。

L机制与S完整系统禁止混表。全库图/embedding/OpenIE必须单列构建/来源/模型/存储；正文型在线内容仍须账本。D层相同向量服务才可作同权限机制比较。BFR全库扫描不能免费隐藏；保留同K准入阻塞。来源组是fixture标注，不声称真实独立证人；新证书需要受信来源标注，不让方法自造。

公平性结论：5基础方法的结构化合作式L开发链路PASS；强论文基线、原生旧四方法、S系统的完整公平性未验收，整体PARTIAL。
''')
 doc('07_DATA_SPLIT_PLAN.md','P1-05 数据划分候选与依赖隔离','''沿用configs/formal-preparation/DATA_SPLIT_MANIFEST.json，N10,000，K4/8/16/32/64。1200任务为候选，按五层现有配额汇总dev284/val300/heldout616，非已生成、非已批准；split_seed20261023、生成/算法/统计种子各自命名空间保留。不能用简单25/25/50比例无声替换已有分层任务配额；精确配额不可行时阻塞，不拆家族凑数。

新增preparation.dependency_components在设计元数据上，对原family/core/source_event/depends_on做传递连通分量，再交现有整族划分器。缺失依赖或跨层冲突拒绝，划分后validate_no_leak检查家族与corpus不能跨split。无需任务成绩，不查看保留结果。

本轮复用的是历史20开发案例/10k库，没有生成正式1200任务、validation或heldout。完整真值仅限公开有限规则+穷举小核心+背景隔离证书，截断保留不完整标记不混完整主分母；真实/公开自然语言标注不能默认穷尽所有路线。

待批准：最终总数、配额、family设计与语料区组、生成与split种子、方法重复。待技术验收：完整任务元数据目录、全量依赖图、各层真值及公开数据修订/许可证。缺这些时formal task_ids仍为空，不能生成假正式清单。
''')
 configs=[]
 for p in sorted(Path('configs/formal-preparation').glob('*.json')):
  obj=json.loads(p.read_text())
  if 'implementation_source_hash' in obj:
   obj['previous_implementation_source_hash']=obj['implementation_source_hash'];obj['implementation_source_hash']=source_hash
   obj['version']='candidate-p0-p1-20261023';obj['integration_entry']='protocol_r3.pipeline.execute';write(C/p.name,obj);configs.append(p.name)
 write(C/'METHOD_BUILD_FINGERPRINT.json',{'source_hash':source_hash,'files':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path('src/evidence_platform/protocol_r3').glob('*.py'))},'prior_local_commit':prior,'upstream_snapshot':remote,'status':'DEVELOPMENT_CANDIDATE_NOT_FROZEN'})
 doc('08_METHOD_CONFIGS.md','P1-05 方法配置与版本','''新版本候选配置在configs/p0-p1-20261023/，原configs/formal-preparation保留，不覆盖此前运行身份。五基础方法使用pipeline.execute、公开typed规则v2时间修复、统一组装器/核验器；源码hash文件列全模块SHA256，不能用新的指纹冒充历史旧运行配置。原生算法未改，评估与运行链路版本变化明确披露。

IRCoT继续沿原ircot_l_candidate.json：模型google/flan-t5-large是候选，revision/权重/tokenizer缺失，温度0/context2048/output128/step10/perstep2等只是待审批开发候选，不叫作者原生配置已复现。原提示与SQLite替代Elasticsearch差异必须复核；不能用latest，也不能把model_revision=null配置放行。

原四方法文件保留，不因名字相同自动具备typed新接口资格。正式方法名单、模型/权重/提示/解析/资源/停止/随机重复都要形成最终身份；目前仅有5基础开发候选配置可运行，不足论文主比较。
''')
 rates='\n'.join(f"- {x['scenario']}：{x['covered']}/100={x['coverage']:.0%}，二项Wilson区间{x['coverage_binomial_wilson95']}。" for x in stat['scenarios'])
 doc('09_STATISTICAL_PLAN.md','P1-05 统计实现与覆盖模拟','''承接原STATISTICAL_ANALYSIS_PLAN.md及STATISTICS_CANDIDATE.json，不改主指标SR、辅助ER/来源覆盖或既定A/B。机制SR_open与端到端SR_proof分列。主要K16仍候选，五K全报告；主方法/对照/比较族未定，claim_registry仍空，不做方法胜负检验。

任务内预定种子平均后方法配对；家族整体捆绑所有任务、方法、K与重复。层内抽家族，层统计按冻结任务权重α_h=n_h/n组合，不能重采样任务占比。新增手算：h1家族a1任务d1、b3任务d0；h2家族c2任务d0、d4任务d1，原宏均值0.5；抽a两次、c两次时，固定权重结果0.4，不是按抽后6任务池化的1/3。

双侧|T|，整族符号交换；精确b/2^G、MC(b+1)/(B+1)，交换对称假设不能因均值0自动成立。精确手算两家族差.2/.4，2/4=.5；1000次MC实际b=511，p=512/1001。Holm保留原比较族规则。

实际做3种已知零均值、家族相关的有界对称DGP，各100组数据、每组1000次Bootstrap（仅开发计算设置，不替代正式10000次候选），95%百分位区间：
'''+rates+'''

完整随机实现/逐组区间见p0_statistics_simulation.py和statistics-v1/report.json。模拟目标是重复家族超总体零均值，不冒充对固定已知有限任务均值的“普适95%保证”；族大小不均/少家族风险不可隐藏。100组误差很大，未预设验收阈值，不能把91/93%称已达到95%。少家族76%提供反例。结论为开发诊断已执行、正式校准仍PARTIAL，不能擅自改Bootstrap定义或自动选择更好看的方案。

正式候选仍B_boot10000、MC100000、95%、seed20261022、exact≤20家族、线性分位与1e-12容差待定案。未知NA报识别界，不完整真值不混主召回；确认方法失败adjusted0留分母，基础设施整窗重排，首次失败保留。FPR未知不记0，按原n/f/u界。
''')
 env={'python':platform.python_version(),'platform':platform.platform(),'processor':platform.processor(),'affinity_cpus':len(os.sched_getaffinity(0)),'packages':{x:importlib.metadata.version(x) for x in ('cryptography','numpy','scikit-learn')},'source_hash':source_hash}
 for name,path in [('cgroup_memory_max','/sys/fs/cgroup/memory.max'),('cgroup_cpu_max','/sys/fs/cgroup/cpu.max')]:
  if Path(path).exists():env[name]=Path(path).read_text().strip()
 env['result_directory_bytes']=sum(p.stat().st_size for p in A.rglob('*') if p.is_file());write(C/'ENVIRONMENT.json',env)
 doc('10_RESOURCE_PROFILE.md','P1-05 开发资源及未批准阈值',f'''本轮沿用R3验收报告中明确记载的开发安全包络：单进程、2核、2GiB地址空间、每阶段120秒、CPU批次600秒、输出目录2GiB监测；不使用GPU/模型服务。脚本development_checks设置CPU affinity、RLIMIT_AS/CPU、禁网络/子进程。MemoryError试验以父监督15秒/子CPU10秒/64MiB地址空间故障刺激单独顺序执行，低于原内存上限，不是新正式阈值。

最终500运行测量：{summary['elapsed_seconds']:.3f}秒，进程RSS高水位{summary['rss_high_water_bytes']}字节。复用索引存储5,390,336字节，原R3生成/索引0.177秒、真值0.369秒为历史测量，不说本轮重新构建测量；本轮原库hash不变。OS页缓存未清空，不宣称冷启动。资源JSON记录环境/cgroup、依赖与结果目录体积；没有把address-space上限当RSS硬限，也没有把周期磁盘监测当硬配额。

报告一次性I、在线Q和可选T={{1,10,100,1000}}的I/T+Q，单位分别计算；不能以摊销抹掉构建峰值。生成/真值/索引维护、磁盘I/O冷缓存、并发和模型独立峰值仍须模型可用后剖析，不拿结构化秒级运行外推。

100k与1m各自待批准资源门槛与任务清单，先开发资源测量再分别准入，不看保留成绩筛方法/扩规模。本轮未扩规模，也未擅定正式阈值。
''')
 base=json.loads(Path('configs/formal-preparation/RUN_MANIFEST.json').read_text());base.update(version='p0-p1-run-candidate-20261023',formal_runs=[],runner='protocol_r3.pipeline.execute (development only)',source_hash=source_hash,task_catalog_status='BLOCKED_FINAL_CATALOG_NOT_GENERATED',trusted_witness_registry='runner registry, separate from method outputs',evaluation_version='typed-rules-2-timefix / source-coverage-0.2 / stage-reliability-0.2',development_evidence='artifacts/p0-p1-20261023/integration-delivery')
 write(C/'11_RUN_MANIFEST.json',base)
 doc('12_FORMAL_READINESS.md','正式实验准入门禁','''|门禁|状态|原因|
|---|---|---|
|P0-01三类已知反例修复|PASS（结构化合作式开发范围）|回归失败先保存，修复后通过；复杂自然语言/安全沙箱不在声明内|
|P0-02全部16规则完整验收|PARTIAL|13条结构化技术PASS，R12/R13/R16尚缺完整语义/实现；R00未冻结|
|P0-03全候选端到端|PARTIAL|5基础方法500条通过；强基线、旧四方法与S系统尚未全部迁移|
|P0-04已发表强方法公平准入|BLOCKED|无真实权重/模型框架，BFR demo不等于严格K强基线|
|P1-05正式准备|PARTIAL|候选文档、配置、统计模拟与清单已具备审阅内容；正式样本/参数/方法/校准未闭合|

可以开始有明确缺口的候选方案审查；不能将这称为所有技术条件完成后的最终冻结审批。旧FORMAL_READINESS六个门禁仍false，未改为true。

须研究者定案：D01规则包与未决语义（合取反驳/解释目标/一般S凭据），D13正式阶段方案，最终任务数/分层/split/种子/重复、K16确认声明、主要对照与比较族、模型/权重/提示/正式资源。AP12原题仍追溯，不重复选择已确定A/B。

最小客观模型请求：允许下载指定论文原生Flan-T5配置及依赖/固定revision用于非付费开发复现；先报告精确下载大小和CPU/RAM测量，超过现有安全包络另批。备选是用户提供已存在的兼容权重或已授权模型服务；本轮不擅自安装/收费。若仍不能准入，MDR真实checkpoint是下一技术候选，不换成假模型。

必须完成的开发验收：剩余D01与S内容来源、各正式方法同代理集成、真实强基线原生/适配双验证、实际家族目录真值/依赖审计、统计覆盖风险处置与最终身份指纹；然后研究者批准整体冻结与正式数据/实验启动，二者不能由测试通过自动代替。
''')
 doc('13_FINAL_DELIVERY.md','P0全部修复与P1准备：真实交付摘要','''完成三类已知技术问题修复、逐条D01结构化验收、统一开发运行器、500条新链路开发运行及逐份指标重算、统计开发模拟与强基线资源核查。没有完成强论文模型复现，也没有完成所有候选平台迁移，不能宣称五包全通过。详细状态见12，计数与测试日志见验收证据。

运行命令（每次使用新输出路径，保留首次失败）：
```bash
python scripts/development_checks.py unit --output artifacts/unique/unit.txt
python scripts/development_checks.py p0-integration --output artifacts/unique/integration
python scripts/development_checks.py p0-statistics --output artifacts/unique/statistics
python scripts/reliability_fault_pilot.py --output artifacts/unique/memory-faults
python scripts/development_checks.py bfr-example --output artifacts/unique/bfr.txt
python scripts/p0_replay.py --directory artifacts/p0-p1-20261023/integration-delivery
```
不要重用现有目录；p0_baseline_preflight的证据输出默认唯一，本次已有输出不应覆盖。统计无显著性胜负结论；基础方法无强基线复现身份。

本地来源父提交ca908a48a861ab704a4066fc06ebd39ddf9be9ec，上游核对ba04e5cb3660da968fb8a667be2431a1ba9496d7。远端10分支/7草稿PR本轮只读；已有ZIP三个关键源码与父提交逐字hash一致。当地Git是快照导入历史，不伪称完整上游克隆；最终新提交写在交付包VERSION.json。不推送、不触发CI、不改可见性、不碰旧仓库。

正式实验是否可启动：否。是否有真实公平强论文基线：否。已知反例修复PASS；其余四包PARTIAL/BLOCKED，明确保留科研真实性。
''')
 write(D/'README.md','# P0–P1交付索引\n\n先读13与12，再按01—11查实现、原始证据和候选配置。原016、既有协议与此前日志均保留。\n')
 print('wrote',len(list(D.glob('*.md'))))
if __name__=='__main__':main()

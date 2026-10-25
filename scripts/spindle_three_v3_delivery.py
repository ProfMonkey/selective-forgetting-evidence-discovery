"""Build reports from verified results; never change methods or selection criteria."""
from pathlib import Path
import json,csv,hashlib,zipfile,subprocess,platform,statistics,datetime,collections,shutil
R=Path(__file__).resolve().parents[1];A=R/'artifacts/spindle-three-v3-20261026';D=R/'docs/spindle-three-v3-20261026'

def main():
    groups=json.loads((A/'AGGREGATE.json').read_text());decision=json.loads((A/'DEV_DECISION.json').read_text());account=json.loads((A/'ACCOUNTING.json').read_text())
    get=lambda m,k:next(g for g in groups if g['method']==m and g['K']==k and g['scope']=='all')
    plan=json.loads((R/'configs/spindle-three-v3-20261026/FROZEN_PLAN.json').read_text());methods=plan['methods']
    all_resources=[]
    for p in sorted((A/'raw').glob('*.zip')):
        with zipfile.ZipFile(p) as z:all_resources.append(json.loads(z.read('RESOURCE.json')))
    assert len(all_resources)==240
    (A/'COMPLETE_FAMILY_RESOURCES.json').write_text(json.dumps(all_resources,indent=2))
    resource={'workers':8,'main_families':240,'worker_process_high_water_mark_bytes_min':min(r['worker_process_peak_rss_bytes'] for r in all_resources),'worker_process_high_water_mark_bytes_max':max(r['worker_process_peak_rss_bytes'] for r in all_resources),'family_duration_seconds_sum':sum(r['seconds'] for r in all_resources),'family_duration_seconds_max':max(r['seconds'] for r in all_resources),'scope':'worker lifetime high water RSS, not method-isolated per-cell RSS; elapsed includes trace/log/delivery/replay','index_preprocessing':'reused immutable existing indices; historical construction cost not remeasured, not claimed zero','new_policy_offline_preprocessing':'none; online graph/SCC cost included','tail_overlap':'first extra reproduction batch overlapped matrix tail; retain, exclude scientific denominators; timings not isolated benchmarks','hardware':dict(platform=platform.platform(),python=platform.python_version(),machine=platform.machine()),'concurrent_reproduction_validation':'final preregistered180 repeats performed after matrix; earlier180 extra repeats retained separately'}
    (A/'RESOURCE_SUMMARY.json').write_text(json.dumps(resource,indent=2))
    b='spindle_boundary_priority_v3';v='spindle_rank_aware_v1';rank='rank_best'
    text=['# 纺锤体三个独立调度假设：开发实验报告\n\n日期：2026-10-26（研究者时区）。仅development探索；不宣称正式确认、普遍胜出或达到投稿标准。\n\n']
    text.append('## 结果与开发选择\n\n六种配置、720个任务、五档K，共计划21,600单元；实际21,570次，30个未知时间不适用；0缺失、0重复，全部实际运行的两个阶段均COMPLETED，全部经过独立签名日志与指标重放。正例SR/ER分母503任务；访问/查询/耗时分母719适用任务。240家族是聚类单位，720变体不是720独立家族。\n\n')
    text.append('|方法|K4 SR|K8 SR|K16 SR|K32 SR|K64 SR|\n|---|---:|---:|---:|---:|---:|\n')
    for m in methods:text.append('|'+m+'|'+ '|'.join(f"{get(m,k)['SR']*100:.3f}%" for k in plan['K'])+'|\n')
    text.append(f"\n按运行前标准，选出 **{decision['selected']}** 作为值得进入新的独立确认实验的开发候选。边界版相对v1：K4 +{100*(get(b,4)['SR']-get(v,4)['SR']):.3f}、K8 +{100*(get(b,8)['SR']-get(v,8)['SR']):.3f}、K16 +{100*(get(b,16)['SR']-get(v,16)['SR']):.3f}个百分点。K16相对Rank-best仅+{100*(get(b,16)['SR']-get(rank,16)['SR']):.3f}个百分点，不是压倒性优势。所有版本在K32/64饱和，不能据此断言等效。\n")
    text.append('\n## 三项假设分别判断\n\n1. **边界优先：开发判据通过。** 只在合法观察图的方向边界增加RRF贡献，保留原公平轮。通过SCC压缩处理alias和环；这属于本轮运行前写明的实施补足，不冒充既有正式协议已定义的规则。搜索前沿不是证明，不授权新的传递性。\n2. **半预算后强化候选消费分支：不通过。** K16下降2.618个百分点，K8下降2.396个百分点，最差分层下降约24.011个百分点。消费过候选不等于仍值得深入；实际退化支持放弃该固定启发式，尚不能证明所有自适应深入都无效。\n3. **两名候选窗口：不通过。** K16下降0.594个百分点，K4下降4.414、K8下降8.325个百分点，最差分层约下降44.815个百分点。窗口可能阻断跨查询的低排名共享候选融合，低排名alias可能更晚出现；具体轨迹在CASES.md，不能把相关性当已验证因果。\n\n三个组件没有组合、调参、重新定义标准；保留v1及所有旧版本。\n')
    text.append('\n## 指标语义与证明质量\n\n表中SR承接旧轮的可靠性调整后SR_route_open（搜索阶段完整参考路线覆盖），ER为ER_fact_open；不把事实数当路线数。SR_route_proof、实际证明成功率、正反指标、来源覆盖均保留在原始report和任务CSV中，不能由评估器补证明。方法共享已有的阶段二组装程序，核验器只核验实际提交。\n\n')
    text.append('|方法|K16 ER|K16证明路线覆盖|K16至少一套正向证明成功率|平均打开|平均查询|平均流水线秒|\n|---|---:|---:|---:|---:|---:|---:|\n')
    for m in methods:
        x=get(m,16);text.append(f"|{m}|{x['ER']:.6f}|{x['proof_SR']:.6f}|{x['proof_success']:.6f}|{x['opened']:.3f}|{x['queries']:.3f}|{x['pipeline_seconds']:.5f}|\n")
    text.append('\n各方法无正向参考支持任务上的正向误提交均为0。所有实际提交均有效且事实前提最小；仍存在记录支持不最小的来源分配质量项，详见PROOF_AND_FAILURE_AUDIT.json，不能称所有来源组合都最小，也不能将它混成多余事实获得路线分。事实最小性、记录最小性和SR/ER规则未改变。\n')
    text.append('\n## 配对与分层结果\n\n边界版K16相对v1：6任务提高、1任务下降、496相同；相对Rank-best：17提高、20下降、466相同。胜负任务数与宏平均SR不是同一指标，部分路线收益幅度不同。K16 variant0、variant1与对照相同，主要变化在variant2；其同时包含alias和相似干扰，不能单独归因于alias。所有stratum×variant、独立标记的alias/inverse/多事实/副本/时间变化、路线数量分层见SUMMARY_RESULTS.csv。\n\n')
    text.append('|方法|variant2 K16 SR|variant2 K16 ER|\n|---|---:|---:|\n')
    for m in [v,rank,b]:
        x=next(g for g in groups if g['method']==m and g['K']==16 and g['scope']=='variant' and g['variant']==2);text.append(f"|{m}|{x['SR']:.6f}|{x['ER']:.6f}|\n")
    text.append('\n边界版ER仍低于Rank-best；SR小幅超过不等于所有指标和任务均更好。三项新策略每档K的最终打开数都与v1相同，本轮改善的是访问顺序与固定预算内覆盖，不是找齐后主动停止。\n\n## 描述性Bootstrap\n\n使用运行前固定的10,000次、seed2026102601：按stratum内家族重采样，整家族所有变体/方法/K配对；层内先计算抽样任务宏平均，再以原始完整正例任务权重固定组合。保留零正例任务的独立负例报告，不把其SR写成0。非IID作者家族、多轮开发和候选选择意味着区间不是独立确认性证据，也不声明覆盖率已校准；未输出确认性p值。\n\n')
    text.append('|边界版K16对照|SR差值（百分点）|描述性区间（百分点）|\n|---|---:|---|\n')
    for q in csv.DictReader(open(A/'BOOTSTRAP_DESCRIPTIVE.csv')):
        if q['method']==b and q['K']=='16':text.append(f"|{q['control']}|{float(q['delta_SR'])*100:.3f}|[{float(q['lower'])*100:.3f}, {float(q['upper'])*100:.3f}]|\n")
    text.append('\n相对Rank-best的区间跨0；不能宣称已经证明稳定超过强对照。\n\n## 成本与验证\n\n边界版K16平均正文打开与v1均13.715，查询约11.033对11.036；Rank-best约13.933正文、12.503查询。边界版平均流水线时间高于v1及Rank-best，存在额外图处理与日志开销；共享8进程、缓存和尾部额外复跑使这些时间不适合隔离速度结论。每个worker的RSS是进程累计高水位，不是每方法峰值。既有索引重用，历史生成与索引成本没有重新测量，不宣称为0。\n\n- 新增31项测试；全套488项通过。首次全套487通过/1失败是项目元数据未安装，修复安装后原测试及全套通过，原失败日志保留。\n- 10,800对照单元（含15个NA）的SR/ER/证明SR、打开数、查询数与上一轮完全一致。\n- 全部10,785次新策略运行、122,766次选择由独立实现重新构建；使用NetworkX SCC核对观察边界，复算RRF/公平/候选窗口/服务记账；3,595个focus运行的前半预算访问序列与v1完全一致。\n- 主矩阵后预选2家族180单元重跑，实际候选、实际证明、指标、访问预算和查询数全部一致。\n- 首家族90冒烟和误提前启动的180额外复跑另存，不计入主比较；加上正式顺序的180复跑，总物理执行22,020次，仍不是22,020独立样本。\n- 所有预算/访问账本、日志终止签名与实际提交均沿用原独立重放；没有保留集新方法运行、付费API或CI。\n')
    text.append('\n## 运行偏差与恢复限制\n\n1. 第一次额外复跑与主矩阵尾部重叠，违反文字中的先后顺序。保留原输出，排除正式复跑验收；主矩阵完成后按原选定家族另跑180单元并验证，详见EXECUTION_ORDER_DEVIATION.json。尾部共享运行时长受影响，不用其论证速度优势。\n2. 当前工作区原代码丢失，已从认证GitHub通道恢复，819个可恢复文本blob逐一匹配远端；3份历史大证据读取截断、1份二进制bundle无法读取，移出/标记未验证，原远端对象保留，未修改旧内容。Git提交及树对象匹配真实原SHA；本轮不依赖缺失4份历史证据。\n3. 控制台进度文件与家族完成追加文件的本地可见副本不完整；保留它们，不伪造缺失行。实际240个完整家族归档均含RESOURCE.json、ROWS.json和完整签名动作日志；COMPLETE_FAMILY_RESOURCES.json从240份归档提取，矩阵完整性依据唯一运行清单与归档，而非不完整控制台文本。该旁路日志缺口不影响已逐单元独立重放的原始动作日志。\n4. 脚本首次准备采用相对根路径报FileNotFoundError，矩阵启动前已改为绝对路径；没有据此修改任务或真值。\n')
    text.append('\n## 可诚实声称的结论\n\n在这个固定结构化开发基准和固定参数下，观察图边界加权是三个假设中唯一满足预登记筛选条件的候选；K8优势较明显，K16相对Rank-best仅微幅正差且描述性区间跨0。适合保留为独立确认候选，不足以声称发表条件已满足、普遍优越或自然语言有效。下一轮应使用未参与这轮多次开发的新独立任务验证，不能继续在已暴露heldout上调参。本次未进行该确认实验。\n\n## 证据索引\n\n- 配置：configs/spindle-three-v3-20261026/FROZEN_PLAN.json；实施定义：DESIGN_AND_PREREGISTRATION.md。\n- 主矩阵账目：ACCOUNTING.json、RAW_MANIFEST.json、PER_TASK_RESULTS.csv。\n- 判据：DEV_DECISION.json、SUBGROUP_GATE_CHECKS.csv。\n- 配对与区间：PAIRED_TASK_DIFFERENCES.csv、PAIRED_FAMILY_DIFFERENCES.csv、BOOTSTRAP_DESCRIPTIVE.csv。\n- 核验：CONTROL_REPLICATION.json、REPRODUCTION_VALIDATION.json、INDEPENDENT_POLICY_TRACE_AUDIT.json、PROOF_AND_FAILURE_AUDIT.json。\n- 原始轨迹：raw/family-ID.zip；冒烟/两批复跑独立子目录。\n- 案例：CASES.md及CASE_DETAILS.json。\n- 资源：RESOURCE_SUMMARY.json、COMPLETE_FAMILY_RESOURCES.json。\n')
    report=''.join(text);(D/'THREE_SCHEDULING_HYPOTHESES_REPORT.md').write_text(report)
    dec=['# 开发候选选择\n\n严格沿用运行前判据，不是正式协议冻结或独立确认。\n\n|候选|K16相对v1变化（百分点）|K4变化|K8变化|最差预登记分层变化|合格|\n|---|---:|---:|---:|---:|---|\n']
    for x in decision['candidates']:dec.append(f"|{x['method']}|{100*x['K16_delta_vs_v1']:.3f}|{100*x['K4_delta']:.3f}|{100*x['K8_delta']:.3f}|{100*x['worst_subgroup_delta']:.3f}|{x['eligible']}|\n")
    dec.append('\n选择：'+decision['selected']+'。未组合组件，不把开发筛选通过等同于已证明超过Rank-best或达到投稿标准。逐条条件在DEV_DECISION.json，全部分层检查在SUBGROUP_GATE_CHECKS.csv。\n')
    (D/'DEVELOPMENT_CANDIDATE_DECISION.md').write_text(''.join(dec))
    (D/'REPRODUCE.md').write_text('''# 复现\n\n仅development；需要Python3.12、pytest8.3.5、cryptography50.0.2、networkx3.4.2、numpy2.3.5。原始development数据包从既有下载索引取得，解压至仓库同级dev-inputs，保持artifacts/closure-20261024/new-benchmark-v2相对结构；不得加载heldout库。配置记录全部输入哈希。研究者TRUTH/TASKS只由受信运行器和评估器读取，方法只有公开输入与访问代理。\n\n```bash\npython3 -m pip install --no-build-isolation --no-deps -e .\npython3 -m pytest -q\npython3 scripts/spindle_three_v3_development.py\nOPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 scripts/spindle_three_v3_analysis.py\npython3 scripts/spindle_three_v3_trace_audit.py\nV3_REPRODUCTION=1 V3_OUTPUT=/absolute/repo/artifacts/spindle-three-v3-20261026/reproduction-after-matrix python3 scripts/spindle_three_v3_development.py\npython3 scripts/spindle_three_v3_reproduction.py\npython3 scripts/spindle_three_v3_case_report.py\npython3 scripts/spindle_three_v3_delivery.py\n```\n\n运行器拒绝覆盖已有家族归档。独立重跑使用新的V3_OUTPUT目录，显式标明新尝试；不能挑成绩重跑或覆盖首次失败。分析需要本轮raw/rows及PRIOR_V2_PER_TASK_RESULTS.csv（原v2报告包evidence/PER_TASK_RESULTS.csv），均在结果交付包/原始分卷中。原始source执行提交在RUN_SOURCE_BINDING.json，远端发布提交树一致但提交身份不同；GitHub SOURCE_HISTORY.bundle保留本地实际运行提交，须先有base5a4132c对象再fetch。\n''')
    (D/'RESOURCE_RESULTS.json').write_text(json.dumps(resource,indent=2))
    for name in ['ACCOUNTING.json','DEV_DECISION.json','CONTROL_REPLICATION.json','INDEPENDENT_POLICY_TRACE_AUDIT.json','REPRODUCTION_VALIDATION.json','PROOF_AND_FAILURE_AUDIT.json','SUMMARY_RESULTS.csv','BOOTSTRAP_DESCRIPTIVE.csv','SUBGROUP_GATE_CHECKS.csv']:
        shutil.copy(A/name,D/name)
    print(json.dumps({'report':str(D/'THREE_SCHEDULING_HYPOTHESES_REPORT.md'),'selected':decision['selected'],'actual_main_runs':account['actual_runs']},indent=2))
if __name__=='__main__':main()

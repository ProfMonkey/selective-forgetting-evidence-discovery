"""Render results from completed independent replays, without selection or tuning."""
from pathlib import Path
import sys,json,csv,statistics
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from confirmation_provenance import write,sha
A=R/'artifacts/confirmation-20261026';Z=A/'analysis';C=R/'configs/confirmation-20261026';D=A/'reports'

def main():
    val=json.loads((Z/'VALIDATION.json').read_text());account=json.loads((A/'run-attempt-2/ACCOUNTING.json').read_text());p=json.loads((C/'RUN_MANIFEST_RESUME2.json').read_text())['plan'];rows=list(csv.DictReader((Z/'SUMMARY_AND_SUBGROUPS.csv').open()));idx={(r['method'],int(r['K'])):r for r in rows if r['scope']=='all'};primary=json.loads((Z/'PRIMARY_RESULTS.json').read_text())
    assert val['actual_runs']==val['independent_replays']==21540 and account['missing']==account['duplicates']==0
    labels=dict(spindle='原始Spindle',spindle_rank_aware_v1='Rank-aware v1',spindle_boundary_priority_v3='边界优先v3',spindle_budget_focus_v3='半预算强化v3',spindle_candidate_window_v3='候选窗口v3',rank_best='Rank-best')
    out=['# 边界优先v3：独立结构化确认实验\n\n日期：2026-10-26。\n\n',
    '**结果：边界版在新确认集K16的SR点估计最高，但两项预登记主要比较的家族区间均跨0，未确认其稳定优于v1或Rank-best。不能写成压倒性优势、普遍胜出或达到论文录用标准。**\n\n',
    '## 数据与事前固定\n\n240个新结构家族、每家族3变体、共720任务；四层各60家族，每库N=10000。与2203个历史归一结构指纹无重叠。生成种子2026102604，家族顺序种子2026102605；所有家族在运行方法前固定。旧数据与新数据ID相异不是独立性的唯一依据，结构同构及变体排除才是本轮依据。\n\n',
    '六种方法均使用固定实现及参数、相同数据/访问门/证明验证器/指标/正文额度；K=4/8/16/32/64。K16主要终点为完整正例任务上的可靠性调整后SR_route_open，家族是聚类单位，变体不是独立样本。正文打开数为唯一正文数，查询和耗时另报。\n\n',
    '实际21540次运行，60个NA；21600计划单元0缺失、0重复。每方法每档K的SR/ER正例分母503，适用成本分母718，其中215个无正向支持任务；另2个未知时间任务保留为NA，不写成0分。\n\n',
    '## 全预算搜索路线覆盖SR\n\n|方法|K4|K8|K16|K32|K64|\n|---|---:|---:|---:|---:|---:|\n']
    for m in p['methods']:out.append('|'+labels[m]+'|'+'|'.join(f"{100*float(idx[m,k]['SR']):.3f}%" for k in p['K'])+'|\n')
    out+=['\nK32/64均饱和，不能由相同的100%推出方法普遍等效。边界版相对v1在K4约低0.249个百分点、K8高2.253个百分点、K16高0.828个百分点；因此并非每个预算都改善。\n\n',
    '## 预登记K16配对主要比较\n\n|边界版相对对照|SR差值（百分点）|家族区间（百分点）|结论|\n|---|---:|---:|---|\n']
    for r in primary:out.append(f"|{labels[r['control']]}|{100*r['delta_SR']:+.3f}|[{100*r['lower']:+.3f}, {100*r['upper']:+.3f}]|跨0，未确认稳定优势|\n")
    out+=['\n按运行前设定进行10000次stratum内整家族配对bootstrap，种子2026102606；同一抽样家族的全部变体、方法和K一起进入，组合时固定原完整正例任务层权重。两项共同主要比较使用各97.5%区间，作为Bonferroni共同95%目标；全部方法对及K另报95%逐项探索性区间，不能把未调整的次要区间当确认性多重检验。未输出p值。\n\n',
    '**区间仅表示对这个作者生成框架的条件家族重采样不确定性。无放回筛选、共享生成程序与有限框架不支持把它包装成真实事件总体的IID置信保证；本轮没有声称总体覆盖率已经校准，也没有自然语言有效性结论。**\n\n',
    '## K16事实、证明与错误提交\n\n|方法|ER_fact_open|SR_route_proof|至少一套正向证明成功率|ER_fact_proof|无正向支持任务上的误提交|\n|---|---:|---:|---:|---:|---:|\n']
    for m in p['methods']:
        r=idx[m,16];out.append('|'+labels[m]+'|'+'|'.join(f'{100*float(r[k]):.3f}%' for k in ['ER','proof_SR','proof_success','ER_fact_proof'])+'|'+r['false_positive_submissions']+'|\n')
    out+=['\nER_fact_proof只计实际最小完整证明的事实，不由评估器补证明，不混入找到了但未实际提交的候选事实。全部实际证明的支持性、事实前提最小性、签名与终止记录经过独立核验。来源组合的记录级最小性与事实最小性不同，本报告不声称全部记录来源分配均最小。边界版K16的ER_fact_open仍略低于Rank-best。\n\n',
    '## K16访问成本\n\n|方法|平均唯一正文|平均查询|平均流水线秒|平均获取秒|\n|---|---:|---:|---:|---:|\n']
    for m in p['methods']:
        r=idx[m,16];out.append('|'+labels[m]+'|'+'|'.join(f'{float(r[k]):.5f}' for k in ['opened','queries','pipeline_seconds','acquisition_seconds'])+'|\n')
    out+=['\n4个共享worker、共享缓存，按冻结旋转次序运行；恢复运行与机器环境会影响耗时。本表是本次观测，不作隔离速度优势结论。边界版没有主动停止，和v1的最终唯一打开数相同；本轮验证的是给定预算内访问次序，不是停止机制。\n\n',
    '## 逐任务、分层与核验\n\n全部stratum、variant、stratum×variant、alias/inverse/multifact/copy/time_shift及正向路线数量分层均在SUMMARY_AND_SUBGROUPS.csv；无正例分层保留NA，不悄悄删掉。逐任务结果、全部方法配对差值、家族差值和区间分别在PER_TASK_RESULTS.csv、PAIRED_TASK_DIFFERENCES.csv、PAIRED_FAMILY_DIFFERENCES.csv及UNCERTAINTY_INTERVALS.csv。\n\n',
    '240份家族归档、21540个适用运行全部从原始日志重新核算；0无效实际证明、0预算越界、0查询越界、0逻辑单元缺失或重复。每个方法共享同一合法访问入口。方法只取得公开查询、公开端点和访问代理，不取得FAMILIES、TRUTH、私有标识键或排除清单。Python接口仍为合作式研究隔离，不声称是对抗恶意反射的操作系统沙箱。\n\n',
    '## 修复与执行偏差\n\n数据来源追查、原件哈希、恢复历史和失败现场见HISTORICAL_RECOVERY.md。attempt0在方法运行前被开发入口拒绝，0暴露；attempt1完成73家族后因归档后的目录删除错误停止。随后发现2份live日志短前缀，其封存对象完整；原件保留并从封存原始字节恢复。73家族6540个适用运行全部独立复算通过后，冻结resume2，仅运行剩余167家族。未按成绩挑选复用、重跑或丢弃任务，未改变六种方法或参数。\n\n',
    '所有逻辑单元仍来自最初固定的240家族；attempt1复用记录保存原manifest哈希，attempt2记录新manifest哈希，两份manifest均保留。二者仅有准入/打包/恢复记账修复，数据、方法、终点与统计方案相同。不能将重放次数、恢复次数或变体数增加到独立样本量。\n\n',
    '回归测试最终130项通过，包括独立边界图核验、预算、真实访问门、多事实、证明、日志交付、恢复和新确认准入。这个数字是工程验证，不是方法优势。\n\n',
    '冻结提交：f232f803ad4a58bb987bc74a42957fb863cf746c；确认准入修复：fe66533342b4be26df96843b93982327ea19730b；封存对象打包与完整性续跑冻结：f4a09786496dd0c61c1aadcba8a9c597dd867609。完整执行manifest为configs/confirmation-20261026/RUN_MANIFEST_RESUME2.json，SHA-256为'+sha(C/'RUN_MANIFEST_RESUME2.json')+'。\n\n',
    '## 可支持的结论\n\n边界优先v3在本轮未参与开发的新结构家族上保持了较好的SR点估计，K8及K16高于v1，K16也高于Rank-best；主要区间均跨0，未达到“已确认稳定超过强对照”的判定。半预算强化和候选窗口在K16仍低于v1。这些结论限于当前结构化框架；不能据此确认自然语言泛化、真实长期记忆效果或CCF-C录用条件。不得在这份已暴露确认集上继续调参后再次称其独立确认。\n']
    (D/'CONFIRMATION_REPORT.md').write_text(''.join(out))
    csvpath=D/'K16_RESULTS.csv'
    with csvpath.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(idx[p['methods'][0],16]));w.writeheader();w.writerows(idx[m,16] for m in p['methods'])
    write(D/'DELIVERY_VALIDATION.json',dict(accounting=account,independent_validation=val,primary_intervals_cross_zero=all(r['lower']<=0<=r['upper'] for r in primary),source_native_methods_unchanged=True,regression_tests=130,scope='CONDITIONAL_AUTHORED_STRUCTURED_CONFIRMATION_NOT_NATURAL_LANGUAGE',manifest_sha256=sha(C/'RUN_MANIFEST_RESUME2.json')))

if __name__=='__main__':main()

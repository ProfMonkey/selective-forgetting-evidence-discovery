"""Offline-only reporting revision; never changes search events or selection."""
import csv,json,statistics,zipfile
from collections import defaultdict,Counter
from pathlib import Path
from evidence_platform.util import read_json,atomic_json,file_hash
from evidence_platform.research_reporting import write_csv
from scripts.behavior_cycle import actions,bundles
from scripts.spindle_cycle import verify_extra

def readcsv(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def number(x):return float(x) if x not in ('',None) else None

def report(root):
    root=Path(root);records=read_json(root/'run_index.json');old_index=records.copy();metrics=readcsv(root/'metrics.csv');groups=readcsv(root/'group_metrics.csv')
    atomic_json(root/'pre_analysis_revision_run_index.json',old_index)
    windows=[];branches=[];causal=[];states=[];phases=Counter();extra=[]
    for rec in records:
        folder=root/rec['run'];rawhash={n:file_hash(folder/n) for n in ('tasks.jsonl','events.jsonl')}
        rows=actions(folder,rec['variant']);meta={k:rec[k] for k in ('stage','variant','seed','condition','scale')}
        per=defaultdict(list)
        for row in rows:per[(row['task_id'],row['budget'])].append(row)
        for (tid,budget),rr in per.items():
            for start in range(0,len(rr),4):
                part=rr[start:start+4];windows.append({**meta,'task_id':tid,'budget':budget,'start_open':start+1,'end_open':start+len(part),'direct_gain':sum(r['reference_gain'] for r in part),'new_navigation_triples':sum(r.get('new_navigation_gain',0) for r in part),'phases':';'.join(sorted({r['stage'] for r in part}))})
            if rec['stage']=='heldout' and rec['variant'] in ('A_baseline','B_stop') and budget==512:
                for r in rr:phases[(rec['variant'],r['stage'],'opens')]+=1;phases[(rec['variant'],r['stage'],'direct_gain')]+=r['reference_gain'];phases[(rec['variant'],r['stage'],'new_navigation')]+=r.get('new_navigation_gain',0)
        branches.extend({**meta,**b} for b in readcsv(folder/'branch_diagnosis.csv'))
        for v in bundles(folder):
            t=v['task'];gold=set(t['hidden_truth']['gold_memory_ids'])
            if rec['stage']=='causal':
                skip=next((e['payload']['memory_id'] for e in v['events'] if e['event_type']=='method_trace' and e['payload'].get('kind')=='counterfactual_skip'),None)
                causal.append({**meta,'task_id':t['task_id'],'budget':t['open_budget_count'],'skipped_id':skip,'skipped_reference':skip in gold,'positive':bool(gold),'ER':t['evidence_recall_at_k'],'SR':t['complete_support_set_recall']})
            if rec['stage']=='heldout' and rec['variant']=='B_stop' and t['open_budget_count']==512 and gold and t['evidence_recall_at_k']<1:
                ss=[json.loads(e['payload']['state']) for e in v['events'] if e['event_type']=='method_trace' and e['payload'].get('kind')=='decision_state']
                states.append({**meta,'task_id':t['task_id'],'kind':t['tags']['interference'],'opens':len(t['candidate_memory_ids']),'ER':t['evidence_recall_at_k'],'SR':t['complete_support_set_recall'],'remaining_reference_ids':sorted(gold-set(t['candidate_memory_ids'])),'last_visible_state':ss[-1],'stop':t['search_diagnostics']})
        if any(file_hash(folder/n)!=h for n,h in rawhash.items()):raise RuntimeError('RAW_CHANGED_BY_REPORT')
        seal=root/'sealed_runs'/(folder.name+'-analysis2.zip')
        with zipfile.ZipFile(seal,'x',zipfile.ZIP_DEFLATED) as z:
            for p in sorted(folder.rglob('*')):
                if p.is_file():z.write(p,str(p.relative_to(folder)))
        rec.update(sealed_archive=str(seal.relative_to(root)),sealed_sha256=file_hash(seal))
    atomic_json(root/'run_index.json',records)
    write_csv(root/'windows.csv',windows);write_csv(root/'branches.csv',branches);write_csv(root/'causal_classification.csv',causal)
    atomic_json(root/'stopping_failures.json',states)
    write_csv(root/'phase_totals.csv',[{'variant':v,'phase':p,'metric':m,'total':n} for (v,p,m),n in sorted(phases.items())])
    atomic_json(root/'analysis_revision.json',{'revision':2,'raw_search_streams_unchanged':True,'change':'Fill auxiliary per-branch navigation count from recorded visible_progress; add action/window/case tables. Original sealed archives retained; reseal derived exports under analysis2 filenames. No policy rerun, parameter change or raw log edit.'})
    verify_extra(root,records)
    agg=[]
    for condition in ('base','long','stress'):
        for variant in ('A_baseline','B_stop'):
            rr=[r for r in groups if r['stage']=='heldout' and r['condition']==condition and r['variant']==variant and r['budget']=='512']
            agg.append({'condition':condition,'variant':variant,'n':sum(int(r['n']) for r in rr),'positive_n':sum(int(r['positive_n']) for r in rr),**{k:statistics.mean(float(r[k]) for r in rr) for k in ('ER','SR','opens','calls')},'B_reached':sum(int(r['B_reached']) for r in rr)})
    write_csv(root/'heldout_summary.csv',agg)
    lines=['# 搜索行为诊断、停止与调度研究：完成报告','', '**结论：完成全部六批研究及百万条扩展，但本轮没有得到可安全替代原基线的改进方法。** 停止候选显著节省访问，却在新任务中漏检；两个调度候选在验证集下降。原纺锤体继续作为正式基线，候选只保留作研究。','', '## 1. 完成范围','', '54个有效运行、4,824条任务—预算记录。完整生成并索引1万、10万、100万条数据库。全部运行哈希、权限/预算日志、参考答案及数据绑定回放通过。全套测试162通过；最终插桩补充后16项专用测试再次通过；契约检查通过。','', '0：冻结协议、复核48个历史运行（3,672条记录），分析576条任务—预算轨迹、14,010次访问；历史完整前沿缺失如实披露。新插桩与原纺锤体72条配对顺序/候选/调用/召回一致。','', '1：动作、四访问窗口、分支和A/B/C阶段表已生成，新日志保存决策前可见信息及多来源线索。','', '2：从空状态禁用第4/8次拟访问，分别重跑K8/512，不能剪裁旧日志。','', '3：验证三种可见停止规则，预设门槛为逐任务ER、SR均零损失且至少节省一次打开。验证108条高预算记录（81条正例）选中nav4，共少开1422条。','', '4：缓存重复降权、可见新导航率优先均单因素重跑。原调度验证平均SR=0.969136，缓存=0.913580，新导航率=0.944444，因此冻结回退原调度。','', '5：冻结后在两种子、三结构、K8/16/512保留测试上四格比较；再用第一种子的同一高难核心扩展到10万、100万。A=C、B=D是回退原调度的结果，不是两种新改进。','', '6：本报告、案例、表、曲线、源码、原始日志与复现命令。','', '## 2. 独立测试的主要结果（K512）','', '以下为两个种子合计；每个条件72条任务、54条正例。正文/检索均值包含负例；ER/SR仅正例。','', '|条件|配置|ER|SR|正文均值|检索均值|全部参考覆盖/正例|','|---|---|---:|---:|---:|---:|---:|']
    for r in agg:lines.append(f"|{r['condition']}|{r['variant']}|{r['ER']:.4f}|{r['SR']:.4f}|{r['opens']:.2f}|{r['calls']:.2f}|{r['B_reached']}/{r['positive_n']}|")
    lines+=['', '停止版在三个条件分别节省约'+ '、'.join(f"{100*(1-next(r['opens'] for r in agg if r['condition']==c and r['variant']=='B_stop')/next(r['opens'] for r in agg if r['condition']==c and r['variant']=='A_baseline')):.1f}%" for c in ('base','long','stress'))+'正文访问，但不能把这种成本下降单独当作成功。','', '## 3. 最重要的反例：多目标任务被提前停止','',f'高预算保留测试有{len(states)}个任务—条件实例发生新增漏检，涉及3个不同任务家族，均为第二种子的multi_end；同一任务在base/long重复出现不算两个独立家族。原基线在这些任务ER=SR=1。','', '|条件|任务|停止打开数|ER|SR|','|---|---|---:|---:|---:|']
    for r in states:lines.append(f"|{r['condition']}|{r['task_id']}|{r['opens']}|{r['ER']:.4f}|{r['SR']:.4f}|")
    lines+=['','原因解释：nav4只看到全局连续4次没有新的导航三元组，并不知道每个目标/端点是否已获得足够探索。多目标存在更多竞争前沿，已见区域的安静片段可以与另一目标尚未找到的证据同时存在。stopping_failures.json保存停止前完整可见状态、未找到ID与任务类型，可以逐项核查。该证据支持“全局短期无新增不足以安全停止”；不把四个案例推成所有情境的唯一成因。','', '停止特征严格定义为：首次出现的原始字符串三元组(a,r,b)，r属于link/inverse_link/alias，且a≠b；不是语义新信息，也不是实际支持证据。别名/逆向的语义等价未统一去重。','', '验证零损失不是风险保证。参数在查看保留测试前冻结；发现失败后没有改阈值，也没有把失败案例挪回验证集后重报测试。10万/百万扩展只用了第一种子，不能用其成功抵消第二种子的失败。','', '## 4. 受控干预说明了什么','', 'K512的54个正例—干预配对中，第4次干预跳过16条参考证据、11条非支持正文；第8次跳过3条参考证据、24条非支持正文。共35个跳过非支持正文的配对保持完整覆盖，19个跳过支持正文的配对出现损失。负例另外统计，不混入此分母。','', '这证明特定访问在这些实例上有省略空间，也说明不能盲目删除固定次序动作。它不证明在线能够事先识别35条正文，也不能把这种固定序号干预等同于所有导航线索的必要性分析。当前合成族对“必须先读非支持导航正文才能找到支持”的覆盖仍不足。','', '## 5. 调度为什么下降','', '验证候选仅改变一个排序组件，公平轮转、停止及预算相同；因此能确认该规则干预降低了此设置的平均覆盖。解释假设是：重复缓存比例和字符串三元组新颖率并不等同于目标支持收益，改变顺序后会让有限预算落到不同分支。要断言具体实体机制，必须继续做匹配结构干预，不能仅凭平均下降确定唯一原因。详见cases.md。','', '## 6. 成本、里程碑与规模边界','', 'A为首套完整支持，B为全部参考支持并集，C为实际停止；负例A/B不定义，未达B不能用C替代。B后零参考收益是事后事实，不代表算法当时知道可安全停止。first_full和extra_afterB均有成功子样本选择，需同时查看B_reached。','', '完整曲线与表见group_metrics.csv、threshold_costs.csv、paired.csv、windows.csv、branches.csv及各运行prefixes.csv。正文数、检索数、时间、内存不随意合并。图/打分操作数不含全部记账和快照工作；工作进程耗时含插桩。数据目录generation_cost/index_manifest及preprocessing.csv记录预处理。','', '两个种子共72个保留任务家族，三个条件是216个任务—条件实例，预算和四格再重复；4,824不是独立任务数。模板为同一合成族，不能声称未知模板/真实语言泛化。百万扩展固定局部结构，仅验证背景规模影响。','', '## 7. 异常与恢复','', '原10万条准备被SPLIT_AUDIT拦截：清单审计哈希为空，独立审计内容仍相符，未确认文件回退来源。不把该准备计入有效结果。已保留failure/recovery记录，在唯一新目录以相同种子、密钥和核心重建，并先后通过全量验证、索引、参考核查及数据绑定回放。此处不宣称历史文件异常根因已解决。','', '离线报告修订仅补齐辅助分支新增导航计数并添加案例/窗口表，原始tasks/events逐文件哈希保持不变；新旧封存摘要保留在analysis_revision及pre_analysis_revision_run_index。','', '## 8. 下一步建议','', '不发布“安全提前停止算法”。继续保留原基线，优先用multi_end失败案例研究每个目标/端点的未探索前沿、探索公平性和收益延迟；先分析，再设计带明确经验风险约束的停止信号。调度不采用本轮两个失败规则。后续应补充迟到证据、必要非支持导航、密集相关分支与不同模板，并另留新的测试集。','', '本轮完成的是可复查的机制实验与失败边界，不预先宣称算法新颖性或已满足论文发表条件。']
    (root/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    cases=['# 失败案例与可复查入口','', '## 停止案例','', '完整原始可见状态与未找回ID：stopping_failures.json。这些ID是离线评估字段，搜索器看不到。','']
    for r in states:
        s=r['last_visible_state'];cases.extend([f"- {r['condition']} / {r['task_id']}：打开{r['opens']}条后停；最后选择前有{len(s['active'])}个活动游标，nav_drought={s['nav_drought']}。SR={r['SR']}。停止后遗漏{len(r['remaining_reference_ids'])}条参考证据。"])
    cases+=['','## 调度案例（验证集）','']
    for variant in ('cache','novelty'):
        losses=[]
        for r in metrics:
            if r['stage']!='validation' or r['variant']!=variant or not r['support_set_recall']:continue
            b=next(x for x in metrics if x['stage']=='validation' and x['variant']=='original' and all(x[k]==r[k] for k in ('seed','condition','task_id','budget')))
            losses.append((float(r['support_set_recall'])-float(b['support_set_recall']),r,b))
        delta,r,b=min(losses,key=lambda x:x[0]);cases.append(f"- {variant}：{r['condition']}，种子{r['seed']}，{r['kind']}，{r['task_id']}，K{r['budget']}；原SR={b['support_set_recall']}，新SR={r['support_set_recall']}，差值={delta}。在对应run的action_diagnosis.csv按任务ID过滤，比较分支query、序号与visible_state_before_selection；原始event记录真实排序。")
    cases+=['','## 阅读顺序','','先看直接gain，再看后续导航来源，再看独立重跑的paired差值；不能从非支持标签直接推出无用。预B低收益与B后尾部必须分开。']
    (root/'cases.md').write_text('\n'.join(cases)+'\n',encoding='utf-8')
    preprocess=[]
    valid={(r['dataset_root'],r['scale']) for r in records}
    for dataset,size in sorted(valid):
        d=root/dataset/str(size);g=read_json(d/'generation_cost.json');i=read_json(d/'index_manifest.json')
        preprocess.append({'dataset':dataset,'scale':size,'generation_ms':g['elapsed_ms'],'index_ms':i['build_elapsed_ms'],'raw_bytes':g['raw_disk_bytes'],'index_bytes':i['index_disk_bytes'],'lookup_bytes':i['lookup_disk_bytes'],'build_peak_lifetime_bytes':i['build_peak_memory_bytes']})
    write_csv(root/'preprocessing.csv',preprocess)
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(10,4));colors={'base':'#276fbf','long':'#bc4a3c','stress':'#25856b'}
    for c in ('base','long','stress'):
        for v,style in [('A_baseline','-'),('B_stop','--')]:
            rr=[r for r in groups if r['stage']=='heldout' and r['condition']==c and r['variant']==v]
            budgets=[8,16,512];sr=[statistics.mean(float(r['SR']) for r in rr if int(r['budget'])==k) for k in budgets];op=[statistics.mean(float(r['opens']) for r in rr if int(r['budget'])==k) for k in budgets]
            for ax,ys in zip(axes,(sr,op)):ax.plot(budgets,ys,style,marker='o',color=colors[c],label=c+' '+('original' if v=='A_baseline' else 'stop'))
    for ax in axes:ax.set_xscale('log',base=2);ax.set_xticks([8,16,512],['8','16','512']);ax.set_xlabel('Body-open budget K');ax.grid(alpha=.2)
    axes[0].set_ylabel('Complete support-set recall');axes[0].set_ylim(0,1.03);axes[1].set_ylabel('Mean bodies opened (including negatives)');axes[1].legend(fontsize=7)
    fig.suptitle('Heldout: two seeds; repeated structures, not independent samples');fig.tight_layout();(root/'figures').mkdir(exist_ok=True)
    fig.savefig(root/'figures/budget_curves.svg');fig.savefig(root/'figures/budget_curves.png',dpi=160);plt.close(fig)
    print(json.dumps({'reports_completed':True,'high_budget_failures':len(states),'runs':len(records)}))

if __name__=='__main__':
    import sys;report(sys.argv[1])

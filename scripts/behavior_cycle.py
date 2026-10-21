"""Fresh paired mechanism study. python -m scripts.behavior_cycle --root PATH"""
import argparse,json,secrets,statistics,time,zipfile
from collections import defaultdict
from pathlib import Path
from evidence_platform.config import ExperimentConfig,freeze
from evidence_platform.controlled_generator import generate_controlled,MODE
from evidence_platform.index import build_index
from evidence_platform.execution import source_hash
from evidence_platform.prefix_evaluation import evaluate_run
from evidence_platform.research_reporting import write_csv
from evidence_platform.util import atomic_json,read_json,file_hash
from scripts.chunked_execution import run_experiment
from scripts.spindle_cycle import reference,PROTOCOL,verify_extra
from scripts.research_cycle import verify_archives

STOP={'none':{},'nav4':{'stop_rule':1,'patience':4,'min_opens':8},'nav8':{'stop_rule':1,'patience':8,'min_opens':12},'entity8':{'stop_rule':2,'patience':8,'min_opens':12}}
SCHEDULE={'original':{},'cache':{'schedule':1},'novelty':{'schedule':2}}
CONTROLS={'base':{},'long':{'length':6},'stress':{'length':6,'paths':3,'branches':3,'competitors':64,'duplicate':1,'extra_cycle':1}}
SEEDS=[20261101,20261102]

def bundles(folder):return [read_json(p) for p in sorted((folder/'task_bundles').glob('*.json'))]
def signature(folder):
    return [(v['task']['task_id'],v['task']['open_budget_count'],v['task']['candidate_memory_ids'],v['task']['ledger']['retrieval_call_count'],v['task']['evidence_recall_at_k'],v['task']['complete_support_set_recall']) for v in bundles(folder)]

def actions(folder,label):
    rows=[];branches=defaultdict(lambda:{'opens':0,'reference_gain':0,'new_navigation':0})
    for v in bundles(folder):
        task=v['task'];gold=set(task['hidden_truth']['gold_memory_ids']);ss=[set(s) for s in task['hidden_truth']['supports']]
        opened=set();state=None;query='';parent='';pending=None;taskrows=[];A=B=None
        for e in v['events']:
            p=e['payload'];kind=p.get('kind')
            if e['event_type']=='method_trace' and kind=='decision_state':
                state=json.loads(p['state'])
                if state['open_count']!=len(opened):raise RuntimeError('VISIBLE_SNAPSHOT_COUNT')
            if e['event_type']=='method_trace' and kind=='branch_selected':query=p['query'];parent=p['parent_memory_id']
            if e['event_type']=='legal_open':
                mid=p['memory_id'];gain=int(mid in gold and mid not in opened);opened.add(mid)
                if ss and any(s<=opened for s in ss) and A is None:A=len(opened)
                if gold and gold<=opened and B is None:B=len(opened)
                pending={'task_id':task['task_id'],'budget':task['open_budget_count'],'variant':label,'kind':task['tags']['interference'],
                    'sequence':e['sequence_count'],'open':len(opened),'memory_id':mid,'query':query,'recorded_first_parent':parent,
                    'reference_gain':gain,'visible_state_before_selection':json.dumps(state,sort_keys=True),
                    'causal_necessity':'not established by observed provenance'};taskrows.append(pending)
            if e['event_type']=='method_trace' and kind=='visible_progress' and pending is not None:
                pending['visible_progress']=json.dumps(p,sort_keys=True)
                pending['new_navigation_gain']=int(p.get('new_navigation_relation') in (True,'True'))
        for r in taskrows:
            r['stage']='negative_NA' if not gold else 'unreached_B' if B is None else 'before_or_at_A' if r['open']<=A else 'A_to_B' if r['open']<=B else 'after_B'
            r['A_first_support']=A;r['B_all_reference']=B;r['C_stop']=len(opened)
            key=(task['task_id'],task['open_budget_count'],r['query']);br=branches[key];br['opens']+=1;br['reference_gain']+=r['reference_gain'];br['new_navigation']+=r.get('new_navigation_gain',0)
        rows.extend(taskrows)
    write_csv(folder/'action_diagnosis.csv',rows)
    write_csv(folder/'branch_diagnosis.csv',[{'task_id':t,'budget':b,'query':q,**r,'causal_necessity':'not established'} for (t,b,q),r in branches.items()])
    return rows

def run(root):
    root=Path(root).resolve();root.mkdir(parents=True,exist_ok=False);start=time.time();records=[];metrics=[];thresholds=[];gates={};source=source_hash();keys={s:secrets.token_hex(32) for s in SEEDS};cache={}
    old={p.name:file_hash(p) for p in Path('src/evidence_platform/methods').glob('*.py') if p.name in ('spindle.py','direct_retrieval.py','association_expansion.py','recursive_association.py')}
    atomic_json(root/'protocol.json',{'source_sha256':source,'old_method_hashes':old,'seeds':SEEDS,'controls':CONTROLS,'stop_candidates':STOP,'schedule_candidates':SCHEDULE,
        'selection_before_test':True,'stop_acceptance':'zero paired evidence/support recall loss on every validation task, at least one saved open; minimize mean opens; fallback none',
        'schedule_selection':'validation K8/16: support recall, evidence recall, lower calls; ties prefer original',
        'split':'old history is development only; new synthetic development/validation/heldout splits disjoint. Final stress combination not used for parameter selection.',
        'risk':'zero observed validation loss is not a completeness guarantee or population risk bound; two seeds only',
        'cost':'opens, calls, elapsed, worker peak separate. graph/scoring operation count excludes instrumentation overhead; full worker elapsed includes it',
        'no_oracle':'no gold, supports or evaluator feedback available to policy; all intervention runs start fresh',
        'milestones':'A first complete support; B union of minimal reference supports covered; C actual stop; negatives A/B N/A; unreached B not imputed',
        'scale':'10k mechanism tests first; final frozen stress extension 100k then1m, same core; database size not task count'})
    def gate(name,**kw):gates[name]={'passed':True,**kw};atomic_json(root/'gates.json',gates);print(name+' passed',flush=True)
    def data(seed,condition,size=10000):
        k=(seed,condition,size)
        if k in cache:return cache[k]
        base=root/'datasets'/f'{seed}-{condition}';folder=base/str(size)
        generate_controlled(folder,size,seed,keys[seed],CONTROLS[condition]);build_index(folder,PROTOCOL)
        reference(folder,root/f'reference-{seed}-{condition}-{size}.json');cache[k]=base
        print('dataset '+str(k)+' checked',flush=True);return base
    def exp(stage,label,seed,condition,split,budgets,parameters=None,size=10000,original=False):
        if source_hash()!=source:raise RuntimeError('SOURCE_CHANGED')
        base=data(seed,condition,size);config=ExperimentConfig(f'{stage}-{label}-{seed}-{condition}-{size}',[size],budgets,[42],task_split=split,
            method_name='SpindleSearch' if original else 'AdaptiveSpindleSearch',method_version='0.1.0' if original else '0.2.0',method_parameters={'bridge_priority':0,**(parameters or {})},dataset_mode=MODE,dataset_purpose='interface_acceptance',timeout_ms=30000,query_limit_count=1000,index_protocol=PROTOCOL)
        cfg=root/'configs'/f'{stage}-{label}-{seed}-{condition}-{size}.json';cfg.parent.mkdir(exist_ok=True);freeze(config,cfg)
        folder=run_experiment(cfg,base,root/'runs'/stage/label);rs,ts=evaluate_run(folder)
        if any(r['status']!='completed' for r in rs):raise RuntimeError('NONCOMPLETED:'+str(folder))
        actions(folder,label)
        rec={'stage':stage,'variant':label,'seed':seed,'condition':condition,'scale':size,'run':str(folder.relative_to(root)),'dataset_root':str(base.relative_to(root)),'config':str(cfg.relative_to(root))}
        seal=root/'sealed_runs'/f'{folder.name}.zip';seal.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(seal,'x',zipfile.ZIP_DEFLATED) as z:
            for p in sorted(folder.rglob('*')):
                if p.is_file():z.write(p,str(p.relative_to(folder)))
        rec.update(sealed_archive=str(seal.relative_to(root)),sealed_sha256=file_hash(seal));records.append(rec);atomic_json(root/'run_index.json',records)
        for r in rs:metrics.append({**{k:rec[k] for k in ('stage','variant','seed','condition')},**r})
        for r in ts:thresholds.append({**{k:rec[k] for k in ('stage','variant','seed','condition')},**r})
        write_csv(root/'metrics.csv',metrics);write_csv(root/'threshold_costs.csv',thresholds)
        print(f'{stage} {label} {seed} {condition} {size}: {len(rs)} checked',flush=True)
        return rs,folder
    try:
        a,fa=exp('audit','frozen',SEEDS[0],'base','development',[8,512],original=True)
        b,fb=exp('audit','instrumented',SEEDS[0],'base','development',[8,512])
        if signature(fa)!=signature(fb):raise RuntimeError('INSTRUMENTATION_CHANGED_BEHAVIOR')
        gate('0_protocol_and_replication',identical_orders_calls_recalls=True,paired_records=len(a))
        gate('1_action_diagnosis',historical_root='artifacts/behavior-history-002',new_exact_visible_snapshots=True)
        for label,params in [('skip4',{'blocked_open_ordinal':4}),('skip8',{'blocked_open_ordinal':8})]:
            exp('causal',label,SEEDS[0],'base','development',[8,512],params)
        gate('2_fresh_causal_interventions',fixed_ordinals=[4,8],not_deployed_oracle=True)
        val={}
        for seed,condition in [(SEEDS[0],'base'),(SEEDS[1],'base'),(SEEDS[0],'long')]:
            base,_=exp('validation','original',seed,condition,'validation',[8,16,512]);val[(seed,condition,'original')]=base
            for name,p in STOP.items():
                if name=='none':continue
                rs,_=exp('validation',name,seed,condition,'validation',[512],p);val[(seed,condition,name)]=rs
            for name,p in SCHEDULE.items():
                if name=='original':continue
                rs,_=exp('validation',name,seed,condition,'validation',[8,16],p);val[(seed,condition,name)]=rs
        stop_scores=[]
        for name in STOP:
            losses=saved=0;opens=[]
            for seed,condition in [(SEEDS[0],'base'),(SEEDS[1],'base'),(SEEDS[0],'long')]:
                baseline={r['task_id']:r for r in val[(seed,condition,'original')] if r['budget']==512}
                for r in (val[(seed,condition,name)] if name!='none' else baseline.values()):
                    if r['budget']!=512:continue
                    b=baseline[r['task_id']];losses+=int(r['support_set_recall'] is not None and (r['support_set_recall']<b['support_set_recall'] or r['evidence_recall']<b['evidence_recall']));saved+=b['opens']-r['opens'];opens.append(r['opens'])
            stop_scores.append({'variant':name,'additional_loss_tasks':losses,'saved_opens':saved,'mean_opens':statistics.mean(opens),'accepted':losses==0 and (saved>0 or name=='none')})
        chosen_stop=min((r for r in stop_scores if r['accepted']),key=lambda r:(r['mean_opens'],r['variant']))['variant']
        atomic_json(root/'stop_selection.json',{'scores':stop_scores,'selected':chosen_stop,'risk_bound_claimed':False});gate('3_stopping_validation',selected=chosen_stop)
        sched_scores=[]
        for name in SCHEDULE:
            rs=[r for (s,c,n),vv in val.items() if n==name for r in vv if r['budget'] in (8,16)];positive=[r for r in rs if r['support_set_recall'] is not None]
            sched_scores.append({'variant':name,'support':statistics.mean(r['support_set_recall'] for r in positive),'evidence':statistics.mean(r['evidence_recall'] for r in positive),'calls':statistics.mean(r['retrieval_calls'] for r in rs)})
        chosen_sched=min(sched_scores,key=lambda r:(-r['support'],-r['evidence'],r['calls'],r['variant']!='original',r['variant']))['variant']
        frozen={'source_sha256':source,'selected_stop':chosen_stop,'selected_schedule':chosen_sched,'stop_parameters':STOP[chosen_stop],'schedule_parameters':SCHEDULE[chosen_sched],'schedule_scores':sched_scores,'heldout_not_run_yet':True}
        atomic_json(root/'method_freeze.json',frozen);gate('4_schedule_validation_and_freeze',selected=chosen_sched)
        cells={'A_baseline':{},'B_stop':STOP[chosen_stop],'C_schedule':SCHEDULE[chosen_sched],'D_joint':{**STOP[chosen_stop],**SCHEDULE[chosen_sched]}}
        for seed in SEEDS:
            for condition in CONTROLS:
                for label,p in cells.items():exp('heldout',label,seed,condition,'heldout_test',[8,16,512],p)
        for size in (100000,1000000):
            for label,p in cells.items():exp('scale',label,SEEDS[0],'stress','heldout_test',[8,16,512],p,size)
        verify_archives(root,records);verify_extra(root,records)
        for name,h in old.items():
            if file_hash(Path('src/evidence_platform/methods')/name)!=h:raise RuntimeError('OLD_METHOD_CHANGED')
        gate('5_independent_test_and_scale',maximum_database_size=1000000,seeds=len(SEEDS),all_replayed=True)
        summarize(root,metrics,thresholds,records)
        atomic_json(root/'completion.json',{'status':'completed','run_count':len(records),'task_budget_records':len(metrics),'source_sha256':source,'elapsed_seconds':time.time()-start,'maximum_scale':1000000,'gates':gates})
        return root
    except BaseException as e:
        atomic_json(root/'failure.json',{'type':type(e).__name__,'message':str(e),'gates':gates});raise

def summarize(root,metrics,thresholds,records):
    groups=[]
    keys=('stage','variant','seed','condition','scale','budget')
    for group in sorted({tuple(r[k] for k in keys) for r in metrics}):
        rs=[r for r in metrics if tuple(r[k] for k in keys)==group];pos=[r for r in rs if r['support_set_recall'] is not None]
        ts=[r for r in thresholds if tuple(r[k] for k in keys)==group and r['metric']=='evidence_recall' and r['threshold']==1 and r['status']=='reached']
        groups.append({**dict(zip(keys,group)),'n':len(rs),'positive_n':len(pos),'ER':statistics.mean(r['evidence_recall'] for r in pos),'SR':statistics.mean(r['support_set_recall'] for r in pos),'opens':statistics.mean(r['opens'] for r in rs),'calls':statistics.mean(r['retrieval_calls'] for r in rs),'ms':statistics.mean(r['elapsed_ms'] for r in rs),'worker_peak_max':max(r['worker_peak_bytes'] for r in rs),'B_reached':len(ts),'B_mean_success_only':statistics.mean(r['first_opens'] for r in ts) if ts else None,'extra_afterB_success_only':statistics.mean(r['excess_opens'] for r in ts) if ts else None})
    write_csv(root/'group_metrics.csv',groups)
    paired=[]
    for stage in ('causal','heldout','scale'):
        for r in [r for r in metrics if r['stage']==stage]:
            baseline_stage='audit' if stage=='causal' else stage;baseline_variant='instrumented' if stage=='causal' else 'A_baseline'
            b=next(x for x in metrics if x['stage']==baseline_stage and x['variant']==baseline_variant and all(x[k]==r[k] for k in ('seed','condition','scale','budget','task_id')))
            paired.append({**{k:r[k] for k in (*keys,'task_id','kind')},'opens_delta':r['opens']-b['opens'],'calls_delta':r['retrieval_calls']-b['retrieval_calls'],'ER_delta':r['evidence_recall']-b['evidence_recall'] if r['evidence_recall'] is not None else None,'SR_delta':r['support_set_recall']-b['support_set_recall'] if r['support_set_recall'] is not None else None,'baseline_B_defined':b['evidence_recall']==1,'additional_failure':b['evidence_recall']==1 and r['evidence_recall']!=1})
    write_csv(root/'paired.csv',paired)
    lines=['# 搜索行为诊断：第0—5批结果','',f'完成{len(records)}个独立运行、{len(metrics)}条任务—预算记录。所有日志对账并绑定原始数据重放；正文均通过统一权限接口。','', '## 验证集选择','',json.dumps(read_json(root/'stop_selection.json'),ensure_ascii=False,indent=2),'',json.dumps(read_json(root/'method_freeze.json'),ensure_ascii=False,indent=2),'','## 独立测试与规模扩展','','|种子|条件|规模|配置|K|ER|SR|正文均值|检索均值|完整覆盖/正例|','|---|---|---:|---|---:|---:|---:|---:|---:|---:|']
    for r in groups:
        if r['stage'] in ('heldout','scale'):lines.append(f"|{r['seed']}|{r['condition']}|{r['scale']}|{r['variant']}|{r['budget']}|{r['ER']:.4f}|{r['SR']:.4f}|{r['opens']:.2f}|{r['calls']:.2f}|{r['B_reached']}/{r['positive_n']}|")
    lines+=['','## 边界与解释','','- 停止候选未满足预设风险门槛时回退原始停止；四格可能重复，这是对未获支持机制的如实处理。','- 新种子与任务实例、不同拆分实体被保留；模板仍是同一合成生成族，不能声称真实语言或未知模板泛化。','- 规模扩展改变背景数量，stress增加局部复杂性；相同核心跨规模不是独立重复。仅两个随机种子，统计把握有限。','- A为第一套完整支持，B为全部参考支持并集，C为实际停止；负例A/B不定义。未达到B不能用C替代。','- afterB零参考收益是事后描述；不意味着在线知道已找齐，更不代表所有后续动作可安全删除。','- skip4/8是固定次序干预，从空状态重跑，测量总效应；不等于单条记忆的固有必要性。','- 可见前沿饱和只证明当前规则耗尽，不证明世界中不存在其他证据。','- full worker elapsed含快照成本，图/打分操作数不含全部分析；不把这些计数伪装为完整计算量。','- 同可见历史、不同未读支持的接口反例见test_adaptive_spindle.py；这是接口层构造，不是FTS经验结果。']
    (root/'summary.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);a=p.parse_args();print(run(a.root))

"""Post-run figures, paired interventions and measured I/O costs. No policy edits."""
import argparse
import ast
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path
from evidence_platform.util import read_json,atomic_json,file_hash
from evidence_platform.research_reporting import write_csv


def analyze(root):
    root=Path(root).resolve()
    if read_json(root/'completion.json')['status']!='completed':raise RuntimeError('CYCLE_NOT_COMPLETE')
    with (root/'metrics.csv').open(encoding='utf-8-sig') as f:metrics=list(csv.DictReader(f))
    records=read_json(root/'run_index.json');lookup={};timing=[]
    for rec in records:
        folder=root/rec['run'];current=None;request_at=last_sample=0;query_ms=open_ms=0
        with (folder/'tasks.jsonl').open() as f:
            tasks=[json.loads(line) for line in f]
        with (folder/'events.jsonl').open() as f:
            for line in f:
                e=json.loads(line);p=e['payload'];ms=float(p['observed_elapsed_ms']);kind=e['event_type']
                if kind=='task_start':query_ms=open_ms=0
                if kind=='worker_resource_sample':last_sample=ms
                if kind=='retrieval_request':request_at=ms
                if kind=='retrieval':query_ms+=ms-request_at
                if kind=='legal_open':open_ms+=ms-last_sample
                if kind=='task_end':
                    task=tasks[len([r for r in timing if r.get('run')==rec['run']])]
                    timing.append({'run':rec['run'],'stage':rec['stage'],'variant':rec['variant'],
                        'task_id':e['task_id'],'scale':e['dataset_scale_count'],'budget':e['open_budget_count'],
                        'parent_observed_query_ms':query_ms,'parent_observed_open_ms':open_ms,
                        'phase_one_elapsed_ms':task['phase_one_elapsed_ms']})
        for task in tasks:lookup[(rec['stage'],rec['variant'],task['dataset_scale_count'],task['open_budget_count'],task['task_id'])]=(task,rec['run'])
    write_csv(root/'system_costs.csv',timing)
    paired=[]
    for (stage,variant,scale,budget,tid),(task,path) in lookup.items():
        if stage!='ablation':continue
        base,basepath=lookup[('development','spindle',scale,budget,tid)]
        defined=bool(base['hidden_truth']['gold_memory_ids'])
        paired.append({'variant':variant,'task_id':tid,'kind':task['tags']['interference'],'budget':budget,
            'positive_defined':defined,'baseline_run':basepath,'intervention_run':path,
            'evidence_delta':task['evidence_recall_at_k']-base['evidence_recall_at_k'] if defined else None,
            'support_delta':task['complete_support_set_recall']-base['complete_support_set_recall'] if defined else None,
            'open_delta':task['ledger']['opened_unique_count']-base['ledger']['opened_unique_count'],
            'call_delta':task['ledger']['retrieval_call_count']-base['ledger']['retrieval_call_count'],
            'skipped_first_was_support':base['opened_memory_ids'][0] in base['hidden_truth']['gold_memory_ids'] if variant=='skip_first' and base['opened_memory_ids'] else None,
            'both_completed':base['status']==task['status']=='completed'})
    write_csv(root/'paired_ablations.csv',paired)
    lines=['# 从实际结果反推机制','',
        '下列配对以相同任务、预算、数据为单位，从空访问状态重跑。差值为干预版减首版；未据测试结果修改方法。',
        '只对本次干预的实例给出因果解释，不将轨迹标签当作必要性证明。','',
        '| 干预 | K | 正例数 | 支持集召回变化均值 | 证据召回变化均值 | 正文变化均值（全任务） | 调用变化均值（全任务） |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for variant in ('no_bridge','undirected','skip_first'):
        for budget in (8,16):
            rows=[r for r in paired if r['variant']==variant and r['budget']==budget]
            pos=[r for r in rows if r['positive_defined']]
            lines.append(f"|{variant}|{budget}|{len(pos)}|{statistics.mean(r['support_delta'] for r in pos):+.4f}|{statistics.mean(r['evidence_delta'] for r in pos):+.4f}|{statistics.mean(r['open_delta'] for r in rows):+.2f}|{statistics.mean(r['call_delta'] for r in rows):+.2f}|")
    skip=[r for r in paired if r['variant']=='skip_first' and r['positive_defined']]
    nongold=[r for r in skip if r['skipped_first_was_support'] is False]
    preserved=[r for r in nongold if r['support_delta']==r['evidence_delta']==0]
    lines += ['',f"禁止首个预定访问：正例配对共{len(skip)}个（包含同任务的不同预算）；其中首访非支持证据{len(nongold)}个，干预后两种召回均保持不变{len(preserved)}个。",
        '这些只是特定禁止动作的结果。若首访是支持证据且召回下降，说明该动作在此规则与预算下影响覆盖，不能推出它在所有替代策略下绝对必要。',
        '', '## 各方法的主要限制如何定位','',
        '- Direct：查看 miss_never_retrieved。中间桥接事实不含公开端点时，增加正文预算无法让固定查询自动产生新的词。对能直接命中的证据，它也可能是成本最低的规则。',
        '- Association：分别检查高预算与低预算。种子占比随 K 改变，一轮扩展与重复命中不补位的限制保持原样；高预算成功不等于低预算也成功。',
        '- Recursive：持续发现实体，但合格关系的分支会竞争预算；观察检索调用、死分支与停止上限，不能把公共实体的所有访问直接称为浪费。',
        '- Spindle：定向桥接和轮转会改变访问顺序，并增加图维护、评分与日志成本；桥接优先是否有效以 no_bridge 配对为准，方向约束以 undirected 为准，不预设每个组件有益。',
        '', '## 规模结论的边界','',
        '1万→10万→100万仅增加无关背景，核心证据和固定相似干扰不变。因此打开数不随规模增长，只能说明该背景设置下局部搜索结构稳定；不能说明百万条密集相关记忆也容易。索引建立、存储、查询和进程时间仍须单独报告。',
        '下一轮有价值的扩展是把局部干扰密度、公共实体度数与规模交叉控制，而不是直接冲击更大数量级。',
        '', '## 成本读法','',
        'system_costs.csv 的查询时间是平台 retrieval_request 到 retrieval 事件间的墙钟时间，包含服务通信；打开时间是该 open 请求的平台资源采样到 legal_open 事件间的时间，不是纯磁盘耗时。',
        '所有首次达标均事后计算，未达到任务必须保留在达标分母中；不能只比较成功任务平均成本而忽略失败率。']
    (root/'mechanism_report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    figures(root,records)
    atomic_json(root/'analysis_manifest.json',{'source':{n:file_hash(root/n) for n in ('metrics.csv','run_index.json','completion.json')},
        'exports':{n:file_hash(root/n) for n in ('system_costs.csv','paired_ablations.csv','mechanism_report.md')},
        'figures':{p.name:file_hash(p) for p in (root/'figures').glob('*')},'no_policy_change':True})


def figures(root,records):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    destination=root/'figures';destination.mkdir(exist_ok=True)
    colors={'direct':'#3465a4','association':'#e69500','recursive':'#4e9a06','spindle':'#a342a8'}
    with (root/'group_metrics.csv').open(encoding='utf-8-sig') as f:groups=list(csv.DictReader(f))
    fig,axes=plt.subplots(1,2,figsize=(10,4))
    for method,color in colors.items():
        rows=sorted([r for r in groups if r['stage']=='heldout' and r['scale']=='10000' and r['variant']==method],key=lambda r:int(r['budget']))
        for ax,col in zip(axes,('evidence_recall','support_set_recall')):
            ax.plot([int(r['budget']) for r in rows],[float(r[col]) for r in rows],marker='o',label=method,color=color)
            ax.set_xscale('log',base=2);ax.set_ylim(-.02,1.04);ax.set_xlabel('Fresh-run body budget K');ax.grid(alpha=.2)
    axes[0].set_ylabel('Evidence recall');axes[1].set_ylabel('Complete support-set recall');axes[1].legend(fontsize=8)
    fig.suptitle('10k held-out: independent runs at each budget');fig.tight_layout()
    for ext in ('png','svg'):fig.savefig(destination/('budget_curves.'+ext),dpi=160)
    plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(10,4))
    for method,color in colors.items():
        rec=next(r for r in records if r['stage']=='heldout' and r['variant']==method and '/base' in r['dataset_root'])
        # The first heldout record per method is 10k; filter the raw prefix rows explicitly.
        with (root/rec['run']/'prefixes.csv').open(encoding='utf-8-sig') as f:
            rows=[r for r in csv.DictReader(f) if r['budget']=='512' and r['scale']=='10000' and r['evidence_recall']!='']
        bytask=defaultdict(list)
        for r in rows:bytask[r['task_id']].append(r)
        maximum=max((int(r['open_count']) for r in rows),default=0)
        for ax,col in zip(axes,('evidence_recall','support_set_recall')):
            y=[]
            for x in range(maximum+1):
                values=[]
                for rs in bytask.values():
                    prefix=[r for r in rs if int(r['open_count'])<=x]
                    values.append(float(prefix[-1][col]) if prefix else 0.)
                y.append(statistics.mean(values))
            ax.step(range(maximum+1),y,where='post',label=method,color=color)
            ax.set_ylim(-.02,1.04);ax.set_xlabel('At most x opens of the K=512 trajectory');ax.grid(alpha=.2)
    axes[0].set_ylabel('Evidence recall');axes[1].set_ylabel('Complete support-set recall');axes[1].legend(fontsize=8)
    fig.suptitle('10k positive tasks: retrospective prefixes, not fresh low-budget runs');fig.tight_layout()
    for ext in ('png','svg'):fig.savefig(destination/('prefix_curves.'+ext),dpi=160)
    plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(10,4))
    for method,color in colors.items():
        rows=sorted([r for r in groups if r['stage']=='heldout' and r['budget']=='512' and r['variant']==method],key=lambda r:int(r['scale']))
        axes[0].plot([int(r['scale']) for r in rows],[float(r['elapsed_ms_mean']) for r in rows],marker='o',label=method,color=color)
        axes[1].plot([int(r['scale']) for r in rows],[float(r['opens_mean']) for r in rows],marker='o',label=method,color=color)
    for ax in axes:ax.set_xscale('log');ax.set_xlabel('Full corpus records');ax.grid(alpha=.2)
    axes[0].set_ylabel('Phase-one elapsed ms (mean)');axes[1].set_ylabel('Opened records (mean)');axes[1].legend(fontsize=8)
    fig.suptitle('Fixed core + fixed competitors; unrelated background expansion');fig.tight_layout()
    for ext in ('png','svg'):fig.savefig(destination/('scale_curves.'+ext),dpi=160)
    plt.close(fig)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);analyze(p.parse_args().root)

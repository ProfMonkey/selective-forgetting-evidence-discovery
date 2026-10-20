"""Human-readable exports derived only after the platform audit has succeeded."""
import ast
import csv
import json
from collections import Counter
from pathlib import Path
from .reporting import report
from .util import read_json,atomic_json,file_hash


def write_csv(path, rows):
    if not rows:return
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with Path(path).open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)


def export_run(folder, validated_report=None):
    folder=Path(folder);result=validated_report if validated_report is not None else report(folder)
    rows=[]
    for group in result['groups']:
        key=group['group']
        rows.append({'group_kind':','.join(key),'method':result['method_identity']['name'],
                     **key,**{k:v for k,v in group.items() if k!='group'}})
    write_csv(folder/'metrics.csv',rows)
    cases=[];steps=[]
    with (folder/'tasks.jsonl').open(encoding='utf-8') as logs,(folder/'events.jsonl').open(encoding='utf-8') as events:
        for line in logs:
            log=json.loads(line);truth=log['hidden_truth']
            gold=set(truth['gold_memory_ids']);opened=set(log['opened_memory_ids'])
            retrieved=set(log['retrieved_memory_ids']);submitted=set(log['candidate_memory_ids'])
            key={k:log[k] for k in ('task_id','dataset_scale_count','open_budget_count','seed')}
            actions=json.loads(log['search_diagnostics'].get('actions_json','[]'))
            parents={a['parent_memory_id'] for a in actions if a['parent_memory_id']}
            by_id={a['memory_id']:a for a in actions};last_query='';step=0;hits=[]
            while True:
                event=json.loads(events.readline());kind=event['event_type'];payload=event['payload']
                if kind=='retrieval':
                    last_query=ast.literal_eval(payload['arguments'])['query']
                    hits=ast.literal_eval(payload['returned_candidates'])
                if kind=='legal_open':
                    mid=payload['memory_id'];step+=1;action=by_id.get(mid,{})
                    role=('support' if mid in gold else 'explicit_denial' if mid in truth['contradiction_memory_ids']
                          else 'observed_navigation' if mid in parents else 'other_opened')
                    steps.append({**key,'step':step,'memory_id':mid,'posthoc_role':role,
                                  'decision_query':action.get('query',''),
                                  'parent_memory_id':action.get('parent_memory_id',''),
                                  'depth':action.get('depth',''),
                                  'most_recent_query':last_query})
                if kind=='task_end':break
            reason=log['search_diagnostics'].get('stop_reason',
                    'budget_reached' if len(opened)==log['open_budget_count'] else 'baseline_returned')
            cases.append({**key,'kind':truth['tags']['interference'],'status':log['status'],
                          'recall':log['evidence_recall_at_k'],
                          'support_set_recall':log['complete_support_set_recall'],
                          'precision':log['submitted_candidate_precision'],
                          'verification_success':log['verification']['verification_success'],
                          'positive_support':log['verification']['positive_support_exists'],
                          'denial':log['verification']['goal_denial_present'],
                          'opened':len(opened),'calls':log['ledger']['retrieval_call_count'],
                          'gold_count':len(gold),'never_retrieved_count':len(gold-retrieved),
                          'retrieved_not_opened_count':len((gold&retrieved)-opened),
                          'opened_not_submitted_count':len((gold&opened)-submitted),
                          'stop_reason':reason,'raw_log':'tasks.jsonl'})
    write_csv(folder/'cases.csv',cases);write_csv(folder/'trace.csv',steps)
    summary=['# 实验汇总','',f"方法：{result['method_identity']['name']}；任务运行数：{len(cases)}。",
             '仅平均有定义的召回；负例召回为空。精度下降需要结合实际访问数与提交数解释。',
             '同一指标按不同维度分组时不能再次混合平均。','',
             '| 规模 | K | 任务数 | 证据召回 | 完整支持集召回 | 候选精度 | 正文访问均值 | 查询均值 |',
             '|---:|---:|---:|---:|---:|---:|---:|---:|']
    def fmt(value):return 'N/A' if value is None else f'{value:.4f}'
    for row in rows:
        if row['group_kind']!='scale,k':continue
        summary.append('| '+' | '.join(str(v) for v in (row['scale'],row['k'],row['task_count'],
                       fmt(row['evidence_recall_at_k']),fmt(row['complete_support_set_recall']),
                       fmt(row['submitted_candidate_precision']),fmt(row['opened_unique_count_mean']),
                       fmt(row['retrieval_call_count_mean'])))+' |')
    summary+=['','停止原因：'+str(dict(Counter(c['stop_reason'] for c in cases))),
              '', 'cases.csv 定位未检索／已检索未打开／已打开未提交。trace.csv 给出逐次访问。',
              'observed_navigation 表示该正文提供了后来实际使用的查询线索，不表示其不可替代；',
              'other_opened 也不等于已证明无效。反事实必要性需要重新运行搜索。',
              '完整动作、查询参数、返回 ID 与顺序保留在 events.jsonl；正文绑定在 tasks.jsonl。',
              'replay 仅复算验证与指标，不重跑搜索策略。']
    (folder/'summary.md').write_text('\n'.join(summary)+'\n',encoding='utf-8')
    atomic_json(folder/'export_manifest.json',{
        'source':{name:file_hash(folder/name) for name in ('tasks.jsonl','events.jsonl','report.json','run_manifest.json')},
        'exports':{name:file_hash(folder/name) for name in ('metrics.csv','cases.csv','trace.csv','summary.md')},
        'task_count':len(cases)})
    return {'run_directory':str(folder),'task_count':len(cases)}

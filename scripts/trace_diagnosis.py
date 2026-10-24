"""Retrospective action diagnosis; online fields computed before each action.

No historical decision state is invented. Query memberships identify eligible
sources, never prove that a particular parent caused a later discovery.
"""
import ast
import json
import re
import statistics
from collections import Counter,defaultdict
from pathlib import Path
from evidence_platform.util import read_json,file_hash,atomic_json,digest
from evidence_platform.research_reporting import write_csv
from evidence_platform.audit import audit_run,audit_log_checkpoint


def diagnose_history(source,out):
    source=Path(source);out=Path(out);out.mkdir(parents=True,exist_ok=False)
    records=read_json(source/'run_index.json');audits=[];steps=[];milestones=[];actions=[]
    for rec in records:
        folder=source/rec['run'];manifest=read_json(folder/'export_manifest.json')
        for section in ('source','exports'):
            for name,expected in manifest[section].items():
                if file_hash(folder/name)!=expected:raise RuntimeError('HISTORICAL_HASH:'+str(folder/name))
        if 'sealed_archive' in rec and file_hash(source/rec['sealed_archive'])!=rec['sealed_sha256']:raise RuntimeError('SEALED_HASH')
        checkpoint=audit_log_checkpoint(folder)
        if audit_run(folder)!=checkpoint['task_count']:raise RuntimeError('HISTORICAL_AUDIT')
        audits.append({'run':rec['run'],'task_count':checkpoint['task_count'],'hashes_matched':True})
        # Prior heldout is now analysis/development material, not a new final test.
        if rec['stage'] not in ('development','heldout') or '/base' not in rec['dataset_root']:continue
        public_queries={t['public']['task_id']:t['public']['query_text'] for t in map(json.loads,(source/rec['dataset_root']/'10000'/'tasks.jsonl').read_text().splitlines())}
        for bundle in sorted((folder/'task_bundles').glob('*.json')):
            value=read_json(bundle);task=value['task'];events=value['events']
            if task['dataset_scale_count']!=10000 or task['open_budget_count'] not in (8,512):continue
            key={'run':rec['run'],'variant':rec['variant'],'task_id':task['task_id'],
                 'budget':task['open_budget_count'],'scale':task['dataset_scale_count'],'kind':task['tags']['interference'],'method_parameters':json.dumps(task['method_identity']['parameters'],sort_keys=True)}
            gold=set(task['hidden_truth']['gold_memory_ids']);supports=[set(s) for s in task['hidden_truth']['supports']]
            bodies={r['memory_id']:r['text'] for r in task['candidate_evidence']}
            opened=set();retrieved=set();entities={e for pair in re.findall(r'(\S+) reaches (\S+)',public_queries[task['task_id']]) for e in pair};relations=set();navigation=set();sources=defaultdict(set)
            lastquery='';calls=0;drought=0;taskrows=[];queryrows=[];candidateparents={};selected=None
            a=b=None;first_b_ms=None;first_b_calls=None
            for event in events:
                kind=event['event_type'];p=event['payload'];seq=event['sequence_count'];elapsed=float(p.get('observed_elapsed_ms',0))
                aid=digest([folder.name,task['task_id'],task['open_budget_count'],task['seed'],seq])
                if kind=='method_trace' and p.get('kind')=='branch_selected':selected=dict(p)
                if kind=='retrieval_request':
                    calls+=1;lastquery=ast.literal_eval(p['arguments'])['query']
                    queryrows.append({'action_id':aid,'query':lastquery,'eligible_sources':sorted(sources.get(lastquery,set())),
                        'open_ordinal_at_query':len(opened),'calls':calls})
                if kind=='retrieval':
                    hits=ast.literal_eval(p['returned_candidates']);repeated=sum(h['memory_id'] in opened for h in hits)
                    retrieved.update(h['memory_id'] for h in hits)
                    actions.append({**key,'action_id':aid,'event_sequence':seq,'action_type':'retrieval',
                        'query':lastquery,'returned_count':len(hits),'already_opened_hits':repeated,
                        'online_open_count_before':len(opened),'online_retrieved_count_after':len(retrieved),
                        'online_eligible_source_ids':json.dumps(sorted(sources.get(lastquery,set()))),
                        'historical_exact_frontier_snapshot':'unavailable; do not impute'})
                if kind!='legal_open':continue
                mid=p['memory_id'];ordinal=len(opened)+1;previous_supports=sum(s<=opened for s in supports)
                pre={'opens':len(opened),'retrieved_count':len(retrieved),'observed_entities':len(entities),
                    'observed_relations':len(relations),'navigation_relations':len(navigation),'navigation_drought':drought,'query_calls':calls}
                new_entities=[];newrelation=False;newnav=False
                try:
                    triple=json.loads(bodies[mid].rsplit(' | ',1)[1])
                    if not isinstance(triple,list) or len(triple)!=3 or not all(type(x) is str for x in triple):raise ValueError()
                    u,r,v=triple;new_entities=sorted({u,v}-entities);entities.update((u,v))
                    newrelation=tuple(triple) not in relations;relations.add(tuple(triple))
                    if r in ('link','inverse_link','alias') and u!=v:
                        newnav=tuple(triple) not in navigation;navigation.add(tuple(triple))
                    for e in (u,v):sources[e].add(mid)
                except (KeyError,IndexError,ValueError):pass
                drought=0 if newnav else drought+1;opened.add(mid)
                complete=sum(s<=opened for s in supports)
                if complete and a is None:a=ordinal
                if gold and gold<=opened and b is None:b=ordinal;first_b_ms=elapsed;first_b_calls=calls
                query=(selected or {}).get('query',lastquery)
                row={**key,'action_id':aid,'event_sequence':seq,'open_ordinal':ordinal,'memory_id':mid,'query':query,
                    'branch_id':digest([folder.name,task['task_id'],task['open_budget_count'],query]),
                    'recorded_parent_memory_id':(selected or {}).get('parent_memory_id',''),
                    'online_state_before':json.dumps(pre,sort_keys=True),'new_entity_count':len(new_entities),
                    'new_relation':newrelation,'new_navigation_relation':newnav,'navigation_drought_after':drought,
                    'direct_reference_gain':int(mid in gold),'complete_set_gain':complete-previous_supports,
                    'evidence_recall':len(opened&gold)/len(gold) if gold else None,
                    'support_set_recall':complete/len(supports) if supports else None,
                    'calls_at_open':calls,'elapsed_ms':elapsed,'causal_necessity':'not established',
                    'historical_exact_frontier_snapshot':'unavailable; eligible provenance only'}
                taskrows.append(row)
            for row in taskrows:
                k=row['open_ordinal'];mid=row['memory_id']
                later=[q for q in queryrows if q['open_ordinal_at_query']>=k and mid in q['eligible_sources']]
                row['later_eligible_navigation_query_count']=len(later)
                row['phase']='negative_NA' if not gold else 'before_or_at_A' if a is None or k<=a else 'A_to_B' if b is None or k<=b else 'after_B'
                steps.append(row)
            milestones.append({**key,'positive_defined':bool(gold),'A_first_support_opens':a,'B_all_reference_opens':b,
                'C_final_opens':len(opened),'A_to_B_opens':b-a if a is not None and b is not None else None,
                'B_to_C_opens':len(opened)-b if b is not None else None,
                'B_calls':first_b_calls,'C_calls':calls,'B_elapsed_ms':first_b_ms,
                'stop_reason':task['search_diagnostics'].get('stop_reason','defined_passes_completed'),
                'status':task['status'],'gold_count':len(gold),'support_set_count':len(supports)})
    write_csv(out/'open_actions.csv',steps);write_csv(out/'retrieval_actions.csv',actions);write_csv(out/'milestones.csv',milestones)
    windows=[];signal=[];segments=[]
    bykey=defaultdict(list)
    for row in steps:bykey[(row['run'],row['task_id'],row['budget'])].append(row)
    for key,rows in bykey.items():
        m=next(m for m in milestones if (m['run'],m['task_id'],m['budget'])==key)
        for patience in (4,8):
            first=next((r for r in rows if r['open_ordinal']>=8 and r['navigation_drought_after']>=patience),None)
            signal.append({'run':key[0],'task_id':key[1],'budget':key[2],'patience':patience,
                'trigger_opens':first['open_ordinal'] if first else None,'B_opens':m['B_all_reference_opens'],
                'before_B':bool(first and m['positive_defined'] and (m['B_all_reference_opens'] is None or first['open_ordinal']<m['B_all_reference_opens'])),
                'interpretation':'offline signal probe, not deployed decision'})
        for begin in range(0,len(rows),4):
            part=rows[begin:begin+4]
            windows.append({'run':key[0],'task_id':key[1],'budget':key[2],'start':begin+1,'end':begin+len(part),
                'reference_gain':sum(r['direct_reference_gain'] for r in part),'new_navigation_relations':sum(r['new_navigation_relation'] for r in part),
                'eligible_later_navigation_queries':sum(r['later_eligible_navigation_query_count'] for r in part),
                'scope':'descriptive four-open window; zero immediate gain does not prove removable'})
    write_csv(out/'windows.csv',windows);write_csv(out/'signal_probes.csv',signal)
    positives=[m for m in milestones if m['positive_defined'] and m['budget']==512]
    late=[r for r in signal if r['budget']==512 and r['before_B']]
    atomic_json(out/'audit.json',{'all_matched':True,'run_count':len(audits),'task_count':sum(r['task_count'] for r in audits),'runs':audits,
        'historical_limitation':'Old full decision snapshots and complete many-parent branch provenance are unavailable. Derived pre-action fields use only prior legal events and bodies. No missing state is invented.',
        'old_heldout_reclassified_as_development':True})
    atomic_json(out/'diagnostic_summary.json',{'analyzed_task_budget_records':len(milestones),'open_action_count':len(steps),
        'high_budget_positive_records':len(positives),'false_early_signal_count_including_multiple_methods':len(late),
        'hypotheses':['Stopping solely on short novelty drought can confuse unexplored evidence with saturation.',
                      'Cached result batches and repeated hits can delay useful branches; visible batch yield can inform scheduling.',
                      'Freezing one query to one new open per turn can continue opening low-novelty endpoint competition after coverage.'],
        'not_causal_proof':True})
    (out/'REPORT.md').write_text('# 第0—1批历史轨迹诊断\n\n'+
        f'已核对{len(audits)}个历史运行、{sum(r["task_count"] for r in audits)}条记录。分析1万条原开发/旧测试、K8/512；旧测试现在仅作开发。\n\n'+
        'open_actions.csv严格分开决策前可见字段与事后真值收益。后续可用来源不等于实际因果父节点。原始日志没有完整决策快照，必须用新插桩方法重跑基线补齐。\n\n'+
        '首先检验两个假设：可见新导航关系的连续缺失能否减少尾部访问；已观察批次的重复命中是否值得降低分支优先级。任何阈值都需新验证任务选择；首次完整路径不作为已覆盖全部支持集的证书。\n',encoding='utf-8')
    return out

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();print(diagnose_history(a.source,a.output))

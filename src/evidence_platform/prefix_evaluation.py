"""Independent offline trajectory evaluator. Never imported by search methods."""
import ast
import json
from pathlib import Path
from .util import atomic_json,file_hash,read_json
from .research_reporting import write_csv
from .audit import audit_run,audit_log_checkpoint

THRESHOLDS=(.25,.5,.75,.9,1.)

def evaluate_run(folder):
    folder=Path(folder);audit_log_checkpoint(folder);audit_run(folder)
    manifest=read_json(folder/'run_manifest.json')
    for name in ('events.jsonl','tasks.jsonl'):
        if file_hash(folder/name)!=manifest['environment'][name.split('.')[0]+'_sha256']:raise RuntimeError('PREFIX_SOURCE_HASH')
    metrics=[];prefixes=[];thresholds=[];roles=[];cases=[]
    with (folder/'events.jsonl').open() as events,(folder/'tasks.jsonl').open() as tasks:
        for line in tasks:
            log=json.loads(line);truth=log['hidden_truth'];gold=set(truth['gold_memory_ids']);supports=[set(s) for s in truth['supports']]
            key={'task_id':log['task_id'],'scale':log['dataset_scale_count'],'budget':log['open_budget_count'],
                 'kind':truth['tags']['interference'],'method':log['method_identity']['name']}
            bodies={r['memory_id']:r['text'] for r in log['candidate_evidence']}
            opened=set();retrieved=set();calls=returned=ops=peak=0;last_query='';used_cues=set();observed_entities={};contexts={};task_prefix=[];trace_count=0
            end_ms=0
            while True:
                event=json.loads(next(events));kind=event['event_type'];p=event['payload'];ms=float(p.get('observed_elapsed_ms','0'))
                if kind=='worker_resource_sample':peak=max(peak,int(p['peak_memory_bytes']))
                if kind=='retrieval_request':
                    calls+=1;last_query=ast.literal_eval(p['arguments'])['query'];used_cues.add(last_query)
                if kind=='retrieval':
                    hits=ast.literal_eval(p['returned_candidates']);returned+=len(hits);retrieved.update(h['memory_id'] for h in hits)
                if kind=='method_trace':
                    trace_count+=1
                    if 'analysis_operation_count' in p:ops=max(ops,int(p['analysis_operation_count']))
                    if p.get('kind')=='open_context':contexts[p['memory_id']]=dict(p)
                if kind=='legal_open':
                    mid=p['memory_id'];opened.add(mid)
                    try:
                        fact=json.loads(bodies[mid].rsplit(' | ',1)[1]);observed_entities[mid]=[fact[0],fact[2]]
                    except (KeyError,IndexError,ValueError):pass
                    er=len(opened&gold)/len(gold) if gold else None
                    sr=sum(s<=opened for s in supports)/len(supports) if supports else None
                    row={**key,'open_count':len(opened),'memory_id':mid,'query':last_query,
                         'retrieval_calls':calls,'returned_candidates':returned,'elapsed_ms':ms,
                         'sampled_worker_peak_bytes':peak,'policy_analysis_operations':ops if key['method'] in ('SpindleSearch','AdaptiveSpindleSearch') else None,
                         'evidence_recall':er,'support_set_recall':sr,'event_sequence':event['sequence_count']}
                    task_prefix.append(row)
                if kind=='task_end':end_ms=ms;break
            prefixes.extend(task_prefix)
            reason=log['search_diagnostics'].get('stop_reason')
            if not reason:
                reason=('budget_reached' if len(opened)>=key['budget'] else 'defined_passes_completed') if log['status']=='completed' else log['status']+':'+log['error_code']
            metrics.append({**key,'status':log['status'],'stop_reason':reason,
                'evidence_recall':log['evidence_recall_at_k'],'support_set_recall':log['complete_support_set_recall'],
                'candidate_precision':log['submitted_candidate_precision'],'opens':len(opened),
                'retrieval_calls':log['ledger']['retrieval_call_count'],'returned_candidates':returned,
                'unique_observed_entities':len({v for es in observed_entities.values() for v in es}),
                'opened_structured_relations':len(observed_entities),'trace_event_count':trace_count,
                'policy_analysis_operations':ops if key['method'] in ('SpindleSearch','AdaptiveSpindleSearch') else None,
                'elapsed_ms':log['phase_one_elapsed_ms'],'worker_peak_bytes':log['worker_peak_memory_bytes'],
                'miss_never_retrieved':len(gold-retrieved),'miss_retrieved_not_opened':len((gold&retrieved)-opened),
                'miss_opened_not_submitted':len((gold&opened)-set(log['candidate_memory_ids']))})
            for metric in ('evidence_recall','support_set_recall'):
                defined=bool(gold if metric=='evidence_recall' else supports)
                for level in THRESHOLDS:
                    first=next((r for r in task_prefix if r[metric] is not None and r[metric]>=level),None)
                    thresholds.append({**key,'metric':metric,'threshold':level,
                        'status':'not_applicable' if not defined else 'reached' if first else 'not_reached',
                        'first_opens':first['open_count'] if first else None,
                        'first_calls':first['retrieval_calls'] if first else None,
                        'first_returned_candidates':first['returned_candidates'] if first else None,
                        'first_elapsed_ms':first['elapsed_ms'] if first else None,
                        'first_sampled_worker_peak_bytes':first['sampled_worker_peak_bytes'] if first else None,
                        'first_policy_analysis_operations':first['policy_analysis_operations'] if first else None,
                        'stop_opens':len(opened),'stop_calls':calls,'stop_elapsed_ms':log['phase_one_elapsed_ms'],
                        'excess_opens':len(opened)-first['open_count'] if first else None,
                        'excess_calls':calls-first['retrieval_calls'] if first else None,
                        'excess_elapsed_ms':max(0,log['phase_one_elapsed_ms']-first['elapsed_ms']) if first else None})
            for r in task_prefix:
                mid=r['memory_id'];entities=observed_entities.get(mid,[])
                later_queries={x['query'] for x in task_prefix if x['open_count']>r['open_count']}
                navigation=bool(set(entities)&later_queries)
                roles.append({**key,'open_ordinal':r['open_count'],'memory_id':mid,
                    'support_evidence':mid in gold,'later_used_entity_cue':navigation,
                    'observed_role':'support' if mid in gold else 'navigation_observed' if navigation else 'no_observed_later_gain',
                    'query':r['query'],'context':json.dumps(contexts.get(mid,{}),ensure_ascii=False),
                    'causal_necessity':'not_established_by_trace'})
            if gold-opened or (task_prefix and len(opened)>len(gold)*3):
                cases.append(f"- {key['task_id']} / {key['kind']} / K={key['budget']}：打开 {len(opened)}，检索 {calls}，证据召回 {log['evidence_recall_at_k']}，支持集召回 {log['complete_support_set_recall']}；停止 {reason}；未被检索的真值 {len(gold-retrieved)}，已检索未打开 {len((gold&retrieved)-opened)}。")
        if events.readline():raise RuntimeError('PREFIX_EXTRA_EVENTS')
    for name,rows in [('prefix_metrics.csv',metrics),('prefixes.csv',prefixes),('threshold_costs.csv',thresholds),('access_roles.csv',roles)]:write_csv(folder/name,rows)
    (folder/'cases.md').write_text('# 轨迹案例\n\n'+ '\n'.join(cases)+'\n',encoding='utf-8')
    atomic_json(folder/'prefix_manifest.json',{'source':{n:file_hash(folder/n) for n in ('tasks.jsonl','events.jsonl')},
        'exports':{n:file_hash(folder/n) for n in ('prefix_metrics.csv','prefixes.csv','threshold_costs.csv','access_roles.csv','cases.md')},
        'task_count':len(metrics),'prefix_count':len(prefixes),
        'interpretation':'Thresholds are per-task retrospective prefixes, not online feedback. Negative cases N/A. Memory is sampled ru_maxrss at IPC boundaries; analysis operations count graph/scoring work for Spindle variants, excluding snapshot/bookkeeping; not a complete compute cost.'})
    return metrics,thresholds

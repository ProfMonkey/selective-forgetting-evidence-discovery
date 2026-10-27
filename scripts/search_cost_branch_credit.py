"""One-step observed-only fairness counterfactuals, not estimates of full-trajectory SR."""
from pathlib import Path
import json,collections
from search_cost_diagnose import OUT,write

def diagnose(rows):
    output=[]
    for row in rows:
        if row['repetition']!=0 or row['method']=='rank_best':continue
        es=[json.loads(x) for x in Path(row['report']).with_suffix('.jsonl').read_text().splitlines()]
        turn={};shared={};depth={};ranks={};opened=set();selection=0;c=collections.Counter();details=[];state=None
        for e in es:
            if e['kind']=='exposure':opened.add(e['mid'])
            if e.get('action')!='native_policy_trace':continue
            n=e['native'];kind=n['kind']
            if kind=='branch_created':q=n['query'];turn[q]=0;shared[q]=0;depth[q]=n['depth']
            if kind=='ranking_observed':
                for i,mid in enumerate(n['ranked_ids'],n['offset']+1):ranks.setdefault(mid,{})[n['query']]=i
            if kind=='v3_selection_state':state=n
            if kind!='candidate_selected':continue
            selection+=1;rr=n['query_ranks'];c['multi_query_opens']+=int(len(rr)>1)
            if n['fairness_turn']:
                c['fairness_turns']+=1;live={q for mid,v in ranks.items() if mid not in opened for q in v}
                old=min(live,key=lambda q:(turn[q],depth[q],q));new=min(live,key=lambda q:(shared[q],depth[q],q));assert n['query']==old
                c['forced_branch_already_shared_served']+=int(shared[old]>turn[old]);c['credit_order_changes']+=int(old!=new)
                if old!=new:
                    available={mid:v for mid,v in ranks.items() if mid not in opened and new in v}
                    def w(q):return 1.5 if state is not None and state['boundary'][q]=='OBSERVED_BOUNDARY' else 1.
                    chosen=min(available,key=lambda mid:(-sum(w(q)/(60+rank) for q,rank in available[mid].items()),min(available[mid].values()),mid))
                    c['one_step_selection_changes']+=int(chosen!=n['memory_id'])
                    details.append(dict(event=e['seq'],step=selection,origin_forced=old,credited_forced=new,origin_turn=turn[old],shared_turn=shared[old],actual=n['memory_id'],one_step_counterfactual=chosen))
            turn[n['query']]=selection
            for q in rr:shared[q]=selection
        output.append(dict(task_id=row['task_id'],method=row['method'],K=row['K'],stratum=row['stratum'],variant=row['variant'],counts=dict(c),witnesses=details))
    return output

if __name__=='__main__':
    result=diagnose(json.loads((OUT/'DIAGNOSTIC_TASKS.json').read_text()))
    previous=OUT/'BRANCH_CREDIT_DIAG.json'
    if previous.exists():assert result==json.loads(previous.read_text())
    write(OUT/'BRANCH_CREDIT_RECHECK.json',dict(full_recheck_equal=True,rows=result))
    print('CREDIT_RECHECK',len(result))

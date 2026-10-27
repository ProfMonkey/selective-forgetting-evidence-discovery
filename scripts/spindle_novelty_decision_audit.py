"""One-step arithmetic checks on preserved historical states, not strategy replay."""
from pathlib import Path
import json,sys

def main():
    root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'evidence/spindle-novelty-audit-20261027'
    ts=json.loads((root/'TRACE_WITNESSES.json').read_text())
    keys=sorted({(t['cohort'],t['task_id'],t['K']) for t in ts})
    out=[]
    for cohort,tid,K in keys:
        m={t['method']:t for t in ts if (t['cohort'],t['task_id'],t['K'])==(cohort,tid,K)}
        b=m['spindle_boundary_priority_v3'];v=m['spindle_rank_aware_v1'];r=m['rank_best']
        x=dict(cohort=cohort,task_id=tid,K=K,boundary_SR=b['SR_recomputed'],v1_SR=v['SR_recomputed'],rank_best_SR=r['SR_recomputed'])
        x['boundary_zero_reference_opens']=sum(not z['new_reference_facts'] for z in b['steps'])
        x['rank_best_zero_reference_opens']=sum(not z['new_reference_facts'] for z in r['steps'])
        diff=next((i for i,(s,t) in enumerate(zip(b['steps'],v['steps'])) if s['memory_id']!=t['memory_id']),None)
        x['first_open_divergence']=None if diff is None else diff+1
        x['rank_best_initial_query']=r['queries'][0]['query']
        if diff is not None:
            bs,vs=b['steps'][diff],v['steps'][diff]
            e=bs['selection_event'];state=next(z for z in b['boundary_states'] if z['seq']==bs['boundary_state_event_seq'])
            n=e['native'];a=state['native']['available_ranks']
            assert not n['fairness_turn'],'FAIRNESS_REQUIRES_SAME_ELIGIBILITY_RECONSTRUCTION'
            def plain(mid):return sum(1/(60+rank) for rank in a[mid].values())
            plainmid=min(a,key=lambda mid:(-plain(mid),min(a[mid].values()),mid))
            weights={q:1.5 if value=='OBSERVED_BOUNDARY' else 1. for q,value in state['native']['boundary'].items()}
            def weighted(mid):return sum(weights.get(q,1.)/(60+rank) for q,rank in a[mid].items())
            assert min(a,key=lambda mid:(-weighted(mid),min(a[mid].values()),mid))==bs['memory_id']
            x.update(v3_event_seq=e['seq'],state_event_seq=state['seq'],fairness_turn=False,v3_mid=bs['memory_id'],v1_mid=vs['memory_id'],plain_RRF_mid_same_state=plainmid,plain_winner_matches_actual_v1=plainmid==vs['memory_id'],selected_branch_weights=n['branch_weights'],v3_mid_base_score=plain(bs['memory_id']),plain_mid_base_score=plain(plainmid),v3_mid_weighted_score=weighted(bs['memory_id']),plain_mid_weighted_score=weighted(plainmid),v3_new_reference_facts=bs['new_reference_facts'],v1_new_reference_facts=vs['new_reference_facts'])
        x['boundary_completed_routes_by_open']=[len(z['complete_routes']) for z in b['steps']]
        x['v1_completed_routes_by_open']=[len(z['complete_routes']) for z in v['steps']]
        x['rank_best_completed_routes_by_open']=[len(z['complete_routes']) for z in r['steps']]
        out.append(x)
    dest=root/'DECISION_RECHECK.json'
    with dest.open('x') as f:json.dump(out,f,ensure_ascii=False,indent=2)
    differing=[x for x in out if x['first_open_divergence'] is not None]
    assert len(out)==26 and len(differing)==22 and all(x['plain_winner_matches_actual_v1'] for x in differing)
    print(json.dumps(dict(cases=len(out),first_divergences=len(differing),same_state_plain_matches_v1=True,search_executions=0)))
if __name__=='__main__':main()

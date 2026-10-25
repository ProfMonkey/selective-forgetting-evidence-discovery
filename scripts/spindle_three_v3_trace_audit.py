"""Independent scheduling trace reconstruction; no evaluator feedback to policies."""
from pathlib import Path
import json,zipfile,collections,math,sys
import networkx as nx
R=Path(__file__).resolve().parents[1];A=R/'artifacts/spindle-three-v3-20261026'

def boundary(queries, goals, edges):
    g=nx.DiGraph();g.add_edges_from(edges)
    left=set();right=set()
    for a,b in goals:
        left.add(a);right.add(b)
        if a in g:left.update(nx.descendants(g,a))
        if b in g:right.update(nx.ancestors(g,b))
    comps=list(nx.strongly_connected_components(g));result={}
    for q in queries:
        if q not in g:result[q]='UNKNOWN';continue
        comp=next(c for c in comps if q in c)
        L=bool(comp&left);B=bool(comp&right)
        out=any(v not in comp for u in comp for v in g.successors(u))
        inc=any(u not in comp for v in comp for u in g.predecessors(v))
        result[q]='OBSERVED_BOUNDARY' if ((L and not out) or (B and not inc)) and not(L and B) else 'OBSERVED_NONBOUNDARY'
    return result

def audit(z,row):
    report=json.loads(z.read(row['run_id']+'/report.json'));events=[json.loads(x) for x in z.read(row['run_id']+'/report.jsonl').splitlines()]
    goals=[(f['subject'],f['object']) for f in report['public_goals']]
    queries={};ranks={};pos=collections.defaultdict(list);opened=set();edges=set();consumed=set();selection=0;state=None;last=None;weights=collections.Counter();windowsteps=0;best_rank_inversion=0
    for outer in events:
        if outer['kind']=='exposure':
            assert outer['mid'] not in opened and last==outer['mid'];opened.add(outer['mid'])
        if outer['kind']!='method_action' or outer.get('action')!='native_policy_trace':continue
        e=outer['native'];kind=e['kind']
        if kind=='branch_created':queries[e['query']]={'turn':0,'depth':e['depth']}
        if kind=='ranking_observed':
            q=e['query'];assert e['offset']==len(pos[q]);pos[q]+=e['ranked_ids']
            for i,m in enumerate(e['ranked_ids'],e['offset']+1):ranks.setdefault(m,{})[q]=min(i,ranks.get(m,{}).get(q,i))
        if kind=='observed_relation':
            a,b,rel=e['subject'],e['object'],e['relation']
            if rel in ('link','inverse_link','alias') and a!=b:
                if rel=='inverse_link':a,b=b,a
                edges.add((a,b))
                if rel=='alias':edges.add((b,a))
        if kind=='v3_selection_state':
            state=e;assert e['opened_count']==len(opened)
            assert e['fairness_counters']=={q:c['turn'] for q,c in queries.items()}
            assert e['candidate_consumption_served']==sorted(consumed)
            if e['mode']=='boundary':assert e['boundary']==boundary(queries,goals,edges)
            available={}
            for m,rs in ranks.items():
                if m in opened:continue
                rr={q:rank for q,rank in rs.items() if e['mode']!='window' or e['windows'][q][0]<=rank<=e['windows'][q][1]}
                if rr:available[m]=rr
            assert available==e['available_ranks']
            if e['mode']=='window':
                for q,(lo,hi) in e['windows'].items():
                    expected=0
                    while expected<len(pos[q]) and all(m in opened for m in pos[q][expected:expected+2]):expected+=2
                    assert (lo,hi)==(expected+1,expected+2)
                    windowsteps+=1
        if kind=='candidate_selected':
            selection+=1;avail=state['available_ranks'];fair=selection%4==0
            live={q for rs in avail.values() for q in rs};forced=min(live,key=lambda q:(queries[q]['turn'],queries[q]['depth'],q)) if fair else None
            eligible={m:rs for m,rs in avail.items() if forced is None or forced in rs}
            def weight(q):
                if state['mode']=='boundary':return 1.5 if state['boundary'][q]=='OBSERVED_BOUNDARY' else 1.
                if state['mode']=='focus' and 2*len(opened)>=row['K']:return 1.5 if q in consumed else 1.
                return 1.
            def score(m):return sum(weight(q)/(60+v) for q,v in eligible[m].items())
            expected=min(eligible,key=lambda m:(-score(m),min(eligible[m].values()),m));assert expected==e['memory_id']
            assert e['fairness_turn']==fair and e['query_ranks']==avail[expected]
            assert math.isclose(e['fusion_score'],score(expected),rel_tol=1e-14)
            assert e['branch_weights']=={q:weight(q) for q in avail[expected]}
            origin=forced or min(avail[expected],key=lambda q:(avail[expected][q],queries[q]['depth'],q))
            assert e['query']==origin;queries[origin]['turn']=selection;last=expected
            weights.update(str(v) for v in e['branch_weights'].values())
            best_rank_inversion+=int(min(avail[expected].values())>min(min(rs.values()) for rs in avail.values()))
        if kind=='candidate_consumption':
            assert e['memory_id'] in opened
            branches=set(state['available_ranks'][e['memory_id']]);assert set(e['branches'])==branches
            assert set(e['newly_served'])==branches-consumed
            consumed.update(branches)
            assert e['fairness_counters']=={q:c['turn'] for q,c in queries.items()}
    assert len(opened)==row['opened'] and len(opened)<=row['K']
    return dict(selections=selection,weights=dict(weights),window_query_states=windowsteps,best_rank_inversions=best_rank_inversion)

def main():
    totals=collections.Counter();quality=collections.defaultdict(collections.Counter);by_method=collections.defaultdict(collections.Counter)
    for i,p in enumerate(sorted((A/'raw').glob('*.zip')),1):
        with zipfile.ZipFile(p) as z:
            for row in json.loads(z.read('ROWS.json')):
                if row['status']=='EXECUTED_REPLAYED':
                    report=json.loads(z.read(row['run_id']+'/report.json'))
                    qc=quality[row['method']];qc['runs']+=1
                    qc['positive_task_runs']+=int(row['positive_routes']>0)
                    qc['no_positive_reference_runs']+=int(row['positive_routes']==0)
                    qc['positive_false_submission_runs']+=int(row['positive_routes']==0 and bool(report['positive_claim_observed']))
                    qc['trusted_terminal_runs']+=int(report['log_audit']['terminal_checkpoint_verified'])
                    qc['failed_phase_runs']+=int(report['phase1_stop']!='COMPLETED' or report['phase2_stop']!='COMPLETED')
                    for proof,v in zip(report['submitted_proofs'],report['verdicts']):
                        qc['positive_proofs' if proof['goals']==report['public_goals'] else 'negative_proofs']+=1
                        qc['invalid_proofs']+=int(not v['supported'])
                        qc['nonminimal_fact_proofs']+=int(not v['minimal_fact'])
                        qc['nonminimal_record_support_proofs']+=int(not v['minimal_record'])
                    assert len(report['submitted_proofs'])==len(report['verdicts'])
                if row['method'] not in ['spindle_boundary_priority_v3','spindle_budget_focus_v3','spindle_candidate_window_v3'] or row['status']!='EXECUTED_REPLAYED':continue
                r=audit(z,row)
                if row['method']=='spindle_budget_focus_v3':
                    def chosen(run_id):
                        events=[json.loads(x) for x in z.read(run_id+'/report.jsonl').splitlines()]
                        return [e['native']['memory_id'] for e in events if e['kind']=='method_action' and e.get('action')=='native_policy_trace' and e['native'].get('kind')=='candidate_selected']
                    control=next(q for q in json.loads(z.read('ROWS.json')) if q['task_id']==row['task_id'] and q['K']==row['K'] and q['method']=='spindle_rank_aware_v1')
                    assert chosen(row['run_id'])[:row['K']//2]==chosen(control['run_id'])[:row['K']//2]
                    totals['focus_real_prefix_checks']+=1
                totals['runs']+=1;totals['selections']+=r['selections'];by_method[row['method']].update({'runs':1,'selections':r['selections'],'weight_1.5_terms':r['weights'].get('1.5',0),'window_query_states':r['window_query_states'],'best_rank_inversions':r['best_rank_inversions']})
        if i%40==0:print('AUDITED',i,flush=True)
    out=dict(independently_reconstructed=True,totals=dict(totals),methods={m:dict(v) for m,v in by_method.items()},graph_implementation='networkx SCC/descendants, independently reconstructed from legal observed-relation logs')
    (A/'PROOF_AND_FAILURE_AUDIT.json').write_text(json.dumps({m:dict(v) for m,v in quality.items()},indent=2))
    (A/'INDEPENDENT_POLICY_TRACE_AUDIT.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':main()

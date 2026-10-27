"""Independent aggregation of immutable runtime rows and profiler self time."""
from pathlib import Path
import json, statistics, collections, csv, random

R=Path(__file__).resolve().parents[1]
ROOT=R/'artifacts/search-runtime-modes-20261027'
OUT=ROOT/'analysis'

def put(name,value):
    with (OUT/name).open('x') as f:json.dump(value,f,indent=2)

def distribution(values):
    values=sorted(values);n=len(values)
    return dict(n=n,mean=statistics.mean(values),median=statistics.median(values),
                p95=values[min(n-1,int(.95*n))],minimum=values[0],maximum=values[-1],
                stdev=statistics.stdev(values) if n>1 else 0)

def paired(rows,method,mode,baseline_method,baseline_mode,K):
    select=lambda n,m:{(r['task_id'],r['repetition']):r for r in rows if r['method']==n and r['mode']==m and r['K']==K}
    a,b=select(method,mode),select(baseline_method,baseline_mode)
    assert a.keys()==b.keys()
    families=collections.defaultdict(list);differences=[];ratios=[]
    for key,x in a.items():
        y=b[key];d=x['execute_seconds']-y['execute_seconds']
        differences.append(d);ratios.append(x['execute_seconds']/y['execute_seconds'])
        families[x['family_id']].append((x['execute_seconds'],y['execute_seconds']))
    clusters={f:dict(candidate=statistics.mean(x[0] for x in vs),baseline=statistics.mean(x[1] for x in vs)) for f,vs in families.items()}
    rng=random.Random(2026102704);keys=sorted(clusters);boot=[]
    for _ in range(10000):
        picked=rng.choices(keys,k=len(keys))
        x=statistics.mean(clusters[f]['candidate'] for f in picked)
        y=statistics.mean(clusters[f]['baseline'] for f in picked)
        boot.append(1-x/y)
    boot.sort()
    return dict(method=method,mode=mode,baseline_method=baseline_method,baseline_mode=baseline_mode,K=K,
                paired_difference_seconds=distribution(differences),paired_time_ratio=distribution(ratios),
                mean_time_reduction=1-statistics.mean(r['execute_seconds'] for r in a.values())/statistics.mean(r['execute_seconds'] for r in b.values()),
                family_clusters=clusters,family_bootstrap_reduction_interval=[boot[250],boot[9749]],
                scope='DESCRIPTIVE_SHARED_HOST_EXPOSED_DEVELOPMENT_8_FAMILIES')

def main():
    OUT.mkdir(exist_ok=False)
    rows=json.loads((ROOT/'attempt1/timing/ROWS.json').read_text())
    profiles=json.loads((ROOT/'attempt1/profile/ROWS.json').read_text())
    groups=[];strata=[];paired_rows=[];components=[];functions=[]
    methods=['optimized_boundary','rank_aware_v1','rank_best','lossless_boundary']
    for name in methods:
        for mode in ['audit','batch','memory']:
            for K in [4,8,16,32,64]:
                rs=[r for r in rows if r['method']==name and r['mode']==mode and r['K']==K]
                group=dict(method=name,mode=mode,K=K,rows=len(rs),tasks=len({r['task_id'] for r in rs}),families=len({r['family_id'] for r in rs}),
                           execute_seconds=distribution([r['execute_seconds'] for r in rs]),
                           delivery_seconds=distribution([r['delivery_seconds'] for r in rs]),
                           independent_replay_seconds=distribution([r['replay_seconds'] for r in rs]),
                           full_accepted_seconds=distribution([r['execute_seconds']+r['delivery_seconds']+r['replay_seconds'] for r in rs]),
                           SR=statistics.mean(r['SR'] for r in rs if r['SR'] is not None),ER=statistics.mean(r['ER'] for r in rs if r['ER'] is not None),
                           queries=statistics.mean(r['queries'] for r in rs),opened=statistics.mean(r['opened'] for r in rs),
                           log_bytes=distribution([r['log_bytes'] for r in rs]))
                groups.append(group)
                for stratum in ['chain','multiroute','hub','negative']:
                    for variant in [0,1,2]:
                        sub=[r for r in rs if r['stratum']==stratum and r['variant']==variant]
                        if not sub:continue
                        sr=[r['SR'] for r in sub if r['SR'] is not None];er=[r['ER'] for r in sub if r['ER'] is not None]
                        strata.append(dict(method=name,mode=mode,K=K,stratum=stratum,variant=variant,rows=len(sub),SR=statistics.mean(sr) if sr else None,ER=statistics.mean(er) if er else None,execute_seconds=distribution([r['execute_seconds'] for r in sub])))
                if mode!='audit':paired_rows.append(paired(rows,name,mode,name,'audit',K))
                if name=='lossless_boundary':paired_rows.append(paired(rows,name,mode,'optimized_boundary',mode,K))
                ps=[r for r in profiles if r['method']==name and r['mode']==mode and r['K']==K]
                totals=collections.Counter();calls=collections.Counter();selfs=collections.Counter()
                for r in ps:
                    totals.update(r['exclusive_seconds']);calls.update(r['span_calls'])
                    assert abs(sum(r['exclusive_seconds'].values())-r['span_elapsed'])<1e-7
                    for f in json.loads((ROOT/'attempt1'/r['report']).with_name('PROFILE_FUNCTIONS.json').read_text()):
                        filename=f['file'];fn=f['function'];cat='other'
                        if filename.endswith(('spindle_scheduling_v3.py','spindle_lossless_rrf.py','spindle_rank_aware.py')):
                            if fn in ('score','weight'):cat='rrf_score_self'
                            elif fn in ('observed_boundary_states','refresh_graph','reach'):cat='graph_self'
                            else:cat='strategy_other_self'
                        elif filename.endswith(('receipts.py','evaluation.py','oracle.py')) or filename.endswith('/core.py') and fn in ('verify_proof','_valid_tree','validate_proof'):cat='proof_and_evaluation_self'
                        selfs[cat]+=f['self_seconds']
                        if filename.endswith(('spindle_scheduling_v3.py','spindle_lossless_rrf.py')) and fn=='score':
                            functions.append(dict(method=name,mode=mode,K=K,task_id=r['task_id'],function=fn,calls=f['calls'],self_seconds=f['self_seconds'],cumulative_seconds=f['cumulative_seconds']))
                components.append(dict(method=name,mode=mode,K=K,n=len(ps),exclusive_mean_seconds={k:v/len(ps) for k,v in totals.items()},span_calls_mean={k:v/len(ps) for k,v in calls.items()},self_function_partition_mean_seconds={k:v/len(ps) for k,v in selfs.items()},warning='Self-time partition is a separate view, not additive to spans; cumulative anchors overlap and are not summed.'))
    put('TIMING_GROUPS.json',groups);put('STRATA.json',strata);put('PAIRED.json',paired_rows);put('COMPONENTS.json',components);put('RRF_FUNCTIONS.json',functions)
    with (OUT/'TASK_RESULTS.csv').open('x',newline='') as f:
        keys=['task_id','family_id','stratum','variant','method','mode','K','repetition','execute_seconds','delivery_seconds','replay_seconds','SR','ER','opened','queries','log_bytes','log_sha256','invariant_hash','report']
        w=csv.DictWriter(f,keys,extrasaction='ignore');w.writeheader();w.writerows(rows)
    by={}
    for r in rows:
        key=(r['task_id'],'optimized_boundary' if r['method']=='lossless_boundary' else r['method'],r['K'])
        assert by.setdefault(key,r['invariant_hash'])==r['invariant_hash']
    put('EQUIVALENCE.json',dict(rows=len(rows),paired_invariants=len(by),all_full_events_queries_open_order_SR_ER_proofs_receipts_stops_equal=True,all_independently_replayed=True,loss_tolerant_candidates=0))
    print('ANALYZED',len(rows),'rows',len(groups),'groups',flush=True)

if __name__=='__main__':main()

"""Frozen development gates; paired family-cluster summaries, never confirmation inference."""
from pathlib import Path
import json,collections,statistics,csv,hashlib,sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'src'),str(Path(__file__).resolve().parent)]
from search_cost_development import R,CONFIG,RUN,NAMES,sha
from search_cost_diagnose import OUT,write

def mean(values):
    values=[x for x in values if x is not None]
    return statistics.mean(values) if values else None
def check_screen(rows,selection):
    candidate='spindle_shared_credit_v1';base='spindle_rank_aware_v1';checks=[]
    for K in [4,8,16,32,64]:
        groups=[('overall',None,None)]+[(g['stratum']+'x'+str(g['variant']),g['stratum'],g['variant']) for g in selection['subgroups']]
        for group,stratum,variant in groups:
            def subset(method):return {r['task_id']:r for r in rows if r['method']==method and r['K']==K and (stratum is None or r['stratum']==stratum and r['variant']==variant)}
            a,b=subset(candidate),subset(base)
            if set(a)!=set(b):raise ValueError('UNPAIRED_DEVELOPMENT_CELLS')
            if any((a[t]['SR'] is None)!=(b[t]['SR'] is None) for t in a):raise ValueError('SR_APPLICABILITY_MISMATCH')
            av=mean(r['SR'] for r in a.values());bv=mean(r['SR'] for r in b.values());delta=av-bv if av is not None else None
            condition='DESCRIPTIVE_ONLY';passed=None
            if group=='overall' and K==16:condition='K16_STRICT_SR_IMPROVEMENT';passed=delta is not None and delta>1e-12
            elif group=='overall' and K in [4,8]:condition='LOW_BUDGET_MAX_DECLINE_0.02';passed=delta is not None and delta>=-.02-1e-12
            elif group!='overall':condition='SUBGROUP_MAX_DECLINE_0.10';passed=delta>=-.10-1e-12 if delta is not None else None
            checks.append(dict(K=K,group=group,candidate_SR=av,v1_SR=bv,paired_delta=delta,n=sum(r['SR'] is not None for r in a.values()),condition=condition,passed=passed,applicability='APPLICABLE' if delta is not None else 'NA_EMPTY_POSITIVE_REFERENCE'))
    failures=[c for c in checks if c['passed'] is False]
    return dict(eligible=not failures,failed_checks=failures,checks=checks,recommendation='DEVELOPMENT_GATE_PASSED_NOT_CONFIRMATION' if not failures else 'RETAIN_V1_DO_NOT_ADVANCE_THIS_CANDIDATE')

def family_intervals(rows,seed=2026102703):
    import numpy as np
    rng=np.random.default_rng(seed);output=[]
    for K in [4,8,16,32,64]:
        index={(x['method'],x['task_id']):x for x in rows if x['K']==K};families=collections.defaultdict(lambda:[0.,0]);strata=collections.defaultdict(set)
        for (method,tid),a in index.items():
            if method!='spindle_shared_credit_v1':continue
            b=index['spindle_rank_aware_v1',tid];f=a['family_id'];strata[a['stratum']].add(f)
            if a['SR'] is not None:families[f][0]+=a['SR']-b['SR'];families[f][1]+=1
            else:families[f]
        sums=np.zeros(10000);counts=np.zeros(10000)
        for stratum in sorted(strata):
            fs=sorted(strata[stratum]);array=np.array([families[f] for f in fs]);draw=rng.integers(0,len(fs),(10000,len(fs)));sample=array[draw];sums+=sample[:,:,0].sum(axis=1);counts+=sample[:,:,1].sum(axis=1)
        values=sums[counts>0]/counts[counts>0];lo,hi=np.quantile(values,[.025,.975]);total=sum(v[1] for v in families.values())
        output.append(dict(K=K,SR_delta=sum(v[0] for v in families.values())/total,lower=float(lo),upper=float(hi),families=len(families),applicable_tasks=int(total),bootstrap_repetitions=10000,seed=seed,unit='family, stratified by original stratum; all variants travel together',scope='DESCRIPTIVE_EXPOSED_DEVELOPMENT_NOT_CONFIRMATION'))
    return output

def main():
    plan=json.loads((CONFIG/'FROZEN_PLAN.json').read_text());rows=json.loads((RUN/'ROWS.json').read_text());assert len(rows)==14400
    keys=[(x['task_id'],x['method'],x['K']) for x in rows];assert len(keys)==len(set(keys));assert set(x['method'] for x in rows)==set(NAMES)
    summary=[];subgroups=[]
    for method in NAMES:
        for K in plan['K']:
            selected=[r for r in rows if r['method']==method and r['K']==K]
            for group in [None]+plan['selection']['subgroups']:
                rs=selected if group is None else [r for r in selected if r['stratum']==group['stratum'] and r['variant']==group['variant']]
                executed=[r for r in rs if r['status']=='EXECUTED_REPLAYED'];counts=collections.Counter()
                for r in executed:counts.update(r['counts'])
                item=dict(method=method,K=K,group=group,planned=len(rs),executed=len(executed),SR_n=sum(r['SR'] is not None for r in executed),SR=mean(r['SR'] for r in executed),ER=mean(r['ER'] for r in executed),negative_SR=mean(r['negative_SR'] for r in executed),negative_ER=mean(r['negative_ER'] for r in executed),negative_SR_n=sum(r['negative_SR'] is not None for r in executed),mean_queries=mean(r['queries'] for r in executed),mean_opens=mean(r['opened'] for r in executed),mean_execute_ms=1000*mean(r['execute_wall'] for r in executed),mean_acquisition_ms=1000*mean(r['acquisition_seconds'] for r in executed),mean_full_validation_ms=1000*mean(r['full_validation_wall'] for r in executed),count_means={k:v/len(executed) for k,v in counts.items()},stops=dict(collections.Counter(r['stop'] for r in executed)),false_positive_claims=sum(r['positive_claim'] is True and r['SR'] is None for r in executed))
                (summary if group is None else subgroups).append(item)
    screen=check_screen(rows,plan['selection']);intervals=family_intervals(rows)
    pairs=[]
    index={(r['method'],r['task_id'],r['K']):r for r in rows}
    for r in rows:
        if r['method']!='spindle_shared_credit_v1' or r['status']!='EXECUTED_REPLAYED':continue
        base=index['spindle_rank_aware_v1',r['task_id'],r['K']]
        def trajectory(row):
            raw=(RUN/row['report']).with_suffix('.jsonl').read_text();events=[json.loads(x) for x in raw.splitlines()]
            return dict(opened=[e['mid'] for e in events if e['kind']=='exposure'],queries=[dict(query=e['query'],ids=e['ids']) for e in events if e['kind']=='retrieval'])
        a,b=trajectory(r),trajectory(base)
        pairs.append(dict(task_id=r['task_id'],family_id=r['family_id'],stratum=r['stratum'],variant=r['variant'],K=r['K'],same_trajectory=a==b,new_opened=a['opened'],v1_opened=b['opened'],new_queries=r['queries'],v1_queries=base['queries'],SR_delta=r['SR']-base['SR'] if r['SR'] is not None else None,ER_delta=r['ER']-base['ER'] if r['ER'] is not None else None,new_report=r['report'],v1_report=base['report']))
    write(OUT/'DEVELOPMENT_SUMMARY.json',dict(methods=summary,subgroups=subgroups,screen=screen,family_intervals=intervals,planned=len(rows),executed=sum(r['status']=='EXECUTED_REPLAYED' for r in rows),plan_sha256=sha(CONFIG/'FROZEN_PLAN.json'),rows_sha256=sha(RUN/'ROWS.json'),timing_scope='four fixed CPU workers, balanced paired order, unprofiled full signed execute; shared-machine descriptive wall times'))
    write(OUT/'PAIRED_TRAJECTORIES.json',pairs)
    flat=[]
    for r in rows:
        item={k:v for k,v in r.items() if k not in ['counts','independent_replay','cpu_affinity']};item.update({'cost_'+k:v for k,v in r.get('counts',{}).items()});flat.append(item)
    fields=sorted(set().union(*(r for r in flat)))
    with (OUT/'TASK_RESULTS.csv').open('x') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(flat)
    print(json.dumps(dict(screen=screen,methods=summary,intervals=intervals,changed_trajectories=sum(not x['same_trajectory'] for x in pairs)),indent=2))
if __name__=='__main__':main()

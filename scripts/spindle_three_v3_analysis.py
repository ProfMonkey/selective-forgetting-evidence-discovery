"""Preregistered dev-only accounting, paired estimates and fixed-weight bootstrap."""
from pathlib import Path
import sys,json,csv,hashlib,zipfile,statistics,collections
import numpy as np
R=Path(__file__).resolve().parents[1]
A=R/'artifacts/spindle-three-v3-20261026'
P=R/'configs/spindle-three-v3-20261026/FROZEN_PLAN.json'
D=R.parent/'dev-inputs/artifacts/closure-20261024/new-benchmark-v2'

def mean(xs):
    xs=[x for x in xs if x is not None]
    return statistics.mean(xs) if xs else None

def writecsv(path,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,keys);w.writeheader()
        w.writerows({k:json.dumps(v) if isinstance(v,(list,dict)) else v for k,v in r.items()} for r in rows)

def read_all(directory,plan):
    rows=[];archives=[]
    for p in sorted((directory/'raw').glob('*.zip')):
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            rr=json.loads(z.read('ROWS.json'));assert rr==json.loads((directory/'rows'/(p.stem+'.json')).read_text())
            for r in rr:
                assert r['split']=='development' and r['task_id'] in plan['task_ids']
                if r['status']=='EXECUTED_REPLAYED':
                    rp=r['run_id']+'/report.json';report=json.loads(z.read(rp))
                    assert hashlib.sha256(z.read(rp[:-5]+'.jsonl')).hexdigest()==r['log_sha256']==report['log_sha256']
                    assert report['opened']<=r['K'] and r['independent_replay']['metrics_recomputed']
                    assert not report['formal_admission']
            rows+=rr
        archives.append({'family':p.stem,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'rows':len(rr)})
    return rows,archives

def main():
    p=json.loads(P.read_text());rows,archives=read_all(A,p)
    exp={(t,m,k) for t in p['task_ids'] for m in p['methods'] for k in p['K']}
    actual=[(r['task_id'],r['method'],r['K']) for r in rows]
    assert len(actual)==len(set(actual))==len(exp) and set(actual)==exp
    failures=[r for r in rows if r['status']=='HARNESS_FAILED']
    assert not failures,'REPAIR_WITH_PRESERVED_FIRST_ATTEMPTS_REQUIRED'
    tasks={t['task_id']:t for t in json.loads((D/'TASKS.json').read_text()) if t['split']=='development'}
    truth=json.loads((D/'TRUTH.json').read_text())
    features={}
    for tid,t in tasks.items():
        fs=[f for facts in truth[tid]['records'].values() for f in facts]
        signatures=[json.dumps(v,sort_keys=True) for v in truth[tid]['records'].values()]
        features[tid]={'alias':any(f['relation']=='alias' for f in fs),
                       'inverse':any(f['relation']=='inverse_link' for f in fs),
                       'multifact':any(len(v)>1 for v in truth[tid]['records'].values()),
                       'copy':len(signatures)!=len(set(signatures)),
                       'time_shift':any(f['start']!=t['goal']['start'] or f['end']!=t['goal']['end'] for f in fs)}
    groups=[]
    for m in p['methods']:
        for k in p['K']:
            rs=[r for r in rows if r['method']==m and r['K']==k]
            subsets=[('all','all','all',rs)]
            subsets += [('variant','all',v,[r for r in rs if r['variant']==v]) for v in [0,1,2]]
            subsets += [('stratum_variant',g['stratum'],g['variant'],[r for r in rs if r['stratum']==g['stratum'] and r['variant']==g['variant']]) for g in p['subgroups']]
            for f in ['alias','inverse','multifact','copy','time_shift']:
                for yes in [False,True]:subsets.append(('feature',f,yes,[r for r in rs if features[r['task_id']][f]==yes]))
            for n in sorted({r['positive_routes'] for r in rs}):subsets.append(('route_count',str(n),'all',[r for r in rs if r['positive_routes']==n]))
            for scope,h,v,rr in subsets:
                pos=[r for r in rr if r['complete'] and r['positive_routes']>0]
                run=[r for r in rr if r['status']=='EXECUTED_REPLAYED']
                neg=[r for r in run if r['positive_routes']==0]
                groups.append({'method':m,'K':k,'scope':scope,'stratum':h,'variant':v,'n':len(rr),'positive_n':len(pos),'applicable_n':len(run),'negative_n':len(neg),
                    'SR':mean(r['SR'] for r in pos),'ER':mean(r['ER'] for r in pos),'proof_SR':mean(r['proof_SR'] for r in pos),
                    'proof_success':mean(float(r['proof_success']) for r in pos),
                    'negative_false_positive_count':sum(bool(r['proof_success']) for r in neg),
                    'NA_count':sum(r['status'].startswith('NOT_APPLICABLE') for r in rr),
                    **{x:mean(r.get(x) for r in run) for x in ['opened','queries','acquisition_seconds','pipeline_seconds']}})
    get=lambda m,k,scope='all',h='all',v='all':next(r for r in groups if (r['method'],r['K'],r['scope'],r['stratum'],r['variant'])==(m,k,scope,h,v))
    idx={(r['task_id'],r['method'],r['K']):r for r in rows}
    paired=[];family=collections.defaultdict(list)
    for tid,t in tasks.items():
        for k in p['K']:
            for m in p['methods'][3:]:
                for control in ['spindle_rank_aware_v1','spindle','rank_best']:
                    a=idx[tid,m,k];b=idx[tid,control,k]
                    r=dict(task_id=tid,family_id=t['family_id'],stratum=t['stratum'],variant=t['variant'],K=k,method=m,control=control,positive_routes=t['positive_routes'],delta_SR=a['SR']-b['SR'] if a['SR'] is not None and b['SR'] is not None else None,delta_queries=a.get('queries',0)-b.get('queries',0))
                    paired.append(r);family[t['family_id'],m,control,k].append(r)
    familyrows=[dict(family_id=f,method=m,control=c,K=k,positive_n=sum(r['delta_SR'] is not None for r in rr),delta_SR_macro=mean(r['delta_SR'] for r in rr),delta_queries=mean(r['delta_queries'] for r in rr)) for (f,m,c,k),rr in sorted(family.items())]
    # Joint sampling multiplicities: every method, K and variant uses same family draws.
    B=p['bootstrap']['replicates'];rng=np.random.default_rng(p['bootstrap']['seed'])
    counts={};positive=[t for t in tasks.values() if t['complete'] and t['positive_routes']>0]
    layers={h:[t for t in positive if t['stratum']==h] for h in sorted({t['stratum'] for t in positive})}
    for h,ts in layers.items():
        fs=sorted({t['family_id'] for t in tasks.values() if t['stratum']==h})
        counts[h]=(fs,rng.multinomial(len(fs),[1/len(fs)]*len(fs),size=B))
    intervals=[]
    for m in p['methods'][3:]:
        for c in ['spindle_rank_aware_v1','spindle','rank_best']:
            for k in p['K']:
                boot=np.zeros(B);point=0
                for h,ts in layers.items():
                    fs,mult=counts[h];den=np.array([sum(t['family_id']==f for t in ts) for f in fs])
                    num=np.array([sum(idx[t['task_id'],m,k]['SR']-idx[t['task_id'],c,k]['SR'] for t in ts if t['family_id']==f) for f in fs])
                    ds=mult@den;assert np.all(ds>0)
                    alpha=len(ts)/len(positive);boot+=alpha*(mult@num)/ds;point+=alpha*num.sum()/den.sum()
                lo,hi=np.quantile(boot,[.025,.975]);intervals.append(dict(method=m,control=c,K=k,delta_SR=point,lower=float(lo),upper=float(hi),replicates=B,scope='DEVELOPMENT_DESCRIPTIVE_FAMILY_CLUSTER_SENSITIVITY_NOT_CALIBRATED',fixed_stratum_positive_task_weights={h:len(ts)/len(positive) for h,ts in layers.items()}))
    candidates=[];checks=[]
    for m in p['methods'][3:]:
        delta=get(m,16)['SR']-get('spindle_rank_aware_v1',16)['SR']
        low={k:get(m,k)['SR']-get('spindle_rank_aware_v1',k)['SR'] for k in [4,8]}
        subs=[]
        for k in p['selection']['subgroup_K']:
            for g in p['subgroups']:
                a=get(m,k,'stratum_variant',g['stratum'],g['variant']);b=get('spindle_rank_aware_v1',k,'stratum_variant',g['stratum'],g['variant'])
                d=a['SR']-b['SR'] if a['SR'] is not None else None
                checks.append(dict(method=m,K=k,**g,delta_SR=d,condition='NOT_APPLICABLE_NO_POSITIVE_ROUTES' if d is None else 'PASS' if d>=-.10-1e-12 else 'FAIL'))
                if d is not None:subs.append(d)
        clean=all(r['phase1_stop']=='COMPLETED' and r['phase2_stop']=='COMPLETED' for r in rows if r['method']==m and r['status']=='EXECUTED_REPLAYED')
        eligible=delta>0 and min(low.values())>=-.02-1e-12 and min(subs)>=-.10-1e-12 and clean
        candidates.append(dict(method=m,K16_SR=get(m,16)['SR'],K16_delta_vs_v1=delta,K4_delta=low[4],K8_delta=low[8],worst_subgroup_delta=min(subs),clean_phases=clean,eligible=eligible,conditions=dict(K16_strict_increase=delta>0,K4_loss_within_2pp=low[4]>=-.02-1e-12,K8_loss_within_2pp=low[8]>=-.02-1e-12,subgroup_loss_within_10pp=min(subs)>=-.10-1e-12)))
    eligible=[x for x in candidates if x['eligible']]
    ordered=sorted(eligible,key=lambda x:(-get(x['method'],16)['SR'],-get(x['method'],8)['SR'],get(x['method'],16)['queries'],get(x['method'],16)['pipeline_seconds']))
    decision=dict(selected=ordered[0]['method'] if ordered else 'spindle_rank_aware_v1',candidates=candidates,ranking=[x['method'] for x in ordered],scope='DEVELOPMENT_ONLY_NOT_CONFIRMATORY')
    accounting=dict(planned=len(exp),actual_runs=sum(r['status']=='EXECUTED_REPLAYED' for r in rows),not_applicable=sum(r['status'].startswith('NOT_APPLICABLE') for r in rows),missing=0,duplicates=0,families=len(archives),tasks=len(tasks),positive_task_denominator=len(positive),cost_task_denominator=len([t for t in tasks.values() if t['complete']]),source_commits=sorted({r['code'] for r in rows}),phase_states=dict(collections.Counter(r.get('phase1_stop','NA')+'/'+r.get('phase2_stop','NA') for r in rows)))
    prior=list(csv.DictReader(open(A/'PRIOR_V2_PER_TASK_RESULTS.csv')));prior={(r['task_id'],r['method'],int(r['K'])):r for r in prior};checked=0
    for r in rows:
        if r['method'] not in ['spindle','spindle_rank_aware_v1','rank_best']:continue
        old=prior[r['task_id'],r['method'],r['K']]
        for key in ['SR','ER','proof_SR','opened','queries']:
            assert r.get(key)==(float(old[key]) if old.get(key) else None),(r['run_id'],key)
        checked+=1
    writecsv(A/'PER_TASK_RESULTS.csv',rows);writecsv(A/'SUMMARY_RESULTS.csv',groups);writecsv(A/'PAIRED_TASK_DIFFERENCES.csv',paired);writecsv(A/'PAIRED_FAMILY_DIFFERENCES.csv',familyrows);writecsv(A/'BOOTSTRAP_DESCRIPTIVE.csv',intervals);writecsv(A/'SUBGROUP_GATE_CHECKS.csv',checks)
    for n,v in [('ACCOUNTING.json',accounting),('DEV_DECISION.json',decision),('AGGREGATE.json',groups),('RAW_MANIFEST.json',archives),('CONTROL_REPLICATION.json',dict(cells=checked,same_scores_opens_queries=True))]:(A/n).write_text(json.dumps(v,indent=2))
    print(json.dumps({'accounting':accounting,'decision':decision,'summary':[g for g in groups if g['scope']=='all']},indent=2))
if __name__=='__main__':main()

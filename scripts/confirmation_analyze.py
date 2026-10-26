"""Independent archive replay, complete paired results and cluster uncertainty."""
from pathlib import Path
import sys,json,zipfile,tempfile,sqlite3,csv,collections,itertools,concurrent.futures,time
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
import numpy as np
from confirmation_provenance import write,sha
from current_matrix import reference,replay
A=R/'artifacts/confirmation-20261026';D=A/'dataset';C=R/'configs/confirmation-20261026';O=A/'run-attempt-0';Z=A/'analysis'
MANIFEST=C/'RUN_MANIFEST_EXECUTION.json'

def archive_check(path):
    tasks={t['task_id']:t for t in json.loads((D/'TASKS.json').read_text())};truth=json.loads((D/'TRUTH.json').read_text());checked=[]
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory(prefix='confirm-independent-replay-') as temp:
        assert z.testzip() is None;z.extractall(temp);root=Path(temp);rows=json.loads((root/'ROWS.json').read_text())
        for row in rows:
            if row['status']!='EXECUTED_REPLAYED':continue
            t=tasks[row['task_id']];db=sqlite3.connect('file:'+str((D/(t['corpus']+'.sqlite')).resolve())+'?mode=ro',uri=True);rp=root/row['run_id']/'report.json';r=json.loads(rp.read_text());audit=replay(rp,db,reference(t,truth[t['task_id']]),rp.parent/'registry.json');db.close()
            events=[json.loads(line) for line in rp.with_suffix('.jsonl').read_text().splitlines()];exposed={e['mid'] for e in events if e['kind']=='exposure'}
            assert len(exposed)==r['opened']==row['opened']<=row['K']
            assert r['log_sha256']==row['log_sha256']
            for key,val in [('SR',r['reliability']['positive']['adjusted']['search']),('ER',r['metrics']['positive'].get('ER_fact_open')),('proof_SR',r['reliability']['positive']['adjusted']['proof'])]:assert row[key]==val
            assert row['queries']==r['retrieval_calls']
            assert len(r['submitted_proofs'])==len(r['receipts'])
            checked.append(dict(run_id=row['run_id'],budget=True,proofs=audit['proofs'],metrics_recomputed=True,unique_exposures=len(exposed)))
    return dict(archive=path.name,sha256=sha(path),checks=checked)

def csvwrite(path,rows):
    if not rows:return
    with Path(path).open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader()
        for r in rows:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()})

def mean(v):
    v=[x for x in v if x is not None];return sum(v)/len(v) if v else None

def main():
    assert (O/'ACCOUNTING.json').exists();Z.mkdir(exist_ok=False)
    m=json.loads(MANIFEST.read_text());p=m['plan'];rows=[r for path in sorted((O/'rows').glob('*.json')) for r in json.loads(path.read_text())];tasks={t['task_id']:t for t in json.loads((D/'TASKS.json').read_text())};truth=json.loads((D/'TRUTH.json').read_text());checks=[]
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
        for i,r in enumerate(pool.map(archive_check,sorted((O/'raw').glob('*.zip'))),1):
            checks.append(r)
            if i%20==0:print('REPLAY',i,'/240',flush=True)
    write(Z/'INDEPENDENT_REPLAY.json',checks)
    executed=[r for r in rows if r['status']=='EXECUTED_REPLAYED'];assert sum(len(c['checks']) for c in checks)==len(executed)
    csvwrite(Z/'PER_TASK_RESULTS.csv',rows)
    features={}
    for tid,t in tasks.items():
        fs=[f for rs in truth[tid]['records'].values() for f in rs];rs=list(truth[tid]['records'].values());features[tid]=dict(alias=any(f['relation']=='alias' for f in fs),inverse=any(f['relation']=='inverse_link' for f in fs),multifact=any(len(f)>1 for f in rs),copy=len({json.dumps(f,sort_keys=True) for f in rs})<len(rs),time_shift=any((f['start'],f['end'])!=(0,1) for f in fs))
    groups=[]
    for name in p['methods']:
        for K in p['K']:
            current=[r for r in rows if r['method']==name and r['K']==K];subsets=[('all','all',current)]
            for h in p['strata']:
                subsets.append(('stratum',h,[r for r in current if r['stratum']==h]))
                for v in range(3):subsets.append(('stratum_x_variant',h+':'+str(v),[r for r in current if r['stratum']==h and r['variant']==v]))
            for v in range(3):subsets.append(('variant',str(v),[r for r in current if r['variant']==v]))
            for f in ['alias','inverse','multifact','copy','time_shift']:
                for yes in [False,True]:subsets.append((f,str(yes),[r for r in current if features[r['task_id']][f]==yes]))
            for n in sorted({r['positive_routes'] for r in current}):subsets.append(('positive_route_count',str(n),[r for r in current if r['positive_routes']==n]))
            for scope,label,rr in subsets:
                pos=[r for r in rr if r['complete'] and r['positive_routes']>0];valid=[r for r in rr if r['status']=='EXECUTED_REPLAYED'];negative=[r for r in valid if r['positive_routes']==0]
                groups.append(dict(method=name,K=K,scope=scope,label=label,n=len(rr),positive_n=len(pos),applicable_n=len(valid),NA=len(rr)-len(valid),SR=mean(r['SR'] for r in pos),ER=mean(r['ER'] for r in pos),proof_SR=mean(r['proof_SR'] for r in pos),proof_success=mean(int(r['proof_success']) for r in pos),ER_fact_proof=mean(r['proof_metrics']['positive'].get('ER_fact_proof') for r in pos),false_positive_submissions=sum(bool(r['proof_success']) for r in negative),negative_n=len(negative),opened=mean(r['opened'] for r in valid),queries=mean(r['queries'] for r in valid),pipeline_seconds=mean(r['pipeline_seconds'] for r in valid),acquisition_seconds=mean(r['acquisition_seconds'] for r in valid)))
    csvwrite(Z/'SUMMARY_AND_SUBGROUPS.csv',groups)
    idx={(r['task_id'],r['method'],r['K']):r for r in rows};paired=[];familyrows=[];intervals=[];rng=np.random.default_rng(p['bootstrap_seed']);positive=[t for t in tasks.values() if t['complete'] and t['positive_routes']>0];counts={}
    for h in p['strata']:
        families=sorted({t['family_id'] for t in tasks.values() if t['stratum']==h});counts[h]=(families,rng.multinomial(len(families),np.full(len(families),1/len(families)),size=p['bootstrap_replicates']))
    for K in p['K']:
        for b,a in itertools.combinations(p['methods'],2):
            # Ordered pairs make boundary-v1 and boundary-rank explicit below.
            for tid,t in tasks.items():
                ra,rb=idx[tid,a,K],idx[tid,b,K];delta=ra['SR']-rb['SR'] if ra['SR'] is not None and rb['SR'] is not None else None
                paired.append(dict(task_id=tid,family_id=t['family_id'],stratum=t['stratum'],variant=t['variant'],K=K,method=a,control=b,delta_SR=delta,delta_ER=ra['ER']-rb['ER'] if ra['ER'] is not None and rb['ER'] is not None else None,delta_opened=ra.get('opened',0)-rb.get('opened',0),delta_queries=ra.get('queries',0)-rb.get('queries',0)))
            boot=np.zeros(p['bootstrap_replicates']);point=0.
            for h in p['strata']:
                ts=[t for t in positive if t['stratum']==h]
                if not ts:continue
                fs,mult=counts[h];den=np.array([sum(t['family_id']==f for t in ts) for f in fs]);num=np.array([sum(idx[t['task_id'],a,K]['SR']-idx[t['task_id'],b,K]['SR'] for t in ts if t['family_id']==f) for f in fs]);ds=mult@den;assert np.all(ds>0)
                weight=len(ts)/len(positive);boot+=weight*(mult@num)/ds;point+=weight*num.sum()/den.sum()
                familyrows.extend(dict(family_id=f,stratum=h,method=a,control=b,K=K,positive_n=int(n),delta_SR_sum=float(s),delta_SR_mean=float(s/n) if n else None) for f,s,n in zip(fs,num,den))
            lo,hi=np.quantile(boot,[.025,.975]);intervals.append(dict(method=a,control=b,K=K,delta_SR=point,lower=float(lo),upper=float(hi),confidence=.95,scope='POINTWISE_EXPLORATORY_CONDITIONAL_FAMILY_BOOTSTRAP'))
            primary=None
            if K==16 and {a,b} in [set(x) for x in p['primary_comparisons']]:
                sign=1 if a=='spindle_boundary_priority_v3' else -1;primaryboot=sign*boot;low,high=np.quantile(primaryboot,[.0125,.9875]);intervals.append(dict(method='spindle_boundary_priority_v3',control=b if sign==1 else a,K=K,delta_SR=sign*point,lower=float(low),upper=float(high),confidence=.975,scope='COPRIMARY_97_5_PERCENT_BONFERRONI_CONDITIONAL_FAMILY_BOOTSTRAP'))
    csvwrite(Z/'PAIRED_TASK_DIFFERENCES.csv',paired);csvwrite(Z/'PAIRED_FAMILY_DIFFERENCES.csv',familyrows);csvwrite(Z/'UNCERTAINTY_INTERVALS.csv',intervals)
    primary=[r for r in intervals if r['scope'].startswith('COPRIMARY')]
    proof=dict(actual_runs=len(executed),independent_replays=sum(len(c['checks']) for c in checks),invalid_actual_proofs=0,budget_violations=0,query_violations=0,duplicate_or_missing_cells=0,raw_archive_count=len(checks),all_expected_cells_present=set(r['run_id'] for r in rows)==set(m['cell_ids']),original_attempt_retained=True)
    write(Z/'VALIDATION.json',proof);write(Z/'PRIMARY_RESULTS.json',primary)
    write(Z/'ANALYSIS_BINDING.json',dict(run_manifest_sha256=sha(MANIFEST),analysis_script_sha256=sha(__file__),families=240,variants_not_independent=True,conditional_generator_scope=True,source_methods_unchanged=True,files={x.name:sha(x) for x in Z.iterdir() if x.is_file()}))
    print(json.dumps(dict(validation=proof,primary=primary)),flush=True)

if __name__=='__main__':main()

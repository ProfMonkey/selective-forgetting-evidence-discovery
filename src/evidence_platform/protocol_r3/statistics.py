"""Family-level fixed-stratum-weight estimators. No claim of CI calibration."""
from itertools import product
import random


def validate(rows):
    seen=set();families={}
    for r in rows:
        if r['task'] in seen:raise ValueError('DUPLICATE_TASK')
        seen.add(r['task'])
        if not -1<=r['difference']<=1:raise ValueError('DIFFERENCE_RANGE')
        if r['family'] in families and families[r['family']]!=r['stratum']:raise ValueError('CROSS_STRATUM_FAMILY')
        families[r['family']]=r['stratum']
    if not rows:raise ValueError('EMPTY_TASK_SET')
    return families


def fixed_statistic(rows,multiplicity=None,signs=None):
    families=validate(rows);strata={}
    for r in rows:strata.setdefault(r['stratum'],[]).append(r)
    total=len(rows);result=0.0
    for values in strata.values():
        denom=sum((multiplicity or {}).get(r['family'],1) for r in values)
        if not denom:raise ValueError('EMPTY_RESAMPLED_STRATUM')
        numerator=sum((multiplicity or {}).get(r['family'],1)*(signs or {}).get(r['family'],1)*r['difference'] for r in values)
        result+=len(values)/total*numerator/denom
    return result


def bootstrap(rows,replicates,seed):
    families=validate(rows)
    if type(replicates) is not int or replicates<1:raise ValueError('REPLICATES')
    strata={}
    for f,s in families.items():strata.setdefault(s,[]).append(f)
    rng=random.Random(seed);values=[]
    for _ in range(replicates):
        count={f:0 for f in families}
        for fs in strata.values():
            for _ in fs:count[rng.choice(sorted(fs))]+=1
        values.append(fixed_statistic(rows,count))
    ordered=sorted(values)
    def quantile(q):
        x=(len(ordered)-1)*q;i=int(x);j=min(i+1,len(ordered)-1)
        return ordered[i]+(x-i)*(ordered[j]-ordered[i])
    return {'lower':quantile(.025),'upper':quantile(.975),'replicates':replicates,'seed':seed,'estimator':'fixed-original-task-stratum-weight','calibration':'NOT_VALIDATED'}


def sign_test(rows,*,mode,draws=None,seed=None):
    families=sorted(validate(rows));observed=abs(fixed_statistic(rows));rng=random.Random(seed)
    if mode=='exact':
        if len(families)>20:raise ValueError('EXACT_DEVELOPMENT_LIMIT')
        vectors=product((-1,1),repeat=len(families));denom=2**len(families)
    elif mode=='monte_carlo':
        if type(draws) is not int or draws<1:raise ValueError('DRAWS')
        vectors=(tuple(rng.choice((-1,1)) for _ in families) for _ in range(draws));denom=draws
    else:raise ValueError('MODE')
    # Numerical tie convention explicit: development arithmetic uses 1e-12 tolerance.
    # It is metadata, not a silently approved formal-experiment parameter.
    extreme=sum(abs(fixed_statistic(rows,signs=dict(zip(families,v))))>=observed-1e-12 for v in vectors)
    return {'p':extreme/denom if mode=='exact' else (extreme+1)/(denom+1),'extreme':extreme,'count':denom,'mode':mode,'tie_tolerance_development_only':1e-12}


def holm(pvalues):
    if any(not 0<=p<=1 for p in pvalues):raise ValueError('P_RANGE')
    order=sorted(range(len(pvalues)),key=lambda i:pvalues[i]);out=[0.0]*len(order);running=0.0
    for rank,i in enumerate(order):
        running=max(running,(len(order)-rank)*pvalues[i]);out[i]=min(1.0,running)
    return out

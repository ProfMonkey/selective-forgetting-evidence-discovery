"""DEVELOPMENT candidates only; production statistics.py deliberately unchanged.
Same task macro estimand and original stratum weights. No automatic method choice.
"""
import math,random
import numpy as np
from scipy.stats import t
from .statistics import validate,fixed_statistic

def bootstrap_draws(rows,B,seed):
    families=validate(rows);strata={}
    for f,h in families.items():strata.setdefault(h,[]).append(f)
    strata={h:sorted(fs) for h,fs in strata.items()};index={f:i for i,f in enumerate(sorted(families))}
    sums=np.zeros(len(index));sizes=np.zeros(len(index))
    for r in rows:sums[index[r['family']]]+=r['difference'];sizes[index[r['family']]]+=1
    counts=np.zeros((B,len(index)),dtype=np.int32);rng=random.Random(seed)
    for b in range(B):
        for fs in strata.values():
            for _ in fs:counts[b,index[rng.choice(fs)]]+=1
    values=np.zeros(B);n=len(rows)
    for h,fs in strata.items():
        ids=[index[f] for f in fs];c=counts[:,ids];den=c@sizes[ids]
        values+=sum(sizes[ids])/n*(c@sums[ids])/den
    return values

def intervals(rows,B,seed,alpha=.05):
    estimate=fixed_statistic(rows);values=bootstrap_draws(rows,B,seed);lo,hi=np.quantile(values,[alpha/2,1-alpha/2],method='linear')
    strata={}
    for r in rows:strata.setdefault(r['stratum'],{}).setdefault(r['family'],[]).append(r['difference'])
    parts=[];components=[];N=len(rows)
    for fs in strata.values():
        G=len(fs);n=sum(map(len,fs.values()));theta=sum(map(sum,fs.values()))/n
        if G<2:parts=None;break
        var=G/(G-1)*sum((sum(xs)-theta*len(xs))**2 for xs in fs.values())/n**2
        parts.append(((n/N)**2*var,G-1))
        components.extend(len(xs)/N for xs in fs.values())
    cr=None;df=None
    if parts is not None:
        v=sum(x[0] for x in parts)
        if v>0:
            df=v*v/sum(vh*vh/gh for vh,gh in parts);width=float(t.ppf(1-alpha/2,df))*math.sqrt(v);cr=[estimate-width,estimate+width]
        else:cr=[estimate,estimate]
    # Hoeffding for independent family means in [-1,1], fixed known family sizes.
    # This is a derivation-specific conservative candidate, not claimed from a
    # regression package or automatically valid when family independence fails.
    all_families={}
    for r in rows:all_families.setdefault(r['family'],0);all_families[r['family']]+=1
    radius=math.sqrt(2*sum((n/N)**2 for n in all_families.values())*math.log(2/alpha))
    clip=lambda x:[max(-1.,float(x[0])),min(1.,float(x[1]))] if x is not None else None
    return {'percentile_current':clip([lo,hi]),'basic_candidate':clip([2*estimate-hi,2*estimate-lo]),'CR1_t_welch_candidate':clip(cr),'bounded_Hoeffding_candidate':clip([estimate-radius,estimate+radius]),'estimate':estimate,'df_candidate':df}

def missing_bounds(rows):
    if not rows:raise ValueError('EMPTY_PLAN')
    known=[r['difference'] for r in rows if r.get('truth_complete',True) and r.get('difference') is not None]
    u=len(rows)-len(known);n=len(rows)
    return {'planned_tasks':n,'known_tasks':len(known),'unknown':u,'identification_interval':[(sum(known)-u)/n,(sum(known)+u)/n],
            'confirmatory_point':None if u else sum(known)/n,'status':'NA_PENDING_OR_INCOMPLETE' if u else 'COMPLETE','not_a_confidence_interval':True}

def signed_null_p(rows,draws,seed):
    families=sorted(validate(rows));N=len(rows)
    totals=np.array([sum(r['difference'] for r in rows if r['family']==f)/N for f in families])
    obs=abs(sum(totals));G=len(families)
    if G<=12:
        x=np.arange(2**G,dtype=np.uint32)[:,None];signs=2*((x>>np.arange(G))&1).astype(float)-1;mode='exact';M=len(signs)
    else:
        signs=np.random.default_rng(seed).choice([-1.,1.],size=(draws,G));mode='monte_carlo';M=draws
    b=int(np.count_nonzero(np.abs(signs@totals)>=obs-1e-12))
    return {'p':b/M if mode=='exact' else (b+1)/(M+1),'b':b,'M':M,'mode':mode,'requires_family_sign_symmetry_under_null':True}

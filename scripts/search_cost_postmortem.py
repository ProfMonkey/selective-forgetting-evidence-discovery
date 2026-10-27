"""Post hoc explanations only. Does not select, tune, or execute a search method."""
from pathlib import Path
import sys,json,collections,pstats,hashlib,statistics
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from search_cost_diagnose import OLD,OUT,DATA,write
from search_cost_development import RUN
from evidence_platform.protocol_r3.core import Fact

def retain(name,value):
    path=OUT/name
    if path.exists():assert json.loads(path.read_text())==value,'POSTMORTEM_RECOMPUTATION_MISMATCH:'+name
    else:write(path,value)

def main():
    oldrows=json.loads((OLD/'profile-before/ROWS.json').read_text());anchors=[]
    for row in oldrows:
        if row['method']=='frozen_boundary':continue
        p=OLD/'profile-before'/Path(row['report']).parent/'PROFILE.pstats';s=pstats.Stats(str(p));selected=[]
        for (fn,line,name),(cc,nc,tt,ct,callers) in s.stats.items():
            native=fn.endswith(('spindle_rank_aware.py','spindle_scheduling_v3.py','baselines.py'))
            if native and name in ['run','fill','add','refresh_graph','reach','score','weight','take'] or fn=='~' and any(k in name for k in ['heappush','heappop']):selected.append(dict(file=fn,line=line,function=name,calls=nc,self_seconds=tt,cumulative_seconds=ct))
        anchors.append(dict(task_id=row['task_id'],method=row['method'],K=row['K'],anchors=selected,pstats_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),pstats=str(p.relative_to(OLD))))
    retain('FUNCTION_ANCHORS.json',dict(scope='inclusive anchors overlap; not additive; residual candidate/branch bookkeeping remains within run. Actual exclusive search total is from COMPONENT_SUMMARY.',rows=anchors))
    summary=[]
    for m in ['optimized_boundary','rank_aware_v1','rank_best']:
        for K in [4,8,16,32,64]:
            rs=[r for r in anchors if r['method']==m and r['K']==K];times=collections.Counter();calls=collections.Counter()
            for r in rs:
                for x in r['anchors']:times[x['function']]+=x['cumulative_seconds'];calls[x['function']]+=x['calls']
            summary.append(dict(method=m,K=K,runs=len(rs),mean_inclusive_ms={k:1000*v/len(rs) for k,v in times.items()},mean_calls={k:v/len(rs) for k,v in calls.items()}))
    retain('FUNCTION_ANCHOR_SUMMARY.json',summary)
    pairs=json.loads((OUT/'PAIRED_TRAJECTORIES.json').read_text());rows=json.loads((RUN/'ROWS.json').read_text());index={(r['method'],r['task_id'],r['K']):r for r in rows};truth=json.loads((DATA/'TRUTH.json').read_text());tasks={t['task_id']:t for t in json.loads((DATA/'TASKS.json').read_text())};cases=[]
    for pair in sorted([p for p in pairs if p['K']==16 and p['SR_delta'] is not None and abs(p['SR_delta'])>1e-12],key=lambda x:(x['SR_delta'],x['task_id'])):
        detail={**pair,'policies':{}};t=tasks[pair['task_id']];E=set().union(*(set(f) for f in truth[t['task_id']]['positive']['routes']))
        for method in ['spindle_shared_credit_v1','spindle_rank_aware_v1']:
            r=index[method,t['task_id'],16];events=[json.loads(x) for x in (RUN/r['report']).with_suffix('.jsonl').read_text().splitlines()];known=set();returned=set();choices=[];credits=[]
            for e in events:
                if e['kind']=='retrieval':returned.update(e['ids'])
                if e['kind']=='exposure':known.update(Fact(**json.loads(line)).key for line in e['content'].splitlines() if line.strip())
                if e.get('action')=='native_policy_trace':
                    n=e['native']
                    if n['kind']=='candidate_selected':choices.append(dict(event=e['seq'],native=n))
                    if n['kind']=='shared_branch_credit':credits.append(dict(event=e['seq'],native=n))
            missing=E-known;available=[]
            for mid,fs in truth[t['task_id']]['records'].items():
                if missing&{Fact(**f).key for f in fs}:available.append(dict(mid=mid,already_returned=mid in returned))
            detail['policies'][method]=dict(choices=choices,credits=credits,missing_required_facts=sorted(missing),missing_sources=available)
        a=detail['policies']['spindle_shared_credit_v1']['choices'];b=detail['policies']['spindle_rank_aware_v1']['choices']
        for i,(x,y) in enumerate(zip(a,b)):
            if (x['native']['memory_id'],x['native']['query'])!=(y['native']['memory_id'],y['native']['query']):
                detail['first_policy_divergence']=dict(step=i+1,new=x,v1=y);assert x['native']['fairness_turn'] and y['native']['fairness_turn'];break
        cases.append(detail)
    retain('K16_MECHANISM_CASES.json',dict(scope='all 2 gain + 2 loss positive-task cases; evaluator-only truth explains misses, never fed to policy',cases=cases))
    result=[];executed=[r for r in rows if r['status']=='EXECUTED_REPLAYED']
    for m in sorted(set(r['method'] for r in executed)):
        for K in [4,8,16,32,64]:
            rs=[r for r in executed if r['method']==m and r['K']==K];mx=max(rs,key=lambda r:r['execute_wall'])
            result.append(dict(method=m,K=K,median_execute_ms=statistics.median(r['execute_wall'] for r in rs)*1000,p95_execute_ms=sorted(r['execute_wall'] for r in rs)[int(.95*(len(rs)-1))]*1000,mean_outer_minus_pipeline_ms=statistics.mean(r['execute_wall']-r['pipeline_seconds'] for r in rs)*1000,max_task=mx['task_id'],max_execute_ms=mx['execute_wall']*1000,max_pipeline_ms=mx['pipeline_seconds']*1000))
    retain('TIMING_ROBUSTNESS.json',result)
    print('POSTMORTEM_RECOMPUTED',len(anchors),'profiles',len(cases),'nonzero K16 cases')
if __name__=='__main__':main()

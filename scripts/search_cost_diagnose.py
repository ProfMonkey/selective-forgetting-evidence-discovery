"""Offline legal-event cost reconstruction. Truth is evaluator-only, never a policy input."""
from pathlib import Path
import sys,json,hashlib,collections,csv,pstats,statistics,zipfile,heapq
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from evidence_platform.protocol_r3.core import Fact
from evidence_platform.protocol_r3.oracle import entails
from current_benchmark import RULES
from evidence_platform.protocol_r3.durable_delivery import verify_delivery

ROOT=R.parent;OLD=ROOT/'cost-original-evidence/extracted';DATA=ROOT/'cost-data';OUT=R/'artifacts/search-cost-20261027'
METHODS=['optimized_boundary','rank_aware_v1','rank_best']
def restore_bound_files(archive,destination,expected):
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for name,h in expected.items():
            matches=[n for n in z.namelist() if Path(n).name==name]
            if len(matches)!=1:raise ValueError('INPUT_MEMBER_NOT_UNIQUE:'+name)
            b=z.read(matches[0])
            if hashlib.sha256(b).hexdigest()!=h:raise ValueError('INPUT_ARCHIVE_HASH:'+name)
            target=destination/name
            if target.exists():
                if hashlib.sha256(target.read_bytes()).hexdigest()!=h:raise ValueError('NO_OVERWRITE_INPUT:'+name)
            else:
                with target.open('xb') as f:f.write(b)
def write(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as f:json.dump(value,f,indent=2)
def nav(a,rel,b):
    if rel not in ('link','inverse_link','alias') or a==b:return set()
    u,v=(b,a) if rel=='inverse_link' else (a,b)
    return {(u,v),(v,u)} if rel=='alias' else {(u,v)}
def completion(known,reference,goal):
    routes=[set(f) for f in reference['routes']]
    if not reference['complete'] or not routes:return False
    if not all(f<=known.keys() for f in routes):return False
    return all(entails([known[k] for k in route],[goal],RULES) for route in routes)

def audit_rank_best(events,task,K):
    retrievals=iter([e for e in events if e['kind']=='retrieval']);exposures=[e for e in events if e['kind']=='exposure']
    branches=[];known=set();opened=set();cursors=[];heap=[];filled=0;c=collections.Counter()
    def add(q,depth,parent):
        if q in known or depth>32:return
        known.add(q);branches.append((q,depth,parent));cursors.append(dict(q=q,depth=depth,parent=parent,order=len(cursors),offset=0,buffer=collections.deque(),last=False))
    def take(cur):
        while True:
            while cur['buffer']:
                mid,rank=cur['buffer'].popleft();c['buffer_pops']+=1
                if mid not in opened:return mid,rank
                c['already_opened_buffer_skips']+=1
            if cur['last'] or cur['offset']>1000:return None
            e=next(retrievals);assert e['query']==cur['q'];ids=e['ids'];c['queries']+=1
            cur['buffer'].extend((mid,cur['offset']+i+1) for i,mid in enumerate(ids));cur['offset']+=len(ids);cur['last']=len(ids)<20
    add(task['query'],0,None)
    while len(opened)<K:
        while filled<len(cursors):
            cur=cursors[filled];filled+=1;hit=take(cur)
            if hit:heapq.heappush(heap,(hit[1],cur['depth'],cur['order'],hit[0],cur));c['heap_pushes']+=1
        if not heap:break
        _,_,_,mid,cur=heapq.heappop(heap);c['heap_pops']+=1
        if mid not in opened:
            e=exposures[len(opened)];assert e['mid']==mid;opened.add(mid)
            for line in e['content'].splitlines():
                if line.strip():
                    f=Fact(**json.loads(line));add(f.subject,cur['depth']+1,mid);add(f.object,cur['depth']+1,mid)
        else:c['already_opened_heap_skips']+=1
        hit=take(cur)
        if hit:heapq.heappush(heap,(hit[1],cur['depth'],cur['order'],hit[0],cur));c['heap_pushes']+=1
    assert len(opened)==len(exposures) and list(retrievals)==[]
    actual=[(e['query'],e['depth'],e['parent']) for e in events if e.get('action')=='branch_created'];assert actual==branches
    return dict(c)

def cost_one(report_path,truth,task):
    rp=Path(report_path);report=json.loads(rp.read_text());raw=rp.with_suffix('.jsonl').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==report['log_sha256'],str(rp)
    assert verify_delivery(rp)['status']=='VERIFIED_TERMINAL',str(rp)
    events=[json.loads(x) for x in raw.splitlines()]
    c=collections.Counter();retrieved=set();by_id=collections.defaultdict(set);by_query=collections.Counter();opened=set();known={};edges=set();relations=set()
    ranks={};queries={};turns={};selection=0;last_state=None;diagnostics={};dirty=True;build_edges=0;before_turns={};selected_ranks={}
    exposures=[];retrievals=[];novel_pages=[];no_fact=[];score_steps=[];branch_created=[];native_order=[]
    goal=Fact(**task['goal']);negative=Fact(**{**task['goal'],'polarity':-1});first_all=None;first_joint=None;first_any=None
    positive_applicable=truth['positive']['complete'] and bool(truth['positive']['routes'])
    negative_applicable=truth['negative']['complete'] and bool(truth['negative']['routes'])
    for e in events:
        kind=e['kind'];seq=e['seq']
        if kind=='retrieval':
            q=e['query'];ids=e['ids'];first=by_query[q]==0
            c['queries']+=1;c['first_pages' if first else 'pagination_pages']+=1;c['retrieved_hits']+=len(ids)
            c['duplicate_hit_occurrences']+=sum(mid in retrieved for mid in ids)
            c['already_opened_hit_occurrences']+=sum(mid in opened for mid in ids)
            fresh=set(ids)-retrieved
            c['zero_novel_id_queries']+=int(not fresh);c['empty_queries']+=int(not ids)
            c['only_opened_ids_queries']+=int(bool(ids) and set(ids)<=opened)
            if not fresh:novel_pages.append(dict(seq=seq,query=q,returned=len(ids),already_opened=sum(mid in opened for mid in ids)))
            retrievals.append(dict(seq=seq,query=q,new_ids=len(fresh),hits=len(ids)))
            by_query[q]+=1
            for mid in ids:by_id[mid].add(q)
            retrieved.update(ids)
        if kind=='exposure':
            mid=e['mid'];assert mid not in opened
            opened.add(mid);c['opens']+=1;before=len(known);before_edges=len(edges);before_rel=len(relations)
            facts=[Fact(**json.loads(x)) for x in e['content'].splitlines() if x.strip()]
            for f in facts:
                known[f.key]=f
                if nav(f.subject,f.relation,f.object):relations.add((f.subject,f.relation,f.object))
                edges.update(nav(f.subject,f.relation,f.object))
            gain=len(known)-before;edge_gain=len(edges)-before_edges
            c['new_canonical_facts']+=gain;c['new_navigation_edges']+=edge_gain;c['new_navigation_relations']+=len(relations)-before_rel
            c['zero_new_fact_opens']+=int(gain==0);c['zero_new_edge_opens']+=int(edge_gain==0)
            if not gain:no_fact.append(dict(seq=seq,mid=mid))
            exposures.append(dict(seq=seq,mid=mid,new_facts=gain,new_edges=edge_gain))
            if positive_applicable:
                if first_any is None and any(set(route)<=known.keys() and entails([known[k] for k in route],[goal],RULES) for route in truth['positive']['routes']):first_any=seq
                if first_all is None and completion(known,truth['positive'],goal):first_all=seq
            if first_joint is None and (positive_applicable or negative_applicable):
                if (not positive_applicable or completion(known,truth['positive'],goal)) and (not negative_applicable or completion(known,truth['negative'],negative)):first_joint=seq
        if kind=='method_action' and e.get('action')=='branch_created':
            c['branches']+=1;branch_created.append(dict(seq=seq,query=e['query'],depth=e['depth']))
        if kind=='method_action' and e.get('action')=='native_policy_trace':
            n=e['native'];nk=n['kind'];native_order.append(nk)
            if nk=='branch_created':
                queries[n['query']]=n;turns[n['query']]=0;c['branches']+=1;branch_created.append(dict(seq=seq,query=n['query'],depth=n['depth']))
            if nk=='ranking_observed':
                q=n['query'];assert n['offset']==sum(x['hits'] for x in retrievals[:-1] if x['query']==q)
                for i,mid in enumerate(n['ranked_ids'],n['offset']+1):ranks.setdefault(mid,{})[q]=min(i,ranks.get(mid,{}).get(q,i))
            if nk=='v3_selection_state':last_state=n
            if nk=='candidate_selected':
                if dirty:build_edges+=len(edges);dirty=False
                selection+=1
                available={m:rs for m,rs in ranks.items() if m not in opened}
                if last_state is not None:assert available==last_state['available_ranks']
                fair=selection%4==0;live={q for rs in available.values() for q in rs}
                forced=min(live,key=lambda q:(turns[q],queries[q]['depth'],q)) if fair else None
                eligible={m:rs for m,rs in available.items() if forced is None or forced in rs}
                assert n['memory_id'] in eligible and n['query_ranks']==available[n['memory_id']]
                def weight(q):return 1.5 if last_state is not None and last_state['boundary'][q]=='OBSERVED_BOUNDARY' else 1.
                def score(mid):return sum(weight(q)/(60+rank) for q,rank in eligible[mid].items())
                expected=min(eligible,key=lambda mid:(-score(mid),min(eligible[mid].values()),mid));assert n['memory_id']==expected
                origin=forced or min(available[expected],key=lambda q:(available[expected][q],queries[q]['depth'],q))
                assert n['query']==origin and n['fairness_turn']==fair and n['fusion_score']==score(expected)
                assert n['branch_weights']=={q:weight(q) for q in available[expected]}
                before_turns=dict(turns);selected_ranks=available[expected]
                count=len(eligible)+1;terms=sum(len(rs) for rs in eligible.values())+len(eligible[n['memory_id']])
                c['rrf_score_calls']+=count;c['rrf_terms']+=terms;c['available_candidates_scanned']+=len(available);c['live_membership_upper_bound']+=len(queries)*len(available)
                c['fairness_selections']+=int(fair);turns[n['query']]=selection
                score_steps.append(dict(seq=seq,selected=n['memory_id'],eligible=len(eligible),available=len(available),score_calls=count,terms=terms))
            if nk=='shared_branch_credit':
                assert n['memory_id'] in opened and n['step']==selection
                assert n['branches']==sorted(selected_ranks)
                assert n['previous_turns']=={q:before_turns[q] for q in selected_ranks}
                assert n['current_turns']=={q:selection for q in selected_ranks}
                for q in selected_ranks:turns[q]=selection
            if nk=='observed_relation':
                c['parsed_relation_triples']+=1
                if nav(n['subject'],n['relation'],n['object']):dirty=True
            if nk=='search_stop':
                diagnostics=n
                if len(opened)<report['K'] and dirty:build_edges+=len(edges);dirty=False
    c['unique_returned_ids']=len(retrieved);c['cross_query_overlapping_ids']=sum(len(qs)>1 for qs in by_id.values())
    c['cross_query_extra_memberships']=sum(max(0,len(qs)-1) for qs in by_id.values())
    c['retrieved_not_opened']=len(retrieved-opened);c['candidate_selections']=selection if queries else len(opened)
    if diagnostics:
        assert int(diagnostics['query_count'])==c['queries'];assert int(diagnostics['branch_count'])==c['branches']
        assert int(diagnostics['duplicate_candidate_count'])==c['duplicate_hit_occurrences']
        graph_ops=int(diagnostics['analysis_operation_count'])-c['retrieved_hits']-c['parsed_relation_triples']
        c['graph_rebuilds']=int(diagnostics['graph_rebuild_count']);c['graph_build_edge_ops']=build_edges;c['graph_traversal_edge_ops']=graph_ops-build_edges
        assert c['graph_traversal_edge_ops']>=0
    else:
        c['graph_rebuilds']=0;c['graph_build_edge_ops']=0;c['graph_traversal_edge_ops']=0
        heap_counts=audit_rank_best(events,task,report['K'])
        assert heap_counts.get('queries',0)==c['queries']
        c.update({k:v for k,v in heap_counts.items() if k!='queries'})
    assert c['opens']==report['opened']<=report['K'] and c['queries']==report['retrieval_calls']
    for label,point in [('all_positive_routes',first_all),('joint_all_applicable_routes',first_joint),('one_positive_route',first_any)]:
        c['post_'+label+'_opens']=sum(x['seq']>point for x in exposures) if point is not None else 0
        c['post_'+label+'_queries']=sum(x['seq']>point for x in retrievals) if point is not None else 0
    return dict(task_id=task['task_id'],family_id=task['family_id'],stratum=task['stratum'],variant=task['variant'],K=report['K'],stop=report['stop'],counts=dict(c),positive_applicable=positive_applicable,first_all_positive_event=first_all,first_any_positive_event=first_any,first_joint_event=first_joint,duplicate_rate=c['duplicate_hit_occurrences']/c['retrieved_hits'] if c['retrieved_hits'] else None,zero_novel_pages=novel_pages,zero_fact_opens=no_fact,score_steps=score_steps,branches=branch_created,exposures=exposures,report=str(rp),log_sha256=report['log_sha256'])

def main():
    OUT.mkdir(parents=True,exist_ok=True);tasks={t['task_id']:t for t in json.loads((DATA/'TASKS.json').read_text()) if t['split']=='development'};truth=json.loads((DATA/'TRUTH.json').read_text())
    rows=json.loads((OLD/'timing/ROWS.json').read_text());profile_rows=json.loads((OLD/'profile-before/ROWS.json').read_text())
    csvrows=list(csv.DictReader((OLD/'TASK_RESULTS.csv').open()));assert len(csvrows)==len(rows)
    for a,b in zip(rows,csvrows):assert a['task_id']==b['task_id'] and a['method']==b['method'] and float(b['execute_wall'])==a['execute_wall']
    details=[]
    for row in rows:
        if row['method'] not in METHODS:continue
        t=tasks[row['task_id']];x=cost_one(OLD/'timing'/row['report'],truth[t['task_id']],t);x.update(method=row['method'],repetition=row['repetition'],execute_wall=row['execute_wall'],acquisition_seconds=row['acquisition_seconds'],evaluation_after_acquisition_seconds=row['pipeline_seconds']-row['acquisition_seconds'],SR=row['SR'],ER=row['ER']);details.append(x)
    write(OUT/'DIAGNOSTIC_TASKS.json',details)
    groups=[]
    for method in METHODS:
        for K in [4,8,16,32,64]:
            rs=[r for r in details if r['method']==method and r['K']==K];keys=sorted(set().union(*(x['counts'] for x in rs)))
            sums={k:sum(x['counts'].get(k,0) for x in rs) for k in keys}
            groups.append(dict(method=method,K=K,runs=len(rs),tasks=len({r['task_id'] for r in rs}),means={k:v/len(rs) for k,v in sums.items()},duplicate_rate=sums.get('duplicate_hit_occurrences',0)/sums['retrieved_hits'],mean_execute_ms=1000*statistics.mean(x['execute_wall'] for x in rs),mean_acquisition_ms=1000*statistics.mean(x['acquisition_seconds'] for x in rs),mean_evaluation_after_acquisition_ms=1000*statistics.mean(x['evaluation_after_acquisition_seconds'] for x in rs),stops=dict(collections.Counter(x['stop'] for x in rs)),all_positive_completion_runs=sum(x['first_all_positive_event'] is not None for x in rs)))
    write(OUT/'DIAGNOSTIC_SUMMARY.json',groups)
    profiles=[]
    for row in profile_rows:
        if row['method'] not in METHODS:continue
        p=OLD/'profile-before'/Path(row['report']).parent/'PROFILE.pstats';s=pstats.Stats(str(p));rrf=[];funcs=[]
        for (file,line,name),(cc,nc,tt,ct,callers) in s.stats.items():
            funcs.append(dict(file=file,line=line,function=name,calls=nc,self_seconds=tt,cumulative_seconds=ct))
            if name=='score' and ('spindle_rank_aware' in file or 'spindle_scheduling' in file):rrf.append(nc)
        x=cost_one(OLD/'profile-before'/row['report'],truth[row['task_id']],tasks[row['task_id']]);assert sum(rrf)==x['counts'].get('rrf_score_calls',0)
        if row['method']=='rank_best':
            for name,key in [('heappush','heap_pushes'),('heappop','heap_pops')]:
                assert sum(v[1] for k,v in s.stats.items() if name in k[2])==x['counts'].get(key,0)
        profiles.append(dict(task_id=row['task_id'],method=row['method'],K=row['K'],total_profile_self=s.total_tt,rrf_calls_verified=sum(rrf),top_self=sorted(funcs,key=lambda x:-x['self_seconds'])[:12],pstats=str(p)))
    write(OUT/'PSTATS_RECHECK.json',profiles)
    examples={}
    for name,key in [('duplicate_retrieval','zero_novel_id_queries'),('repeated_candidate_scoring','rrf_score_calls'),('post_all_route_search','post_all_positive_routes_queries'),('unproductive_fact_opens','zero_new_fact_opens')]:
        candidates=[x for x in details if x['repetition']==0];example=max(candidates,key=lambda x:x['counts'].get(key,0));examples[name]=example
    write(OUT/'COST_WITNESSES.json',examples)
    print(json.dumps(dict(groups=groups,witnesses={k:dict(task_id=v['task_id'],method=v['method'],K=v['K'],counts=v['counts']) for k,v in examples.items()}),indent=2))
if __name__=='__main__':main()

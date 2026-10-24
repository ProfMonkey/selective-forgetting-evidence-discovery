"""Explicit multifactual parser adaptation of Adaptive Spindle v0.2.
Original policy/default source remains in adaptive_spindle.py.

This is a search policy, not a verifier. Meetings never terminate search.
All candidates, including nonproof bodies, remain submitted.
"""
import json
import re
from collections import deque
from ..contracts.schemas import MethodOutput
from .body_facts import triples


class AdaptiveMultiFactSpindleSearch:
    def __init__(self, bridge_priority=0, directional=1, fairness_interval=4,
                 page_size=20, max_queries=1000, max_depth=32, max_offset=1000,
                 blocked_open_ordinal=0, schedule=0, stop_rule=0, patience=8, min_opens=12, fact_decoder=None):
        self.fact_decoder=fact_decoder
        self.bridge_priority=bridge_priority; self.directional=directional
        self.fairness_interval=fairness_interval; self.page_size=page_size
        self.max_queries=max_queries; self.max_depth=max_depth; self.max_offset=max_offset
        self.blocked_open_ordinal=blocked_open_ordinal
        self.schedule=schedule;self.stop_rule=stop_rule;self.patience=patience;self.min_opens=min_opens

    def run(self, task, access, seed, open_budget_count):
        del seed
        goals=re.findall(r'(\S+) reaches (\S+)',task.query_text)
        cursors={}; entity_sources={}; opened=[]; seen=set(); skipped=set(); edges=[]; calls=0
        operation_count=0; selection_count=0; last_side=1; offset_cut=False; depth_cut=False
        trace=getattr(access,'trace',lambda **kw:None)
        observed_entities={e for pair in goals for e in pair};observed_triples=set();nav_triples=set();observed_sources={}
        nav_drought=entity_drought=0;adaptive_stopped=False
        def emit(kind,**values):trace(kind=kind,**values)
        def add(q,depth,parent):
            nonlocal depth_cut
            previous=entity_sources.get(q)
            if previous is None or depth<previous[0]:entity_sources[q]=(depth,parent)
            if depth>self.max_depth:depth_cut=True;return
            if q not in cursors:
                cursors[q]={'query':q,'depth':depth,'parent':parent,'offset':0,
                            'buffer':deque(),'last':False,'active':True,'turn':0,'opens':0,'novel_nav':0}
                emit('branch_created',query=q,depth=depth,parent_memory_id=parent)
        # Public goal tokens only: equal initial scheduling for both sides.
        for a,b in goals:
            add(a,0,'');add(b,0,'')
        if not goals:add(task.query_text,0,'')
        def reachable(start,reverse=False):
            nonlocal operation_count
            graph={}
            for a,b in edges:
                operation_count+=1
                u,v=(b,a) if reverse else (a,b)
                graph.setdefault(u,[]).append(v)
            reached={start};todo=[start]
            while todo:
                for v in graph.get(todo.pop(),[]):
                    operation_count+=1
                    if v not in reached:reached.add(v);todo.append(v)
            return reached
        def take(c):
            nonlocal calls,offset_cut
            while True:
                while c['buffer']:
                    mid=c['buffer'].popleft()
                    if mid not in seen and mid not in skipped:return mid
                    emit('duplicate_result',memory_id=mid,query=c['query'])
                if c['last']:return None
                if c['offset']>self.max_offset:offset_cut=True;return None
                if calls>=self.max_queries:return None
                hits=access.search(c['query'],self.page_size,c['offset']);calls+=1
                c['offset']+=len(hits);c['last']=len(hits)<self.page_size
                c['buffer'].extend(h['memory_id'] for h in hits)
        while len(opened)<open_budget_count:
            active=[c for c in cursors.values() if c['active']]
            if not active or calls>=self.max_queries:break
            left=set();right=set()
            for a,b in goals:
                left.update(reachable(a));right.update(reachable(b,True))
            for entity in sorted(left|right):
                if entity not in cursors:
                    depth,parent=entity_sources.get(entity,(self.max_depth+1,''))
                    add(entity,depth,parent)
            # Observed cross-side meetings are priorities, never truth feedback.
            shared=left&right
            selection_count+=1
            fair=(selection_count%self.fairness_interval==0)
            desired=1-last_side
            snapshot=[{'query':c['query'],'depth':c['depth'],'parent':c['parent'],'turn':c['turn'],
                       'buffer_count':len(c['buffer']),'known_fresh_count':sum(mid not in seen and mid not in skipped for mid in c['buffer']),
                       'offset':c['offset'],'last_page':c['last'],'opens':c['opens'],'novel_nav':c['novel_nav'],
                       'eligible_observed_source_ids':sorted(observed_sources.get(c['query'],set()))} for c in active]
            emit('decision_state',state=json.dumps({'open_count':len(opened),'calls':calls,
                 'left':sorted(left),'right':sorted(right),'active':snapshot,
                 'nav_drought':nav_drought,'entity_drought':entity_drought,
                 'observed_entity_count':len(observed_entities),'observed_triple_count':len(observed_triples),
                 'selection_count':selection_count,'last_side':last_side},separators=(',',':')))
            def score(c):
                nonlocal operation_count
                operation_count+=1
                q=c['query'];side=0 if q in left and q not in right else 1 if q in right and q not in left else 2
                priority=(2 if q in shared else 1 if q in left|right else 0) if self.bridge_priority else 0
                fresh=sum(mid not in seen and mid not in skipped for mid in c['buffer'])
                # Both probes use only already returned IDs or opened bodies.
                penalty=(len(c['buffer'])-fresh)/max(1,len(c['buffer'])) if self.schedule==1 else 0
                novelty=(c['novel_nav']+1)/(c['opens']+1) if self.schedule==2 else 0
                return (0 if fair else penalty,0 if fair else -novelty,
                        0 if fair else -priority,0 if fair else int(side!=desired),c['turn'],c['depth'],q)
            c=min(active,key=score);c['turn']=selection_count
            if c['query'] in left:last_side=0
            elif c['query'] in right:last_side=1
            emit('branch_selected',query=c['query'],parent_memory_id=c['parent'],
                 depth=c['depth'],fairness_turn=fair,observed_meeting=bool(shared),
                 subproblems=json.dumps([(a,c['query'],b) for a,b in goals],separators=(',',':')),
                 analysis_operation_count=operation_count)
            mid=take(c)
            if mid is None:c['active']=False;continue
            if self.blocked_open_ordinal and len(opened)+1==self.blocked_open_ordinal and not skipped:
                skipped.add(mid);emit('counterfactual_skip',memory_id=mid);continue
            record=access.open(mid);seen.add(mid);opened.append(mid);c['opens']+=1
            emit('open_context',memory_id=mid,query=c['query'],parent_memory_id=c['parent'],depth=c['depth'])
            decoded=triples(record.text,self.fact_decoder)
            valid=bool(decoded)
            new_entities=0;new_navigation=False
            for a,r,b in decoded:
                operation_count+=1
                for entity in (a,b):observed_sources.setdefault(entity,set()).add(mid)
                new_entities+=len({a,b}-observed_entities);observed_entities.update((a,b));observed_triples.add((a,r,b))
                if r in ('link','inverse_link','alias') and a!=b:
                    new_navigation=bool(new_navigation or (a,r,b) not in nav_triples);nav_triples.add((a,r,b))
            nav_drought=0 if new_navigation else nav_drought+1
            entity_drought=0 if new_entities else entity_drought+1
            c['novel_nav']+=int(new_navigation)
            emit('visible_progress',memory_id=mid,new_entity_count=new_entities,new_navigation_relation=new_navigation,
                 nav_drought=nav_drought,entity_drought=entity_drought,query=c['query'])
            signal=nav_drought if self.stop_rule==1 else entity_drought
            if self.stop_rule and len(opened)>=self.min_opens and signal>=self.patience:
                adaptive_stopped=True
                emit('adaptive_stop_decision',rule=self.stop_rule,patience=self.patience,min_opens=self.min_opens,
                     open_count=len(opened),signal_value=signal,visible_only=True)
                break
            if not valid:continue
            for a,r,b in decoded:
                emit('observed_relation',memory_id=mid,subject=a,relation=r,object=b)
                if r not in ('link','inverse_link','alias') or a==b:continue
                u,v=(b,a) if r=='inverse_link' else (a,b)
                edges.append((u,v))
                if r=='alias':edges.append((v,u))
                for entity in (u,v):
                    depth=c['depth']+1
                    previous=entity_sources.get(entity)
                    if previous is None or depth<previous[0]:entity_sources[entity]=(depth,mid)
                if self.directional:
                    if u in left or v in right or r=='alias':
                        for e in (u,v):add(e,c['depth']+1,mid)
                else:
                    for e in (u,v):add(e,c['depth']+1,mid)
                emit('cues_updated',memory_id=mid,entity_count=len(cursors),relation_count=len(edges),
                     analysis_operation_count=operation_count)
        reason=('adaptive_stopped' if adaptive_stopped else 'budget_reached' if len(opened)>=open_budget_count else 'query_guard' if calls>=self.max_queries
                else 'index_offset_limit' if offset_cut else 'depth_guard' if depth_cut else 'frontier_exhausted')
        emit('search_stop',reason=reason,analysis_operation_count=operation_count,
             entity_count=len(cursors),relation_count=len(edges),branch_count=len(cursors))
        access.submit(opened)
        return MethodOutput(task.task_id,opened,search_diagnostics={
            'stop_reason':reason,'query_count':str(calls),'analysis_operation_count':str(operation_count),
            'entity_count':str(len(cursors)),'relation_count':str(len(edges)),
            'branch_count':str(len(cursors)),'selected_branch_count':str(selection_count),
            'scope':'visible signals only; adaptive stop is empirical risk acceptance, never a completeness certificate'})

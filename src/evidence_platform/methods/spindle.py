"""Spindle v0.1: visible directed frontiers, bridge gaps and fair exploration.

This is a search policy, not a verifier. Meetings never terminate search.
All candidates, including nonproof bodies, remain submitted.
"""
import json
import re
from collections import deque
from ..contracts.schemas import MethodOutput


class SpindleSearch:
    def __init__(self, bridge_priority=1, directional=1, fairness_interval=4,
                 page_size=20, max_queries=1000, max_depth=32, max_offset=1000,
                 blocked_open_ordinal=0):
        self.bridge_priority=bridge_priority; self.directional=directional
        self.fairness_interval=fairness_interval; self.page_size=page_size
        self.max_queries=max_queries; self.max_depth=max_depth; self.max_offset=max_offset
        self.blocked_open_ordinal=blocked_open_ordinal

    def run(self, task, access, seed, open_budget_count):
        del seed
        goals=re.findall(r'(\S+) reaches (\S+)',task.query_text)
        cursors={}; entity_sources={}; opened=[]; seen=set(); skipped=set(); edges=[]; calls=0
        operation_count=0; selection_count=0; last_side=1; offset_cut=False; depth_cut=False
        trace=getattr(access,'trace',lambda **kw:None)
        def emit(kind,**values):trace(kind=kind,**values)
        def add(q,depth,parent):
            nonlocal depth_cut
            previous=entity_sources.get(q)
            if previous is None or depth<previous[0]:entity_sources[q]=(depth,parent)
            if depth>self.max_depth:depth_cut=True;return
            if q not in cursors:
                cursors[q]={'query':q,'depth':depth,'parent':parent,'offset':0,
                            'buffer':deque(),'last':False,'active':True,'turn':0}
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
            def score(c):
                nonlocal operation_count
                operation_count+=1
                q=c['query'];side=0 if q in left and q not in right else 1 if q in right and q not in left else 2
                priority=(2 if q in shared else 1 if q in left|right else 0) if self.bridge_priority else 0
                return (0 if fair else -priority,0 if fair else int(side!=desired),c['turn'],c['depth'],q)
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
            record=access.open(mid);seen.add(mid);opened.append(mid)
            emit('open_context',memory_id=mid,query=c['query'],parent_memory_id=c['parent'],depth=c['depth'])
            try:triple=json.loads(record.text.rsplit(' | ',1)[1])
            except (IndexError,ValueError):continue
            if not isinstance(triple,list) or len(triple)!=3 or not all(type(x) is str for x in triple):continue
            a,r,b=triple;operation_count+=1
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
        reason=('budget_reached' if len(opened)>=open_budget_count else 'query_guard' if calls>=self.max_queries
                else 'index_offset_limit' if offset_cut else 'depth_guard' if depth_cut else 'frontier_exhausted')
        emit('search_stop',reason=reason,analysis_operation_count=operation_count,
             entity_count=len(cursors),relation_count=len(edges),branch_count=len(cursors))
        access.submit(opened)
        return MethodOutput(task.task_id,opened,search_diagnostics={
            'stop_reason':reason,'query_count':str(calls),'analysis_operation_count':str(operation_count),
            'entity_count':str(len(cursors)),'relation_count':str(len(edges)),
            'branch_count':str(len(cursors)),'selected_branch_count':str(selection_count),
            'scope':'observed directed frontier; meetings never certify completeness'})

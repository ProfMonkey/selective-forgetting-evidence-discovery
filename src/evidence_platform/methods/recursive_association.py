"""Diagnostic search rules using only the public task and legal proxy observations.

No success feedback, corpus enumeration, labels or verifier calls. Each query has
its own cursor; already opened hits do not consume a new-open quota. A round
visits one new record per query so a large branch cannot monopolize the budget.
"""
import json
import re
from collections import deque
from ..contracts.schemas import MethodOutput


class RecursiveAssociationSearch:
    def __init__(self, recursive=1, relation_filter=1, seed_count=2,
                 page_size=20, max_queries=200, max_depth=32, max_offset=1000):
        self.recursive=recursive;self.relation_filter=relation_filter
        self.seed_count=seed_count;self.page_size=page_size
        self.max_queries=max_queries;self.max_depth=max_depth;self.max_offset=max_offset

    def run(self, task, access, seed, open_budget_count):
        del seed
        opened=[];seen=set();queued=set();frontier=deque();calls=0
        actions=[];pruned_depth=False;pruned_offset=False;guard=False

        def enqueue(query, depth, parent):
            nonlocal pruned_depth
            if depth>self.max_depth:
                pruned_depth=True;return
            if query not in queued:
                queued.add(query)
                frontier.append({'query':query,'depth':depth,'parent':parent,
                                 'offset':0,'buffer':deque(),'last':False})

        def take(cursor):
            nonlocal calls,guard,pruned_offset
            while True:
                while cursor['buffer']:
                    mid=cursor['buffer'].popleft()
                    if mid not in seen:return mid
                if cursor['last']:return None
                if cursor['offset']>self.max_offset:
                    pruned_offset=True;return None
                if calls>=self.max_queries:
                    guard=True;return None
                hits=access.search(cursor['query'],self.page_size,cursor['offset']);calls+=1
                cursor['offset']+=len(hits)
                cursor['last']=len(hits)<self.page_size
                cursor['buffer'].extend(hit['memory_id'] for hit in hits)

        def visit(mid,cursor,expand):
            record=access.open(mid);seen.add(mid);opened.append(mid)
            actions.append({'memory_id':mid,'query':cursor['query'],
                            'parent_memory_id':cursor['parent'],'depth':cursor['depth']})
            if not expand:return
            try:fact=json.loads(record.text.rsplit(' | ',1)[1])
            except (IndexError,ValueError):return
            if not isinstance(fact,list) or len(fact)!=3 or not all(type(x) is str for x in fact):return
            a,relation,b=fact
            if self.relation_filter and (relation not in ('link','inverse_link','alias') or a==b):return
            for entity in (a,b):enqueue(entity,cursor['depth']+1,mid)

        root={'query':task.query_text,'depth':0,'parent':'','offset':0,'buffer':deque(),'last':False}
        for _ in range(min(self.seed_count,open_budget_count)):
            mid=take(root)
            if mid is None:break
            visit(mid,root,True)
        # Endpoints are public information. Query them separately to avoid OR
        # query competition; this also permits recovery after irrelevant seeds.
        for a,b in re.findall(r'(\S+) reaches (\S+)',task.query_text):
            for entity in (a,b):enqueue(entity,0,'')
        while frontier and len(opened)<open_budget_count and not guard:
            cursor=frontier.popleft();mid=take(cursor)
            if mid is not None:
                visit(mid,cursor,bool(self.recursive));frontier.append(cursor)
        reason=('budget_reached' if len(opened)>=open_budget_count else
                'query_guard' if guard else 'index_offset_limit' if pruned_offset else
                'depth_guard' if pruned_depth else 'frontier_exhausted')
        access.submit(opened)
        metadata=[]
        for action in actions[:128]:
            if len(json.dumps(metadata+[action],separators=(',',':')))>16000:break
            metadata.append(action)
        return MethodOutput(task.task_id,opened,search_diagnostics={
            'stop_reason':reason,'query_count':str(calls),
            'actions_json':json.dumps(metadata,separators=(',',':')),
            'action_metadata_count':str(len(metadata)),
            'action_metadata_truncated':str(len(actions)>len(metadata)),
            'scope':'legal visible frontier only; exhaustion does not certify all corpus evidence'})

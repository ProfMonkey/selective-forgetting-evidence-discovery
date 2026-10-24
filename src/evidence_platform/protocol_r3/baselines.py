"""Executable lexical/observed-graph baselines; no hidden graph or gold input.

These are new versioned adapters, not reimplementations of IRCoT or HippoRAG.
"""
from dataclasses import dataclass
from collections import deque
import heapq
import json
from .core import Fact


class Port:
    """Narrow cooperative API. Python reflection is not a security boundary."""
    __slots__ = ('__search', '__open', '__event', 'opened', 'calls', 'max_queries')

    def __init__(self, gate, max_queries=200):
        self.__search=gate.search; self.__open=gate.open; self.__event=gate.event
        self.opened=[]; self.calls=0; self.max_queries=max_queries

    def search(self, query, limit=20, offset=0):
        if self.calls>=self.max_queries: raise SearchLimit('QUERY_LIMIT')
        self.calls+=1
        return self.__search(query,limit,offset)

    def open(self, mid):
        text=self.__open(mid)
        if mid not in self.opened:self.opened.append(mid)
        return text

    def trace(self, **values):self.__event('method_action', **values)


class SearchLimit(RuntimeError):pass


@dataclass(frozen=True)
class PublicInput:
    task_id: str
    query: str
    endpoints: tuple[str,...]
    refutations_json: str | None = None


def rrf(rankings, constant=60):
    if constant<=0:raise ValueError('RRF_CONSTANT')
    scores={}
    for ranking in rankings:
        if len(ranking)!=len(set(ranking)):raise ValueError('DUPLICATE_RANK_ID')
        for rank,mid in enumerate(ranking,1):scores[mid]=scores.get(mid,0)+1/(constant+rank)
    return sorted(scores,key=lambda mid:(-scores[mid],mid)),scores


def visible_entities(text):
    result=[]
    for line in text.splitlines():
        try:f=Fact(**json.loads(line))
        except (ValueError,TypeError,json.JSONDecodeError):continue
        for e in (f.subject,f.object):
            if e not in result:result.append(e)
    return result


class LexicalSearch:
    """BM25 or RRF over query + public-endpoint rankings, ID-only before opening."""
    def __init__(self, fusion=False, page_size=20, max_offset=1000):
        self.fusion=fusion;self.page_size=page_size;self.max_offset=max_offset

    def run(self, task, port, K, seed=0):
        del seed
        queries=list(dict.fromkeys((task.query,)+task.endpoints)) if self.fusion else [task.query]
        rankings=[];cut=False
        try:
            for query in queries:
                ids=[];offset=0
                while offset<=self.max_offset:
                    hits=port.search(query,self.page_size,offset)
                    ids.extend(h['memory_id'] for h in hits)
                    if len(hits)<self.page_size:break
                    # Single query needs only K candidates; RRF takes the declared full window.
                    if not self.fusion and len(ids)>=K:break
                    offset+=len(hits)
                else:cut=True
                rankings.append(ids)
            ordered,_=rrf(rankings) if self.fusion else (rankings[0],{})
            for mid in ordered[:K]:port.open(mid)
            reason='BODY_BUDGET' if len(port.opened)>=K else 'OFFSET_LIMIT' if cut else 'RANK_WINDOW_EXHAUSTED'
        except SearchLimit as e:reason=str(e)
        port.trace(action='stop',reason=reason,policy='rrf' if self.fusion else 'bm25')
        return {'candidates':list(port.opened),'stop':reason,'reference_complete_claim':False}


class ObservedGraphSearch:
    """BFS over queries discovered from paid bodies, not full-KG BFS.

    At each query vertex process its ranked record edges before depth+1 queries.
    Multisource initializes every public endpoint at depth zero. Rank-best uses
    within-query reciprocal rank, never compares BM25 scores across queries.
    """
    def __init__(self, policy='multisource_bfs', page_size=20,max_depth=32,max_offset=1000):
        if policy not in ('bfs','multisource_bfs','rank_best'):raise ValueError('POLICY')
        self.policy=policy;self.page_size=page_size;self.max_depth=max_depth;self.max_offset=max_offset

    def run(self,task,port,K,seed=0):
        del seed
        cursors=[];known=set();frontier=[];serial=0;depth_cut=False;offset_cut=False
        def add(query,depth,parent):
            nonlocal serial,depth_cut
            if query in known:return
            if depth>self.max_depth:depth_cut=True;return
            known.add(query)
            c={'q':query,'depth':depth,'parent':parent,'order':serial,'offset':0,'buffer':deque(),'last':False,'rank':0}
            serial+=1;cursors.append(c)
            port.trace(action='branch_created',query=query,depth=depth,parent=parent)
            return c
        initial=task.endpoints if self.policy=='multisource_bfs' else (task.query,)
        for q in dict.fromkeys(initial):add(q,0,None)
        def take(c):
            nonlocal offset_cut
            while True:
                while c['buffer']:
                    mid,rank=c['buffer'].popleft()
                    if mid not in port.opened:return mid,rank
                if c['last']:return None
                if c['offset']>self.max_offset:offset_cut=True;return None
                hits=port.search(c['q'],self.page_size,c['offset'])
                c['buffer'].extend((h['memory_id'],c['offset']+i+1) for i,h in enumerate(hits))
                c['offset']+=len(hits);c['last']=len(hits)<self.page_size
        reason='OBSERVED_FRONTIER_EXHAUSTED'
        try:
            if self.policy=='rank_best':
                filled=0
                while len(port.opened)<K:
                    # One lookahead per query; ID/score only, no unmetered body.
                    while filled<len(cursors):
                        c=cursors[filled];filled+=1;hit=take(c)
                        if hit:heapq.heappush(frontier,(hit[1],c['depth'],c['order'],hit[0],c))
                    if not frontier:break
                    _,_,_,mid,c=heapq.heappop(frontier)
                    if mid not in port.opened:
                        text=port.open(mid);port.trace(action='visit',query=c['q'],mid=mid,depth=c['depth'])
                        for e in visible_entities(text):add(e,c['depth']+1,mid)
                    hit=take(c)
                    if hit:heapq.heappush(frontier,(hit[1],c['depth'],c['order'],hit[0],c))
            else:
                i=0
                while i<len(cursors) and len(port.opened)<K:
                    c=cursors[i];hit=take(c)
                    if not hit:i+=1;continue
                    mid,_=hit;text=port.open(mid)
                    port.trace(action='visit',query=c['q'],mid=mid,depth=c['depth'])
                    for e in visible_entities(text):add(e,c['depth']+1,mid)
            if len(port.opened)>=K:reason='BODY_BUDGET'
            elif offset_cut:reason='OFFSET_LIMIT'
            elif depth_cut:reason='DEPTH_LIMIT'
        except SearchLimit as e:reason=str(e)
        port.trace(action='stop',reason=reason,policy=self.policy)
        return {'candidates':list(port.opened),'stop':reason,'reference_complete_claim':False}


METHODS={'bm25':lambda:LexicalSearch(),'rrf_public':lambda:LexicalSearch(True),
         'bfs_observed':lambda:ObservedGraphSearch('bfs'),
         'multisource_bfs':lambda:ObservedGraphSearch('multisource_bfs'),
         'rank_best':lambda:ObservedGraphSearch('rank_best')}

class ReviewedSummaryPort(Port):
    """Explicit S-only adapter; summary validation is runner-owned, never method labels.
    Default L/D Port remains unchanged. Cooperative API, not reflection sandbox.
    """
    __slots__=('__summary',)
    def __init__(self,gate,registry,*,tier,max_queries=200):
        if tier!='S':raise ValueError('REVIEWED_SUMMARY_REQUIRES_S')
        super().__init__(gate,max_queries)
        def expose(sid):
            if gate.phase!='acquisition':gate.reject('SUMMARY_AFTER_SEAL')
            from .core import digest
            from .access import BodyLimit
            from .summary_receipts import SummaryUnjudged
            row=gate.db.execute('SELECT content,origins FROM offline_summaries WHERE summary_id=?',(sid,)).fetchone()
            if row is None:gate.reject('UNKNOWN_SUMMARY')
            text,encoded=row;origins=json.loads(encoded)
            if not origins or any(not isinstance(vs,list) or not vs or any(not isinstance(mid,str) or not mid for mid in vs) for vs in origins.values()):gate.reject('SUMMARY_SOURCE_MAP')
            ids={m for vs in origins.values() for m in vs}
            if not ids<=gate.authorized:gate.reject('UNAUTHORIZED_SUMMARY_SOURCES')
            if len(gate.opened|ids)>gate.budget:
                gate.event('BODY_LIMIT',requested=sorted(ids));raise BodyLimit()
            # Side-effect-free certificate preflight: no rejected content is exposed/ingested.
            event={'kind':'offline_summary_exposure','summary_id':sid,'content':text,'origins':origins,'seq':0,'hash':'PREFLIGHT_NOT_EXPOSURE','phase':gate.phase}
            try:
                for line in text.splitlines():
                    f=Fact(**json.loads(line))
                    for mid in origins.get(f.key,[]):registry.receipt(f,mid,event)
            except (ValueError,TypeError) as error:
                gate.event('UNJUDGED_SUMMARY',summary_id=sid,reason=str(error));raise
            delivered=gate.expose_offline_summary(sid,tier=tier)
            for mid in sorted(ids):
                if mid not in self.opened:self.opened.append(mid)
            return delivered
        self.__summary=expose
    def open_summary(self,summary_id):return self.__summary(summary_id)

"""Development-only candidate scheduling ablations on the legal observed graph.

RRF ranks are within each query, never raw cross-query retrieval scores.
No verifier, reference, split, variant, or hidden graph is a policy input.
"""
from collections import defaultdict
import re

from ..contracts.schemas import MethodOutput
from .body_facts import triples



def observed_boundary_states(queries, left, right, edges):
    """Observed navigation SCC sinks/sources, not logical proof or gold reachability.

    Alias is already bidirectional navigation in v1. SCC condensation prevents
    alias/cycle internal edges from erasing a genuine outer frontier. A component
    touching both sides is nonboundary; unobserved isolated endpoints are unknown.
    """
    graph = defaultdict(set)
    vertices = set()
    for a,b in edges:
        graph[a].add(b); vertices.update((a,b))
    def reach(q):
        seen={q}; todo=[q]
        while todo:
            for v in graph.get(todo.pop(), ()):
                if v not in seen:seen.add(v);todo.append(v)
        return seen
    closure={v:reach(v) for v in vertices}
    states={}
    for q in queries:
        if q not in vertices:
            states[q]='UNKNOWN';continue
        component={v for v in vertices if v in closure[q] and q in closure[v]}
        meets_left=bool(component & left);meets_right=bool(component & right)
        outgoing=any(a in component and b not in component for a,b in edges)
        incoming=any(b in component and a not in component for a,b in edges)
        frontier=(meets_left and not outgoing) or (meets_right and not incoming)
        states[q]='OBSERVED_BOUNDARY' if frontier and not (meets_left and meets_right) else 'OBSERVED_NONBOUNDARY'
    return states

class SpindleSchedulingV3:
    def __init__(self, *, mode, adaptive_hub=False, rrf_constant=60,
                 fairness_interval=4, page_size=20, max_queries=200,
                 max_depth=32, max_offset=1000, fact_decoder=None):
        if rrf_constant <= 0 or fairness_interval < 1 or not 1 <= page_size <= 100:
            raise ValueError('INVALID_RANK_CONFIGURATION')
        if mode not in ("boundary", "focus", "window") or adaptive_hub:
            raise ValueError("V3_INDEPENDENT_MODE")
        self.mode = mode
        self.adaptive_hub = adaptive_hub
        self.rrf_constant = rrf_constant
        self.fairness_interval = fairness_interval
        self.page_size = page_size
        self.max_queries = max_queries
        self.max_depth = max_depth
        self.max_offset = max_offset
        self.fact_decoder = fact_decoder

    def run(self, task, access, seed, open_budget_count):
        del seed
        goals = re.findall(r'(\S+) reaches (\S+)', task.query_text)
        cursors, sources, candidates = {}, {}, {}
        positions, window_start, consumed = {}, {}, set()
        boundary_cache = {}
        opened, seen, edges, relations, entities = [], set(), set(), set(), set()
        calls = operations = selection = duplicates = graph_rebuilds = 0
        depth_cut = offset_cut = False
        graph_dirty = True
        left, right = set(), set()
        trace = getattr(access, 'trace', lambda **kw: None)

        def add(q, depth, parent):
            nonlocal depth_cut
            if q not in sources or depth < sources[q][0]:
                sources[q] = (depth, parent)
            if depth > self.max_depth:
                depth_cut = True
                return
            if q in cursors:
                return
            positions[q] = []
            window_start[q] = 0
            cursors[q] = dict(query=q, depth=depth, parent=parent, offset=0,
                              last=False, turn=0, opens=0, stale=0, repeat=0.0)
            trace(kind='branch_created', query=q, depth=depth, parent_memory_id=parent)

        for a, b in goals:
            add(a, 0, '')
            add(b, 0, '')
        if not goals:
            add(task.query_text, 0, '')

        def refresh_graph():
            nonlocal left, right, operations, graph_rebuilds, graph_dirty
            if not graph_dirty:
                return
            graph_rebuilds += 1
            forward, reverse = defaultdict(set), defaultdict(set)
            for a, b in edges:
                forward[a].add(b)
                reverse[b].add(a)
                operations += 1
            def reach(start, graph):
                nonlocal operations
                found, todo = {start}, [start]
                while todo:
                    for e in graph.get(todo.pop(), ()):
                        operations += 1
                        if e not in found:
                            found.add(e)
                            todo.append(e)
                return found
            left, right = set(), set()
            for a, b in goals:
                left.update(reach(a, forward))
                right.update(reach(b, reverse))
            graph_dirty = False
            for e in sorted(left | right):
                if e not in cursors:
                    depth, parent = sources.get(e, (self.max_depth + 1, ''))
                    add(e, depth, parent)

        def fill(c):
            nonlocal calls, offset_cut, duplicates, operations
            while not c['last'] and not any(c['query'] in rs and m not in seen
                                             for m, rs in candidates.items()):
                if c['offset'] > self.max_offset:
                    offset_cut = True
                    c['last'] = True
                    break
                if calls >= self.max_queries:
                    return
                hits = access.search(c['query'], self.page_size, c['offset'])
                calls += 1
                repeated = 0
                for i, hit in enumerate(hits):
                    mid = hit['memory_id']
                    rank = c['offset'] + i + 1
                    ranks = candidates.setdefault(mid, {})
                    if mid in seen or ranks:
                        repeated += 1
                        duplicates += 1
                    ranks[c['query']] = min(rank, ranks.get(c['query'], rank))
                    operations += 1
                positions[c['query']].extend(h['memory_id'] for h in hits)
                c['repeat'] = repeated / len(hits) if hits else 1.0
                trace(kind='ranking_observed', query=c['query'], offset=c['offset'],
                      ranked_ids=[h['memory_id'] for h in hits], duplicate_fraction=c['repeat'])
                c['offset'] += len(hits)
                c['last'] = len(hits) < self.page_size

        def weight(c):
            q = c['query']
            if self.mode == 'boundary':
                return 1.5 if boundary_cache.get(q) == 'OBSERVED_BOUNDARY' else 1.0
            if self.mode == 'focus' and 2 * len(opened) >= open_budget_count:
                return 1.5 if q in consumed else 1.0
            return 1.0

        def advance_window(q):
            pos = positions[q]
            while window_start[q] < len(pos):
                start = window_start[q]
                if not all(mid in seen for mid in pos[start:start + 2]):
                    break
                window_start[q] += 2
                trace(kind='window_advanced', query=q, start_rank=window_start[q]+1)

        while len(opened) < open_budget_count:
            refresh_graph()
            if self.mode == 'boundary':
                boundary_cache = observed_boundary_states(cursors, left, right, edges)

            # Every observed branch has a page before cross-branch selection.
            for c in list(cursors.values()):
                fill(c)
            if self.mode == 'window':
                for q in cursors:
                    advance_window(q)
                available = {}
                for m, rs in candidates.items():
                    if m in seen:
                        continue
                    active = {q: rank for q, rank in rs.items()
                              if window_start[q] < rank <= window_start[q] + 2}
                    if active:
                        available[m] = active
            else:
                available = {m: rs for m, rs in candidates.items() if m not in seen}
            trace(kind='v3_selection_state', mode=self.mode, opened_count=len(opened),
                  budget=open_budget_count, boundary=dict(boundary_cache),
                  query_states={q: ('OFFSET_GUARD' if c['last'] and c['offset'] > self.max_offset else
                                   'QUERY_EXHAUSTED' if c['last'] else
                                   'QUERIED_WITH_CANDIDATES' if c['offset'] else 'UNQUERIED')
                                for q,c in cursors.items()},
                  candidate_consumption_served=sorted(consumed),
                  fairness_counters={q:c['turn'] for q,c in cursors.items()},
                  windows={q:[v+1,v+2] for q,v in window_start.items()} if self.mode=='window' else {},
                  available_ranks={m:dict(rs) for m,rs in available.items()})
            if not available:
                break
            selection += 1
            fair = selection % self.fairness_interval == 0
            live = [c for q, c in cursors.items()
                    if any(q in rs for rs in available.values())]
            forced = min(live, key=lambda c: (c['turn'], c['depth'], c['query'])) if fair else None
            eligible = {m: rs for m, rs in available.items()
                        if forced is None or forced['query'] in rs}
            def score(mid):
                return sum(weight(cursors[q]) / (self.rrf_constant + rank)
                           for q, rank in eligible[mid].items())
            mid = min(eligible, key=lambda m: (-score(m), min(eligible[m].values()), m))
            ranks = available[mid]
            origin = forced or min((cursors[q] for q in ranks),
                                   key=lambda c: (ranks[c['query']], c['depth'], c['query']))
            origin['turn'] = selection
            origin['opens'] += 1
            trace(kind='candidate_selected', memory_id=mid, query=origin['query'],
                  query_ranks=dict(ranks), fusion_score=score(mid), fairness_turn=fair,
                  branch_weights={q: weight(cursors[q]) for q in ranks},
                  parent_memory_id=origin['parent'], depth=origin['depth'])
            record = access.open(mid)
            seen.add(mid)
            opened.append(mid)
            if self.mode == 'focus':
                new_consumed = set(ranks) - consumed
                consumed.update(ranks)
                trace(kind='candidate_consumption', memory_id=mid, step=selection,
                      branches=sorted(ranks), newly_served=sorted(new_consumed),
                      fairness_counters={q:c['turn'] for q,c in cursors.items()})
            before = len(relations) + len(entities)
            for a, relation, b in triples(record.text, self.fact_decoder):
                operations += 1
                trace(kind='observed_relation', memory_id=mid, subject=a,
                      relation=relation, object=b)
                if relation not in ('link', 'inverse_link', 'alias') or a == b:
                    continue
                u, v = (b, a) if relation == 'inverse_link' else (a, b)
                relations.add((u, relation, v))
                entities.update((u, v))
                edges.add((u, v))
                if relation == 'alias':
                    edges.add((v, u))
                graph_dirty = True
                for e in (u, v):
                    depth = origin['depth'] + 1
                    if e not in sources or depth < sources[e][0]:
                        sources[e] = (depth, mid)
                if u in left or v in right or relation == 'alias':
                    for e in (u, v):
                        add(e, origin['depth'] + 1, mid)
            gain = len(relations) + len(entities) - before
            origin['stale'] = origin['stale'] + 1 if gain == 0 else 0
            trace(kind='branch_productivity', query=origin['query'], memory_id=mid,
                  new_relation_entity_count=gain, stale=origin['stale'])
        reason = ('budget_reached' if len(opened) >= open_budget_count else
                  'query_guard' if calls >= self.max_queries else
                  'index_offset_limit' if offset_cut else
                  'depth_guard' if depth_cut else 'frontier_exhausted')
        diagnostics = dict(stop_reason=reason, query_count=str(calls),
                           analysis_operation_count=str(operations),
                           duplicate_candidate_count=str(duplicates),
                           graph_rebuild_count=str(graph_rebuilds),
                           branch_count=str(len(cursors)), selected_branch_count=str(selection))
        trace(kind='search_stop', **diagnostics)
        access.submit(opened)
        return MethodOutput(task.task_id, opened, search_diagnostics=diagnostics)

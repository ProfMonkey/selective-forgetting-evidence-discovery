"""Development-only candidate scheduling ablations on the legal observed graph.

RRF ranks are within each query, never raw cross-query retrieval scores.
No verifier, reference, split, variant, or hidden graph is a policy input.
"""
from collections import defaultdict
import re

from ..contracts.schemas import MethodOutput
from .body_facts import triples
from .candidate_rank_rules import rank_score, overlap_groups


class SpindleCandidateScheduleV2:
    def __init__(self, *, score_mode="best_rank", fairness_enabled=True, adaptive_hub=False, rrf_constant=60,
                 fairness_interval=4, page_size=20, max_queries=200,
                 max_depth=32, max_offset=1000, fact_decoder=None):
        if rrf_constant <= 0 or fairness_interval < 1 or not 1 <= page_size <= 100:
            raise ValueError('INVALID_RANK_CONFIGURATION')
        if adaptive_hub or score_mode not in ("rrf", "best_rank", "capped_rrf", "overlap_rrf"):
            raise ValueError("V2_SINGLE_FACTOR_ONLY")
        self.score_mode = score_mode
        self.fairness_enabled = fairness_enabled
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
                c['repeat'] = repeated / len(hits) if hits else 1.0
                trace(kind='ranking_observed', query=c['query'], offset=c['offset'],
                      ranked_ids=[h['memory_id'] for h in hits], duplicate_fraction=c['repeat'])
                c['offset'] += len(hits)
                c['last'] = len(hits) < self.page_size

        def weight(c):
            # Conditional and reversible, never a blanket permanent hub penalty.
            if not self.adaptive_hub:
                return 1.0
            degree = sum(c['query'] in edge for edge in edges)
            low_yield = c['stale'] >= 2 or (c['opens'] >= 2 and c['repeat'] >= .75)
            return .5 if degree >= 3 and low_yield else 1.0

        while len(opened) < open_budget_count:
            refresh_graph()
            # Every observed branch has a page before cross-branch selection.
            for c in list(cursors.values()):
                fill(c)
            available = {m: rs for m, rs in candidates.items() if m not in seen}
            if not available:
                break
            selection += 1
            fair = self.fairness_enabled and selection % self.fairness_interval == 0
            live = [c for q, c in cursors.items()
                    if any(q in rs for rs in available.values())]
            forced = min(live, key=lambda c: (c['turn'], c['depth'], c['query'])) if fair else None
            eligible = {m: rs for m, rs in available.items()
                        if forced is None or forced['query'] in rs}
            query_groups = None
            if self.score_mode == 'overlap_rrf':
                signatures = {q: {m for m, rs in candidates.items() if q in rs} for q in cursors}
                query_groups = overlap_groups(signatures)
            def score(mid):
                return rank_score(eligible[mid], self.score_mode,
                                  constant=self.rrf_constant, groups=query_groups)
            mid = min(eligible, key=lambda m: (-score(m), min(eligible[m].values()), m))
            ranks = available[mid]
            origin = forced or min((cursors[q] for q in ranks),
                                   key=lambda c: (ranks[c['query']], c['depth'], c['query']))
            origin['turn'] = selection
            origin['opens'] += 1
            trace(kind='candidate_selected', memory_id=mid, query=origin['query'],
                  query_ranks=dict(ranks), fusion_score=score(mid), fairness_turn=fair,
                  branch_weights={q: weight(cursors[q]) for q in ranks},
                  score_mode=self.score_mode, query_groups=query_groups,
                  parent_memory_id=origin['parent'], depth=origin['depth'])
            record = access.open(mid)
            seen.add(mid)
            opened.append(mid)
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

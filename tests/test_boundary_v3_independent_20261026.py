"""Independent engineering audit; not a held-out performance experiment."""
import itertools
import random
from types import SimpleNamespace
import networkx as nx
from evidence_platform.methods.spindle_scheduling_v3 import observed_boundary_states, SpindleSchedulingV3
from test_spindle_rank_aware import Access


def oracle(queries, left, right, edges):
    graph = nx.DiGraph()
    graph.add_edges_from(edges)
    components = list(nx.strongly_connected_components(graph))
    condensed = nx.condensation(graph, components)
    mapping = condensed.graph['mapping']
    answer = {}
    for q in queries:
        if q not in mapping:
            answer[q] = 'UNKNOWN'
            continue
        c = mapping[q]
        members = condensed.nodes[c]['members']
        l, r = bool(members & left), bool(members & right)
        boundary = ((l and condensed.out_degree(c) == 0) or
                    (r and condensed.in_degree(c) == 0)) and not (l and r)
        answer[q] = 'OBSERVED_BOUNDARY' if boundary else 'OBSERVED_NONBOUNDARY'
    return answer


def test_exhaustive_four_vertex_directed_graphs():
    pairs = [(a, b) for a in range(4) for b in range(4) if a != b]
    for mask in range(1 << len(pairs)):
        edges = {e for i, e in enumerate(pairs) if mask & (1 << i)}
        for left, right in [({0}, {3}), ({0, 1}, {2, 3}), ({0, 1}, {1, 3})]:
            assert observed_boundary_states(range(5), left, right, edges) == oracle(range(5), left, right, edges)


def test_random_larger_graphs_with_self_loops():
    rng = random.Random(2026102602)
    for _ in range(2000):
        n = rng.randrange(1, 25)
        vertices = list(range(n))
        edges = {(a, b) for a in vertices for b in vertices if rng.random() < 0.12}
        left = {v for v in vertices if rng.random() < 0.3}
        right = {v for v in vertices if rng.random() < 0.3}
        assert observed_boundary_states(range(n+1), left, right, edges) == oracle(range(n+1), left, right, edges)


def test_random_scheduler_budget_replay_and_score_invariance():
    rng = random.Random(2026102603)
    task = SimpleNamespace(task_id='independent-audit', query_text='A reaches Z')
    class OtherScores(Access):
        def search(self, q, limit=20, offset=0):
            result = super().search(q, limit, offset)
            for i, item in enumerate(result):
                item['retrieval_score'] = (-1 if i % 2 else 1) * (10 ** 15)
            return result
    for i in range(300):
        ids = [f'm{j}' for j in range(rng.randrange(1, 35))]
        rankings = {q: rng.choices(ids, k=rng.randrange(0, 45)) for q in ['A', 'Z', 'X', 'Y']}
        bodies = {m: ' | '+repr(['A', 'link', 'X']).replace("'", '"') if j % 3 == 0 else ' | ["Y","link","Z"]' for j, m in enumerate(ids)}
        K = [0, 1, 4, 8, 16, 32, 64][i % 7]
        params = dict(mode='boundary', page_size=1+i % 20, max_queries=1+i % 15)
        a, b = Access(rankings, bodies), OtherScores(rankings, bodies)
        SpindleSchedulingV3(**params).run(task, a, 0, K)
        SpindleSchedulingV3(**params).run(task, b, 999, K)
        assert a.opened == b.opened
        assert len(a.opened) == len(set(a.opened)) <= K
        assert len(a.queries) <= params['max_queries']
        assert set(a.selected) <= set(a.opened)

"""Regression checks for boundary-v3 runtime-only optimization.

The reference below is the pre-optimization reachability closure. It is kept
in this TEST ONLY to detect changes to online decisions or boundary semantics.
"""
from collections import defaultdict
from itertools import permutations
from random import Random

from evidence_platform.methods import spindle_scheduling_v3 as scheduling
from test_spindle_rank_aware import Access, TASK

def load_frozen_module():
    import importlib.util
    from pathlib import Path
    path=Path(__file__).parent/'fixtures/frozen_boundary_v3_91330.py'
    spec=importlib.util.spec_from_file_location('evidence_platform.methods._frozen_boundary_runtime_test',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def test_new_query_on_duplicate_edge_invalidates_boundary_mapping():
    import json
    from pathlib import Path
    case=json.loads((Path(__file__).parent/'fixtures/boundary_v3_new_query_without_new_edge.json').read_text())
    got=Access(case['rankings'],case['bodies']);expected=Access(case['rankings'],case['bodies'])
    scheduling.SpindleSchedulingV3(**case['parameters']).run(TASK,got,0,case['K'])
    load_frozen_module().SpindleSchedulingV3(**case['parameters']).run(TASK,expected,0,case['K'])
    assert got.opened==expected.opened and got.queries==expected.queries
    assert got.events==expected.events

def test_complete_frozen_run_differential_with_depth_guards_and_repeated_edges():
    import json
    random=Random(2026102611);frozen=load_frozen_module();nodes=['A','Z','X','Y','P','Q']
    triples=[(a,'link',b) for a in nodes for b in nodes if a!=b]
    for i in range(500):
        ids=['m'+str(j) for j in range(12)]
        bodies={mid:' | '+json.dumps(random.choice(triples)) for mid in ids}
        rankings={q:random.sample(ids,random.randint(2,8)) for q in nodes}
        a,b=Access(rankings,bodies),Access(rankings,bodies)
        kwargs=dict(mode='boundary',max_depth=1+i%3)
        scheduling.SpindleSchedulingV3(**kwargs).run(TASK,a,0,12)
        frozen.SpindleSchedulingV3(**kwargs).run(TASK,b,0,12)
        assert a.opened==b.opened and a.queries==b.queries
        assert a.events==b.events


def frozen_boundary_states(queries, left, right, edges):
    graph = defaultdict(set)
    vertices = set()
    for a, b in edges:
        graph[a].add(b)
        vertices.update((a, b))
    def reach(q):
        seen = {q}
        todo = [q]
        while todo:
            for v in graph.get(todo.pop(), ()):
                if v not in seen:
                    seen.add(v)
                    todo.append(v)
        return seen
    closure = {v: reach(v) for v in vertices}
    states = {}
    for q in queries:
        if q not in vertices:
            states[q] = 'UNKNOWN'
            continue
        component = {v for v in vertices if v in closure[q] and q in closure[v]}
        meets_left = bool(component & left)
        meets_right = bool(component & right)
        outgoing = any(a in component and b not in component for a, b in edges)
        incoming = any(b in component and a not in component for a, b in edges)
        frontier = (meets_left and not outgoing) or (meets_right and not incoming)
        states[q] = ('OBSERVED_BOUNDARY' if frontier and not (meets_left and meets_right)
                     else 'OBSERVED_NONBOUNDARY')
    return states


def test_scc_matches_frozen_semantics_all_4_node_graphs():
    nodes = tuple(range(4))
    arcs = list(permutations(nodes, 2))
    query = nodes + ('not_seen',)
    for mask in range(1 << len(arcs)):
        edges = {arc for i, arc in enumerate(arcs) if (mask >> i) & 1}
        for left, right in (({0}, {3}), ({0, 1}, {1, 3}), ({0, 1, 2}, {0, 1, 2})):
            expected = frozen_boundary_states(query, left, right, edges)
            got = scheduling.observed_boundary_states(query, left, right, edges)
            assert got == expected, (edges, left, right)


def test_scc_matches_frozen_semantics_2000_random_graphs():
    random = Random(2026102602)
    for _ in range(2000):
        size = random.randint(1, 24)
        edges = {(random.randrange(size), random.randrange(size))
                 for _ in range(random.randint(0, size * 3))}
        left = {i for i in range(size) if random.random() < .3}
        right = {i for i in range(size) if random.random() < .3}
        queries = list(range(size)) + ['not_seen']
        assert scheduling.observed_boundary_states(queries, left, right, edges) == (
            frozen_boundary_states(queries, left, right, edges))


def _run(rankings, bodies, K):
    a = Access(rankings, bodies)
    scheduling.SpindleSchedulingV3(mode='boundary').run(TASK, a, 0, K)
    return a


def test_candidate_sequence_equal_to_frozen_boundary_logic(monkeypatch):
    cases = [
        ({'A': ['a0', 'a1', 'a2', 'a3'], 'Z': ['z0', 'z1', 'z2', 'z3']}, {}, 8),
        ({'A': ['a', 'alias', 'c'], 'Z': ['z', 'alias', 'c'],
          'X': ['x', 'c'], 'Y': ['y']},
         {'a': ' | ["A","link","X"]', 'alias': ' | ["X","alias","Y"]',
          'y': ' | ["Y","link","Z"]'}, 8),
        ({'A': ['shared', 'a1', 'a2'], 'Z': ['shared', 'z1', 'z2'],
          'X': ['shared', 'x1']},
         {'shared': ' | ["A","link","X"]',
          'x1': ' | ["X","link","Z"]'}, 8),
    ]
    for rankings, bodies, k in cases:
        optimized = _run(rankings, bodies, k)
        with monkeypatch.context() as m:
            m.setattr(scheduling, 'observed_boundary_states', frozen_boundary_states)
            frozen = _run(rankings, bodies, k)
        assert optimized.opened == frozen.opened
        assert optimized.selected == frozen.selected
        assert optimized.queries == frozen.queries
        opt_events = [(e['kind'], e.get('memory_id'), e.get('query_ranks'))
                      for e in optimized.events if e['kind'] == 'candidate_selected']
        old_events = [(e['kind'], e.get('memory_id'), e.get('query_ranks'))
                      for e in frozen.events if e['kind'] == 'candidate_selected']
        assert opt_events == old_events


def test_boundary_reused_between_body_opens_without_new_edges(monkeypatch):
    calls = [0]
    real = scheduling.observed_boundary_states
    def counted(*args):
        calls[0] += 1
        return real(*args)
    monkeypatch.setattr(scheduling, 'observed_boundary_states', counted)
    rankings = {'A': ['a' + str(i) for i in range(12)],
                'Z': ['z' + str(i) for i in range(12)]}
    a = _run(rankings, {}, 8)
    assert len(a.opened) == 8
    assert calls[0] == 1


def test_boundary_recomputed_after_legally_opened_relation(monkeypatch):
    calls = [0]
    original = scheduling.observed_boundary_states
    def counted(*args):
        calls[0] += 1
        return original(*args)
    monkeypatch.setattr(scheduling, 'observed_boundary_states', counted)
    rankings = {'A': ['first', 'second'], 'Z': [],
                'X': ['x1']}
    bodies = {'first': ' | ["A","link","X"]',
              'second': ' | ["A","link","X"]'}
    access = _run(rankings, bodies, 3)
    assert access.opened[0] == 'first'
    assert calls[0] >= 2
    selections = [e for e in access.events if e['kind'] == 'candidate_selected']
    assert len(selections) >= 2
    states = [e for e in access.events if e['kind'] == 'v3_selection_state']
    assert states[0]['boundary']['A'] == 'UNKNOWN'
    assert any(s['boundary'].get('X') == 'OBSERVED_BOUNDARY' for s in states[1:])

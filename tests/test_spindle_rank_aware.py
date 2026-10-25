import inspect
from types import SimpleNamespace

import pytest

from evidence_platform.methods.spindle_rank_aware import SpindleRankAwareSearch
from evidence_platform.methods.spindle import SpindleSearch


class Access:
    def __init__(self, rankings, bodies=None):
        self.rankings = rankings
        self.bodies = bodies or {}
        self.opened = []
        self.queries = []
        self.events = []
        self.selected = []

    def search(self, q, limit=20, offset=0):
        self.queries.append(q)
        return [{'memory_id': x, 'retrieval_score': 999999 - i}
                for i, x in enumerate(self.rankings.get(q, [])[offset:offset + limit])]

    def open(self, mid):
        assert mid not in self.opened
        self.opened.append(mid)
        return SimpleNamespace(text=self.bodies.get(mid, ''), memory_id=mid)

    def trace(self, **event):
        self.events.append(event)

    def submit(self, ids):
        assert set(ids) <= set(self.opened)
        self.selected = ids


TASK = SimpleNamespace(task_id='mechanism', query_text='A reaches Z')

def execute(rankings, K=8, bodies=None, **kw):
    access = Access(rankings, bodies)
    SpindleRankAwareSearch(**kw).run(TASK, access, 0, K)
    return access


def test_rrf_global_selection_and_merge_not_branch_round_robin():
    a = execute({'A': ['a', 'joint'], 'Z': ['z', 'joint']}, K=1)
    assert a.opened == ['joint']
    event = next(e for e in a.events if e['kind'] == 'candidate_selected')
    assert event['query_ranks'] == {'A': 2, 'Z': 2}
    assert event['fusion_score'] == pytest.approx(2 / 62)


def test_unique_candidate_single_open_and_rank_evidence():
    a = execute({'A': ['joint', 'a'], 'Z': ['joint', 'z']}, K=5)
    assert len(a.opened) == len(set(a.opened)) == 3
    assert set(a.selected) == set(a.opened)


def test_fair_branch_service_prevents_permanent_side_starvation():
    a = execute({'A': ['a' + str(i) for i in range(30)],
                 'Z': ['z' + str(i) for i in range(30)]}, K=16)
    selected = [e for e in a.events if e['kind'] == 'candidate_selected']
    assert {'A', 'Z'} <= {e['query'] for e in selected}
    assert all(any(e['query'] == side for e in selected[:8]) for side in ['A', 'Z'])
    assert sum(e['fairness_turn'] for e in selected) == 4


def test_alias_rank_seven_visible_under_same_budget():
    # Mechanism fixture: alias is shared rank7, six competing IDs per root.
    # No relevance label or actual alias content is known before paying.
    rankings = {'A': ['a' + str(i) for i in range(6)] + ['alias'],
                'Z': ['z' + str(i) for i in range(6)] + ['alias']}
    bodies = {'alias': ' | ["A","alias","X"]'}
    new = execute(rankings, K=8, bodies=bodies)
    old = Access(rankings, bodies)
    SpindleSearch(bridge_priority=0).run(TASK, old, 0, 8)
    assert new.opened.index('alias') == 0
    assert 'alias' not in old.opened


def test_dead_branches_and_repeated_hits_do_not_block_other_body():
    rankings = {'A': ['root', 'next'], 'Z': ['root'], 'X': ['root']}
    a = execute(rankings, bodies={'root': ' | ["A","link","X"]'})
    assert a.opened == ['root', 'next']
    assert len(a.queries) < 10


def test_no_hidden_or_evaluator_input_is_referenced():
    code = inspect.getsource(SpindleRankAwareSearch)
    for forbidden in ['task.variant', 'task.stratum', 'task.split', 'reference[',
                      'SR_route', 'TRUTH', 'verify_submission', 'sqlite', 'retrieval_score']:
        assert forbidden not in code
    class PublicOnly:
        task_id = 'narrow'
        query_text = 'A reaches Z'
        def __getattr__(self, name):
            raise AssertionError('HIDDEN_INPUT:' + name)
    a = Access({'A': ['a'], 'Z': ['z']})
    SpindleRankAwareSearch().run(PublicOnly(), a, 0, 1)
    assert len(a.opened) == 1


@pytest.mark.parametrize('adaptive', [False, True])
@pytest.mark.parametrize('K', [0, 1, 4, 8, 16, 32, 64])
def test_unique_budget_and_query_guard(K, adaptive):
    a = execute({'A': ['a' + str(i) for i in range(100)], 'Z': ['z']},
                K=K, max_queries=2, adaptive_hub=adaptive)
    assert len(a.opened) <= K
    assert len(a.queries) <= 2


def test_ranking_tie_deterministic_and_raw_scores_unused():
    a = execute({'A': ['b', 'a'], 'Z': []}, K=2)
    b = execute({'A': ['b', 'a'], 'Z': []}, K=2)
    assert a.opened == b.opened == ['b', 'a']


def test_invalid_rank_configuration():
    with pytest.raises(ValueError):
        SpindleRankAwareSearch(rrf_constant=0)


def test_adaptive_penalty_requires_observed_hub_and_repeated_low_yield():
    import json
    decode = lambda text: [json.loads(line.rsplit(' | ', 1)[1]) for line in text.splitlines()]
    shared = '\n'.join(' | ["A","link","' + x + '"]' for x in ['X', 'Y', 'W'])
    a = execute({'A': ['m' + str(i) for i in range(6)], 'Z': []}, K=6,
                bodies={'m' + str(i): shared for i in range(6)}, adaptive_hub=True,
                fact_decoder=decode)
    selected = [e for e in a.events if e['kind'] == 'candidate_selected']
    assert selected[0]['branch_weights']['A'] == 1.0
    assert selected[1]['branch_weights']['A'] == 1.0
    assert selected[3]['branch_weights']['A'] == .5
    original = execute({'A': ['m' + str(i) for i in range(6)], 'Z': []}, K=6,
                       bodies={'m' + str(i): shared for i in range(6)}, fact_decoder=decode)
    assert all(e['branch_weights']['A'] == 1.0 for e in original.events
               if e['kind'] == 'candidate_selected')


@pytest.mark.parametrize('adaptive', [False, True])
def test_actual_platform_gate_and_multifact_bridge(tmp_path, adaptive):
    import sqlite3
    from evidence_platform.protocol_r3.access import ExposureGate, encode
    from evidence_platform.protocol_r3.core import Fact
    from evidence_platform.protocol_r3.baselines import Port, PublicInput
    from evidence_platform.protocol_r3.legacy_bridge import MultiFactBridge
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)')
    db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)')
    for mid, facts in [('m1', [Fact('A', 'link', 'X'), Fact('A', 'alias', 'AA')]),
                       ('m2', [Fact('X', 'link', 'Z')])]:
        text = encode(facts)
        db.execute('INSERT INTO bodies VALUES(?,?)', (mid, text))
        db.execute('INSERT INTO docs VALUES(?,?)', (mid, text))
    gate = ExposureGate(db, 2, tmp_path / 'events.jsonl')
    port = Port(gate)
    bridge = MultiFactBridge('spindle')
    bridge.native = SpindleRankAwareSearch(fact_decoder=bridge.decode, adaptive_hub=adaptive)
    result = bridge.run(PublicInput('gate-task', 'A reaches Z', ('A', 'Z')), port, 2)
    gate.seal(result['candidates'])
    assert len(gate.opened) == 2
    assert gate.candidates == gate.opened == set(port.opened)
    assert sum(e['kind'] == 'exposure' for e in gate.events) == 2
    assert len(gate.facts) == 3
    assert gate.verify_log()
    assert gate.phase == 'assembly'
    assert gate.calls == port.calls <= 200

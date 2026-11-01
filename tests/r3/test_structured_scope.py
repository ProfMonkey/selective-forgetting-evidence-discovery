from dataclasses import asdict, replace
import copy
import json
from pathlib import Path
import sqlite3

import pytest
from evidence_platform.protocol_r3.core import Fact, digest
from evidence_platform.protocol_r3.structured_scope import validate_task, rules_for, execute_in_scope

ROOT = Path(__file__).resolve().parents[2]


def fixture():
    catalog = json.loads((ROOT / 'configs/structured-finite-v1/CATALOG.json').read_text())
    goal = Fact('甲', 'link', '乙', start=0, end=1)
    records = {'m': [goal]}
    texts = {'m': json.dumps(asdict(goal), ensure_ascii=False) + '\n'}
    interpretations = {'version': 'public-interpretations-1', 'parser_version': 'authored-structured-1',
                       'adjudication_reason': 'Declared canonical target before search',
                       'alternatives': [{'id': 'one', 'goals': [asdict(goal)]}]}
    annotation = {'version': 'structured-annotation-1', 'completeness': 'DECLARED_SCHEMA_ONLY', 'origin': 'AUTHORED_STRUCTURED_INPUT'}
    return catalog, dict(goals=[goal], records=records, source_texts=texts,
                         interpretations=interpretations, annotation=annotation)


def bind(catalog, args):
    return digest({'catalog_hash': digest(catalog), 'goals': [asdict(g) for g in args['goals']],
                   **{k: v for k, v in args.items() if k in ('source_texts', 'interpretations', 'annotation')},
                   'records': {m: [asdict(f) for f in fs] for m, fs in args['records'].items()}})


def validate(catalog, args):
    return validate_task(catalog, trusted_catalog_hash=digest(catalog), expected_task_hash=bind(catalog, args), **args)


def test_exact_unicode_source_spans_and_no_formal_upgrade():
    c, args = fixture()
    result = validate(c, args)
    span = result['spans'][0]
    assert args['source_texts']['m'][span['start']:span['end']] == args['source_texts']['m']
    assert result['status'] == 'ADMITTED_STRUCTURED_DOMAIN'
    assert not result['formal_experiment_authorized'] and not result['natural_language_complete']


@pytest.mark.parametrize('change', [dict(time_kind='timeless'), dict(start=None), dict(end=None),
                                   dict(relation='works_at'), dict(polarity=True), dict(subject=42)])
def test_r07_r09_outside_domain_rejected(change):
    c, args = fixture()
    args['goals'] = [replace(args['goals'][0], **change)]
    with pytest.raises(ValueError):
        validate(c, args)


def test_catalog_and_task_pin_cannot_be_replaced():
    c, args = fixture()
    with pytest.raises(ValueError, match='CATALOG_PIN'):
        validate_task(c, trusted_catalog_hash='forged', expected_task_hash=bind(c, args), **args)
    with pytest.raises(ValueError, match='TASK_PIN'):
        validate_task(c, trusted_catalog_hash=digest(c), expected_task_hash='forged', **args)
    c['unbounded_relations'] = ['link']
    with pytest.raises(ValueError, match='FINITE_TIME'):
        rules_for(c)


def test_r13_missing_or_ambiguous_annotation_cannot_select_best_outcome():
    c, args = fixture()
    args['interpretations']['alternatives'].append({'id': 'two', 'goals': [asdict(replace(args['goals'][0], object='丙'))]})
    assert validate(c, args)['status'] == 'BLOCKED_AMBIGUOUS'
    args['interpretations'] = {'version': 'public-interpretations-1', 'parser_version': 'p',
                              'adjudication_reason': 'unknown', 'status': 'UNKNOWN', 'alternatives': []}
    assert validate(c, args)['status'] == 'BLOCKED_UNKNOWN'
    args['interpretations'] = None
    with pytest.raises(ValueError, match='EXPLICIT_INTERPRETATION'):
        validate(c, args)


def test_r16_no_silent_default_fields_or_unbound_source_facts():
    c, args = fixture()
    args['source_texts']['m'] = '{"subject":"甲","relation":"link","object":"乙"}\n'
    with pytest.raises(ValueError, match='STRUCTURED_DECODER'):
        validate(c, args)
    c, args = fixture()
    args['source_texts']['m'] = json.dumps(asdict(replace(args['goals'][0], object='丙')))
    with pytest.raises(ValueError, match='SOURCE_FACT_BINDING'):
        validate(c, args)


@pytest.mark.parametrize('noise_count', [0, 32])
def test_admission_then_real_budgeted_pipeline_and_proof(tmp_path, noise_count):
    from evidence_platform.protocol_r3.baselines import PublicInput
    from evidence_platform.protocol_r3.oracle import minimal_routes
    from evidence_platform.protocol_r3.durable_delivery import commit_delivery
    c, args = fixture()
    for i in range(noise_count):
        fact = Fact('noise-a-' + str(i), 'link', 'noise-b-' + str(i), start=0, end=1)
        args['records']['noise-' + str(i)] = [fact]
        args['source_texts']['noise-' + str(i)] = json.dumps(asdict(fact)) + '\n'
    db = sqlite3.connect(':memory:')
    try:
        db.execute('CREATE TABLE bodies(mid TEXT,text TEXT)')
        db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)')
        for mid, text in args['source_texts'].items():
            db.execute('INSERT INTO bodies VALUES(?,?)', (mid, text))
            db.execute('INSERT INTO docs VALUES(?,?)', (mid, text))
        class Method:
            def run(self, task, port, K, seed):
                port.search('link')
                port.open('m')
                return {'candidates': ['m'], 'stop': 'done'}
        rules = rules_for(c)
        positive = {'complete': True, 'ids': {'m'}, 'routes': minimal_routes(args['goals'], args['goals'], rules)}
        ref = {'split': 'development', 'records': args['records'], 'groups': {m: m for m in args['records']},
               'positive': positive, 'negative': {'complete': True, 'ids': set(), 'routes': []}}
        identity = dict(run_id='scoped-unit', task_id='q', method='fixture', config_hash='cfg',
                        data_hash=digest(args['source_texts']), protocol_hash=digest(c))
        log = tmp_path / 'report.jsonl'
        reg = {'version': 'public-refutations-1', 'target_hash': digest([asdict(g) for g in args['goals']]),
               'rule_fingerprint': rules.fingerprint,
               'claims': [{'id': 'negative-point', 'scope': 'point',
                           'goals': [asdict(replace(args['goals'][0], polarity=-1))]}]}
        result = execute_in_scope(db, PublicInput('q', '甲 reaches 乙', ('甲', '乙')), args['goals'], Method(), 1, 0,
                                  identity, ref, str(log), catalog=c, trusted_catalog_hash=digest(c),
                                  annotation=args['annotation'], task_hash=bind(c, args), interpretations=args['interpretations'],
                                  registry_path=tmp_path / 'registry.json', public_refutations=reg, trusted_refutation_hash=digest(reg))
        assert result['metrics']['positive']['SR_route_proof'] == 1
        assert result['opened'] == 1 and not result['formal_admission']
        assert commit_delivery(log, tmp_path / 'report.json', result)['status'] == 'VERIFIED_TERMINAL'
        import sys
        sys.path.insert(0, str(ROOT / 'scripts'))
        from current_matrix import replay
        assert replay(tmp_path / 'report.json', db, ref, tmp_path / 'registry.json')['metrics_recomputed']
    finally:
        db.close()


def test_r09_explicit_time_authorizations_survive_report_and_replay(tmp_path):
    from evidence_platform.protocol_r3.core import Rules
    from evidence_platform.protocol_r3.pipeline import execute
    from evidence_platform.protocol_r3.baselines import PublicInput
    from evidence_platform.protocol_r3.durable_delivery import commit_delivery
    from test_followup_rules import gate_for
    from current_matrix import replay
    goal = Fact('A', 'link', 'B', start=0, end=1)
    premise = replace(goal, time_kind='timeless')
    rules = Rules(version='r09-explicit-roundtrip-test', timeless_relations=frozenset({'link'}))
    gate = gate_for({'m': [premise]})
    class Method:
        def run(self, task, port, K, seed):
            port.search('A'); port.open('m')
            return {'candidates': ['m'], 'stop': 'done'}
    ref = {'split': 'development', 'records': {'m': [premise]}, 'groups': {'m': 'm'},
           'positive': {'complete': True, 'ids': {'m'}, 'routes': [frozenset({premise.key})]},
           'negative': {'complete': True, 'ids': set(), 'routes': []}}
    identity = dict(run_id='r09-roundtrip', task_id='q', method='fixture', config_hash='c', data_hash='d', protocol_hash='p')
    try:
        result = execute(gate.db, PublicInput('q', 'A reaches B', ('A', 'B')), [goal], rules, Method(), 1, 0,
                         identity, ref, str(tmp_path / 'report.jsonl'), registry_path=tmp_path / 'registry.json')
        assert result['rules']['timeless_relations'] == ['link']
        assert result['rules']['unbounded_relations'] == []
        commit_delivery(tmp_path / 'report.jsonl', tmp_path / 'report.json', result)
        assert replay(tmp_path / 'report.json', gate.db, ref, tmp_path / 'registry.json')['proofs'] == 1
    finally:
        gate.db.close()

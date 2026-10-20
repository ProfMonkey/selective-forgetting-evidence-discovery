"""End-to-end checks for event reconstruction and independent replay."""
import json
import pytest
from evidence_platform.config import ExperimentConfig, freeze
from evidence_platform.generator import generate
from evidence_platform.index import build_index
from evidence_platform.execution import run_experiment
from evidence_platform.replay import replay_verification
from evidence_platform.audit import audit_run
from evidence_platform.contracts.constants import ProtocolError
from evidence_platform.util import atomic_json, file_hash, read_json


@pytest.fixture
def run_files(tmp_path):
    root = tmp_path / 'datasets' / '1000'
    generate(root, 1000)
    build_index(root)
    frozen = tmp_path / 'frozen.json'
    freeze(ExperimentConfig('consistency', [1000], [1], [1]), frozen)
    out = run_experiment(frozen, root.parent, tmp_path / 'runs')
    return out, root.parent


def rewrite_rows(out, rows):
    path = out / 'tasks.jsonl'
    path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                    encoding='utf-8')
    manifest = read_json(out / 'run_manifest.json')
    manifest['environment']['tasks_sha256'] = file_hash(path)
    atomic_json(out / 'run_manifest.json', manifest)


@pytest.mark.parametrize('metric', [
    'evidence_recall_at_k', 'submitted_candidate_recall',
    'submitted_candidate_precision', 'complete_support_set_recall',
])
def test_replay_rejects_metric_tampering(run_files, metric):
    out, datasets = run_files
    rows = [json.loads(s) for s in (out / 'tasks.jsonl').read_text(encoding='utf-8').splitlines()]
    old = rows[0][metric]
    rows[0][metric] = 0.25 if old != 0.25 else 0.75
    rewrite_rows(out, rows)
    with pytest.raises(ProtocolError, match='REPLAY_METRIC_MISMATCH:' + metric):
        replay_verification(out, datasets)


def test_events_reconstruct_retrieval_pool(run_files):
    out, _ = run_files
    assert audit_run(out) > 0
    rows = [json.loads(s) for s in (out / 'tasks.jsonl').read_text(encoding='utf-8').splitlines()]
    rows[0]['retrieved_memory_ids'].append('not-returned-by-any-search')
    rewrite_rows(out, rows)
    with pytest.raises(ProtocolError, match='RETRIEVED_RECONCILIATION'):
        audit_run(out)


def test_unicode_roundtrip_and_body_tampering(run_files):
    out, datasets = run_files
    assert replay_verification(out, datasets)['all_matched']
    rows = [json.loads(s) for s in (out / 'tasks.jsonl').read_text(encoding='utf-8').splitlines()]
    evidence = next(r['candidate_evidence'] for r in rows if r['candidate_evidence'])
    evidence[0]['text'] += ' 篡改正文：中文验证'
    rewrite_rows(out, rows)
    with pytest.raises(ProtocolError, match='REPLAY_EVIDENCE_BINDING'):
        replay_verification(out, datasets)

def test_metric_empty_denominators_and_deduplicated_supports():
    from evidence_platform.contracts.schemas import HiddenTaskTruth, EvidenceEdge
    from evidence_platform.contracts.metric_definitions import (
        evidence_recall, submitted_candidate_recall,
        submitted_candidate_precision, complete_support_set_recall,
    )
    empty = HiddenTaskTruth('empty', [], [], [], [EvidenceEdge('', 'a', 'link', 'b')], False, {})
    assert evidence_recall([], empty, 'completed') is None
    assert submitted_candidate_recall([], empty, 'crash') is None
    assert submitted_candidate_precision([], empty, 'timeout') is None
    assert complete_support_set_recall([], empty, 'completed') is None
    assert submitted_candidate_precision(['noise'], empty, 'completed') == 0.0
    truth = HiddenTaskTruth('sets', [['a','b'], ['b','a'], ['c']], ['a','b','c'],
                            [], [EvidenceEdge('', 'a', 'link', 'b')], True, {})
    assert complete_support_set_recall(['a','b'], truth, 'completed') == 0.5

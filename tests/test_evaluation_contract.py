from evidence_platform.contracts.metric_definitions import (
    evidence_recall, submitted_candidate_recall, submitted_candidate_precision,
    complete_support_set_recall
)
from evidence_platform.contracts.schemas import EvidenceEdge, HiddenTaskTruth

def _metric_truth():
    return HiddenTaskTruth(
        'metric-task', [['a','b'], ['c','d','e']], ['a','b','c','d','e'], [],
        [EvidenceEdge('goal','subject','link','object')], True, {}
    )

def test_stage_one_metrics_distinguish_opened_and_submitted():
    truth = _metric_truth()
    opened = ['a','b','c','d']
    submitted = ['a','b']
    assert evidence_recall(opened, truth, 'completed') == .8
    assert submitted_candidate_recall(submitted, truth, 'completed') == .4
    assert submitted_candidate_precision(submitted, truth, 'completed') == 1.0
    assert complete_support_set_recall(submitted, truth, 'completed') == .5

def test_stage_one_metrics_zero_or_none_rules():
    truth = _metric_truth()
    assert submitted_candidate_precision([], truth, 'completed') is None
    assert submitted_candidate_recall(['a'], truth, 'crash') == 0.0
    assert submitted_candidate_precision(['a'], truth, 'timeout') == 0.0
    assert complete_support_set_recall(['a','b'], truth, 'illegal_access') == 0.0

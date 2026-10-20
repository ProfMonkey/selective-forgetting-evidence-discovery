"""Stage-one metrics for known labelled evidence.

The frozen v0.2.4 O-based metric remains available as evidence_recall.
New metrics distinguish evidence that was opened from evidence that was
actually submitted to independent verification.
"""
from .constants import Status

_FAILED = {Status.CRASH, Status.ILLEGAL, Status.TIMEOUT}

def _gold(truth):
    return set(truth.gold_memory_ids)

def _failed(status):
    return status in _FAILED

def opened_evidence_recall(opened_memory_ids, truth, status):
    gold = _gold(truth)
    if not gold:
        return None
    if _failed(status):
        return 0.0
    return len(set(opened_memory_ids) & gold) / len(gold)

# Backwards-compatible name used by archived v0.2.4 callers.
evidence_recall = opened_evidence_recall

def submitted_candidate_recall(candidate_memory_ids, truth, status):
    gold = _gold(truth)
    if not gold:
        return None
    if _failed(status):
        return 0.0
    return len(set(candidate_memory_ids) & gold) / len(gold)

def submitted_candidate_precision(candidate_memory_ids, truth, status):
    candidates = set(candidate_memory_ids)
    if not candidates:
        return None
    if _failed(status):
        return 0.0
    return len(candidates & _gold(truth)) / len(candidates)

def complete_support_set_recall(candidate_memory_ids, truth, status):
    """Fraction of distinct known complete support sets included in C."""
    supports = {tuple(sorted(set(support))) for support in truth.supports}
    if not supports:
        return None
    if _failed(status):
        return 0.0
    candidates = set(candidate_memory_ids)
    return sum(set(support) <= candidates for support in supports) / len(supports)

def scored_verification(verification,status):
    if _failed(status):
        from .schemas import VerificationResult
        return VerificationResult(False,False,'zero_on_'+str(status))
    return verification

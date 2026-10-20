"""O-based recall; C-based coverage and verification; fixed zero-on-failure."""
from .constants import Status

def evidence_recall(opened,truth,status):
    gold=set(truth.gold_memory_ids)
    if not gold:return None
    if status in (Status.CRASH,Status.ILLEGAL,Status.TIMEOUT):return 0.0
    return len(set(opened)&gold)/len(gold)

def scored_verification(verification,status):
    if status in (Status.CRASH,Status.ILLEGAL,Status.TIMEOUT):
        from .schemas import VerificationResult
        return VerificationResult(False,False,'zero_on_'+str(status))
    return verification

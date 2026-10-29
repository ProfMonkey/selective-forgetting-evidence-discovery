"""Strict structured-content proof receipts for candidate development runners."""
import json
from .core import Fact,digest
from .evaluation import verify_proof

def bind_receipts(proof,gate,*,summary_registry=None):
    receipts={}
    for fact in proof.premises:
        mid=proof.source_for_fact[fact.key];found=None
        for ev in gate.contents.get(mid,[]):
            if ev['kind']=='offline_summary_exposure' and summary_registry is not None and mid in ev.get('origins',{}).get(fact.key,[]):
                found=summary_registry.receipt(fact,mid,ev);break
            if ev['kind']!='exposure':continue
            offset=0
            for line in ev['content'].splitlines(keepends=True):
                try:match=Fact(**json.loads(line)).key==fact.key
                except (ValueError,TypeError,json.JSONDecodeError):match=False
                if match:found={'event_id':ev['seq'],'event_hash':ev['hash'],'source':mid,
                    'start':ev['start']+offset,'end':ev['start']+offset+len(line),
                    'content_hash':digest(line),'component':ev['component'],'phase':ev['phase']};break
                offset+=len(line)
            if found:break
        if found is None:raise ValueError('MISSING_PREMISE_EXPOSURE_RECEIPT')
        receipts[fact.key]=found
    return {'proof_hash':digest(proof.wire()),'premises':receipts}

def verify_submission(proof,receipts,gate,goals,rules,record_truth=None,*,summary_registry=None):
    if not gate.verify_log():raise ValueError('UNTRUSTED_ACCESS_LOG')
    if proof.goals!=tuple(goals):raise ValueError('WRONG_SUBMISSION_TARGET')
    # Bound malicious/cyclic trees before recursive old development verifier.
    def bounded(node,ancestors=(),depth=0):
        if id(node) in ancestors or depth>128:raise ValueError('NONFINITE_PROOF')
        for c in node.children:bounded(c,ancestors+(id(node),),depth+1)
    for root in proof.roots:bounded(root)
    if receipts!=bind_receipts(proof,gate,summary_registry=summary_registry):raise ValueError('RECEIPT_MISMATCH')
    return verify_proof(proof,gate,rules,record_truth)

"""016-r3 §5.7: record contact versus actually visible reference facts.

Per-polarity inputs are provided by the independent evaluator after submission.
No gold is supplied to acquisition methods. Historical evaluation.py is intact.
"""
from .evaluation import verify_proof,ratio
from .core import digest

VERSION='source-coverage-0.2'

def source_metrics(gate,proofs,goals,rules,reference_ids,reference_facts,groups,
                   *,record_truth=None,truth_complete=True,logs_trusted=True,
                   attribution_certificate=None,trusted_attribution_hash=None,goal_alternatives=None):
    reference_ids=set(reference_ids);reference_facts=set(reference_facts)
    names=[f'SC_{kind}_{stage}' for kind in ('id','visible') for stage in ('open','pool','proof')]
    out={name:None for name in names}
    out.update(version=VERSION,reference_scope='COMPLETE' if truth_complete else 'ANNOTATED_ONLY',
               proof_verdicts=[],formal_complete_reference=truth_complete)
    if not logs_trusted or not gate.verify_log():return {**out,'status':'NA_UNVERIFIABLE_LOG'}
    def group_set(mid):
        value=groups.get(mid)
        if isinstance(value,str):value={value}
        if not isinstance(value,(list,tuple,set,frozenset)) or not value or not all(isinstance(x,str) and x for x in value):
            raise ValueError('MISSING_OR_INVALID_SOURCE_GROUP')
        return set(value)
    try:
        U=set().union(*(group_set(mid) for mid in reference_ids)) if reference_ids else set()
    except ValueError:return {**out,'status':'NA_SOURCE_GROUPS'}
    if not U:return {**out,'status':'NA_EMPTY_REFERENCE'}
    def score(ids):
        return ratio(len(set().union(*(group_set(mid) for mid in set(ids)&reference_ids)) if set(ids)&reference_ids else set()),len(U))
    visible={mid for key in reference_facts for mid in gate.sources.get(key,set())}&reference_ids
    record_used=set();fact_pairs=set()
    # Multi-origin records need independently pinned fact-level attribution.
    cert=attribution_certificate
    cert_valid=isinstance(cert,dict) and cert.get('version')=='fact-source-attribution-1' and trusted_attribution_hash is not None and digest(cert)==trusted_attribution_hash
    attribution_missing=False
    def visible_score(pairs):
        nonlocal attribution_missing
        found=set()
        for key,mid in pairs:
            if key not in reference_facts or mid not in reference_ids:continue
            record_groups=group_set(mid)
            if cert_valid:
                assigned=cert.get('assignments',{}).get(mid,{}).get(key)
                if not isinstance(assigned,list) or not assigned or not set(assigned)<=record_groups:
                    attribution_missing=True;continue
                found.update(assigned)
            elif len(record_groups)==1:found.update(record_groups)
            else:attribution_missing=True
        return ratio(len(found&U),len(U))
    visible_pairs={(key,mid) for key in reference_facts for mid in gate.sources.get(key,set())}

    submitted=[p for event in gate.events if event['kind']=='proof_submission' for p in event['proofs']]
    for proof in proofs:
        if proof.wire() not in submitted:
            out['proof_verdicts'].append({'supported':False,'reason':'NOT_ACTUALLY_SUBMITTED'});continue
        allowed=[tuple(t) for t in goal_alternatives] if goal_alternatives is not None else [tuple(goals)]
        if proof.goals not in allowed:
            out['proof_verdicts'].append({'supported':False,'reason':'WRONG_TARGET'});continue
        v=verify_proof(proof,gate,rules,record_truth)
        if goal_alternatives is not None and v.supported:
            from dataclasses import replace
            from .oracle import entails
            fact_min=all(not any(entails([f for f in proof.premises if f.key!=drop.key],t,rules) for t in goal_alternatives) for drop in proof.premises)
            mids=set(proof.source_for_fact.values())
            record_min=all(not any(entails([f for m in mids-{drop} for f in record_truth[m]],t,rules) for t in goal_alternatives) for drop in mids) if record_truth is not None else None
            v=replace(v,minimal_fact=v.minimal_fact and fact_min,minimal_record=record_min)
        out['proof_verdicts'].append(v.__dict__)
        if not v.supported:continue
        # ID minimality and fact minimality are separate: neither implies the other.
        if v.minimal_record is True:record_used.update(proof.source_for_fact.values())
        if v.minimal_fact:
            fact_pairs.update((key,mid) for key,mid in proof.source_for_fact.items() if key in reference_facts)
    out.update(SC_id_open=score(gate.opened),SC_id_pool=score(gate.candidates),
               SC_id_proof=score(record_used) if record_truth is not None else None,
               SC_visible_open=visible_score({(k,m) for k,m in visible_pairs if m in gate.opened}),SC_visible_pool=visible_score({(k,m) for k,m in visible_pairs if m in gate.candidates}),
               SC_visible_proof=visible_score(fact_pairs),status='COMPLETE_REFERENCE' if truth_complete else 'ANNOTATED_REFERENCE_ONLY')
    if cert is not None and not cert_valid:attribution_missing=True
    if attribution_missing:
        for name in ('SC_visible_open','SC_visible_pool','SC_visible_proof'):out[name]=None
        out['status']='NA_FACT_SOURCE_ATTRIBUTION'
    out['attribution_certificate_hash']=trusted_attribution_hash if cert_valid else None
    if any(e['kind']=='UNJUDGED_CONTENT' for e in gate.events):
        out['SC_visible_open']=out['SC_visible_pool']=None
        out['status']='PARTIAL_NA_UNJUDGED_CONTENT'
    return out

def negative_output_bounds(rows):
    """AP06: planned known negatives, never infer no false claim from a crash."""
    if len({r['task_id'] for r in rows})!=len(rows):raise ValueError('DUPLICATE_PLANNED_TASK')
    eligible=[]
    for row in rows:
        if not row.get('truth_complete') or row.get('reference_state') not in ('REFUTE_ONLY','NEITHER'):continue
        if row.get('positive_claim_observed') is True:kind='false_positive'
        elif row.get('output_complete_trusted') is True and row.get('positive_claim_observed') is False:kind='known_no_claim'
        else:kind='unknown_output'
        eligible.append({'task_id':row['task_id'],'kind':kind})
    if len({r['task_id'] for r in eligible})!=len(eligible):raise ValueError('DUPLICATE_NEGATIVE_TASK')
    n=len(eligible);f=sum(r['kind']=='false_positive' for r in eligible);u=sum(r['kind']=='unknown_output' for r in eligible)
    return {'n':n,'f':f,'u':u,'interval':None if not n else [f/n,(f+u)/n],
            'unknown_fraction':ratio(u,n),'interpretation':'identification_bound_not_confidence_interval','tasks':eligible}

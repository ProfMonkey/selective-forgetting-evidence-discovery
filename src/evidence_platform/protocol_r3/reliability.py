"""Versioned AP03-05 stage-aware scoring; keeps raw, adjusted and eligibility.

Inputs are trusted evaluator/monitor decisions, not the method's self-claims.
No new penalty coefficients. Unknown attribution is never silently set to zero.
"""
from dataclasses import dataclass
import math
from .core import digest

VERSION='stage-reliability-0.2'
FAILURES={'TECH_ERROR','TECH_ERROR_OOM','TIME_LIMIT','ACCESS_VIOLATION'}
CONTROLLED={'COMPLETED','BODY_BUDGET','BODY_LIMIT','MEMORY_LIMIT','QUERY_LIMIT','DEPTH_LIMIT','OFFSET_LIMIT','FRONTIER_EXHAUSTED','OBSERVED_FRONTIER_EXHAUSTED','RANK_WINDOW_EXHAUSTED'}

def audit_stage_logs(events,sealed_checkpoint,terminal_checkpoint):
    """Check hashes against checkpoints retained by the trusted runner.

    Checkpoints contain count/hash and are not reconstructed from a possibly
    truncated delivered log. This verifies log integrity, not content semantics
    or hostile-worker isolation.
    """
    def prefix_valid(count):
        if type(count) is not int or count<1 or count>len(events):return False
        previous='GENESIS'
        for i,event in enumerate(events[:count],1):
            if not isinstance(event,dict):return False
            body={k:v for k,v in event.items() if k!='hash'}
            if event.get('seq')!=i or event.get('previous')!=previous or digest(body)!=event.get('hash'):return False
            previous=event['hash']
        return True
    def checkpoint_valid(cp,terminal=False):
        if not isinstance(cp,dict):return False
        n=cp.get('count')
        if not prefix_valid(n) or events[n-1]['hash']!=cp.get('hash'):return False
        return len(events)==n if terminal else events[n-1].get('kind')=='phase1_sealed'
    acquisition=checkpoint_valid(sealed_checkpoint)
    whole=checkpoint_valid(terminal_checkpoint,True)
    return {'acquisition_log_trusted':acquisition,'assembly_log_trusted':acquisition and whole,
            'terminal_checkpoint_verified':whole,'checkpoint_origin':'must be independently retained by trusted runner'}

@dataclass(frozen=True)
class Phase:
    stop: str='COMPLETED'
    log_trusted: bool=True
    attribution: str='method'

def score_run(search_raw,proof_raw,*,phase1=Phase(),phase2=Phase(),truth_applicable=True,
              phase1_seal_independently_trusted=False,violation_proven=False,
              pollution_scope_known=True,polluted_phases=(),independently_clean_phases=()):
    for value in (search_raw,proof_raw):
        if value is not None and (not isinstance(value,(float,int)) or not math.isfinite(value) or not 0<=value<=1):raise ValueError('RAW_SCORE_RANGE')
    for phase in (phase1,phase2):
        if phase.attribution not in ('method','infrastructure','unknown'):raise ValueError('ATTRIBUTION')
        if phase.stop not in FAILURES|CONTROLLED:raise ValueError('UNKNOWN_STOP_CODE')
    polluted=set(polluted_phases);clean=set(independently_clean_phases)
    if phase1.stop=='ACCESS_VIOLATION':violation_proven=True;polluted.add('search')
    if phase2.stop=='ACCESS_VIOLATION':violation_proven=True;polluted.add('proof')
    if not phase1_seal_independently_trusted and phase1.log_trusted and phase1.stop not in FAILURES:
        raise ValueError('UNSEALED_ACQUISITION_REQUIRES_EXPLICIT_TRUST_ASSESSMENT')
    if not polluted<= {'search','proof'} or not clean<= {'search','proof'}:raise ValueError('PHASE_NAME')
    if polluted and not violation_proven:raise ValueError('POLLUTION_REQUIRES_PROVEN_VIOLATION')
    if violation_proven and not pollution_scope_known:
        polluted|={'search','proof'}-clean
    if violation_proven and pollution_scope_known and not polluted:raise ValueError('PROVEN_VIOLATION_REQUIRES_SCOPE')
    if 'search' in polluted:polluted.add('proof')
    if polluted&clean:raise ValueError('CONTRADICTORY_CLEAN_POLLUTION_EVIDENCE')
    raw={'search':search_raw,'proof':proof_raw};flags={};adjusted={};invalid=[]
    # Proof depends on acquisition. A separately sealed acquisition can survive phase2 failure.
    integrity={'search':phase1.log_trusted,'proof':phase1.log_trusted and phase2.log_trusted}
    for stage,phase in [('search',phase1),('proof',phase2)]:
        if not truth_applicable:
            raw[stage]=None;adjusted[stage]=None;flags[stage]='NA_TRUTH';continue
        if not integrity[stage] or stage in polluted:raw[stage]=None
        if stage in polluted:
            adjusted[stage]=0.;flags[stage]='INVALID_ACCESS_VIOLATION';invalid.append(stage);continue
        if not integrity[stage]:
            # For proof, attribute the first damaged upstream dependency.
            owner=phase1.attribution if not phase1.log_trusted else phase.attribution
            if owner=='method':adjusted[stage]=0.;flags[stage]='INVALID_LOG_DELIVERY'
            elif owner=='infrastructure':adjusted[stage]=None;flags[stage]='SCHEDULER_INVALID'
            else:adjusted[stage]=None;flags[stage]='NA_PENDING_ATTRIBUTION'
            invalid.append(stage);continue
        if stage=='proof' and (phase1.stop in FAILURES or not phase1_seal_independently_trusted):
            adjusted[stage]=0. if phase1.attribution=='method' else None
            flags[stage]='SCHEDULER_INVALID' if phase1.attribution=='infrastructure' else 'NA_PENDING_ATTRIBUTION' if phase1.attribution=='unknown' else 'INVALID_UPSTREAM_DELIVERY'
            invalid.append(stage);continue
        if phase.stop in FAILURES:
            if phase.attribution=='infrastructure':adjusted[stage]=None;flags[stage]='SCHEDULER_INVALID'
            elif phase.attribution=='unknown':adjusted[stage]=None;flags[stage]='NA_PENDING_ATTRIBUTION'
            else:adjusted[stage]=0.;flags[stage]='INVALID_PHASE_FAILURE'
            invalid.append(stage)
        else:
            adjusted[stage]=raw[stage];flags[stage]='VALID' if raw[stage] is not None else 'NA_UNOBSERVED'
    # Invalid seal cannot be used to rescue search if a later proven breach has unknown reach.
    if violation_proven and not pollution_scope_known and 'search' in clean and not phase1_seal_independently_trusted:
        raise ValueError('CLEAN_SEARCH_REQUIRES_INDEPENDENT_SEAL')
    return {'version':VERSION,'raw':raw,'adjusted':adjusted,'status':flags,'invalid_phases':invalid,
            'pollution_scope_known':pollution_scope_known,'polluted_phases':sorted(polluted),
            'in_planned_denominator':truth_applicable,
            'adjusted_values_available':truth_applicable and all(v is not None for v in adjusted.values()),
            'warning':'eligibility here is score availability, not formal experiment authorization'}

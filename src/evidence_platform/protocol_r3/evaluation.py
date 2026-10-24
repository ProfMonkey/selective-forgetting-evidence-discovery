from dataclasses import dataclass
from .core import consequences,unary,lower,upper
from . import oracle

@dataclass(frozen=True)
class Verdict:
    supported: bool
    minimal_fact: bool
    minimal_record: bool | None
    reason: str


def verify_proof(proof,gate,rules,record_truth=None):
    if proof.rule_fingerprint!=rules.fingerprint:return Verdict(False,False,None,'RULE_VERSION')
    facts={f.key:f for f in proof.premises}
    if len(facts)!=len(proof.premises) or set(facts)!=set(proof.source_for_fact):return Verdict(False,False,None,'PREMISE_SCHEMA')
    for key,mid in proof.source_for_fact.items():
        if mid not in gate.candidates or mid not in gate.sources.get(key,set()) or key not in gate.facts:
            return Verdict(False,False,None,'UNEXPOSED_PREMISE')
    def valid(step):
        if step.rule=='SOURCE':return not step.children and step.conclusion.key in facts
        if not step.children or not all(valid(c) for c in step.children):return False
        if len(step.children)==1:
            return (step.conclusion,step.rule) in list(unary(step.children[0].conclusion,rules))
        if step.rule=='R08':
            g=step.conclusion
            if g.time_kind!='interval' or g.relation not in rules.interval_coverage:return False
            windows=[]
            for child in step.children:
                f=child.conclusion
                if (f.subject,f.relation,f.object,f.polarity,f.context)!=(g.subject,g.relation,g.object,g.polarity,g.context):return False
                if f.time_kind=='unknown':return False
                windows.append((lower(g.start),upper(g.end)) if f.time_kind=='timeless' else (lower(f.start),upper(f.end)))
            end=lower(g.start)
            for lo,hi in sorted(windows):
                if lo<=end:end=max(end,hi)
            return end>=upper(g.end)
        if len(step.children)!=2:return False
        return (step.conclusion,step.rule) in list(consequences(step.children[0].conclusion,step.children[1].conclusion,rules))
    if not proof.goals or len(proof.roots)!=len(proof.goals) or not all(valid(s) and s.conclusion.covers(g) for s,g in zip(proof.roots,proof.goals)):
        return Verdict(False,False,None,'INVALID_DERIVATION')
    # A distinct scalar solver checks entailment and each deletion, not assembler provenance.
    if not oracle.entails(proof.premises,proof.goals,rules):return Verdict(False,False,None,'ORACLE_REJECTED')
    minimal=all(not oracle.entails([f for f in proof.premises if f.key!=key],proof.goals,rules) for key in facts)
    used=set().union(*(root.leaves() for root in proof.roots))
    minimal=minimal and used==set(facts)
    mids=set(proof.source_for_fact.values())
    record_min=None
    if record_truth is not None:
        record_min=all(not oracle.entails([f for mid in mids-{drop} for f in record_truth[mid]],proof.goals,rules) for drop in mids)
    return Verdict(True,minimal,record_min,'MINIMAL_VALID' if minimal else 'SUPPORTED_REDUNDANT')


def ratio(n,d):return n/d if d else None


def coverage(gate,proofs,goals,rules,reference_routes,*,truth_complete=True,record_truth=None):
    if not truth_complete:return {'scope':'INCOMPLETE_REFERENCE','ER_fact_open':None,'SR_route_open':None,'SR_route_proof':None}
    E=set().union(*reference_routes) if reference_routes else set()
    verdicts=[verify_proof(p,gate,rules,record_truth) for p in proofs]
    accepted={frozenset(f.key for f in p.premises) for p,v in zip(proofs,verdicts) if v.supported and v.minimal_fact}
    # Do not silently reject a valid new route as false: signal truth version defect.
    if accepted-set(reference_routes):raise ValueError('UNJUDGED_VALID_PENDING_REFERENCE_UPDATE')
    opened=set(gate.facts)
    pool={f.key for f in gate.candidate_facts()}
    proof_facts=set().union(*accepted) if accepted else set()
    # Potential route discovery requires legal premise semantics, not merely IDs.
    def found(keys):
        return sum(F<=keys and oracle.entails([gate.facts[k] for k in F],goals,rules) for F in reference_routes)
    metric={'scope':'COMPLETE_REFERENCE','ER_fact_open':ratio(len(opened&E),len(E)),
            'ER_fact_pool':ratio(len(pool&E),len(E)),'ER_fact_proof':ratio(len(proof_facts&E),len(E)),
            'SR_route_open':ratio(found(opened),len(reference_routes)),
            'SR_route_pool':ratio(found(pool),len(reference_routes)),
            'SR_route_proof':ratio(len(accepted&set(reference_routes)),len(reference_routes)),
            'proof_verdicts':[v.__dict__ for v in verdicts]}
    if any(e['kind']=='UNJUDGED_CONTENT' for e in gate.events):
        for k in ('ER_fact_open','ER_fact_pool','SR_route_open','SR_route_pool'):metric[k]=None
        metric['scope']='UNJUDGED_VISIBLE_CONTENT'
    if not gate.verify_log():
        for k in list(metric):
            if k.startswith(('ER_','SR_')):metric[k]=None
        metric['scope']='UNVERIFIABLE_LOG'
    return metric


def support_state(positive,negative,ambiguous=False):
    if ambiguous:return 'AMBIGUOUS'
    return {(False,False):'NEITHER',(True,False):'SUPPORT_ONLY',(False,True):'REFUTE_ONLY',(True,True):'CONFLICT'}[(bool(positive),bool(negative))]


def adjust(search_raw,proof_raw,*,phase1='COMPLETED',phase2='COMPLETED',truth_applicable=True,logs_trusted=True,sealed_trusted=True,attribution='method',pollution_known=True):
    failure={'TECH_ERROR','TECH_ERROR_OOM','TIME_LIMIT','ACCESS_VIOLATION'}
    if not truth_applicable:return {'search':None,'proof':None,'status':'NA_TRUTH'}
    if not logs_trusted:
        if attribution=='infrastructure':return {'search':None,'proof':None,'status':'SCHEDULER_INVALID'}
        if attribution=='unknown':return {'search':None,'proof':None,'status':'NA_PENDING_ATTRIBUTION'}
        return {'search':0.0,'proof':0.0,'status':'INVALID_LOG_DELIVERY'}
    if phase1 in failure:return {'search':0.0,'proof':0.0,'status':'PHASE1_FAILURE'}
    if phase2 in failure:
        return {'search':search_raw if sealed_trusted else 0.0,'proof':0.0,'status':'PHASE2_FAILURE' if sealed_trusted else 'UNSEALED_DEPENDENCY_FAILURE'}
    return {'search':search_raw,'proof':proof_raw,'status':'VALID'}


def fpr_bounds(n,f,u):
    if any(type(x) is not int or x<0 for x in (n,f,u)) or f+u>n:raise ValueError('FPR_COUNTS')
    return None if n==0 else (f/n,(f+u)/n)


def source_coverage(reference_ids,ids,groups):
    U={groups[mid] for mid in reference_ids}
    return ratio(len({groups[mid] for mid in set(ids)&set(reference_ids)}&U),len(U))

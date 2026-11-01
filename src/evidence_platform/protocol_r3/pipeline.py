"""Versioned end-to-end DEVELOPMENT runner; never authorizes formal experiments."""
import copy,json,time,os
from dataclasses import replace,asdict
from .core import assemble,digest
from .baselines import Port
from .access import ExposureGate,AccessViolation,BodyLimit
from .receipts import bind_receipts,verify_submission
from .evaluation import coverage,support_state
from .provenance_metrics import source_metrics
from .reliability import Phase,score_run
from .witness import RunnerWitness
from .claims import check_interpretation,judged_state

VERSION='integrated-development-7-durable-terminal'

def _execute(db,public,goals,rules,method,K,seed,identity,reference,log_path,*,fault=None,attribution_certificate=None,trusted_attribution_hash=None,registry_path=None,public_interpretations=None,summary_registry=None,public_refutations=None,trusted_refutation_hash=None,interpretation_review=None,information_tier='L',_formal_context=None,performance_mode='audit'):
    """reference belongs only to evaluator. Method receives PublicInput and narrow Port.
    fault is trusted development harness injection, not a method-controlled field.
    """
    if _formal_context is None and reference.get('split')!='development':raise ValueError('DEVELOPMENT_ONLY_INPUT')
    if _formal_context is not None and reference.get('split')!='heldout':raise ValueError('FORMAL_HELDOUT_ONLY')
    if identity.get('task_id')!=public.task_id:raise ValueError('TASK_BINDING')
    registered=public_refutations is not None
    universal=registered and public_refutations.get('version')=='public-refutations-2-universal'
    if registered:
        if not universal and (set(public_refutations)-{'version','target_hash','rule_fingerprint','claims'} or any(set(c)-{'id','scope','goals'} for c in public_refutations.get('claims',[]))):raise ValueError('PUBLIC_REGISTRY_FIELDS')
        from .approved_operations import evaluate_refutations
        from .core import Fact
        if public_refutations.get('rule_fingerprint')!=rules.fingerprint:raise ValueError('REFUTATION_RULE_BINDING')
        try:evaluate_refutations(public_refutations,goals,[],rules,trusted_hash=trusted_refutation_hash)
        except ValueError as error:
            if str(error)=='INTERVAL_REFUTATION_POLICY_REQUIRED' or str(error).startswith('BLOCKED_'):return {'version':VERSION,'status':str(error),'formal_admission':False,'metrics':None,'identity':identity}
            raise
        negative_targets=[] if universal else [tuple(Fact(**f) for f in c['goals']) for c in public_refutations['claims']]
        public=replace(public,refutations_json=json.dumps(public_refutations,sort_keys=True))
    else:negative_targets=[tuple(reference['negative_goals'])] if reference.get('negative_goals') else []
    if information_tier not in ('L','D','S'):raise ValueError('INFORMATION_TIER')
    if performance_mode not in ('audit','batch','memory'):raise ValueError('PERFORMANCE_LOG_MODE')
    if _formal_context is not None and performance_mode!='audit':raise PermissionError('FORMAL_REQUIRES_AUDIT_DURABILITY')
    if performance_mode=='audit':gate=ExposureGate(db,K,log_path)
    else:
        from .performance_log import PerformanceExposureGate
        gate=PerformanceExposureGate(db,K,log_path,performance_mode=performance_mode)
    if information_tier=='S' and summary_registry is not None:
        from .baselines import ReviewedSummaryPort
        port=ReviewedSummaryPort(gate,summary_registry,tier='S')
    else:port=Port(gate)
    w=RunnerWitness(identity)
    if registry_path is not None:
        import tempfile
        from pathlib import Path
        rp=Path(registry_path)
        missing=[];cursor=rp.parent
        while not cursor.exists():
            missing.append(cursor);cursor=cursor.parent
        rp.parent.mkdir(parents=True,exist_ok=True)
        for directory in reversed(missing):
            parent_fd=os.open(str(directory.parent),os.O_RDONLY)
            try:os.fsync(parent_fd)
            finally:os.close(parent_fd)
        fd,tmp=tempfile.mkstemp(prefix=rp.name+'.',suffix='.pending',dir=str(rp.parent))
        published=False
        try:
            os.fchmod(fd,0o600)
            with os.fdopen(fd,'w',encoding='utf-8') as f:
                json.dump({'public_key':w.public_key,'identity':identity},f,sort_keys=True)
                f.flush();os.fsync(f.fileno())
            os.link(tmp,rp)
            published=True
            os.unlink(tmp)
            parent_fd=os.open(str(rp.parent),os.O_RDONLY)
            try:os.fsync(parent_fd)
            finally:os.close(parent_fd)
        except BaseException:
            if published:
                try:rp.unlink()
                except FileNotFoundError:pass
                try:
                    parent_fd=os.open(str(rp.parent),os.O_RDONLY)
                    try:os.fsync(parent_fd)
                    finally:os.close(parent_fd)
                except OSError:pass
            try:os.close(fd)
            except OSError:pass
            try:os.unlink(tmp)
            except FileNotFoundError:pass
            raise
    t=time.monotonic();phase1=Phase();phase2=Phase();seal=None;terminal=None;search_view=None;proofs=[];receipts=[];verdicts=[];stop=None
    if interpretation_review is not None:
        from .claims import check_reviewed_interpretation
        interpretation=check_reviewed_interpretation(public_interpretations,goals,interpretation_review['registry'],certificate_key=interpretation_review['certificate_key'],trusted_manifest_hash=interpretation_review['manifest_hash'])
        gate.event('ai_interpretation_review',decision=interpretation)
    else:interpretation=check_interpretation(public_interpretations,goals)
    if reference.get('interpretation_status','EXPLICIT_SINGLE')!='EXPLICIT_SINGLE' and public_interpretations is None:
        return {'version':VERSION,'status':'BLOCKED_NONPUBLIC_INTERPRETATION_METADATA','formal_admission':False,'metrics':None,'identity':identity}
    blocked='BLOCKED_AMBIGUOUS_TARGET' if interpretation['status']=='AMBIGUOUS' else 'BLOCKED_UNKNOWN_TARGET' if interpretation['status']=='UNKNOWN' else 'BLOCKED_UNKNOWN_TIME' if any(g.time_kind=='unknown' for g in goals) else None
    if blocked:return {'version':VERSION,'status':blocked,'observed_support_state':'AMBIGUOUS' if interpretation['status']=='AMBIGUOUS' else 'UNJUDGED_TARGET','interpretation':interpretation,'formal_admission':False,'metrics':None,'identity':identity}
    if registered:gate.event('public_refutations',registry=public_refutations,registry_hash=trusted_refutation_hash)
    gate.event('public_interpretation',manifest=public_interpretations,decision=interpretation)
    try:
        result=method.run(public,port,K,seed);stop=result['stop'];gate.seal(result['candidates'])
        seal=w.capture(gate,'acquisition')
        if not gate.verify_log():raise ValueError('UNTRUSTED_ACQUISITION_LOG')
        search_view=copy.copy(gate)
        for attr in ('opened','candidates','facts','sources','events','contents'):setattr(search_view,attr,copy.deepcopy(getattr(gate,attr)))
        # This validated, signed prefix is immutable; the live file grows in phase 2.
        search_view.log_path=None
    except (AccessViolation,TimeoutError,MemoryError,RuntimeError,ValueError) as e:
        code='ACCESS_VIOLATION' if isinstance(e,AccessViolation) else 'TECH_ERROR_OOM' if isinstance(e,MemoryError) else 'TIME_LIMIT' if isinstance(e,TimeoutError) else 'TECH_ERROR'
        phase1=Phase(code,True,'method');gate.event('acquisition_failure',error=repr(e))
    acquired=time.monotonic()-t
    if registered:
        if universal:
            from .interval_refutations import targets as witness_targets
            # Evaluator-only truth enumeration, NEVER passed to the method or assembler.
            negative_targets=witness_targets(public_refutations,goals,[f for fs in reference['records'].values() for f in fs],rules,trusted_hash=trusted_refutation_hash)
        from .refutation_scoring import reference_for_alternatives
        reference=dict(reference)
        reference['negative']=reference_for_alternatives(reference['records'],negative_targets,rules,reference.get('negative',{}).get('complete',False))
    counterexample_verdicts=[]
    if seal:
        try:
            if hasattr(method,'assemble_proofs'):positives,_=method.assemble_proofs(goals,gate.candidate_facts(),gate.source_map(),rules)
            else:positives,_=assemble(goals,gate.candidate_facts(),gate.source_map(),rules,deadline=gate.deadline)
            # Only explicitly supplied negative claim. Never mechanically negate conjunction.
            negatives=[]
            assembly_targets=witness_targets(public_refutations,goals,gate.candidate_facts(),rules,trusted_hash=trusted_refutation_hash,deadline=gate.deadline) if universal else negative_targets
            for negative in assembly_targets:
                found,_=assemble(negative,gate.candidate_facts(),gate.source_map(),rules,deadline=gate.deadline)
                negatives.extend(found)
            proofs=positives+negatives;receipts=[bind_receipts(p,gate,summary_registry=summary_registry) for p in proofs]
            gate.submit(proofs);gate.event('proof_receipts',receipts=receipts)
            for p,rc in zip(proofs,receipts):
                expected=goals if p.goals==tuple(goals) else p.goals
                if p.goals!=tuple(goals) and p.goals not in assembly_targets:raise ValueError('UNREGISTERED_NEGATIVE_SUBMISSION')
                if universal and p.goals!=tuple(goals):
                    from .interval_refutations import verify_counterexample
                    cv=verify_counterexample(p,rc,gate,public_refutations,goals,rules,trusted_hash=trusted_refutation_hash,record_truth=reference['records'],summary_registry=summary_registry)
                    counterexample_verdicts.append(cv);verdicts.append(cv['verdict'])
                else:verdicts.append(verify_submission(p,rc,gate,expected,rules,reference['records'],summary_registry=summary_registry).__dict__)
            if fault=='phase2_oom':raise MemoryError('DEVELOPMENT_INJECTED_EXCEPTION_NOT_REAL_OOM')
            if fault=='phase2_access':gate.open(next(iter(gate.candidates)))
        except (AccessViolation,TimeoutError,MemoryError,RuntimeError,ValueError) as e:
            code='ACCESS_VIOLATION' if isinstance(e,AccessViolation) else 'TECH_ERROR_OOM' if isinstance(e,MemoryError) else 'TIME_LIMIT' if isinstance(e,TimeoutError) else 'TECH_ERROR'
            phase2=Phase(code,True,'method');gate.event('assembly_failure',error=repr(e))
    gate.event('run_terminal',phase1_stop=phase1.stop,phase2_stop=phase2.stop,proof_hash=digest([p.wire() for p in proofs]),receipts_hash=digest(receipts))
    terminal=w.capture(gate,'terminal')
    if fault=='phase2_log_corruption':
        gate.events[-1]['kind']='corrupted_in_memory_and_delivery'
        with open(log_path,'w') as f:
            for e in gate.events:f.write(json.dumps(e)+'\n')
    delivered=[json.loads(x) for x in open(log_path) if x.strip()]
    audit=w.audit(delivered,seal,terminal)
    if gate.events!=delivered:raise ValueError('PERSISTED_LOG_MISMATCH')
    phase1=replace(phase1,log_trusted=audit['acquisition_log_trusted'] if seal else audit['terminal_checkpoint_verified'])
    phase2=replace(phase2,log_trusted=audit['assembly_log_trusted'])
    positive=[p for p in proofs if p.goals==tuple(goals)]
    metrics={};sources={};adjusted={}
    for polarity,target,ps in [('positive',goals,positive),('negative',negative_targets[0] if negative_targets else None,[p for p in proofs if p.goals!=tuple(goals)])]:
        if not target and not (universal and polarity=='negative'):
            metrics[polarity]={'status':'BLOCKED_NEGATIVE_CLAIM_UNSPECIFIED'};continue
        if universal and polarity=='negative' and not target:
            metrics[polarity]={'status':'COMPLETE_EMPTY_REFUTATION_REFERENCE' if reference['negative']['complete'] else 'INCOMPLETE_REFERENCE','ER_fact_open':None,'ER_fact_pool':None,'ER_fact_proof':None,'SR_route_open':None,'SR_route_pool':None,'SR_route_proof':None}
            continue
        ref=reference[polarity];routes=ref['routes'];E=set().union(*routes) if routes else set()
        active=search_view or gate
        # Search metrics are independently recoverable from the externally sealed prefix.
        if registered and polarity=='negative':
            from .refutation_scoring import coverage_alternatives
            score=lambda g,p:coverage_alternatives(g,p,negative_targets,rules,routes,truth_complete=ref['complete'],record_truth=reference['records'])
        else:score=lambda g,p:coverage(g,p,target,rules,routes,truth_complete=ref['complete'],record_truth=reference['records'])
        opened=score(active,[])
        submitted=[p for p in ps if any(p.wire() in e.get('proofs',[]) for e in delivered if e['kind']=='proof_submission')]
        proofmetric=score(gate,submitted)
        m={**proofmetric,**{k:v for k,v in opened.items() if k.endswith(('_open','_pool'))}}
        metrics[polarity]=m
        sources[polarity]=source_metrics(gate,submitted,target,rules,ref['ids'],E,reference['groups'],record_truth=reference['records'],truth_complete=ref['complete'],logs_trusted=audit['assembly_log_trusted'],attribution_certificate=attribution_certificate,trusted_attribution_hash=trusted_attribution_hash,goal_alternatives=negative_targets if registered and polarity=='negative' else None)
        if search_view is not None and audit['acquisition_log_trusted']:
            search_sources=source_metrics(search_view,[],target,rules,ref['ids'],E,reference['groups'],record_truth=reference['records'],truth_complete=ref['complete'],attribution_certificate=attribution_certificate,trusted_attribution_hash=trusted_attribution_hash,goal_alternatives=negative_targets if registered and polarity=='negative' else None)
            for key,val in search_sources.items():
                if key.endswith(('_open','_pool')):sources[polarity][key]=val
            sources[polarity]['search_scope_status']=search_sources['status']
        adjusted[polarity]=score_run(m.get('SR_route_open'),m.get('SR_route_proof'),phase1=phase1,phase2=phase2,
            truth_applicable=ref['complete'] and bool(routes),phase1_seal_independently_trusted=audit['acquisition_log_trusted'])
    return {'version':VERSION,'scope':'DEVELOPMENT_ONLY','rule_fingerprint':rules.fingerprint,'rule_version':rules.version,'public_goals':[asdict(g) for g in goals],'rules':{'transitive':sorted(rules.transitive),'inverse':rules.inverse,'conversions':rules.conversions,'alias':rules.alias,'interval_coverage':sorted(rules.interval_coverage),'version':rules.version,'timeless_relations':sorted(rules.timeless_relations),'unbounded_relations':sorted(rules.unbounded_relations)},'formal_admission':_formal_context is not None,'formal_scope':_formal_context,'identity':identity,'information_tier':information_tier,'K':K,'seed':seed,
      'opened':len(gate.opened),'retrieval_calls':gate.calls,'candidate_ids':sorted(gate.candidates),'stop':stop,
      'phase1_stop':phase1.stop,'phase2_stop':phase2.stop,'log_audit':audit,'metrics':metrics,'source_metrics':sources,'reliability':adjusted,
      'submitted_proofs':[p.wire() for p in proofs],'receipts':receipts,'verdicts':verdicts,
      'interpretation':interpretation,'observed_support_state':judged_state(None,None) if universal and not audit['assembly_log_trusted'] else judged_state(any(v['supported'] for p,v in zip(proofs,verdicts) if p.goals==tuple(goals)),any(v['supported'] for p,v in zip(proofs,verdicts) if p.goals!=tuple(goals)) if registered or negative_targets else None),
      'counterexample_verdicts':counterexample_verdicts,'refutation_decision_trusted':audit['assembly_log_trusted'] if universal else None,'negative_coverage_scope':'LOCAL_COUNTEREXAMPLE_ROUTES_NOT_NEGATIVE_EVERYWHERE' if universal else 'REGISTERED_POINT_OR_LEGACY',
      'public_refutations':public_refutations,'negative_claim_semantics':'PINNED_PUBLIC_REGISTRY' if registered else 'LEGACY_EVALUATOR_CONFIGURATION_NOT_FORMAL' if negative_targets else 'BLOCKED_UNSPECIFIED',
      'checkpoints':{'seal':seal,'terminal':terminal},'runner_public_key':w.public_key,'acquisition_seconds':acquired,'total_seconds':time.monotonic()-t,
      'reference_state':support_state(bool(reference['positive']['routes']),bool(reference['negative']['routes'])) if registered or negative_targets else 'UNJUDGED_CONJUNCTIVE_NEGATION',
      'positive_claim_observed':any(p.wire() in e.get('proofs',[]) for p in positive for e in delivered if e['kind']=='proof_submission') if audit['assembly_log_trusted'] else None,
      'output_complete_trusted':audit['assembly_log_trusted'] and phase2.stop=='COMPLETED' and phase1.stop=='COMPLETED',
      'log_sha256':__import__('hashlib').sha256(open(log_path,'rb').read()).hexdigest(),'paid_model_calls':0}


def execute(*args,**kwargs):
    """Unchanged development entry point; no caller-supplied formal bypass."""
    if "_formal_context" in kwargs:raise PermissionError("USE_SCOPED_FORMAL_ENTRY")
    result=_execute(*args,**kwargs)
    mode=kwargs.get('performance_mode','audit')
    if mode!='audit':
        result['performance_mode']=mode
        result['durability']='DEVELOPMENT_ONLY_CHECKPOINT_SYNC_UNSYNCED_TAIL_MAY_BE_LOST'
    return result

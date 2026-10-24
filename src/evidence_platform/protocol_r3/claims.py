"""Explicit structured interpretations, no free-text parser or automatic negation.
R12/R13 approved boundaries only. Candidate conjunction-negation policies live
in review documents, never in this runtime module.
"""
from .core import Fact,digest
from .oracle import entails
from .evaluation import support_state


def judged_state(positive,negative,*,ambiguous=False):
    if ambiguous:return 'AMBIGUOUS'
    if positive is None:return 'UNJUDGED_TARGET'
    if negative is None:return 'POSITIVE_SUPPORTED_NEGATIVE_UNJUDGED' if positive else 'POSITIVE_NOT_ESTABLISHED_NEGATIVE_UNJUDGED'
    return support_state(positive,negative)


def check_interpretation(manifest,goals):
    if manifest is None:return {'status':'EXPLICIT_SINGLE','selected_id':'implicit-explicit-goals','manifest_hash':None,'parser_version':'structured-goals-1','adjudication_reason':'explicit canonical goals supplied'}
    if manifest.get('version')!='public-interpretations-1':raise ValueError('INTERPRETATION_VERSION')
    if not manifest.get('parser_version') or not manifest.get('adjudication_reason'):raise ValueError('INTERPRETATION_PARSE_PROVENANCE_REQUIRED')
    alternatives=manifest.get('alternatives',[])
    if manifest.get('status')=='UNKNOWN':return {'status':'UNKNOWN','selected_id':None,'manifest_hash':digest(manifest)}
    if not alternatives or len({x['id'] for x in alternatives})!=len(alternatives):raise ValueError('INTERPRETATION_SET')
    for row in alternatives:
        if not row.get('goals'):raise ValueError('EMPTY_INTERPRETATION')
        for fact in row['goals']:Fact(**fact)
    selected=manifest.get('public_selected_id')
    if selected is None:
        return {'status':'AMBIGUOUS' if len(alternatives)>1 else 'EXPLICIT_SINGLE','selected_id':alternatives[0]['id'] if len(alternatives)==1 else None,'manifest_hash':digest(manifest)} if len(alternatives)>1 else _selected(manifest,alternatives[0],goals)
    options=[r for r in alternatives if r['id']==selected]
    if len(options)!=1:raise ValueError('PUBLIC_SELECTION_NOT_IN_SET')
    return _selected(manifest,options[0],goals)


def _selected(manifest,row,goals):
    if tuple(Fact(**g) for g in row['goals'])!=tuple(goals):raise ValueError('INTERPRETATION_GOALS_MISMATCH')
    return {'status':'EXPLICIT_SINGLE','selected_id':row['id'],'manifest_hash':digest(manifest)}


def diagnose_interpretations(manifest,facts,rules,*,trusted_manifest_hash):
    """Conditional diagnosis, not formal route scores or best-of aggregation.
    Negative claim(s) must be explicitly supplied by the frozen public rule
    application; no unproved conjunct is treated as refuted.
    """
    if digest(manifest)!=trusted_manifest_hash:raise ValueError('INTERPRETATION_PIN_MISMATCH')
    if manifest.get('version')!='public-interpretations-1':raise ValueError('INTERPRETATION_VERSION')
    if not manifest.get('parser_version') or not manifest.get('adjudication_reason'):raise ValueError('INTERPRETATION_PARSE_PROVENANCE_REQUIRED')
    if manifest.get('status')=='UNKNOWN':return {'manifest_hash':trusted_manifest_hash,'overall_state':'UNJUDGED_TARGET','interpretations':[],'formal_metrics':None}
    alternatives=manifest.get('alternatives',[])
    if not alternatives:raise ValueError('INTERPRETATION_SET')
    chosen=next((r for r in alternatives if r['id']==manifest.get('public_selected_id')),alternatives[0])
    check_interpretation(manifest,[Fact(**g) for g in chosen['goals']])
    rows=[]
    for r in alternatives:
        goals=tuple(Fact(**g) for g in r['goals']);neg=r.get('explicit_negative_goals')
        if not goals:raise ValueError('EMPTY_INTERPRETATION')
        positive=entails(facts,goals,rules)
        negative=entails(facts,[Fact(**g) for g in neg],rules) if neg and r.get('negative_definition_id') else None
        rows.append({'interpretation_id':r['id'],'positive_supported':positive,'negative_supported':negative,'state':judged_state(positive,negative)})
    # Do not select by any observed score or outcome.
    return {'manifest_hash':trusted_manifest_hash,'overall_state':'AMBIGUOUS' if len(rows)>1 and manifest.get('public_selected_id') is None else 'CONDITIONAL_DIAGNOSIS','interpretations':rows,'formal_metrics':None}


def check_reviewed_interpretation(manifest,goals,registry,*,certificate_key,trusted_manifest_hash):
    """Pre-search interpretation pin. No outcome-based choice or hidden best-of."""
    if digest(manifest)!=trusted_manifest_hash:raise ValueError('AI_INTERPRETATION_PIN')
    reviewed=registry.check(certificate_key,target_hash=digest(manifest),scope='development')
    c=registry.certs[certificate_key]
    if c['input']['alternatives']!=manifest.get('alternatives',[]):raise ValueError('AI_INTERPRETATION_ALTERNATIVES')
    if reviewed['decision'] in ('AMBIGUOUS','CONFLICT'):return {'status':'AMBIGUOUS','selected_id':None,'manifest_hash':trusted_manifest_hash,'review_provenance_type':reviewed['review_provenance_type']}
    if reviewed['decision']!='SUPPORTED' or not reviewed['semantic_verified']:return {'status':'UNKNOWN','selected_id':None,'manifest_hash':trusted_manifest_hash,'review_provenance_type':reviewed['review_provenance_type']}
    result=check_interpretation(manifest,goals)
    return {**result,'review_provenance_type':reviewed['review_provenance_type'],'ai_review_certificate_hash':reviewed['certificate_hash']}

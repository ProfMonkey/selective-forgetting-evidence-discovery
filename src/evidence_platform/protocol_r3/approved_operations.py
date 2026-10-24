"""Implement the newly recorded choices; do not manufacture human annotations.
Review hashes anchor trusted adjudicator records, not independent semantic truth.
No general interval negation is introduced without a registered quantifier rule.
"""
from dataclasses import asdict
from .core import Fact,digest
from .oracle import entails

def check_reviews(record,*,trusted_hash):
 if digest(record)!=trusted_hash:raise ValueError('REVIEW_PIN_MISMATCH')
 if record.get('version')!='independent-review-1' or not record.get('item_hash') or not record.get('annotation_version'):raise ValueError('REVIEW_SCHEMA')
 reviews=record.get('reviews',[])
 if len(reviews)!=2 or len({r.get('reviewer_id') for r in reviews})!=2 or any(not r.get('reviewer_id') for r in reviews):raise ValueError('TWO_DISTINCT_REVIEWERS_REQUIRED')
 allowed={'SUPPORTED','UNSUPPORTED','UNJUDGED','AMBIGUOUS'}
 if any(r.get('decision') not in allowed for r in reviews):raise ValueError('REVIEW_DECISION')
 disagreement=reviews[0]['decision']!=reviews[1]['decision'];a=record.get('adjudication')
 if disagreement and not a:return {'status':'PENDING_THIRD_REVIEW','decision':'UNJUDGED','item_hash':record['item_hash'],'real_annotation_evidence':False}
 if a:
  if not a.get('reviewer_id') or a['reviewer_id'] in {r['reviewer_id'] for r in reviews}:raise ValueError('THIRD_DISTINCT_REVIEWER_REQUIRED')
  if a.get('decision') not in allowed or not a.get('reason'):raise ValueError('ADJUDICATION_REQUIRED')
 return {'status':'ADJUDICATED' if a else 'AGREED','decision':a['decision'] if a else reviews[0]['decision'],'item_hash':record['item_hash'],'real_annotation_evidence':False}

def evaluate_refutations(registry,positive_goals,visible_facts,rules,*,trusted_hash):
 if registry.get('version')=='public-refutations-2-universal':
  from .interval_refutations import targets
  local=targets(registry,positive_goals,visible_facts,rules,trusted_hash=trusted_hash)
  return {'registry_hash':trusted_hash,'claims':[{'goals':[asdict(g) for g in gs],'supported':entails(visible_facts,gs,rules)} for gs in local],
          'negative_supported':any(entails(visible_facts,gs,rules) for gs in local),'positive_supported':entails(visible_facts,positive_goals,rules),
          'missing_is_not_negation':True,'negative_everywhere':False,'scope':'DIAGNOSTIC_NOT_SUBMISSION_CREDIT'}
 if digest(registry)!=trusted_hash:raise ValueError('REFUTATION_PIN_MISMATCH')
 if registry.get('version')!='public-refutations-1' or registry.get('target_hash')!=digest([asdict(g) for g in positive_goals]):raise ValueError('REFUTATION_TARGET_BINDING')
 claims=registry.get('claims',[])
 if len({c['id'] for c in claims})!=len(claims):raise ValueError('DUPLICATE_REFUTATION')
 result=[]
 for c in claims:
  goals=tuple(Fact(**f) for f in c.get('goals',[]))
  if not goals:raise ValueError('EMPTY_REFUTATION')
  if c.get('scope')!='point':raise ValueError('INTERVAL_REFUTATION_POLICY_REQUIRED')
  # A registered atomic counterclaim may refute a same-point conjunction.
  # Integer unit [t,t+1) follows existing second encoding; not a new interval quantifier.
  if any(g.time_kind!='interval' or g.start is None or g.end!=g.start+1 for g in positive_goals):raise ValueError('POINT_TARGET_REQUIRED')
  if len({(g.start,g.end) for g in positive_goals})!=1:raise ValueError('SAME_POINT_TARGET_REQUIRED')
  if any(not any(g==Fact(p.subject,p.relation,p.object,-p.polarity,p.start,p.end,p.context,p.time_kind) for p in positive_goals) for g in goals):raise ValueError('ATOMIC_COUNTERCLAIM_MISMATCH')
  result.append({'claim_id':c['id'],'supported':entails(visible_facts,goals,rules),'goals':[asdict(g) for g in goals]})
 return {'registry_hash':trusted_hash,'claims':result,'negative_supported':any(r['supported'] for r in result),'positive_supported':entails(visible_facts,positive_goals,rules),'missing_is_not_negation':True}

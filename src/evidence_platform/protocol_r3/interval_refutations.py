"""Approved Gminus A; finite UTC-second universal targets, never inferred quantifiers.
Registry fixes predicates/quantifiers before search, NOT locations of hidden witnesses.
Local proof stays local; scalar verifier independently checks actual submission.
"""
from dataclasses import asdict,replace
from .core import Fact,digest,closure
from .receipts import verify_submission
VERSION='public-refutations-2-universal'
SEMANTICS={'quantifier':'forall','time_domain':'utc-second','bounds':'[)'}

def validate(registry,positive_goals,rules,*,trusted_hash):
 if digest(registry)!=trusted_hash:raise ValueError('REFUTATION_PIN_MISMATCH')
 if registry.get('version')!=VERSION:raise ValueError('REFUTATION_VERSION')
 if registry.get('target_hash')!=digest([asdict(g) for g in positive_goals]):raise ValueError('REFUTATION_TARGET_BINDING')
 if registry.get('rule_fingerprint')!=rules.fingerprint:raise ValueError('REFUTATION_RULE_BINDING')
 if set(registry)!={'version','target_hash','rule_fingerprint','target_semantics','claims'}:raise ValueError('PUBLIC_REGISTRY_FIELDS')
 semantics=registry['target_semantics']
 if len(semantics)!=len(positive_goals) or not positive_goals:raise ValueError('TARGET_SEMANTICS_BINDING')
 if any(s!=SEMANTICS for s in semantics):raise ValueError('BLOCKED_NONUNIVERSAL_OR_UNKNOWN_SEMANTICS')
 for p in positive_goals:
  if p.time_kind!='interval' or type(p.start) is not int or type(p.end) is not int:raise ValueError('BLOCKED_UNBOUNDED_OR_UNKNOWN_UNIVERSAL_TIME')
 claims=registry['claims']
 if not claims or len({c.get('id') for c in claims})!=len(claims):raise ValueError('REFUTATION_CLAIMS')
 for c in claims:
  if set(c)!={'id','scope','target_index'} or not isinstance(c['id'],str) or not c['id']:raise ValueError('PUBLIC_REGISTRY_FIELDS')
  if c['scope']!='universal_interval_counterexample' or type(c['target_index']) is not int or not 0<=c['target_index']<len(positive_goals):raise ValueError('COUNTEREXAMPLE_SCOPE')
 return claims

def matches(local,p):
 return (local.subject,local.relation,local.object,local.polarity,local.context)==(p.subject,p.relation,p.object,-p.polarity,p.context) and local.time_kind=='interval' and type(local.start) is int and local.end==local.start+1 and p.start<=local.start<p.end

def targets(registry,positive_goals,facts,rules,*,trusted_hash,deadline=None):
 """Derive finite canonical witness points from caller's facts ONLY.
 One earliest intersecting second per derived negative interval suffices for existence.
 This enumerator is NOT the independent submission verifier.
 """
 claims=validate(registry,positive_goals,rules,trusted_hash=trusted_hash)
 nodes,_=closure(facts,rules,deadline=deadline);found=set()
 for c in claims:
  p=positive_goals[c['target_index']]
  for f in nodes:
   if (f.subject,f.relation,f.object,f.polarity,f.context)!=(p.subject,p.relation,p.object,-p.polarity,p.context):continue
   if f.time_kind=='unknown':continue
   lo=p.start if f.time_kind=='timeless' or f.start is None else max(p.start,f.start)
   hi=p.end if f.time_kind=='timeless' or f.end is None else min(p.end,f.end)
   if lo<hi:found.add((replace(p,polarity=-p.polarity,start=lo,end=lo+1),))
 return sorted(found,key=lambda gs:gs[0].key)

def verify_counterexample(proof,receipts,gate,registry,positive_goals,rules,*,trusted_hash,record_truth=None,summary_registry=None):
 claims=validate(registry,positive_goals,rules,trusted_hash=trusted_hash)
 if len(proof.goals)!=1:raise ValueError('LOCAL_COUNTEREXAMPLE_REQUIRED')
 claim_ids=[c['id'] for c in claims if matches(proof.goals[0],positive_goals[c['target_index']])]
 if not claim_ids:raise ValueError('COUNTEREXAMPLE_TARGET_MISMATCH')
 if not gate.verify_log():raise ValueError('UNVERIFIABLE_REFUTATION_LOG')
 if not any(proof.wire() in e.get('proofs',[]) for e in gate.events if e['kind']=='proof_submission'):raise ValueError('UNSUBMITTED_COUNTEREXAMPLE')
 verdict=verify_submission(proof,receipts,gate,proof.goals,rules,record_truth,summary_registry=summary_registry)
 return {'registry_version':VERSION,'registry_hash':trusted_hash,'target_hash':registry['target_hash'],'claim_ids':claim_ids,
         'local_goal':[asdict(g) for g in proof.goals],'universal_refuted':verdict.supported,
         'negative_everywhere':False,'verdict':verdict.__dict__}

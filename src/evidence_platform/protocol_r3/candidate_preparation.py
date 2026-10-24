"""Side-effect-free candidate metadata preflight, not formal comparison or truth creation.
Allows preparation before all comparison gates, but never invents independence/license.
"""
import hashlib
from .preparation import dependency_components

def inspect_candidates(rows):
 rows=list(rows);problems=[]
 for r in rows:
  tid=r.get('task_id');why=[]
  if r.get('split')=='development':why.append('EXISTING_DEVELOPMENT_NOT_RETAINED')
  if r.get('license_evidence_verified') is not True:why.append('LICENSE_EVIDENCE_NOT_VERIFIED')
  if r.get('independence_evidence_verified') is not True:why.append('INDEPENDENCE_EVIDENCE_NOT_VERIFIED')
  if r.get('truth_complete') is not True:why.append('REFERENCE_NOT_COMPLETE')
  if r.get('review_scope_validated') is not True:why.append('REVIEW_SCOPE_NOT_VALIDATED')
  if not r.get('source_records'):why.append('SOURCE_RECORDS_MISSING')
  for source,body in r.get('source_records',{}).items():
   if not isinstance(body.get('text'),str) or hashlib.sha256(body['text'].encode()).hexdigest()!=body.get('sha256'):why.append('SOURCE_HASH:'+source)
  problems.append({'task_id':tid,'candidate_preparation_eligible':not why,'reasons':why})
 normalized=dependency_components(rows) if rows else [];components={r['family_id'] for r in normalized}
 assignments={}
 for r in normalized:
  if r.get('split'):assignments.setdefault(r['family_id'],set()).add(r['split'])
 leaks=[f for f,splits in assignments.items() if len(splits)>1]
 return {'version':'candidate-preparation-preflight-1','input_rows':len(rows),'dependency_components':len(components),
         'independently_sampled_families':None,'existing_development_rows':sum(r.get('split')=='development' for r in rows),
         'eligible_rows':sum(r['candidate_preparation_eligible'] for r in problems),'problems':problems,'dependency_split_leaks':leaks,
         'preparation_distinct_from_formal_comparison':True,'formal_run_authorized':False,
         'human_requirement':'REMOVED','scope':'METADATA_CHECK_NOT_INDEPENDENCE_AUTHENTICATION'}

"""Latest AP10 metadata preflight only. Never generates formal tasks or truth."""
from .preparation import dependency_components

def validate_split_dependencies(rows):
 normalized=dependency_components(rows);seen={}
 for r in normalized:
  if not r.get('split'):raise ValueError('SPLIT_REQUIRED')
  f=r['family_id']
  if f in seen and seen[f]!=r['split']:raise ValueError('DEPENDENCY_SPLIT_LEAK')
  seen[f]=r['split']
 # Same corpus alone is not family/core/source-event dependence. Index content
 # permissions and split-specific caches still require a separate access audit.
 return True

def quota_plan():
 # Preserve existing layer totals; AP10 changes only the target split ratio.
 # AP10 is a global split ratio, not authorization to train on structural OOD.
 # Preserve OOD 0/16/48 and all original layer totals. Remaining proposed
 # allocation is feasible arithmetically, NOT frozen before real family audit.
 targets={'structured_main':[422,125,93],'stress':[154,51,51],'structural_ood':[0,16,48],'natural_semireal':[72,24,24],'public_multihop':[72,24,24]}
 rows=[{'stratum':h,'candidate_tasks':sum(counts),'target_tasks':counts} for h,counts in targets.items()]
 return {'status':'ARITHMETIC_ONLY_NOT_ACTUAL_FAMILY_FEASIBILITY','ratios':[.6,.2,.2],'ratio_scope':'global; structural OOD remains development 0','layers':rows,'totals':[sum(x['target_tasks'][j] for x in rows) for j in range(3)],'actual_tasks':0,'actual_families':None}

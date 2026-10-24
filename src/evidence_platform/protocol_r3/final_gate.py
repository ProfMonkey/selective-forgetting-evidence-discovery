"""Conditional AP10-8 guard. Schema check never asserts evidence authenticity.
Trusted preflight must independently verify hashes, semantics and approvals.
"""
def permit_start(gates):
 if len(gates)!=10 or {g.get('id') for g in gates}!=set(range(1,11)):raise PermissionError('TEN_GATE_RECORDS_REQUIRED')
 missing=[g['id'] for g in gates if g.get('status')!='PASS' or not g.get('evidence')]
 if missing:raise PermissionError('FORMAL_START_BLOCKED:'+','.join(map(str,missing)))
 return True


def permit_start_ai_review(gates,manifest,policy):
 """Versioned prospective guard. Evidence booleans must come from trusted audit.
 This structural guard cannot authenticate evidence by itself; no human count gate.
 """
 from .core import digest
 from .ai_review import assess_review_readiness,VERSION
 if manifest.get('review_policy_hash')!=digest(policy) or policy.get('version')!=VERSION:raise PermissionError('AI_REVIEW_POLICY_BINDING')
 if policy.get('human_requirement')!='REMOVED':raise PermissionError('AI_AMENDMENT_NOT_ACTIVE')
 result=assess_review_readiness(manifest.get('review_evidence',{}))
 if result['status']!='PASS':raise PermissionError('AI_REVIEW_QUALITY_BLOCKED:'+','.join(result['reasons']))
 if not manifest.get('task_ids') or not manifest.get('run_ids'):raise PermissionError('EMPTY_FORMAL_MANIFEST')
 return permit_start(gates)

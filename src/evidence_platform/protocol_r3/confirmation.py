"""New authorized structured confirmation admission; old development gate unchanged.

Only this trusted runner maps the new confirmation split to the pipeline's
internal heldout execution state, after verifying its original split and pins.
It never admits old development records by changing their label.
"""
from pathlib import Path
from dataclasses import asdict
from .core import digest
from .scoped_formal import sha

def validate_confirmation(manifest, *, root, public, goals, rules, method, K, seed, data_path, reference, identity):
    root=Path(root).resolve();path=Path(data_path).resolve()
    if manifest.get('admission_version')!='unseen-structured-confirmation-1':raise PermissionError('CONFIRMATION_SCOPE')
    if manifest['plan'].get('authorization')!='USER_TASK_20261026':raise PermissionError('CONFIRMATION_AUTHORIZATION')
    if manifest.get('admission_source_kind')!='AUTHORED_EXPLICIT_STRUCTURED_FACTS':raise PermissionError('NATURAL_REVIEW_NOT_WAIVED')
    if {str(p.relative_to(root)):sha(p) for p in sorted((root/'src').rglob('*.py'))}!=manifest['source_hashes']:raise PermissionError('SOURCE_CHANGED_AFTER_FREEZE')
    if not path.is_relative_to(root) or manifest['input_files'].get(str(path.relative_to(root)))!=sha(path):raise PermissionError('CONFIRMATION_DATA_HASH')
    if method not in manifest['plan']['methods'] or K not in manifest['plan']['K'] or seed!=manifest['plan']['method_seed']:raise PermissionError('CONFIRMATION_RUN_CONFIG')
    task=manifest['admission_tasks'].get(public.task_id)
    if not task or task['split']!='confirmation' or reference.get('split')!='confirmation':raise PermissionError('CONFIRMATION_SPLIT_BINDING')
    if not task['complete'] or not reference['positive']['complete'] or not reference['negative']['complete']:raise PermissionError('INCOMPLETE_TRUTH')
    if rules.fingerprint!=manifest['admission_rule_fingerprint']:raise PermissionError('CONFIRMATION_RULE_BINDING')
    wire={'goals':[asdict(g) for g in goals],'query':public.query,'endpoints':list(public.endpoints)}
    body={'public':wire,'records':{m:[asdict(f) for f in fs] for m,fs in reference['records'].items()},'rule_fingerprint':rules.fingerprint}
    if digest(wire)!=task['public_hash'] or digest(body)!=task['task_hash']:raise PermissionError('CONFIRMATION_CONTENT_BINDING')
    if identity['protocol_hash']!=digest(manifest) or identity['data_hash']!=sha(path) or identity['task_id']!=public.task_id or identity['method']!=method:raise PermissionError('CONFIRMATION_IDENTITY')
    if str(path.relative_to(root))!=task['data_path']:raise PermissionError('CONFIRMATION_TASK_CORPUS')
    return dict(manifest_hash=digest(manifest),scope='PROSPECTIVE_UNSEEN_STRUCTURED_CONFIRMATION_CONDITIONAL_GENERATOR',task_hash=task['task_hash'],original_split='confirmation',internal_pipeline_split='heldout',whole_protocol_frozen=False,natural_language_claim=False)

def execute_confirmation(db,public,goals,rules,method,K,seed,identity,reference,log_path,*,manifest,root,data_path,**kwargs):
    from .pipeline import _execute
    admission=validate_confirmation(manifest,root=root,public=public,goals=goals,rules=rules,method=identity['method'],K=K,seed=seed,data_path=data_path,reference=reference,identity=identity)
    internal={**reference,'split':'heldout'}
    return _execute(db,public,goals,rules,method,K,seed,identity,internal,log_path,_formal_context=admission,**kwargs)

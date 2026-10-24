"""Prospective, fixed-benchmark formal subunit admission. Not whole-protocol freeze.

Trusted runner owns manifests; cooperative API, not hostile-code isolation.
Natural-language/AI review gates are NOT waived for natural-language units.
"""
from pathlib import Path
import hashlib
from dataclasses import asdict
from .core import digest

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def source_fingerprint(root):
    root=Path(root)
    return digest({str(p.relative_to(root)):sha(p) for p in sorted((root/'src').rglob('*.py'))})

def validate_admission(manifest, *, root, task, rules, method, K, seed, data_path, reference):
    if manifest.get('version')!='scoped-formal-structured-1':raise PermissionError('SCOPE_VERSION')
    if manifest.get('scope')!='FIXED_STRUCTURED_BENCHMARK_DESCRIPTIVE':raise PermissionError('SCOPE_NOT_ADMITTED')
    if manifest.get('source_fingerprint')!=source_fingerprint(root):raise PermissionError('SOURCE_CHANGED_AFTER_FREEZE')
    if manifest.get('source_kind')!='AUTHORED_EXPLICIT_STRUCTURED_FACTS':raise PermissionError('NATURAL_REVIEW_NOT_WAIVED')
    if manifest.get('authorization')!='USER_FINAL_EXECUTION_20261023':raise PermissionError('AUTHORIZATION')
    if K not in manifest['budgets'] or seed not in manifest['deterministic_seeds']:raise PermissionError('RUN_CONFIG')
    if rules.fingerprint!=manifest['rule_fingerprint'] or method not in manifest['methods']:raise PermissionError('METHOD_RULE_BINDING')
    row=next((r for r in manifest['tasks'] if r['task_id']==task),None)
    if not row or row['split']!='heldout' or reference.get('split')!='heldout':raise PermissionError('HELDOUT_BINDING')
    if reference.get('task_hash')!=row['task_hash']:raise PermissionError('TASK_HASH')
    if sha(data_path)!=manifest['corpora']['heldout']['sha256']:raise PermissionError('DATA_HASH')
    if not reference['positive']['complete'] or not reference['negative']['complete']:raise PermissionError('INCOMPLETE_TRUTH')
    if manifest.get('inference')!='DESCRIPTIVE_ONLY_NO_P_OR_CI':raise PermissionError('UNSUPPORTED_INFERENCE')
    if not manifest.get('preflight_passed'):raise PermissionError('PREFLIGHT_REQUIRED')
    return {'manifest_hash':digest(manifest),'scope':manifest['scope'],'task_hash':row['task_hash']}

def execute_formal(db,public,goals,rules,method,K,seed,identity,reference,log_path,*,manifest,root,data_path,**kwargs):
    from .pipeline import _execute
    admission=validate_admission(manifest,root=root,task=public.task_id,rules=rules,method=identity['method'],K=K,seed=seed,data_path=data_path,reference=reference)
    if identity['data_hash']!=sha(data_path) or identity['protocol_hash']!=admission['manifest_hash']:raise PermissionError('IDENTITY_BINDING')
    row=next(r for r in manifest['tasks'] if r['task_id']==public.task_id)
    public_wire={'goals':[asdict(g) for g in goals],'query':public.query,'endpoints':list(public.endpoints)}
    if digest(public_wire)!=row['public_hash']:raise PermissionError('PUBLIC_BINDING')
    body={'public':public_wire,'records':{m:[asdict(f) for f in fs] for m,fs in reference['records'].items()},'rule_fingerprint':rules.fingerprint}
    if digest(body)!=row['task_hash']:raise PermissionError('REFERENCE_CONTENT_BINDING')
    # Reference remains heldout. Never relabel an old development record as formal.
    return _execute(db,public,goals,rules,method,K,seed,identity,reference,log_path,_formal_context=admission,**kwargs)

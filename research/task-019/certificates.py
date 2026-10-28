"""Task 019 finite-domain support-family certificate prototype."""
from __future__ import annotations
import hashlib, hmac, json
from itertools import combinations
SCHEMA="task019-support-certificate-v1"
SUPPORTED_RULES={"transitive_link_v1"}
MAX_RECORDS_DEFAULT=16

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()
def normalize_records(records):
    if not isinstance(records,dict) or not records: raise ValueError("EMPTY_OR_INVALID_RECORD_DOMAIN")
    out={}
    for rid,edge in records.items():
        if not isinstance(rid,str) or not rid or not isinstance(edge,(list,tuple)) or len(edge)!=2: raise ValueError("INVALID_RECORD")
        if not all(isinstance(x,str) and x for x in edge): raise ValueError("INVALID_EDGE_ENDPOINT")
        out[rid]=[edge[0],edge[1]]
    return dict(sorted(out.items()))
def path_exists_nonempty_cycle(records,chosen_ids,source):
    adj={}
    for rid in chosen_ids:
        u,v=records[rid]; adj.setdefault(u,[]).append((rid,v))
    def visit(node,seen):
        for _rid,nxt in adj.get(node,[]):
            if nxt==source: yield True
            elif nxt not in seen: yield from visit(nxt,seen|{nxt})
    return visit(source,{source})
def path_exists(records,chosen_ids,source,target):
    adj={}
    for rid in chosen_ids:
        u,v=records[rid]; adj.setdefault(u,[]).append((rid,v))
    def visit(node,seen):
        for _rid,nxt in adj.get(node,[]):
            if nxt==target:return True
            if nxt not in seen and visit(nxt,seen|{nxt}):return True
        return False
    return any(path_exists_nonempty_cycle(records,chosen_ids,source)) if source==target else visit(source,{source})
def exhaustive_minimal_supports(records,source,target,*,max_records=MAX_RECORDS_DEFAULT):
    records=normalize_records(records)
    if len(records)>max_records:raise OverflowError("ENUMERATION_LIMIT")
    ids=tuple(records); valid=[]
    for size in range(1,len(ids)+1):
        for chosen in combinations(ids,size):
            chosen_set=frozenset(chosen)
            if any(old<chosen_set for old in valid):continue
            if path_exists(records,chosen,source,target):valid.append(chosen_set)
    return sorted([sorted(s) for s in valid])
def make_certificate(records,source,target,claimed_supports,*,rules="transitive_link_v1",domain_label="declared-finite-reference-domain",enumeration_complete=True):
    payload={"schema":SCHEMA,"domain_label":domain_label,"records":normalize_records(records),
             "records_sha256":digest(normalize_records(records)),
             "goal":{"source":source,"relation":"link","target":target},"rules":rules,
             "claimed_supports":sorted([sorted(list(s)) for s in claimed_supports]),
             "enumeration_complete":bool(enumeration_complete)}
    return {**payload,"certificate_sha256":digest(payload)}
def make_completeness_attestation(records,scope,issuer_key):
    normalized=normalize_records(records)
    statement={"schema":"task019-complete-index-attestation-v1","scope":scope,
               "records_sha256":digest(normalized),"record_count":len(normalized),
               "claim":"all_record_ids_in_declared_scope_listed"}
    return {**statement,"signature_hmac_sha256":hmac.new(issuer_key,canonical(statement),hashlib.sha256).hexdigest()}
def _unknown(reason):return {"status":"UNKNOWN","reason":reason,"scope":None,"supports":None}
def verify_certificate(cert,*,max_records=MAX_RECORDS_DEFAULT,trusted_issuer_key=None,require_trusted_attestation=False,access_budget_exhausted=False):
    if not isinstance(cert,dict):return _unknown("CERTIFICATE_MISSING_OR_INVALID")
    try:
        payload={k:v for k,v in cert.items() if k!="certificate_sha256"}
        if cert.get("schema")!=SCHEMA or not cert.get("domain_label"):return _unknown("SCOPE_UNCLEAR_OR_SCHEMA_UNSUPPORTED")
        if access_budget_exhausted:return _unknown("ACCESS_BUDGET_EXHAUSTED_BEFORE_DOMAIN_COMPLETENESS_ESTABLISHED")
        if cert.get("certificate_sha256")!=digest(payload):return _unknown("CERTIFICATE_HASH_MISMATCH")
        records=normalize_records(cert.get("records"))
        if cert.get("records_sha256")!=digest(records):return _unknown("DOMAIN_HASH_MISMATCH")
        if cert.get("rules") not in SUPPORTED_RULES:return _unknown("UNSUPPORTED_RULES")
        if cert.get("enumeration_complete") is not True:return _unknown("ENUMERATOR_INCOMPLETE_OR_STOPPED")
        if require_trusted_attestation:
            att=cert.get("completeness_attestation")
            if not isinstance(att,dict) or not trusted_issuer_key:return _unknown("TRUSTED_COMPLETENESS_ATTESTATION_UNAVAILABLE")
            statement={k:v for k,v in att.items() if k!="signature_hmac_sha256"}
            expected=hmac.new(trusted_issuer_key,canonical(statement),hashlib.sha256).hexdigest()
            if not hmac.compare_digest(expected,str(att.get("signature_hmac_sha256",""))):return _unknown("ATTESTATION_SIGNATURE_INVALID")
            if (statement.get("schema")!="task019-complete-index-attestation-v1" or
                statement.get("claim")!="all_record_ids_in_declared_scope_listed" or
                statement.get("scope")!=cert.get("domain_label") or
                statement.get("records_sha256")!=digest(records) or statement.get("record_count")!=len(records)):
                return _unknown("ATTESTATION_SCOPE_MISMATCH")
        if len(records)>max_records:return _unknown("ENUMERATION_LIMIT")
        goal=cert.get("goal")
        if not isinstance(goal,dict) or set(goal)!={"source","relation","target"} or goal.get("relation")!="link" or not goal.get("source") or not goal.get("target"):
            return _unknown("GOAL_SCOPE_UNSUPPORTED")
        claimed=cert.get("claimed_supports")
        if not isinstance(claimed,list):return _unknown("SUPPORT_FAMILY_MISSING")
        claims=[sorted(s) for s in claimed if isinstance(s,list) and all(isinstance(x,str) for x in s)]
        if len(claims)!=len(claimed) or any(len(s)!=len(set(s)) for s in claims):
            return {"status":"INCOMPLETE","reason":"INVALID_SUPPORT_ENCODING","scope":cert["domain_label"],"supports":None}
        if len({tuple(s) for s in claims})!=len(claims):
            return {"status":"INCOMPLETE","reason":"DUPLICATE_SUPPORT_SUBMITTED","scope":cert["domain_label"],"supports":None}
        for support in claims:
            if not support or not set(support)<=set(records):
                return {"status":"INCOMPLETE","reason":"INVALID_OR_EMPTY_SUPPORT","scope":cert["domain_label"],"supports":None}
        exact=exhaustive_minimal_supports(records,goal["source"],goal["target"],max_records=max_records)
        if sorted(claims)!=exact:return {"status":"INCOMPLETE","reason":"SUPPORT_FAMILY_MISMATCH","scope":cert["domain_label"],"supports":exact}
        return {"status":"COMPLETE","reason":"EXHAUSTIVE_WITHIN_DECLARED_FINITE_DOMAIN","scope":cert["domain_label"],
                "supports":exact,"world_complete":False,"world_completeness_note":"No claim about records outside the declared reference domain."}
    except (ValueError,TypeError,OverflowError,KeyError):return _unknown("VALIDATION_FAILED_OR_RESOURCE_LIMIT")

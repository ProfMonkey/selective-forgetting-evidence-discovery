import json
from evidence_platform.protocol_r3.core import digest

def valid_event_bytes():
    event={"seq":1,"phase":"acquisition","kind":"event","previous":"GENESIS"}
    event["hash"]=digest(event)
    return (json.dumps(event,sort_keys=True)+"\n").encode(),event["hash"]

def test_invariant_uses_actual_public_report_schema_and_submitted_negative_proofs():
    from scripts.boundary_v3_runtime_acceptance import invariant_for
    result=dict(metrics={'positive':{},'negative':{}},reliability={},submitted_proofs=[{'goals':[{'polarity':-1}]}],positive_claim_observed=False,observed_support_state='REFUTED',opened=1,retrieval_calls=1,source_metrics={})
    events=[{'kind':'retrieval','query':'A','ids':['m']},{'kind':'exposure','mid':'m'},{'kind':'phase1_sealed','candidates':['m']}]
    got=invariant_for(result,events)
    assert got['proofs']==result['submitted_proofs']
    assert got['observed_support_state']=='REFUTED' and got['opened_sequence']==['m']

def test_runtime_rejects_tampered_inputs_before_creating_run(tmp_path):
    import hashlib
    import pytest
    from scripts.boundary_v3_runtime_acceptance import validate_inputs
    (tmp_path/'TASKS.json').write_text('original tasks')
    (tmp_path/'development-0.sqlite').write_bytes(b'original database')
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    plan={'data_files':{'TASKS.json':digest(tmp_path/'TASKS.json')},'corpora':{'development-0':digest(tmp_path/'development-0.sqlite')}}
    validate_inputs(plan,tmp_path)
    (tmp_path/'development-0.sqlite').write_bytes(b'changed database')
    with pytest.raises(ValueError,match='CORPUS_HASH_MISMATCH'):validate_inputs(plan,tmp_path)
    (tmp_path/'TASKS.json').write_text('changed tasks')
    with pytest.raises(ValueError,match='DATA_FILE_HASH_MISMATCH'):validate_inputs(plan,tmp_path)

def test_final_integrity_detects_live_log_damage_after_initial_delivery(tmp_path):
    import hashlib
    import pytest
    from evidence_platform.protocol_r3.durable_delivery import commit_delivery
    from scripts.boundary_v3_runtime_acceptance import final_integrity
    log=tmp_path/'report.jsonl';raw,terminal_hash=valid_event_bytes();log.write_bytes(raw)
    h=hashlib.sha256(raw).hexdigest()
    commit_delivery(log,tmp_path/'report.json',{'log_sha256':h,'checkpoints':{'terminal':{'count':1,'hash':terminal_hash}}})
    row={'report':'report.json','log_sha256':h};final_integrity(tmp_path,[row])
    log.write_bytes(b'')
    with pytest.raises(ValueError,match='POST_RUN_DELIVERY_CHANGED'):final_integrity(tmp_path,[row])

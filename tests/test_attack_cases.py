from pathlib import Path
import pytest
from evidence_platform.contracts.constants import ProtocolError
from evidence_platform.contracts.schemas import MethodOutput
from evidence_platform.generator import generate,validate
from evidence_platform.index import build_index,DiskRetrievalIndex
from evidence_platform.storage import ShardedMemoryStore
from evidence_platform.contracts.access_protocol import AccessGate,IllegalAccess
from evidence_platform.util import read_json,atomic_json

def test_checkpoint_sequence_tamper(tmp_path):
    generate(tmp_path,1000000,stop_after_shards=1)
    p=tmp_path/'checkpoint.json';v=read_json(p);v['shards'][0]['memory_count']+=1;atomic_json(p,v)
    with pytest.raises(ProtocolError,match='CHECKPOINT_SEQUENCE'):generate(tmp_path,1000000,stop_after_shards=1)

def test_shard_path_traversal(tmp_path):
    generate(tmp_path,1000);p=tmp_path/'dataset_manifest.json';m=read_json(p);m['shards'][0]['filename']='../secret';atomic_json(p,m)
    with pytest.raises(ProtocolError):validate(tmp_path)

def test_index_independent_from_truth_and_gate_state_reset(tmp_path):
    generate(tmp_path,1000);build_index(tmp_path);index=DiskRetrievalIndex(tmp_path);store=ShardedMemoryStore(tmp_path)
    try:
        task=next(store.tasks('development'));hits=index.search(task.query_text,4)
        # Hidden truth edits cannot change an already-built text index's retrieval.
        original=(tmp_path/'truth.jsonl').read_bytes();(tmp_path/'truth.jsonl').write_text('altered hidden truth')
        assert hits==index.search(task.query_text,4)
        (tmp_path/'truth.jsonl').write_bytes(original)
        a=AccessGate(task.task_id,store,index,1,lambda _:None);b=AccessGate(task.task_id,store,index,1,lambda _:None)
        for gate in (a,b):
            h=gate.request(gate.token,'search',{'query':task.query_text,'limit':1})[0]
            gate.request(gate.token,'open',{'memory_id':h['memory_id']})
            assert gate.ledger.opened_unique_count==1
        assert a.opened is not b.opened
        with pytest.raises(IllegalAccess):a.audit(MethodOutput('wrong',[]))
        with pytest.raises(IllegalAccess):b.request(b.token,'read_truth',{})
    finally:index.close();store.close()

def test_static_guard_rejects_registered_field_override(tmp_path):
    from scripts.contract_lint import check
    (tmp_path/'bad.py').write_text('verification_success = True\n')
    assert check(tmp_path)

def test_human_audited_fixture():
    import json
    from evidence_platform.contracts.schemas import MemoryRecord,EvidenceEdge,HiddenTaskTruth
    from evidence_platform.verifier import entails,StructuralVerifier
    fixture=read_json('tests/fixtures/v02_manual.json')
    goals=[EvidenceEdge('',a,'link',b) for a,b in fixture['goals']]
    for case in fixture['cases']:
        records=[MemoryRecord(mid,'manual | '+json.dumps(fixture['facts'][mid])) for mid in case['ids']]
        assert entails(records,goals)==case['accepted']
        truth=HiddenTaskTruth('manual',[["a1","a2"],["b1","b2"],["same1","same2","alias"],["reverse1","reverse2"]],["a1","a2","b1","b2","same1","same2","alias","reverse1","reverse2"],["negative"],goals,True,{})
        verdict=StructuralVerifier().verify(records,truth)
        assert verdict.positive_support_exists==case['positive_support_exists']
        assert verdict.goal_denial_present==case['goal_denial_present']
        assert verdict.candidate_conflicted==case['candidate_conflicted']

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


def test_no_memory_body_read_for_rejected_or_duplicate_opens(tmp_path,monkeypatch):
    """Opening only consumes body I/O after authorization and budget checks."""
    from evidence_platform.contracts.access_protocol import BudgetExceeded
    generate(tmp_path/'ds',1000);build_index(tmp_path/'ds')
    store=ShardedMemoryStore(tmp_path/'ds');index=DiskRetrievalIndex(tmp_path/'ds')
    try:
        task=next(store.tasks('development'))
        hits=index.search(task.query_text,3)
        assert len(hits)>=2
        gate=AccessGate(task.task_id,store,index,1,lambda _:None)
        authorized=gate.request(gate.token,'search',{'query':task.query_text,'limit':3})
        assert len(authorized)>=2
        permitted={x['memory_id'] for x in authorized}
        outside=next(row[0] for row in store.db.execute('SELECT memory_id FROM locations') if row[0] not in permitted)
        real_get=store.get; reads=[]
        def counted_get(mid):
            reads.append(mid)
            return real_get(mid)
        monkeypatch.setattr(store,'get',counted_get)
        with pytest.raises(KeyError):gate.request(gate.token,'open',{'memory_id':'not_a_memory_id'})
        with pytest.raises(IllegalAccess):gate.request(gate.token,'open',{'memory_id':outside})
        assert reads==[]
        first=authorized[0]['memory_id'];second=authorized[1]['memory_id']
        gate.request(gate.token,'open',{'memory_id':first})
        gate.request(gate.token,'open',{'memory_id':first})
        with pytest.raises(BudgetExceeded):gate.request(gate.token,'open',{'memory_id':second})
        assert reads==[first]
        assert gate.ledger.opened_unique_count==1
        assert gate.ledger.invalid_id_count==1
        assert gate.ledger.unauthorized_id_count==1
        assert gate.ledger.duplicate_open_count==1
        assert gate.ledger.budget_rejection_count==1
    finally:
        index.close();store.close()


def test_generator_preserves_uncommitted_shards(tmp_path):
    from evidence_platform.generator import generate
    root=tmp_path/'interrupted'
    generate(root,1000000,stop_after_shards=1)
    orphan=root/'mem-000001.jsonl';orphan.write_bytes(b'FORENSIC EVIDENCE')
    with pytest.raises(ProtocolError,match='UNCOMMITTED_SHARD_EXISTS'):
        generate(root,1000000,stop_after_shards=1)
    assert orphan.read_bytes()==b'FORENSIC EVIDENCE'
    orphan.unlink()
    partial=root/'mem-000001.jsonl.tmp';partial.write_bytes(b'PARTIAL EVIDENCE')
    with pytest.raises(ProtocolError,match='PARTIAL_SHARD_EXISTS'):
        generate(root,1000000,stop_after_shards=1)
    assert partial.read_bytes()==b'PARTIAL EVIDENCE'


def test_atomic_sqlite_temp_file_reservation(tmp_path,monkeypatch):
    """A rival writer may create the temp DB between exists() and connect()."""
    from evidence_platform.storage import build_lookup
    from evidence_platform.index import build_index
    from pathlib import Path
    root=tmp_path/'dataset';generate(root,1000)
    # Force a stale exists() response, simulating an interleaving concurrent writer.
    old_exists=Path.exists
    monkeypatch.setattr(Path,'exists',lambda path:False if path.name in ('lookup.sqlite.tmp','retrieval.sqlite.tmp') else old_exists(path))
    lookup=root/'lookup.sqlite.tmp';lookup.write_bytes(b'RETAIN-LOOKUP')
    with pytest.raises(ProtocolError,match='PARTIAL_LOOKUP_EXISTS'):build_lookup(root)
    assert lookup.read_bytes()==b'RETAIN-LOOKUP'
    lookup.unlink();build_lookup(root)
    retrieval=root/'retrieval.sqlite.tmp';retrieval.write_bytes(b'RETAIN-INDEX')
    with pytest.raises(ProtocolError,match='PARTIAL_INDEX_EXISTS'):build_index(root)
    assert retrieval.read_bytes()==b'RETAIN-INDEX'

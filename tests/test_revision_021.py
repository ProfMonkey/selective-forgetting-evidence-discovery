import json
import os
import struct
import time
from pathlib import Path
import pytest
from evidence_platform.config import ExperimentConfig,freeze
from evidence_platform.contracts.constants import ProtocolError,MAX_MESSAGE_BYTES
from evidence_platform.contracts.schemas import MethodOutput,MethodIdentity
from evidence_platform.contracts.access_protocol import BudgetExceeded,ResourceLimit
from evidence_platform.generator import generate,validate,task_block
from evidence_platform.index import build_index,DiskRetrievalIndex
from evidence_platform.storage import ShardedMemoryStore
from evidence_platform.io_service import open_backends
from evidence_platform.execution import execute_task,run_experiment
from evidence_platform.reporting import report
from evidence_platform.replay import replay_verification
from evidence_platform.util import read_json,atomic_json,file_hash
from evidence_platform.verifier import StructuralVerifier
from evidence_platform.dataset_audit import measure_competition

class SlowSearch:
    def __init__(self,index):self.index=index
    def search(self,**kw):time.sleep(1.0);return self.index.search(**kw)
    def close(self):self.index.close()
class SlowRead:
    def __init__(self,store):self.store=store
    def get(self,mid):time.sleep(1.0);return self.store.get(mid)
    def close(self):self.store.close()
def slow_search_factory(root,protocol):
    store,index=open_backends(root,protocol);return store,SlowSearch(index)
def slow_read_factory(root,protocol):
    store,index=open_backends(root,protocol);return SlowRead(store),index
def slow_start_factory(root,protocol):
    time.sleep(1.0);return open_backends(root,protocol)

class ExactStub:
    def run(self,task,access,seed,k):
        mid=access.search(task.query_text,2)[0]['memory_id'];access.open(mid);access.submit([mid]);return MethodOutput(task.task_id,[mid])
class UncaughtBudgetStub:
    submit=True
    def run(self,task,access,seed,k):
        hits=access.search(task.query_text,2);mid=hits[0]['memory_id'];access.open(mid)
        if self.submit:access.submit([mid])
        access.open(hits[1]['memory_id']);raise AssertionError('unreachable')
class NoSubmissionStub(UncaughtBudgetStub):submit=False
class CaughtBudgetStub(UncaughtBudgetStub):
    def run(self,task,access,seed,k):
        try:super().run(task,access,seed,k)
        except BudgetExceeded:return MethodOutput(task.task_id,[])
class ExitAfterSubmissionStub(ExactStub):
    def run(self,*args):super().run(*args);os._exit(7)
class QueryLimitStub:
    def run(self,task,access,seed,k):
        access.search(task.query_text,1);access.search(task.query_text,1)
class CaughtQueryLimitStub:
    def run(self,task,access,seed,k):
        try:QueryLimitStub().run(task,access,seed,k)
        except ResourceLimit:return MethodOutput(task.task_id,[])
class PartialFrameStub:
    def run(self,task,access,seed,k):
        access.channel.sock.setblocking(True);access.channel.sock.sendall(struct.pack('!I',32)+b'{');time.sleep(2)
class OversizeFrameStub:
    def run(self,task,access,seed,k):
        access.channel.sock.setblocking(True);access.channel.sock.sendall(struct.pack('!I',MAX_MESSAGE_BYTES+1));time.sleep(2)
class OversizeOutputStub:
    def run(self,task,access,seed,k):return MethodOutput(task.task_id,['x'*100]*1000)
class BadJSONStub:
    def run(self,task,access,seed,k):
        access.channel.sock.setblocking(True);access.channel.sock.sendall(struct.pack('!I',1)+b'!');time.sleep(2)

@pytest.fixture
def ready(tmp_path):
    root=tmp_path/'datasets'/'1000';generate(root,1000);build_index(root)
    store=ShardedMemoryStore(root);index=DiskRetrievalIndex(root)
    yield root,store,index
    store.close();index.close()

def call(ready,**kw):
    _,store,index=ready;task=next(store.tasks('heldout_test'))
    return execute_task(task,store.truth(task.task_id),store,index,1,123,kw.pop('timeout_ms',3000),lambda _:None,**kw)

@pytest.mark.parametrize('factory',[slow_search_factory,slow_read_factory,slow_start_factory])
def test_deadline_interrupts_platform_io_and_startup(ready,factory):
    log=call(ready,backend_factory=factory,timeout_ms=350)
    assert log.status=='timeout' and log.timeout_ms==350
    assert log.phase_one_elapsed_ms<650 and log.elapsed_ms<1200
    assert log.elapsed_ms>=log.phase_one_elapsed_ms
    assert call(ready,method_factory=ExactStub).status=='completed'

@pytest.mark.parametrize('factory,status,candidates',[(ExactStub,'completed',1),(UncaughtBudgetStub,'budget_exhausted',1),(NoSubmissionStub,'budget_exhausted',0),(CaughtBudgetStub,'budget_exhausted',0),(ExitAfterSubmissionStub,'crash',1)])
def test_explicit_candidate_snapshot_survives_without_expansion(ready,factory,status,candidates):
    log=call(ready,method_factory=factory)
    assert log.status==status and len(log.candidate_memory_ids)==candidates
    assert log.ledger.opened_unique_count==1
    assert log.method_identity.name==factory.__name__
    if factory is ExactStub:assert log.ledger.budget_rejection_count==0

@pytest.mark.parametrize('factory',[QueryLimitStub,CaughtQueryLimitStub])
def test_query_limit_is_resource_not_illegal(ready,factory):
    log=call(ready,method_factory=factory,query_limit_count=1)
    assert log.status=='resource_limit' and log.ledger.retrieval_call_count==1
    assert not log.candidate_memory_ids

@pytest.mark.parametrize('factory,status',[(PartialFrameStub,'timeout'),(OversizeFrameStub,'resource_limit'),(OversizeOutputStub,'resource_limit'),(BadJSONStub,'illegal_access')])
def test_partial_large_and_bad_ipc_are_bounded(ready,factory,status):
    # A malformed frame must be classified by the transport, not mislabeled as
    # a timeout while a slower interpreter is still spawning its child. Keep
    # the short deadline only for the deliberately incomplete frame case.
    timeout_ms = 500 if factory is PartialFrameStub else 3000
    log=call(ready,method_factory=factory,timeout_ms=timeout_ms)
    assert log.status==status and log.elapsed_ms<1500

@pytest.mark.parametrize('kwargs,code',[({'method_name':'unknown'},'UNKNOWN_METHOD'),({'method_version':'bad'},'METHOD_VERSION'),({'method_parameters':{'bad':1}},'METHOD_PARAMETERS'),({'method_name':'TailAcceptanceStub','method_parameters':{'offset_count':True}},'SCHEMA_TYPE'),({'method_name':'TailAcceptanceStub','method_parameters':{'offset_count':1001}},'METHOD_PARAMETER_RANGE')])
def test_registry_rejects_invalid_config(kwargs,code):
    with pytest.raises(ProtocolError,match=code):ExperimentConfig('x',[1000],[1],[1],**kwargs)

def test_config_really_selects_different_stub_and_replay(ready,tmp_path):
    root,_,_=ready;outs=[]
    for name in ('DummySearchMethod','TailAcceptanceStub'):
        frozen=tmp_path/(name+'.json');freeze(ExperimentConfig('switch',[1000],[1],[1],method_name=name),frozen)
        out=run_experiment(frozen,root.parent,tmp_path/'runs');outs.append(out)
        rows=[json.loads(x) for x in (out/'tasks.jsonl').read_text().splitlines()]
        assert {r['method_identity']['name'] for r in rows}=={name}
        assert report(out)==read_json(out/'report.json')
        replay=replay_verification(out,root.parent)
        assert replay['all_matched'] and replay['supplemental_memory_read_count']==0
    a=[json.loads(x)['opened_memory_ids'] for x in (outs[0]/'tasks.jsonl').read_text().splitlines()]
    b=[json.loads(x)['opened_memory_ids'] for x in (outs[1]/'tasks.jsonl').read_text().splitlines()]
    assert a!=b
    # Update hashes too: a wrong conclusion must fail semantic reconstruction, not just checksum.
    out=outs[0];rows=[json.loads(x) for x in (out/'tasks.jsonl').read_text().splitlines()]
    rows[0]['verification']['verification_success']=not rows[0]['verification']['verification_success']
    rows[0]['raw_verification']['verification_success']=not rows[0]['raw_verification']['verification_success']
    (out/'tasks.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in rows))
    m=read_json(out/'run_manifest.json');m['environment']['tasks_sha256']=file_hash(out/'tasks.jsonl');atomic_json(out/'run_manifest.json',m)
    with pytest.raises(ProtocolError,match='LOG_CHECKPOINT_MISMATCH'):report(out)
    with pytest.raises(ProtocolError,match='REPLAY_VERIFICATION_MISMATCH'):replay_verification(out,root.parent)

def test_split_coverage_hops_and_nonmonotonic_meanings(ready):
    root,_,_=ready;a=read_json(root/'split_audit.json')
    assert all(set(c.values())=={1} for c in a['split_by_task_type'].values())
    assert not a['overlap_count'] and not a['evaluation_eligible'] and a['warnings']
    rows,tasks=task_block(0,20261020,'test-key-for-task-block-20261020-1234567890')
    for kind,hops,support,alias in [('multi_end',2,3,0),('alias',2,3,1),('reverse',2,2,0)]:
        truth=next(t.hidden for t in tasks if t.hidden.tags['interference']==kind)
        assert truth.tags['shortest_hop_count']==str(hops)
        assert truth.tags['minimal_support_count']==str(support)
        assert truth.tags['alias_evidence_count']==str(alias)
    truth=next(t.hidden for t in tasks if t.hidden.tags['interference']=='contradiction')
    def verdict(ids):return StructuralVerifier().verify([r for r in rows.values() if r.memory_id in ids],truth)
    assert truth.recoverable and truth.related_facts_conflicted and not truth.full_context_recoverable
    assert verdict(truth.gold_memory_ids).verification_success
    assert not verdict(truth.contradiction_memory_ids).positive_support_exists
    both=verdict(truth.gold_memory_ids+truth.contradiction_memory_ids)
    assert not both.verification_success and both.positive_support_exists and both.candidate_conflicted
    assert not verdict([]).verification_success

def test_evaluation_purpose_and_fixed_task_noise_competition(tmp_path):
    with pytest.raises(ProtocolError,match='EVALUATION_COVERAGE_LIMIT'):generate(tmp_path/'too-small',1000,purpose='method_evaluation')
    evaluation=tmp_path/'evaluation';generate(evaluation,10000,purpose='method_evaluation');validate(evaluation)
    assert read_json(evaluation/'split_audit.json')['evaluation_eligible']
    measurements=[];tasksets=[]
    for scale in (1000,10000):
        root=tmp_path/str(scale);generate(root,scale,generation_mode='controlled_noise');build_index(root)
        measurement=measure_competition(root);measurements.append(measurement)
        tasksets.append(read_json(root/'dataset_manifest.json')['task_splits'])
    assert tasksets[0]==tasksets[1]
    x=measurements[0]['public_endpoint_matching_record_counts'];y=measurements[1]['public_endpoint_matching_record_counts']
    assert x.keys()==y.keys() and all(y[k]>x[k] for k in x)

class ForgedIdentityStub:
    def run(self,task,access,seed,k):
        access.channel.send({'output':MethodOutput(task.task_id,[]).to_dict(),'method_identity':MethodIdentity('DummySearchMethod','fake',{}).to_dict(),'peak_memory_bytes':0})
        time.sleep(1)

def test_executed_identity_mismatch_rejected(ready):
    assert call(ready,method_factory=ForgedIdentityStub).status=='illegal_access'

def test_timeout_cleans_child_processes(ready):
    import multiprocessing as mp
    before={p.pid for p in mp.active_children()}
    log=call(ready,backend_factory=slow_read_factory,timeout_ms=350)
    assert log.status=='timeout'
    assert {p.pid for p in mp.active_children()}<=before

def test_split_entity_overlap_detected_from_actual_records(tmp_path):
    from evidence_platform.dataset_audit import audit_splits
    root=tmp_path/'leak';generate(root,1000)
    # Mutate two task instances and their actual records to share an entity across splits.
    truths=[json.loads(line) for line in (root/'truth.jsonl').read_text().splitlines()]
    tasks=[truths[0],truths[12]];replacements={}
    for truth in tasks:
        old=truth['goal_edges'][0]['subject'];replacements[old]='shared_leak_entity'
        truth['entity_ids']=['shared_leak_entity' if e==old else e for e in truth['entity_ids']]
    (root/'truth.jsonl').write_text(''.join(json.dumps(t)+'\n' for t in truths))
    for p in root.glob('mem-*.jsonl'):
        s=p.read_text()
        for a,b in replacements.items():s=s.replace(a,b)
        p.write_text(s)
    audit=audit_splits(root)
    assert audit['cross_split_overlap_by_kind']['entity']>=1

def test_run_finalization_rejects_lost_persisted_tail(ready,tmp_path,monkeypatch):
    import evidence_platform.execution as execution
    original=execution.os.fsync;damaged=False
    def fsync_then_truncate(fd):
        nonlocal damaged
        original(fd)
        if damaged:return
        target=tmp_path/'runs'
        if not target.exists():return
        for p in target.glob('*/tasks.jsonl'):
            if p.stat().st_size:
                lines=p.read_bytes().splitlines(keepends=True)
                p.write_bytes(b''.join(lines[:-1]));damaged=True;return
    monkeypatch.setattr(execution.os,'fsync',fsync_then_truncate)
    root,_,_=ready;frozen=tmp_path/'f.json';freeze(ExperimentConfig('commit',[1000],[1],[1]),frozen)
    with pytest.raises(ProtocolError,match='LOG_COMMIT_SIZE'):run_experiment(frozen,root.parent,tmp_path/'runs')
    manifest=read_json(next((tmp_path/'runs').glob('*/run_manifest.json')))
    assert manifest['status']=='incomplete' and manifest['actual_task_count']<manifest['expected_task_count'] and manifest['environment']['log_commit_error']=='LOG_COMMIT_SIZE'

def test_frozen_mode_cannot_silently_switch_dataset(ready,tmp_path):
    root,_,_=ready;frozen=tmp_path/'wrong-mode.json'
    freeze(ExperimentConfig('mode',[1000],[1],[1],dataset_mode='controlled_noise'),frozen)
    with pytest.raises(ProtocolError,match='DATASET_MODE_MISMATCH'):run_experiment(frozen,root.parent,tmp_path/'runs')


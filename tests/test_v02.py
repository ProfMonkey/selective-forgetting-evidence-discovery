import itertools
import json
import time
from pathlib import Path
import pytest
from evidence_platform.contracts.schemas import *
from evidence_platform.contracts.constants import ProtocolError,VERSIONS,Status
from evidence_platform.contracts.access_protocol import AccessGate,BudgetExceeded,IllegalAccess
from evidence_platform.contracts.metric_definitions import evidence_recall
from evidence_platform.generator import generate,validate,task_block,plan,entity_id
from evidence_platform.storage import ShardedMemoryStore
from evidence_platform.index import build_index,DiskRetrievalIndex
from evidence_platform.verifier import StructuralVerifier,entails
from evidence_platform.execution import execute_task,run_experiment
from evidence_platform.config import ExperimentConfig,freeze,load_frozen
from evidence_platform.reporting import report
from evidence_platform.util import read_json,file_hash,canonical

@pytest.fixture
def dataset(tmp_path):
    root=tmp_path/'1000';generate(root,1000);build_index(root)
    store=ShardedMemoryStore(root);index=DiskRetrievalIndex(root)
    yield root,store,index
    index.close();store.close()

class CrashMethod:
    def run(self,*args):raise RuntimeError('fixture_crash')
class TimeoutMethod:
    def run(self,*args):
        while True:pass
class IllegalMethod:
    def run(self,task,access,seed,budget):
        return MethodOutput(task.task_id,['unopened'])
class ForgedMethod:
    def run(self,task,access,seed,budget):
        access.token='forged';access.search('x',1)
class BudgetMethod:
    def run(self,task,access,seed,budget):
        hits=access.search(task.query_text,10)
        for hit in hits:access.open(hit['memory_id'])
        return MethodOutput(task.task_id,[])
class DuplicateMethod:
    def run(self,task,access,seed,budget):
        mid=access.search(task.query_text,1)[0]['memory_id'];access.open(mid);access.open(mid)
        return MethodOutput(task.task_id,[mid,mid])

@pytest.mark.parametrize('payload',[{'memory_id':'m','text':'x','schema_version':'old'},{'memory_id':'m','text':1},{'memory_id':'m','text':'x','gold':[]},{'memory_id':'','text':'x'}])
def test_schema_rejects(payload):
    with pytest.raises(ProtocolError):MemoryRecord.from_dict(payload)

def test_models_roundtrip():
    _,tasks=task_block(0,123,'test-key-for-task-block-12345678901234567890')
    for task in tasks:assert Task.from_dict(task.to_dict())==task
    assert set(PublicTaskView('a','b').to_dict())=={'schema_version','task_id','query_text'}
    with pytest.raises(ProtocolError):BudgetLedger(-1)
    with pytest.raises(ProtocolError):IndexProtocol(visible_fields=['text'])

def test_gate_accounting_and_authorization(dataset):
    _,store,index=dataset;task=next(store.tasks('development'));events=[]
    gate=AccessGate(task.task_id,store,index,1,events.append)
    hits=gate.request(gate.token,'search',dict(query=task.query_text,limit=10,offset=0))
    mid=hits[0]['memory_id'];gate.request(gate.token,'open',{'memory_id':mid})
    assert not gate.denied
    gate.request(gate.token,'open',{'memory_id':mid})
    assert gate.ledger.opened_unique_count==1 and gate.ledger.duplicate_open_count==1
    with pytest.raises(BudgetExceeded):gate.request(gate.token,'open',{'memory_id':hits[1]['memory_id']})
    assert gate.denied and gate.ledger.opened_unique_count==1
    with pytest.raises(KeyError):gate.request(gate.token,'open',{'memory_id':'bad'})
    assert gate.ledger.invalid_id_count==1
    any_other=next(x for x in store.db.execute('SELECT memory_id FROM locations') if x[0] not in gate.authorized)[0]
    with pytest.raises(IllegalAccess):gate.request(gate.token,'open',{'memory_id':any_other})
    assert gate.ledger.unauthorized_id_count==1
    assert gate.ledger.opened_unique_count==1
    assert len(events)==gate.sequence_count

def test_capability_run_scope_and_query_limits(dataset):
    _,store,index=dataset;task=next(store.tasks('development'))
    a=AccessGate(task.task_id,store,index,1,lambda _:None);b=AccessGate(task.task_id,store,index,1,lambda _:None)
    with pytest.raises(IllegalAccess):b.request(a.token,'search',dict(query='x',limit=1))
    for limit,offset in [(101,0),(1,1001),(-1,0),(True,0)]:
        with pytest.raises(ProtocolError):index.search('x',limit,offset)
    assert all(set(h)=={'memory_id','retrieval_score'} for h in index.search(task.query_text,10))
    assert index.search(task.query_text,10)==index.search(task.query_text,10)

def test_recall_is_opened_not_submitted():
    _,tasks=task_block(0,123,'test-key-for-task-block-12345678901234567890');t=tasks[0].hidden
    assert evidence_recall(t.gold_memory_ids,t,'completed')==1
    assert not StructuralVerifier().verify([],t).verification_success
    assert evidence_recall([],tasks[5].hidden,'completed') is None
    assert evidence_recall(t.gold_memory_ids,t,'crash')==0

@pytest.mark.parametrize('kind',list(range(12)))
def test_exhaustive_small_template_truth(kind):
    rows,tasks=task_block(0,123,'test-key-for-task-block-12345678901234567890');t=tasks[kind].hidden
    # Enumerate every subset of that task's gold, blockers and local distractors.
    local=[r for r in rows.values() if r.memory_id in t.related_memory_ids]
    actual=[]
    for count in range(len(local)+1):
        for subset in itertools.combinations(local,count):
            ids={r.memory_id for r in subset}
            if any(p<=ids for p in actual):continue
            if entails(subset,t.goal_edges):actual.append(ids)
    assert {frozenset(s) for s in actual}=={frozenset(s) for s in t.supports}
    for support in t.supports:
        records=[r for r in rows.values() if r.memory_id in support]
        assert StructuralVerifier().verify(records,t).verification_success
    if t.contradiction_memory_ids:
        records=[r for r in rows.values() if r.memory_id in set(t.gold_memory_ids+t.contradiction_memory_ids)]
        verdict=StructuralVerifier().verify(records,t)
        assert verdict.complete_evidence_coverage and not verdict.verification_success

def test_public_entity_ids_do_not_reveal_hidden_family_or_role():
    rows,tasks=task_block(0,123,'test-key-for-task-block-12345678901234567890')
    alias=next(t for t in tasks if t.hidden.tags['interference']=='alias')
    endpoints={e for goal in alias.hidden.goal_edges for e in (goal.subject,goal.object)}
    bridge=next(r for r in rows.values() if r.memory_id in alias.hidden.related_memory_ids and '"alias"' in r.text)
    # The old format was e_<same-family-token>_<role>.  New IDs have one opaque
    # component, so stripping after the final underscore yields only the generic
    # prefix and cannot name a hidden bridge.
    assert all(entity.count('_')==1 for entity in alias.hidden.entity_ids)
    assert alias.hidden.instance_family_id not in alias.public.query_text
    assert not any(endpoint in bridge.text for endpoint in endpoints)

def test_public_seed_cannot_reconstruct_private_keyed_entity_ids(tmp_path):
    key='private-reproduction-key-123456789012345678901234567890'
    root=tmp_path/'dataset';generate(root,1000,seed=73,identifier_key=key)
    public=json.loads((root/'tasks.jsonl').read_text().splitlines()[0])['public']['query_text']
    endpoint=next(token for token in public.split() if token.startswith('e_'))
    # The old v0.2.3 construction let this exact enumeration recover the role.
    assert endpoint not in {entity_id(str(73),task,role) for task in range(36) for role in range(5)}
    manifest=read_json(root/'dataset_manifest.json')
    assert key not in json.dumps(manifest)
    assert manifest['independent_variables']['private_identifier_key_commitment'] != key
    same=tmp_path/'same';generate(same,1000,seed=73,identifier_key=key)
    assert file_hash(root/'dataset_manifest.json')==file_hash(same/'dataset_manifest.json')
    different=tmp_path/'different';generate(different,1000,seed=73,identifier_key='other-private-key-123456789012345678901234567890')
    assert file_hash(root/'tasks.jsonl')!=file_hash(different/'tasks.jsonl')

@pytest.mark.parametrize('target',[1000000,10000000])
def test_resume_at_s4_s5_plan_size(tmp_path,target):
    # Actual target plan, first 2 shards only; compare with uninterrupted identical prefix.
    a=tmp_path/'a';b=tmp_path/'b'
    key='test-key-for-prefix-123456789012345678901234567890'
    generate(a,target,stop_after_shards=1,identifier_key=key);generate(a,target,stop_after_shards=1,identifier_key=key)
    generate(b,target,stop_after_shards=2,identifier_key=key)
    assert read_json(a/'checkpoint.json')==read_json(b/'checkpoint.json')
    for name in ('mem-000000.jsonl','mem-000001.jsonl'):assert file_hash(a/name)==file_hash(b/name)
    assert plan(target)['memory_count']==target

def test_complete_resume_no_gaps_and_nesting(tmp_path):
    a=tmp_path/'a';b=tmp_path/'b';c=tmp_path/'c'
    key='test-key-for-nesting-123456789012345678901234567890'
    generate(a,1000,stop_after_shards=2,identifier_key=key);generate(a,1000,identifier_key=key);generate(b,1000,identifier_key=key)
    assert validate(a)==validate(b)
    assert file_hash(a/'dataset_manifest.json')==file_hash(b/'dataset_manifest.json')
    generate(c,10000,identifier_key=key)
    assert (a/'mem-000000.jsonl').read_bytes()==(c/'mem-000000.jsonl').read_bytes()
    with pytest.raises(ProtocolError):generate(a,1000,seed=1)
    state=read_json(a/'checkpoint.json');state['versions']['generator']='old'
    (a/'checkpoint.json').write_bytes(canonical(state))
    with pytest.raises(ProtocolError):generate(a,1000)

@pytest.mark.parametrize('filename',['mem-000000.jsonl','truth.jsonl','tasks.jsonl','dataset_manifest.json','retrieval.sqlite','lookup.sqlite'])
def test_tamper_fails(dataset,filename):
    root,_,_=dataset;p=root/filename
    if filename=='dataset_manifest.json':
        m=read_json(p);m['memory_count']+=1;p.write_bytes(canonical(m))
    else:
        with p.open('ab') as f:f.write(b'\nTAMPER')
    with pytest.raises((ProtocolError,json.JSONDecodeError)):
        if filename.endswith('.sqlite'):DiskRetrievalIndex(root)
        else:validate(root)

@pytest.mark.parametrize('factory,status',[(CrashMethod,'crash'),(TimeoutMethod,'timeout'),(IllegalMethod,'illegal_access'),(ForgedMethod,'illegal_access'),(BudgetMethod,'budget_exhausted'),(DuplicateMethod,'completed')])
def test_worker_exceptions_isolated(dataset,factory,status):
    _,store,index=dataset;task=next(store.tasks('heldout_test'));truth=store.truth(task.task_id);events=[]
    log=execute_task(task,truth,store,index,1,123,200 if factory is TimeoutMethod else 5000,events.append,method_factory=factory)
    assert log.status==status
    assert log.ledger.opened_unique_count<=1
    assert TaskRunLog.from_dict(log.to_dict())==log
    if factory is DuplicateMethod:
        assert log.ledger.duplicate_open_count==1 and len(log.candidate_memory_ids)==1 and len(log.raw_candidate_memory_ids)==2
    if status in ('crash','timeout','illegal_access'):assert not log.verification.verification_success

def test_freeze_tamper(dataset,tmp_path):
    f=tmp_path/'frozen.json';freeze(ExperimentConfig('x',[1000],[1],[123]),f)
    assert load_frozen(f)[0].experiment_id=='x'
    with pytest.raises(FileExistsError):freeze(ExperimentConfig('x',[1000],[1],[123]),f)
    v=read_json(f);v['config']['open_budgets']=[100];f.write_bytes(canonical(v))
    with pytest.raises(ProtocolError):load_frozen(f)

def test_end_to_end_and_recompute(dataset,tmp_path):
    root,_,_=dataset;f=tmp_path/'frozen.json';freeze(ExperimentConfig('x',[1000],[0,2],[123,456]),f)
    out=run_experiment(f,root.parent,tmp_path/'runs');before=read_json(out/'report.json')
    assert before==report(out)
    assert before['task_count']==48
    manifest=RunManifest.from_dict(read_json(out/'run_manifest.json'))
    assert manifest.isolation_level=='cooperative_subprocess' and not manifest.security_acceptance
    lines=(out/'tasks.jsonl').read_text().splitlines()
    with (out/'tasks.jsonl').open('a') as s:s.write(lines[0]+'\n')
    with pytest.raises(ProtocolError):report(out)

def test_method_contract_lint():
    from scripts.contract_lint import check
    assert check(Path('src/evidence_platform/methods'))==[]


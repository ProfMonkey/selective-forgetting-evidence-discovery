from __future__ import annotations
from functools import lru_cache
from dataclasses import dataclass, field, fields, asdict
from typing import get_type_hints, get_origin, get_args, Union
from types import UnionType
from .constants import VERSIONS, Status, ProtocolError

@lru_cache(maxsize=None)
def _hints(cls):
    return get_type_hints(cls)

def _check(value, hint):
    origin, args = get_origin(hint), get_args(hint)
    if origin in (Union, UnionType): return any(_check(value, h) for h in args)
    if origin is list: return type(value) is list and all(_check(x, args[0]) for x in value)
    if origin is dict: return type(value) is dict and all(_check(k,args[0]) and _check(v,args[1]) for k,v in value.items())
    if hint is float: return type(value) in (int,float) and value == value and abs(value) != float('inf')
    if hint is type(None): return value is None
    return isinstance(value,hint) if isinstance(hint,type) and issubclass(hint,Model) else type(value) is hint

@dataclass(kw_only=True)
class Model:
    schema_version: str = VERSIONS['schema']
    def __post_init__(self):
        if self.schema_version != VERSIONS['schema']: raise ProtocolError('SCHEMA_VERSION')
        for name,hint in _hints(type(self)).items():
            if not _check(getattr(self,name),hint): raise ProtocolError(f'SCHEMA_TYPE:{name}')
            if name.endswith(('_count','_ms','_bytes')) and getattr(self,name) < 0: raise ProtocolError(f'NEGATIVE:{name}')
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, data):
        if type(data) is not dict or set(data)-{f.name for f in fields(cls)}: raise ProtocolError('SCHEMA_FIELDS')
        values = dict(data)
        for name,hint in _hints(cls).items():
            if name in values and isinstance(hint,type) and issubclass(hint,Model): values[name]=hint.from_dict(values[name])
            if name in values and get_origin(hint) is list:
                h=get_args(hint)[0]
                if isinstance(h,type) and issubclass(h,Model): values[name]=[h.from_dict(x) for x in values[name]]
        try: return cls(**values)
        except TypeError as e: raise ProtocolError('SCHEMA_REQUIRED') from e

@dataclass
class MemoryRecord(Model):
    memory_id: str
    text: str
    def __post_init__(self):
        super().__post_init__()
        if not self.memory_id or not self.text: raise ProtocolError('EMPTY_MEMORY')
@dataclass
class PublicTaskView(Model):
    task_id: str
    query_text: str
@dataclass
class EvidenceEdge(Model):
    memory_id: str
    subject: str
    relation: str
    object: str
@dataclass
class HiddenTaskTruth(Model):
    task_id: str
    supports: list[list[str]]
    gold_memory_ids: list[str]
    contradiction_memory_ids: list[str]
    goal_edges: list[EvidenceEdge]
    recoverable: bool
    tags: dict[str,str]
    related_memory_ids: list[str] = field(default_factory=list)
    entity_ids: list[str] = field(default_factory=list)
    instance_family_id: str = ''
    related_facts_conflicted: bool = False
    full_context_recoverable: bool = False
    def __post_init__(self):
        super().__post_init__()
        # A task without a recovery target makes conjunction checks vacuously true.
        # Reject it at the shared truth boundary rather than relying on every caller.
        if not self.goal_edges:
            raise ProtocolError('EMPTY_GOALS')
        if any(not edge.subject or not edge.object or edge.relation != 'link' for edge in self.goal_edges):
            raise ProtocolError('INVALID_GOAL_EDGE')
@dataclass
class Task(Model):
    public: PublicTaskView
    hidden: HiddenTaskTruth
    split: str
@dataclass
class Shard(Model):
    filename: str
    sha256: str
    memory_count: int
    shard_seed: int
@dataclass
class DatasetManifest(Model):
    versions: dict[str,str]
    memory_count: int
    task_count: int
    seed: int
    shard_size_count: int
    shards: list[Shard]
    task_files: dict[str,str]
    task_splits: dict[str,list[str]]
    independent_variables: dict[str,str]
    truth_scope: str
    config_sha256: str
    generation_mode: str = 'throughput'
    purpose: str = 'interface_acceptance'
    split_audit_sha256: str = ''
@dataclass
class IndexProtocol(Model):
    visible_fields: list[str] = field(default_factory=lambda:['memory_id','retrieval_score'])
    max_page_count: int = 100
    max_offset_count: int = 1000
    model_allowed: bool = False
    version: str = VERSIONS['index']
    def __post_init__(self):
        super().__post_init__()
        if self.visible_fields != ['memory_id','retrieval_score'] or self.model_allowed or self.version != VERSIONS['index']: raise ProtocolError('INDEX_PROTOCOL')
@dataclass
class BudgetLedger(Model):
    open_budget_count: int
    opened_unique_count: int = 0
    duplicate_open_count: int = 0
    invalid_id_count: int = 0
    unauthorized_id_count: int = 0
    budget_rejection_count: int = 0
    retrieval_call_count: int = 0
    returned_candidate_count: int = 0
@dataclass
class AccessEvent(Model):
    task_id: str
    sequence_count: int
    event_type: str
    payload: dict[str,str]
@dataclass
class MethodOutput(Model):
    task_id: str
    candidate_memory_ids: list[str]
    method_status: str = 'completed'
    search_diagnostics: dict[str,str] = field(default_factory=dict)
@dataclass
class VerificationResult(Model):
    verification_success: bool
    complete_evidence_coverage: bool
    reason: str
    positive_support_exists: bool = False
    candidate_conflicted: bool = False
    goal_denial_present: bool = False
@dataclass
class MethodIdentity(Model):
    name: str
    version: str
    parameters: dict[str,int]
@dataclass
class TaskRunLog(Model):
    task_id: str
    dataset_scale_count: int
    seed: int
    open_budget_count: int
    status: str
    opened_memory_ids: list[str]
    candidate_memory_ids: list[str]
    raw_candidate_memory_ids: list[str]
    evidence_recall_at_k: float | None
    verification: VerificationResult
    ledger: BudgetLedger
    elapsed_ms: float
    worker_peak_memory_bytes: int
    tags: dict[str,str]
    recoverable: bool
    error_code: str
    hidden_truth: HiddenTaskTruth
    method_identity: MethodIdentity = field(default_factory=lambda:MethodIdentity('DummySearchMethod','1.0.0',{}))
    timeout_ms: int = 5000
    cleanup_elapsed_ms: float = 0.0
    phase_one_elapsed_ms: float = 0.0
    verification_elapsed_ms: float = 0.0
    candidate_evidence: list[MemoryRecord] = field(default_factory=list)
    raw_verification: VerificationResult = field(default_factory=lambda:VerificationResult(False,False,'uncomputed'))
    # P: ordered first occurrence of every memory ID returned by legal search calls.
    # None is accepted only when reading a legacy v0.2.4 log.
    retrieved_memory_ids: list[str] | None = None
    submitted_candidate_recall: float | None = None
    submitted_candidate_precision: float | None = None
    complete_support_set_recall: float | None = None
    search_diagnostics: dict[str,str] = field(default_factory=dict)
    def __post_init__(self):
        super().__post_init__()
        if self.status not in {s.value for s in Status}: raise ProtocolError('STATUS')
        if len(set(self.opened_memory_ids)) != self.ledger.opened_unique_count: raise ProtocolError('LEDGER_COUNT')
        if self.ledger.open_budget_count != self.open_budget_count: raise ProtocolError('LEDGER_BUDGET')
        if self.ledger.opened_unique_count > self.open_budget_count: raise ProtocolError('OPEN_BUDGET_EXCEEDED')
        if not set(self.candidate_memory_ids) <= set(self.opened_memory_ids): raise ProtocolError('UNOPENED_CANDIDATE')
        if len(set(self.candidate_memory_ids)) != len(self.candidate_memory_ids): raise ProtocolError('DUPLICATE_CANDIDATE')
        if self.retrieved_memory_ids is not None:
            if len(set(self.retrieved_memory_ids)) != len(self.retrieved_memory_ids): raise ProtocolError('DUPLICATE_RETRIEVED')
            if not set(self.opened_memory_ids) <= set(self.retrieved_memory_ids): raise ProtocolError('OPEN_NOT_RETRIEVED')
@dataclass
class RunManifest(Model):
    run_id: str
    config_sha256: str
    versions: dict[str,str]
    git_commit: str
    source_sha256: str
    environment: dict[str,str]
    dataset_sha256: dict[str,str]
    index_costs: dict[str,str]
    started_utc: str
    ended_utc: str
    status: str
    isolation_level: str
    security_acceptance: bool
    expected_task_count: int
    actual_task_count: int
    method_identity: MethodIdentity = field(default_factory=lambda:MethodIdentity('DummySearchMethod','1.0.0',{}))


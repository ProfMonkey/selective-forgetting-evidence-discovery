"""Reconcile streaming event facts against task ledgers, one task at a time."""
import ast
import hashlib
import json
from .contracts.schemas import AccessEvent,TaskRunLog
from .contracts.constants import ProtocolError

def audit_log_checkpoint(folder):
    """Verify the durable per-line chain and byte counts before reporting."""
    checkpoint_path=folder/'log_checkpoint.json'
    if not checkpoint_path.exists(): raise ProtocolError('MISSING_LOG_CHECKPOINT')
    checkpoint=json.loads(checkpoint_path.read_text(encoding='utf-8'))
    expected_fields={'committed_task_count','tasks_bytes','events_bytes',
                     'tasks_chain_sha256','events_chain_sha256','last_task_id'}
    if set(checkpoint)!=expected_fields: raise ProtocolError('LOG_CHECKPOINT_FIELDS')
    def chain(name):
        value='';count=0;last_line=None
        with (folder/name).open('rb') as stream:
            for line in stream:
                value=hashlib.sha256((value+hashlib.sha256(line).hexdigest()).encode()).hexdigest()
                count+=1;last_line=line
        return count,(folder/name).stat().st_size,value,last_line
    task_count,task_bytes,task_chain,last_task_line=chain('tasks.jsonl')
    event_count,event_bytes,event_chain,_=chain('events.jsonl')
    last_task_id=json.loads(last_task_line)['task_id'] if last_task_line is not None else None
    if checkpoint.get('committed_task_count')!=task_count or checkpoint.get('tasks_bytes')!=task_bytes or checkpoint.get('events_bytes')!=event_bytes or checkpoint.get('tasks_chain_sha256')!=task_chain or checkpoint.get('events_chain_sha256')!=event_chain or checkpoint.get('last_task_id')!=last_task_id:raise ProtocolError('LOG_CHECKPOINT_MISMATCH')
    return {'task_count':task_count,'event_count':event_count}

def audit_run(folder):
    count=0
    with (folder/'events.jsonl').open(encoding='utf-8') as events,(folder/'tasks.jsonl').open(encoding='utf-8') as logs:
        for line in logs:
            task=TaskRunLog.from_dict(json.loads(line));opened=set();retrieved=[];retrieved_set=set();candidates=[];counters=dict.fromkeys(('duplicate_open_count','invalid_id_count','unauthorized_id_count','budget_rejection_count','retrieval_call_count','returned_candidate_count'),0)
            sequence=0
            while True:
                event_line=events.readline()
                if not event_line:raise ProtocolError('MISSING_TASK_EVENTS')
                value=json.loads(event_line)
                key=(value.pop('dataset_scale_count'),value.pop('open_budget_count'),value.pop('seed'))
                if key!=(task.dataset_scale_count,task.open_budget_count,task.seed):raise ProtocolError('EVENT_COMBINATION')
                event=AccessEvent.from_dict(value);sequence+=1
                if event.task_id!=task.task_id or event.sequence_count!=sequence:raise ProtocolError('EVENT_SEQUENCE')
                kind=event.event_type
                if kind=='legal_open':
                    mid=event.payload['memory_id']
                    if mid in opened:raise ProtocolError('DOUBLE_CHARGE')
                    if mid not in retrieved_set:raise ProtocolError('OPEN_BEFORE_RETRIEVAL')
                    opened.add(mid)
                if kind=='duplicate_open':counters['duplicate_open_count']+=1
                if kind=='invalid_id':counters['invalid_id_count']+=1
                if kind=='illegal_access' and event.payload['error_code']=='UNAUTHORIZED_ID':counters['unauthorized_id_count']+=1
                if kind=='budget_rejection':counters['budget_rejection_count']+=1
                if kind=='retrieval_request':counters['retrieval_call_count']+=1
                if kind=='retrieval':
                    hits=ast.literal_eval(event.payload['returned_candidates'])
                    counters['returned_candidate_count']+=len(hits)
                    for hit in hits:
                        mid=hit['memory_id']
                        if mid not in retrieved_set:
                            retrieved_set.add(mid);retrieved.append(mid)
                if kind=='candidate_submission':
                    candidates=ast.literal_eval(event.payload['candidate_memory_ids'])
                    if not set(candidates)<=opened:raise ProtocolError('SUBMISSION_BEFORE_OPEN')
                if kind=='task_start':
                    if ast.literal_eval(event.payload['method_identity'])!=task.method_identity.to_dict():raise ProtocolError('EVENT_METHOD_IDENTITY')
                if kind=='task_end':
                    if event.payload['status']!=task.status:raise ProtocolError('EVENT_STATUS')
                    break
            if task.retrieved_memory_ids is not None and retrieved!=task.retrieved_memory_ids:raise ProtocolError('RETRIEVED_RECONCILIATION')
            if candidates!=task.candidate_memory_ids:raise ProtocolError('CANDIDATE_RECONCILIATION')
            if opened!=set(task.opened_memory_ids):raise ProtocolError('OPENED_RECONCILIATION')
            if task.ledger.open_budget_count!=task.open_budget_count:raise ProtocolError('LEDGER_BUDGET')
            if len(opened)>task.open_budget_count:raise ProtocolError('OPEN_BUDGET_EXCEEDED')
            for name,v in counters.items():
                if getattr(task.ledger,name)!=v:raise ProtocolError('LEDGER_RECONCILIATION:'+name)
            count+=1
        if events.readline():raise ProtocolError('EXTRA_EVENTS')
    return count


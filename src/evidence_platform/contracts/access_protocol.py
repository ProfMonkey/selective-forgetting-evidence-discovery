"""Only authority for access accounting and submission auditing."""
import secrets
import time
from .schemas import BudgetLedger,AccessEvent,MethodOutput
from .constants import ProtocolError
class BudgetExceeded(RuntimeError): pass
class IllegalAccess(RuntimeError): pass
class ResourceLimit(RuntimeError): pass

class AccessGate:
    def __init__(self,task_id,store,index,open_budget_count,event_sink,query_limit_count=100):
        self.started_at=time.monotonic();self.task_id=task_id;self.store=store;self.index=index;self.ledger=BudgetLedger(open_budget_count)
        self.opened={};self.authorized=set();self.retrieved_memory_ids=[];self.token=secrets.token_hex(32);self.sink=event_sink
        self.query_limit_count=query_limit_count;self.sequence_count=0;self.illegal=False;self.denied=False;self.resource_limited=False;self.candidates=[];self.raw_candidates=[]
    def event(self,event_type,**payload):
        self.sequence_count+=1
        payload['observed_elapsed_ms']=(time.monotonic()-self.started_at)*1000
        self.sink(AccessEvent(self.task_id,self.sequence_count,event_type,{k:str(v) for k,v in payload.items()}).to_dict())
    def reject(self,code):
        self.illegal=True;self.event('illegal_access',error_code=code);raise IllegalAccess(code)
    def request(self,token,operation,args):
        if token!=self.token:self.reject('CAPABILITY_TOKEN')
        if operation=='trace':
            if len(str(args))>12000:self.reject('TRACE_SIZE')
            self.event('method_trace',**args);return None
        if operation=='search':
            if self.ledger.retrieval_call_count>=self.query_limit_count:
                self.resource_limited=True;self.event('resource_limit',error_code='QUERY_CALL_LIMIT');raise ResourceLimit('QUERY_CALL_LIMIT')
            self.ledger.retrieval_call_count+=1;self.event('retrieval_request',arguments=args)
            try:hits=self.index.search(**args)
            except (TypeError,ProtocolError):self.reject('QUERY_ARGUMENTS')
            for hit in hits:
                memory_id=hit['memory_id']
                if memory_id not in self.authorized:
                    self.authorized.add(memory_id);self.retrieved_memory_ids.append(memory_id)
            self.ledger.returned_candidate_count+=len(hits)
            self.event('retrieval',arguments=args,returned_candidates=hits,visible_fields=self.index.protocol.visible_fields)
            return hits
        if operation=='open':
            if set(args)!={'memory_id'} or type(args['memory_id']) is not str:self.reject('OPEN_ARGUMENTS')
            mid=args['memory_id']
            # Preserve the protocol's nonexistent-ID vs. unauthorized-ID
            # distinction without reading the body. A rejected or over-budget
            # request must not trigger the physical get operation.
            if mid not in self.authorized:
                if not self.store.has(mid):
                    self.ledger.invalid_id_count+=1;self.event('invalid_id',memory_id=mid);raise KeyError(mid)
                self.ledger.unauthorized_id_count+=1;self.reject('UNAUTHORIZED_ID')
            if mid in self.opened:
                self.ledger.duplicate_open_count+=1;self.event('duplicate_open',memory_id=mid);return self.opened[mid].to_dict()
            if self.ledger.opened_unique_count==self.ledger.open_budget_count:
                self.ledger.budget_rejection_count+=1;self.denied=True;self.event('budget_rejection',memory_id=mid);raise BudgetExceeded()
            try: row=self.store.get(mid)
            except KeyError:
                self.ledger.invalid_id_count+=1;self.event('invalid_id',memory_id=mid);raise KeyError(mid)
            self.opened[mid]=row;self.ledger.opened_unique_count+=1;self.event('legal_open',memory_id=mid)
            return row.to_dict()
        if operation=='submit':
            if set(args)!={'candidate_memory_ids'} or type(args['candidate_memory_ids']) is not list or any(type(x) is not str for x in args['candidate_memory_ids']):self.reject('SUBMIT_ARGUMENTS')
            return self.audit(MethodOutput(self.task_id,args['candidate_memory_ids']))
        self.reject('UNKNOWN_OPERATION')
    def audit(self,output):
        if output.task_id!=self.task_id or output.method_status!='completed':self.reject('OUTPUT_ID_STATUS')
        raw=list(output.candidate_memory_ids)
        candidates=list(dict.fromkeys(raw))
        if not set(candidates)<=self.opened.keys():self.reject('UNOPENED_CANDIDATE')
        self.raw_candidates=raw;self.candidates=candidates
        self.event('candidate_submission',candidate_memory_ids=candidates,raw_candidate_memory_ids=raw)
        return candidates

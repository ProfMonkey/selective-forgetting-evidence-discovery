"""Bounded JSON IPC. Method sees no backend objects, files, paths or truth."""
from .contracts.schemas import PublicTaskView,MemoryRecord,MethodIdentity
from .contracts.access_protocol import BudgetExceeded,IllegalAccess,ResourceLimit
from .methods.registry import instantiate
from .index import peak_memory_bytes
from .transport import Channel,FrameLimit
class RemoteProxy:
    def __init__(self,channel,token):self.channel=channel;self.token=token
    def call(self,operation,**args):
        self.channel.send({'token':self.token,'operation':operation,'args':args,'peak_memory_bytes':peak_memory_bytes()});answer=self.channel.receive()
        if 'error' in answer:
            errors={'BudgetExceeded':BudgetExceeded,'KeyError':KeyError,'ResourceLimit':ResourceLimit,'IllegalAccess':IllegalAccess}
            raise errors.get(answer['error'],IllegalAccess)(answer['error'])
        return answer['value']
    def trace(self,**values):return self.call('trace',**values)
    def search(self,query,limit,offset=0):return self.call('search',query=query,limit=limit,offset=offset)
    def open(self,memory_id):return MemoryRecord.from_dict(self.call('open',memory_id=memory_id))
    def submit(self,candidate_memory_ids):return self.call('submit',candidate_memory_ids=candidate_memory_ids)

def worker_main(sock,public_payload,seed,open_budget_count,token,deadline,identity_payload,method_factory=None):
    channel=Channel(sock,deadline);identity=MethodIdentity.from_dict(identity_payload)
    try:
        method=instantiate(identity) if method_factory is None else method_factory()
        output=method.run(PublicTaskView.from_dict(public_payload),RemoteProxy(channel,token),seed,open_budget_count)
        channel.send({'output':output.to_dict(),'method_identity':identity.to_dict(),'peak_memory_bytes':peak_memory_bytes()})
    except (BudgetExceeded,ResourceLimit,FrameLimit) as e:
        try:channel.send({'worker_status':'budget_exhausted' if isinstance(e,BudgetExceeded) else 'resource_limit','error_code':type(e).__name__,'peak_memory_bytes':peak_memory_bytes()})
        except (TimeoutError,EOFError,OSError):pass
    except BaseException as e:
        try:channel.send({'worker_status':'crash','error_code':type(e).__name__,'peak_memory_bytes':peak_memory_bytes()})
        except (TimeoutError,EOFError,OSError):pass
    finally:channel.close()

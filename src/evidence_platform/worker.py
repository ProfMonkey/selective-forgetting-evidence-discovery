"""Cooperative subprocess IPC. No claim of OS filesystem sandboxing."""
from .contracts.schemas import PublicTaskView,MemoryRecord
from .contracts.access_protocol import BudgetExceeded,IllegalAccess
from .methods.dummy import DummySearchMethod
from .index import peak_memory_bytes

class RemoteProxy:
    def __init__(self,conn,token):self.conn=conn;self.token=token
    def call(self,operation,**args):
        self.conn.send({'token':self.token,'operation':operation,'args':args})
        answer=self.conn.recv()
        if 'error' in answer:
            name=answer['error']
            if name=='BudgetExceeded':raise BudgetExceeded()
            if name=='KeyError':raise KeyError()
            raise IllegalAccess(name)
        return answer['value']
    def search(self,query,limit,offset=0):return self.call('search',query=query,limit=limit,offset=offset)
    def open(self,memory_id):return MemoryRecord.from_dict(self.call('open',memory_id=memory_id))

def worker_main(conn,public_payload,seed,open_budget_count,token,method_factory=DummySearchMethod):
    try:
        output=method_factory().run(PublicTaskView.from_dict(public_payload),RemoteProxy(conn,token),seed,open_budget_count)
        conn.send({'output':output.to_dict(),'peak_memory_bytes':peak_memory_bytes()})
    except BudgetExceeded:conn.send({'worker_status':'budget_exhausted','peak_memory_bytes':peak_memory_bytes()})
    except BaseException as e:conn.send({'worker_status':'crash','error_code':type(e).__name__,'peak_memory_bytes':peak_memory_bytes()})
    finally:conn.close()

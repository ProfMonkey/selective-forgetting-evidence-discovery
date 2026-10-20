"""Killable per-task disk request service. Only the trusted service receives dataset paths."""
from .contracts.schemas import IndexProtocol,MemoryRecord
from .contracts.constants import ProtocolError
from .storage import ShardedMemoryStore
from .index import DiskRetrievalIndex
from .transport import Channel,FrameLimit
from .contracts.access_protocol import ResourceLimit

def open_backends(root,protocol):
    return ShardedMemoryStore(root),DiskRetrievalIndex(root,protocol,verify=False)

def service_main(sock,root,protocol_payload,deadline,backend_factory=open_backends):
    channel=Channel(sock,deadline);store=index=None
    try:
        store,index=backend_factory(root,IndexProtocol.from_dict(protocol_payload))
        channel.send({'ready':True})
        while True:
            request=channel.receive()
            try:
                if request['operation']=='get':value=store.get(request['args']['memory_id']).to_dict()
                elif request['operation']=='has':value=store.has(request['args']['memory_id'])
                elif request['operation']=='search':value=index.search(**request['args'])
                else:raise ProtocolError('IO_OPERATION')
                channel.send({'value':value})
            except FrameLimit:channel.send({'error':'ResourceLimit'})
            except KeyError:channel.send({'error':'KeyError'})
            except (TypeError,ProtocolError):channel.send({'error':'ProtocolError'})
    except (EOFError,TimeoutError,OSError):pass
    finally:
        if index is not None:index.close()
        if store is not None:store.close()
        channel.close()

class IOClient:
    def __init__(self,channel,protocol):self.channel=channel;self.protocol=protocol
    def call(self,operation,**args):
        self.channel.send({'operation':operation,'args':args});reply=self.channel.receive()
        if reply.get('error')=='ResourceLimit':raise ResourceLimit('IO_RESPONSE_LIMIT')
        if reply.get('error')=='KeyError':raise KeyError()
        if 'error' in reply:raise ProtocolError('IO_REQUEST')
        return reply['value']
    def has(self,memory_id):
        result=self.call('has',memory_id=memory_id)
        if type(result) is not bool: raise ProtocolError('IO_HAS_RESPONSE')
        return result
    def get(self,memory_id):return MemoryRecord.from_dict(self.call('get',memory_id=memory_id))
    def search(self,**args):return self.call('search',**args)

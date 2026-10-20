"""Bounded JSON frames and deadline-aware nonblocking socket I/O; never unpickle a method."""
import json
import select
import struct
import time
from .contracts.constants import MAX_MESSAGE_BYTES,ProtocolError
from .util import canonical
class FrameLimit(RuntimeError):pass
class Channel:
    def __init__(self,sock,deadline):self.sock=sock;self.deadline=deadline;sock.setblocking(False)
    def _wait(self,writing=False):
        remaining=self.deadline-time.monotonic()
        if remaining<=0:raise TimeoutError('IPC_DEADLINE')
        r,w,_=select.select([] if writing else [self.sock],[self.sock] if writing else [],[],remaining)
        if not (w if writing else r):raise TimeoutError('IPC_DEADLINE')
    def _read(self,n):
        out=bytearray()
        while len(out)<n:
            self._wait()
            try:chunk=self.sock.recv(n-len(out))
            except BlockingIOError:continue
            if not chunk:raise EOFError('IPC_EOF')
            out.extend(chunk)
        return bytes(out)
    def receive(self):
        n=struct.unpack('!I',self._read(4))[0]
        if n>MAX_MESSAGE_BYTES:raise FrameLimit('IPC_FRAME_LIMIT')
        try:value=json.loads(self._read(n))
        except (UnicodeDecodeError,ValueError) as e:raise ProtocolError('IPC_JSON') from e
        if type(value) is not dict:raise ProtocolError('IPC_OBJECT')
        return value
    def send(self,value):
        payload=canonical(value)
        if len(payload)>MAX_MESSAGE_BYTES:raise FrameLimit('IPC_FRAME_LIMIT')
        data=memoryview(struct.pack('!I',len(payload))+payload)
        while data:
            self._wait(True)
            try:n=self.sock.send(data)
            except BlockingIOError:continue
            if n==0:raise EOFError('IPC_SEND_EOF')
            data=data[n:]
    def close(self):self.sock.close()

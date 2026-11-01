import json,hashlib,os,sqlite3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pytest
from test_durable_delivery import event_bytes

def valid_log(path):
 raw,event=event_bytes();path.write_bytes(raw)
 return {"log_sha256":hashlib.sha256(raw).hexdigest(),"checkpoints":{"terminal":{"count":1,"hash":event["hash"]}}}

@pytest.mark.parametrize('operation',['write','flush','close'])
def test_real_file_wrapper_io_failure_not_success(tmp_path,monkeypatch,operation):
 from evidence_platform.protocol_r3.durable_delivery import commit_delivery,verify_delivery
 p=tmp_path/'events.jsonl';r=valid_log(p);q=tmp_path/'report.json';original=Path.open
 class Broken:
  def __init__(self,f):self.f=f
  def __enter__(self):return self
  def write(self,b):
   if operation=='write':self.f.write(b[:2]);return 2
   return self.f.write(b)
  def flush(self):
   if operation=='flush':raise OSError('INJECTED_FLUSH')
   return self.f.flush()
  def fileno(self):return self.f.fileno()
  def __exit__(self,*args):
   self.f.close()
   if operation=='close':raise OSError('INJECTED_CLOSE')
 def opening(path,*a,**kw):
  f=original(path,*a,**kw)
  return Broken(f) if (a and a[0]=='xb') else f
 monkeypatch.setattr(Path,'open',opening)
 with pytest.raises(OSError):commit_delivery(p,q,r)
 assert not q.exists()
 assert verify_delivery(q)['status']=='INCOMPLETE'

def test_writer_threads_serialized(tmp_path):
 from evidence_platform.protocol_r3.access import ExposureGate
 p=tmp_path/'events.jsonl';g=ExposureGate(sqlite3.connect(':memory:'),1,p)
 with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(lambda i:g.event('CONTROL',index=i),range(100)))
 events=[json.loads(x) for x in p.read_text().splitlines()];assert len(events)==100 and g.verify_log(events)
 p.write_bytes(b'')
 with pytest.raises(OSError,match='LOG_EXTERNAL_MUTATION'):g.event('control')

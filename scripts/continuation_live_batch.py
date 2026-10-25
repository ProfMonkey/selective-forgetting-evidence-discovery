"""Only simultaneous identical deterministic requests share physical computation."""
import threading
from collections import defaultdict
class LiveBatch:
 def __init__(self,keys,generate):self.active=set(keys);self.pending={};self.cv=threading.Condition();self.generate=generate
 def request(self,key,payload):
  with self.cv:
   assert key in self.active and key not in self.pending
   row={'payload':payload,'ready':False};self.pending[key]=row;self.cv.notify_all();self.cv.wait_for(lambda:row['ready'])
   if 'error' in row:raise RuntimeError(row['error'])
   return row['result']
 def done(self,key):
  with self.cv:self.active.remove(key);self.cv.notify_all()
 def serve(self):
  while True:
   with self.cv:
    self.cv.wait_for(lambda:not self.active or self.active<=self.pending.keys())
    if not self.active:return
    requests={k:self.pending.pop(k) for k in sorted(self.active)}
   groups=defaultdict(list)
   for key,row in requests.items():groups[(row['payload']['prompt'],row['payload']['seed'])].append((key,row))
   for (prompt,seed),rows in groups.items():
    try:
     result=self.generate(prompt,seed,[r['payload'] for _,r in rows])
     for i,(key,row) in enumerate(rows):row['result']={**result,'physical_generation':i==0,'logical_group_size':len(rows)}
    except Exception as error:
     for _,row in rows:row['error']=repr(error)
    with self.cv:
     for _,row in rows:row['ready']=True
     self.cv.notify_all()

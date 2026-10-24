from types import SimpleNamespace
import json
from evidence_platform.methods.adaptive_spindle import AdaptiveSpindleSearch
from evidence_platform.methods.adaptive_multifact_spindle import AdaptiveMultiFactSpindleSearch
from evidence_platform.protocol_r3.legacy_bridge import MultiFactBridge

class Access:
 def __init__(self,multi=False):self.opens=[];self.selected=[];self.events=[];self.multi=multi
 def search(self,q,limit=20,offset=0):
  ids={'A':['x'],'B':['z'],'P':['y'],'Q':['z']}.get(q,[])
  return [{'memory_id':x} for x in ids[offset:offset+limit]]
 def open(self,mid):
  self.opens.append(mid);fs={'x':[['A','link','P']],'y':[['P','link','Q']],'z':[['Q','link','B']]}[mid]
  if self.multi and mid=='x':fs.append(['P','link','Q'])
  text='\n'.join(json.dumps({'subject':a,'relation':r,'object':b}) for a,r,b in fs) if self.multi else ' | '+json.dumps(fs[0])
  return SimpleNamespace(text=text,memory_id=mid)
 def submit(self,ids):self.selected=list(ids)
 def trace(self,**kw):self.events.append(kw)

def test_single_fact_policy_equivalence():
 for params in ({},{'stop_rule':1,'patience':4,'min_opens':8},{'stop_rule':2},{'schedule':1},{'schedule':2}):
  a,b=Access(),Access();task=SimpleNamespace(task_id='opaque',query_text='A reaches B')
  x=AdaptiveSpindleSearch(**params).run(task,a,0,8)
  y=AdaptiveMultiFactSpindleSearch(**params).run(task,b,0,8)
  assert a.opens==b.opens and a.selected==b.selected
  assert x.search_diagnostics==y.search_diagnostics

def test_multifact_decoder_preserves_all_navigation():
 a=Access(True);task=SimpleNamespace(task_id='opaque',query_text='A reaches B')
 AdaptiveMultiFactSpindleSearch(fact_decoder=lambda t:[(x['subject'],x['relation'],x['object']) for x in map(json.loads,t.splitlines())]).run(task,a,0,8)
 relations=[e for e in a.events if e.get('kind')=='observed_relation']
 assert any(e['subject']=='P' and e['object']=='Q' for e in relations)
 assert len(a.opens)==len(set(a.opens))

"""Explicit single-fact serialization bridge, preserves legacy algorithm source.
Multi-fact input is NOT discarded: association variants fail closed until an
all-fact parser adaptation is independently validated. No full admission claim.
"""
from types import SimpleNamespace
import json
from .core import Fact
from ..methods.direct_retrieval import DirectRetrievalBaseline
from ..methods.association_expansion import AssociationExpansionBaseline
from ..methods.recursive_association import RecursiveAssociationSearch
from ..methods.spindle import SpindleSearch

class LegacyBridge:
 def __init__(self,name):
  self.name=name
  self.native={'direct':DirectRetrievalBaseline,'association':AssociationExpansionBaseline,'recursive':RecursiveAssociationSearch,'spindle':lambda:SpindleSearch(bridge_priority=0)}[name]()
 def run(self,task,port,K,seed=0):
  selected=[];name=self.name
  class Access:
   def search(self,query,limit=20,offset=0):return port.search(query,limit,offset)
   def open(self,mid):
    text=port.open(mid)
    if name=='direct':return SimpleNamespace(text=text,memory_id=mid)
    facts=[Fact(**json.loads(line)) for line in text.splitlines() if line.strip()]
    if len(facts)!=1:raise ValueError('MULTIFACT_LEGACY_PARSER_NOT_ADMITTED')
    f=facts[0]
    # Actual JSON body already paid and logged; this deterministic serialization
    # adds no new semantic field/alias mapping and grants no deduction authority.
    rendered=' | '+json.dumps([f.subject,f.relation,f.object])
    port.trace(action='legacy_serialization',memory_id=mid,parser='single-fact-1',retained_fact_key=f.key)
    return SimpleNamespace(text=rendered,memory_id=mid)
   def submit(self,ids):
    if not set(ids)<=set(port.opened):raise ValueError('UNOPENED_LEGACY_SUBMISSION')
    selected[:]=ids
  result=self.native.run(SimpleNamespace(task_id=task.task_id,query_text=task.query),Access(),seed,K)
  diag=getattr(result,'search_diagnostics',{}) or {};reason=diag.get('stop_reason','LEGACY_RETURN_NO_COMPLETENESS_CLAIM')
  port.trace(action='legacy_native_diagnostics',method=self.name,diagnostics=diag)
  return {'candidates':selected,'stop':reason,'reference_complete_claim':False,'adapter_scope':'direct-all-records' if self.name=='direct' else 'single-fact-parser-only'}

class MultiFactBridge:
 """Versioned R3 parser adaptation; raw native policy and relation filters remain.
 All paid facts are presented in body order; one body is still one unique charge.
 Typed/polarity/time constraints belong to independent proof verification, not
 a claim that the old link-only navigation is a complete general reasoner.
 """
 def __init__(self,name):
  self.name=name
  self.native={'direct':DirectRetrievalBaseline,'association':lambda:AssociationExpansionBaseline(fact_decoder=self.decode),'recursive':lambda:RecursiveAssociationSearch(fact_decoder=self.decode),'spindle':lambda:SpindleSearch(bridge_priority=0,fact_decoder=self.decode)}[name]()
 @staticmethod
 def decode(text):
  facts=[Fact(**json.loads(line)) for line in text.splitlines() if line.strip()]
  return [(f.subject,f.relation,f.object) for f in facts]
 def run(self,task,port,K,seed=0):
  selected=[]
  class Access:
   def search(self,q,limit=20,offset=0):return port.search(q,limit,offset)
   def open(self,mid):
    text=port.open(mid);facts=[Fact(**json.loads(line)) for line in text.splitlines() if line.strip()]
    port.trace(action='multifact_parser',memory_id=mid,fact_count=len(facts),facts=[{'key':f.key,'relation':f.relation} for f in facts])
    return SimpleNamespace(text=text,memory_id=mid)
   def trace(self,**values):port.trace(action='native_policy_trace',native=values)
   def submit(self,ids):
    if not set(ids)<=set(port.opened):raise ValueError('UNOPENED_LEGACY_SUBMISSION')
    selected[:]=ids
  result=self.native.run(SimpleNamespace(task_id=task.task_id,query_text=task.query),Access(),seed,K)
  diag=getattr(result,'search_diagnostics',{}) or {};port.trace(action='native_diagnostics',method=self.name,diagnostics=diag)
  return {'candidates':selected,'stop':diag.get('stop_reason','NATIVE_RETURN'),'reference_complete_claim':False,'adapter_scope':'all-observed-facts-v1-unchanged-native-navigation'}

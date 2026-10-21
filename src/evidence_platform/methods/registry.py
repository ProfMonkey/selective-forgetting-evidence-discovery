"""Explicit controlled registration. No arbitrary import path from configuration."""
from dataclasses import dataclass
from ..contracts.constants import ProtocolError
from ..contracts.schemas import MethodIdentity
from .dummy import DummySearchMethod
from .tail_stub import TailAcceptanceStub
from .direct_retrieval import DirectRetrievalBaseline
from .association_expansion import AssociationExpansionBaseline
from .recursive_association import RecursiveAssociationSearch
from .spindle import SpindleSearch
from .adaptive_spindle import AdaptiveSpindleSearch

@dataclass(frozen=True)
class Registration:
    factory: type
    version: str
    defaults: dict[str,int]
    ranges: dict[str,tuple[int,int]]

REGISTRY = {
    'AdaptiveSpindleSearch': Registration(AdaptiveSpindleSearch,'0.2.0',
        {'bridge_priority':0,'directional':1,'fairness_interval':4,'page_size':20,
         'max_queries':1000,'max_depth':32,'max_offset':1000,'blocked_open_ordinal':0,
         'schedule':0,'stop_rule':0,'patience':8,'min_opens':12},
        {'bridge_priority':(0,1),'directional':(0,1),'fairness_interval':(1,100),
         'page_size':(1,100),'max_queries':(1,1000),'max_depth':(0,100),'max_offset':(0,1000000),
         'blocked_open_ordinal':(0,10000),'schedule':(0,2),'stop_rule':(0,2),'patience':(1,100),'min_opens':(0,10000)}),
    'SpindleSearch': Registration(SpindleSearch,'0.1.0',
        {'bridge_priority':1,'directional':1,'fairness_interval':4,'page_size':20,
         'max_queries':1000,'max_depth':32,'max_offset':1000,'blocked_open_ordinal':0},
        {'bridge_priority':(0,1),'directional':(0,1),'fairness_interval':(1,100),
         'page_size':(1,100),'max_queries':(1,1000),'max_depth':(0,100),
         'max_offset':(0,1000000),'blocked_open_ordinal':(0,10000)}),
    'RecursiveAssociationSearch': Registration(RecursiveAssociationSearch,'0.1.0',
        {'recursive':1,'relation_filter':1,'seed_count':2,'page_size':20,
         'max_queries':200,'max_depth':32,'max_offset':1000},
        {'recursive':(0,1),'relation_filter':(0,1),'seed_count':(0,100),
         'page_size':(1,100),'max_queries':(1,1000),'max_depth':(0,100),
         'max_offset':(0,1000)}),
    'DummySearchMethod': Registration(DummySearchMethod,'1.0.0',{},{}),
    'TailAcceptanceStub': Registration(TailAcceptanceStub,'1.0.0',{'offset_count':1},{'offset_count':(0,1000)}),
    'DirectRetrievalBaseline': Registration(DirectRetrievalBaseline,'1.0.0',{},{}),
    'AssociationExpansionBaseline': Registration(AssociationExpansionBaseline,'1.0.0',{},{}),
}

def resolve(name,version,parameters):
    if name not in REGISTRY:raise ProtocolError('UNKNOWN_METHOD')
    entry=REGISTRY[name]
    if version!=entry.version:raise ProtocolError('METHOD_VERSION')
    if type(parameters) is not dict or set(parameters)-set(entry.defaults):raise ProtocolError('METHOD_PARAMETERS')
    values={**entry.defaults,**parameters}
    for key,value in values.items():
        lo,hi=entry.ranges[key]
        if type(value) is not int or not lo<=value<=hi:raise ProtocolError('METHOD_PARAMETER_RANGE')
    return MethodIdentity(name,version,values),entry

def instantiate(identity):
    expected,entry=resolve(identity.name,identity.version,identity.parameters)
    if expected!=identity:raise ProtocolError('METHOD_IDENTITY')
    return entry.factory(**identity.parameters)

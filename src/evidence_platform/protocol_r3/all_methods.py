"""Explicit supplemental development configurations; no outcome-based selection."""
from .baselines import METHODS
from .legacy_bridge import MultiFactBridge
from ..methods.adaptive_multifact_spindle import AdaptiveMultiFactSpindleSearch
from ..methods.spindle import SpindleSearch
from ..methods.recursive_association import RecursiveAssociationSearch

ADAPTIVE={
 'adaptive_original':{},
 'adaptive_nav4':{'stop_rule':1,'patience':4,'min_opens':8},
 'adaptive_nav8':{'stop_rule':1,'patience':8,'min_opens':12},
 'adaptive_entity8':{'stop_rule':2,'patience':8,'min_opens':12},
 'adaptive_cache':{'schedule':1},
 'adaptive_novelty':{'schedule':2},
}
NATIVE={
 'spindle_bridge1':{'bridge_priority':1},
 'spindle_undirected_bridge1':{'bridge_priority':1,'directional':0},
 'spindle_undirected_bridge0':{'bridge_priority':0,'directional':0},
 'spindle_skip4':{'bridge_priority':0,'blocked_open_ordinal':4},
 'spindle_skip8':{'bridge_priority':0,'blocked_open_ordinal':8},
 'spindle_skip_first_bridge1':{'bridge_priority':1,'blocked_open_ordinal':1},
}
RECURSIVE={'recursive_no_recursion':{'recursive':0},'recursive_all_relations':{'relation_filter':0}}
NAMES=['bm25','rrf_public',*ADAPTIVE,*NATIVE,*RECURSIVE]

def configuration(name):
 if name in ADAPTIVE:return {'class':'AdaptiveMultiFactSpindleSearch','version':'0.2.0-multifact-adapter-1','bridge_priority':0,**ADAPTIVE[name]}
 if name in NATIVE:return {'class':'SpindleSearch','version':'0.1.0',**NATIVE[name]}
 if name in RECURSIVE:return {'class':'RecursiveAssociationSearch','version':'0.1.0',**RECURSIVE[name]}
 if name in ('bm25','rrf_public'):return {'class':'LexicalSearch','version':'r3-baselines-1','fusion':name=='rrf_public','rrf_constant':60 if name=='rrf_public' else None}
 raise ValueError('UNREGISTERED_METHOD')

def construct(name):
 if name in ('bm25','rrf_public'):return METHODS[name]()
 if name in RECURSIVE:
  b=MultiFactBridge('recursive');b.native=RecursiveAssociationSearch(fact_decoder=b.decode,**RECURSIVE[name]);return b
 b=MultiFactBridge('spindle')
 if name in ADAPTIVE:b.native=AdaptiveMultiFactSpindleSearch(bridge_priority=0,fact_decoder=b.decode,**ADAPTIVE[name])
 elif name in NATIVE:b.native=SpindleSearch(fact_decoder=b.decode,**NATIVE[name])
 else:raise ValueError('UNREGISTERED_METHOD')
 return b

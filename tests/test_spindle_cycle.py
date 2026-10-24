import json
from pathlib import Path
import pytest
from evidence_platform.contracts.schemas import PublicTaskView,MemoryRecord
from evidence_platform.methods.spindle import SpindleSearch
from evidence_platform.controlled_generator import core,generate_controlled,MODE
from evidence_platform.diagnostics import minimal_supports
from evidence_platform.verifier import parse_facts
from evidence_platform.generator import validate
from evidence_platform.index import build_index
from evidence_platform.config import ExperimentConfig,freeze
from evidence_platform.execution import run_experiment
from evidence_platform.prefix_evaluation import evaluate_run
from evidence_platform.replay import replay_verification

class Visible:
    def __init__(self,rows):
        self.rows=rows;self.authorized=set();self.opened=[];self.events=[]
    def search(self,query,limit,offset=0):
        ids=[mid for mid,r in self.rows.items() if query in r.text.split()]
        ids=ids[offset:offset+limit];self.authorized.update(ids)
        return [{'memory_id':mid,'retrieval_score':0.} for mid in ids]
    def open(self,mid):
        assert mid in self.authorized and mid not in self.opened
        self.opened.append(mid);return self.rows[mid]
    def submit(self,ids):assert ids==self.opened
    def trace(self,**values):self.events.append(values)

def row(mid,a,r,b):return MemoryRecord(mid,f'{a} {r} {b} | '+json.dumps([a,r,b]))
TASK=PublicTaskView('task','Check directed recovery: a reaches b')

def test_spindle_meeting_never_stops_and_alias_bridge_is_observed():
    rows={r.memory_id:r for r in [row('1','a','link','x'),row('2','y','link','b'),row('3','x','alias','y'),
           row('4','a','link','z'),row('5','z','link','b')]}
    a=Visible(rows);out=SpindleSearch(page_size=1).run(TASK,a,0,50)
    assert set(out.candidate_memory_ids)==set(rows)
    assert out.search_diagnostics['stop_reason']=='frontier_exhausted'
    assert any(e.get('observed_meeting') for e in a.events)
    # Search output is never a verification verdict.
    assert not any(k in out.search_diagnostics for k in ('verification_success','evidence_recall_at_k'))

@pytest.mark.parametrize('budget',[0,1,3,8])
def test_spindle_budget_and_fresh_state(budget):
    rows={r.memory_id:r for r in [row('1','a','link','x'),row('2','x','link','b')]}
    method=SpindleSearch(page_size=1)
    first=method.run(TASK,Visible(rows),0,budget)
    assert first==method.run(TASK,Visible(rows),0,budget)
    assert len(first.candidate_memory_ids)<=budget

def test_counterfactual_restarts_and_does_not_reopen_blocked_id():
    rows={r.memory_id:r for r in [row('1','a','link','x'),row('2','x','link','b')]}
    full=SpindleSearch().run(TASK,Visible(rows),0,8)
    blocked=SpindleSearch(blocked_open_ordinal=1).run(TASK,Visible(rows),0,8)
    assert full.candidate_memory_ids[0] not in blocked.candidate_memory_ids

@pytest.mark.parametrize('control',[{}, {'length':6},{'paths':3},{'branches':3},{'duplicate':1},{'extra_cycle':1}])
def test_certificates_are_independent_minimal_supports(control):
    rows,tasks,_=core(42,'k'*64,control);byid={r.memory_id:r for r in rows.values()}
    for task in tasks[:36]:
        t=task.hidden
        positive=[byid[mid] for mid in t.related_memory_ids if any(r in ('link','inverse_link','alias') and a!=b for a,r,b in parse_facts([byid[mid]]))]
        found=minimal_supports(positive,t.goal_edges)
        assert found['status']=='exact'
        assert found['minimal_supports']==sorted(sorted(s) for s in t.supports)

def test_controlled_scale_prefix_and_end_to_end_prefix_replay(tmp_path):
    datasets=tmp_path/'datasets';folder=datasets/'10000'
    generate_controlled(folder,10000,42,'x'*64,{'competitors':1})
    assert validate(folder)['memory_count']==10000
    from evidence_platform.controlled_generator import core
    rows,_,_=core(42,'x'*64,{'competitors':1})
    # Core construction is independent of requested database size.
    assert len(rows)<10000
    build_index(folder)
    config=ExperimentConfig('spindle-e2e',[10000],[4,16],[42],task_split='development',
        dataset_mode=MODE,method_name='SpindleSearch',method_version='0.1.0',timeout_ms=15000,query_limit_count=1000)
    frozen=tmp_path/'config.json';freeze(config,frozen)
    out=run_experiment(frozen,datasets,tmp_path/'runs')
    metrics,thresholds=evaluate_run(out)
    assert len(metrics)==72
    assert all(r['status']=='completed' for r in metrics)
    assert any(r['status']=='reached' and r['first_opens'] is not None for r in thresholds)
    assert any(r['status']=='not_applicable' for r in thresholds)
    assert all(r['first_opens']<=r['stop_opens'] for r in thresholds if r['status']=='reached')
    assert replay_verification(out,datasets)['all_matched']


def test_depth_guard_cannot_be_bypassed_by_recomputed_frontier():
    nodes=['a','x1','x2','x3','x4','x5','x6','b']
    rows={str(i):row(str(i),u,'link',v) for i,(u,v) in enumerate(zip(nodes,nodes[1:]))}
    out=SpindleSearch(max_depth=0,page_size=1).run(TASK,Visible(rows),0,50)
    assert len(out.candidate_memory_ids)==2
    assert out.search_diagnostics['stop_reason']=='depth_guard'
    shallow=SpindleSearch(max_depth=1,page_size=1).run(TASK,Visible(rows),0,50)
    assert len(shallow.candidate_memory_ids)==4
    assert shallow.search_diagnostics['stop_reason']=='depth_guard'
    guarded=SpindleSearch(max_queries=1,page_size=1).run(TASK,Visible(rows),0,50)
    assert guarded.search_diagnostics['stop_reason']=='query_guard'

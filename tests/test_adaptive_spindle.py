import json
import pytest
from evidence_platform.methods.adaptive_spindle import AdaptiveSpindleSearch
from evidence_platform.methods.spindle import SpindleSearch
from test_spindle_cycle import Visible,row,TASK

@pytest.mark.parametrize('budget',[0,1,4,8,16,512])
@pytest.mark.parametrize('page',[1,20])
def test_instrumentation_preserves_frozen_policy(budget,page):
    records=[row('1','a','link','x'),row('2','x','alias','y'),row('3','y','link','b'),row('4','a','link','z'),row('5','z','link','b'),row('6','z','link','a')]
    rows={r.memory_id:r for r in records};a=Visible(rows);b=Visible(rows)
    x=SpindleSearch(bridge_priority=0,page_size=page).run(TASK,a,0,budget)
    y=AdaptiveSpindleSearch(page_size=page).run(TASK,b,0,budget)
    assert x.candidate_memory_ids==y.candidate_memory_ids
    assert x.search_diagnostics['stop_reason']==y.search_diagnostics['stop_reason']
    assert [e for e in a.events if e['kind']=='branch_selected']==[e for e in b.events if e['kind']=='branch_selected']
    snapshots=[json.loads(e['state']) for e in b.events if e['kind']=='decision_state']
    assert all(s['open_count']<=len(b.opened) for s in snapshots)
    assert all(c['known_fresh_count']<=c['buffer_count'] for s in snapshots for c in s['active'])

@pytest.mark.parametrize('schedule',[0,1,2])
def test_stopping_and_guards(schedule):
    rows={str(i):row(str(i),'a','noise',f'x{i}') for i in range(20)}
    a=Visible(rows);out=AdaptiveSpindleSearch(schedule=schedule,stop_rule=1,patience=4,min_opens=8).run(TASK,a,0,512)
    assert len(out.candidate_memory_ids)==8
    assert out.search_diagnostics['stop_reason']=='adaptive_stopped'
    assert not any('recall' in k for e in a.events for k in e)
    guarded=AdaptiveSpindleSearch(schedule=schedule,max_queries=1,page_size=1).run(TASK,Visible(rows),0,512)
    assert guarded.search_diagnostics['stop_reason']=='query_guard'

def test_quiet_prefix_is_not_completeness_certificate():
    # Both worlds return the identical IDs and scores, and identical first eight
    # bodies. The last authorized body differs. This is an interface-level
    # identifiability counterexample, not an FTS benchmark result.
    class Fixed(Visible):
        def search(self,query,limit,offset=0):
            ids=list(self.rows)[offset:offset+limit];self.authorized.update(ids)
            return [{'memory_id':mid,'retrieval_score':0.} for mid in ids]
    common={str(i):row(str(i),'a','noise',f'x{i}') for i in range(8)}
    worlds=[{**common,'last':row('last','a',rel,'b')} for rel in ('noise','link')]
    accesses=[]
    for rows in worlds:
        access=Fixed(rows);AdaptiveSpindleSearch(stop_rule=1,patience=4,min_opens=8).run(TASK,access,0,512);accesses.append(access)
    assert accesses[0].opened==accesses[1].opened==list(common)
    assert accesses[0].events==accesses[1].events
    full=AdaptiveSpindleSearch().run(TASK,Fixed(worlds[1]),0,512)
    assert 'last' in full.candidate_memory_ids

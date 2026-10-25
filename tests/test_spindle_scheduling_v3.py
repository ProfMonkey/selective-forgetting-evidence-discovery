from types import SimpleNamespace
import inspect
import pytest
from evidence_platform.methods.spindle_scheduling_v3 import SpindleSchedulingV3, observed_boundary_states
from evidence_platform.methods.spindle_rank_aware import SpindleRankAwareSearch
from test_spindle_rank_aware import Access, TASK

def run(mode, rankings, K=16, bodies=None, **kw):
    a=Access(rankings,bodies)
    SpindleSchedulingV3(mode=mode,**kw).run(TASK,a,0,K)
    return a

def events(a,kind):return [e for e in a.events if e['kind']==kind]

def test_boundary_query_alone_does_not_reveal_or_change_graph():
    a=run('boundary',{'A':['a','b'],'Z':[]},K=2)
    ss=events(a,'v3_selection_state')
    assert all(s['boundary']['A']=='UNKNOWN' for s in ss)
    assert all(e['branch_weights']['A']==1 for e in events(a,'candidate_selected'))
    assert not events(a,'observed_relation')

def test_boundary_open_changes_graph_and_weights():
    a=run('boundary',{'A':['a'],'Z':[],'X':['x']},K=2,bodies={'a':' | ["A","link","X"]'})
    ss=events(a,'v3_selection_state')
    assert ss[0]['boundary']['A']=='UNKNOWN'
    assert ss[1]['boundary']['A']=='OBSERVED_NONBOUNDARY'
    assert ss[1]['boundary']['X']=='OBSERVED_BOUNDARY'
    assert events(a,'candidate_selected')[1]['branch_weights']['X']==1.5

def test_boundary_alias_cycles_and_connection_do_not_make_proofs():
    E={('A','AA'),('AA','A'),('AA','X'),('X','Y'),('Y','X')}
    s=observed_boundary_states(['A','AA','X','Y','Z'],{'A','AA','X','Y'},{'Z'},E)
    assert s['A']==s['AA']=='OBSERVED_NONBOUNDARY'
    assert s['X']==s['Y']=='OBSERVED_BOUNDARY'
    assert s['Z']=='UNKNOWN'
    s=observed_boundary_states(['X','Y'],{'X','Y'},{'X','Y'},E)
    assert set(s.values())=={'OBSERVED_NONBOUNDARY'}

def test_boundary_right_direction_and_dead_query():
    s=observed_boundary_states(['X','Z'],{'A'},{'X','Z'},{('X','Z')})
    assert s['X']=='OBSERVED_BOUNDARY' and s['Z']=='OBSERVED_NONBOUNDARY'
    a=run('boundary',{'A':[],'Z':['z']},K=1)
    assert events(a,'v3_selection_state')[0]['boundary']['A']=='UNKNOWN'
    assert a.opened==['z']

@pytest.mark.parametrize('K',[4,8,16,32,64])
def test_focus_prefix_identical_to_v1_and_switch(K):
    ranking={'A':['a'+str(i) for i in range(80)],'Z':['z'+str(i) for i in range(80)]}
    a=run('focus',ranking,K=K)
    b=Access(ranking);SpindleRankAwareSearch().run(TASK,b,0,K)
    assert a.opened[:K//2]==b.opened[:K//2]
    es=events(a,'candidate_selected')
    assert all(w==1 for e in es[:K//2] for w in e['branch_weights'].values())
    assert any(w==1.5 for e in es[K//2:] for w in e['branch_weights'].values())
    assert all(e['fairness_turn']==((i+1)%4==0) for i,e in enumerate(es))

def test_focus_shared_consumption_not_fair_counter():
    a=run('focus',{'A':['shared','a'],'Z':['shared','z']},K=3)
    e=events(a,'candidate_consumption')[0]
    assert e['branches']==['A','Z']
    assert sorted(e['fairness_counters'].values())==[0,1]
    assert len(a.opened)==len(set(a.opened))

def test_window_delays_rank7_and_preserves_rank():
    ranking={'A':['a'+str(i) for i in range(6)]+['alias'],'Z':['z'+str(i) for i in range(6)]+['alias']}
    a=run('window',ranking,K=16)
    selections=events(a,'candidate_selected'); alias=next(e for e in selections if e['memory_id']=='alias')
    assert min(alias['query_ranks'].values())==7
    assert a.opened.index('alias')>=6
    for state in events(a,'v3_selection_state'):
        for ranks in state['available_ranks'].values():
            for q,r in ranks.items():assert state['windows'][q][0]<=r<=state['windows'][q][1]

def test_window_cross_page_absolute_rank_and_immediate_advance():
    a=run('window',{'A':['m'+str(i) for i in range(9)],'Z':[]},K=9,page_size=3)
    es=events(a,'candidate_selected')
    assert [e['query_ranks']['A'] for e in es]==list(range(1,10))
    assert a.opened==['m'+str(i) for i in range(9)]
    assert events(a,'search_stop')[-1]['stop_reason']=='budget_reached'

def test_window_duplicate_positions_shared_and_exhaustion():
    a=run('window',{'A':['x','x','y'],'Z':['x','z']},K=9,page_size=2)
    assert set(a.opened)=={'x','y','z'} and len(a.opened)==3
    assert events(a,'search_stop')[-1]['stop_reason']=='frontier_exhausted'
    assert any(e['kind']=='window_advanced' and e['query']=='A' for e in a.events)

@pytest.mark.parametrize('mode',['boundary','focus','window'])
@pytest.mark.parametrize('K',[0,1,4,8,16])
def test_budget_guard_repro_and_public_inputs(mode,K):
    rank={'A':['a'+str(i) for i in range(50)],'Z':['z']}
    a=run(mode,rank,K=K,max_queries=2);b=run(mode,rank,K=K,max_queries=2)
    assert a.opened==b.opened and len(a.opened)==len(set(a.opened))<=K
    assert len(a.queries)<=2
    code=inspect.getsource(SpindleSchedulingV3)
    for x in ['task.variant','task.stratum','reference[','TRUTH','verify_submission','sqlite','retrieval_score']:
        assert x not in code

@pytest.mark.parametrize('mode',['boundary','focus','window'])
def test_real_gate_multifact_and_ledger(tmp_path,mode):
    import sqlite3
    from evidence_platform.protocol_r3.access import ExposureGate,encode
    from evidence_platform.protocol_r3.core import Fact
    from evidence_platform.protocol_r3.baselines import Port,PublicInput
    from evidence_platform.protocol_r3.legacy_bridge import MultiFactBridge
    db=sqlite3.connect(':memory:');db.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)');db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)')
    for mid,fs in [('m1',[Fact('A','alias','AA'),Fact('AA','link','X')]),('m2',[Fact('X','link','Z')])]:
        text=encode(fs);db.execute('INSERT INTO bodies VALUES(?,?)',(mid,text));db.execute('INSERT INTO docs VALUES(?,?)',(mid,text))
    gate=ExposureGate(db,2,tmp_path/'log.jsonl');port=Port(gate);bridge=MultiFactBridge('spindle');bridge.native=SpindleSchedulingV3(mode=mode,fact_decoder=bridge.decode)
    out=bridge.run(PublicInput('p','A reaches Z',('A','Z')),port,2);gate.seal(out['candidates'])
    assert gate.verify_log() and gate.opened==gate.candidates=={'m1','m2'}
    assert sum(e['kind']=='exposure' for e in gate.events)==2

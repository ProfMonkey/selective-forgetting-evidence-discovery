from types import SimpleNamespace
import pytest
from evidence_platform.methods.candidate_rank_rules import rank_score, overlap_groups
from evidence_platform.methods.spindle_candidate_v2 import SpindleCandidateScheduleV2
from evidence_platform.methods.spindle_rank_aware import SpindleRankAwareSearch

def test_best_rank_does_not_reward_query_multiplicity():
    assert rank_score({'a': 1}, 'best_rank') > rank_score({'b': 2, 'c': 2, 'd': 2}, 'best_rank')
    assert rank_score({'a': 1}, 'rrf') < rank_score({'b': 2, 'c': 2, 'd': 2}, 'rrf')

def test_cap_is_exact_top_two_not_raw_score():
    assert rank_score({'a': 1, 'b': 2, 'c': 9}, 'capped_rrf') == pytest.approx(1/61+1/62)

def test_overlap_groups_merge_only_observed_id_sets():
    groups=overlap_groups({'a':set('12345'),'b':set('1234'),'c':set('6789')})
    assert groups['a']==groups['b'] and groups['c']!=groups['a']
    assert rank_score({'a':1,'b':2,'c':3},'overlap_rrf',groups=groups)==pytest.approx(1/61+1/63)

def test_empty_query_lists_do_not_create_shared_evidence():
    groups=overlap_groups({'a':set(),'b':set()})
    assert groups['a']!=groups['b']

class Access:
    def __init__(self):self.opened=[];self.events=[]
    def search(self,q,limit=20,offset=0):
        ids={'A':['a','common','x'],'Z':['z','common','x']}.get(q,[])
        return [{'memory_id':mid,'retrieval_score':-999} for mid in ids[offset:offset+limit]]
    def open(self,mid):
        assert mid not in self.opened;self.opened.append(mid)
        return SimpleNamespace(text='',memory_id=mid)
    def trace(self,**event):self.events.append(event)
    def submit(self,ids):assert set(ids)<=set(self.opened)

@pytest.mark.parametrize('K',[0,1,4,8,16,32,64])
def test_unchanged_rrf_copy_matches_v1(K):
    task=SimpleNamespace(task_id='copy',query_text='A reaches Z');a,b=Access(),Access()
    SpindleRankAwareSearch().run(task,a,0,K)
    SpindleCandidateScheduleV2(score_mode='rrf').run(task,b,0,K)
    assert a.opened==b.opened

@pytest.mark.parametrize('mode',['best_rank','capped_rrf','overlap_rrf'])
def test_budget_fairness_and_reproducibility(mode):
    task=SimpleNamespace(task_id='public',query_text='A reaches Z');a,b=Access(),Access()
    for port in [a,b]:SpindleCandidateScheduleV2(score_mode=mode).run(task,port,0,8)
    assert a.opened==b.opened and len(a.opened)==len(set(a.opened))<=8
    selected=[e for e in a.events if e['kind']=='candidate_selected']
    assert selected[3]['fairness_turn']

def test_combined_hub_is_not_silently_enabled():
    with pytest.raises(ValueError):SpindleCandidateScheduleV2(adaptive_hub=True)

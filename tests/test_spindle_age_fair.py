from types import SimpleNamespace
from evidence_platform.methods.spindle_age_fair import SpindleAgeFairSearch
from evidence_platform.methods.spindle_rank_aware import SpindleRankAwareSearch

class Access:
    def __init__(self):self.events=[];self.opened=[]
    def search(self,q,limit=20,offset=0):
        ids={'A':['a1','a2','a3','a4'], 'Z':['z1','z2','z3','z4'],
             'X':['a1','x1'], 'Y':['z1','y1'], 'W':['a2','w1']}.get(q,[])
        return [{'memory_id':x} for x in ids[offset:offset+limit]]
    def open(self,mid):
        assert mid not in self.opened;self.opened.append(mid)
        body={'a1':' | ["A","link","X"]', 'z1':' | ["Y","link","Z"]',
              'a2':' | ["A","link","W"]'}.get(mid,'')
        return SimpleNamespace(text=body,memory_id=mid)
    def submit(self,ids):assert set(ids)<=set(self.opened)
    def trace(self,**e):self.events.append(e)

def test_newborn_query_does_not_pretend_to_have_waited_since_start():
    task=SimpleNamespace(task_id='age',query_text='A reaches Z');old,new=Access(),Access()
    SpindleRankAwareSearch().run(task,old,0,4);SpindleAgeFairSearch().run(task,new,0,4)
    older=[e for e in old.events if e['kind']=='candidate_selected']
    newer=[e for e in new.events if e['kind']=='candidate_selected']
    assert [e['memory_id'] for e in older[:3]]==[e['memory_id'] for e in newer[:3]]
    assert older[3]['query']=='W' and newer[3]['query']=='X'
    assert newer[3]['fairness_turn'] and len(new.opened)==4

def test_fair_service_deterministic_and_unique():
    task=SimpleNamespace(task_id='age-repeat',query_text='A reaches Z');a,b=Access(),Access()
    for port in [a,b]:SpindleAgeFairSearch().run(task,port,0,16)
    assert a.opened==b.opened and len(a.opened)==len(set(a.opened))<=16

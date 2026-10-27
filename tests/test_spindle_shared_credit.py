import ast,copy,json
from pathlib import Path
from random import Random
from types import SimpleNamespace
from evidence_platform.methods.spindle_shared_credit import SpindleSharedCreditSearch
from evidence_platform.methods.spindle_rank_aware import SpindleRankAwareSearch
from test_spindle_rank_aware import Access,TASK

def test_shared_body_credit_changes_only_fairness_service_accounting():
    rankings={'A':['shared','ax','a3','a4'],'Z':['shared','z1','z2'],'X':['x1'],'Y':['y1']}
    bodies={'ax':' | ["A","link","X"]','x1':' | ["X","link","Y"]'}
    old,new=Access(rankings,bodies),Access(rankings,bodies)
    SpindleRankAwareSearch().run(TASK,old,0,4);SpindleSharedCreditSearch().run(TASK,new,0,4)
    assert old.opened[:3]==new.opened[:3]==['shared','ax','x1']
    assert old.opened[3]=='z1' and new.opened[3]=='y1'
    credits=[x for x in new.events if x['kind']=='shared_branch_credit']
    assert credits[0]['branches']==['A','Z']
    assert credits[0]['previous_turns']=={'A':0,'Z':0}
    assert credits[0]['current_turns']=={'A':1,'Z':1}
    assert 'Y' not in credits[0]['current_turns']

def test_no_fairness_turn_means_exact_v1_trajectory_on_200_random_cases():
    rng=Random(2026102701);nodes=['A','Z','X','Y'];triples=[(a,'link',b) for a in nodes for b in nodes if a!=b]
    for _ in range(200):
        ids=[f'm{i}' for i in range(12)];rankings={q:rng.sample(ids,rng.randint(1,12)) for q in nodes};bodies={m:' | '+json.dumps(rng.choice(triples)) for m in ids}
        old,new=Access(rankings,bodies),Access(rankings,bodies)
        SpindleRankAwareSearch(fairness_interval=100).run(TASK,old,0,12)
        SpindleSharedCreditSearch(fairness_interval=100).run(TASK,new,0,12)
        assert old.opened==new.opened and old.queries==new.queries
        assert old.events==[x for x in new.events if x['kind']!='shared_branch_credit']

def test_budgets_unique_opens_and_credits_only_for_returned_branch_memberships():
    rankings={'A':['s','a','b'],'Z':['s','c','d']}
    for K in [0,1,4,8,16,32,64]:
        a=Access(rankings,{});SpindleSharedCreditSearch().run(TASK,a,999,K)
        assert len(a.opened)==len(set(a.opened))<=K
        choices=[x for x in a.events if x['kind']=='candidate_selected'];credits=[x for x in a.events if x['kind']=='shared_branch_credit']
        assert len(choices)==len(credits)==len(a.opened)
        for choice,credit in zip(choices,credits):
            assert credit['memory_id']==choice['memory_id']
            assert set(credit['branches'])==set(choice['query_ranks'])

def test_strategy_source_diff_has_only_shared_credit_factor_and_audit_hook():
    root=Path(__file__).resolve().parents[1]/'src/evidence_platform/methods'
    old=ast.parse((root/'spindle_rank_aware.py').read_text());new=ast.parse((root/'spindle_shared_credit.py').read_text())
    for tree in [old,new]:tree.body=tree.body[1:]  # module documentation only
    for node in ast.walk(new):
        if isinstance(node,ast.ClassDef) and node.name=='SpindleSharedCreditSearch':node.name='SpindleRankAwareSearch'
        if not hasattr(node,'body') or not isinstance(node.body,list):continue
        clean=[]
        for stmt in node.body:
            if isinstance(stmt,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='credit_before' for t in stmt.targets):continue
            if isinstance(stmt,ast.For) and isinstance(stmt.target,ast.Name) and stmt.target.id=='q' and isinstance(stmt.iter,ast.Name) and stmt.iter.id=='ranks':continue
            if isinstance(stmt,ast.Expr) and isinstance(stmt.value,ast.Call) and any(k.arg=='kind' and isinstance(k.value,ast.Constant) and k.value.value=='shared_branch_credit' for k in stmt.value.keywords):continue
            clean.append(stmt)
        node.body=clean
    assert ast.dump(old,include_attributes=False)==ast.dump(new,include_attributes=False)

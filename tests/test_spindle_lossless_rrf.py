import ast
import inspect
import json
from random import Random

from evidence_platform.methods.spindle_lossless_rrf import SpindleLosslessRRF
from evidence_platform.methods.spindle_scheduling_v3 import SpindleSchedulingV3
from test_spindle_rank_aware import Access, TASK


def test_only_single_decision_score_reuse_changes_source():
    original=inspect.getsource(SpindleSchedulingV3)
    candidate=inspect.getsource(SpindleLosslessRRF)
    candidate=candidate.replace('class SpindleLosslessRRF:', 'class SpindleSchedulingV3:')
    candidate=candidate.replace('            scores = {m: score(m) for m in eligible}\n','')
    candidate=candidate.replace('-scores[m]','-score(m)').replace('fusion_score=scores[mid]','fusion_score=score(mid)')
    assert ast.dump(ast.parse(candidate))==ast.dump(ast.parse(original))


def test_exact_traces_pagination_guards_graph_updates_and_budgets():
    rng=Random(2026102704)
    nodes=['A','Z','X','Y','P','Q'];ids=['m'+str(i) for i in range(15)]
    triples=[(a,'link',b) for a in nodes for b in nodes if a!=b]
    for i in range(600):
        bodies={mid:' | '+json.dumps(rng.choice(triples)) for mid in ids}
        rankings={q:rng.sample(ids,rng.randint(0,len(ids))) for q in nodes}
        a,b=Access(rankings,bodies),Access(rankings,bodies)
        kwargs=dict(mode=['boundary','focus','window'][i%3],max_depth=i%4,
                    max_queries=i%13,page_size=1+i%5,max_offset=i%8)
        K=[0,1,4,8,16,32,64][i%7]
        old=SpindleSchedulingV3(**kwargs).run(TASK,a,0,K)
        new=SpindleLosslessRRF(**kwargs).run(TASK,b,0,K)
        assert old==new
        assert a.opened==b.opened and a.queries==b.queries and a.events==b.events

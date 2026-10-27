import pytest
from scripts.search_cost_analyze import check_screen

def fixture_rows():
    return [dict(method=m,K=K,task_id='t'+str(v),stratum='chain',variant=v,SR=.6 if m=='spindle_shared_credit_v1' else .5) for m in ['spindle_shared_credit_v1','spindle_rank_aware_v1'] for K in [4,8,16,32,64] for v in [0,1]]
SELECTION={'subgroups':[dict(stratum='chain',variant=v) for v in [0,1]]+[dict(stratum='negative',variant=0)]}
def test_equal_k16_rejects_even_if_other_budgets_improve():
    rows=fixture_rows()
    for r in rows:
        if r['method']=='spindle_shared_credit_v1' and r['K']==16:r['SR']=.5
    result=check_screen(rows,SELECTION);assert not result['eligible'];assert any(c['condition']=='K16_STRICT_SR_IMPROVEMENT' for c in result['failed_checks'])
def test_low_budget_boundary_and_subgroup_guard_are_not_averaged_away():
    rows=fixture_rows()
    for r in rows:
        if r['method']=='spindle_shared_credit_v1' and r['K']==4:r['SR']=.48
    assert check_screen(rows,SELECTION)['eligible']
    for r in rows:
        if r['method']=='spindle_shared_credit_v1' and r['K']==4:r['SR']=.479
    assert not check_screen(rows,SELECTION)['eligible']
    rows=fixture_rows()
    for r in rows:
        if r['method']=='spindle_shared_credit_v1' and r['K']==32:r['SR']=.39 if r['variant']==0 else .8
    assert not check_screen(rows,SELECTION)['eligible']
def test_empty_subgroup_is_na_and_missing_pairs_fail_closed():
    rows=fixture_rows();result=check_screen(rows,SELECTION)
    assert all(c['paired_delta'] is None and c['passed'] is None for c in result['checks'] if c['group']=='negativex0')
    with pytest.raises(ValueError,match='UNPAIRED'):check_screen(rows[:-1],SELECTION)
def test_asymmetric_metric_applicability_is_not_treated_as_zero():
    rows=fixture_rows();rows[0]['SR']=None
    with pytest.raises(ValueError,match='APPLICABILITY'):check_screen(rows,SELECTION)

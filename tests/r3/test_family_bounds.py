import pytest
from evidence_platform.protocol_r3.family_bounds import descriptive, independent_family_diagnostic


def rows(values):
    return [dict(task=str(i), family=str(i), stratum='s', difference=v) for i, v in enumerate(values)]


def test_missing_keeps_planned_denominator_and_identification_range():
    result = descriptive(rows([1, None, -1]))
    assert result['planned_tasks'] == 3 and result['known'] == 2 and result['unknown'] == 1
    assert result['estimate'] is None and result['identification_bounds'] == [-1 / 3, 1 / 3]


def test_within_family_replicas_do_not_create_extra_independent_units():
    original = rows([.2])
    repeated = [{**original[0], 'task': str(i)} for i in range(100)]
    for data in [original, repeated]:
        result = independent_family_diagnostic(data, alpha=.05, independence_basis='SIMULATED_INDEPENDENT_FAMILIES_FIXED_SIZES')
        assert result['families'] == 1 and result['interval'] == [-1, 1]


def test_unknown_independence_never_yields_interval():
    result = independent_family_diagnostic(rows([.2, -.2]), alpha=.05, independence_basis='different_template_names')
    assert result['interval'] is None and result['status'] == 'BLOCKED_UNESTABLISHED_INDEPENDENCE'


def test_unknown_outcomes_never_silently_drop_from_bound():
    result = independent_family_diagnostic(rows([None, .2]), alpha=.05, independence_basis='SIMULATED_INDEPENDENT_FAMILIES_FIXED_SIZES')
    assert result['interval'] is None and result['status'] == 'BLOCKED_UNKNOWN_OUTCOMES'


@pytest.mark.parametrize('data', [[], rows([float('nan')]), rows([2]), rows([True]), rows([0]) * 2])
def test_invalid_inputs_rejected(data):
    with pytest.raises(ValueError):
        descriptive(data)

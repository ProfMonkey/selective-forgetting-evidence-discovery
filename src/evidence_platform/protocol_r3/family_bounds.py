"""Descriptive denominator accounting and conservative independent-family diagnostic.

No use on historical exposed data as a replacement confirmatory CI. The optional
bound assumes independent bounded family means and fixed task-count weights;
the only admitted basis here is an explicitly simulated independent-family DGP.
"""
import math
from collections import Counter


def descriptive(rows):
    if not rows:
        raise ValueError('EMPTY_PLANNED_DENOMINATOR')
    ids = set()
    families = {}
    known = []
    unknown = 0
    for row in rows:
        if row['task'] in ids:
            raise ValueError('DUPLICATE_TASK')
        ids.add(row['task'])
        if not row.get('family') or not row.get('stratum'):
            raise ValueError('FAMILY_STRATUM_REQUIRED')
        prior = families.setdefault(row['family'], row['stratum'])
        if prior != row['stratum']:
            raise ValueError('CROSS_STRATUM_FAMILY')
        value = row.get('difference')
        if value is None or not row.get('truth_complete', True):
            unknown += 1
        elif type(value) not in (int, float) or not math.isfinite(value) or not -1 <= value <= 1:
            raise ValueError('BOUNDED_DIFFERENCE_REQUIRED')
        else:
            known.append(value)
    n = len(rows)
    return {'planned_tasks': n, 'families': len(families), 'known': len(known), 'unknown': unknown,
            'estimate': sum(known) / n if unknown == 0 else None,
            'identification_bounds': [(sum(known) - unknown) / n, (sum(known) + unknown) / n],
            'scope': 'FIXED_PLANNED_TASKS_DESCRIPTIVE_NOT_POPULATION_INFERENCE'}


def independent_family_diagnostic(rows, *, alpha, independence_basis):
    summary = descriptive(rows)
    if independence_basis != 'SIMULATED_INDEPENDENT_FAMILIES_FIXED_SIZES':
        return {**summary, 'status': 'BLOCKED_UNESTABLISHED_INDEPENDENCE', 'interval': None}
    if summary['unknown']:
        return {**summary, 'status': 'BLOCKED_UNKNOWN_OUTCOMES', 'interval': None}
    if type(alpha) not in (int, float) or not 0 < alpha < 1:
        raise ValueError('ALPHA')
    sizes = Counter(r['family'] for r in rows)
    squared_weight_sum = sum((n / len(rows)) ** 2 for n in sizes.values())
    # Each independent family mean is in [-1,1], range 2. Weighted Hoeffding:
    # P(|sum w_g(D_g-E D_g)| >= r) <= 2 exp(-r^2/(2 sum w_g^2)).
    radius = math.sqrt(2 * squared_weight_sum * math.log(2 / alpha))
    estimate = summary['estimate']
    return {**summary, 'status': 'DEVELOPMENT_CONCENTRATION_DIAGNOSTIC_ONLY',
            'interval': [max(-1., estimate - radius), min(1., estimate + radius)],
            'radius': radius, 'sum_squared_family_weights': squared_weight_sum,
            'target': 'Fixed-size-weighted expected family difference under stated independent simulation DGP',
            'alpha': alpha, 'formal_calibration_approved': False}

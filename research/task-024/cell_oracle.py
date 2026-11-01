"""Independent finite-time model: no imports from production or earlier oracles.

All rule operations are pointwise in time. The truth value is constant between
input/goal endpoints. For link goals, R08 authorizes union coverage, so checking
one representative integer second per nonempty cell is sufficient. This models
only the declared bounded structured fragment, not arbitrary D01 rules.
"""
from itertools import combinations


def saturation(rows, tick):
    known = {(f['subject'], f['relation'], f['object'], f['polarity'], f['context'])
             for f in rows if f['time_kind'] == 'interval' and f['start'] <= tick < f['end']}
    while True:
        extra = set()
        for s, rel, obj, pol, context in known:
            if rel == 'inverse_link':
                extra.add((obj, 'link', s, pol, context))
            if rel == 'edge':
                extra.add((s, 'link', obj, pol, context))
            if rel == 'link' and pol == 1:
                extra.update((s, 'link', v, 1, context) for u, r, v, p, c in known
                             if u == obj and r == 'link' and p == 1 and c == context)
            if rel == 'alias' and pol == 1:
                for a, r, b, p, c in known:
                    if c != context or r == 'alias':
                        continue
                    for old, new in ((s, obj), (obj, s)):
                        if a == old:
                            extra.add((new, r, b, p, c))
                        if b == old:
                            extra.add((a, r, new, p, c))
        if extra <= known:
            return known
        known |= extra


def entails(rows, goals):
    if not goals or any(g['time_kind'] != 'interval' for g in goals):
        return False
    endpoints = sorted({x for f in rows + list(goals) if f['time_kind'] == 'interval'
                        for x in (f['start'], f['end'])})
    for left, right in zip(endpoints, endpoints[1:]):
        active = [g for g in goals if g['start'] <= left < g['end']]
        if not active:
            continue
        known = saturation(rows, left)
        if any((g['subject'], g['relation'], g['object'], g['polarity'], g['context']) not in known for g in active):
            return False
    return True


def refuted(rows, goals):
    """Explicit universal-conjunction counterexample: one opposite atom at one cell."""
    if not goals or any(g['time_kind'] != 'interval' for g in goals):
        return None
    endpoints = sorted({x for f in rows + list(goals) if f['time_kind'] == 'interval'
                        for x in (f['start'], f['end'])})
    for left, right in zip(endpoints, endpoints[1:]):
        known = saturation(rows, left)
        if any(g['start'] <= left < g['end'] and
               (g['subject'], g['relation'], g['object'], -g['polarity'], g['context']) in known
               for g in goals):
            return True
    return False


def minimal_supports(records, goals, *, negative=False):
    ids = sorted(records)
    valid = []
    for size in range(1, len(ids) + 1):
        for selected in combinations(ids, size):
            candidate = frozenset(selected)
            if any(previous <= candidate for previous in valid):
                continue
            facts = [f for rid in selected for f in records[rid]]
            if (refuted if negative else entails)(facts, goals):
                valid.append(candidate)
    return frozenset(valid)

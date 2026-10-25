"""Pure rank-only development ablations; no body or truth access."""


def overlap_groups(query_ids, threshold=.8):
    queries = sorted(query_ids)
    parent = {q: q for q in queries}
    def root(q):
        while parent[q] != q:
            parent[q] = parent[parent[q]]
            q = parent[q]
        return q
    for i, q in enumerate(queries):
        for other in queries[i + 1:]:
            union = query_ids[q] | query_ids[other]
            if union and len(query_ids[q] & query_ids[other]) / len(union) >= threshold:
                a, b = sorted((root(q), root(other)))
                parent[b] = a
    return {q: root(q) for q in queries}


def rank_score(ranks, mode, *, constant=60, groups=None):
    values = sorted((1 / (constant + rank) for rank in ranks.values()), reverse=True)
    if mode == 'rrf':
        return sum(values)
    if mode == 'best_rank':
        return values[0] if values else 0.0
    if mode == 'capped_rrf':
        return sum(values[:2])
    if mode == 'overlap_rrf':
        combined = {}
        for q, rank in ranks.items():
            group = groups[q]
            combined[group] = max(combined.get(group, 0), 1 / (constant + rank))
        return sum(combined.values())
    raise ValueError('SCORE_MODE')

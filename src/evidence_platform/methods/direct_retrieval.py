"""Fixed direct-retrieval research baseline.

This baseline may use only the public task text and the ranked results exposed by
the access gate. It deliberately performs no body-driven expansion.
"""
from ..contracts.schemas import MethodOutput


def _ranked_ids(access, query, count):
    """Return up to count distinct IDs in access.search ranking order."""
    ordered = []
    seen = set()
    offset = 0
    while len(ordered) < count:
        page = access.search(query, min(100, count - len(ordered)), offset)
        if not page:
            break
        for hit in page:
            memory_id = hit["memory_id"]
            if memory_id not in seen:
                seen.add(memory_id)
                ordered.append(memory_id)
                if len(ordered) == count:
                    break
        offset += len(page)
        if len(page) < 100:
            break
    return ordered


class DirectRetrievalBaseline:
    """Open the top-K public-goal retrieval results and submit all of them."""

    def run(self, task, access, seed, open_budget_count):
        del seed
        candidates = []
        for memory_id in _ranked_ids(access, task.query_text, open_budget_count):
            access.open(memory_id)
            candidates.append(memory_id)
        access.submit(candidates)
        return MethodOutput(task.task_id, candidates)

"""The only public route from a future method to memory content."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Sequence

from .data import Memory, Task


class BudgetExceeded(RuntimeError):
    pass


@dataclass(frozen=True)
class SearchHit:
    memory_id: str
    score: float | None = None


class CandidateProvider(Protocol):
    """Index providers may inspect the public corpus, but never hidden truth."""

    def search(self, query: str, limit: int) -> Sequence[SearchHit]: ...


class AccessGate:
    """Honest-code boundary, not a security sandbox for arbitrary Python code.

    A distinct memory is charged once globally. Every arrival retains its side.
    Search calls do not open content; their number and returned IDs are logged.
    """

    def __init__(self, task: Task, memories: Sequence[Memory],
                 provider: CandidateProvider, open_budget: int):
        if open_budget < 0:
            raise ValueError("open_budget must be nonnegative")
        self.task = task
        self.__memories = {m.id: m for m in memories}
        if len(self.__memories) != len(memories):
            raise ValueError("duplicate memory IDs")
        self.__provider = provider
        self.open_budget = open_budget
        self.opened_ids: set[str] = set()
        self.query_count = 0
        self.trace: list[dict] = []

    @property
    def remaining(self) -> int:
        return self.open_budget - len(self.opened_ids)

    def search(self, query: str, limit: int, *, side: str = "default") -> tuple[SearchHit, ...]:
        if not query or limit < 1 or not side:
            raise ValueError("query, limit and side must be nonempty/positive")
        self.query_count += 1
        try:
            hits = tuple(self.__provider.search(query, limit))
            if len(hits) > limit or len({hit.memory_id for hit in hits}) != len(hits):
                raise ValueError("provider returned excessive or duplicate hits")
            if any(hit.memory_id not in self.__memories for hit in hits):
                raise ValueError("provider returned an unknown memory ID")
        except Exception as exc:
            self.trace.append({"event": "search_error", "side": side, "query": query,
                               "error": type(exc).__name__})
            raise
        self.trace.append({"event": "search", "side": side, "query": query,
                           "limit": limit, "hits": [hit.memory_id for hit in hits]})
        return hits

    def open(self, memory_id: str, *, side: str = "default") -> Memory:
        if not side:
            raise ValueError("side must be nonempty")
        if memory_id not in self.__memories:
            self.trace.append({"event": "open_error", "side": side,
                               "memory_id": memory_id, "error": "unknown_id"})
            raise KeyError(memory_id)
        fresh = memory_id not in self.opened_ids
        if fresh and self.remaining == 0:
            self.trace.append({"event": "budget_exhausted", "side": side,
                               "memory_id": memory_id})
            raise BudgetExceeded("open budget exhausted")
        self.opened_ids.add(memory_id)
        self.trace.append({"event": "open", "side": side, "memory_id": memory_id,
                           "charged": fresh, "remaining": self.remaining})
        return self.__memories[memory_id]

    def open_many(self, memory_ids: Sequence[str], *, side: str = "default") -> tuple[Memory, ...]:
        """Atomic: reject the entire request if any ID is unknown or budget is insufficient."""
        ids = list(memory_ids)
        if not side:
            raise ValueError("side must be nonempty")
        if any(mid not in self.__memories for mid in ids):
            self.trace.append({"event": "batch_error", "side": side, "error": "unknown_id"})
            raise KeyError("unknown memory ID in batch")
        fresh = len(set(ids) - self.opened_ids)
        if fresh > self.remaining:
            self.trace.append({"event": "batch_error", "side": side, "error": "budget_exhausted",
                               "requested_new": fresh, "remaining": self.remaining})
            raise BudgetExceeded("batch exceeds remaining open budget")
        return tuple(self.open(mid, side=side) for mid in ids)

    def summary(self, *, run_status: str, stop_reason: str, outcome: str) -> dict:
        return {"task_id": self.task.id, "open_budget": self.open_budget,
                "unique_opened": len(self.opened_ids), "query_count": self.query_count,
                "opened_ids": sorted(self.opened_ids), "run_status": run_status,
                "stop_reason": stop_reason, "outcome": outcome,
                "trace": list(self.trace)}



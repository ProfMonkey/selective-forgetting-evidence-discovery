"""Deterministic synthetic datasets with exhaustively checked structural proofs."""

from __future__ import annotations

import random

from .data import Corpus, Memory, Task
from .judge import build_truth

GENERATOR_VERSION = 1


def generate(size: int, seed: int) -> tuple[Corpus, dict, dict]:
    if size not in (1000, 5000):
        raise ValueError("supported generated sizes: 1000 and 5000")
    rng = random.Random(seed)
    task_count = 12 if size == 1000 else 30
    tasks: list[Task] = []
    rows: list[Memory] = []

    def add(subject: str, relation: str, object_id: str, label: str) -> None:
        mid = f"M{len(rows) + 1:05d}"
        rows.append(Memory(mid, subject, relation, object_id, label,
                           f"{subject} {relation} {label}"))

    for i in range(task_count):
        a, b = f"person_{size}_{i}_A", f"person_{size}_{i}_B"
        tasks.append(Task(f"T{i + 1:03d}", a, b))
        # Two independent proof pairs, with their order obscured later.
        for suffix in ("P", "Q"):
            pid = f"project_{i}_{suffix}"
            add(a, "participates", pid, f"Project {suffix}")
            add(b, "participates", pid, f"Project {suffix}")
        # A shared city is a false hub. Same display name is not same project ID.
        add(a, "lives_in", "city_common", "海城")
        add(b, "lives_in", "city_common", "海城")
        add(a, "participates", f"project_{i}_alias_A", "SameName")
        add(b, "participates", f"project_{i}_alias_B", "SameName")
        # One-sided edges and reverse facts add competition without an accidental join.
        add(a, "participates", f"project_{i}_solo", "Solo")
        add(f"person_{i}_X", "participates", f"project_{i}_solo", "Solo")
        add(f"project_{i}_reverse", "participates", a, a)
        # Search-only multi-hop chain with a competing branch and a cycle.
        # These edges are not proof of the shared-project semantic task.
        add(a, "edge", f"bridge_{i}_X", f"bridge_{i}_X")
        add(a, "edge", f"bridge_{i}_U", f"bridge_{i}_U")
        add(f"bridge_{i}_X", "edge", f"bridge_{i}_Z", f"bridge_{i}_Z")
        add(f"bridge_{i}_Z", "edge", f"bridge_{i}_Y", f"bridge_{i}_Y")
        add(f"bridge_{i}_Y", "edge", b, b)
        add(f"bridge_{i}_U", "edge", a, a)

    while len(rows) < size:
        j = len(rows)
        add(f"distractor_{rng.randrange(max(40, size // 3))}",
            "participates" if j % 3 else "mentions",
            f"distractor_project_{rng.randrange(max(20, size // 10))}",
            f"Project {rng.randrange(8)}")
    rng.shuffle(rows)
    corpus = Corpus(tuple(rows), tuple(tasks))
    truth = build_truth(corpus)
    if any(len(pairs) != 2 for pairs in truth["proofs"].values()):
        raise AssertionError("unexpected accidental proof in generated dataset")
    recipe = {"generator_version": GENERATOR_VERSION, "size": size, "seed": seed,
              "task_count": task_count, "rule": "shared_project_same_id_v1",
              "task_splits": {"development": [t.id for i, t in enumerate(tasks) if i % 3 == 0],
                              "validation": [t.id for i, t in enumerate(tasks) if i % 3 == 1],
                              "holdout": [t.id for i, t in enumerate(tasks) if i % 3 == 2]},
              "truth_completeness": "exhaustive for the declared structural rule",
              "purpose": "platform validation, not formal method comparison"}
    return corpus, truth, recipe



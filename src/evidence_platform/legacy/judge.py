"""A narrow, auditable rule: two participates records with the same project ID."""

from __future__ import annotations

from itertools import product

from .data import Corpus, Task


def enumerate_proofs(corpus: Corpus, task: Task) -> tuple[tuple[str, str], ...]:
    left: dict[str, list[str]] = {}
    right: dict[str, list[str]] = {}
    for m in corpus.memories:
        if m.relation != "participates":
            continue
        if m.subject_id == task.subject_a:
            left.setdefault(m.object_id, []).append(m.id)
        if m.subject_id == task.subject_b:
            right.setdefault(m.object_id, []).append(m.id)
    proofs = {(a, b) for project in left.keys() & right.keys()
              for a, b in product(left[project], right[project])}
    return tuple(sorted(proofs))


def build_truth(corpus: Corpus) -> dict:
    corpus.validate()
    return {"schema_version": 1, "rule": "shared_project_same_id_v1",
            "proofs": {task.id: [list(p) for p in enumerate_proofs(corpus, task)]
                       for task in corpus.tasks}}


def validate_truth(corpus: Corpus, truth: dict) -> None:
    expected = build_truth(corpus)
    if truth != expected:
        raise ValueError("truth differs from exhaustive proofs under the declared structural rule")


def evaluate_candidates(candidate_ids: list[str] | tuple[str, ...],
                        task_id: str, truth: dict) -> dict:
    if task_id not in truth["proofs"]:
        raise KeyError(task_id)
    proofs = [set(pair) for pair in truth["proofs"][task_id]]
    candidates = set(candidate_ids)
    contributors = set().union(*proofs) if proofs else set()
    found = sum(proof <= candidates for proof in proofs)
    return {"task_id": task_id, "known_proofs": len(proofs), "found_proofs": found,
            "found_any_proof": found > 0,
            "contributor_recall": len(contributors & candidates) / len(contributors)
            if contributors else None,
            "proof_coverage": found / len(proofs) if proofs else None,
            "candidate_count": len(candidates)}


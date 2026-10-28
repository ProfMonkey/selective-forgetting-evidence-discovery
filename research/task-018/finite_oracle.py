"""Independent, stdlib-only finite support-set oracle for Task 018.

This module imports no production package. It implements a bounded D01-inspired
rule fragment and is not a claim to implement every pending D01 rule.
"""
from __future__ import annotations
from dataclasses import dataclass
from itertools import combinations
from math import inf
from typing import Iterable, Mapping


@dataclass(frozen=True, order=True)
class Fact:
    subject: str
    relation: str
    object: str
    polarity: int = 1
    start: int | None = 0
    end: int | None = 1
    context: str = "default"
    time_kind: str = "interval"

    def __post_init__(self):
        if not self.subject or not self.relation or not self.object:
            raise ValueError("EMPTY_FACT_FIELD")
        if self.polarity not in (-1, 1):
            raise ValueError("BAD_POLARITY")
        if self.time_kind not in {"interval", "unknown", "timeless"}:
            raise ValueError("BAD_TIME_KIND")
        if self.time_kind == "timeless":
            object.__setattr__(self, "start", 0)
            object.__setattr__(self, "end", 1)
        if self.time_kind == "interval" and _lo(self.start) >= _hi(self.end):
            raise ValueError("EMPTY_INTERVAL")


def _lo(x):
    return -inf if x is None else x


def _hi(x):
    return inf if x is None else x


@dataclass(frozen=True)
class Rules:
    transitive: frozenset[str] = frozenset({"link"})
    inverse: tuple[tuple[str, str], ...] = ()
    conversions: tuple[tuple[str, str], ...] = ()
    alias: bool = True
    interval_coverage: frozenset[str] = frozenset({"link"})


def synthetic_fact(subject: str, relation: str, object_: str, *, start=0, end=1,
                   context="default") -> Fact:
    """Map the legacy synthetic not_link token to an explicit negative link."""
    if relation == "not_link":
        return Fact(subject, "link", object_, -1, start, end, context)
    return Fact(subject, relation, object_, 1, start, end, context)


def _combine(a: Fact, b: Fact, relation: str, subject: str, object_: str,
             polarity: int | None = None) -> Fact | None:
    if a.context != b.context or "unknown" in (a.time_kind, b.time_kind):
        return None
    p = a.polarity if polarity is None else polarity
    if a.time_kind == b.time_kind == "timeless":
        return Fact(subject, relation, object_, p, 0, 1, a.context, "timeless")
    intervals = [x for x in (a, b) if x.time_kind != "timeless"]
    lo = max(_lo(x.start) for x in intervals)
    hi = min(_hi(x.end) for x in intervals)
    if lo >= hi:
        return None
    return Fact(subject, relation, object_, p,
                None if lo == -inf else int(lo),
                None if hi == inf else int(hi), a.context, "interval")


def closure(facts: Iterable[Fact], rules: Rules) -> frozenset[Fact]:
    known = {f for f in facts if f.time_kind != "unknown"}
    while True:
        added: set[Fact] = set()
        snapshot = tuple(known)
        for a in snapshot:
            for rel, inverse_rel in rules.inverse:
                if a.relation == rel:
                    added.add(Fact(a.object, inverse_rel, a.subject, a.polarity,
                                   a.start, a.end, a.context, a.time_kind))
            for rel, target_rel in rules.conversions:
                if a.relation == rel:
                    added.add(Fact(a.subject, target_rel, a.object, a.polarity,
                                   a.start, a.end, a.context, a.time_kind))
        for a in snapshot:
            for b in snapshot:
                if a.context != b.context or "unknown" in (a.time_kind, b.time_kind):
                    continue
                if (a.relation == b.relation and a.relation in rules.transitive
                        and a.object == b.subject and a.polarity == b.polarity == 1):
                    f = _combine(a, b, a.relation, a.subject, b.object)
                    if f is not None:
                        added.add(f)
                if rules.alias and a.relation == "alias" and a.polarity == 1 and b.relation != "alias":
                    for old, new in ((a.subject, a.object), (a.object, a.subject)):
                        if b.subject == old:
                            f = _combine(a, b, b.relation, new, b.object, b.polarity)
                            if f is not None:
                                added.add(f)
                        if b.object == old:
                            f = _combine(a, b, b.relation, b.subject, new, b.polarity)
                            if f is not None:
                                added.add(f)
        delta = added - known
        if not delta:
            return frozenset(known)
        known.update(delta)


def _same_claim(f: Fact, g: Fact) -> bool:
    return (f.subject, f.relation, f.object, f.polarity, f.context) == (
        g.subject, g.relation, g.object, g.polarity, g.context)


def _covers(f: Fact, g: Fact) -> bool:
    if not _same_claim(f, g) or "unknown" in (f.time_kind, g.time_kind):
        return False
    if f.time_kind == "timeless":
        return True
    if g.time_kind == "timeless":
        return False
    return _lo(f.start) <= _lo(g.start) and _hi(f.end) >= _hi(g.end)


def _interval_union_covers(facts: Iterable[Fact], goal: Fact) -> bool:
    if goal.time_kind != "interval":
        return False
    windows = []
    for f in facts:
        if not _same_claim(f, goal) or f.time_kind == "unknown":
            continue
        if f.time_kind == "timeless":
            return True
        lo, hi = max(_lo(goal.start), _lo(f.start)), min(_hi(goal.end), _hi(f.end))
        if lo < hi:
            windows.append((lo, hi))
    end = _lo(goal.start)
    for lo, hi in sorted(windows):
        if lo <= end:
            end = max(end, hi)
    return end >= _hi(goal.end)


def entails(records: Mapping[str, Iterable[Fact]], record_ids: Iterable[str],
            goals: Iterable[Fact], rules: Rules) -> bool:
    goals = tuple(goals)
    if not goals or any(g.time_kind == "unknown" for g in goals):
        return False
    selected = [f for rid in record_ids for f in records[rid]]
    derived = closure(selected, rules)
    for goal in goals:
        if any(_covers(f, goal) for f in derived):
            continue
        if goal.relation in rules.interval_coverage and _interval_union_covers(derived, goal):
            continue
        return False
    return True


def all_supporting_subsets(records: Mapping[str, Iterable[Fact]], goals: Iterable[Fact],
                           rules: Rules) -> frozenset[frozenset[str]]:
    ids = tuple(sorted(records))
    goals = tuple(goals)
    valid = set()
    for n in range(len(ids) + 1):
        for chosen in combinations(ids, n):
            if entails(records, chosen, goals, rules):
                valid.add(frozenset(chosen))
    return frozenset(valid)


def minimal_supports(records: Mapping[str, Iterable[Fact]], goals: Iterable[Fact],
                     rules: Rules) -> frozenset[frozenset[str]]:
    valid = all_supporting_subsets(records, goals, rules)
    ordered = sorted(valid, key=lambda x: (len(x), tuple(sorted(x))))
    minimal = []
    for candidate in ordered:
        if not any(previous < candidate for previous in minimal):
            minimal.append(candidate)
    return frozenset(minimal)


def minimal_fact_supports(records: Mapping[str, Iterable[Fact]], goals: Iterable[Fact],
                          rules: Rules) -> frozenset[frozenset[Fact]]:
    unique = sorted({f for facts in records.values() for f in facts})
    fact_records = {f"fact_{i}": (fact,) for i, fact in enumerate(unique)}
    ids = tuple(fact_records)
    goals = tuple(goals)
    valid = []
    for n in range(len(ids) + 1):
        for chosen in combinations(ids, n):
            if entails(fact_records, chosen, goals, rules):
                valid.append(frozenset(fact_records[x][0] for x in chosen))
    minimal = []
    for candidate in sorted(valid, key=lambda x: (len(x), tuple(sorted(x)))):
        if not any(previous < candidate for previous in minimal):
            minimal.append(candidate)
    return frozenset(minimal)


def path_supports(edges: Iterable[tuple[str, str, str]], source: str,
                  target: str) -> frozenset[frozenset[str]]:
    adjacency: dict[str, list[tuple[str, str]]] = {}
    for rid, a, b in edges:
        adjacency.setdefault(a, []).append((rid, b))
    paths: set[frozenset[str]] = set()
    def visit(node: str, visited: frozenset[str], used: tuple[str, ...]):
        for rid, nxt in adjacency.get(node, []):
            if nxt == target:
                paths.add(frozenset((*used, rid)))
            elif nxt not in visited:
                visit(nxt, visited | {nxt}, (*used, rid))
    visit(source, frozenset({source}), ())
    ordered = sorted(paths, key=lambda x: (len(x), tuple(sorted(x))))
    minimal = []
    for candidate in ordered:
        if not any(previous < candidate for previous in minimal):
            minimal.append(candidate)
    return frozenset(minimal)


def exhaustive_graph_audit() -> dict:
    nodes = ("a", "b", "c")
    possible = [(u, v) for u in nodes for v in nodes]
    graph_count = target_count = subset_checks = 0
    rules = Rules(transitive=frozenset({"link"}), interval_coverage=frozenset({"link"}))
    for mask in range(1 << len(possible)):
        selected_edges = [edge for i, edge in enumerate(possible) if mask & (1 << i)]
        records = {f"e{i}": (Fact(u, "link", v),) for i, (u, v) in enumerate(selected_edges)}
        edge_rows = [(rid, facts[0].subject, facts[0].object) for rid, facts in records.items()]
        graph_count += 1
        subset_checks += 2 ** len(selected_edges) * 6
        for source in nodes:
            for target in nodes:
                if source == target:
                    continue
                target_count += 1
                goal = Fact(source, "link", target)
                brute = minimal_supports(records, (goal,), rules)
                path = path_supports(edge_rows, source, target)
                if brute != path:
                    raise AssertionError({"mask": mask, "edges": selected_edges,
                                          "goal": (source, target), "brute": sorted(map(sorted, brute)),
                                          "path": sorted(map(sorted, path))})
    return {"graphs": graph_count, "ordered_nonreflexive_targets": target_count,
            "subset_target_checks": subset_checks,
            "comparison": "subset-enumeration vs simple-path enumeration", "status": "PASS"}


def generator_template_fixtures():
    def f(a, r, b, p=1): return Fact(a, r, b, p)
    common = {
        "mentions": f("a", "mentions", "b"),
        "lives_a": f("a", "lives_in", "hub"),
        "lives_b": f("b", "lives_in", "hub"),
        "self": f("x", "link", "x"),
    }
    raw = {
        "direct": ([f("a", "link", "b")], (f("a", "link", "b"),), [{0}]),
        "multi_hop": ([f("a", "link", "x"), f("x", "link", "b")], (f("a", "link", "b"),), [{0,1}]),
        "multi_end": ([f("a", "link", "x"), f("x", "link", "b"), f("z", "link", "b")], (f("a", "link", "b"), f("z", "link", "b")), [{0,1,2}]),
        "alternative": ([f("a", "link", "x"), f("x", "link", "b"), f("a", "link", "y"), f("y", "link", "b")], (f("a", "link", "b"),), [{0,1},{2,3}]),
        "redundant": ([f("a", "link", "x"), f("x", "link", "b"), f("a", "link", "y"), f("y", "link", "b")], (f("a", "link", "b"),), [{0,1},{2,3}]),
        "false_meeting": ([f("a", "link", "x"), f("b", "link", "x")], (f("a", "link", "b"),), []),
        "same_name": ([f("a", "link", "x"), f("y", "link", "b"), f("x", "label", "z"), f("y", "label", "z")], (f("a", "link", "b"),), []),
        "alias": ([f("a", "link", "x"), f("y", "link", "b"), f("x", "alias", "y")], (f("a", "link", "b"),), [{0,1,2}]),
        "reverse": ([f("x", "inverse_link", "a"), f("x", "link", "b")], (f("a", "link", "b"),), [{0,1}]),
        "cycle": ([f("a", "link", "x"), f("x", "link", "b"), f("x", "link", "a")], (f("a", "link", "b"),), [{0,1}]),
        "contradiction": ([f("a", "link", "b"), f("a", "not_link", "b")], (f("a", "link", "b"),), [{0}]),
        "missing": ([f("a", "link", "x")], (f("a", "link", "b"),), []),
    }
    out = {}
    rules = Rules(transitive=frozenset({"link"}), inverse=(("inverse_link", "link"),),
                 alias=True, interval_coverage=frozenset({"link"}))
    for name, (atoms, goals, expected_indices) in raw.items():
        records = {f"r{i}": (atom,) for i, atom in enumerate(atoms)}
        for key, atom in common.items():
            records[f"noise_{key}"] = (atom,)
        expected = frozenset(frozenset(f"r{i}" for i in ids) for ids in expected_indices)
        actual = minimal_supports(records, goals, rules)
        if name == "contradiction":
            negative = (Fact("a", "not_link", "b"),)
            neg_actual = minimal_supports(records, negative, rules)
            if neg_actual != frozenset({frozenset({"r1"})}):
                raise AssertionError({"fixture": name, "negative_supports": neg_actual})
        if actual != expected:
            raise AssertionError({"fixture": name, "expected": sorted(map(sorted, expected)),
                                  "actual": sorted(map(sorted, actual))})
        out[name] = {"record_count": len(records), "expected_minimal_supports": len(expected), "status": "PASS"}
    return out

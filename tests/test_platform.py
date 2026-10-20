import json
import tempfile
import unittest
from pathlib import Path

from evidence_platform.legacy.access import AccessGate, BudgetExceeded, SearchHit
from evidence_platform.legacy.data import load_dataset, save_dataset
from evidence_platform.legacy.fixtures import tiny
from evidence_platform.legacy.generate import generate
from evidence_platform.legacy.judge import build_truth, evaluate_candidates, validate_truth


class StubProvider:
    """Explicit scripted responses, not a research search method."""

    def __init__(self, response):
        self.response = response

    def search(self, query, limit):
        return [SearchHit(mid) for mid in self.response[query]][:limit]


class PlatformTests(unittest.TestCase):
    def setUp(self):
        self.corpus, self.truth, self.recipe = tiny()

    def test_two_proofs_and_reject_false_meetings(self):
        self.assertEqual(self.truth["proofs"]["T1"], [["M1", "M2"], ["M3", "M4"]])
        for ids in (["M5", "M6"], ["M7", "M8"], ["M9"], ["M10"]):
            self.assertFalse(evaluate_candidates(ids, "T1", self.truth)["found_any_proof"])
        self.assertEqual(evaluate_candidates(["M1", "M2", "M3", "M4"], "T1", self.truth)["found_proofs"], 2)
        self.assertEqual(evaluate_candidates(["M1", "M2"], "T1", self.truth)["contributor_recall"], .5)

    def test_access_and_two_sides(self):
        gate = AccessGate(self.corpus.tasks[0], self.corpus.memories,
                          StubProvider({"left": ["M1", "M5"], "right": ["M1", "M2"]}), 1)
        self.assertEqual([h.memory_id for h in gate.search("left", 2, side="A")], ["M1", "M5"])
        self.assertEqual(gate.open("M1", side="A").text, "林舟参加项目 P")
        self.assertEqual(gate.open("M1", side="B").id, "M1")
        with self.assertRaises(BudgetExceeded):
            gate.open("M2", side="B")
        self.assertEqual(gate.remaining, 0)
        self.assertEqual([e["charged"] for e in gate.trace if e["event"] == "open"], [True, False])
        self.assertEqual(gate.summary(run_status="completed", stop_reason="budget", outcome="candidate")["stop_reason"], "budget")

    def test_atomic_batch_and_unknown(self):
        gate = AccessGate(self.corpus.tasks[0], self.corpus.memories, StubProvider({}), 1)
        with self.assertRaises(BudgetExceeded):
            gate.open_many(["M1", "M2"])
        self.assertEqual(gate.remaining, 1)
        with self.assertRaises(KeyError):
            gate.open_many(["M1", "bad"])
        self.assertEqual(gate.remaining, 1)
        self.assertEqual([m.id for m in gate.open_many(["M1", "M1"])], ["M1", "M1"])

    def test_scripted_path_access_is_not_semantic_proof(self):
        provider = StubProvider({"A": ["M11", "M12"], "X": ["M13"],
                                 "B-in": ["M15", "M16"], "Y-in": ["M14"]})
        gate = AccessGate(self.corpus.tasks[0], self.corpus.memories, provider, 6)
        a = gate.search("A", 2, side="left")
        b = gate.search("B-in", 2, side="right")
        self.assertEqual([h.memory_id for h in a], ["M11", "M12"])
        self.assertEqual([h.memory_id for h in b], ["M15", "M16"])
        gate.open_many([h.memory_id for h in a], side="left")
        gate.open_many([h.memory_id for h in b], side="right")
        self.assertEqual([h.memory_id for h in gate.search("X", 1, side="left")], ["M13"])
        self.assertEqual([h.memory_id for h in gate.search("Y-in", 1, side="right")], ["M14"])
        gate.open("M13", side="left")
        gate.open("M14", side="right")
        self.assertEqual(gate.remaining, 0)
        self.assertFalse(evaluate_candidates(sorted(gate.opened_ids), "T1", self.truth)["found_any_proof"])

    def test_provider_errors_and_hidden_truth_independence(self):
        gate = AccessGate(self.corpus.tasks[0], self.corpus.memories, StubProvider({"q": ["M1"]}), 1)
        self.assertEqual(gate.search("q", 1), (SearchHit("M1"),))
        before = list(gate.trace)
        altered_truth = json.loads(json.dumps(self.truth))
        altered_truth["proofs"]["T1"] = []
        self.assertNotEqual(altered_truth, self.truth)
        self.assertEqual(gate.search("q", 1), (SearchHit("M1"),))
        self.assertEqual(gate.trace[-1], before[-1])
        with self.assertRaises(KeyError):
            gate.search("missing", 1)
        self.assertEqual(gate.trace[-1]["event"], "search_error")

    def test_zero_denominator_and_truth_tamper(self):
        empty = build_truth(self.corpus)
        empty["proofs"]["T1"] = []
        self.assertIsNone(evaluate_candidates([], "T1", empty)["proof_coverage"])
        with self.assertRaises(ValueError):
            validate_truth(self.corpus, empty)

    def test_round_trip_and_tamper(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "tiny"
            save_dataset(folder, self.corpus, self.truth, recipe=self.recipe)
            loaded, truth, _ = load_dataset(folder)
            self.assertEqual(loaded, self.corpus)
            validate_truth(loaded, truth)
            with self.assertRaises(FileExistsError):
                save_dataset(folder, self.corpus, self.truth, recipe=self.recipe)
            public = folder / "public.json"
            public.write_text(public.read_text(encoding="utf-8").replace("M1", "BAD"), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_dataset(folder)

    def test_generated_sizes_deterministic_and_exhaustive(self):
        for size in (1000, 5000):
            corpus, truth, recipe = generate(size, 20261020)
            same, again, _ = generate(size, 20261020)
            self.assertEqual(corpus, same)
            self.assertEqual(truth, again)
            self.assertEqual(len(corpus.memories), size)
            self.assertEqual(len(truth["proofs"]), recipe["task_count"])
            splits = recipe["task_splits"]
            self.assertEqual(set().union(*map(set, splits.values())), set(truth["proofs"]))
            self.assertEqual(sum(map(len, splits.values())), recipe["task_count"])
            self.assertTrue(any(m.relation == "edge" for m in corpus.memories))
            validate_truth(corpus, truth)


if __name__ == "__main__":
    unittest.main()


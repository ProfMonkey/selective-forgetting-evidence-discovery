import unittest
from finite_oracle import (Fact, Rules, minimal_supports, minimal_fact_supports,
                           exhaustive_graph_audit, generator_template_fixtures,
                           all_supporting_subsets)


class IndependentOracleTests(unittest.TestCase):
    def test_exhaustive_all_three_node_directed_graphs(self):
        result = exhaustive_graph_audit()
        self.assertEqual(result["graphs"], 512)
        self.assertEqual(result["ordered_nonreflexive_targets"], 3072)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["subset_target_checks"], 118098)

    def test_all_twelve_generator_template_shapes(self):
        result = generator_template_fixtures()
        self.assertEqual(len(result), 12)
        self.assertTrue(all(x["status"] == "PASS" for x in result.values()))

    def test_duplicate_sources_are_distinct_record_supports_not_new_fact_routes(self):
        f = Fact("a", "link", "b")
        records = {"source_1": (f,), "source_2": (f,)}
        goal = (Fact("a", "link", "b"),)
        self.assertEqual(minimal_supports(records, goal, Rules()),
                         frozenset({frozenset({"source_1"}), frozenset({"source_2"})}))
        self.assertEqual(minimal_fact_supports(records, goal, Rules()), frozenset({frozenset({f})}))

    def test_inclusion_minimal_is_not_shortest(self):
        records = {"direct": (Fact("a", "link", "b"),),
                   "left": (Fact("a", "link", "x"),), "right": (Fact("x", "link", "b"),)}
        self.assertEqual(minimal_supports(records, (Fact("a", "link", "b"),), Rules()),
                         frozenset({frozenset({"direct"}), frozenset({"left", "right"})}))

    def test_conjunction_requires_all_goals_and_shared_multifact_record_is_valid(self):
        a, c = Fact("a", "link", "b"), Fact("c", "link", "d")
        records = {"both": (a, c), "first": (a,), "second": (c,)}
        self.assertEqual(minimal_supports(records, (a, c), Rules()),
                         frozenset({frozenset({"both"}), frozenset({"first", "second"})}))

    def test_half_open_time_boundary_and_gap(self):
        left = Fact("a", "link", "b", start=0, end=1)
        right = Fact("a", "link", "b", start=1, end=2)
        gap = Fact("a", "link", "b", start=2, end=3)
        goal = Fact("a", "link", "b", start=0, end=2)
        rules = Rules(interval_coverage=frozenset({"link"}))
        self.assertTrue(minimal_supports({"left": (left,), "right": (right,)}, (goal,), rules))
        self.assertFalse(minimal_supports({"left": (left,), "gap": (gap,)}, (goal,), rules))

    def test_context_and_unknown_time_do_not_support_goal(self):
        goal = Fact("a", "link", "b", start=0, end=1, context="work")
        wrong = Fact("a", "link", "b", start=0, end=1, context="home")
        unknown = Fact("a", "link", "b", start=None, end=None, time_kind="unknown", context="work")
        self.assertFalse(minimal_supports({"wrong": (wrong,)}, (goal,), Rules()))
        self.assertFalse(minimal_supports({"unknown": (unknown,)}, (goal,), Rules()))

    def test_alias_is_an_explicit_costed_premise(self):
        records = {"left": (Fact("a", "link", "x"),), "right": (Fact("y", "link", "b"),),
                   "alias": (Fact("x", "alias", "y"),)}
        self.assertEqual(minimal_supports(records, (Fact("a", "link", "b"),), Rules()),
                         frozenset({frozenset({"left", "right", "alias"})}))
        self.assertFalse(minimal_supports({k:v for k,v in records.items() if k!="alias"},
                                          (Fact("a", "link", "b"),), Rules()))

    def test_inverse_mapping_is_explicit_and_directional(self):
        records = {"manages": (Fact("alice", "manages", "bob"),)}
        rules = Rules(inverse=(("manages", "reports_to"),))
        self.assertEqual(minimal_supports(records, (Fact("bob", "reports_to", "alice"),), rules),
                         frozenset({frozenset({"manages"})}))
        self.assertFalse(minimal_supports(records, (Fact("alice", "reports_to", "bob"),), rules))

    def test_contradiction_does_not_explode_or_erase_positive_support(self):
        records = {"positive": (Fact("a", "link", "b", 1),),
                   "negative": (Fact("a", "link", "b", -1),)}
        self.assertEqual(minimal_supports(records, (Fact("a", "link", "b", 1),), Rules()),
                         frozenset({frozenset({"positive"})}))
        self.assertEqual(minimal_supports(records, (Fact("a", "link", "b", -1),), Rules()),
                         frozenset({frozenset({"negative"})}))
        self.assertFalse(minimal_supports(records, (Fact("a", "link", "c", 1),), Rules()))

    def test_cycle_cannot_create_empty_or_spurious_support(self):
        records = {"ab": (Fact("a", "link", "b"),), "bc": (Fact("b", "link", "c"),),
                   "ca": (Fact("c", "link", "a"),)}
        self.assertEqual(minimal_supports(records, (Fact("a", "link", "c"),), Rules()),
                         frozenset({frozenset({"ab", "bc"})}))
        self.assertEqual(minimal_supports(records, (Fact("a", "link", "a"),), Rules()),
                         frozenset({frozenset({"ab", "bc", "ca"})}))

    def test_all_supporting_subsets_contain_minimal_ones(self):
        records = {"d": (Fact("a", "link", "b"),), "x": (Fact("a", "link", "c"),),
                   "y": (Fact("c", "link", "b"),), "noise": (Fact("q", "link", "r"),)}
        goal = (Fact("a", "link", "b"),)
        all_valid = all_supporting_subsets(records, goal, Rules())
        minimal = minimal_supports(records, goal, Rules())
        self.assertTrue(minimal <= all_valid)
        self.assertTrue(all(any(m <= v for m in minimal) for v in all_valid))

    def test_conversion_rule_is_explicit(self):
        records = {"employment": (Fact("alice", "employed_by", "acme"),)}
        rules = Rules(conversions=(("employed_by", "works_for"),))
        self.assertEqual(minimal_supports(records, (Fact("alice", "works_for", "acme"),), rules),
                         frozenset({frozenset({"employment"})}))
        self.assertFalse(minimal_supports(records, (Fact("alice", "works_for", "acme"),), Rules()))

    def test_transitive_temporal_intersection_requires_nonempty_overlap(self):
        left, right = Fact("a", "link", "x", start=0, end=5), Fact("x", "link", "b", start=4, end=9)
        goal, gap = Fact("a", "link", "b", start=4, end=5), Fact("a", "link", "b", start=5, end=6)
        rules = Rules(transitive=frozenset({"link"}), interval_coverage=frozenset())
        self.assertEqual(minimal_supports({"left": (left,), "right": (right,)}, (goal,), rules),
                         frozenset({frozenset({"left", "right"})}))
        self.assertFalse(minimal_supports({"left": (left,), "right": (right,)}, (gap,), rules))

    def test_shape_only_truth_validator_cannot_prove_completeness(self):
        records = {"direct": (Fact("a", "link", "b"),), "left": (Fact("a", "link", "x"),),
                   "right": (Fact("x", "link", "b"),)}
        complete = minimal_supports(records, (Fact("a", "link", "b"),), Rules())
        claimed, gold_ids = frozenset({frozenset({"direct"})}), {"direct"}
        shape_check_passes = gold_ids == set().union(*(set(s) for s in claimed))
        self.assertTrue(shape_check_passes)
        self.assertEqual(len(complete), 2)
        self.assertNotEqual(claimed, complete)

    def test_two_minimal_routes_share_an_intermediate_fact(self):
        records = {"ax": (Fact("a", "link", "x"),), "xb": (Fact("x", "link", "b"),),
                   "bd": (Fact("b", "link", "d"),), "xc": (Fact("x", "link", "c"),),
                   "cd": (Fact("c", "link", "d"),)}
        self.assertEqual(minimal_supports(records, (Fact("a", "link", "d"),), Rules()),
                         frozenset({frozenset({"ax", "xb", "bd"}), frozenset({"ax", "xc", "cd"})}))

    def test_alias_chain_keeps_every_required_alias_premise(self):
        records = {"ab_alias": (Fact("a", "alias", "b"),), "bc_alias": (Fact("b", "alias", "c"),),
                   "cd": (Fact("c", "link", "d"),)}
        self.assertEqual(minimal_supports(records, (Fact("a", "link", "d"),), Rules()),
                         frozenset({frozenset({"ab_alias", "bc_alias", "cd"})}))


if __name__ == "__main__":
    unittest.main(verbosity=2)

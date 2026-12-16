import unittest
import engine


def _collect_statuses(node):
    """Collect all node status values across a proof tree."""
    statuses = {node["status"]}
    for child in node.get("children", []):
        statuses |= _collect_statuses(child)
    return statuses


class EngineTests(unittest.TestCase):
    # --- Facts & Knowledge Base integrity ---
    def test_districts_count_and_bengaluru_south(self):
        districts = [h[1] for h, _ in engine.KB if h[0] == "district"]
        self.assertEqual(len(districts), 31)
        self.assertIn("bengaluru_south", districts)
        self.assertNotIn("ramanagara", districts)

    def test_divisions_and_coastal_facts(self):
        self.assertEqual(engine.query("in_division(D, belagavi)") and len(engine.query("in_division(D, belagavi)")), 7)
        self.assertEqual(len(engine.query("in_division(D, kalaburagi)")), 7)
        self.assertEqual(len(engine.query("in_division(D, bengaluru)")), 9)
        self.assertEqual(len(engine.query("in_division(D, mysuru)")), 8)
        self.assertEqual(
            set(engine.query("coastal_district(X)")),
            {"X = uttara_kannada", "X = udupi", "X = dakshina_kannada"},
        )

    def test_each_border_stored_once(self):
        borders = [(h[1], h[2]) for h, _ in engine.KB if h[0] == "border"]
        normalized = [frozenset((a, b)) for a, b in borders]
        self.assertEqual(len(borders), len(set(normalized)))
        for a, b in borders:
            self.assertNotEqual(a, b)

    # --- Symmetry ---
    def test_borders_work_both_ways(self):
        self.assertEqual(engine.query("adjacent(bidar, kalaburagi)"), ["true"])
        self.assertEqual(engine.query("adjacent(kalaburagi, bidar)"), ["true"])
        self.assertEqual(engine.query("adjacent(kodagu, hassan)"), ["true"])
        self.assertEqual(engine.query("adjacent(hassan, kodagu)"), ["true"])

    # --- False queries ---
    def test_false_goals(self):
        self.assertEqual(engine.query("adjacent(bidar, mysuru)"), ["false"])
        self.assertEqual(engine.query("coast(bengaluru_urban)"), ["false"])
        self.assertEqual(engine.query("same_division(bidar, mysuru)"), ["false"])

    # --- Conjunctions & Rules ---
    def test_conjunction(self):
        self.assertEqual(
            engine.query("adjacent(hassan, X), coastal_district(X)"),
            ["X = dakshina_kannada"],
        )
        self.assertEqual(
            set(engine.query("in_division(X, mysuru), coastal_district(X)")),
            {"X = udupi", "X = dakshina_kannada"},
        )

    def test_common_neighbour_and_inter_division_border(self):
        self.assertEqual(
            set(engine.query("common_neighbour(udupi, haveri, Z)")),
            {"Z = uttara_kannada", "Z = shivamogga"},
        )
        self.assertEqual(
            engine.query("inter_division_border(udupi, shivamogga)"),
            ["true"],
        )
        self.assertEqual(
            engine.query("inter_division_border(udupi, dakshina_kannada)"),
            ["false"],
        )

    # --- Negation as failure & neq ---
    def test_negation_landlocked_and_two_hops(self):
        self.assertEqual(engine.query("landlocked(bengaluru_urban)"), ["true"])
        self.assertEqual(engine.query("landlocked(udupi)"), ["false"])
        self.assertEqual(len(engine.query("landlocked(X)")), 28)

        # udupi and hassan are 2 hops apart (via chikkamagaluru) and not adjacent
        self.assertEqual(engine.query("two_hops(udupi, hassan)"), ["true"])
        # udupi and shivamogga are directly adjacent, so not(adjacent(...)) fails
        self.assertEqual(engine.query("two_hops(udupi, shivamogga)"), ["false"])
        # neq(X, Y) prevents a district from matching itself in same_division
        self.assertEqual(engine.query("same_division(mysuru, mysuru)"), ["false"])
        self.assertEqual(engine.query("same_division(mysuru, mandya)"), ["true"])

    # --- Shortest route via iterative deepening ---
    def test_shortest_route(self):
        paths = engine.query("route(bidar, chamarajanagar, P)")
        self.assertTrue(len(paths) >= 1)
        first = paths[0]
        self.assertEqual(first.count("->"), 8)
        for p in paths:
            nodes = p.split("= ", 1)[1].split(" -> ")
            self.assertEqual(len(nodes), len(set(nodes)), f"Repeated district in route: {p}")

        self.assertEqual(engine.query("route(bidar, bidar, P)"), ["P = bidar"])
        self.assertEqual(
            set(engine.query("route(udupi, hassan, P)")),
            {
                "P = udupi -> chikkamagaluru -> hassan",
                "P = udupi -> dakshina_kannada -> hassan",
            },
        )

    # --- Proof tree (success and failure branches) ---
    def test_proof_tree_records_success_and_failure_branches(self):
        res = engine.query_with_proof("adjacent(hassan, X), coastal_district(X)")
        self.assertEqual(res["answers"], ["X = dakshina_kannada"])
        tree = res["proof_tree"]
        self.assertEqual(tree["status"], "success")
        statuses = _collect_statuses(tree)
        self.assertIn("success", statuses)
        self.assertIn("failure", statuses)

        fail_res = engine.query_with_proof("adjacent(bidar, mysuru)")
        self.assertEqual(fail_res["answers"], ["false"])
        self.assertEqual(fail_res["proof_tree"]["status"], "failure")

    # --- Invalid inputs ---
    def test_invalid_inputs(self):
        invalid_queries = [
            "",
            "   ",
            "adjacent(mysuru, X",
            "adjacent(mysuru, X))",
            "adjacent(mysuru, )",
            "mysuru",
            "adjacent(goa, X)",
            "unknown_rule(mysuru, X)",
            "adjacent(mysuru)",
            "not(adjacent(mysuru, X), coast(X))",
            "neq(X)",
            "route(X, mysuru, P)",
            "route(bengaluru, mysuru, P)",
            "adjacent(123, X)",
        ]
        for q in invalid_queries:
            with self.subTest(query=q):
                with self.assertRaises(ValueError):
                    engine.query(q)


if __name__ == "__main__":
    unittest.main()

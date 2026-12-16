import unittest, engine

class EngineTests(unittest.TestCase):
    def test_districts(self):
        self.assertEqual(sum(h[0] == "district" for h, _ in engine.KB), 31)
    def test_borders_work_both_ways(self):
        self.assertEqual(engine.query("adjacent(bidar, kalaburagi)"), ["true"])
        self.assertEqual(engine.query("adjacent(kalaburagi, bidar)"), ["true"])
    def test_false_goal(self):
        self.assertEqual(engine.query("adjacent(bidar, mysuru)"), ["false"])
    def test_conjunction(self):
        self.assertEqual(engine.query("adjacent(hassan, X), coastal_district(X)"),
                         ["X = dakshina_kannada"])
    def test_shortest_route(self):
        first = engine.query("route(bidar, chamarajanagar, P)")[0]
        self.assertEqual(first.count("->"), 8)
    def test_unknown_name(self):
        with self.assertRaises(ValueError):
            engine.query("adjacent(goa, X)")

if __name__ == "__main__":
    unittest.main()

"""tune_mopso.score: a run that finds the whole exact front scores 1.0."""

import unittest

import networkx as nx

from module2_tier1_moastar import TierOneEngine
from tune_mopso import BASE, score


class ScoreTests(unittest.TestCase):
    def test_full_front_scores_one(self):
        G = nx.DiGraph()
        for u, v, d, e, r in ((0, 1, 1, 1, 3), (1, 3, 1, 1, 3), (0, 2, 2, 2, 1), (2, 3, 2, 2, 1)):
            G.add_edge(u, v, distance=d, energy=e, risk=r, cost=[d, e, r])
        for n in G.nodes:
            G.nodes[n].update(lat=12.98, lon=80.25)
        exact = TierOneEngine(G, 0, 3).run()
        row = score(("base", {**BASE, "swarm_size": 6, "iterations": 3}, "toy", G, 0, 3, exact, 1))
        self.assertEqual(row["exact_size"], 2)
        self.assertAlmostEqual(row["share"], 1.0)
        self.assertAlmostEqual(row["hv_ratio"], 1.0)


if __name__ == "__main__":
    unittest.main()

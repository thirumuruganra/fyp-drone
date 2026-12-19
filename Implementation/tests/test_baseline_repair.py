"""Route repair used by the MOPSO baseline: blocked prefix nodes are avoided, G is untouched."""

import unittest

import networkx as nx
import numpy as np

from module3_baselines import _repair_path


class RepairPathTests(unittest.TestCase):
    def test_suffix_skips_prefix_nodes_without_copying_or_mutating(self):
        G = nx.DiGraph()
        cheap = dict(distance=1.0, energy=1.0, risk=1.0)
        dear = dict(distance=5.0, energy=5.0, risk=5.0)
        for u, v, a in (("s", "a", cheap), ("a", "s", cheap), ("s", "t", cheap),
                        ("a", "b", dear), ("b", "t", dear)):
            G.add_edge(u, v, **a)
        before = (G.number_of_nodes(), G.number_of_edges())
        w = np.array([1.0, 0.0, 0.0])
        self.assertEqual(_repair_path(G, ["s", "a"], "t", w), ["s", "a", "b", "t"])   # not back via s
        self.assertIsNone(_repair_path(G, ["b", "a"], "b", w))                         # target blocked
        self.assertEqual((G.number_of_nodes(), G.number_of_edges()), before)


if __name__ == "__main__":
    unittest.main()

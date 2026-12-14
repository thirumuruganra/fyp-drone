import sys
import unittest
from pathlib import Path

import networkx as nx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run_weight_sensitivity as ws

FRAGILE = [(5, 1, 1, 3)]          # risk-heavy tags: w_risk 0.67


class PickTests(unittest.TestCase):
    def test_weight_change_that_flips_a_pick(self):
        base = [([1.0, 1.0, 2.0], [0, 1]), ([2.0, 2.0, 1.0], [0, 2, 1])]
        self.assertEqual(ws.picks(base, FRAGILE), [(0, 2, 1)])        # lowest risk wins
        # risk of the second route triples: it is now dominated, dropped, the first route is picked
        worse = [([1.0, 1.0, 2.0], [0, 1]), ([2.0, 2.0, 3.0], [0, 2, 1])]
        self.assertEqual(ws.picks(worse, FRAGILE), [(0, 1)])

    def test_uniform_risk_scaling_keeps_the_pick(self):
        # Tier 2 min-max normalises, so scaling every route's risk alike cannot move the pick
        scaled = [([1.0, 1.0, 3.0], [0, 1]), ([2.0, 2.0, 1.5], [0, 2, 1])]
        self.assertEqual(ws.picks(scaled, FRAGILE), [(0, 2, 1)])

    def test_recost_sums_edge_costs_along_the_path(self):
        G = nx.DiGraph()
        G.add_edge(0, 1, cost=[1.0, 2.0, 3.0])
        G.add_edge(1, 2, cost=[0.5, 0.5, 0.5])
        self.assertEqual(ws.recost(G, [([0, 0, 0], [0, 1, 2])]), [([1.5, 2.5, 3.5], [0, 1, 2])])

    def test_summary_counts_unchanged_and_effective(self):
        def row(scale, eff, flips):
            r = {"weight": "wind", "scale": scale, "effective": eff, "grid_changed": 0}
            r.update({f"chg_{n}": int(i < flips) for i, n in enumerate(ws.PRESETS)})
            return r
        rows = [row(0.5, 1, 1), row(0.5, 0, 0), row(1.5, 1, 0), row(1.5, 1, 0)]
        t = {(x["scale"]): x for x in ws.summarize(rows)}
        self.assertEqual(t[0.5]["preset_changed"], 1)
        self.assertEqual(t[0.5]["unchanged_pct"], 87.5)              # 1 of 8 picks changed
        self.assertEqual(t[0.5]["unchanged_pct_effective"], 75.0)    # 1 of 4 in the effective case
        self.assertEqual(t[1.5]["unchanged_pct"], 100.0)


if __name__ == "__main__":
    unittest.main()

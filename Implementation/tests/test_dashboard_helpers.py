import json
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path
from types import SimpleNamespace

import networkx as nx


IMPLEMENTATION_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(IMPLEMENTATION_DIR))

import dashboard  # noqa: E402
from dashboard import (_sim_modules, mission_items, plan_between, qgc_missions_dir, route_node_ids,  # noqa: E402
                       route_story, snap_click, tradeoff_svg, save_qgc_plan, select_payload_route, upload_mission)
from module1_graph_builder import AirspaceGraphBuilder  # noqa: E402
from pareto_store import ParetoStore  # noqa: E402


def _geo_graph(**graph_attrs):
    G = nx.DiGraph(**graph_attrs)
    G.add_node("s", lat=12.0, lon=80.0, alt_amsl_m=70.0, agl_m=60.0)
    G.add_node("a", lat=12.001, lon=80.001, alt_amsl_m=72.0, agl_m=61.0)
    G.add_node("t", lat=12.002, lon=80.002, alt_amsl_m=71.0, agl_m=60.0)
    return G, [([1.0, 1.0, 1.0], ["s", "a", "t"])]


class FakeLink:
    """Stands in for SitlLink: echoes uploaded items back as MISSION_ITEM_INT-like messages."""

    def __init__(self, url, timeout):
        self.m = SimpleNamespace(close=lambda: None)

    def upload(self, items):
        self.items = items

    def download(self):
        return [SimpleNamespace(frame=it.frame, command=it.command, param1=it.p1, param2=it.p2, param3=it.p3,
                                x=int(round(it.lat * 1e7)), y=int(round(it.lon * 1e7)), z=it.alt)
                for it in self.items]


class DashboardHelperTests(unittest.TestCase):
    def test_map_click_snaps_and_replans_between_clicked_points(self):
        G = AirspaceGraphBuilder(seed=5)._build_synthetic_graph(36)
        a, b = G.nodes[0], G.nodes[35]
        src = snap_click(G, a["lat"] + 1e-5, a["lon"] - 1e-5)
        dst = snap_click(G, b["lat"], b["lon"])
        self.assertEqual((src, dst), (0, 35))
        with self.assertRaises(ValueError):                       # far off the lattice
            snap_click(G, a["lat"] + 1.0, a["lon"])
        with tempfile.TemporaryDirectory() as tmp, \
                unittest.mock.patch.object(dashboard, "ParetoStore", lambda: ParetoStore(tmp)):
            front, truncated = plan_between(G, src, dst)
        self.assertFalse(truncated)
        self.assertTrue(front)
        self.assertTrue(all(p[0] == 0 and p[-1] == 35 for _, p in front))

    def test_route_node_ids_from_selection_result_path(self):
        class Result:
            path = [{"node": "s"}, {"node": "a"}, {"node": "t"}]

        self.assertEqual(route_node_ids(Result()), ["s", "a", "t"])

    def test_select_payload_route_returns_hold_or_route(self):
        G = nx.DiGraph()
        G.add_node("s", x=0.0, y=0.0, lat=12.0, lon=80.0, agl_m=40.0)
        G.add_node("t", x=1.0, y=1.0, lat=12.1, lon=80.1, agl_m=45.0)
        G.add_edge("s", "t", distance=1.0, energy=1.0, risk=1.0)
        front = [([1.0, 1.0, 1.0], ["s", "t"])]

        result = select_payload_route(G, front, 3, 1, 2, 3, write_outputs=False)

        self.assertTrue(result.hold_advisory or result.path)

    def test_select_payload_route_holds_on_weather_no_go(self):
        G = nx.DiGraph(no_go_reasons=["thunderstorm (WMO code 95)"])
        G.add_node("s", lat=12.0, lon=80.0, agl_m=40.0)
        G.add_node("t", lat=12.001, lon=80.001, agl_m=45.0)
        front = [([0.1, 0.1, 0.1], ["s", "t"])]

        result = select_payload_route(G, front, 3, 1, 2, 3, write_outputs=False)

        self.assertIn("HOLD", result.hold_advisory)
        self.assertEqual(result.path, [])

    def test_qgc_missions_dir_reads_save_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "QGroundControl").mkdir()
            (Path(tmp) / "QGroundControl" / "QGroundControl Daily.ini").write_text(
                "[General]\nsavePath=D:/qgc store\nSettingsVersion=9\n", encoding="utf-8")
            self.assertEqual(qgc_missions_dir(tmp), Path("D:/qgc store") / "Missions")

    def test_qgc_missions_dir_falls_back_without_ini(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(qgc_missions_dir(tmp).name, "missions")

    def test_mission_takes_off_at_depot_and_lands_at_destination(self):
        G, front = _geo_graph()
        result = select_payload_route(G, front, 3, 1, 2, 3, write_outputs=False)

        items, h_home = mission_items(result)

        self.assertEqual(h_home, 10.0)                     # 70 AMSL − 60 AGL under the depot
        self.assertEqual(items[1].command, 22)             # NAV_TAKEOFF
        self.assertEqual(items[-1].command, 21)            # NAV_LAND
        self.assertEqual((items[-1].lat, items[-1].lon), (12.002, 80.002))
        self.assertTrue(all(it.alt > 0 for it in items[1:-1] if it.frame == 3))

    def test_mission_refused_on_hold(self):
        G, front = _geo_graph(no_go_reasons=["gusts"])
        result = select_payload_route(G, front, 3, 1, 2, 3, write_outputs=False)

        with self.assertRaises(ValueError):
            mission_items(result)

    def test_save_qgc_plan_round_trips(self):
        G, front = _geo_graph()
        result = select_payload_route(G, front, 5, 1, 1, 3, write_outputs=False)
        sme, _ = _sim_modules()
        with tempfile.TemporaryDirectory() as tmp:
            plan = save_qgc_plan(result, "fragile_medical", qgc_dir=Path(tmp) / "qgc", local_dir=Path(tmp) / "local")

            back = sme.items_from_plan(json.loads(plan.read_text(encoding="utf-8")))
            self.assertEqual([it.command for it in back], [it.command for it in mission_items(result)[0]])
            self.assertEqual(len(list((Path(tmp) / "local").glob("*.waypoints"))), 1)

    def test_upload_mission_read_back_identical(self):
        G, front = _geo_graph()
        items, _ = mission_items(select_payload_route(G, front, 3, 1, 2, 3, write_outputs=False))

        self.assertEqual(upload_mission(items, "tcp:fake", link_factory=FakeLink), [])

    def test_route_story_counts_strictly_better_routes(self):
        front = [((1.0, 1.0, 5.0), [0]), ((2.0, 2.0, 2.0), [1]), ((2.0, 2.0, 3.0), [2])]
        text = route_story(front, front[2][0], {"distance": 0.2, "energy": 0.2, "risk": 0.6})
        self.assertIn("favours safe air (60%)", text)
        self.assertIn("1 is shorter and 1 is safer", text)

    def test_tradeoff_svg_marks_only_the_pick(self):
        front = [((1.0, 1.0, 5.0), [0]), ((2.0, 2.0, 2.0), [1]), ((2.0, 2.0, 2.0), [2])]
        svg = tradeoff_svg(front, 1)
        self.assertEqual(svg.count("<circle"), 3)
        self.assertEqual(svg.count("class='pick'"), 1)
        self.assertEqual(tradeoff_svg(front, None).count("class='pick'"), 0)


if __name__ == "__main__":
    unittest.main()

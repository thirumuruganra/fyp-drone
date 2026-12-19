import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import _paths  # noqa: F401
import sitl_validation_batch as vb

META = {"items": [None] * 11,                                       # 11 items: route items 3..9, mid = 6
        "weather": {"wind_speed_kmh": 36.0, "wind_dir_from_deg": 225.0},
        "pads": {"depot": {"lat": 13.0, "lon": 80.0}, "dest": {"lat": 13.0 + 1000 / 110574.0, "lon": 80.0}}}


class BatchHelperTests(unittest.TestCase):
    def test_wind_params_from_mission_weather(self):
        p = vb.wind_params(META)
        self.assertEqual((p["SIM_WIND_SPD"], p["SIM_WIND_DIR"], p["SIM_WIND_TURB"]), (10.0, 225.0, 3.0))
        self.assertEqual(vb.wind_params({**META, "weather": {"wind_speed_kmh": 0.0, "wind_dir_from_deg": 0.0}}), {})
        self.assertEqual(vb.wind_params(META, dir_deg=90, speed_ms=4)["SIM_WIND_DIR"], 90)

    def test_fault_events_use_mid_route_item_and_half_distance(self):
        self.assertEqual(vb.fault_events("rc_loss", META), [("seq6", "SIM_RC_FAIL", 1)])
        fence = vb.fault_events("fence", META)
        self.assertEqual(fence[0][0], "t0")
        self.assertAlmostEqual(fence[0][2], 500.0, delta=5.0)
        self.assertEqual(fence[1], ("t0", "FENCE_ENABLE", 1))

    def test_modes_flown_collapses_repeats(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "events.csv"
            with open(f, "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["kind", "wall_s", "sim_s", "name", "value", "ok"])
                for kind, name in (("mode", "AUTO"), ("param", "SIM_RC_FAIL"), ("mode", "RTL"), ("mode", "RTL"), ("mode", "LAND")):
                    w.writerow([kind, 0, 0, name, "", ""])
            self.assertEqual(vb.modes_flown(f), "AUTO>RTL>LAND")
            self.assertEqual(vb.modes_flown(Path(d) / "missing.csv"), "")


if __name__ == "__main__":
    unittest.main()

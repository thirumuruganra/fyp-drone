import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import _paths  # noqa: F401
import sitl_wind_sweep as sw


class WindSweepTests(unittest.TestCase):
    def test_schedule_steps_and_turbulence(self):
        s = sw.schedule([0, 4, 8], dwell_s=10.0, turb_ratio=0.25)
        self.assertEqual([r["t_off_s"] for r in s], [0.0, 10.0, 20.0])
        self.assertEqual([r["turb_ms"] for r in s], [0.0, 1.0, 2.0])

    def test_first_limit_picks_first_exceeding_step(self):
        rows = [{"wind_ms": 0, "max_xtrack_m": 0.2, "max_tilt_deg": 3.0},
                {"wind_ms": 4, "max_xtrack_m": 3.0, "max_tilt_deg": 12.0},
                {"wind_ms": 8, "max_xtrack_m": 4.0, "max_tilt_deg": 26.0},   # tilt limit first
                {"wind_ms": 12, "max_xtrack_m": 9.0, "max_tilt_deg": 30.0}]
        self.assertEqual(sw.first_limit(rows, 5.0, 25.0)["wind_ms"], 8)
        self.assertEqual(sw.first_limit(rows, 5.0, 25.0 + 10)["wind_ms"], 12)   # xtrack limit first
        self.assertIsNone(sw.first_limit(rows, 50.0, 50.0))

    def test_event_time_parsing_and_trigger(self):
        self.assertEqual(sw.parse_when("t12.5"), ("t", 12.5))
        self.assertEqual(sw.parse_when("seq7"), ("seq", 7))
        with self.assertRaises(ValueError):
            sw.parse_when("12")
        self.assertTrue(sw.is_due(("t", 5.0), 5.0, None))
        self.assertFalse(sw.is_due(("t", 5.0), 4.9, 9))
        self.assertFalse(sw.is_due(("seq", 5), 99.0, None))      # no MISSION_CURRENT seen yet
        self.assertTrue(sw.is_due(("seq", 5), 0.0, 6))

    def test_hover_offset_and_limit_key(self):
        self.assertAlmostEqual(sw.local_offset_m(13.0, 80.0, 13.0 + 1 / 111320.0, 80.0), 1.0, places=3)
        self.assertAlmostEqual(sw.local_offset_m(0.0, 80.0, 0.0, 80.0 + 3 / 111320.0), 3.0, places=3)
        rows = [{"wind_ms": 0, "max_err_m": 0.2, "max_tilt_deg": 2.0}, {"wind_ms": 6, "max_err_m": 6.0, "max_tilt_deg": 12.0}]
        self.assertEqual(sw.first_limit(rows, 5.0, 25.0, err_key="max_err_m")["wind_ms"], 6)


if __name__ == "__main__":
    unittest.main()

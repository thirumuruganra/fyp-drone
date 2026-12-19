import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import _paths  # noqa: F401
import validation_summary as vs

OK = {"status": "disarmed_early", "roof_violations": "0", "restricted_incursions": "0", "touchdown_ms": "2.5",
      "end_xy_from_depot_m": "0.3", "modes": "AUTO>RTL", "fault": "rc_loss"}


class VerdictTests(unittest.TestCase):
    def test_rc_loss_needs_rtl_home_and_no_violation(self):
        self.assertEqual(vs.fault_verdict(OK), "pass")
        self.assertEqual(vs.fault_verdict({**OK, "roof_violations": "3"}), "FAIL")
        self.assertEqual(vs.fault_verdict({**OK, "end_xy_from_depot_m": "400"}), "FAIL")
        self.assertEqual(vs.fault_verdict({**OK, "modes": "AUTO"}), "FAIL")
        self.assertEqual(vs.fault_verdict({**OK, "touchdown_ms": "6.0"}), "FAIL")      # crash landing

    def test_glitch_is_record_only_and_gps_loss_only_needs_safe_landing(self):
        self.assertEqual(vs.fault_verdict({**OK, "fault": "gps_glitch"}), "record")
        self.assertEqual(vs.fault_verdict({**OK, "fault": "gps_loss", "modes": "AUTO>LAND", "end_xy_from_depot_m": "500"}), "pass")

    def test_flight_pass_uses_completed_and_xtrack_p95(self):
        r = {"completed": "True", "restricted_incursions": "0", "xtrack_p95_m": "0.5"}
        self.assertTrue(vs.flight_pass(r))
        self.assertFalse(vs.flight_pass({**r, "xtrack_p95_m": "5.5"}))
        self.assertFalse(vs.flight_pass({**r, "completed": "False"}))

    def test_stats_formats_mean_p95_max(self):
        self.assertEqual(vs.stats([1.0, 2.0, 3.0]), "2.00 / 3.00 / 3.00")
        self.assertEqual(vs.stats([float("nan")]), "n/a")


if __name__ == "__main__":
    unittest.main()

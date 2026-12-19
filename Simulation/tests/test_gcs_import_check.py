import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import _paths  # noqa: F401
import gcs_import_check as g
from mission_export import MissionItem, parse_qgc_wpl, serialize_qgc_wpl
from sim_mission_export import build_sim_mission, items_from_plan, to_qgc_plan


def items():
    path = [{"node": i, "lat": 13.0 + i * 1e-3, "lon": 80.0, "alt_amsl_m": 64.0 + i, "agl_m": 60.0} for i in range(3)]
    pad = {"lat": 13.0, "lon": 80.0}
    return build_sim_mission(path, pad, {"lat": 13.003, "lon": 80.0}, 4.0)


class GcsImportTests(unittest.TestCase):
    def test_files_round_trip_to_identical_items(self):
        ref = items()
        self.assertEqual(g.diff_items(parse_qgc_wpl(serialize_qgc_wpl(ref)), ref), [])
        self.assertEqual(g.diff_items(items_from_plan(json.loads(json.dumps(to_qgc_plan(ref, 4.0)))), ref), [])

    def test_diff_flags_altitude_command_and_count(self):
        ref = items()
        bad = parse_qgc_wpl(serialize_qgc_wpl(ref))
        bad[4].alt += 0.5
        self.assertIn("alt", g.diff_items(bad, ref)[0])
        bad[4].alt -= 0.5
        bad[5].command = 17
        self.assertIn("command", g.diff_items(bad, ref)[0])
        self.assertIn("item count", g.diff_items(ref[:-1], ref)[0])


if __name__ == "__main__":
    unittest.main()

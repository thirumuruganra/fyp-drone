import sys
import unittest
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config as cfg
import data_validation as dv

METAR = """station,valid,sknt,drct,gust,vsby,p01i,wxcodes,metar
VOMM,2025-06-01 00:00,10.00,240.00,M,0.62,0.00,MIFG,x
VOMM,2025-06-01 00:30,20.00,250.00,30.00,6.21,0.10,-TSRA,x
VOMM,2025-06-01 01:00,M,M,M,M,M,M,x
VOMM,2025-06-01 02:00,5.00,M,M,3.73,0.00,M,x
"""


class MetricTests(unittest.TestCase):
    def test_height_source_follows_building_height_m(self):
        self.assertEqual(dv.height_source({"height": "12 m"}), "height")
        self.assertEqual(dv.height_source({"building:levels": "4"}), "levels")
        self.assertEqual(dv.height_source({"building": "house"}), "default")
        self.assertEqual(dv.height_source({"height": "0", "building:levels": "x"}), "default")

    def test_height_metrics_counts_only_underestimates(self):
        m = dv.height_metrics([9, 9, 30, 10], [30, 12, 20, 10], clearance=15.0)
        self.assertEqual(m["n"], 4)
        self.assertEqual(m["under_gt_5m_n"], 1)                # 9 vs 30 only; 9 vs 12 is just 3 m low
        self.assertEqual(m["under_gt_clearance_n"], 1)         # 21 m low
        self.assertAlmostEqual(m["bias_m"], (-21 - 3 + 10 + 0) / 4)
        self.assertAlmostEqual(m["max_under_m"], 21.0)
        self.assertEqual(dv.height_metrics([], []), {"n": 0})

    def test_stratified_pick_fills_short_classes_from_others(self):
        rows = [{"c": "a", "s": i} for i in range(2)] + [{"c": "b", "s": i} for i in range(50)]
        got = dv.stratified_pick(rows, 10, lambda r: r["c"], lambda r: r["s"])
        self.assertEqual(len(got), 10)
        self.assertEqual(sum(r["c"] == "a" for r in got), 2)

    def test_contingency_false_go_is_forecast_go_observed_nogo(self):
        c = dv.contingency([True, False, False, True], [True, True, False, False])
        self.assertEqual((c["both_nogo"], c["false_go"], c["false_hold"], c["both_go"]), (1, 1, 1, 1))
        self.assertAlmostEqual(c["missed_nogo_share"], 0.5)
        self.assertAlmostEqual(c["false_hold_share_of_holds"], 0.5)

    def test_angle_error_wraps(self):
        e = dv.angle_error([10, 350, 90], [350, 10, 270])
        self.assertEqual(list(e), [20.0, -20.0, 180.0])


class MetarTests(unittest.TestCase):
    def test_parse_and_hourly_grouping(self):
        rows = dv.parse_metar_csv(METAR)
        self.assertEqual(rows[0]["vis_m"], 1000.0)             # 0.62 mile is METAR 1000 m, not 998
        self.assertAlmostEqual(rows[1]["gust"], 30 * 1.852)
        self.assertTrue(rows[1]["ts"])
        hr = dv.metar_hourly(rows)
        self.assertEqual(sorted(hr), ["2025-06-01T00:00", "2025-06-01T02:00"])   # 01:00 had no wind
        h = hr["2025-06-01T00:00"]
        self.assertAlmostEqual(h["speed"], 15 * 1.852)
        self.assertEqual(h["dir"], 240.0)
        self.assertAlmostEqual(h["gust"], 30 * 1.852)          # max; unreported gust = mean wind
        self.assertTrue(h["gust_reported"] and h["ts"])
        self.assertEqual(h["vis_m"], 1000.0)
        self.assertIsNone(hr["2025-06-01T02:00"]["dir"])

    def test_observed_snapshot_gate(self):
        o = dv.metar_hourly(dv.parse_metar_csv(METAR))["2025-06-01T00:00"]
        reasons = dv.observed_snapshot("2025-06-01T00:00", o).no_go_reasons()
        self.assertTrue(any("thunderstorm" in r for r in reasons))
        self.assertTrue(any("gusts" in r for r in reasons))    # 55.6 km/h at 10 m, lifted
        self.assertFalse(any("visibility" in r for r in reasons))   # exactly 1000 m is not < 1000


class ForecastTests(unittest.TestCase):
    def hourly(self, **over):
        h = {"time": ["2025-01-01T00:00"], "wind_speed_10m": [10.0], "wind_direction_10m": [90],
             "wind_gusts_10m": [20.0], "wind_speed_80m": [18.0], "wind_direction_80m": [95],
             "precipitation": [0.0], "weather_code": [3], "visibility": [24000.0]}
        h.update({k: [v] for k, v in over.items()})
        return h

    def test_forecast_snapshot_uses_80m_or_power_law(self):
        a = dv.forecast_snapshot(self.hourly(), 0, True)
        b = dv.forecast_snapshot(self.hourly(), 0, False)
        self.assertEqual(a.source, "open-meteo:80m")
        self.assertEqual(b.source, "open-meteo:10m-power-law")
        self.assertAlmostEqual(a.wind_speed_kmh, 18.0)
        self.assertAlmostEqual(b.wind_speed_kmh, 10.0 * 6 ** cfg.ALPHA_SHEAR, places=2)
        self.assertAlmostEqual(a.gust_kmh, 18.0 * 2.0)         # 10 m gust factor applied at flight height

    def test_replay_rebuilds_on_expiry_and_drift(self):
        t0 = datetime(2025, 1, 1, tzinfo=timezone.utc)
        times = [t0 + timedelta(hours=i) for i in range(8)]
        calm = dv.forecast_snapshot(self.hourly(wind_speed_80m=5.0, wind_gusts_10m=6.0, wind_speed_10m=5.0), 0, True)
        out = dv.replay_store([calm] * 8, times)
        # built at hour 0, valid 3 h -> expires after hour 3 -> rebuilt at hour 4 (valid_until strictly exceeded)
        self.assertEqual(out["rebuilds"], 2)
        self.assertEqual(out["reasons"]["expired"], 1)
        windy = dv.forecast_snapshot(self.hourly(wind_speed_80m=40.0, wind_gusts_10m=44.0, wind_speed_10m=22.0), 0, True)
        out = dv.replay_store([calm, calm, windy, windy], times[:4])
        self.assertEqual(out["rebuilds"], 2)                   # drift at hour 2
        self.assertIn("wind speed", out["reasons"])


class TiffTileTests(unittest.TestCase):
    def test_float_predictor_tile_roundtrip(self):
        """Encode a tile the way libtiff predictor 3 does, then decode it."""
        rng = np.random.default_rng(1)
        tile = rng.normal(10, 5, (4, 6)).astype("<f4")
        planes = tile.view(np.uint8).reshape(4, 6, 4)[:, :, ::-1].transpose(0, 2, 1).reshape(4, 24)   # MSB plane first
        delta = np.concatenate([planes[:, :1], np.diff(planes.astype(np.int16), axis=1) % 256], axis=1).astype(np.uint8)
        got = dv._inflate_float_tile(zlib.compress(delta.tobytes()), 4, 6)
        np.testing.assert_array_equal(got, tile)


if __name__ == "__main__":
    unittest.main()

import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import energy_validation as ev


def synthetic_flight(cmd=6.0, power=400.0):
    """Idle, 25 m climb, three 20 s legs at bearings 0/120/240 with 3 s stops, descent, idle."""
    dt, rows, t, e, n, z = 0.2, [], 0.0, 0.0, 0.0, 0.0

    def add(vn_e, vn_n, vz, p, secs):
        nonlocal t, e, n, z
        for _ in range(int(secs / dt)):
            rows.append((t, e, n, z, math.hypot(vn_e, vn_n), p))
            t += dt; e += vn_e * dt; n += vn_n * dt; z += vz * dt
    add(0, 0, 0, 2.0, 5)
    add(0, 0, 2.5, 500.0, 10)
    for b in (0, 120, 240):
        add(0, 0, 0, power, 3)
        add(cmd * math.sin(math.radians(b)), cmd * math.cos(math.radians(b)), 0, power, 20)
    add(0, 0, -1.5, 480.0, 16)
    add(0, 0, 0, 2.0, 5)
    a = np.array(rows)
    lat0, lon0 = 40.0, -80.0
    return dict(time=a[:, 0],
                position_x=lon0 + a[:, 1] / (111320.0 * math.cos(math.radians(lat0))),
                position_y=lat0 + a[:, 2] / 110540.0, position_z=a[:, 3],
                velocity_x=np.zeros(len(a)), velocity_y=a[:, 4],
                battery_voltage=np.full(len(a), 24.0), battery_current=a[:, 5] / 24.0,
                wind_speed=np.full(len(a), cmd), wind_angle=np.zeros(len(a)))


class SegmentTests(unittest.TestCase):
    def test_three_legs_found_with_right_length_and_energy(self):
        a = synthetic_flight()
        a = {k: np.asarray(v) for k, v in a.items()}
        legs, x, y = ev.find_legs(a, 6.0)
        self.assertEqual(len(legs), 3)
        for i, j in legs:
            r = ev.leg_row(a, i, j, x, y)
            self.assertAlmostEqual(r["d_m"], 6.0 * r["dur"], delta=0.5)
            self.assertAlmostEqual(r["E_wh"], 400.0 * r["dur"] / 3600, delta=0.02)
        ph = ev.flight_phases(a, legs, 6.0)
        self.assertAlmostEqual(ph["E_climb"] + ph["E_cruise"] + ph["E_descent"] + ph["E_other"], ph["E_total"], places=6)
        self.assertGreater(ph["E_climb"], 0)

    def test_headwind_is_airspeed_minus_ground_speed(self):
        # aircraft flies north at 6 m/s, anemometer reads 8 m/s from the north -> 2 m/s headwind, no crosswind
        r = dict(va_e=0.0, va_n=8.0, hd=0.0, vg=6.0)
        ev.wind_terms([r], 0.0)
        self.assertAlmostEqual(r["HW"], 2.0)
        self.assertAlmostEqual(r["CW"], 0.0)


class FitTests(unittest.TestCase):
    def test_fit_recovers_known_constants(self):
        rng = np.random.default_rng(0)
        n = 600
        X = dict(ci=rng.integers(0, 5, n), lm=np.log(rng.choice([1.0, 3.93 / 3.68, 4.18 / 3.68], n)),
                 xh=np.maximum(rng.normal(0, 0.3, n), 0), xc=np.abs(rng.normal(0, 0.3, n)),
                 xt=np.maximum(rng.normal(0, 0.3, n), 0), d=rng.uniform(0.05, 0.3, n),
                 fl=np.repeat(np.arange(n // 3), 3))
        truth = dict(lnA=np.log([30, 20, 16, 13, 12.0]), k=1.3, bh=0.2, bc=0.1, bt=-0.05)
        X["E"] = ev.predict(truth, X) * np.exp(rng.normal(0, 0.01, n))
        th = ev.fit(X)
        self.assertAlmostEqual(th["k"], 1.3, delta=0.1)
        self.assertAlmostEqual(th["bh"], 0.2, delta=0.06)
        self.assertAlmostEqual(th["bc"], 0.1, delta=0.06)
        # current constants (k 1.5, 0.40, 0.15, 0) fit worse than the free fit on the same data
        cur = ev.fit(X, free=())
        err = lambda t: np.abs(ev.predict(t, X) / X["E"] - 1).mean()
        self.assertLess(err(th), err(cur))

    def test_split_is_by_flight_and_reproducible(self):
        ids = np.arange(100)
        tr, te = ev.split(ids, 7)
        self.assertEqual((len(tr), len(te)), (70, 30))
        self.assertFalse(tr & te)
        self.assertEqual(ev.split(ids, 7)[0], tr)

    def test_mass_map_reproduces_exponent(self):
        import config as cfg
        m = ev.mass_map(1.2)
        for w, p in cfg.PAYLOAD_MASS_KG.items():
            self.assertAlmostEqual(((cfg.M_UAV_KG + m[w]) / cfg.M_UAV_KG) ** 1.5,
                                   ((cfg.M_UAV_KG + p) / cfg.M_UAV_KG) ** 1.2)


if __name__ == "__main__":
    unittest.main()

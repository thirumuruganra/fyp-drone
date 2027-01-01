"""
How far may the wind drift before a stored front gives the wrong route?

Front built at 15 km/h from 225 degrees, then used while speed or direction changes. The variants
(stale, updated, rescaled, missing) are defined in rules.judge_old; the exact new front is the judge.

python wind_sweep.py -> ../data/wind_sweep.csv
"""
import contextlib
import csv
import io
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
IMPL = HERE.parents[2] / "Implementation"
CASES = IMPL / "outputs/benchmarks_real_full_v3/cases"
BASE = (15.0, 225.0)
NEW = [("speed", s - BASE[0], (s, BASE[1])) for s in (0, 5, 10, 12.5, 15, 17.5, 20, 25, 30)] + \
      [("direction", a, (BASE[0], (BASE[1] + a) % 360)) for a in (0, 15, 30, 45, 60, 90, 135, 180)]


def job(area_id):
    os.chdir(IMPL)
    sys.path[:0] = [str(IMPL), str(HERE / "scripts")]
    from env_data import WeatherSnapshot
    from module1_graph_builder import apply_weather
    from module3_baselines import emoa_star
    from rules import judge_old
    from run_real_benchmarks import area_environment, build_area_graph, select_areas
    area = select_areas([area_id])[0]
    with contextlib.redirect_stdout(io.StringIO()):
        G = build_area_graph(area, 6000.0, 200.0, area_environment(area, True, False), True)
    calm = WeatherSnapshot.calm(*area["center"])
    ods = {}
    for od in ("short", "medium", "long"):
        d = json.loads((CASES / f"{area_id}_6000m_calm_{od}.json").read_text())
        ods[od] = (d["source"], d["target"])
    apply_weather(G, calm.with_wind(*BASE))
    old = {od: emoa_star(G, s, t).routes for od, (s, t) in ods.items()}
    rows = []
    for kind, delta, wind in NEW:
        apply_weather(G, calm.with_wind(*wind))
        for od, (s, t) in ods.items():
            C = np.array([g for g, _ in emoa_star(G, s, t).routes])
            Re = np.array([[sum(G[u][v][k] for u, v in zip(p, p[1:])) for k in ("distance", "energy", "risk")] for _, p in old[od]])
            Old = np.array([g for g, _ in old[od]])
            row = dict(area=area_id, od=od, kind=kind, delta=delta, front_old=len(Old), front_new=len(C))
            row |= judge_old(Old, Re, C, "p1")
            rows.append(row)
    return rows


if __name__ == "__main__":
    ids = [p.stem[4:] for p in sorted((HERE / "data").glob("map_*.json"))]
    with ProcessPoolExecutor(6) as pool:
        rows = [r for part in pool.map(job, ids) for r in part]
    with open(HERE / "data/wind_sweep.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for kind, delta, _ in NEW:
        R = [r for r in rows if r["kind"] == kind and r["delta"] == delta]
        print(kind, delta, {k: round(float(np.mean([r[k] for r in R])), 4) for k in R[0] if k.endswith(("_mean", "_same", "_waste"))})

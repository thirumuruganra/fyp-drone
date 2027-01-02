"""
Scaling check on a 100 m lattice (four times the nodes of the benchmark).

Ground heights between the cached 200 m points are interpolated linearly (no network use); all other layers
are re-sampled from the cached OpenStreetMap files.

python fine_lattice.py build <tmp dir>   (parallel)      python fine_lattice.py time <tmp dir>   (one at a time)
"""
import contextlib
import csv
import io
import json
import os
import pickle
import statistics as st
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
IMPL = HERE.parents[2] / "Implementation"
CASES = IMPL / "outputs/benchmarks_real_full_v3/cases"
CAP = 400_000


def build(args):
    area_id, tmp = args
    os.chdir(IMPL)
    sys.path.insert(0, str(IMPL))
    from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
    from env_data import ElevationProvider
    from run_real_benchmarks import area_environment, build_area_graph, select_areas, weather_graphs
    area = select_areas([area_id])[0]
    z = json.loads(Path("cache/elevation_opentopography.json").read_text())
    pts = np.array([[float(x) for x in k.split(",")] for k in z])
    val = np.array([float(v) for v in z.values()])
    near = np.all(np.abs(pts - np.array(area["center"])) < 0.04, axis=1)
    lin, nn = LinearNDInterpolator(pts[near], val[near]), NearestNDInterpolator(pts[near], val[near])

    class Interpolated(ElevationProvider):
        name, cacheable, needs_network = "interpolated", False, False

        def fetch(self, coords):
            c = np.array(coords)
            a = lin(c)
            return np.where(np.isnan(a), nn(c), a).tolist()

    with contextlib.redirect_stdout(io.StringIO()):
        env = area_environment(area, True, False)
        G = build_area_graph(area, 6000.0, 100.0, ([Interpolated()], env[1]), True)
    coarse = json.loads((HERE / f"data/map_{area_id}.json").read_text())["nodes"]
    ids = list(G)
    xy = np.array([[G.nodes[n]["x_m"], G.nodes[n]["y_m"]] for n in ids])
    jobs = []
    for od in ("short", "medium", "long"):
        d = json.loads((CASES / f"{area_id}_6000m_sw_monsoon_{od}.json").read_text())
        s, t = (ids[int(np.argmin(((xy - coarse[str(d[k])]) ** 2).sum(1)))] for k in ("source", "target"))
        jobs.append((od, s, t, len(d["namoa_front"])))
    with open(Path(tmp) / f"{area_id}.pkl", "wb") as fh:
        pickle.dump((weather_graphs(G, area, ["sw_monsoon"])["sw_monsoon"], jobs), fh)
    return area_id, G.number_of_nodes(), G.number_of_edges()


def run(tmp):
    os.chdir(IMPL)
    sys.path.insert(0, str(IMPL))
    from module3_baselines import emoa_star, ltmoa_star
    rows = []
    for f in sorted(Path(tmp).glob("*.pkl")):
        G, jobs = pickle.loads(f.read_bytes())
        for od, s, t, coarse in jobs:
            a = emoa_star(G, s, t, CAP)
            b = ltmoa_star(G, s, t, CAP) if a.runtime_s < 20 else None
            rows.append(dict(area=f.stem, od=od, nodes=G.number_of_nodes(), edges=G.number_of_edges(), front_200m=coarse,
                             front_100m=len(a.routes), emoa_s=round(a.runtime_s, 4), ltmoa_s=round(b.runtime_s, 4) if b else "",
                             same_front=len(a.routes) == len(b.routes) if b else "", expanded=a.metadata["expanded"],
                             truncated=a.metadata["truncated"]))
            print(rows[-1], flush=True)
    with open(HERE / "data/fine_lattice.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    mode, tmp = sys.argv[1:3]
    if mode == "build":
        ids = [p.stem[4:] for p in sorted((HERE / "data").glob("map_*.json"))]
        with ProcessPoolExecutor(6) as pool:
            for r in pool.map(build, [(i, tmp) for i in ids]):
                print(*r, flush=True)
    else:
        run(tmp)

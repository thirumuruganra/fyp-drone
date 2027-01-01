"""
Checks that need the lattices themselves (rebuilt offline from Implementation/cache).

1. saved fronts are reproduced when their routes are re-costed
2. the p = 1 pick equals one shortest path on scaled arc costs
3. a front stored under one wind, used under another: what does the chosen route lose?

python graph_checks.py            -> ../data/graph_checks.json, ../data/stale.csv, ../data/map_<area>.json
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
WINDS = ("calm", "sw_monsoon", "ne_monsoon")
ODS = ("short", "medium", "long")


def area_job(area_id):
    os.chdir(IMPL)                                                       # cache/ is relative to the cwd
    sys.path[:0] = [str(IMPL), str(HERE / "scripts")]
    import networkx as nx
    from rules import WT, judge_old, normalise, scores
    from run_real_benchmarks import area_environment, build_area_graph, select_areas, weather_graphs
    area = select_areas([area_id])[0]
    with contextlib.redirect_stdout(io.StringIO()):
        base = build_area_graph(area, 6000.0, 200.0, area_environment(area, True, False), True)
    graphs = weather_graphs(base, area, WINDS)

    def cost(G, path):
        return [sum(G[u][v][k] for u, v in zip(path, path[1:])) for k in ("distance", "energy", "risk")]

    out = {"recost_max_err": 0.0, "dijkstra_checks": 0, "dijkstra_max_gap": 0.0}
    stale, saved = [], {}
    for od in ODS:
        for w in WINDS:
            f = CASES / f"{area_id}_6000m_{w}_{od}.json"
            d = json.loads(f.read_text())
            saved[od, w] = d
            C = np.array([g for g, _ in d["namoa_front"]])
            R = np.array([cost(graphs[w], p) for _, p in d["namoa_front"]])
            out["recost_max_err"] = max(out["recost_max_err"], float(np.abs(C - R).max()))
            lo, span = C.min(0), np.ptp(C, axis=0)
            span = np.where(span > 1e-9, span, 0.0)
            best = scores(normalise(C, lo, span), "p1").min(1)
            for lam, b in zip(WT, best):
                a = np.where(span > 0, lam / np.where(span > 0, span, 1), 0.0)
                val = nx.dijkstra_path_length(graphs[w], d["source"], d["target"], weight=lambda u, v, e: (
                    a[0] * e["distance"] + a[1] * e["energy"] + a[2] * e["risk"]))
                out["dijkstra_checks"] += 1
                out["dijkstra_max_gap"] = max(out["dijkstra_max_gap"], abs(float(val - a @ lo) - float(b)))
        for old in WINDS:
            for new in WINDS:
                if old == new:
                    continue
                F = [p for _, p in saved[od, old]["namoa_front"]]
                Cold = np.array([g for g, _ in saved[od, old]["namoa_front"]])
                Cnew = np.array([g for g, _ in saved[od, new]["namoa_front"]])
                Re = np.array([cost(graphs[new], p) for p in F])         # old routes, costs of the new wind
                row = dict(area=area_id, od=od, built=old, used=new, routes=len(F), front_new=len(Cnew))
                for r in ("p1", "p2"):
                    row |= {f"{k}_{r}": v for k, v in judge_old(Cold, Re, Cnew, r).items()}
                stale.append(row)
    G = graphs["sw_monsoon"]
    (HERE / f"data/map_{area_id}.json").write_text(json.dumps({
        "nodes": {n: [a["x_m"], a["y_m"]] for n, a in G.nodes(data=True)},
        "node_risk": {n: float(np.mean([e["rho"] for *_, e in G.out_edges(n, data=True)])) for n in G},
        "n_edges": G.number_of_edges()}))
    return out, stale


if __name__ == "__main__":
    ids = sorted({p.name.split("_6000m")[0] for p in CASES.glob("*_6000m_calm_*.json")})
    with ProcessPoolExecutor(6) as pool:
        res = list(pool.map(area_job, ids))
    outs, stale = [r[0] for r in res], [s for r in res for s in r[1]]
    with open(HERE / "data/stale.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(stale[0]))
        w.writeheader()
        w.writerows(stale)
    summary = {"areas": ids, "recost_max_err": max(o["recost_max_err"] for o in outs),
               "dijkstra_checks": sum(o["dijkstra_checks"] for o in outs),
               "dijkstra_max_gap": max(o["dijkstra_max_gap"] for o in outs)}
    groups = {"calm->wind": lambda r: r["built"] == "calm", "wind->calm": lambda r: r["used"] == "calm",
              "wind reversed": lambda r: "calm" not in (r["built"], r["used"])}
    for g, keep in groups.items():
        R = [r for r in stale if keep(r)]
        summary[g] = {k: {"mean": round(float(np.mean([r[k] for r in R])), 5), "median": round(float(np.median([r[k] for r in R])), 5),
                          "max": round(float(np.max([r[k] for r in R])), 5), "min": round(float(np.min([r[k] for r in R])), 5)}
                      for k in R[0] if k.split("_")[0] in ("stale", "updated", "rescaled", "missing")} | {"n": len(R)}
    (HERE / "data/graph_checks.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))

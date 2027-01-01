"""Extra Tier 2 analysis for the RAIRO-OR paper, on the saved exact fronts (54 main cases).

Questions: how much of each front is supported; what the linear score can and cannot pick;
is a pick equal to one scalarised shortest path; does a payoff-table range (no front needed)
give the same pick; do the tag multipliers matter; what does each preset pay per objective.

Run from the repo root:  python Sem_8/RAIRO_Paper/scripts/selection_analysis.py
Needs the git-ignored caches in Implementation/cache (graph rebuild).  Output: ../data/.
"""
import contextlib, io, json, os, pickle, sys, tempfile, time
from itertools import product
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import networkx as nx
from scipy.optimize import linprog

HERE = Path(__file__).resolve().parent
IMPL = HERE.parents[2] / "Implementation"
OUT = HERE.parent / "data"
sys.path.insert(0, str(IMPL)); os.chdir(IMPL)

import config as cfg                                                            # noqa: E402
from module1_graph_builder import apply_weather                                 # noqa: E402
from module2_tier1_moastar import TierOneEngine                                # noqa: E402
from module4_tier2_payload import PAYLOAD_PRESETS, TierTwoSelector              # noqa: E402
from run_real_benchmarks import (area_environment, build_area_graph,            # noqa: E402
                                 select_areas, wind_snapshot)

TAGS = list(product(range(1, 6), range(1, 4), range(1, 4), range(1, 6)))        # F W U P
PRE = {n: (t["F"], t["W"], t["U"], t["P"]) for n, t in PAYLOAD_PRESETS.items()}


def weights(tag, mult=(3, 2, 2), gamma=cfg.PRIORITY_SHARPEN_GAMMA):
    """Order (distance, energy, risk)."""
    F, W, U, P = tag
    w = np.array([mult[0] * U, mult[1] * W, mult[2] * F], float)
    w /= w.sum()
    if P >= 4:
        w = w ** gamma; w /= w.sum()
    return w


def norm(C, lo, hi):
    span = np.where(hi > lo, hi - lo, 1.0)
    return np.where(hi > lo, (C - lo) / span, 0.0)


def linear(N, w):
    return int(np.argmin(N @ w))


def cheby(N, w, aug=1e-3):
    return int(np.argmin((N * w).max(axis=1) + aug * N.sum(axis=1)))


def supported(N, eps=1e-6):
    """Point i is supported iff some w >= eps, sum 1, makes it a minimiser of w.c."""
    out = []
    for i in range(len(N)):
        r = linprog(np.zeros(3), A_ub=N[i] - N, b_ub=np.full(len(N), 1e-10),
                    A_eq=np.ones((1, 3)), b_eq=[1.0], bounds=[(eps, 1)] * 3, method="highs")
        out.append(r.status == 0)
    return np.array(out)


def payoff_nadir(C):
    """Worst value over the three lexicographic single-objective optima."""
    orders = [(0, 1, 2), (1, 0, 2), (2, 0, 1)]
    return C[[min(range(len(C)), key=lambda i: tuple(C[i][list(o)])) for o in orders]].max(axis=0)


def violations(pick, C):
    """Raising F / W / U by one (others fixed) must not raise risk / energy / distance."""
    bad = 0
    for (F, W, U, P), i in pick.items():
        for nxt, k in (((F + 1, W, U, P), 2), ((F, W + 1, U, P), 1), ((F, W, U + 1, P), 0)):
            if nxt in pick and C[pick[nxt]][k] > C[i][k] + 1e-9:
                bad += 1
    return bad


def area_graph(area_id):
    """Base graph of one area, pickled in the temp folder so reruns skip the slow build."""
    f = Path(tempfile.gettempdir()) / f"rairo_graph_{area_id}.pkl"
    if f.exists():
        return area_id, pickle.loads(f.read_bytes())
    area = select_areas([area_id])[0]
    with contextlib.redirect_stdout(io.StringIO()):
        G = build_area_graph(area, 6000.0, 200.0,
                             area_environment(area, offline=True, use_fixtures=False), True)
    f.write_bytes(pickle.dumps(G))
    return area_id, G


def main():
    cases = [json.loads(p.read_text()) for p in
             sorted(Path("outputs/benchmarks_real_full_v3/cases").glob("*.json"))]
    cases = [c for c in cases if c["labels"]["od"] in ("short", "medium", "long")]
    assert len(cases) == 54
    rows, dij = [], []
    for c in cases:
        C = np.array([g for g, _ in c["namoa_front"]]); lo, hi = C.min(0), C.max(0)
        N = norm(C, lo, hi); sup = supported(N)
        pick = {t: linear(N, weights(t)) for t in TAGS}
        # self-check: this re-implementation must equal the shipped selector
        sel = TierTwoSelector([(g, p) for g, p in c["namoa_front"]])
        for n, t in PRE.items():
            assert sel.select(*t)[0][1] == c["picks"][n] == c["namoa_front"][pick[t]][1], (c["key"], n)
        assert all(sup[i] for i in pick.values()), c["key"]
        ch = {t: cheby(N, weights(t)) for t in TAGS}
        NP = norm(C, lo, payoff_nadir(C))
        pay = {t: linear(NP, weights(t)) for t in TAGS}
        ext = {i for i in range(len(C)) if (C[i] <= lo + 1e-12).any()}
        same = lambda other, tags: float(np.mean([other[t] == pick[t] for t in tags]))
        r = dict(case=c["key"], **{k: c["labels"][k] for k in ("area", "wind", "od")}, front=len(C),
                 supported=int(sup.sum()), picked=len(set(pick.values())),
                 presets_distinct=len({pick[t] for t in PRE.values()}),
                 nonextreme_grid=float(np.mean([pick[t] not in ext for t in TAGS])),
                 nonextreme_presets=float(np.mean([pick[t] not in ext for t in PRE.values()])),
                 **{f"near_{tol}": float(np.mean([bool((C[pick[t]] <= lo * (1 + tol / 100) + 1e-9).any())
                                                  for t in PRE.values()])) for tol in (0, 0.1, 1)},
                 viol_linear=violations(pick, C), viol_cheby=violations(ch, C),
                 cheby_same_grid=same(ch, TAGS), cheby_same_presets=same(ch, PRE.values()),
                 cheby_unsupported=float(np.mean([not sup[i] for i in ch.values()])),
                 cheby_picked=len(set(ch.values())),
                 payoff_same_grid=same(pay, TAGS), payoff_same_presets=same(pay, PRE.values()),
                 payoff_range_ratio=[float(x) for x in np.where(hi > lo, (payoff_nadir(C) - lo) / np.where(hi > lo, hi - lo, 1), 1.0)],
                 equal_same_presets=float(np.mean([linear(N, np.ones(3) / 3) == pick[t] for t in PRE.values()])),
                 p_changes=float(np.mean([pick[(F, W, U, 5)] != pick[(F, W, U, 1)] for F, W, U, P in TAGS if P == 1])))
        for k, name in enumerate(("U", "W", "F")):
            for s in (0.5, 1.5):
                m = [3.0, 2.0, 2.0]; m[k] *= s
                alt = {t: linear(N, weights(t, m)) for t in TAGS}
                r[f"mult_{name}_{s}_grid"] = same(alt, TAGS)
                r[f"mult_{name}_{s}_presets"] = same(alt, PRE.values())
        for n, t in PRE.items():
            r[f"excess_{n}"] = [float(x) for x in 100 * (C[pick[t]] / lo - 1)]
            sh = C[min(range(len(C)), key=lambda i: tuple(C[i]))]                # shortest route, ties by energy, risk
            r[f"vs_shortest_{n}"] = [float(x) for x in 100 * (C[pick[t]] / sh - 1)]
            r[f"norm_{n}"] = [float(x) for x in N[pick[t]]]
        rows.append(r)
    # No-front alternative on the rebuilt graphs: 3 single-objective searches (ranges from the
    # payoff table) + 1 weighted search.  Graphs build in parallel; timing below is sequential.
    areas = list(dict.fromkeys(c["labels"]["area"] for c in cases))
    with Pool(len(areas)) as pool:
        graphs = dict(pool.map(area_graph, areas))
    for area_id, wind in product(areas, cfg.BENCHMARK_WIND_CASES):
        G = graphs[area_id]
        apply_weather(G, wind_snapshot(select_areas([area_id])[0], wind))
        for c in (c for c in cases if c["labels"]["area"] == area_id and c["labels"]["wind"] == wind):
            C = np.array([g for g, _ in c["namoa_front"]]); lo, hi = C.min(0), C.max(0)
            s_, t_ = c["source"], c["target"]
            def best_of(f, n=3):
                ts = []
                for _ in range(n):
                    t0 = time.perf_counter(); f(); ts.append(time.perf_counter() - t0)
                return float(np.median(ts))
            three = best_of(lambda: [nx.single_source_dijkstra(G, s_, t_, weight=k) for k in ("distance", "energy", "risk")])
            with contextlib.redirect_stdout(io.StringIO()):
                namoa = best_of(lambda: TierOneEngine(G, s_, t_, 300_000).run())
            for n, t in PRE.items():
                lam = np.where(hi > lo, weights(t) / np.where(hi > lo, hi - lo, 1), 0.0)
                def one():
                    for _, _, d in G.edges(data=True):
                        x = d["cost"]; d["lam"] = lam[0] * x[0] + lam[1] * x[1] + lam[2] * x[2]
                    return nx.single_source_dijkstra(G, s_, t_, weight="lam")
                val, path = one()
                dij.append(dict(case=c["key"], preset=n, seconds=best_of(one), three_s=three, namoa_s=namoa,
                                gap=val - float((C @ lam).min()), same_path=path == c["picks"][n]))
    OUT.mkdir(exist_ok=True)
    (OUT / "selection_analysis.json").write_text(json.dumps({"cases": rows, "dijkstra": dij}, indent=1))

    m = lambda k: float(np.mean([r[k] for r in rows]))
    print("front points", sum(r["front"] for r in rows), "supported", sum(r["supported"] for r in rows),
          "picked over 225 tags", sum(r["picked"] for r in rows), "cheby picked", sum(r["cheby_picked"] for r in rows))
    print("supported share, mean over cases", np.mean([r["supported"] / r["front"] for r in rows]))
    for lo_, hi_ in ((1, 10), (11, 30), (31, 100), (101, 999)):
        b = [r for r in rows if lo_ <= r["front"] <= hi_]
        print(f"band {lo_}-{hi_}: n={len(b)} supported {100*np.mean([r['supported']/r['front'] for r in b]):.1f}% picked {np.mean([r['picked'] for r in b]):.1f} front {np.mean([r['front'] for r in b]):.1f}")
    for k in rows[0]:
        if isinstance(rows[0][k], (int, float)): print(f"{k:28s} mean {m(k):.4f} sum {sum(r[k] for r in rows):.1f}")
    print("payoff ratio mean", np.mean([r["payoff_range_ratio"] for r in rows], axis=0), "min", np.min([r["payoff_range_ratio"] for r in rows], axis=0))
    for n in PRE:
        print(n, "excess % mean", np.round(np.mean([r[f"excess_{n}"] for r in rows], axis=0), 2), "norm", np.round(np.mean([r[f"norm_{n}"] for r in rows], axis=0), 3))
    print("dijkstra max |gap|", max(abs(d["gap"]) for d in dij), "same path", np.mean([d["same_path"] for d in dij]),
          "median s: weighted", np.median([d["seconds"] for d in dij]), "three", np.median([d["three_s"] for d in dij[::4]]),
          "namoa", np.median([d["namoa_s"] for d in dij[::4]]), "no-front total", np.median([d["three_s"] + d["seconds"] for d in dij]))
    for n in PRE:
        i = [np.array(r[f"excess_{n}"]) for r in rows]
        v = np.array([r[f"vs_shortest_{n}"] for r in rows])
        print(n, "vs shortest route % mean", np.round(v.mean(0), 2), "median", np.round(np.median(v, axis=0), 2), "share same", round(100 * float((np.abs(v).max(1) < 1e-9).mean()), 1))
        print(n, "tied/near best on (d,e,r) at 0.1%:", np.round(100 * np.mean([x <= 0.1 for x in i], axis=0), 1))


if __name__ == "__main__":
    main()

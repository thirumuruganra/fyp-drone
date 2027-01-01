"""
Decision-level analysis of the saved real-lattice benchmark (no new route search).

Input : Implementation/outputs/benchmarks_real_full_v3/cases/*.json   (exact fronts, every MOPSO run, saved picks)
        Sem_8/Evaluation_Report/data/planner_times.csv                (planners timed one at a time)
Output: ../data/results.json, ../data/cases.csv, ../data/regret.csv

Run from anywhere: python analysis.py
"""
import csv
import json
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np

from rules import PRESETS, RULES, TAGS, WT, normalise, scores, waste

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
CASES = ROOT / "Implementation/outputs/benchmarks_real_full_v3/cases"
TIMES = ROOT / "Sem_8/Evaluation_Report/data/planner_times.csv"

def violations(C, pick):
    """Raising one tag by 1 must not raise the objective it stands for."""
    at = {t: i for i, t in enumerate(TAGS)}
    bad = total = 0
    for t in TAGS:
        for pos, obj in ((0, 2), (1, 1), (2, 0)):                        # F -> risk, W -> energy, U -> distance
            up = list(t)
            up[pos] += 1
            j = at.get(tuple(up))
            if j is not None:
                total += 1
                bad += C[pick[j], obj] > C[pick[at[t]], obj] + 1e-7
    return bad, total


def supported(C):
    """
    True where some strictly positive weight vector makes the route optimal for a weighted sum.

    Exact: costs are saved to 5 decimals, so they are integers after scaling. An LP solver's tolerance accepts near ties
    that only the weight (1, 0, 0) supports. Here the weight triangle is cut by w.(c_j - c_i) >= 0 for every other route j.
    """
    Z = [[round(x * 10**5) for x in row] for row in C.tolist()]
    out = []
    for i, ci in enumerate(Z):
        poly = [(Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))]
        for j, cj in enumerate(Z):
            if j == i:
                continue
            side = [sum(w * (b - a) for w, a, b in zip(v, ci, cj)) for v in poly]
            cut = []
            for k, (v, s) in enumerate(zip(poly, side)):
                u, r = poly[(k + 1) % len(poly)], side[(k + 1) % len(poly)]
                if s >= 0:
                    cut.append(v)
                if s * r < 0:
                    cut.append(tuple(x + s / (s - r) * (y - x) for x, y in zip(v, u)))
            poly = cut
            if not poly:
                break
        out.append(bool(poly) and all(sum(v[k] for v in poly) > 0 for k in range(3)))   # corner mean lies inside the region
    return np.array(out)


# self-check: ends and a lower middle point are supported, a point above the line between the ends is not
assert supported(np.array([[0, 2, 1], [1, .9, 1], [2, 0, 1]])).all()
assert supported(np.array([[0, 2, 1], [1, 1.00001, 1], [2, 0, 1]])).tolist() == [True, False, True]
# second route ties for the shortest and is not below the hull elsewhere: only (1, 0, 0) supports it
assert supported(np.array([[1, 5, 1], [1, 4, 4], [1, 1, 5], [2, 1, 1]])).tolist() == [True, False, True, True]


def q(x, digits=4):
    x = np.asarray(x, float)
    return {"median": round(float(np.median(x)), digits), "mean": round(float(x.mean()), digits),
            "q1": round(float(np.quantile(x, .25)), digits), "q3": round(float(np.quantile(x, .75)), digits),
            "p95": round(float(np.quantile(x, .95)), digits), "min": round(float(x.min()), digits),
            "max": round(float(x.max()), digits), "n": int(x.size)}


times = {r["case"]: r for r in csv.DictReader(open(TIMES, newline=""))}
case_rows, regret_rows = [], []
agree, pairs_pick = defaultdict(list), defaultdict(list)
preset_picks = []
mismatch = bound_fail = 0

for path in sorted(CASES.glob("*.json")):
    d = json.loads(path.read_text())
    lab = d["labels"]
    C = np.array([g for g, _ in d["namoa_front"]], float)
    lo, hi = C.min(0), C.max(0)
    span = np.where(hi - lo > 1e-9, hi - lo, 0.0)
    N = normalise(C, lo, span)
    main = lab["od"] != "far"
    picks = {r: scores(N, r).argmin(1) for r in RULES}

    # the scores here must reproduce the picks saved by the planner (ties may resolve to an equal-score route)
    S1 = scores(N, "p1")
    for row in d["tables"]["sweep"]:
        k = TAGS.index((row["F"], row["W"], row["U"], 5 if row["P"] >= 4 else 1))
        mismatch += S1[k, row["selected_index"]] > S1[k].min() + 1e-9

    sup = supported(C)
    # payoff table: nadir guessed from the three single-objective optima (lexicographic ties)
    best = [min(range(len(C)), key=lambda i: (round(C[i, k], 9), *np.round(C[i], 9))) for k in range(3)]
    pay_hi = C[best].max(0)
    pay_span = np.where(pay_hi - lo > 1e-9, pay_hi - lo, 0.0)
    pay_pick = {r: scores(normalise(C, lo, pay_span), r).argmin(1) for r in ("p1", "p2")}

    t = times[lab["case"]]
    row = dict(case=lab["case"], area=lab["area"], wind=lab["wind"], od=lab["od"], box_m=lab["box_m"], main=main,
               nodes=lab["nodes"], od_m=lab["od_m"], front=len(C), supported=int(sup.sum()),
               expanded=d["namoa_diagnostics"]["expanded"], truncated=d["namoa_diagnostics"]["truncated"],
               nadir_wrong=bool(np.any(np.abs(pay_hi - hi) > 1e-7)),
               nadir_ratio=float(np.min(np.where(span > 0, pay_span / np.where(span > 0, span, 1), 1))),
               pay_same_p1=float(np.mean(pay_pick["p1"] == picks["p1"])), pay_same_p2=float(np.mean(pay_pick["p2"] == picks["p2"])),
               spread_d=float(hi[0] / lo[0] - 1), spread_e=float(hi[1] / lo[1] - 1), spread_r=float(hi[2] / max(lo[2], 1e-12) - 1),
               **{f"t_{m}": float(t[f"{m}_s"]) for m in ("namoa", "emoa", "ltmoa", "tmda", "tuned_mopso", "pymoo_mopso")})
    for r in RULES:
        bad, total = violations(C, picks[r])
        row[f"reach_{r}"] = len(set(picks[r]))
        row[f"unsup_{r}"] = float(np.mean(~sup[picks[r]]))
        row[f"viol_{r}"], row["viol_total"] = bad, total
    case_rows.append(row)
    for name, tag in PRESETS.items():
        k = TAGS.index((*tag[:3], 5 if tag[3] >= 4 else 1))
        for r in RULES:
            c = C[picks[r][k]]
            preset_picks.append(dict(case=lab["case"], main=main, front=len(C), preset=name, rule=r, d=c[0] / lo[0] - 1,
                                     e=c[1] / lo[1] - 1, r=c[2] / max(lo[2], 1e-12) - 1, nd=N[picks[r][k]][0],
                                     ne=N[picks[r][k]][1], nr=N[picks[r][k]][2], idx=int(picks[r][k])))

    # every heuristic run on its own: pick with the run's own ranges, judge with the exact ranges
    for m in ("tuned_mopso", "pymoo_mopso"):
        pooled = np.array(d["fronts"][m + "_pooled"], float)
        runs = [r for r in d["tables"]["mopso_runs"] if r["method"] == m]
        start = 0
        for run in runs:
            A = pooled[start:start + run["front_size"]]
            start += run["front_size"]
            a_lo = A.min(0)
            a_span = np.where(np.ptp(A, axis=0) > 1e-9, np.ptp(A, axis=0), 0.0)
            NA = normalise(A, lo, span)
            eps = max(0.0, float((NA[:, None, :] - N[None]).max(2).min(0).max()))      # additive epsilon, normalised
            found = np.array([np.any(np.all(np.abs(A - c) <= 2e-5 + 1e-6, axis=1)) for c in C])
            out = dict(case=lab["case"], main=main, method=m, run=run["run"], front=len(C), size=len(A),
                       share=run["reference_share"], share_check=float(found.mean()), share_sup=float(found[sup].mean()), hv=run["hv_ratio"], eps=eps)
            for r in ("p1", "p2"):
                own = scores(normalise(A, a_lo, a_span), r).argmin(1)
                exact = scores(N, r).min(1)
                SA = scores(NA, r)
                reg = np.maximum(SA[np.arange(len(TAGS)), own] - exact, 0.0)
                best_reg = np.maximum(SA.min(1) - exact, 0.0)            # loss from missing routes alone
                if r == "p1":
                    bound_fail += int(np.any(best_reg > eps + 1e-9))
                out[f"waste_{r}"] = float(waste(NA, N)[own].mean())
                same = np.all(np.abs(A[own] - C[picks[r]]) <= 2.1e-5, axis=1)
                out |= {f"reg_mean_{r}": float(reg.mean()), f"reg_max_{r}": float(reg.max()),
                        f"miss_mean_{r}": float(best_reg.mean()), f"miss_max_{r}": float(best_reg.max()),
                        f"same_{r}": float(same.mean())}
            regret_rows.append(out)
        assert start == len(pooled)

for name, rows in (("cases", case_rows), ("regret", regret_rows), ("preset_picks", preset_picks)):
    with open(HERE / f"data/{name}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]))
        w.writeheader()
        w.writerows(rows)

M = [r for r in case_rows if r["main"]]
col = lambda rows, k: np.array([r[k] for r in rows], float)
BANDS = {"1-10": (1, 10), "11-50": (11, 50), "51-100": (51, 100), ">100": (101, 10**9)}
res = {"n_cases": len(case_rows), "n_main": len(M), "pick_mismatch_with_saved": int(mismatch), "eps_bound_failures": bound_fail,
       "truncated": int(sum(r["truncated"] for r in case_rows)),
       "front_main": q(col(M, "front")), "front_all": q(col(case_rows, "front")), "routes_main": int(col(M, "front").sum()),
       "supported_main": int(col(M, "supported").sum()),
       "spread_main": {k: q(col(M, f"spread_{k}")) for k in "der"},
       "times_main": {k[2:]: q(col(M, k), 6) for k in M[0] if k.startswith("t_")},
       "expanded_main": q(col(M, "expanded")),
       "payoff": {"wrong_cases": int(col(M, "nadir_wrong").sum()), "ratio": q(col(M, "nadir_ratio")),
                  "same_p1": float(col(M, "pay_same_p1").mean()), "same_p2": float(col(M, "pay_same_p2").mean())},
       "rules_main": {r: {"reach": int(col(M, f"reach_{r}").sum()), "unsupported_pick_share": float(col(M, f"unsup_{r}").mean()),
                          "violations": int(col(M, f"viol_{r}").sum()), "checks": int(col(M, "viol_total").sum())} for r in RULES},
       "distinct_weight_vectors": len({tuple(np.round(w, 12)) for w in WT})}
for m in ("tuned_mopso", "pymoo_mopso"):
    R = [r for r in regret_rows if r["main"] and r["method"] == m]
    res[m] = {"all": {k: q(col(R, k), 5) for k in R[0] if k not in ("case", "main", "method", "run")}}
    for b, (a, z) in BANDS.items():
        B = [r for r in R if a <= r["front"] <= z]
        res[m][b] = {"cases": len({r["case"] for r in B}), **{k: q(col(B, k), 5) for k in
                     ("share", "hv", "eps", "reg_mean_p1", "reg_max_p1", "same_p1", "reg_mean_p2", "reg_max_p2", "same_p2", "miss_mean_p1", "miss_mean_p2")}}
(HERE / "data/results.json").write_text(json.dumps(res, indent=1))
print(json.dumps({k: v for k, v in res.items() if k not in ("tuned_mopso", "pymoo_mopso")}, indent=0))
for m in ("tuned_mopso", "pymoo_mopso"):
    print(m)
    for b, v in res[m].items():
        print(b, v.get("cases", ""), {k: (v[k]["mean"], v[k]["max"], v[k]["min"]) for k in
              ("share", "hv", "eps", "reg_mean_p1", "reg_max_p1", "same_p1", "miss_mean_p1", "reg_mean_p2", "reg_max_p2", "same_p2", "miss_mean_p2")})

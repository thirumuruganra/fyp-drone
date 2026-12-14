"""
Figures, tables and number macros for the Evaluation & Benchmarking Report.

Reads the frozen benchmark outputs (Implementation/outputs/benchmarks*,
29 Oct 2026) and the S3 recheck (Evaluation_Report/data). Writes
figures/*.png, tables/*.tex and tables/numbers.tex, so every number in the
report comes straight from the data.

    python Sem_8/Evaluation_Report/scripts/make_figures.py
    python Sem_8/Evaluation_Report/scripts/make_figures.py --syn Implementation/outputs/benchmarks_full --real Implementation/outputs/benchmarks_real_full --out Sem_8/Evaluation_Report/full_budget

Defaults regenerate the report set (benchmarks, benchmarks_real -> figures/, tables/).
"""
import argparse
import csv
import json
import shutil
import statistics as st
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[3]
REPORT = Path(__file__).resolve().parents[1]
_ap = argparse.ArgumentParser(description="Evaluation report figures, tables, number macros")
_ap.add_argument("--syn", type=Path, default=REPO / "Implementation/outputs/benchmarks")
_ap.add_argument("--real", type=Path, default=REPO / "Implementation/outputs/benchmarks_real")
_ap.add_argument("--out", type=Path, default=REPORT, help="writes <out>/figures and <out>/tables")
_args = _ap.parse_args()
SYN, REAL = _args.syn, _args.real
FIG, TAB = _args.out / "figures", _args.out / "tables"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(REPO / "Implementation"))
from module4_tier2_payload import PAYLOAD_PRESETS, TierTwoSelector  # noqa: E402

# Reports never name the real region: areas are lettered in config order.
AREAS = {
    "thiruvanmiyur": ("A", "coastal, mixed residential"),
    "t_nagar": ("B", "dense commercial core"),
    "guindy": ("C", "park, campus, restricted zones"),
    "anna_nagar": ("D", "planned grid, residential"),
    "velachery": ("E", "lake and wetland edge"),
    "sholinganallur": ("F", "IT parks, tall and sparse"),
}
WINDS = {"calm": "Calm", "sw_monsoon": "SW monsoon", "ne_monsoon": "NE monsoon"}
BANDS = {"short": "Short (1.5--2.5 km)", "medium": "Medium (3--4 km)", "long": "Long ($\\geq$5 km)"}
C_NAMOA, C_MOPSO, C_ASTAR, C_WS, C_MUTED = "#1f5fa8", "#d1495b", "#7a7a7a", "#e09f3e", "#c9c9c9"
WIND_C = {"calm": "#1f5fa8", "sw_monsoon": "#d1495b", "ne_monsoon": "#2a9d8f"}

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.3, "savefig.dpi": 200,
                     "savefig.bbox": "tight", "legend.frameon": False})


def rows(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def is_main(r):
    return r["box_m"] == "6000" and r["od"] != "far"


def save(fig, name):
    fig.savefig(FIG / name)
    plt.close(fig)
    print("figure", name)


def fmt(v, d=2):
    return f"{v:,.{d}f}"


# ── data ────────────────────────────────────────────────────────────────────
syn = rows(SYN / "benchmark_metrics.csv")
syn_runs = {r["scenario"]: r for r in rows(SYN / "mopso_run_summary.csv")}
real = rows(REAL / "real_metrics.csv")
timing = rows(REAL / "real_timing.csv")
real_runs = {r["case"]: r for r in rows(REAL / "real_mopso_summary.csv")}
tier2 = rows(REAL / "real_tier2_evidence.csv")
t2w = rows(REAL / "real_tier2_vs_weighted.csv")
robust = rows(REAL / "real_robustness.csv")
amort = rows(REAL / "real_amortization.csv")
profiles = {r["area"]: r for r in rows(REAL / "area_profiles.csv")}
settings = json.loads((REAL / "real_benchmark.json").read_text())["settings"]
syn_cfg = json.loads((SYN / "benchmark_metrics.json").read_text())["metadata"]["configuration"]
s3 = json.loads((REPORT / "data/s3_recheck.json").read_text())["rows"]

namoa_real = [r for r in real if r["method"] == "namoa" and is_main(r)]
pooled_real = {r["case"]: r for r in real if r["method"] == "mopso_pooled"}
tm = {r["case"]: r for r in timing}
cases = []
for r in namoa_real:
    share = float(pooled_real[r["case"]]["reference_share"])
    t = tm[r["case"]]
    cases.append({"case": r["case"], "area": r["area"], "wind": r["wind"], "od": r["od"],
                  "nodes": int(r["nodes"]), "front": int(r["front_size"]), "share": share,
                  "found": round(share * int(r["front_size"])),
                  "run_share": float(real_runs[r["case"]]["reference_share_mean"]),
                  "t1": float(t["t_tier1_s"]), "t2": float(t["t_tier2_s"]),
                  "tws": float(t["t_weighted_astar_s"]), "tmo": float(t["t_mopso_run_s"]),
                  "expanded": int(r["expanded"]), "truncated": r["truncated"] == "True"})

# ── number macros ───────────────────────────────────────────────────────────
N = {}
fronts = [c["front"] for c in cases]
N["NumCases"] = len(cases)
N["NumTruncated"] = sum(c["truncated"] for c in cases)
N["FrontMedian"] = f"{st.median(fronts):g}"
N["FrontMax"] = max(fronts)
N["FrontMin"] = min(fronts)
N["NamoaRoutes"] = f"{sum(fronts):,}"
N["PooledFound"] = f"{sum(c['found'] for c in cases):,}"
N["PooledSharePct"] = fmt(100 * st.mean(c["share"] for c in cases), 1)
N["RunSharePct"] = fmt(100 * st.mean(c["run_share"] for c in cases), 1)
N["FullFrontCases"] = sum(c["share"] >= 0.9999 for c in cases)
N["FullFrontMaxSize"] = max(c["front"] for c in cases if c["share"] >= 0.9999)
N["TOneMedian"] = fmt(st.median(c["t1"] for c in cases), 2)
N["TOneMax"] = fmt(max(c["t1"] for c in cases), 1)
N["TOneMin"] = fmt(min(c["t1"] for c in cases), 3)
N["MopsoRunMedian"] = fmt(st.median(c["tmo"] for c in cases), 1)
N["Speedup"] = f"{round(st.median(c['tmo'] / c['t1'] for c in cases))}"
t2_main = [r for r in tier2 if is_main(r)]
N["TTwoMedianMs"] = fmt(st.median(float(r["selection_latency_ms"]) for r in t2_main), 3)
N["NonExtremePct"] = fmt(100 * sum(r["point_type"] == "non-extreme" for r in t2_main) / len(t2_main), 1)
N["NumPicks"] = len(t2_main)
w_main = [r for r in t2w if is_main(r)]
N["SameAsWeightedPct"] = fmt(100 * sum(r["same_path"] == "True" for r in w_main) / len(w_main), 1)
N["WeightedOnFrontPct"] = fmt(100 * sum(r["weighted_on_front"] == "True" for r in w_main) / len(w_main), 1)
for lo, hi, key in [(1, 10, "A"), (11, 30, "B"), (31, 100, "C"), (101, 10**6, "D")]:
    sel = [c for c in cases if lo <= c["front"] <= hi]
    N[f"Band{key}Share"] = fmt(100 * st.mean(c["share"] for c in sel), 1)
    N[f"Band{key}N"] = len(sel)
    N[f"Band{key}TOne"] = fmt(st.median(c["t1"] for c in sel), 2)
slow = max(cases, key=lambda c: c["t1"])
N["SlowArea"] = AREAS[slow["area"]][0]
N["SlowFront"] = slow["front"]
N["SlowExpanded"] = f"{slow['expanded']:,}"
# synthetic
syn_n = [r for r in syn if r["method"] == "namoa"]
syn_p = {r["scenario"]: r for r in syn if r["method"] == "mopso_pooled"}
N["SynMatched"] = sum(float(syn_p[r["scenario"]]["reference_share"]) >= 0.9999 for r in syn_n)
N["SynScenarios"] = len(syn_n)
N["SynNamoaMax"] = fmt(max(float(r["runtime_s"]) for r in syn_n), 2)
N["SynRunMin"] = f"{min(float(v['runtime_s_mean']) for v in syn_runs.values()):.0f}"
N["SynRunMax"] = f"{max(float(v['runtime_s_mean']) for v in syn_runs.values()):.0f}"
N["SynReps"], N["SynSwarm"], N["SynIters"] = syn_cfg["mopso_repetitions"], syn_cfg["swarm_size"], syn_cfg["iterations"]
N["RealReps"], N["RealSwarm"], N["RealIters"] = settings["mopso_repetitions"], settings["swarm_size"], settings["iterations"]
N["MaxExplored"] = f"{settings['max_explored']:,}"
# amortization
am = [{k: float(v) for k, v in r.items()} for r in amort]
t2_step = am[1]["two_tier_s"] - am[0]["two_tier_s"]
N["AmTOne"] = fmt(am[0]["two_tier_s"] - t2_step, 3)
N["AmTTwoMs"] = fmt(1000 * t2_step, 3)
N["AmHundred"] = fmt(am[-1]["two_tier_s"], 3)
N["AmWsHundred"] = fmt(am[-1]["weighted_astar_s"], 2)
N["AmMoHundred"] = f"{am[-1]['mopso_s']:,.0f}"
N["AmBreakeven"] = int(next(r["missions"] for r in am if r["weighted_astar_s"] >= r["two_tier_s"]))
N["AmWsOneMs"] = fmt(1000 * am[0]["weighted_astar_s"], 1)
# S3 recheck
N["SThreeNamoa"] = s3[0]["routes"]
N["SThreeNamoaSec"] = s3[0]["seconds"]
N["SThreeFirst"] = s3[1]["routes"]
N["SThreeFirstOpt"] = s3[1]["pareto_optimal"]
N["SThreeBig"] = s3[3]["routes"]
N["SThreeBigOpt"] = s3[3]["pareto_optimal"]
N["SThreeBigSec"] = f"{s3[3]['seconds']:.0f}"
N["SThreeFive"] = s3[4]["routes"]
N["SThreeFiveOpt"] = s3[4]["pareto_optimal"]
N["SThreeFiveSec"] = f"{s3[4]['seconds']:.0f}"
rob = {w: [r for r in robust if r["wind"] == w] for w in ("sw_monsoon", "ne_monsoon")}
N["RobSW"] = fmt(100 * st.mean(float(r["still_nondominated"]) for r in rob["sw_monsoon"]), 0)
N["RobNE"] = fmt(100 * st.mean(float(r["still_nondominated"]) for r in rob["ne_monsoon"]), 0)
with open(TAB / "numbers.tex", "w") as fh:
    fh.write("% generated by scripts/make_figures.py; do not edit\n")
    for k, v in N.items():
        fh.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
print("numbers", len(N))

# ── tables ──────────────────────────────────────────────────────────────────
def write_table(name, lines):
    (TAB / name).write_text("% generated by scripts/make_figures.py\n" + "\n".join(lines) + "\n")
    print("table", name)


lines = []
for r in syn_n:
    s, p = r["scenario"], syn_p[r["scenario"]]
    run = syn_runs[s]
    size, nodes, dens = s.split("_")[0], r["nodes"], float(r["density"])
    found = round(float(p["reference_share"]) * int(r["front_size"]))
    run_found = float(run["reference_share_mean"]) * int(r["front_size"])
    lines.append(f"{size} & {nodes} & {dens:.2f} & {r['front_size']} & {float(r['runtime_s']):.3f} & "
                 f"{found} & {run_found:.1f} & {float(run['runtime_s_mean']):.0f} & {float(run['hv_ratio_mean']):.4f} \\\\")
write_table("tab_syn.tex", lines)

lines = []
for area, (letter, desc) in AREAS.items():
    sel = [c for c in cases if c["area"] == area]
    pr = profiles[area]
    lines.append(f"{letter} & {desc} & {int(pr['nodes'])} & {int(pr['edges']):,} & {int(pr['n_buildings']):,} & "
                 f"{int(pr['n_restricted_zones'])} & {int(pr['n_water_zones'])} & {float(pr['bldg_h_max_m']):.0f} & "
                 f"${int(round(float(pr['ground_min_m'])))}$ to {int(round(float(pr['ground_max_m'])))} \\\\")
write_table("tab_areas.tex", lines)

lines = []
for area, (letter, _) in AREAS.items():
    sel = [c for c in cases if c["area"] == area]
    lines.append(f"{letter} & {st.mean(c['front'] for c in sel):.1f} & {max(c['front'] for c in sel)} & "
                 f"{100 * st.mean(c['share'] for c in sel):.1f} & {sum(c['share'] >= 0.9999 for c in sel)} & "
                 f"{st.median(c['t1'] for c in sel):.2f} & {st.median(c['tmo'] for c in sel):.1f} \\\\")
write_table("tab_real_area.tex", lines)

lines = []
for w, wl in WINDS.items():
    for b, bl in BANDS.items():
        sel = [c for c in cases if c["wind"] == w and c["od"] == b]
        lines.append(f"{wl} & {bl} & {st.mean(c['front'] for c in sel):.1f} & "
                     f"{100 * st.mean(c['share'] for c in sel):.1f} & {st.median(c['t1'] for c in sel):.2f} & "
                     f"{st.median(c['tmo'] for c in sel):.1f} \\\\")
write_table("tab_real_wind.tex", lines)

lines = []
for r in s3:
    lines.append(f"{r['run'].replace('*', '*')} & {r['budget']} & {r['routes']} & {r['pareto_optimal']} & "
                 f"{r['namoa_beaten']} & {r['seconds']:g} \\\\")
write_table("tab_s3.tex", lines)

lines = []
dummy = TierTwoSelector([([1.0, 1.0, 1.0], [0]), ([2.0, 0.5, 0.5], [0])])
for name, p in PAYLOAD_PRESETS.items():
    wr, wd, we = dummy._derive_amplified_weights(p["F"], p["W"], p["U"], p["P"])
    sel = [r for r in t2_main if r["preset"] == name]
    same = [r for r in w_main if r["preset"] == name]
    lines.append(f"{name.replace('_', ' ').title()} & {p['F']} & {p['W']} & {p['U']} & {p['P']} & "
                 f"{wd:.2f} & {we:.2f} & {wr:.2f} & "
                 f"{100 * sum(r['point_type'] == 'non-extreme' for r in sel) / len(sel):.0f} & "
                 f"{100 * sum(r['same_path'] == 'True' for r in same) / len(same):.0f} \\\\")
write_table("tab_tier2.tex", lines)

lines = []
for w in ("sw_monsoon", "ne_monsoon"):
    rs = rob[w]
    lines.append(f"{WINDS[w]} & {len(rs)} & {st.mean(int(r['calm_front_size']) for r in rs):.1f} & "
                 f"{st.mean(int(r['wind_front_size']) for r in rs):.1f} & "
                 f"{100 * st.mean(float(r['still_nondominated']) for r in rs):.0f} & "
                 f"{st.mean(float(r['hv_kept']) for r in rs):.3f} \\\\")
write_table("tab_robust.tex", lines)

# ── concept figures ─────────────────────────────────────────────────────────
rng = np.random.default_rng(7)
pts = np.column_stack([rng.uniform(5, 9, 40), rng.uniform(2, 9, 40)])
pts = pts[(pts[:, 0] - 4) * (pts[:, 1] - 1) > 6]
front = np.array([p for p in pts if not any((q <= p).all() and (q < p).any() for q in pts)])
front = front[np.argsort(front[:, 0])]
fig, ax = plt.subplots(figsize=(6.2, 4.2))
ax.scatter(pts[:, 0], pts[:, 1], s=25, color=C_MUTED, label="a possible route (dominated)")
ax.step(front[:, 0], front[:, 1], where="post", color=C_NAMOA, lw=1, alpha=0.5)
ax.scatter(front[:, 0], front[:, 1], s=45, color=C_NAMOA, zorder=3, label="Pareto-optimal route (the front)")
ax.annotate("shortest", front[0], xytext=(10, 8), textcoords="offset points")
ax.annotate("safest", front[-1], xytext=(-10, 10), textcoords="offset points", ha="right")
mid = front[len(front) // 2]
ax.scatter(*mid, s=160, facecolor="none", edgecolor=C_MOPSO, lw=2, zorder=4)
ax.annotate("a balanced route\n(Tier 2 may pick this\nfor a fragile parcel)", mid, xytext=(25, 25),
            textcoords="offset points", arrowprops={"arrowstyle": "->", "color": C_MOPSO}, color=C_MOPSO)
dom = pts[np.argmax(pts.sum(axis=1))]
ax.annotate("dominated: another route is\nboth shorter and safer", dom, xytext=(-150, -5),
            textcoords="offset points", arrowprops={"arrowstyle": "->", "color": "#555"}, color="#555")
ax.set_xlabel("distance (km)  $\\rightarrow$ lower is better")
ax.set_ylabel("risk  $\\rightarrow$ lower is better")
ax.legend(loc="lower left", fontsize=8)
save(fig, "fig_concept_pareto.png")

fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.6))
ref = np.array([10, 10])
f2 = front
xs = np.r_[f2[:, 0], ref[0]]
for i, p in enumerate(f2):
    nxt = f2[i + 1, 0] if i + 1 < len(f2) else ref[0]
    a1.fill_between([p[0], nxt], p[1], ref[1], color=C_NAMOA, alpha=0.18, lw=0)
a1.scatter(f2[:, 0], f2[:, 1], color=C_NAMOA, s=30, zorder=3)
a1.scatter(*ref, marker="x", color="k")
a1.annotate("reference point\n(worst corner)", ref, xytext=(-80, -40), textcoords="offset points", fontsize=8)
a1.set_title("Hypervolume (HV): shaded area,\nbigger is better", fontsize=10)
a1.set_xlabel("distance")
a1.set_ylabel("risk")
approx = f2[::3] + np.array([0.15, 0.25])
a2.scatter(f2[:, 0], f2[:, 1], color=C_NAMOA, s=30, label="true front", zorder=3)
a2.scatter(approx[:, 0], approx[:, 1], marker="x", color=C_MOPSO, s=40, label="a method's answer", zorder=3)
for p in f2:
    q = approx[np.argmin(np.linalg.norm(approx - p, axis=1))]
    a2.plot([p[0], q[0]], [p[1], q[1]], color="#888", lw=0.8)
a2.set_title("IGD: average grey line length,\nsmaller is better (0 = whole front found)", fontsize=10)
a2.set_xlabel("distance")
a2.legend(fontsize=8)
save(fig, "fig_concept_metrics.png")

# ── S3 recheck ──────────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(7.5, 3.2))
labels = [r["run"] for r in s3][::-1]
opt = [r["pareto_optimal"] for r in s3][::-1]
tot = [r["routes"] for r in s3][::-1]
cols = [C_MOPSO] * (len(s3) - 1) + [C_NAMOA]
ax.barh(labels, opt, color=cols)
ax.barh(labels, np.array(tot) - np.array(opt), left=opt, color=C_MUTED, label="found but not optimal")
for y, t in enumerate(tot):
    ax.text(t + 1, y, str(t), va="center", fontsize=9)
ax.axvline(s3[0]["routes"], color="k", ls="--", lw=1)
ax.set_xlabel("routes returned on graph S3 (first-pass code)")
ax.legend(loc="lower right", fontsize=8)
ax.grid(axis="y", alpha=0)
save(fig, "fig_s3_recheck.png")

# ── synthetic: front sizes and run times ────────────────────────────────────
names = [r["scenario"].replace("_", " ") for r in syn_n]
x = np.arange(len(syn_n))
fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 5.6), sharex=True)
nf = [int(r["front_size"]) for r in syn_n]
pf = [float(syn_p[r["scenario"]]["reference_share"]) * int(r["front_size"]) for r in syn_n]
rf = [float(syn_runs[r["scenario"]]["reference_share_mean"]) * int(r["front_size"]) for r in syn_n]
a1.bar(x - 0.27, nf, 0.27, color=C_NAMOA, label="NAMOA* (exact front)")
a1.bar(x, pf, 0.27, color=C_MOPSO, label=f"MOPSO, {syn_cfg['mopso_repetitions']} runs pooled")
a1.bar(x + 0.27, rf, 0.27, color="#f2a7b0", label="MOPSO, one run (mean)")
a1.set_ylabel("optimal routes found")
a1.legend(fontsize=8)
a2.bar(x - 0.2, [float(r["runtime_s"]) for r in syn_n], 0.4, color=C_NAMOA, label="NAMOA*")
a2.bar(x + 0.2, [float(syn_runs[r["scenario"]]["runtime_s_mean"]) for r in syn_n], 0.4, color=C_MOPSO,
       label="MOPSO, one run")
a2.set_yscale("log")
a2.set_ylabel("run time (s, log scale)")
a2.set_xticks(x, names, rotation=30, ha="right")
a2.legend(fontsize=8)
save(fig, "fig_syn_results.png")

# ── real: share found vs front size, and Tier 1 time vs front size ──────────
fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.5, 3.8))
for w, lab in WINDS.items():
    sel = [c for c in cases if c["wind"] == w]
    a1.scatter([c["front"] for c in sel], [100 * c["share"] for c in sel], s=28, color=WIND_C[w], label=lab, alpha=0.85)
    a2.scatter([c["front"] for c in sel], [c["t1"] for c in sel], s=28, color=WIND_C[w], label=lab, alpha=0.85)
a2.scatter(fronts, [c["tmo"] for c in cases], s=22, marker="x", color="#555", label="one MOPSO run")
for a in (a1, a2):
    a.set_xscale("log")
    a.set_xlabel("size of the exact front (routes, log scale)")
a1.set_ylabel("% of the exact front found\nby pooled MOPSO")
a1.set_ylim(0, 105)
a2.set_yscale("log")
a2.set_ylabel("run time (s, log scale)")
a1.legend(fontsize=8, loc="lower left")
a2.legend(fontsize=8, loc="lower right")
a1.set_title("MOPSO misses more as the front grows", fontsize=10)
a2.set_title("NAMOA* time grows with the front", fontsize=10)
save(fig, "fig_real_share_time.png")

# ── real: scaling with lattice size ─────────────────────────────────────────
far = [r for r in timing if r["od"] == "far"]
fig, ax = plt.subplots(figsize=(6, 3.6))
for key, lab, col, ls in [("t_tier1_s", "NAMOA* (Tier 1)", C_NAMOA, "-"), ("t_mopso_run_s", "one MOPSO run", C_MOPSO, "--")]:
    for b in (2000, 4000, 6000):
        v = [float(r[key]) for r in far if int(r["box_m"]) == b]
        ax.scatter([b / 1000] * len(v), v, color=col, s=18, alpha=0.6)
    med = [st.median(float(r[key]) for r in far if int(r["box_m"]) == b) for b in (2000, 4000, 6000)]
    ax.plot([2, 4, 6], med, ls, color=col, label=lab)
nodes = {b: round(st.mean(int(r["nodes"]) for r in far if int(r["box_m"]) == b)) for b in (2000, 4000, 6000)}
ax.set_xticks([2, 4, 6], [f"{b // 1000} km box\n(~{nodes[b]} nodes)" for b in (2000, 4000, 6000)])
ax.set_yscale("log")
ax.set_ylabel("run time (s, log scale)")
ax.legend(fontsize=8)
save(fig, "fig_real_scaling.png")

# ── real: one example front ─────────────────────────────────────────────────
EX = "thiruvanmiyur_6000m_sw_monsoon_long"
case = json.loads((REAL / "cases" / f"{EX}.json").read_text())
fr = case["fronts"]
nm = np.array(fr["namoa"])
mo = np.unique(np.round(np.array(fr["mopso_pooled"]), 6), axis=0)  # runs repeat the same routes
mo = np.array([p for p in mo if not any((q <= p).all() and (q < p).any() for q in mo)])
picks = [r for r in tier2 if r["case"] == EX]
fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.8))
for ax, (i, j, xl, yl) in zip(axes, [(0, 2, "distance (km)", "risk exposure"), (1, 2, "energy (proxy)", "risk exposure")]):
    ax.scatter(nm[:, i], nm[:, j], s=40, facecolor="none", edgecolor=C_NAMOA, label=f"NAMOA* ({len(nm)} routes)")
    ax.scatter(mo[:, i], mo[:, j], s=18, marker="x", color=C_MOPSO, label=f"pooled MOPSO ({len(mo)} routes)")
    for k, mk in [("astar_distance", "^"), ("astar_energy", "v"), ("astar_risk", "s")]:
        p = np.array(fr[k])[0]
        ax.scatter(p[i], p[j], marker=mk, s=60, color=C_ASTAR, label=k.replace("astar_", "A* ").replace("_", " "))
    for r in picks:
        v = [float(r["distance"]), float(r["energy"]), float(r["risk"])]
        ax.scatter(v[i], v[j], s=110, marker="*", color=C_WS, edgecolor="k", lw=0.4, zorder=5)
    ax.scatter([], [], s=110, marker="*", color=C_WS, edgecolor="k", lw=0.4, label="Tier 2 picks (4 presets)")
    ax.set_xlabel(xl)
    ax.set_ylabel(yl)
axes[1].legend(fontsize=7, loc="upper right")
save(fig, "fig_real_example_front.png")
N_EX = {"ExNamoa": len(nm), "ExMopso": len(mo), "ExShare": fmt(100 * float(pooled_real[EX]["reference_share"]), 0)}
with open(TAB / "numbers.tex", "a") as fh:
    for k, v in N_EX.items():
        fh.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")

# ── amortization ────────────────────────────────────────────────────────────
n = [r["missions"] for r in am]
fig, ax = plt.subplots(figsize=(7, 3.8))
ax.plot(n, [r["two_tier_s"] for r in am], color=C_NAMOA, lw=2.2, label="two-tier: Tier 1 once + Tier 2 per mission")
ax.annotate(f"Tier 1 once: {N['AmTOne']} s\n+ Tier 2 per mission: {N['AmTTwoMs']} ms\n"
            f"= {N['AmHundred']} s after 100 missions", (100, am[-1]["two_tier_s"]), xytext=(-150, 18),
            textcoords="offset points", fontsize=8, color=C_NAMOA)
ax.plot(n, [r["weighted_astar_s"] for r in am], color=C_WS, lw=2, label="weighted-sum A*, re-run per mission")
ax.plot(n, [r["mopso_s"] for r in am], color=C_MOPSO, lw=2, label="MOPSO, re-run per mission")
ax.axvline(N["AmBreakeven"], color="#888", lw=0.8, ls="--")
ax.annotate(f"break-even with weighted-sum A*\nat {N['AmBreakeven']} missions", (N["AmBreakeven"], 0.05),
            xytext=(8, 0), textcoords="offset points", fontsize=8, color="#555")
ax.set_yscale("log")
ax.set_xlabel("number of missions on the same route pair")
ax.set_ylabel("total compute time (s, log scale)")
ax.legend(fontsize=8, loc="lower right")
save(fig, "fig_amortization.png")

# ── Tier 2 pick types ───────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(6.5, 2.8))
pn = list(PAYLOAD_PRESETS)
ne = [sum(r["point_type"] == "non-extreme" for r in t2_main if r["preset"] == p) for p in pn]
ex = [sum(r["point_type"] != "non-extreme" for r in t2_main if r["preset"] == p) for p in pn]
lab = [p.replace("_", " ") for p in pn]
ax.barh(lab, ne, color=C_NAMOA, label="balanced (non-extreme) route")
ax.barh(lab, ex, left=ne, color=C_MUTED, label="an extreme route (shortest, cheapest or safest)")
for y, (a_, b_) in enumerate(zip(ne, ex)):
    ax.text(a_ / 2, y, str(a_), color="white", ha="center", va="center", fontsize=9)
ax.set_xlabel(f"Tier 2 picks over the {len(cases)} main real-area cases")
ax.legend(fontsize=8, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
ax.grid(axis="y", alpha=0)
save(fig, "fig_tier2_picks.png")

# ── airspace figures from the benchmark run ─────────────────────────────────
shutil.copy(SYN / "benchmark_graphs.png", FIG / "fig_syn_graphs.png")
im3 = Image.open(REAL / "airspace_3d" / "guindy_cells.png")
im3.crop((0, 60, *im3.size)).save(FIG / "fig_airspace_3d.png")  # drop baked-in title (rows 17-39)
img = Image.open(REAL / "real_terrain_maps.png").convert("RGB")
draw = ImageDraw.Draw(img)
font = ImageFont.truetype(str(Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans-Bold.ttf"), 22)
W, H = img.size
# panel titles sit in two rows above the 3x2 grid of maps (positions measured on this image)
title_rows = [(46, 74), (870, 900)]
centres = [405, 1203, 2001]
order = list(AREAS)
mid_fronts = {}
for area in order:
    c = next(cc for cc in cases if cc["area"] == area and cc["wind"] == "sw_monsoon" and cc["od"] == "long")
    mid_fronts[area] = (c["nodes"], c["front"])
for k, area in enumerate(order):
    y0, y1 = title_rows[k // 3]
    cx = centres[k % 3]
    draw.rectangle([cx - 390, y0, cx + 390, y1], fill="white")
    nodes_, front_ = mid_fronts[area]
    txt = f"Area {AREAS[area][0]} ({nodes_} nodes, front {front_})"
    tw = draw.textlength(txt, font=font)
    draw.text((cx - tw / 2, y0 + 2), txt, fill="black", font=font)
img.save(FIG / "fig_real_areas_map.png")
print("figure fig_real_areas_map.png")

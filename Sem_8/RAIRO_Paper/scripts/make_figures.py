"""Data figures for the RAIRO-OR paper (vector PDF, readable in black and white: every series
has its own marker or line style).  Everything is plotted from saved results; nothing is drawn by hand.

Run from the repo root after selection_analysis.py (it also leaves the pickled lattices in %TEMP%):
    python Sem_8/RAIRO_Paper/scripts/make_figures.py [maps reach ...]
"""
import csv, json, os, pickle, sys, tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection

HERE = Path(__file__).resolve().parent
REPO, PAPER = HERE.parents[2], HERE.parent
IMPL, FIG = REPO / "Implementation", PAPER / "figures"
REAL = IMPL / "outputs/benchmarks_real_full_v3"
sys.path[:0] = [str(HERE), str(IMPL)]
plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": "#e3e3e3", "grid.linewidth": 0.6,
                     "axes.axisbelow": True, "legend.frameon": False, "savefig.bbox": "tight", "pdf.fonttype": 42})
C1, C2, C3, INK, MUTE = "#2a78d6", "#eb6834", "#1baf7a", "#222222", "#8a8a8a"
GREY = matplotlib.colors.LinearSegmentedColormap.from_list("g", ["#f4f4f4", "#9a9a9a"])   # stops at mid grey so routes stay visible
LETTER = dict(thiruvanmiyur="A", t_nagar="B", guindy="C", anna_nagar="D", velachery="E", sholinganallur="F")

rows = lambda p: list(csv.DictReader(open(p, newline="", encoding="utf-8")))
sel = json.loads((PAPER / "data/selection_analysis.json").read_text())["cases"]
case = lambda key: json.loads((REAL / f"cases/{key}.json").read_text())


def save(fig, name):
    fig.savefig(FIG / name); fig.savefig((FIG / name).with_suffix(".png"), dpi=130); plt.close(fig)


def recall_and_time():
    t = {r["case"]: r for r in rows(REPO / "Sem_8/Evaluation_Report/data/planner_times.csv")}
    metr = {(r["case"], r["method"]): r for r in rows(REAL / "real_metrics.csv")}
    runs = {(r["case"], r["method"]): r for r in rows(REAL / "real_mopso_summary.csv")}
    keys = [r["case"] for r in sel]; n = np.array([r["front"] for r in sel])
    fig, ax = plt.subplots(1, 2, figsize=(6.6, 2.9))
    for m, lab, c, mk in (("tuned_mopso", "Tuned MOPSO", C2, "^"), ("pymoo_mopso", "pymoo MOPSO", C3, "s")):
        ax[0].plot(n, [100 * float(runs[k, m]["reference_share_mean"]) for k in keys], mk, mfc="white", mec=c, ms=4.5, label=f"{lab}, one run")
        ax[0].plot(n, [100 * float(metr[k, m + "_pooled"]["reference_share"]) for k in keys], mk, color=c, mec="white", mew=.5, ms=5, label=f"{lab}, 30 runs pooled")
        ax[1].plot(n, [float(t[k][m + "_s"]) for k in keys], mk, color=c, mec="white", mew=.5, ms=5, label=f"{lab}, one run")
    ax[1].plot(n, [float(t[k]["namoa_s"]) for k in keys], "o", color=C1, mec="white", mew=.5, ms=5, label="NAMOA*")
    ax[1].plot(n, [float(t[k]["ltmoa_s"]) for k in keys], "x", color=INK, ms=4, mew=.9, label="LTMOA*")
    ax[0].set(xscale="log", ylim=(0, 104), xlabel="size of the exact front", ylabel="share of exact front found (%)")
    ax[1].set(xscale="log", yscale="log", ylim=(2e-3, 2e3), xlabel="size of the exact front", ylabel="run time (s)")
    ax[0].legend(fontsize=7, loc="lower left", handletextpad=.2); ax[1].legend(fontsize=7, loc="upper left", ncol=2, handletextpad=.2, columnspacing=.8)
    for a, s in zip(ax, "ab"): a.set_title(f"({s})", fontsize=9)
    fig.tight_layout(); save(fig, "recall_time.pdf")


def front_example(key="anna_nagar_6000m_sw_monsoon_long"):
    from selection_analysis import PRE, TAGS, linear, norm, supported, weights
    C = np.array([g for g, _ in case(key)["namoa_front"]]); N = norm(C, C.min(0), C.max(0)); s = supported(N)
    tagged = sorted({linear(N, weights(t)) for t in TAGS}); pr = {}
    for n, t in PRE.items(): pr.setdefault(linear(N, weights(t)), []).append(n.replace("_", " "))
    fig, ax = plt.subplots(1, 2, figsize=(6.6, 2.9), sharey=True)
    for a, k, lab in ((ax[0], 0, "distance (km)"), (ax[1], 1, "energy cost (km-equivalent)")):
        a.plot(C[~s, k], C[~s, 2], "o", mfc="white", mec=MUTE, ms=4, label=f"unsupported ({(~s).sum()})")
        a.plot(C[s, k], C[s, 2], "o", color=C1, mec="white", mew=.5, ms=5.5, label=f"supported ({s.sum()})")
        a.plot(C[tagged, k], C[tagged, 2], "D", mfc="none", mec=INK, ms=8.5, mew=1, label=f"selected by some tag ({len(tagged)})")
        a.set_xlabel(lab)
    ax[0].set_ylabel("risk exposure"); ax[1].legend(fontsize=7.5, loc="upper right")
    fig.tight_layout(); save(fig, "front_example.pdf"); print("front example", key, len(C), s.sum(), len(tagged), pr)


def reach():
    n = np.array([r["front"] for r in sel])
    fig, a = plt.subplots(figsize=(4.3, 2.9)); x = np.array([1.8, 320])
    a.plot(x, x, "-", color=MUTE, lw=1); a.text(95, 52, "whole front", fontsize=7.5, color=INK, rotation=38)
    a.plot(n, [r["supported"] for r in sel], "o", color=C1, mec="white", mew=.5, ms=5.5, label="supported points")
    a.plot(n, [r["cheby_picked"] for r in sel], "s", mfc="white", mec=C3, ms=4.5, label="reached by tags, Chebyshev score")
    a.plot(n, [r["picked"] for r in sel], "^", color=C2, mec="white", mew=.5, ms=5.5, label="reached by tags, linear score")
    a.set(xscale="log", yscale="log", xlabel="size of the exact front", ylabel="number of routes"); a.set_ylim(.7, 2500); a.legend(fontsize=7.5, loc="upper left")
    save(fig, "reach.pdf")


def sensitivity():
    w = [r for r in rows(IMPL / "outputs/weight_sensitivity/sensitivity_by_weight.csv") if "search" in r["method"]]; assert len(w) == 22
    get = lambda k, s: next(r for r in w if r["weight"] == k and float(r["scale"]) == s)
    names = dict(population="population", nfz="restricted zone", building="building", water="water", comm="communication", turbulence="turbulence", terrain="terrain", wind="crosswind")
    fig, ax = plt.subplots(1, 2, figsize=(6.6, 2.7), gridspec_kw={"width_ratios": [8, 5]})
    def dots(a, labels, lo, hi):
        y = np.arange(len(labels))[::-1]
        a.hlines(y, np.minimum(lo, hi), np.maximum(lo, hi), color="#c9c9c9", lw=1.5, zorder=1)
        a.plot(lo, y, "o", color=C1, mec="white", ms=6.5, label=r"$\times 0.5$"); a.plot(hi, y, "^", color=C2, mec="white", ms=6.5, label=r"$\times 1.5$")
        a.set(yticks=y, yticklabels=labels, xlim=(50, 101), xlabel="selections unchanged (%)", ylim=(-.6, len(labels) - .4)); a.grid(axis="y", visible=False)
    dots(ax[0], list(names.values()), [float(get(k, .5)["unchanged_pct"]) for k in names], [float(get(k, 1.5)["unchanged_pct"]) for k in names])
    m = lambda t, s: 100 * np.mean([r[f"mult_{t}_{s}_presets"] for r in sel])
    dots(ax[1], ["fragility", "weight class", "urgency"], [m(t, .5) for t in "FWU"], [m(t, 1.5) for t in "FWU"])
    ax[0].legend(fontsize=7.5, loc="lower left"); ax[0].set_title("(a) risk weights", fontsize=9); ax[1].set_title("(b) tag multipliers", fontsize=9)
    fig.tight_layout(); save(fig, "sensitivity.pdf")


def maps(keys=("anna_nagar_6000m_sw_monsoon_long", "sholinganallur_6000m_sw_monsoon_long")):
    import config as cfg
    from module1_graph_builder import apply_weather
    from run_real_benchmarks import select_areas, wind_snapshot
    cwd = os.getcwd(); os.chdir(IMPL)
    fig, ax = plt.subplots(1, 2, figsize=(6.6, 3.5)); allrho = []
    for a, key in zip(ax, keys):
        c = case(key); aid = c["labels"]["area"]
        G = pickle.loads((Path(tempfile.gettempdir()) / f"rairo_graph_{aid}.pkl").read_bytes())
        apply_weather(G, wind_snapshot(select_areas([aid])[0], c["labels"]["wind"]))
        P = {v: (d["x_m"] / 1000, d["y_m"] / 1000) for v, d in G.nodes(data=True)}
        rho = np.array([np.mean([G[v][u]["rho"] for u in G[v]]) for v in G])
        h = a.scatter(*np.array([P[v] for v in G]).T, c=rho, cmap=GREY, vmin=0, vmax=.8, s=17, marker="s", linewidths=0)
        a.add_collection(LineCollection([[P[v] for v in p] for _, p in c["namoa_front"]], colors=C1, lw=.7, alpha=.75, label="exact front"))
        a.plot(*np.array([P[v] for v in c["picks"]["emergency_medicine"]]).T, "--", color=C2, lw=2.2, label="emergency medicine")
        a.plot(*np.array([P[v] for v in c["picks"]["fragile_medical"]]).T, "-", color=INK, lw=1.7, label="fragile medical")
        a.plot(*P[c["source"]], "o", mfc="white", mec=INK, ms=7, mew=1.3); a.plot(*P[c["target"]], "*", mfc="white", mec=INK, ms=11, mew=1)
        a.set(aspect="equal", title=f"Area {LETTER[aid]}, {len(c['namoa_front'])} routes", xlabel="east (km)", xlim=(-3.1, 3.1), ylim=(-3.1, 3.1)); a.title.set_fontsize(9); a.grid(False)
    ax[0].set_ylabel("north (km)"); os.chdir(cwd)
    fig.tight_layout(rect=(0, .07, .93, 1)); cb = fig.colorbar(h, cax=fig.add_axes([.94, .25, .012, .6])); cb.set_label("mean edge risk score at node", fontsize=8); cb.ax.tick_params(labelsize=7)
    fig.legend(*ax[0].get_legend_handles_labels(), loc="lower center", ncol=3, fontsize=8); save(fig, "maps.pdf")


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    todo = {f.__name__: f for f in (recall_and_time, front_example, reach, sensitivity, maps)}
    for name in sys.argv[1:] or todo: todo[name]()          # unknown name = KeyError

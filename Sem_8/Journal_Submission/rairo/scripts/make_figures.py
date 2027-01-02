"""Plots of the computed data only.  python make_figures.py -> ../figures/*.pdf"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parents[1]
CASES = HERE.parents[2] / "Implementation/outputs/benchmarks_real_full_v3/cases"
BLUE, ORANGE, AQUA, INK, GREY = "#257de0", "#f47230", "#00b894", "#191919", "#666666"
plt.rcParams.update({"font.family": "serif", "font.serif": ["STIXGeneral"], "mathtext.fontset": "stix", "font.size": 9,
                     "axes.edgecolor": GREY, "axes.labelcolor": INK, "xtick.color": GREY, "ytick.color": GREY,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e7e7e7",
                     "grid.linewidth": .6, "axes.axisbelow": True, "legend.frameon": False, "pdf.fonttype": 42})
read = lambda n: list(csv.DictReader(open(HERE / f"data/{n}.csv", newline="")))


def save(fig, name):
    fig.savefig(HERE / f"figures/{name}.pdf", bbox_inches="tight")
    fig.savefig(HERE / f"figures/{name}.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def example():
    d = json.loads((CASES / "sholinganallur_6000m_sw_monsoon_long.json").read_text())
    m = json.loads((HERE / "data/map_sholinganallur.json").read_text())
    xy = {int(k): np.array(v) / 1000 for k, v in m["nodes"].items()}
    pick = {t["preset"]: t["selected_index"] for t in d["tables"]["tier2"]}
    show = [("fragile_medical", "fragile", BLUE, "-", "o"), ("mixed_cargo", "mixed", AQUA, "--", "s"),
            ("emergency_medicine", "emergency", ORANGE, ":", "^")]
    C = np.array([g for g, _ in d["namoa_front"]])
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.6, 3.1), gridspec_kw={"wspace": .32})
    P = np.array(list(xy.values()))
    a.scatter(*P.T, s=1.2, c="#9a9a9a", lw=0)
    for _, p in d["namoa_front"]:
        a.plot(*np.array([xy[n] for n in p]).T, color="#bdbdbd", lw=.5, zorder=1)
    for key, _, c, ls, _ in show:
        a.plot(*np.array([xy[n] for n in d["namoa_front"][pick[key]][1]]).T, color=c, ls=ls, lw=2, zorder=3)
    for n, t, off in ((d["source"], "start", (-9, 7)), (d["target"], "goal", (5, 4))):
        a.plot(*xy[n], "o", ms=5, color=INK, zorder=4)
        a.annotate(t, xy[n], xytext=off, textcoords="offset points", fontsize=8)
    a.set(aspect="equal", xlabel="east (km)", ylabel="north (km)")
    a.grid(False)
    b.scatter(C[:, 0], C[:, 2], s=9, c="#9a9a9a", lw=0)
    for key, name, c, _, mk in show:
        b.scatter(*C[pick[key]][[0, 2]], s=60, c=c, marker=mk, edgecolor="white", lw=1, zorder=3)
    b.set(xlabel="length (km)", ylabel="risk exposure")
    h = [Line2D([], [], color=c, ls=ls, lw=2, marker=mk, ms=6, mec="white", label=n) for _, n, c, ls, mk in show]
    h.append(Line2D([], [], color="#9a9a9a", lw=.8, marker=".", label="other efficient routes"))
    b.legend(handles=h, fontsize=8, loc="upper right", handlelength=2.6)
    save(fig, "route_example")     # not "example": MiKTeX ships an example.pdf that LaTeX would load instead


def runtime():
    cases, fine = read("cases"), read("fine_lattice")
    fig, ax = plt.subplots(figsize=(4.9, 3.2))
    x = [int(r["front"]) for r in cases]
    for k, n, c, mk in (("t_pymoo_mopso", "MOPSO-CD, one run", AQUA, "s"), ("t_tuned_mopso", "path MOPSO, one run", ORANGE, "^"),
                        ("t_emoa", "EMOA*, exact", BLUE, "o")):
        ax.scatter(x, [float(r[k]) for r in cases], s=17, c=c, marker=mk, edgecolor="white", lw=.4, label=n)
    ax.scatter([int(r["front_100m"]) for r in fine], [float(r["emoa_s"]) for r in fine], s=22, facecolor="none",
               edgecolor=BLUE, marker="o", lw=1, label="EMOA*, exact, 100 m lattice")
    ax.set(xscale="log", yscale="log", xlabel="number of efficient cost vectors", ylabel="run time (s)", ylim=(2e-4, 60))
    ax.legend(fontsize=8, loc="center left", bbox_to_anchor=(1, .5))
    save(fig, "runtime")


def coverage():
    rows = [r for r in read("regret") if r["main"] == "True"]
    bands = [(1, 10), (11, 50), (51, 100), (101, 999)]
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.7), sharey=True, gridspec_kw={"wspace": .1})
    for ax, m, t in zip(axes, ("tuned_mopso", "pymoo_mopso"), ("path MOPSO", "MOPSO-CD")):
        for k, n, c, mk, ls, dx in (("same_p1", "same route chosen", BLUE, "o", "-", -.06), ("share", "efficient routes found", ORANGE, "^", "--", .06)):
            v = [100 * np.array([float(r[k]) for r in rows if r["method"] == m and a <= int(r["front"]) <= b]) for a, b in bands]
            mid = np.array([x.mean() for x in v])
            lo, hi = (np.array([np.quantile(x, q) for x in v]) for q in (.05, .95))
            ax.errorbar(np.arange(4) + dx, mid, yerr=[np.maximum(mid - lo, 0), np.maximum(hi - mid, 0)], color=c, marker=mk, ls=ls, lw=1.8, ms=6,
                        elinewidth=1, capsize=2.5, label=n)
        ax.set_xticks(range(4), ["1–10", "11–50", "51–100", ">100"])
        ax.set(xlabel="size of the exact front", ylim=(0, 104))
        ax.set_title(t, fontsize=9, color=INK)
    axes[0].set_ylabel("per cent")
    axes[0].legend(fontsize=8, loc="lower left")
    save(fig, "coverage")


def wind():
    rows = read("wind_sweep")
    fig, axes = plt.subplots(2, 2, figsize=(6.4, 3.9), sharey="row", sharex="col", gridspec_kw={"wspace": .1, "hspace": .16})
    for j, (kind, xl) in enumerate((("speed", "change of wind speed (km/h)"), ("direction", "change of wind direction (deg)"))):
        xs = sorted({float(r["delta"]) for r in rows if r["kind"] == kind})
        for i, (suffix, yl, f) in enumerate((("same", "same route (%)", 100), ("mean", "mean loss", 1))):
            ax = axes[i, j]
            for name, lab, c, mk, ls in (("stale", "old", ORANGE, "^", "--"), ("updated", "new costs", BLUE, "o", "-"),
                                           ("rescaled", "new costs and ranges", AQUA, "s", ":")):
                ax.plot(xs, [f * np.mean([float(r[f"{name}_{suffix}"]) for r in rows if r["kind"] == kind and float(r["delta"]) == x])
                             for x in xs], color=c, marker=mk, ls=ls, lw=1.8, ms=5, label=lab)
            if j == 0:
                ax.set_ylabel(yl)
            ax.set_ylim((0, 104) if i == 0 else (0, .045))
        axes[1, j].set_xlabel(xl)
    axes[1, 1].set_xticks([0, 45, 90, 135, 180])
    axes[0, 0].legend(fontsize=8, loc="lower center")
    save(fig, "wind")


for f in (example, runtime, coverage, wind):
    f()

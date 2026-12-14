"""
compare_runs.py — budget / map-data comparison of benchmark result dirs.

Real areas, three runs (same 72 cases, seeds, OD pairs):
  oct_medium = outputs/benchmarks_real            MOPSO 10x50x100, OSM Oct 2026 (git-tracked)
  dec_medium = outputs/benchmarks_real_medium_dec MOPSO 10x50x100, OSM Dec 2026
  dec_full   = outputs/benchmarks_real_full       MOPSO 30x100x200, OSM Dec 2026
  oct->dec medium = map-data effect; dec medium->full = budget effect.
Synthetic (S1/S2/S3 x 3 densities): medium vs full (+ the older full run for reference).

Writes outputs/comparison/{real_three_way.csv,real_checks.csv,synthetic_medium_vs_full.csv,comparison.md}.

    python compare_runs.py
"""
import csv
import statistics as st
from pathlib import Path

OUT = Path("outputs")
REAL = {"oct_medium": "benchmarks_real", "dec_medium": "benchmarks_real_medium_dec",
        "dec_full": "benchmarks_real_full"}
SYN = {"medium": "benchmarks_medium", "full": "benchmarks_full", "full_oct": "benchmarks"}
AREAS = ["thiruvanmiyur", "t_nagar", "guindy", "anna_nagar", "velachery", "sholinganallur"]
DEST = OUT / "comparison"


def rows(path: Path) -> list:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def f(r, k):
    return float(r[k])


def mean(v):
    v = list(v)
    return st.mean(v) if v else float("nan")


def med(v):
    v = list(v)
    return st.median(v) if v else float("nan")


def real_metrics(run: str, area: str | None) -> dict:
    d = OUT / run
    keep = lambda r: r["od"] != "far" and (area is None or r["area"] == area)   # noqa: E731
    met = [r for r in rows(d / "real_metrics.csv") if keep(r)]
    runs = [r for r in rows(d / "real_mopso_runs.csv") if keep(r)]
    namoa = [r for r in met if r["method"] == "namoa"]
    pooled = [r for r in met if r["method"] == "mopso_pooled"]
    t2 = [r for r in rows(d / "real_tier2_evidence.csv") if keep(r)]
    t2w = [r for r in rows(d / "real_tier2_vs_weighted.csv") if keep(r)]
    rob = [r for r in rows(d / "real_robustness.csv") if area is None or r["area"] == area]
    mono = [r for r in rows(d / "real_monotonicity.csv") if area is None or r.get("case", "").startswith(area + "_")]
    return {
        "cases": len(namoa),
        "namoa_front_size_median": med(f(r, "front_size") for r in namoa),
        "namoa_front_size_mean": mean(f(r, "front_size") for r in namoa),
        "namoa_runtime_s_median": med(f(r, "runtime_s") for r in namoa),
        "mopso_runs": len(runs),
        "mopso_run_hv_ratio_mean": mean(f(r, "hv_ratio") for r in runs),
        "mopso_run_igd_plus_mean": mean(f(r, "igd_plus") for r in runs),
        "mopso_run_epsilon_add_mean": mean(f(r, "epsilon_add") for r in runs),
        "mopso_run_reference_share_mean": mean(f(r, "reference_share") for r in runs),
        "mopso_run_front_size_mean": mean(f(r, "front_size") for r in runs),
        "mopso_run_runtime_s_median": med(f(r, "runtime_s") for r in runs),
        "mopso_pooled_hv_ratio_mean": mean(f(r, "hv_ratio") for r in pooled),
        "mopso_pooled_igd_plus_mean": mean(f(r, "igd_plus") for r in pooled),
        "mopso_pooled_epsilon_add_mean": mean(f(r, "epsilon_add") for r in pooled),
        "mopso_pooled_reference_share_mean": mean(f(r, "reference_share") for r in pooled),
        "mopso_pooled_front_size_mean": mean(f(r, "front_size") for r in pooled),
        "tier2_non_extreme_share": mean(r["point_type"] == "non-extreme" for r in t2),
        "tier2_same_as_weighted_share": mean(r["same_path"] == "True" for r in t2w),
        "monotonicity_violations": len(mono),
        "wind_robustness_still_nondominated_mean": mean(f(r, "still_nondominated") for r in rob),
    }


def real_three_way() -> list:
    out = []
    for scope in ["all"] + AREAS:
        vals = {k: real_metrics(d, None if scope == "all" else scope) for k, d in REAL.items() if (OUT / d).exists()}
        for metric in next(iter(vals.values())):
            out.append({"scope": scope, "metric": metric, **{k: v[metric] for k, v in vals.items()}})
    return out


def real_checks(run: str) -> dict:
    """Step-4 checks: case count, truncation, MOPSO rows, NAMOA* reference quality."""
    d = OUT / run
    met, tim = rows(d / "real_metrics.csv"), rows(d / "real_timing.csv")
    namoa = [r for r in met if r["method"] == "namoa"]
    clean = [r for r in namoa if r["truncated"] != "True"]
    bad = [r["case"] for r in clean if abs(f(r, "hv_ratio") - 1) > 1e-9 or f(r, "igd") > 1e-9
           or f(r, "igd_plus") > 1e-9 or f(r, "epsilon_add") > 1e-9]
    return {"run": run, "cases": len(tim), "namoa_truncated": sum(r["truncated"] == "True" for r in tim),
            "mopso_run_rows": len(rows(d / "real_mopso_runs.csv")),
            "namoa_min_hv_ratio": min(f(r, "hv_ratio") for r in clean) if clean else "",
            "namoa_max_igd": max(f(r, "igd") for r in clean) if clean else "",
            "namoa_max_igd_plus": max(f(r, "igd_plus") for r in clean) if clean else "",
            "namoa_max_epsilon_add": max(f(r, "epsilon_add") for r in clean) if clean else "",
            "namoa_cases_not_ideal": len(bad), "not_ideal_cases": ";".join(bad)}


def synthetic() -> list:
    out = []
    data = {}
    for k, d in SYN.items():
        if (OUT / d / "benchmark_metrics.csv").exists():
            data[k] = ({r["scenario"]: r for r in rows(OUT / d / "benchmark_metrics.csv") if r["method"] == "namoa"},
                       {r["scenario"]: r for r in rows(OUT / d / "benchmark_metrics.csv") if r["method"] == "mopso_pooled"},
                       {r["scenario"]: r for r in rows(OUT / d / "mopso_run_summary.csv")})
    pick = {"namoa_front_size": lambda n, p, m: f(n, "front_size"),
            "namoa_runtime_s": lambda n, p, m: f(n, "runtime_s"),
            "mopso_run_hv_ratio_mean": lambda n, p, m: f(m, "hv_ratio_mean"),
            "mopso_run_igd_plus_mean": lambda n, p, m: f(m, "igd_plus_mean"),
            "mopso_run_epsilon_add_mean": lambda n, p, m: f(m, "epsilon_add_mean"),
            "mopso_run_reference_share_mean": lambda n, p, m: f(m, "reference_share_mean"),
            "mopso_run_front_size_mean": lambda n, p, m: f(m, "front_size_mean"),
            "mopso_run_runtime_s_mean": lambda n, p, m: f(m, "runtime_s_mean"),
            "mopso_pooled_hv_ratio": lambda n, p, m: f(p, "hv_ratio"),
            "mopso_pooled_reference_share": lambda n, p, m: f(p, "reference_share")}
    first = next(iter(data.values()))
    for scen in list(first[0]) + ["mean"]:
        for metric, fn in pick.items():
            if scen == "mean":
                vals = {k: mean(fn(d[0][s], d[1][s], d[2][s]) for s in d[0]) for k, d in data.items()}
            else:
                vals = {k: fn(d[0][scen], d[1][scen], d[2][scen]) for k, d in data.items()}
            out.append({"scenario": scen, "metric": metric, **vals})
    return out


def write_csv(path: Path, data: list) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)


def g(v):
    return f"{v:.4g}" if isinstance(v, float) else str(v)


def md_table(data: list, key: str, keep: list, cols: list) -> list:
    lines = [f"| {key} | metric | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 2)]
    for r in data:
        if r["metric"] in keep:
            lines.append(f"| {r[key]} | {r['metric']} | " + " | ".join(g(r.get(c, "")) for c in cols) + " |")
    return lines


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    three = real_three_way()
    write_csv(DEST / "real_three_way.csv", three)
    checks = [real_checks(d) for d in REAL.values() if (OUT / d / "real_metrics.csv").exists()]
    write_csv(DEST / "real_checks.csv", checks)
    syn = synthetic()
    write_csv(DEST / "synthetic_medium_vs_full.csv", syn)

    cols = [c for c in REAL if (OUT / REAL[c]).exists()]
    overall = [r for r in three if r["scope"] == "all"]
    headline = ["namoa_front_size_median", "mopso_run_hv_ratio_mean", "mopso_run_igd_plus_mean",
                "mopso_run_epsilon_add_mean", "mopso_run_reference_share_mean", "mopso_run_front_size_mean",
                "mopso_pooled_hv_ratio_mean", "mopso_pooled_igd_plus_mean", "mopso_pooled_reference_share_mean",
                "mopso_run_runtime_s_median", "namoa_runtime_s_median", "tier2_non_extreme_share",
                "tier2_same_as_weighted_share", "monotonicity_violations", "wind_robustness_still_nondominated_mean"]
    per_area = ["namoa_front_size_median", "mopso_run_hv_ratio_mean", "mopso_pooled_hv_ratio_mean",
                "mopso_run_reference_share_mean", "mopso_pooled_reference_share_mean"]
    md = ["# Medium vs full budget, Oct vs Dec map data", "",
          "Real areas: oct_medium = `benchmarks_real` (MOPSO 10x50x100, OSM Oct 2026); dec_medium = "
          "`benchmarks_real_medium_dec` (10x50x100, OSM Dec 2026); dec_full = `benchmarks_real_full` "
          "(30x100x200, OSM Dec 2026). Same 72 cases, seeds, OD pairs, winds. Roads and DEM: Oct caches in all three.", "",
          "- oct_medium -> dec_medium: map-data effect only (budget fixed).",
          "- dec_medium -> dec_full: budget effect only (map data fixed).",
          "- oct_medium -> dec_full mixes both. Case front sizes can shift with map data (anna_nagar restricted 31 -> 36), "
          "so per-area numbers move even at fixed budget.",
          "- Main-case metrics = 54 cases (6 areas x 3 OD x 3 winds, 6 km box); scaling cases (far pair) excluded; "
          "runtime medians = main cases / their MOPSO runs.", "",
          "## Real areas, overall", ""]
    md += md_table(overall, "scope", headline, cols)
    md += ["", "## Real areas, per area", ""]
    md += md_table([r for r in three if r["scope"] != "all"], "scope", per_area, cols)
    md += ["", "## Checks (NAMOA* reference quality)", "",
           "| run | cases | NAMOA* truncated | MOPSO run rows | NAMOA* min HV ratio | max IGD | max IGD+ | max I_eps+ | cases not ideal |",
           "|---|---|---|---|---|---|---|---|---|"]
    md += [f"| {c['run']} | {c['cases']} | {c['namoa_truncated']} | {c['mopso_run_rows']} | {g(c['namoa_min_hv_ratio'])} | "
           f"{g(c['namoa_max_igd'])} | {g(c['namoa_max_igd_plus'])} | {g(c['namoa_max_epsilon_add'])} | "
           f"{c['namoa_cases_not_ideal']} |" for c in checks]
    scols = [c for c in SYN if (OUT / SYN[c] / "benchmark_metrics.csv").exists()]
    md += ["", "## Synthetic (S1/S2/S3 x 3 densities), mean over 9 scenarios", "",
           "medium = `benchmarks_medium` (10x50x100); full = `benchmarks_full` (30x100x200); "
           "full_oct = older `benchmarks` (same settings as full, Oct 2026 run, kept for reference).", ""]
    md += md_table([r for r in syn if r["scenario"] == "mean"], "scenario", [r["metric"] for r in syn[:10]], scols)
    (DEST / "comparison.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

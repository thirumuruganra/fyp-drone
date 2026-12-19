"""
tune_mopso.py — tune the MOPSO-style baseline so NAMOA* is compared against its best setting.

Every setting gets the same budget (swarm x iterations = 20,000 candidate routes).
Settings are chosen on instances that are NOT in the benchmark (other wind, other
origin-destination pairs), then confirmed on benchmark cases.

    python tune_mopso.py            # offline from caches -> outputs/mopso_tuning/
"""
from __future__ import annotations

import csv
import json
import os
import statistics as st
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from env_data import WeatherSnapshot
from module1_graph_builder import apply_weather
from module2_tier1_moastar import TierOneEngine
from module3_baselines import mopso_baseline
from module5_evaluation import evaluate_runs
from run_real_benchmarks import (area_environment, build_area_graph, land_nodes, pick_od_pairs,
                                 select_areas, wind_snapshot)

OUT = Path("outputs/mopso_tuning")
CASES = Path("outputs/benchmarks_real_full/cases")
TUNE_WIND = (20.0, 135.0)        # km/h, FROM degrees: not one of BENCHMARK_WIND_CASES
TUNE_OD_SEED = 7
BASE = dict(swarm_size=100, iterations=200, archive_size=100, guide_prob=0.70, accept_prob=0.35)
# archive 500 is above the largest exact front (328), so the archive no longer caps coverage
ONE_AT_A_TIME = {
    "guide_prob": [0.5, 0.9, 1.0],
    "accept_prob": [0.1, 0.8],
    "split": [(50, 400), (200, 100)],
}


def score(job: tuple) -> dict:
    name, params, key, G, s, t, exact, seed = job
    r = mopso_baseline(G, s, t, seed=seed, **params)
    row = evaluate_runs({"namoa": exact, "mopso": r.routes}, {"mopso": [r.routes]},
                        {"mopso": [r.runtime_s]})[0]
    return {"setting": name, "case": key, "seed": seed, "exact_size": len(exact),
            "hv_ratio": row["hv_ratio"], "share": row["reference_share"], "runtime_s": r.runtime_s}


def run(pool, settings: dict, instances: list, seeds, filename: str) -> dict:
    jobs = [(n, p, key, G, s, t, exact, seed) for n, p in settings.items()
            for key, G, s, t, exact in instances for seed in seeds]
    rows = []
    for i, row in enumerate(pool.map(score, jobs), 1):
        rows.append(row)
        if i % 20 == 0 or i == len(jobs):
            print(f"[Tune] {filename}: {i}/{len(jobs)} runs", flush=True)
    with (OUT / filename).open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    means = {}
    for n in settings:
        sel = [r for r in rows if r["setting"] == n]
        means[n] = {k: st.mean(r[k] for r in sel) for k in ("share", "hv_ratio", "runtime_s")}
        print(f"@ {n:18s} exact routes found {100*means[n]['share']:5.1f}%  HV {100*means[n]['hv_ratio']:.3f}%"
              f"  {means[n]['runtime_s']:.0f} s/run", flush=True)
    return means


def tuning_instances() -> list:
    out = []
    for area in select_areas(None):
        env = area_environment(area, offline=True, use_fixtures=False)
        G = build_area_graph(area, 6000.0, 200.0, env, True)
        apply_weather(G, WeatherSnapshot.calm(*area["center"]).with_wind(*TUNE_WIND))
        pairs = pick_od_pairs(G, {"tune": (3000.0, None)}, TUNE_OD_SEED,
                              allowed=land_nodes(G, env[1].get("water_zones")))
        s, t, _ = pairs["tune"]
        out.append((f"tune_{area['id']}", G, s, t, TierOneEngine(G, s, t).run()))
    return out


def benchmark_instances() -> list:
    out = []
    for area in select_areas(None):
        env = area_environment(area, offline=True, use_fixtures=False)
        base = build_area_graph(area, 6000.0, 200.0, env, True)
        for wind in ("calm", "ne_monsoon"):
            c = json.loads((CASES / f"{area['id']}_6000m_{wind}_long.json").read_text())
            G = base.copy()
            apply_weather(G, wind_snapshot(area, wind))
            out.append((c["key"], G, c["source"], c["target"], TierOneEngine(G, c["source"], c["target"]).run()))
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    workers = min(15, max(1, (os.cpu_count() or 2) - 1))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        train = tuning_instances()
        print("@ tuning instances, exact front sizes:", [len(x[4]) for x in train], flush=True)
        big = {**BASE, "archive_size": 500}
        settings = {"base": BASE, "archive500": big}
        for key, values in ONE_AT_A_TIME.items():
            for v in values:
                change = dict(zip(("swarm_size", "iterations"), v)) if key == "split" else {key: v}
                settings[f"{key}={v}"] = {**big, **change}
        means = run(pool, settings, train, range(3), "screen.csv")

        best = dict(big)                                  # best value per parameter, combined
        for key in ONE_AT_A_TIME:
            names = ["archive500"] + [n for n in settings if n.startswith(key + "=")]
            top = max(names, key=lambda n: means[n]["share"])
            best.update({k: v for k, v in settings[top].items() if v != big[k]})
        finalists = {"archive500": big, "combined": best}
        finalists.update({n: settings[n] for n in [max(means, key=lambda n: means[n]["share"])]})
        means = run(pool, finalists, train, range(3), "finalists.csv")
        winner = max(finalists, key=lambda n: means[n]["share"])
        tuned = finalists[winner]
        (OUT / "tuned.json").write_text(json.dumps(tuned, indent=2))
        print("@ tuned setting:", winner, tuned, flush=True)

        print("@ confirm on 12 benchmark cases (5 seeds)", flush=True)
        run(pool, {"base": BASE, "tuned": tuned}, benchmark_instances(), range(42, 47), "confirm.csv")


if __name__ == "__main__":
    main()

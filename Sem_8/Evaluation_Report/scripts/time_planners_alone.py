"""
Time all six planners on every benchmark case, one process, nothing else running.

The benchmark runs 23 MOPSO processes at once, which slows each one down, so its logged
MOPSO times are not comparable with the exact planners. Here: exact planners = median of 5
runs, MOPSOs = one run with the settings and seed of benchmark run 0.

Pin it to the fast cores of a hybrid CPU (mask FFFF = logical 0-15 on the i7-14650HX); on
its own Windows moves it to the slow ones midway, which nearly doubles the times:

    cmd /c start "" /b /wait /high /affinity FFFF python time_planners_alone.py <Implementation folder that has cache/> [--resume]
    -> Evaluation_Report/data/planner_times.csv
"""
import csv
import json
import os
import statistics as st
import sys
from pathlib import Path

IMPL = Path(sys.argv[1]).resolve()
OUT = Path(__file__).resolve().parents[1] / "data/planner_times.csv"
os.chdir(IMPL)                                    # cache/ is relative to the cwd
sys.path.insert(0, str(IMPL))
import config as cfg  # noqa: E402
from module3_baselines import emoa_star, ltmoa_star, mopso_baseline, pymoo_mopso, tmda  # noqa: E402
from run_benchmarks import SCENARIOS, build_scenario, run_namoa  # noqa: E402
from run_real_benchmarks import (SCALING_WIND, area_environment, build_area_graph, case_key,  # noqa: E402
                                 farthest_pair, land_nodes, pick_od_pairs, weather_graphs)

SETTINGS = json.loads((IMPL / "outputs/benchmarks_real_full_v3/real_benchmark.json").read_text())["settings"]
KW = {k: SETTINGS[k] for k in ("seed", "swarm_size", "iterations", "archive_size")}
CAP = SETTINGS["max_explored"]
EXACT = {"namoa": lambda G, s, t: run_namoa(G, s, t, CAP)[1],
         "emoa": lambda G, s, t: emoa_star(G, s, t, CAP).runtime_s,
         "ltmoa": lambda G, s, t: ltmoa_star(G, s, t, CAP).runtime_s,
         "tmda": lambda G, s, t: tmda(G, s, t, CAP).runtime_s}


def saved_run0():
    """(case, method) -> front size of run 0 in the saved benchmark: proves it is the same run."""
    out = {}
    for path, key in (("benchmarks_real_full_v3/real_mopso_runs.csv", "case"),
                      ("benchmarks_full_v3/mopso_runs.csv", "scenario")):
        with open(IMPL / "outputs" / path, newline="") as fh:
            out.update({(r[key], r["method"]): int(r["front_size"]) for r in csv.DictReader(fh) if r["run"] == "0"})
    return out


def jobs():
    for sc in SCENARIOS:
        yield (sc["name"], *build_scenario(sc["nodes"], sc["seed"], sc["density"]))
    for area in cfg.BENCHMARK_AREAS:
        env = area_environment(area, offline=True, use_fixtures=False)
        water = env[1].get("water_zones")
        base = build_area_graph(area, 6000.0, SETTINGS["spacing_m"], env, True)
        graphs = weather_graphs(base, area, cfg.BENCHMARK_WIND_CASES)
        pairs = pick_od_pairs(base, cfg.BENCHMARK_OD_BANDS_M, seed=SETTINGS["seed"], allowed=land_nodes(base, water))
        for od, (s, t, _) in pairs.items():
            for wind, G in graphs.items():
                yield case_key(area["id"], 6000, wind, od), G, s, t
        for box in (2000.0, 4000.0, 6000.0):
            G = base if box == 6000.0 else build_area_graph(area, box, SETTINGS["spacing_m"], env, True)
            G = weather_graphs(G, area, [SCALING_WIND])[SCALING_WIND]
            s, t, _ = farthest_pair(G, land_nodes(G, water))
            yield case_key(area["id"], box, SCALING_WIND, "far"), G, s, t


saved = saved_run0()
done = set()
if "--resume" in sys.argv and OUT.exists():
    with open(OUT, newline="") as fh:
        done = {r["case"] for r in csv.DictReader(fh)}
with open(OUT, "a" if done else "w", newline="") as fh:
    w = csv.writer(fh)
    if not done:
        w.writerow(["case", *(f"{m}_s" for m in EXACT), "tuned_mopso_s", "pymoo_mopso_s"])
    for case, G, s, t in jobs():
        if case in done:
            continue
        exact = [round(st.median(f(G, s, t) for _ in range(5)), 6) for f in EXACT.values()]
        a = mopso_baseline(G, s, t, guide_prob=SETTINGS["guide_prob"], **KW)
        b = pymoo_mopso(G, s, t, **KW)
        for r in (a, b):
            got = len(r.routes)
            if got != saved[case, r.method]:
                print(f"WARNING {case} {r.method}: {got} routes, saved run 0 had {saved[case, r.method]}", flush=True)
        w.writerow([case, *exact, round(a.runtime_s, 3), round(b.runtime_s, 3)])
        fh.flush()
        print(case, *exact, round(a.runtime_s, 2), round(b.runtime_s, 2), flush=True)

"""
run_weight_sensitivity.py — Plan A: do Tier 2 picks survive ±50 % on one risk weight?
=======================================================================================
For each of the 11 config.RISK_WEIGHTS, scale it by 0.5 and 1.5 (the others stay; the
weights are not renormalised anywhere, ρ = clip(Σ w_k ρ_k)) and count how many Tier 2
picks change vs the baseline weights, over the saved real-area cases.

Method (no new Tier 1 search): the saved NAMOA* front of each case stores node paths.
Rebuild the case graph offline from the caches, re-cost each saved route under the
perturbed weights (apply_weather on the same wind), drop routes the new risk makes
dominated inside the saved front, run the unchanged Tier 2 selector, compare the pick
path with the baseline pick.  Picks = the 4 payload presets (headline) and all 225 tags.

shortcut: routes that were not on the saved baseline front are not reconsidered, so
this measures pick stability over the saved front, not a full re-search.  --research
re-runs NAMOA* on every perturbed graph and compares those picks too (slower).

HOW TO RUN (from Implementation/):
    python run_weight_sensitivity.py                  # saved fronts, ~5 min
    python run_weight_sensitivity.py --research       # + full NAMOA* re-search
    python run_weight_sensitivity.py --areas guindy   # one area
OUTPUT (outputs/weight_sensitivity/): sensitivity_cases.csv, sensitivity_by_weight.csv,
    sensitivity_by_preset.csv, summary.md
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from itertools import product
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config as cfg
from module1_graph_builder import apply_weather
from module2_tier1_moastar import TierOneEngine
from module4_tier2_payload import PAYLOAD_PRESETS, TierTwoSelector
from module5_evaluation import nondominated_routes, write_csv
from run_real_benchmarks import area_environment, build_area_graph, select_areas, wind_snapshot

SCALES = (0.5, 1.5)
PRESETS = list(PAYLOAD_PRESETS)
# presets first (headline), then the 225-tag grid
ALL_TAGS = ([(t["F"], t["W"], t["U"], t["P"]) for t in PAYLOAD_PRESETS.values()]
            + list(product(range(1, 6), range(1, 4), range(1, 4), range(1, 6))))
COST_TOL = 1e-3          # rebuilt graph vs saved front cost; larger = caches changed


def picks(front: list, tags=ALL_TAGS) -> list[tuple]:
    """Tier 2 pick (node path) per tag tuple, after dropping dominated routes."""
    selector = TierTwoSelector(nondominated_routes(front))
    return [tuple(selector.select(*t)[0][1]) for t in tags]


def recost(G, front: list) -> list:
    """Saved routes re-summed on G (edge cost = [distance, energy, risk exposure])."""
    return [([sum(G[u][v]["cost"][i] for u, v in zip(p[:-1], p[1:])) for i in range(3)], p)
            for _, p in front]


def changed(new: list, base: list) -> dict:
    flags = [a != b for a, b in zip(new, base)]
    return {"presets": flags[:len(PRESETS)], "grid": sum(flags[len(PRESETS):])}


def run_area(job: tuple) -> list[dict]:
    area_id, cases_dir, research = job
    area = select_areas([area_id])[0]
    cases = [c for c in (json.loads(p.read_text()) for p in sorted(Path(cases_dir).glob("*.json")))
             if c["labels"]["area"] == area_id and c["namoa_front"]]
    env = area_environment(area, offline=True, use_fixtures=False)
    base_weights = dict(cfg.RISK_WEIGHTS)
    rows = []
    try:
        for box_m in sorted({c["labels"]["box_m"] for c in cases}):
            base = build_area_graph(area, float(box_m), cases[0]["settings"]["spacing_m"], env, True)
            for wind in sorted({c["labels"]["wind"] for c in cases if c["labels"]["box_m"] == box_m}):
                group = [c for c in cases if c["labels"]["box_m"] == box_m and c["labels"]["wind"] == wind]
                rows += _run_group(area, base.copy(), wind, group, base_weights, research)
                print(f"[Sens] {area_id} {box_m} m {wind}: {len(group)} case(s) done", flush=True)
    finally:
        cfg.RISK_WEIGHTS.update(base_weights)
    return rows


def _run_group(area, G, wind, group, base_weights, research) -> list[dict]:
    snap = wind_snapshot(area, wind)
    apply_weather(G, snap)
    state = {}
    for c in group:
        saved = [(g, p) for g, p in c["namoa_front"]]
        front0 = recost(G, saved)
        err = max(abs(a - b) for (g0, _), (g1, _) in zip(front0, saved) for a, b in zip(g0, g1))
        base = picks(front0)
        if err > COST_TOL or [list(p) for p in base[:len(PRESETS)]] != [c["picks"][n] for n in PRESETS]:
            raise RuntimeError(f"{c['key']}: rebuilt graph does not reproduce the saved front/picks "
                               f"(cost err {err:.2e}) — caches changed since the benchmark?")
        state[c["key"]] = (saved, front0, base)
    rows = []
    for k, scale in product(base_weights, SCALES):
        cfg.RISK_WEIGHTS[k] = base_weights[k] * scale
        apply_weather(G, snap)
        cfg.RISK_WEIGHTS[k] = base_weights[k]
        for c in group:
            saved, front0, base = state[c["key"]]
            front = recost(G, saved)
            ch = changed(picks(front), base)
            lab = c["labels"]
            row = {"case": c["key"], "area": lab["area"], "wind": wind, "od": lab["od"],
                   "box_m": lab["box_m"], "weight": k, "scale": scale,
                   # risk of at least one saved route moved (a calm run leaves wind/gust no-ops)
                   "effective": int(max(abs(a[0][2] - b[0][2]) for a, b in zip(front, front0)) > 1e-9),
                   "front_size": len(saved), "kept_nondominated": len(nondominated_routes(front)),
                   "grid_changed": ch["grid"]}
            row.update({f"chg_{n}": int(f) for n, f in zip(PRESETS, ch["presets"])})
            if research:
                engine = TierOneEngine(G, c["source"], c["target"],
                                       max_explored=c["settings"]["max_explored"])
                rch = changed(picks(engine.run()), base)
                row.update({f"re_chg_{n}": int(f) for n, f in zip(PRESETS, rch["presets"])},
                           re_grid_changed=rch["grid"], re_truncated=int(bool(engine.truncated)))
            rows.append(row)
    return rows


def _pct(unchanged: int, n: int) -> float:
    return round(100.0 * unchanged / n, 1) if n else float("nan")


def summarize(rows: list[dict], prefix: str = "") -> list[dict]:
    """Per (weight, scale): share of (case, preset) picks and of (case, tag) picks unchanged."""
    out = []
    n_grid = len(ALL_TAGS) - len(PRESETS)
    ch = lambda rs: sum(r[f"{prefix}chg_{n}"] for r in rs for n in PRESETS)
    for k in dict.fromkeys(r["weight"] for r in rows):
        for s in SCALES:
            sub = [r for r in rows if r["weight"] == k and r["scale"] == s]
            eff = [r for r in sub if r["effective"]]
            out.append({"method": "re_search" if prefix else "saved_front", "weight": k, "scale": s,
                        "cases": len(sub), "cases_effective": len(eff),
                        "preset_picks": len(sub) * len(PRESETS), "preset_changed": ch(sub),
                        "preset_picks_effective": len(eff) * len(PRESETS), "preset_changed_effective": ch(eff),
                        "unchanged_pct": _pct(len(sub) * len(PRESETS) - ch(sub), len(sub) * len(PRESETS)),
                        "unchanged_pct_effective": _pct(len(eff) * len(PRESETS) - ch(eff), len(eff) * len(PRESETS)),
                        "grid_unchanged_pct": _pct(len(sub) * n_grid - sum(r[f"{prefix}grid_changed"] for r in sub),
                                                   len(sub) * n_grid)})
    return out


def by_preset(rows: list[dict], prefix: str = "") -> list[dict]:
    return [{"preset": n, "combinations": len(rows), "changed": sum(r[f"{prefix}chg_{n}"] for r in rows),
             "unchanged_pct": _pct(len(rows) - sum(r[f"{prefix}chg_{n}"] for r in rows), len(rows))}
            for n in PRESETS]


def _total(table: list[dict]) -> tuple[float, float]:
    n, ch = sum(t["preset_picks"] for t in table), sum(t["preset_changed"] for t in table)
    ne, che = (sum(t["preset_picks_effective"] for t in table),
               sum(t["preset_changed_effective"] for t in table))
    return _pct(n - ch, n), _pct(ne - che, ne)


def write_summary(path: Path, rows: list[dict], research: bool) -> None:
    n_cases = len({r["case"] for r in rows})
    n_combo = len(rows) * len(PRESETS)
    lines = ["# Risk-weight sensitivity (Plan A)", ""]
    for name, prefix in (("Saved fronts re-costed", ""),) + ((("Full NAMOA* re-search", "re_"),) if research else ()):
        table = summarize(rows, prefix)
        all_pct, eff_pct = _total(table)
        lines += [f"## {name}", "",
                  f"**Picks unchanged in {all_pct} % of (case, preset, perturbation) combinations** "
                  f"({n_cases} cases x {len(PRESETS)} presets x {len(rows) // n_cases} perturbations "
                  f"= {n_combo}). Counting only perturbations that moved some saved route's risk "
                  f"(e.g. wind weight under calm wind does nothing): {eff_pct} %.", "",
                  "| weight | scale | cases with effect | preset picks unchanged % | (effective only) % | 225-tag picks unchanged % |",
                  "|---|---|---|---|---|---|"]
        lines += [f"| {t['weight']} | {t['scale']} | {t['cases_effective']}/{t['cases']} | {t['unchanged_pct']} "
                  f"| {t['unchanged_pct_effective']} | {t['grid_unchanged_pct']} |".replace("nan", "n/a") for t in table]
        lines += ["", "| preset | picks changed | unchanged % |", "|---|---|---|"]
        lines += [f"| {t['preset']} | {t['changed']}/{t['combinations']} | {t['unchanged_pct']} |"
                  for t in by_preset(rows, prefix)] + [""]
    dead = [k for k in dict.fromkeys(r["weight"] for r in rows)
            if not any(r["effective"] for r in rows if r["weight"] == k)]
    lines += ["## Limits", "",
              f"- Weights that change no saved route's risk in any of these cases, so they cannot change a pick here: "
              f"{', '.join(dead) or 'none'} (component is 0 on every route: synthetic-only, calm/clear benchmark weather).",
              "- Weights are scaled one at a time and not renormalised (`ρ = clip(Σ w_k ρ_k)` in module 1).",
              "- Saved-front method: routes not on the saved baseline front are not reconsidered. "
              "It measures pick stability over the saved front, not a full re-search."
              + (" The re-search table above removes this limit." if research else
                 " Run with `--research` for a full NAMOA* re-search."),
              "- Baseline rebuilt from the caches reproduces every saved front cost (< 1e-3) and every saved preset pick, "
              "else the script stops.",
              "- Weights stay guesses until the AHP matrix (`ahp.py`) is filled in; this shows how much that matters, "
              "not that the weights are right."]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Tier 2 pick stability under ±50 % risk weights")
    p.add_argument("--cases-dir", default="outputs/benchmarks_real_full/cases")
    p.add_argument("--output-dir", default="outputs/weight_sensitivity")
    p.add_argument("--areas", nargs="+", help="area ids (default all)")
    p.add_argument("--research", action="store_true", help="also re-run NAMOA* on each perturbed graph")
    p.add_argument("--workers", type=int, default=6, help="areas in parallel")
    args = p.parse_args(argv)
    jobs = [(a["id"], args.cases_dir, args.research) for a in select_areas(args.areas)]
    with Pool(min(args.workers, len(jobs))) as pool:
        rows = [r for rs in pool.map(run_area, jobs) for r in rs]
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "sensitivity_cases.csv", rows)
    write_csv(out / "sensitivity_by_weight.csv",
              summarize(rows) + (summarize(rows, "re_") if args.research else []))
    write_csv(out / "sensitivity_by_preset.csv", by_preset(rows))
    write_summary(out / "summary.md", rows, args.research)
    print((out / "summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()

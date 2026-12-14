# Plan B: run full-budget MOPSO on the real areas

**Status: DONE 2026-12-14** (steps 1–4; step 5, editing the report .tex, not done).

- Scope grew: Dec 2026 OSM (PBF) instead of Oct; both budgets for every method; synthetic too. Old `outputs/benchmarks/` and `outputs/benchmarks_real/` untouched; Oct gpkg kept in `Implementation/cache/osm_2026-10/`.
- New runs: `outputs/benchmarks_real_medium_dec` (72 cases, 720 MOPSO runs), `outputs/benchmarks_real_full` (72 cases, 2160 MOPSO runs), `outputs/benchmarks_medium`, `outputs/benchmarks_full`.
- Comparison: `python compare_runs.py` → `outputs/comparison/comparison.md` (+ CSVs).
- Figures: `Sem_8/Evaluation_Report/full_budget/` and `medium_budget/` via `make_figures.py --syn --real --out`.
- Full real run took about 14 h wall time on 23 workers (MOPSO median 516 s per run vs 83 s medium). Stopped once at 56/72 and resumed from the per-case cache.
- Result: full budget raises MOPSO pooled reference share 72.4 → 82.5 % and per-run HV ratio 0.9949 → 0.9977, but still misses some NAMOA* routes. NAMOA* exact in all 72 cases.
- Left: switch the report text to the new numbers (or add a medium-vs-full section) and drop the budget limitation.

## Facts

- Current medium run (10 runs × 50 particles × 100 rounds): 720 MOPSO runs, 18.6 CPU-hours total, median 77.5 s per run (`Implementation/outputs/benchmarks_real/real_mopso_runs.csv`).
- Full budget (`--report-scale`, 30 × 100 × 200) is 3× more runs and 4× more work per run, so about 12× total: roughly 220 CPU-hours.
- The machine has 24 cores. `run_real_benchmarks.py` already has `--workers` (default 23), so expect roughly 10–12 h wall time if it scales well (not verified).
- The evaluation report (`Sem_8/Evaluation_Report/`) lists the smaller real-area budget as a limitation.

## Steps

1. Back up the current results so the medium budget can be compared against the full one (from the repo root):

   ```powershell
   Copy-Item -Recurse Implementation\outputs\benchmarks_real Implementation\outputs\benchmarks_real_medium
   ```

2. Time one area first:

   ```powershell
   cd Implementation; $env:PYTHONUTF8=1; python run_real_benchmarks.py --report-scale --areas guindy
   ```

   Check that cases actually re-run. A change in settings should invalidate the per-case cache. If cases are skipped, add `--force`.

3. Run the remaining 5 areas overnight, one or two per night using `--areas`. The run resumes per case if stopped.
   - Keep the laptop plugged in and awake, with nothing else running. Sleep spoiled an earlier timing run.

4. Rerun `Sem_8/Evaluation_Report/scripts/make_figures.py` and check that `tables/numbers.tex` changed.

5. Drop the MOPSO-budget point from the report's Limitations. Add a "MOPSO budget vs routes found" comparison (medium vs full), which is a useful result in itself.

## Order

Compute-only, runs unattended. Can start any night.

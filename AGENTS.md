# AGENTS.md

Agent guidance, this repo. `CLAUDE.md` = only `@AGENTS.md` import. All guidance edits go here, never in `CLAUDE.md`.

## Communication Style — Caveman Mode

Terse like caveman. Technical substance exact. Only fluff die.
Drop: articles, filler (just/really/basically), pleasantries, hedging.
Fragments OK. Short synonyms. Code unchanged.
Pattern: [thing] [action] [reason]. [next step].
ACTIVE EVERY RESPONSE. No revert after many turns. No filler drift.
Code/commits/PRs: normal. Off: "stop caveman" / "normal mode".

**Project context file (`FYP_B28_Project_Context.md`):** agent-facing, not human reference. Whenever updating it, write in caveman style too (terse, fragments, no filler). Keep formulas, code blocks, IDs, DOIs, verbatim panel quotes exact. Update status + open defects when code state changes.

## Git Workflow

Semantic commits, all commits.

No Claude co-author. Never add `Co-Authored-By: Claude ...` trailer or "Generated with Claude Code" line — commits, pushes, PRs, any git/GitHub action. Overrides any default attribution.

## Project Overview

FYP (B28) repo. **"Payload-Aware Two-Tier UAV Route Planning for Last-Mile Delivery"** — Thirumurugan RA, Shrika SP Thota, Meghna Manimaran (Guide: Sujaudeen N), SSN College of Engineering, Dept. of CSE.

Academic deliverables (LaTeX reports, PPTs) + Python planner under `Implementation/` + Gazebo/SITL sim under `Simulation/`. No build system beyond LaTeX compile. Python tests use `unittest`.

**Core idea:** split Pareto-front build (Tier 1) from mission route pick (Tier 2). Planner run once per delivery region, reused. Payload metadata picks point on front per mission — no manual weight re-tune between deliveries. Read `FYP_B28_Project_Context.md` first — problem statement, lit gap, panel feedback history, tech decisions log, current status + open defects. Canonical source for *why*, not just what. Read before touching algorithm concepts.

## Repository Layout

- `Sem_7/` — all sem 7 docs. Frozen/historical. Sub-dirs below.
  - `Abstract/` — submitted abstract (`BID_28.docx`). Frozen.
  - `Review_0/` — Review 0 artifacts. Frozen/historical. `Initial Screening PPT/` git-ignored.
  - `Review_1/` — Review 1 deliverables: `Report/` (`BID_REPORT_28.tex`, `references.bib`, `ssnreview.cls`), `PPT/` (`BID_PPT_28.tex`), `diagrams/` (`*.puml` + `.png`).
  - `Review_2/` — Review 2: `Report/BID_REPORT_28.tex` done (`ssnreview.cls` = Review 1 copy, `references.bib`, `figures/` = result plots copied from `Implementation/outputs/` + wind sweep), `diagrams/` (`*.puml` + `.png`, PlantUML; `methodology.pptx` + `.png` = updated Review 1 methodology diagram, Fig 4.1), `PPT/BID_PPT_28.tex` + `.pdf` done (Beamer deck, `PPT/figures/`).
  - `Phase_1/` — guidelines PDFs (report, video), `Submission/Batch_28/` (OneDrive bundle: `Poster/ Report/ SourceCode/ Video/ Readme.txt`, names `Batch_28_*`; poster+video live only there, `.mp4` via Git LFS), `Report/` (Phase 1 report on UCS2717 template: `ug-project-report.tex` + `chapter1..6.tex`, `appendix.tex`, `acronyms.tex`, `bmacros.tex` = exactly 10 `.tex` files (submission rule), figs `images/` JPG only (submission rule); own content, draft done). Old own draft `Phase 1 Report/` removed from tree; in git history.
  - `Reference_Papers/` — cited papers and baseline references.
- `Sem_8/` — all sem 8 docs, active. `Evaluation_Report/` = Dec 2026 evaluation + benchmarking report (plain-language, for panel): `evaluation_report.tex` (+ `_short.tex`), `.pdf`s, `figures/`, `tables/` (`numbers.tex` = macros for every number in text), `scripts/` (`make_figures.py` [default = `benchmarks_full` + `benchmarks_real_full` → report set; `--syn` `--real` `--out` for other runs], `check_s3.py`, `make_s3_json.py`), `data/s3_recheck.json`. Numbers come from `Implementation/outputs/`; rerun scripts after benchmark change. LaTeX build junk (`aux fls log out toc fdb_latexmk`) git-ignored.
  - `Sem_8/Review_1/` — Phase 2 Review I: `Phase2-FirstReview-LaTeXTemplate.zip` (dept template), `Report/BID_REPORT_28.tex` (template `ssnreview.cls`, `\flowchapter` ungrouped, inline `thebibliography`, figs `figures/`), `PPT/BID_PPT_28.tex` (template Beamer theme, figs from `../Report/figures/`), `diagrams/` = TikZ shared by both via `\input`: `arch_phases.tex` (M1–M12, blue P1 / green P2 done / dashed orange P2 planned), `gantt_overall.tex` + `gantt_phase2.tex` (pgfgantt 5.0a: no `compress calendar`, use `time slot unit=month`). Modules: M1–M7 = Phase 1; M8 benchmarking + sensitivity, M9 no-hardware validation (plans E/F/G), M10 NiceGUI UI = P2 done; M11 hardware, M12 field trials = planned. Numbers from eval report + `claude/drone-validation-no-hardware-c3432a` summaries + UI branch screenshots.
- `plans/` — work plans, status line on top of each: `A_battery_gust_risk_calibration.md` (partial: sensitivity done, AHP needs team, battery needs drone, gust 1 SITL sweep), `B_mopso_full_budget_real_areas.md` (done), `C_osm_data_reliability.md` (done), `D_hardware_implementation.md` (parts list, H0–H4 timeline to Review 3).
- `Implementation/` — Python planner (below).
- `Simulation/` — Gazebo (Harmonic) + ArduPilot SITL city sim. Imports `Implementation/` (sys.path), no copies. Region bundle (`prepare_sim_region.py`, OSM bldgs + DEM, `bundle_hash`) → world (`gazebo_world_builder.py`) + clearance-checked lattice (`route_clearance.py`, via builder `edge_filter`) → Tier 1 cached / Tier 2 → `.plan`/`.waypoints` (`run_sim_mission.py`) → pymavlink fly (`sitl_mission_runner.py`) → `evaluate_gazebo_run.py`. Gust sweep: `sitl_wind_sweep.py` (`step` = 2nd pymavlink client tcp:5763 steps `SIM_WIND_*` during runner flight; `analyse` = max xtrack + tilt per step; wind params only work with built-in `--model quad`, not Gazebo JSON). Read `Simulation/README.md` (frame contract, WSL setup). One-command WSL run: `source gazebo/env.sh; python launch_simulation.py` (prepare if missing → world (30 m display mesh, `gui.config` follow cam) → mission → Gazebo + bare SITL binary → fly → evaluate; QGC telemetry `--gcs-host auto` = Windows host on WSL2; SITL overrides `gazebo/sitl_overrides.parm`: RNGFND1_TYPE 0 + PLND_ENABLED 0, else LAND never completes on raised pads). Recording: `--wait-for-start` (runner `--start-file`, Enter releases), default `--view takeoff` (`gazebo/camera_director.py`, system python3 gz bindings: pad TRACK → FOLLOW at 6 m), WSL2 opens Windows QGC (`SIM_QGC_EXE` / `--qgc-exe`, `--no-ground-station`). Default region `thiru_demo` (old `thiru_1500` depot infeasible). Second named region `ssn_college` (`sim_config.SIM_NAMED_REGIONS`, `--region-id ssn_college`): SSN campus, depot SNUC football field → pad CSE Rd, ~760 m; flown WSL 2026-12-18: landed+disarmed, xtrack RMSE 0.36 m, landing offset 0.87 m, 0 violations. Vehicle `iris_with_ardupilot`. Tests: `python -m unittest discover -s Simulation/tests` (49; needs `trimesh`). Generated `regions/ worlds/ missions/ runs/` git-ignored. Gazebo flown in WSL 2026-10-19 (thiru_demo, real data): landed+disarmed, xtrack RMSE 0.22 m, landing offset 0.5 m, 0 violations, RTF 0.69 (old pipeline 0.33). WSL GUI blank → `GZ_IP` + `GZ_RELAY` = 127.0.0.1.
- `.env` (root) — tracked in git, holds `OPENTOPO_API_KEY` + `OVERPASS_EXTRA_ENDPOINTS`. Never print or echo values in replies.
- `.agents/skills/`, `.claude/skills/` — mirrored skill copies. Keep both in sync if editing.

## Implementation (`Implementation/`)

Python planner, flat scripts, no package structure — imported direct by demo and benchmark entry points.

- `config.py` — every tunable (region, heights, wind consts, risk weights, battery/mass, Overpass endpoints). Edit here, not inline. Battery constants + `NO_GO_GUST_KMH` marked PLACEHOLDER.
- `env_data.py` — `fetch_weather()` → `WeatherSnapshot` (Open-Meteo, no key; live → cache → calm). Terrain: `ElevationProvider` chain (`LocalRasterProvider` → `OpenTopographyProvider` [env `OPENTOPO_API_KEY`, optional; `load_dotenv()` pulls it from `<repo>/.env` — called by entry scripts `run_demo_osm`, `run_ablation`, `Simulation/prepare_sim_region`, never at import, so tests stay keyless; real env wins] → `OpenMeteoElevationProvider` [keyless] → `FlatProvider`), `fetch_elevations()`. OSM: `fetch_osm_layers()` (buildings/restricted/water/landuse; order gpkg cache → explicit `.osm.pbf`/`.osm` [arg / env / config `OSM_PBF_PATH`, GDAL OSM driver, clipped to fetch radius, writes cache] → downloaded `cache/pbf/southern-zone-latest.osm.pbf` (`cfg.OSM_PBF_DEFAULT` → `DEFAULT_PBF`; auto, online runs without fake `fetcher` only) → Overpass (last resort) → fixtures → empty; `fetch_osm_roads()` same PBF-first order; `require_osm_data()` raises `OSMDataError` when online fetch leaves all layers empty), `BuildingIndex` (STRtree; heights, cell density), `building_height_m()` (height → levels×3 → type default), `ZoneIndex` (restricted zones / water: contains, distance, segment hit; `sea_polygons()` from coastline), `ClassIndex` + `population_class()` (SORA-style exposure), `build_layer_indexes()`, `WeatherSnapshot.no_go_reasons()` (weather gate). Disk cache in `cache/`.
- `overpass_client.py` — multi-endpoint Overpass fetch: retry, busy-wait cap, identifying User-Agent, extra endpoints from env `OVERPASS_EXTRA_ENDPOINTS`. `check_overpass.py` = connectivity probe. `OVERPASS_NOTES.md` = findings. Failed fetch + all layers empty → `OSMDataError` (demo/sim prepare; `--allow-empty` overrides). Still check console layer counts for partial failures.
- `module1_graph_builder.py` — shared cost pipeline: static edge attrs (`d_h`, `bearing`, `grade`, `obstacle`) → `apply_weather(G, snapshot)` → `energy`, `risk`, `risk_components`, `cost=[d, ε, ρ]`. Builders: `AirspaceGraphBuilder` (seeded synthetic grid, seeded wind/terrain/obstacles), `LatticeAirspaceBuilder` (200 m lattice, 6 km box, Thiruvanmiyur; optional DEM + `BuildingIndex`: node alt = ground + max(60 m, bldg + 15 m), >120 m AGL → node blocked, grade = Δalt/d_h, 3-D distance, plus restricted zones: node inside → removed, edge touching zone → removed, soft buffer `exp(−d/λ)` outside; optional `edge_filter` hook, used by `Simulation/`). Risk = `clip(Σ w_k·ρ_k)` over 11 components in `config.RISK_WEIGHTS` (obstacle, building, terrain, wind, gust, weather, population, nfz, water, comm, turbulence); edge `rho` = that score, edge `risk` = cumulative exposure `rho·d_h/spacing` (cost[2]); per-edge `risk_components` kept. Weather gate → `G.graph["no_go"]`, `["no_go_reasons"]`. Airspace = grid lattice, not road network. Weights uncalibrated.
- `module2_tier1_moastar.py` — `TierOneEngine`: NAMOA*. Label table (node, g, parent id), no per-push dict copy, no visited set (cycles die in node dominance). Equal vectors = dominated (no duplicate routes). Heuristic `heuristic_vector` = `[h, h, 0]`, h = haversine km (admissible: distance ≥ d_h, energy ≥ distance). Prunes on `g + h` vs front. After `run()`: `truncated` (cap hit with live labels left → front maybe incomplete, warns), `expanded`, `generated`, `runtime_s`, `diagnostics()`. `thin_front(front, n)`: optional ε-dominance cap, keeps 3 extremes, off by default. Tier 1.
- `pareto_store.py` — `ParetoStore.get_or_build()`: JSON fronts + metadata (`graph_hash` over static attrs only, weather snapshot, `valid_until`, `truncated`). Rebuild when missing / `--refresh` / graph changed / `front_max` changed / truncated + higher `max_explored` / expired (3 h) / weather drift (|Δv| > 10 km/h, |Δdir| > 45° if v > 10, |Δgust| > 15, go/no-go flip). Rebuild = `apply_weather` + Tier 1 only. `run_region(G, depot, points)`: one front per delivery point (lat/lon snapped to lattice). Files in `pareto_front_storage/fronts/` (git-ignored).
- `module3_baselines.py` — single-objective A* (distance/energy/risk), `weighted_sum_astar`, compact `mopso_baseline`. Baselines for benchmarks.
- `module4_tier2_payload.py` — `TierTwoSelector` + `derive_weights(F, W, U, P)`: converts four payload tags (fragility F, payload weight class W, urgency U, priority P) into objective weights via fixed formula (below + project context doc), scores every Pareto point, picks `argmax(score)`. Tier 2. `select_detailed()` = validated, battery-feasibility-filtered, returns `SelectionResult` (JSON/CSV export). `run_all_presets()` battery-filtered via `select_detailed()` (infeasible preset = HOLD row, omitted); `select()` unfiltered (benchmarks only). Respects weather gate: `TierTwoSelector(front, no_go_reasons)` → `select()` raises `WeatherNoGo`, `run_all_presets()` prints HOLD, returns `{}`.
- `module5_evaluation.py` — HV (exact 3-D), IGD, IGD+, GD, additive ε, HV ratio, reference share, spread Δ, Zitzler coverage, union reference front (`reference_context` / `metric_row`). Stochastic methods per run: `evaluate_runs` + `summarize_runs` (mean/std/min/max, same reference). `tier2_evidence`, `tier2_sweep` (225 tags), `tier2_vs_weighted` (Tier 2 pick vs weighted-sum A* re-search), `monotonicity_violations` (grouped per `scenario`/`case`), `front_robustness` (front re-costed under other weather), `amortization_rows`, `area_profile`, component-share tables. `write_csv` = union of row keys.
- `run_demo_syn.py` / `run_demo_osm.py` — end-to-end demo scripts (`main()`), wire modules 1 → 2 → 4 on synthetic and lattice graphs, print step banners, render summary figures via Matplotlib.
- `run_demo_osm.py` — lattice demo (name historic). Flags `--offline`, `--wind-override SPEED DIR_FROM`, `--no-terrain`, `--no-buildings`, `--no-risk-layers`, `--manual-nfz`, `--refresh`, `--front-max N` (approximate unverified zones, off by default), `--box-km`, `--spacing-m`, `--payload F W U P`, `--preset NAME`. `--allow-empty` continues on empty online OSM. `--offline` falls back to fixtures in `tests/fixtures/`: real OSM clip of Dec cache + real COP30 DEM clip, 6.4 km box (lattice 6 km + 1 spacing each side) around Thiruvanmiyur; meta in `osm_snapshot.json`. Regenerate: `python tests/fixtures/make_fixtures.py` (needs cache gpkg + `OPENTOPO_API_KEY`). Fixture changes never touch eval maps (cache read first). Outputs `outputs/osm_*`, `outputs/tier2/selection_*.json|csv`. Source/target auto-picked distant pair; no CLI depot/dest yet.
- `run_ablation.py` — Phase 3 ablation: all / no_wind / no_terrain / no_buildings → Tier 1 fronts + edge-risk maps + component maps in `outputs/ablation/`.
- `run_benchmarks.py` — synthetic S1/S2/S3 scenarios (real `obstacle_density`) + baselines. `run_method_suite()` (NAMOA*, A* ×3, weighted-sum A* per preset, MOPSO reps; `mopso_pooled` = all runs pooled) + `evaluate_suite()` shared with real runner. Flags `--scenario`, `--mopso-repetitions` (30), `--swarm-size` (100), `--iterations` (200), `--archive-size`, `--workers` (parallel MOPSO reps, same seeds = same result), `--output-dir`, `--smoke`. Outputs `outputs/benchmarks/`.
- `run_real_benchmarks.py` — Module 5 on real Chennai lattices, `config.BENCHMARK_AREAS` (6 areas), `BENCHMARK_WIND_CASES` (calm / sw_monsoon / ne_monsoon, fixed), `BENCHMARK_OD_BANDS_M` (short/medium/long), scaling boxes 2/4/6 km (farthest pair). OD endpoints land only (`land_nodes`: not in OSM water / coastline sea polygons); cached case reused only if settings + OD pair match; other `tier2_formula` id → `refresh_tier2` recomputes Tier 2 parts only (NAMOA*/MOPSO kept). `--prepare` (network) caches OSM layers + roads + DEM per area → `areas_manifest.json` (incl. per-layer `layer_counts`, test-checked vs cache); main run offline from caches; refuses area with 0 buildings or flat DEM (`--allow-fixtures` = tests only). Per-case JSON resume cache `outputs/benchmarks_real/cases/` (git-ignored, `--force`). `--smoke`, `--report-scale` (30×100×200), `--areas`, `--winds`, `--plots-only` (from `real_benchmark.json`; skips area/terrain maps, which need the graphs → run cached pass instead). Outputs `outputs/benchmarks_real/real_*.csv|png` (incl. `real_terrain_maps.png`, `real_fronts_2d/3d.png`), `area_profiles.csv`. 3-D airspace per area in `outputs/benchmarks_real/airspace_3d/<id>_{world,cells}.png` via `plot_airspace_3d.py --offline --lat <lat> --lon <lon>` (+ `--style cells --flight-surface`).
- `run_weight_sensitivity.py` — Plan A: each `RISK_WEIGHTS` ×0.5 / ×1.5 (no renormalise) over 72 saved `benchmarks_real_full` cases; rebuilds graphs offline, guards baseline reproduces saved fronts + picks; saved-front re-cost (default) or `--research` (full NAMOA* re-search, ~41 s/pass). → `outputs/weight_sensitivity/` (`summary.md` + 3 CSV). Mutates `cfg.RISK_WEIGHTS` in-process, restores.
- `ahp.py` — AHP: pairwise CSV → eigenvector weights + Saaty CR (< 0.1 ok). `python ahp.py ahp_pairwise_template.csv`. Template all 1 = unfilled placeholder (team + guide fill). Weights sum 1, `RISK_WEIGHTS` sum 4.70 → rescale before use.
- `mission_export.py` — QGroundControl / Mission Planner `QGC WPL 110` export from `SelectionResult`; frame 3 = above HOME: `alt_amsl_m − home_alt_amsl` (home = ground under first wp unless given), `agl_m` fallback only without DEM; optional RTL ending.
- `dashboard.py` — minimal Tkinter operator dashboard: load stored graph/front, enter tags, show route, export mission. Respects weather HOLD (`G.graph["no_go_reasons"]`). Loads last demo run's `airspace_graph.pkl` + `pareto_front.pkl` pair; no file picker.
- `IMPLEMENTATION_PLAN.md` — phases 0–7 plan; all merged. `IMPLEMENTATION_AUDIT_2026-10-06.md` — what merged ≠ validated, defect list. Check both before claiming a feature done.
- `SITL_NOTES.md` — SITL checklist, points to `Simulation/`.
- `wind_integration_plan.md` — v1.1, implemented. Wind formulas, constants, six v1.0 bugs fixed. Read before touching wind-related edge costs.
- `cache/`, `outputs/`, `pareto_front_storage/`, `__pycache__/` — generated artifacts, not source. `cache/osm_*.gpkg` = Dec 2026 (PBF); `cache/osm_2026-10/` = Oct gpkg (+ `SHA256SUMS.txt`), keep. Run dirs: `outputs/benchmarks_full` + `benchmarks_real_full` (`--report-scale`, Dec OSM) = eval report source, never overwrite; `benchmarks_medium`, `benchmarks_real_medium_dec`, `comparison/`, `weight_sensitivity/`; old Oct `benchmarks`, `benchmarks_real` = data only (Phase 1 / Review 2 numbers).
- `compare_runs.py` — run from `Implementation/`: Oct medium vs Dec medium vs Dec full (real) + synthetic medium vs full → `outputs/comparison/{real_three_way,real_checks,synthetic_medium_vs_full}.csv` + `comparison.md`.

### Running the simulation

```bash
cd Implementation
pip install -r requirements.txt   # networkx, numpy, matplotlib, requests, shapely, geopandas, pyogrio, osmnx
python run_demo_syn.py            # synthetic airspace graph demo
python run_demo_osm.py            # lattice demo, live OSM + DEM + weather (network needed)
python run_demo_osm.py --offline --box-km 2 --payload 3 2 2 3   # fixtures/cache, fast
python run_real_benchmarks.py --prepare   # cache OSM + DEM for the 6 Chennai areas (network)
python run_real_benchmarks.py             # real-area benchmark, offline from caches, resumable
python run_weight_sensitivity.py --research   # risk-weight sensitivity, offline
python ahp.py ahp_pairwise_template.csv  # AHP weights + CR from filled matrix
python dashboard.py               # local operator dashboard, exports .waypoints
python -m unittest discover -s tests
```

Tests (unittest, offline): `python -m unittest discover -s Implementation/tests` (263) and `Simulation/tests` (49, 2 errors w/o `trimesh`). Also run demo scripts, inspect printed Pareto front + figures under `outputs/`. Sandbox blocks Open-Meteo/Overpass: use `--offline` or `--wind-override`. Windows: set `PYTHONUTF8=1` — cp1252 console crashes on `↳` and similar prints (2 tests error otherwise). `test_dashboard_helpers` needs Tk; `test_world_builder` needs `trimesh`.

### Tier 1 → Tier 2 connection (matters when editing Tier 2 logic)

Payload-tag-to-weight mapping: not lookup table, continuous formula. Deliberate — answers review-panel critique, documented `FYP_B28_Project_Context.md`:

```
r_raw = F × 2        d_raw = U × 3        e_raw = W × 2
w_risk = r_raw / (r_raw + d_raw + e_raw)
w_distance = d_raw / (r_raw + d_raw + e_raw)
w_energy = e_raw / (r_raw + d_raw + e_raw)

P ≥ 4: w_k ← w_k^γ / Σ w_j^γ, γ = config.PRIORITY_SHARPEN_GAMMA = 1.07   # P < 4: untouched
       (was w_max += 0.1 × w_max until 2026-10-29: switched objective at weight ties → U-monotonicity broke)

score(p_i) = w_distance × (1 − d̃ᵢ) + w_energy × (1 − ẽᵢ) + w_risk × (1 − r̃ᵢ)   # normalized objectives
```

Tags: F fragility 1–5, W payload weight class 1–3 (was "temperature sensitivity" in frozen abstract; renamed — no causal link to energy), U urgency 1–3, P priority 1–5. Use W everywhere, never T.

Selected route = `argmax(score)` over full Pareto front, not just extreme points. Keep this — revert to min-distance/min-risk extreme picks kills novelty claim.

## LaTeX Reports

- Compile targets: `Sem_7/Phase_1/Report/ug-project-report.tex` (`Thesis.cls`, `bmacros.tex`, `setspace.sty`, `lstpatch.sty`, `ssn-logo.jpg`, all local), `Sem_7/Review_1/Report/BID_REPORT_28.tex` (`ssnreview.cls`), `Sem_7/Review_1/PPT/BID_PPT_28.tex`, `Sem_7/Review_2/Report/BID_REPORT_28.tex` (`graphicspath` = `../diagrams/` + `figures/`; uses `\flowchapter` like Review 1), `Sem_7/Review_2/PPT/BID_PPT_28.tex`, `Sem_8/Review_1/Report/BID_REPORT_28.tex`, `Sem_8/Review_1/PPT/BID_PPT_28.tex`. Each own dir. Compile from same dir — relative includes need it.
- Editor latexmk integration builds PDF on save. In-place, from target dir — never `-outdir=build` (MiKTeX bibtex can't read `references.bib` from parent dir). `Sem_7/Review_1/Report/.latexmkrc` and `Sem_7/Review_1/PPT/.latexmkrc` set `$pdf_mode = 1`, `$clean_ext = "synctex.gz nav snm thm"`, `$bibtex_use = 2`. Refs in `references.bib`, style `unsrtnat` (natbib). Regenerate build files, don't hand-edit.
- **`BID_REPORT_28.tex` chapter flow:** chapters run continuous — no chapter starts fresh page. Use `\flowchapter{Title}` (preamble: `\par\addvspace{30pt}{\let\clearpage\relax\chapter{#1}}`) for every chapter except first (`Introduction` keeps plain `\chapter`, opens body). Never revert `\flowchapter` to bare `\chapter` — brings back page break + big end-of-page gaps. `\label` goes right after `\flowchapter{...}` call. Grouped form `{\let\clearpage\relax\chapter{#1}}` breaks `\label` (label gets previous counter, e.g. "Chapter 2.2.2"); Review 2 uses ungrouped `\let\origclearpage\clearpage\let\clearpage\relax\chapter{#1}\let\clearpage\origclearpage`. Review 1 still has grouped form.
- **Phase 1 report (`Sem_7/Phase_1/Report/ug-project-report.tex`):** Ch1 → end of Appendix C = ~66 pp (user target). Every chapter starts new page (plain `\chapter`), except Appendix B: `\FloatBarrier` + `\flowchapter` (defined in preamble, ungrouped). Algorithms: `[p]` floats, each fills one full page, sits right after its own section. Short algorithm → below `\floatpagefraction` (0.8) → LaTeX defers it to chapter end. Fix = `\setstretch{x}` inside float (floats single-spaced), not `[H]`. After content edits: rebuild, check page count + algorithm pages, no "Float too large" warning. TOC: `\tableofcontents` in `Thesis.cls` uses `spacing{1.35}` (not 1.5) so TOC ends on page viii with App B + C. Adding TOC entries → recheck no spill page; lower spacing further if needed.
- `Sem_7/Review_1/diagrams/*.puml` — PlantUML sources for `arch`, `tier1`, `tier2`, `gantt`. Render: `java -jar plantuml.jar <name>.puml` (or plantuml.com) → `.png` LaTeX includes. Missing PNG → placeholder, not fail.
- Non-default LaTeX packages: `algpseudocode`/`algorithm` (algorithmicx), `booktabs`, `multirow`, `xcolor`, `url`. `glossaries` errors → comment out `\makeglossaries` in `Thesis.cls`.
- **After compile, clean with `latexmk -c <file>.tex`** (`BID_REPORT_28.tex`, or `ug-project-report.tex` for Phase 1). With `.latexmkrc` (`$bibtex_use = 2`) removes every generated file (`.aux`, `.bbl`, `.blg`, `.fls`, `.fdb_latexmk`, `.log`, `.out`, `.toc`, `.lof`, `.lot`, `.synctex.gz`), leaves only `.tex` source(s), final `.pdf`, and style/class/asset files the `.tex` links (`.cls`, `.sty`, `bmacros.tex`, `references.bib`, images/diagrams).

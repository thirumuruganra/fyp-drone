# FYP B28 — Project Context

**Payload-Aware Two-Tier UAV Route Planning for Last-Mile Delivery**

SSN College of Engineering, Dept. of CSE. Agent-facing canonical context: why, not just what.

## Team

| Name | Roll Number |
|---|---|
| Thirumurugan RA | 3122235001149 |
| Shrika SP Thota | 3122235001125 |
| Meghna Manimaran | 3122235001079 |

**Guide:** Dr. Sujaudeen N, Asst. Professor, CSE

## Status (2027-01-01)

- RAIRO-OR manuscript (only one; old draft `Sem_8/RAIRO_Paper/` deleted 2027-01-02, in git history) → `Sem_8/Journal_Submission/rairo/` (17 pp, 2027-01-02). Not submitted. Team must rewrite in own words: EDP AI policy allows AI for language only + disclosure. New findings: swarms miss ~29 % of routes, same pick 97 %; old front after ±10 km/h wind → same pick 61–72 %; cause = outdated cost ranges, not missing routes (new costs + payoff-table ranges → loss ≤ 0.0006); linear pick = one scalar Dijkstra if ranges known. Raising F/W/U never worsens own objective (proved, battery filter too). Planner refresh thresholds (10 km/h, 45°) too loose → rebuild each weather update (ms).
- New findings (54 main cases, `Sem_8/Evaluation_Report/data/selection_analysis.json`). Panel may ask, know them:
  - Linear score picks supported routes only. Supported = 603 / 2,566 front routes (23.5 %; exact arithmetic, `supported()` in `Journal_Submission/rairo/scripts/rules.py`. Old 610 / 611 = LP tolerance let near ties in). All 225 tags together reach 167 (6.5 %), 83 distinct weight vectors.
  - Tier 2 pick = one Dijkstra on weighted arc cost (proved; 216 / 216). Ranges from 3 single-objective searches → same preset picks 100 %, grid 99.9 %. So claim "no single-objective search gives this pick" = FALSE. Front buys: all alternatives, exact ranges, no search per parcel (pays back from 3rd–4th parcel, depends on session timing), battery filter.
  - "81.5 % compromise picks" weak: counts ties as compromise (69.4 % without), 82 % of picks within 0.1 % of best in ≥ 1 objective. Don't lead with it.
  - Monotonicity (F, W, U) now proved, holds with battery filter too (ranges = full front). Chebyshev score reaches 354 routes but breaks it 109 / 25,920.
  - P ≥ 4 changes pick in 2.6 % of (F, W, U) only.
- Eval report wording bug: distance cost = 3-D length in code, report says horizontal. Not fixed yet.
- OPEN before submission: repo clean-up + licence + archived DOI, see `Sem_8/Journal_Submission/rairo/README.md`.

## Status (2026-12-19)

- Eval report (full + short), Review I report + deck moved to `_v3` results + new method suite 2026-12-19. Weighted A* text gone. All planner times = measured one at a time, pinned to P-cores (`Sem_8/Evaluation_Report/data/planner_times.csv`, 81 cases), not logged ones. Quote these (54 main cases, medians): NAMOA* 0.013 s (max 0.88), LTMOA* 0.006, EMOA* 0.006, T-MDA 0.007; Tuned run 6.9 s (≈ 530× NAMOA*), pymoo run 18.7 s (≈ 1,400×). Share found per run 70.8 / 71.6 %, pooled 83.8 / 83.5 %; front > 100: 27.2 / 24.1 % per run. 100 parcels: two-tier 0.016 s vs LTMOA* re-run 0.59 s vs Tuned ≈ 690 s → amortization gain vs exact planner < 1 s, say so. Supersedes scaled 400× / 1,000× estimate below.
- Benchmark suite changed (user): out = A* ×3, weighted-sum A* (code + `tier2_vs_weighted` deleted); in = EMOA* (arXiv:2202.08992 + AIJ 2024 sorted-array frontier), LTMOA* (doi:10.24963/ijcai.2023/850), T-MDA (arXiv:2110.10978; Networks 82(3)), pymoo 0.6.2 `MOPSO_CD`; own MOPSO renamed "Tuned MOPSO" (`tuned_mopso`). Three exact ones re-implemented in Python from paper pseudocode; match brute force (24 random graphs) + all 72 saved NAMOA* real fronts.
  - NAMOA* heuristic changed (user OK): great-circle `[h, h, 0]` → exact backward Dijkstra per objective (`ideal_heuristic`, module 2, same as papers). Old vs new, same session, 5 repeats, 72 real cases: median 0.125 → 0.015 s (per case median 6.8×, max 79×; 1 tiny case 1 ms slower), max 5.37 → 0.89 s, labels expanded median 4,095 → 233. Routes identical 81 / 81, preset picks identical. Still ~2.5× slower than EMOA* / LTMOA* / T-MDA (0.006–0.007 s). Never claim NAMOA* fastest; claim = exact front + Tier 2.
  - pymoo particle = 1 map waypoint + objective weights per leg (1 beat 2, 3 on tuning instances). pymoo 0.6.2 bug worked around: archive overflow cut to 100 at random, unseeded.
  - `route_cost` = plain floats (same output, faster MOPSOs).
  - Full run done 2026-12-19 (2 h 47 min, 23 workers, 30 × 100 × 200 per MOPSO) → `outputs/benchmarks_real_full_v2` (72 cases) + `benchmarks_full_v2` (9). NAMOA* fronts + 288 picks = identical to Review I run. 0 truncated, 0 monotonicity violations.
  - Real 72, median runtime: LTMOA* 0.007, T-MDA 0.008, EMOA* 0.008, NAMOA* 0.151, Tuned MOPSO run 24.5, pymoo run 55.9 s. Exact routes found: all four exact 100 %; one run Tuned 69.6 % (min 11.9), pymoo 71.8 % (min 11.5); 30 runs pooled 83.2 / 82.8 %. Front > 100 routes (8 cases): 30.9 / 27.5 % per run. HV ratio per run 0.9977 / 0.9987. NAMOA* ≈ 160× faster than one Tuned run (ratio of medians), not 3,389×.
  - **Rerun with new NAMOA* heuristic (2026-12-19, 3 h 20 min) → `benchmarks_real_full_v3` + `benchmarks_full_v3` = use these.** Quality rows identical to `_v2` (all methods, all 4,860 runs). Real 72 median: LTMOA* 0.007, T-MDA 0.008, EMOA* 0.008, NAMOA* 0.021 (max 0.97), Tuned run 29.9, pymoo run 60.0 s. Supersedes NAMOA* time + 160× in line above.
  - **MOPSO times in all runs are inflated by 23 parallel workers:** alone on 9 sample cases (short/medium trips) Tuned takes 0.26×, pymoo 0.34× of logged time → ~8 s / ~20 s per run. Fair speed claim: NAMOA* ≈ 400× faster than one Tuned run, ≈ 1,000× than pymoo (ratio of medians, scaled). Never quote 3,389× / 160× / raw logged ratio.
  - Synthetic 9: per run Tuned 97.7 %, pymoo 99.2 %; pooled 100 %.
  - Scoring bug fixed (`normalization_bounds`): one-route front → span ~1e-12 → float noise scored MOPSO 0 % share. 4 / 81 cases; also in all older saved runs (Review I MOPSO slightly understated). Affected cases rerun.
- MOPSO speed fix: no `G.copy()` + plain float compare → same 12 cases median 598 s → 56 s per run (10.8×, includes less worker load), same quality. Eval report + Review I MOPSO timings (477.6 s, 3,389×, 47,759 s) = OLD slow code; replaced in all docs 2026-12-19.
- AHP: suggested matrix `Implementation/ahp_pairwise_suggested.csv` saved, NOT applied (user: keep original `RISK_WEIGHTS`, evaluation results depend on them). Original weights reproduce all 72 saved `benchmarks_real_full` fronts + 288 preset picks.
- MOPSO tuned (`tune_mopso.py`, user chose tuning over published lib): `guide_prob` 0.70→1.0, archive 100→500, now benchmark defaults (`config.MOPSO_*`). 12 eval cases × 5 seeds: exact-route share 42.5 → 46.2 % per run, HV 99.40 → 99.48 %, front>100 cases 23.9 → 28.1 %. Gain small → archive cap NOT main cause of low large-front coverage. Saved results = untuned.

- NAMOA* prior use (web search 2026-12-19): drones → Hernandez-Hernandez et al. "Multi-Objective UAV routing", ICUAS 2014, doi:10.1109/ICUAS.2014.6842295 (uses NAMOA* directly: simulated UAV, danger zones, costs distance / angle change / time / fuel / deviation; abstract only read; cited in eval report, Review I report + deck since 2026-12-19); Zhang et al. CCC 2025, doi:10.23919/CCC64809.2025.11179664 (builds on it). Ships: doi:10.1109/ICTAI.2017.00110, doi:10.1109/JOE.2025.3604173. Robots: doi:10.1109/ISCAS.2016.7538930. Only abstracts read except robots. Never claim first NAMOA* for drones.

## Status (2026-12-15)

- Phase 2 Review I report + PPT done (2026-12-18) → `Sem_8/Review_1/Report/BID_28_Report.tex` (~27 pp body) + `PPT/BID_28_Presentation.tex` (21 slides; cut from 25: methodology dropped, M8–M10 in one slide, modules + status merged; refs = 2 slides, user wants this). Mail requirements: title, arch (P1/P2 highlighted, TikZ redraw of R2 `arch.puml`), extra lit table (Rodrigues M100, Stolaroff, Zhang energy models, Sirko Open Buildings, COP30/SRTM/AW3D30, Zitzler/Ishibuchi metrics, Saaty AHP, SORA, ArduPilot failsafes, Drone Rules), P2 modules M8–M10 impl + results, Gantt (overall + P2 weekly), paper plan (journals, team order: 1 RAIRO-OR, 2 Sadhana, 3 Defence Science Journal; submit target 31 Mar 2027). Methodology fig = R2 `methodology.png` reused. Rules kept: no region name in text (areas A–F, "campus"), no em dash. P2 Review I = 2026-12-22. M11 parts table in report (Plan D list). Refs checked one by one by user (2026-12-19). UI (PR 14) + no-hardware validation (PR 15) merged to `main` 2026-12-19.
- Next (Review 2 sem 8 = 21–22 Jan 2027, Review 3 = 25–26 Feb 2027): Plan D H0 parts order + weight class pick (< 2 kg micro vs small) + college letter / Digital Sky check; AHP matrix fill (team + guide) → `ahp.py`; H1 bench + QGC `.waypoints` import (late Dec); H2 telemetry link + `DO_SET_SERVO` drop (early Jan); H3 first flights + payload hover (mid Jan); Review 2 report/PPT carry list (§ Status 2026-10-29) + weight sensitivity + real fixtures. Loose: refs r17–r24 DOIs, HOD/principal names, `trimesh` install.
- Plan A (2026-12-14, commit `80e2a02`): risk-weight sensitivity + AHP tool + SITL wind sweep. Details `plans/A_battery_gust_risk_calibration.md`.
  - `Implementation/run_weight_sensitivity.py` → `outputs/weight_sensitivity/` (`summary.md`, 3 CSV). Each of 11 `RISK_WEIGHTS` ×0.5 / ×1.5 (no renormalise), 72 saved real cases × 4 presets = 6336 combos. Saved-front re-cost: picks unchanged 88.7 %. Full NAMOA* re-search on perturbed graphs (`--research`): 84.5 % over all 11, **78.7 % over 8 active weights (quote this; other 3 = zero on every route)** → saved-front method ~4 pts optimistic. Most sensitive: population (×0.5: 57.6 % unchanged), nfz (61.5 / 65.3), building (75.7 / 73.3). Least: wind (89.6–91.7). obstacle / gust / weather = no effect (synthetic-only / benchmark gust = mean / clear sky). Eval report numbers + `benchmarks_*` untouched.
  - `Implementation/ahp.py` + `ahp_pairwise_template.csv` (all 1 = placeholder; team + guide must fill 11×11). Eigenvector + Saaty CR. Tests `test_ahp.py` (Saaty school matrix weights; consistent matrix CR 0). RI n ≥ 11 unverified.
  - `Simulation/sitl_wind_sweep.py`: ran once WSL SITL built-in quad (wind params dead with `--model JSON`). Cross-track blows 10–12 m/s mean wind (36–43 km/h, turb 0.3×): 3.9 m → 35 m, tilt ~30°. Near `NO_GO_GUST_KMH` 45. One flight, confounded with mission phase → indicative only.
  - `population_class()` vs SORA: ordering ok, values = linear judgement not SORA density bands.
  - Datasheet battery estimate: no source for 2212 920KV + 1045 → skipped.
- Repo restructure (2026-12-13): sem 7 docs → `Sem_7/`, sem 8 docs → `Sem_8/`. Code dirs unchanged at root. Old path names in history/commits = pre-move.
- Sem 8 evaluation report done → `Sem_8/Evaluation_Report/evaluation_report.tex` + `_short.tex` (+ PDFs). Plain-language report for panel. 9 synthetic graphs + real-lattice cases (6 areas). Findings: NAMOA* complete (0 truncated, no baseline route beats it), Tier 1 median 0.14 s, ~3389× faster than one MOPSO run (median 477.6 s), 30 pooled MOPSO runs find 82.5% of NAMOA* routes (46.0% when front > 100), Tier 2 median 0.033 ms, 81.5% picks non-extreme (216 picks), S3 gap (NAMOA* routes vs MOPSO) = small MOPSO budget, NAMOA* routes hand-rechecked valid (`Sem_8/Evaluation_Report/data/s3_recheck.json`). All numbers = macros in `tables/numbers.tex`. Since 2026-12-14 report = Dec 2026 OSM full-budget run only (`benchmarks_full` + `benchmarks_real_full`, MOPSO 30 × 100 × 200 both); old Oct/medium numbers dropped from report, MOPSO-budget limitation removed.

## Status (2026-10-29)

- Tier 2 P ≥ 4 rule changed (2026-10-29, commit `0290150`): `+0.1 × w_max` bonus → weight sharpening `w^1.07` renormalised. Fixes 6 real-area U-monotonicity violations; preset picks unchanged. Details § Step 2.
- **Submitted reports frozen (user, 2026-10-29):** Review 2 + Phase 1 reports already submitted → never edit them for these changes. They keep old `+0.1 × w_max` rule + old synthetic numbers. Carry into NEXT review's report/PPT instead:
  - Tier 2 P ≥ 4 sharpening (formula, why: monotonicity break at weight ties, 6 → 0 violations, alternatives simulated).
  - Real Chennai-area benchmark (6 areas, winds, OD bands, land-only endpoints, key numbers § Real-area benchmark).
  - New M5 indicators (IGD+, GD, I_ε+, coverage, per-run MOPSO mean ± std), reference-front tolerance fix.
  - Synthetic numbers after density fix (defect 5) — differ from submitted reports.

- M5 extended (2026-10-28, commits `f0a89f7`, `c14610d`): real Chennai-area benchmark `run_real_benchmarks.py` (6 areas, 3 winds, 3 OD bands, scaling 2/4/6 km) + new indicators (IGD+, GD, I_ε+, ref share, Zitzler C, per-run MOPSO mean ± std) + defects 4/5/6 fixed + synthetic rerun at report scale (30 × 100 × 200). Details + numbers: § Dataset and Benchmarking.

- Phase 1 report (`Sem_7/Phase_1/Report/ug-project-report.tex`, UCS2717 template) draft done. Ch1 → end App C ≈ 66 pp (user target). TOC fits 3 pp (vi–viii); TOC spacing `1.35` in `Thesis.cls` `\tableofcontents` (was 1.5) so App B + C entries stay on page viii, no spill page. Algorithms = full-page `[p]` floats.
- Review 0 done (FYP_B27.pdf). Review 1 done (Phase 1 Report, Review 1 Report, Review 1 PPT).
- Review 2 report done → `Sem_7/Review_2/Report/BID_REPORT_28.tex` (70 pp). PR thirumuruganra/fyp-drone#12 merged to `main`. Details: § Review 2 Report.
- Review 2 PPT done → `Sem_7/Review_2/PPT/BID_PPT_28.tex` + `.pdf` (BID PPT 28 deck, ~26 slides, Beamer; figs in `Sem_7/Review_2/PPT/figures/`). Replaced blank UG template. Slide order: R1 Q&A → problem → objectives → arch/modules → methodology → algorithms → status → results (front vs baselines, wind dir, ablation, Tier 2, SITL) → comparison → next steps → team → refs. Numbers = same as report § Key numbers.
- Phase 1 report draft done (2026-10-12) → `Sem_7/Phase_1/Report/ug-project-report.tex` (+ `chapter1..6.tex`, `appendix.tex`, `appendix_code.tex`, `acronyms.tex`, figs in `images/`). Template content (other team) replaced. Guideline chapters: Intro (motivation/background/problem def/organization) · Lit survey (papers, gaps 1–4, objectives + gap→objective table) · Methodology (arch + modules 1–7) · Results (dataset, ecosystem, experiments E1–E7, performance analysis) · Social impact & sustainability · Conclusion & future work · References (APA, alphabetical, DOI via `\url{}`) · Appendices A params, B tests, C code org. Abstract = Review 2 abstract verbatim. Length target: Ch1 → end of App C = 66 pp (user, 2026-10-12; was 70). Layout to hold it: refs `\small` + `spacing{1.15}` + `\itemsep 2pt` (2 pp); App B via `\flowchapter` (preamble, ungrouped) after `\FloatBarrier`; App C plain `\chapter` (flowed → orphan heading). Algorithms 1–3 = `[p]` floats, each one full page, right after own section (p27 M1, p30 Tier 1, p37 Tier 2): Alg 2/3 `\setstretch{1.58}` / `{1.07}` inside float (floats single-spaced; < `floatpagefraction` 0.8 → deferred to chapter end). Content edit → re-check page count + alg placement + stretch (Alg 3 overflows at 1.08). Build: `latexmk -pdf ug-project-report.tex` then `latexmk -c`; 0 overfull, 0 undefined. Humanized (no em dash, no AI vocab); ai-writing-detection run clean except abstract (R2 verbatim, passive, low burstiness).
  - Rules kept: no region name in text (Gazebo screenshot Fig 4.4 shows map labels; PPT used it too), numbers = Review 2 key numbers + S2/S3 Tier 2 raw values from `Implementation/outputs/benchmarks/tier2_evidence.csv`.
  - Gap 4 new (wind direction not per-segment): verified from Chokkalingam PDF, weather factor `W = γ(1 + v_wind/v_max)` speed-only, final pick = weighted sum α_j "determined empirically". Comparison table wind row now verified (r1 speed-only uniform, r3 none, r11 future work, r10 none).
  - Lit survey adds Deng MS-INSGA2 (r11) as reviewed paper (objectives: length, collision risk, smoothness).
  - Open: refs r17–r24 + DOIs unverified (doi.org blocked in sandbox); HOD/coordinator/principal names copied from template (check). Other team's images removed (commit `1b9ea99`).
- Review 1 panel query + answer: § Review 1 — Panel Query.
- All `Implementation/IMPLEMENTATION_PLAN.md` phases 0–7 merged to `main`. Merged ≠ validated: see Open Defects.
- `Implementation/` built:
  - M1: shared wind-aware cost pipeline. `LatticeAirspaceBuilder` (200 m lattice, 6 km box, Thiruvanmiyur) + DEM terrain + OSM buildings → node altitude. 11-component weighted risk, hard restricted zones, weather go/no-go gate.
  - M2: NAMOA* hardened (`truncated` flag, `g+h` pruning, no per-push copy) + `ParetoStore` (JSON fronts, 3 h expiry, weather-drift refresh).
  - M3 baselines (A* ×3, compact MOPSO). M4 Tier 2: validation, battery feasibility filter (`select_detailed`), weather HOLD, `SelectionResult`, JSON/CSV export. M5 metrics (HV, IGD, IGD+, GD, I_ε+, spread, coverage, Tier 2 evidence, 225-tag sweep, wind robustness, area profile) + runners `run_benchmarks.py` (synthetic) / `run_real_benchmarks.py` (real areas). Ablation (`run_ablation.py`). `mission_export.py` (frame 3 = AMSL − home AMSL), NiceGUI dashboard (2026-12-15: payload dropdown + sliders, live Tier 2, Leaflet map, `.plan` into QGC Missions folder, pymavlink upload + read-back; mission = sim `build_sim_mission` TAKEOFF…LAND).
  - Env: `env_data.py` (Open-Meteo weather, DEM provider chain, OSM layers), `overpass_client.py` (multi-endpoint Overpass w/ retry; Kumi mirror + env extra endpoints; see `OVERPASS_NOTES.md`). API keys via `<repo>/.env` (`load_dotenv()` in entry scripts only).
- `Simulation/` built (2026-10-06): Gazebo Harmonic + ArduPilot SITL city sim. Frozen region bundle → world + clearance-checked lattice → Tier 1 cached / Tier 2 → `.plan`/`.waypoints` → pymavlink fly → eval (cross-track, clearance, landing offset). Read `Simulation/README.md`. Run in WSL2. 2026-10-19: `launch_simulation.py` one-command WSL run, default region `thiru_demo`, `gui.config` follow cam, `iris_with_ardupilot`, `sea_polygons` split-offset fix (buffer, single-sided). Gazebo flight WSL 2026-10-19: thiru_demo real data, fragile_medical, landed+disarmed, xtrack RMSE 0.22 m (max 1.11), vert 0.19 m, landing offset 0.5 m, min roof clr 49.67 m, 0 violations, RTF 0.69 vs old pipeline 0.33. SITL overrides `RNGFND1_TYPE 0`, `PLND_ENABLED 0` needed (SITL rangefinder = height above home → no land detect on raised pad). 2026-12-18: 2nd named region `ssn_college` (SSN campus, `sim_config.SIM_NAMED_REGIONS`), PBF OSM, 54 bldgs (no clock tower in OSM), mixed_cargo: front 20, pick #6 non-extreme 1.05 km, landed+disarmed, xtrack RMSE 0.36 m (max 1.14), landing offset 0.87 m, min roof clr 51.6 m, 0 violations. Fixed PBF reader crash on NaN `other_tags` (Linux pyogrio).
  - Verified: `sitl_mission_runner.py` flown vs real ArduCopter SITL 4.8.0-dev (built-in `quad`, fixture bundle): upload/read-back/AUTO/land OK, cross-track RMSE 0.11–0.13 m, landing offset ≤ 0.02 m.
  - NOT run: Gazebo itself, live OSM/Open-Meteo bundle build, world load/real-time-factor gate. Needs WSL machine.
- Tests: `Implementation/tests` 285 (all pass 2026-12-19, `PYTHONUTF8=1`), `Simulation/tests` 60 (2 errors = `trimesh` missing). Local Windows run: 2 Implementation errors (`test_ablation` smoke, `test_risk` gate) = cp1252 `UnicodeEncodeError` on print, not logic → set `PYTHONUTF8=1`. `test_world_builder` needs `trimesh`. Last full pass: audit 2026-10-06 (193 pass, Tk missing).
- OSM reliability (plan C) DONE 2026-12-14 (commits `21c642d`, `5735074`): fail-loud on empty online fetch; downloaded PBF auto-used before Overpass; fixtures = real OSM + COP30 DEM clip of full 6.4 km box. Details § Open Defects 8.
- No-hardware validation (plans E/F/G) RUN 2026-12-18. Details + re-run cmds in each plan.
  - E (SITL 4.8.0-dev, WSL): region `val_4km`, pads 1.0/2.0/3.9 km. 16/16 distinct routes pass (0 roof viol, 0 NFZ, land offset < 0.2 m, xtrack p95 0.33–0.56 m, max 1.8 m). 64 fault flights: RC loss / battery / fence → RTL or SmartRTL home, 0 viol; weak motor ok; GPS loss → EKF LAND in place, onto roof 2/4 (both 25 km/h wind); 55 m GPS glitch accepted, landed 55 m off. ArduPilot defaults: no battery action, `RTL_ALT_M` 15. Gust hover: tilt 25° @ 10 m/s, > 5 m err @ 14 m/s; mission xtrack 8–9 m @ 10 m/s cross → limit ≈ 36 km/h mean. Gazebo 3 calm flights match quad model. Latency tags → uploaded 355 ms mean. pymavlink upload/read-back 0 diffs.
  - F: 99.1 % of 180k OSM bldgs = type-default height. vs Google Open Buildings 2.5D: bias +0.8…+2.7 m, under > CLEARANCE 0.92 % of bldgs; 176/5766 cells planned alt below OB max roof (88 w/ p95 roof). OSM completeness 97–99 %, Sholinganallur 56 %. DEM COP30 vs SRTM/AW3D30 p95 ≈ 5 m → irrelevant vs 60 m. Forecast (Open-Meteo hist.) vs METAR VOMM 2025: wind MAE 4.1 km/h; false GO 38 % of observed NO-GO h (thunderstorms: forecast code flags 23/261); false HOLD 30 % of h. Store replay 8.7 rebuilds/day (hourly), 4.7 daylight.
  - G (CMU DJI M100, Rodrigues 2021, DOI 10.1038/s41597-021-00930-x): mass exp 1.41 (CI 1.31–1.51, keeps 1.5), β_head 0.13 (vs 0.40), β_cross 0.05 (vs 0.15) → current = conservative. Tailwind no saving (clamp ok). Hold-out MAPE 2.9 % current / 2.4 % fitted, worst under 12 % < 20 % reserve. Cruise = 36 % of flight energy (takeoff 19, landing 25, turns/hover 20). Planner: shape terms flip 0 feasible→HOLD; `K_CAL` ×1.5 → 73 flips → K_CAL decisive, needs eCalc + hover flights.
- Not built: calibrated risk weights, real battery model (`K_CAL` unmeasured), live-OSM-verified Review 2 results, QGC/MP GUI import check (manual, steps in plan E), hardware flights.

### Open Defects (from `Implementation/IMPLEMENTATION_AUDIT_2026-10-06.md`; re-verified 2026-10-07 by grep)

Still open:
1. ~~dashboard bypasses weather HOLD~~ FIXED 2026-10-29: `select_payload_route` passes `G.graph["no_go_reasons"]`; test `test_select_payload_route_holds_on_weather_no_go`.
2. ~~dashboard graph/front mismatch~~ FIXED 2026-10-29: OSM demo saves graph to default `airspace_graph.pkl` + always re-saves `pareto_front.pkl` (also on store reuse) → last demo run = matched pair. Still no file picker.
3. ~~`run_all_presets()` ignores battery~~ FIXED 2026-10-29: calls `select_detailed(write_outputs=False)`; infeasible preset → HOLD row, left out of results; all HOLD → demos skip plots. Benchmarks still call `select()` on purpose (algorithm comparison, no battery).
9. FIXED 2026-10-29: `ParetoStore.staleness` ignored caps → truncated front reused after `--max-explored` raised (sim front valid 30 d), thinned front reused w/o `--front-max`. Now rebuild on `front_max` change or truncated + higher cap. Test `test_raised_cap_or_changed_thinning_rebuilds`.
4. ~~monotonicity mixes scenarios~~ FIXED 2026-10-28: `monotonicity_violations(rows, group_keys=("scenario",))` groups by scenario/case. Synthetic + real = 0 violations (real had 6 genuine ones from the old P ≥ 4 `+0.1 × w_max` bonus → replaced by priority sharpening 2026-10-29, see § Step 2).
5. ~~density label ignored~~ FIXED 2026-10-28: `build_scenario` passes `obstacle_density`, `_apply_density_risk` deleted. Synthetic numbers changed vs Review 2 / Phase 1 (old numbers in reports not regenerated).
6. ~~no real-lattice benchmark / calm-vs-windy / pooled MOPSO~~ FIXED 2026-10-28: `run_real_benchmarks.py`, wind robustness, per-run MOPSO mean ± std. Synthetic report scale done (30 × 100 × 200). Real areas ran medium budget (10 × 50 × 100). FIXED 2026-12-14 (Plan B): `--report-scale` real run done on Dec OSM (`outputs/benchmarks_real_full`, 72 cases, 2160 MOPSO runs) + Dec medium rerun (`outputs/benchmarks_real_medium_dec`) + synthetic medium/full (`outputs/benchmarks_medium|full`). Compare: `compare_runs.py` → `outputs/comparison/`. Old `benchmarks/`, `benchmarks_real/` kept as data only (report now from full runs).
7. Battery constants PLACEHOLDER (`config.py` ~l.153), `NO_GO_GUST_KMH` PLACEHOLDER. Risk weights uncalibrated. Default 6 km route → mixed-cargo battery HOLD expected. Plan A 2026-12-14 PARTIAL: weight sensitivity DONE (picks stable 84.5 % (78.7 % over 8 active weights) full re-search; population / nfz / building matter most). Left: AHP matrix needs team + guide input (`ahp.py` ready); battery needs built drone (Plan D) + no datasheet source found; gust: one SITL sweep done (blow-up ~36–43 km/h mean), needs repeats + F450 published limits before changing `NO_GO_GUST_KMH`. 2026-12-18 plan E: hover + mission sweeps → limit ≈ 36 km/h mean; proposal 25 km/h (0.7×) NOT applied: benchmark wind cases = 25 km/h, gust = mean → would sit on gate, rerun + report change needed. Plan F: forecast already HOLDs 30 % of fine hours → retune only after real-drone gusts. Plan G: β values 3× too high (conservative), keep until Plan D flights.
8. ~~OSM fetch flaky / fake fixtures~~ FIXED 2026-12-13/14 (plan C). Online fetch, all layers empty → `OSMDataError`, exit ≠ 0 (`--allow-empty` overrides; `run_demo_osm`, `prepare_sim_region`; `run_real_benchmarks` already refused 0 bldgs). Source order: gpkg cache → explicit PBF (`OSM_PBF_PATH` arg/env/config) → downloaded `cache/pbf/southern-zone-latest.osm.pbf` (`cfg.OSM_PBF_DEFAULT`, auto, online runs w/o fake fetcher only, so tests stay deterministic) → Overpass (last resort) → fixtures. Roads overlay same order. PBF = Geofabrik `southern-zone-latest.osm.pbf` (561 MB, 2026-12-13, md5 be60dfc7…, git-ignored); vs Oct gpkg: 6 areas × 4 layers within ±2 % except anna_nagar restricted 31 → 36; ~84–127 s per area. Fixtures (`tests/fixtures/make_fixtures.py`): box = lattice 6 km + 1 spacing each side = 6.4 km, Thiruvanmiyur. OSM = clip of Dec cache gpkg (17304 bldgs, 3.7 MB geojson, snapshot 2026-12-13). DEM = REAL COP30 via OpenTopography (207 × 213 cells, −6.1…26.2 m, sea = 0; regen needs `OPENTOPO_API_KEY`). Meta → `osm_snapshot.json`. Real 105 m roofs block 4 fixture lattice nodes (test expects it). `areas_manifest.json` layer counts == cached gpkg, test-checked. Eval maps unaffected (cache read first; benchmarks never use fixtures): all 18 area × box lattices rebuilt 2026-12-14 == `benchmarks_real_full/areas_manifest.json`. Oct gpkg kept in `cache/osm_2026-10/` (old Oct/medium runs only).
10. Building heights mostly guessed (plan F, 2026-12-18): 99.1 % OSM type default. Open Buildings 2.5D shows planned alt below roof in 176 cells (88 p95). Proposal: max(OSM, OB) per cell (+alt in 382 cells, 3 more blocked > 120 m AGL); raising CLEARANCE barely helps (gaps 50–80 m). Not applied: OB = model, check worst cells on imagery + campus measures first.
11. Weather gate misses thunderstorms (plan F): forecast weather code → 38 % false GO. Proposal: day-of METAR / lightning / CAPE check. Not built.
12. GPS loss over buildings (plan E): EKF LAND in place → roof 2/4 windy runs; SmartRTL needs GPS. No param fix. Options: 2nd GPS, optical flow, or accepted-risk statement. Real drone params (Plan D H1): `FS_THR_ENABLE 4`, `BATT_FS_LOW_ACT 3`, `BATT_FS_CRT_ACT 4`, `FENCE_ACTION 3`, battery volts from real 4S pack.
13. Battery check = cruise only (plan G): takeoff + landing ≈ 44 % of M100 flight energy at 25–100 m. Proposal: fixed takeoff/landing allowance in `route_energy_wh`. NFZ (plan F): OSM covers 39 % of airport 5 km circle, office points → 100 m circles (over-strict); Digital Sky compare pending (manual).

Fixed since audit: mission altitude frame (#3 in audit) — `mission_export.py` now `alt_amsl_m − home_alt_amsl`. Reference-front float-noise bug (2026-10-28): `nondominated_routes` used strict dominance → MOPSO point tied with NAMOA* within ~1e-15 on one objective but worse on another survived → NAMOA* IGD > 0. Now tolerance dominance (`weakly_dominates`, tol 1e-9). NAMOA* IGD = I_ε+ = 0 in every untruncated case.

**Repo layout (no spaces in paths):** `Sem_7/` = all sem 7 docs, frozen: `Abstract/`, `Initial Screening PPT/`, `Review_0/`, `Review_1/` (`Report/`, `PPT/`, `diagrams/`), `Review_2/` (`Report/`, `PPT/`, `diagrams/`), `Phase_1/` (guidelines PDFs, poster, `Report/` = Phase 1 report on UCS2717 template), `Reference_Papers/`. `Sem_8/` = all sem 8 docs: `Evaluation_Report/` (evaluation + benchmarking report). Root: `Implementation/` (planner), `Simulation/` (Gazebo + SITL, imports `Implementation/`), this file. `AGENTS.md` = agent guidance (`CLAUDE.md` points to it).

## Problem

UAV medical/emergency last-mile delivery. Route planning must trade off distance, battery, flight risk under dynamic field conditions, no on-site expert.

- Payloads need different trade-offs: fragile → low-vibration/low-risk; emergency medicine → min-time; disaster relief → energy-efficient.
- No current planner adapts priorities to payload. Fixed weights for every mission → operators re-calibrate manually between deployments. Impractical in emergencies.

### Problem Statement

Existing planners fold distance, energy, risk into one **hand-tuned weighted-sum scalar** before search → trade-off fixed regardless of payload. Payload changes → expert re-tunes weights, re-runs search. Infeasible in field. Fix: separate Pareto front generation from mission-context route selection. Payload metadata as sole input to autonomous Pareto point selection: absent from UAV delivery literature.

### Formal Statement (report chapter "Problem Statement")

Given:
(i) airspace graph `G = (V, E)`, edge cost `c(e) = [d(e), ε(e), ρ(e)]` — geodesic distance, energy, flight risk;
(ii) precomputed Pareto front `P` of non-dominated routes over `G`;
(iii) payload tuple `(F, W, U, P_lvl)` — fragility `F∈{1..5}`, weight class `W∈{1..3}`, urgency `U∈{1..3}`, priority `P_lvl∈{1..5}`.

Select `p* ∈ P` best matching payload requirements. No expert re-tuning, no search re-run.

Constraints: deterministic, reproducible, ≤1s after tag entry. Success: selected route's (distance, energy, risk) match payload requirements, measured by Tier 2 selection accuracy across payload presets.

Three conditions: `p*` depends on `(F,W,U,P_lvl)` not front geometry (Gap 1). `P` reused across missions between refreshes (Gap 2). Map `(F,W,U,P_lvl)→p*` explicit algebraic formula, not rule/lookup (Gap 3).

### Three Gaps (report: Related Work → Research Gap)

1. **Gap 1 — no payload-aware selection.** Existing: fixed geometric criterion (entropy/crowding) independent of payload, or no selection (Tsoutsouras folds mass into cost model). Tier 2 maps four tags → Pareto point via formula.
2. **Gap 2 — no front reuse.** Existing planners re-run full MO search when context changes. Two-tier split: Tier 1 refreshes periodically, payload-independent; Tier 2 selects per tag against current front.
3. **Gap 3 — no algebraic bridge.** Nothing formalises payload description → routing trade-off (fragility → min risk, urgency → min distance). Weight formula supplies it, deterministic.

### Real-World Evidence (report Background, added post-Review-0)

- **Swiss Post–Matternet M2 crashes (Zürich, Jan + May 2019):** drones with lab specimens flew fixed payload-invariant routes, crashed; same corridors regardless of cargo (`r12`).
- **Vibration/turbulence studies:** drone-transported medicine degrades — insulin fibrillation, biologic protein denaturation, elevated haemolysis in blood on high-vibration segments (`r13`, `r14`). UAV blood-transport study: more altitude variation/turbulence → higher lab rejection (`r15`).
- **Zipline Rwanda** (≤80 km/charge): heavier blood payloads draw more lift power, cut range, same fixed route anyway (`r16`).

Common root cause: planner blind to cargo.

## Literature (report table, `r1`, `r3`, `r10`)

Post-Review-0 set. Datsko (2024) + Ntakolia (2023) dropped; replaced by Tsoutsouras + Ren.

- **Chokkalingam & Ganesan (2026), `r1`** — RAIRO Operations Research, DOI 10.1051/ro/2025159. POPSO + dynamic parameter adaptation + Pareto-entropy archive. Final route via weighted-sum scalarisation, weights set empirically per mission. Gain: front diversity, adaptability. Limit: final pick manually re-tuned, payload ignored. Code public: github.com/dcekayal79-alt/POPSO_UAV (never run by us). **Not our base work, no POPSO comparison done** (user, 2027-01-02): cite only as related work + Gap 1/4 + Eq. 7 (same weighted-sum form as Tier 2 score; ours = weights from tags). Column removed from all comparison tables; never write "builds on" / "starting point", "code not public" (Deng `r11` code public too), or "re-run per mission" (no reviewed paper says it → "not discussed").
- **Tsoutsouras et al. (2020), `r10`** — arXiv:2001.02531. Flight speed + energy model adapt to instantaneous payload mass, multi-user delivery. Gain: less energy vs mass-agnostic. Limit: mass only physical parameter in energy model; no Pareto front; no discrete metadata (fragility/weight class/urgency) selecting among precomputed trade-offs.
- **Ren et al. (2019), `r3`** — IEEE SOSE, DOI 10.1109/SOSE.2019.00059. CDNSGA-II, distance + safety, octree urban env. Gain: well-spread collision-free Pareto paths. Limit: crowding distance = geometric spread only; no urgency/fragility/weight; mission context absent.

**Common gap:** Chokkalingam + Ren focus on front diversity; only Ren's crowding distance actually selects (Chokkalingam falls back to manual weighted sum). Tsoutsouras builds no front. None uses payload property as discrete input to Pareto-point *selection*.

## Architecture: Two-Tier Separation

Pareto front construction (Tier 1) split from route selection (Tier 2).

- Front built per delivery region, refreshed periodically (or when environmental drift, e.g. wind shift, exceeds threshold). Not per mission.
- New mission in refresh window → only Tier 2 runs: read payload tag, pick route from current front.
- No planner re-run between missions in window.

### Tier 1 — Deterministic Pareto Front

Multi-objective A*/Dijkstra (NAMOA*) over airspace graph, precomputes + stores well-distributed Pareto set.

- Objectives: distance (km), energy proxy, cumulative risk proxy.
- Per partial path keeps cost vector `g` (not scalar). Dominated paths pruned early via `UpdateParetoFront`. Node-level label-dominance check discards partial path whose cost vector dominated by earlier label at same node, before open set → avoids exponential blow-up of naive MO-A*.
- Graph source: two builders. Synthetic seeded grid (`AirspaceGraphBuilder`, benchmarks). Real-geography lattice (`LatticeAirspaceBuilder`, `run_demo_osm.py`): 200 m lattice, 6 km box, Thiruvanmiyur. Airspace = lattice, **not** road network; OSM supplies buildings/restricted/water/landuse layers, roads only drawn for visualisation.
- Altitude: node alt = ground (DEM) + max(60 m, building + 15 m); > 120 m AGL → node blocked. Restricted zone: node inside removed, edge touching removed, soft buffer `exp(−d/λ)` outside.
- Risk: weighted sum, 11 components in `config.RISK_WEIGHTS` (obstacle, building, terrain, wind, gust, weather, population, nfz, water, comm, turbulence). Weights **uncalibrated**. Cost vector `[d, ε, ρ]`, ρ = cumulative exposure. Wind: `wind_integration_plan.md` v1.1 (six v1.0 bugs fixed).
- Weather gate: live Open-Meteo → cache → calm. Storm/gust over limit → `no_go` → Tier 2 HOLD.
- Terrain: `LocalRasterProvider` → OpenTopography (key in `.env`) → Open-Meteo elevation → flat.
- Output: set of routes, none dominating another on all three objectives. Stored by `ParetoStore`, reused until expiry/drift/graph change.

### Tier 2 — Payload-Driven Selection

Reads four operator tags, maps to one Pareto point autonomously. No weight re-tuning.

1. Fragility class `F` (1–5)
2. Payload weight class `W` (1–3)
3. Delivery urgency `U` (1–3)
4. Priority level `P` (1–5)

## Critical: Tier 1 → Tier 2 Connection

Answers Review 0 panel critique: "no correlation between Tier 1 factors and Tier 2 factors."

**Old approach (rejected):** "shortest for emergency, lowest-risk for fragile" = picking extreme points → full Pareto computation unnecessary, single-objective A* gives same result.

**Fix:** formula maps payload metadata → objective weights; weights score every Pareto point → true optimum, not just extremes. **Keep this. Reverting to extreme-point picks kills novelty claim.**

### Step 1 — Semantic Mapping

| Tag | Maps To | Reason |
|---|---|---|
| Fragility `F` (1–5) | `w_risk` | fragile → low-vibration/turbulence corridors → min risk |
| Weight class `W` (1–3) | `w_energy` | heavier → more hover/lift power → min energy |
| Urgency `U` (1–3) | `w_distance` | time-critical → shortest path |
| Priority `P` (1–5) | weight sharpener | `P ≥ 4`: `w_k ← w_k^γ / Σ w_j^γ`, γ = 1.07 (dominant concern gains, smallest loses) |

### Step 2 — Weight Derivation (no expert tuning)

```
r_raw = F × 2        (fragility heavily penalizes risk)
d_raw = U × 3        (urgency heavily penalizes distance)
e_raw = W × 2        (payload weight penalizes energy)

w_risk     = r_raw / (r_raw + d_raw + e_raw)
w_distance = d_raw / (r_raw + d_raw + e_raw)
w_energy   = e_raw / (r_raw + d_raw + e_raw)
```

Priority sharpening (`P ≥ 4`, since 2026-10-29): `w_k ← w_k^γ / Σ_j w_j^γ`, γ = `config.PRIORITY_SHARPEN_GAMMA` = 1.07. `P < 4`: weights untouched. γ chosen so emergency_medicine (F1 W1 U3 P5) keeps w_distance ≈ 0.714 (old formula 0.712).
- History: flat additive score bonus tried first, rejected (shifts all scores equally, never moves argmax). Then `w_max += 0.1 × w_max`, renormalise (Review 2 / Phase 1 reports describe this one). Replaced: picks objective by "largest weight" → switches at ties (F=1 W=3: U=1 raw 2,3,6 boosts energy; U=2 raw 2,6,6 tie → distance) → energy:risk 3.3 → 3.0, not proportional → 6 real-area U-monotonicity violations (U 1→2 picked route +2 cm longer; thiruvanmiyur 6 km far, guindy long sw + ne).
- Why sharpening fixes it: power map on all weights, no switch. One tag changes one raw weight → ratio of other two unchanged → argmax monotonic in F / W / U.
- Alternatives simulated on 72 real fronts × 225 tags (16,200 picks): skip boost at ties = 6 violations left (still switches boost → none); always boost distance = 0, but 2.1% picks change + fragile high-priority boosts distance not risk; drop boost = 0, but P never matters; sharpen = 0, fewest picks changed (1.2%). Preset picks unchanged in all variants (only emergency_medicine has P ≥ 4).

### Step 3 — Utility Scoring

Per Pareto point `p_i`, normalized objectives `(d̃, ẽ, r̃)`:

```
score(pᵢ) = w_distance × (1 − d̃ᵢ) + w_energy × (1 − ẽᵢ) + w_risk × (1 − r̃ᵢ)
```

- `d̃ = (d − d_min) / (d_max − d_min)` (0 = shortest)
- `ẽ = (e − e_min) / (e_max − e_min)` (0 = least energy)
- `r̃ = (r − r_min) / (r_max − r_min)` (0 = lowest risk)

**Selected route = `argmax(score)` over full front.**

### Why This Answers Panel ("no use if you just pick extreme points")

| Preset | F | W | U | w_risk | w_dist | w_energy | Expected Pick |
|---|---|---|---|---|---|---|---|
| Fragile medical sample | 5 | 1 | 1 | 0.667 | 0.200 | 0.133 | long, low-risk, NOT extreme lowest-risk |
| Emergency medicine | 1 | 1 | 3 | 0.144 | 0.712 | 0.144 | shortest distance (extreme — correct here) |
| Disaster relief | 1 | 3 | 1 | 0.182 | 0.273 | 0.545 | near-lowest energy, non-extreme, distinct from emergency |
| Mixed cargo | 3 | 2 | 2 | 0.375 | 0.375 | 0.250 | middle, balanced |

Only emergency medicine picks extreme, correct for it. Others pick intermediate points single-objective A* and MOPSO cannot find.

**Key sentence:** "Tier 2 does not pick a priority — it picks a point. Payload metadata derives weights, weights score every Pareto point via utility function, argmax selects a route no single-objective baseline produces for a mixed payload."

## Dataset and Benchmarking

### Datasets

- **Synthetic:** `AirspaceGraphBuilder._build_synthetic_graph` (seeded terrain + obstacles, `obstacle_density` real since defect 5 fix). Runner `run_benchmarks.py` → `Implementation/outputs/benchmarks/`.
- **Real Chennai areas (2026-10-28):** `LatticeAirspaceBuilder` 200 m lattice, 6 km box, cached OSM (buildings / restricted / water / landuse, `cache/osm_{lat:.4f}_{lon:.4f}_4500.gpkg`) + OpenTopography DEM + roads (display only). Runner `run_real_benchmarks.py` → `Implementation/outputs/benchmarks_real/`. `--prepare` = network fetch + guard (area rejected if buildings = 0 or DEM provider flat); main run offline from caches → reproducible. Per-case JSON resume in `outputs/benchmarks_real/cases/` (git-ignored, `--force` redo). Areas in `config.BENCHMARK_AREAS`.
- Edge costs: **distance** (3-D geodesic), **energy** (wind-aware, grade-aware, payload-mass-aware proxy; battery constants PLACEHOLDER), **risk** (11-component weighted score, 0–1, cumulative exposure).
- Other papers' datasets unavailable (custom/proprietary/unreleased: Chokkalingam, Datsko, Ntakolia).

### Synthetic scenarios

S1/S2/S3 (~50/200/500 nodes) × obstacle density 5/20/40% = 9 scenarios (`S1_50_d05` … `S3_500_d40`). Report scale: MOPSO 30 reps × swarm 100 × 200 iters, parallel processes (`--workers`, default cpu − 1).

| Scenario | NAMOA* front | MOPSO run HV ratio mean |
|---|---|---|
| S1 d05/d20/d40 | 5 / 1 / 1 | 1.00 / 0.98 / 1.00 |
| S2 d05/d20/d40 | 5 / 3 / 1 | 1.00 / 1.00 / 1.00 |
| S3 d05/d20/d40 | 6 / 7 / 28 | 0.98 (std 0.008) / 1.00 / 1.00 |

- Synthetic fronts small (1–28) → MOPSO at report scale recovers them ~fully. Synthetic graphs = sanity check, not the discriminating benchmark. Real areas = main evidence.
- NAMOA* untruncated everywhere, IGD = 0, I_ε+ = 0. MOPSO run time 25–457 s mean per scenario (S3 ≈ 370–460 s) vs NAMOA* ≤ 0.18 s (clean rerun 2026-10-29, machine kept awake; 2026-10-28 run gave 27–460 s). An earlier 2026-10-29 run had inflated wall times (S3_500_d05 2764 s) from machine sleep/load → discarded.
- Tier 2 sweep (sharpening): 2025 rows, 21 distinct picks, 773 non-extreme (old bonus: 771), 0 monotonicity violations, latency median 0.012 ms.

### Real-area benchmark

| id | Character | Nodes | Buildings | NFZ nodes | Ground (m) | NAMOA* front median | NAMOA* time median (s) |
|---|---|---|---|---|---|---|---|
| thiruvanmiyur | coastal mixed residential | 891 | 30976 | 5 | −3.2–21.8 | 27 | 0.42 |
| t_nagar | dense commercial core | 889 | 73040 | 11 | 0.5–23.3 | 29.5 | 0.18 |
| guindy | park / IIT / NFZ-heavy | 781 | 75540 | 114 | 1.0–58.9 | 10 | 0.03 |
| anna_nagar | planned grid residential | 891 | 81532 | 9 | 4.3–23.0 | 12 | 0.14 |
| velachery | lake / wetland | 804 | 59503 | 91 | 0.6–23.1 | 18 | 0.24 |
| sholinganallur | OMR IT parks, tall + sparse | 786 | 20850 | 114 | −0.5–17.3 | 42 | 0.75 |

- Cases: 6 areas × 3 winds (`calm` 0, `sw_monsoon` 25 km/h from 225°, `ne_monsoon` 25 km/h from 45°) × 3 OD bands (short 1.5–2.5 km, medium 3–4 km, long ≥ 5 km; same seeded pairs across winds + methods; both endpoints on land via `land_nodes` = not in OSM water / coastline sea) = 54 + scaling (box 2/4/6 km, `sw_monsoon`, farthest pair) = 72 runs total.
- Budget run: medium default MOPSO 10 × 50 × 100, `max_explored` 300k. `--report-scale` = 30 × 100 × 200 (real areas done 2026-12-14, see below). `--smoke` tiny.
- Land-only fix (2026-10-28): first run drew endpoints from any SCC node → Thiruvanmiyur sea (292 / 891 nodes wet) = all 9 main cases + 2 scaling had an endpoint at sea; guindy long (river), velachery 4 km far, sholinganallur 2/4/6 km far (marsh) too. 18 cases rerun; numbers below = after fix.
- Key numbers: 0 NAMOA* truncated; NAMOA* HV ≥ every MOPSO run in 54/54 cases; NAMOA* HV ratio 1.0, IGD = I_ε+ = 0. MOPSO pooled HV ratio mean 0.9985, per-run 0.9952 (min 0.752), per-run IGD+ mean 0.0026. NAMOA* front median 22.5.
- Runtime: NAMOA* median 0.20 s vs MOPSO 77.5 s per run (~390×). Tier 2 latency median 0.035 ms.
- Plan B runs (2026-12-14, Dec 2026 OSM from Geofabrik PBF; roads + DEM still Oct caches; Oct gpkg kept in `cache/osm_2026-10/`). Main 54 cases (`outputs/comparison/comparison.md`), oct_medium / dec_medium / dec_full: NAMOA* front median 22.5 / 28 / 28 (map effect: thiruvanmiyur 26 → 32); MOPSO per-run HV ratio 0.9952 / 0.9949 / 0.9977, per-run ref share 62.9 / 61.5 / 69.0 %; pooled HV ratio 0.9985 / 0.9981 / 0.9991, pooled ref share 73.7 / 72.4 / 82.5 %; MOPSO run median 79.6 / 82.9 / 515.8 s; Tier 2 non-extreme 85.2 / 81.5 / 81.5 %; 0 monotonicity violations all. All 3 runs: 0 NAMOA* truncated, NAMOA* HV ratio 1, IGD = IGD+ = I_ε+ = 0. Full budget still misses ~17 % of NAMOA* routes pooled → claim holds. Synthetic medium vs full (9 scen mean): per-run HV ratio 0.9953 vs 0.9958, pooled ref share 86.6 vs 88.9 %; full = old `benchmarks/` exactly (seeded). Wall time full real ≈ 14 h on 23 workers (guindy pilot 2.4 h + rest; one stop at 56/72, resumed from per-case cache).
- Report switched to full-budget run 2026-12-14: `make_figures.py` defaults = `benchmarks_full` + `benchmarks_real_full` → `figures/`, `tables/`; per-budget folders `full_budget/`, `medium_budget/` removed. Text: "ten runs" → `\RealReps`, long trips MOPSO ≈ two thirds (was half), calm-in-wind HV 98.5 %. Fixed `make_figures.py` REPO path (`parents[3]`, broke at Sem_8 move). 3-D `guindy_cells.png` re-rendered from Dec cache into both new run dirs.
- Tier 2: non-extreme share 0.76, distinct routes per case mean 2.19, same path as weighted-sum A* (same weights) 0.69 → Tier 2 reproduces tuned weighted result w/o re-search most of the time.
- Tier 2 monotonicity: 0 violations (2026-10-29, priority sharpening). Old `+0.1 × w_max` formula gave 6 (U 1→2 at P ≥ 4 picked route +2 cm longer; cause + fix in § Step 2). Cached cases refreshed via `refresh_tier2` (case `tier2_formula` id ≠ current → Tier 2 tables, weighted A* rows, picks, risk shares recomputed from stored NAMOA* front; NAMOA*/MOPSO kept; full re-run only if new weighted routes change the reference front — 0 / 72 did). Preset-level shares unchanged (non-extreme 0.76, same-as-weighted 0.69).
- Wind robustness (calm NAMOA* front re-costed on windy graph, share still non-dominated, sw / ne): thiruvanmiyur 0.46/0.46, t_nagar 0.50/0.51, guindy 0.41/0.47, anna_nagar 0.30/0.62, velachery 0.69/0.72, sholinganallur 0.34/0.35; mean 0.48. → calm front not reusable under monsoon wind; supports ParetoStore weather-drift refresh. Wind raises min front energy ~8–21% vs calm.

### Baselines

- Now (2026-12-19): EMOA*, LTMOA*, T-MDA (exact); Tuned MOPSO, pymoo MOPSO-CD (seeded, per-run rows + `<mopso>_pooled` row)
- Until 2026-12-19 (all results quoted in reports so far): single-objective A* ×3, weighted-sum A* per preset, compact MOPSO (`mopso_pooled`)

### Metrics (`module5_evaluation.py`)

- Reference front = tolerance-aware (`weakly_dominates`, tol 1e-9) non-dominated union of all methods + runs, per case. Normalized objective space; HV ref point = nadir + 10%.
- HV, HV ratio, IGD, IGD+ (Pareto-compliant), GD, additive ε (I_ε+), reference share, spread Δ, diversity extent, Zitzler coverage C.
- Per-run MOPSO mean ± std (`evaluate_runs`, `summarize_runs`) scored vs same reference.
- `front_robustness` (calm front under wind), `amortization_rows` (Tier 1 once + Tier 2 per mission vs re-search), `area_profile`, `risk_component_shares`, grouped `monotonicity_violations`.
- Tier 2 evidence: selected objective ranks, point type, non-extreme picks, latency. Avoid fake "accuracy" labels.

### Figures

- Synthetic (`outputs/benchmarks/`): `benchmark_{hv,igd,igd_plus,epsilon,spread,front_size,runtime}.png`, `benchmark_fronts_2d.png`, `benchmark_fronts_3d.png` (3-D front per scenario, all methods), `benchmark_graphs.png` (terrain + obstacle term per edge + NAMOA* front + preset picks).
- Real (`outputs/benchmarks_real/`): `real_{hv,igd,igd_plus,epsilon,spread,front_size,runtime}.png`, `real_scaling_runtime.png`, `real_wind_sensitivity.png`, `real_tier2.png`, `real_amortization.png`, `real_fronts_2d.png`, `real_fronts_3d.png`, `real_area_maps.png` (edge ρ + roads + front + picks), `real_terrain_maps.png` (DEM + buildings + water + restricted + roads + nodes + front + picks).
- 3-D airspace per area (`outputs/benchmarks_real/airspace_3d/<id>_{world,cells}.png`, from `plot_airspace_3d.py --offline --lat --lon`): world = 2 km window OSM buildings + roads on DEM; cells = 6 km lattice bars (`bldg_h_m`) + flight surface. Note: `plot_airspace_3d` lattice skips restricted-zone removal (900 nodes) → display only, not the benchmark graph.

## Objectives

### Project

1. **Tier 1:** MO A*/Dijkstra, precompute + store well-distributed Pareto set (distance, energy, risk) per region; periodic refresh, reuse across missions.
2. **Tier 2:** payload metadata interpreter, four tags → one Pareto point, no weight re-tuning.
3. **Ground-station dashboard:** tag entered once → `QGC WPL 110` mission file exported. NiceGUI version (2026-12-15) replaces Tkinter: `.plan` written into QGC Daily Missions folder (checked: TAKEOFF, speed, 11 wp, LAND). Open in QGC GUI + live upload to SITL/radio not yet verified.
4. **Simulation validation:** Gazebo + ArduPilot SITL city flight of Tier 2 pick; measure cross-track error, clearance, landing offset. Done in WSL Gazebo 2026-10-19 on thiru_demo (real OSM/DEM): xtrack RMSE 0.22 m, landing offset 0.5 m, 0 roof violations. Single preset so far; multi-preset / wind cases pending.
5. **Hardware validation:** quadcopter outdoor flights; measure route adherence + end-to-end latency (tag → mission execution).

### Research

1. Formulate MO UAV routing as Pareto front precomputation over airspace graph; distinguish deterministic graph-search from stochastic population methods.
2. Payload metadata schema + principled mapping from mission context (fragility, urgency, weight) → Pareto point, no expert tuning.
3. Benchmark Tier 1 vs single-objective A* and MOPSO: hypervolume, Pareto spread.
4. Quantify Tier 2 selection accuracy across mission types.
5. **Novelty:** payload metadata as sole input to Pareto point selection, replacing context-blind entropy/diversity criteria; deterministic front refreshed periodically, reused across missions.

## Feasibility

| Component | Tool |
|---|---|
| Graph search | Python, NetworkX |
| Objectives | NumPy |
| Visualization | Matplotlib |
| Mission upload | ArduPilot / Mission Planner |
| Ground-to-UAV comms | MAVLink |
| Dashboard | NiceGUI (browser or `--native` desktop window via pywebview, Leaflet map) |

- Hardware: Pixhawk quadcopter, F450 frame, 433 MHz telemetry radio, servo payload release (Pixhawk AUX). RPi 5 dropped (plan D): Tier 2 negligible, laptop ground station uploads mission over radio. Saves ~100 g + cost.
- Compute: Tier 1 on laptop, no GPU/cloud. Tier 2 negligible.
- Risk mitigation: validate + benchmark in ArduPilot SITL first; flights only confirm.

## Timeline

| Quarter | Period | Activities | Deliverables |
|---|---|---|---|
| Q1 | Jul–Sep | Lit review, problem formalisation, airspace graph design; Tier 1 A*/Dijkstra + unit tests | Lit review report, graph model, Tier 1 impl |
| Q2 | Oct–Nov | Tier 1 Pareto construction, normalisation, storage; Tier 2 tag schema + selection mapping | Pareto module, normalisation scheme, tag schema, selection mapping |
| Q3 | Dec–Jan | Dashboard + mission file generator; integration + SITL validation; A*/MOPSO baseline comparison | Dashboard, mission generator, SITL integration, benchmark results |
| Q4 | Feb–Mar | Outdoor flight tests, end-to-end measurement; analysis, final report | Flight data, performance measurements, final thesis |

Current plan (post Review 1 query): core built by Review 2 (Oct). Oct–Dec = benchmark/evaluate/improve cycles ∥ sim fidelity. Phase 1 report Dec. Phase 2 hardware (Pixhawk + laptop ground station, outdoor flights) Jan–Mar unchanged.

## Review 0 — Panel Comments

**Verbatim:**
1. No correlation.
2. Criteria are not considered to map together.
3. Application of Pareto needs some rethinking.
4. Correlation between Tier 1 and Tier 2 factors, since there are more than 2 objectives and complexity only in Tier 2.

**Verbal:** no connection between Tier 1 factors (distance, energy, risk) and Tier 2 factors (fragility, temperature sensitivity, urgency). Told Tier 2 is rule-based (shortest for emergency, lowest-risk for fragile) → "there is no use if you just choose the extreme points."

**Resolutions:**
1. *No correlation* → explicit algebraic mapping: `F`→`w_risk`, `W`→`w_energy`, `U`→`w_distance`. `w_risk = (F×2)/(F×2 + U×3 + W×2)` etc. links every Tier 2 input to every Tier 1 objective.
2. *Criteria don't map together* → same formula. Continuous, not lookup/rule. Each weight depends on all three raw scores; one tag change shifts all three weights.
3. *Pareto rethink* → utility scoring over full front replaces extreme-point selection. `argmax` can be any point. Mixed payloads pick intermediate points single-objective A* cannot produce.
4. *Complexity only in Tier 2* → Tier 1 = MO graph-search complexity; Tier 2 = metadata→weight mapping + full-front scoring, uses all three objectives. Neither tier reducible to single-objective.

## Review 1 — Panel Query

**Gist (not verbatim; exact words not recorded):** complexity not high enough → Phase 1 time till December not justified.

**Answer (report Ch 2, only place allowed to talk history "Review I vs now"):**
1. *Complexity* → raised via (a) better node choosing for airspace graph: 3-D lattice (200 m, 6 km box, 900 candidates), node rule = DEM ground + tallest bldg in cell → AGL = max(60, bldg+15), block > 120 m AGL, drop nodes in NFZ; edges: 8-neighbour both dirs, drop NFZ-crossing segments, optional clearance `edge_filter`, keep largest SCC, 25 m sampling → 7 static terms (~6,800 edges, ~75k samples, ~375k STRtree queries per build). (b) flight risk from wind speed + direction: 80 m wind (else 10 m × (h/10)^0.25), forward-azimuth bearing, HW/CW per edge → energy + crosswind/gust/turbulence risk, weather gate; edge costs directional. Knock-on: NAMOA* label table, `ParetoStore` drift refresh, Tier 2 battery + HOLD, Gazebo/SITL. Table R1-vs-R2 in report.
2. *Time till Dec* → remaining work = iterative: benchmark → evaluate → improve cycle (4 graphs × 9 wind cases = 36 cases; MOPSO 100×200×30 = 600k particle updates/case, ~21.6 M/pass; 225-tag sweep × 4 pickers) + sim fidelity (live-OSM Gazebo world, RTF ≥ 0.8, wind in Gazebo, battery calib, repeat flights per preset). First pass already exposed defects 4–7 below → each fix = full re-run.
3. Panel wanted complexity "puffed up": done with real numbers only. Never invent figures.

## Review 2 Report

**Files:** `Sem_7/Review_2/Report/` = `BID_REPORT_28.tex` (source of truth; edit directly), `ssnreview.cls` (Review 1 copy: has `L`/`Y` col types + microtype), `references.bib` (Review 1 set + r17–r24), `.latexmkrc`, `figures/` (`benchmark_hv.png`, `benchmark_runtime.png`, `edge_risk_maps.png`, `osm_module4_routes_on_graph.png` copied from `Implementation/outputs/`; `wind_direction_sweep.png` new). `Sem_7/Review_2/diagrams/` = PlantUML `*.puml` + `.png`: `arch`, `module1_pipeline`, `node_selection`, `wind_model`, `tier1`, `store`, `tier2`, `eval_cycle`, `simulation`, `mission_sequence`, `classes`; plus `methodology.pptx` + `.png` (Review 1 methodology diagram, text updated). `graphicspath = {../diagrams/}{figures/}`. Render puml: `java -jar plantuml.jar X.puml` (needs graphviz for component/class).

**Chapters:** Abstract (R1 verbatim + keywords) · 1 Intro (R1 verbatim: Background, Motivation, Related Work + Research Gap as sections, Objectives, Scope) · 2 First Review Q&A · 3 Problem Statement (R1 verbatim + weather dependence + I/O/criteria table) · 4 Methodology (Fig 4.1 methodology diagram, arch, 7 modules w/ subtopics: M1 graph builder, M2 NAMOA* + store, M3 baselines, M4 Tier 2, M5 eval, M6 export + dashboard, M7 sim) · 5 Implementation (tools, files, classes, per-module impl, params, 2 listings, tests table) · 6 Results (bench, wind, ablation, Tier 2, SITL, comparison, next steps) · References.

**Rules (user, keep):**
- Outside Ch 2: describe system as it is now. No "since Review I", "earlier version", "was fixed", "Review II version".
- Never name example area (Thiruvanmiyur/Chennai). Say "lattice", "real-region lattice", "example region".
- No revised Phase 1 plan / Gantt section (removed on request).
- R1 content reused verbatim; new text humanized (no em dashes, no AI vocab, sentence case subsections, Title Case chapters/sections like R1). Ran ai-writing-detection: clean.
- `\flowchapter` ungrouped (`\let\origclearpage\clearpage\let\clearpage\relax\chapter{#1}\let\clearpage\origclearpage`). Grouped form → `\label` after it gets wrong number ("Chapter 2.2.2"). Review 1 still grouped → its chapter refs likely wrong; left (frozen).
- Build: `latexmk -pdf BID_REPORT_28.tex` in dir, then `latexmk -c`. Last build: 0 overfull, 0 undefined.

**Key numbers in report (keep consistent):**
- First-pass bench (MOPSO reduced 24/30/2): NAMOA* IGD 0 all; S2 HV 1.2065 vs MOPSO 1.2061; S3 front 115 (MOPSO 38), HV 1.1235 vs 1.1146, Δ 0.666 vs 0.814, runtime 33.8 s vs 4.3 s.
- Wind exp (S2 seed 202, 196 nodes, 25 km/h, gust 35, scratch script not committed): calm front 36 → 6–14 (8 dirs) / 6–15 (15° sweep); min ε 24.58 SW – 31.34 NE (27.5%; 31.60 max in sweep, 28.5%); opposite dirs same min ρ, diff ε; distinct preset picks 4 → 2. Flat 3 km lattice, E25: ε/d E-bound 1.278 vs W-bound 1.000 (27.8%); ρ_edge N–S 0.225 vs E–W 0.038 (gust only).
- Ablation (fixture layers, 30 km/h from 225°): front all 196 / no_wind 205 / no_terrain 56 / no_buildings 190; mean ρ 0.199 vs 0.061 no wind; min ε −11% no wind.
- Tier 2 S3: fragile ranks d91/ε81/ρ25 non-extreme; emergency d22 (1.9% longer than shortest) non-extreme; disaster min-energy; mixed non-extreme; 4 distinct routes; latency < 0.15 ms.
- SITL: RMSE 0.11–0.13 m, landing ≤ 0.02 m.

**Open checks before submit:** new refs r17–r24 typed from memory (verify); comparison table "Not reported" for wind in r1/r3/r10 unverified; `methodology.pptx` previewed in LibreOffice only → check wrap in PowerPoint (boxes 2.2, 2.4, SITL); panel query paraphrased.

**Methodology diagram edits (vs Review 1 pptx):** Tier 2 subtitle "rule lookup" → "sub-second utility scoring" (rule lookup contradicts formula); airspace graph = 3-D lattice w/ node filter; 2.1 wind-aware costs, 11 risk terms; 2.2 NAMOA*; 2.3 label dominance + g+h; 2.4 hash + drift refresh; 3.4 battery-feasible argmax + HOLD; Gazebo SITL; eval "Selection Accuracy" → "Selection Evidence"; baselines + weighted-sum A*; scenarios + real-region lattice × 9 wind.

## Final Abstract (submitted in BID_28.docx, frozen)

UAV systems for medical and emergency last-mile delivery must balance conflicting objectives: shorter routes carry higher flight risk, low-risk corridors drain more battery, energy-efficient paths rarely fastest. No single fixed trade-off serves all payloads, yet existing planners apply the same weights to every mission.

Existing multi-objective planners (entropy-based, diversity-driven, crowding-distance Pareto selection) encode weights as fixed scalar before search. Fragility class, temperature sensitivity, delivery urgency have no influence on chosen route. Payload changes → operators re-tune weights manually and re-run planner, unworkable in field.

Proposes Payload-Aware Two-Tier UAV Route Planning: separates Pareto front construction from route selection, with explicit algebraic bridge between Tier 1 objectives and Tier 2 payload metadata.

Tier 1: multi-objective A*/Dijkstra over OSM airspace graph → Pareto set across distance, energy, risk. Tier 2: reads four operator tags, derives weights via fixed formula (fragility scales w_risk, urgency scales w_distance, temperature sensitivity scales w_energy), scores every Pareto point via utility function, argmax = mission route. Evaluation: programmatically generated graphs at 50/200/500 nodes vs single-objective A* and MOPSO, metrics hypervolume, Pareto spread, Tier 2 selection accuracy. Hardware: Pixhawk quadcopter, ArduPilot SITL then outdoor flights.

Experiments quantify Tier 1 hypervolume/spread gains over both baselines, test whether metadata-derived utility scoring selects non-extreme Pareto points for mixed-priority payloads that neither A* nor MOPSO produce.

Principal contribution: formula-driven mapping from payload metadata to objective weights, linking mission context to Pareto point selection without expert intervention. Replaces context-blind diversity criteria; front computed once, reused across mission types without planner re-run.

## Technical Decisions Log

| Decision | Rationale |
|---|---|
| Deterministic A*/Dijkstra Tier 1 (not NSGA-II/MOPSO) | Reproducible, precomputable, no stochastic variance |
| Utility scoring over full front (not extreme picks) | Non-extreme picks for mixed payloads; answers panel |
| Four-tag schema (fragility, weight, urgency, priority) | Maps to three objectives; priority sharpens weights toward dominant concern; covers all three mission types |
| OSM airspace graph | Reproducible, public; real geography + controlled benchmarks |
| ArduPilot SITL before real flight | Validate before hardware risk; sim = primary eval, flights = confirmation |
| Gazebo Harmonic + ArduPilot SITL city sim (`Simulation/`) | 3-D buildings/terrain check flyability, not just graph math. Planner code imported, not copied. |
| Airspace = lattice, not road graph | UAV not road-bound. Roads only visual + population-exposure layer. Abstract still says "OSM airspace graph": OSM = data source, graph = lattice. |
| Hard clearance filter before NAMOA* (`route_clearance.py`) | Roof +15 m (5 m buffer), terrain +15 m, 120 m AGL. Waypoints never raised after selection. Infeasible → "NO FEASIBLE MISSION". |
| Mission frame 3 = AMSL − home AMSL | `agl_m` wrong over varying terrain (audit defect). Sim mission = TAKEOFF → route → LAND, no unvalidated RTL. |
| Bundle hash ties planner, front, mission, world | Runner refuses to fly on mismatch. Stops stale-data flights. |
| Env/API keys via `.env`, loaded in entry scripts only | Tests stay keyless/offline. Real env wins. |
| Multi-endpoint Overpass w/ identifying User-Agent, cache first, optional local PBF | Public endpoints flaky. Order: gpkg cache → local PBF → Overpass → fixtures → empty. Online all-empty → error (`--allow-empty` to continue). |
| No GPU/cloud | Tier 1 on laptop, Tier 2 instant; field-deployable |
| Direction-resolved wind (HW/CW per edge), tailwind no credit | Direction alone swings energy ~28% at fixed speed; ε ≥ d keeps heuristic admissible |
| Tier 2 "evidence" (ranks, alignment score, sweep, monotonicity), never "accuracy" | No ground-truth route label; alignment rank-based, independent of utility |
| Report never names example region | Region = example; method region-agnostic |

## Novelty Statement (Final)

Formula-driven mapping from payload metadata to objective weights: fragility class scales w_risk, urgency scales w_distance, payload weight class scales w_energy. Links mission context to Pareto point selection, replacing context-blind diversity criteria with direct algebraic link from payload description to route choice. Front refreshed periodically, reused across mission types in window, no per-mission planner re-run.

---

*Compiled from Review 0 presentation (FYP_B27.pdf), BID_28.docx abstract, panel session, Review 1 deliverables, Implementation audit 2026-10-06, Simulation README, Review 2 report build. Last updated: 2026-10-07.*

*Post-Review-0 lit change: Datsko (2024), Ntakolia (2023) dropped from `BID_REPORT_28.tex`; Tsoutsouras `r10` + Ren `r3` added beside Chokkalingam `r1`. Real-world evidence + Gap 1/2/3 added to Background/Related Work. Reflected above.*

*Frozen abstract "temperature sensitivity" → "payload weight class" (tag `W`, 1–3) post-submission: temperature no provable link to energy; heavier payload raises hover/lift power. Use `W` everywhere, never `T`.*

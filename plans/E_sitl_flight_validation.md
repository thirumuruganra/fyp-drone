# Plan E: flight-stack validation in SITL (no hardware)

**Status: OPEN 2026-12-17.** Nothing run yet. Question answered: does ArduPilot fly the planner's missions safely, also when things fail?

## Facts (what exists)

- One Gazebo flight (`thiru_demo`, fragile_medical, 2026-10-19): landed, xtrack RMSE 0.22 m, 0 violations. Built-in `quad` SITL runs: xtrack RMSE 0.11–0.13 m. One flight per setup = anecdote, not evidence.
- `thiru_demo` has one destination pad about 450 m from the depot. Benchmark routes are 1–6 km, so the flown missions are much shorter than the evaluated ones.
- Tools: `run_sim_mission.py` (`--all-presets`, `--wind-override`, `--dest-index`), `sitl_mission_runner.py` (upload, read-back, AUTO, land), `evaluate_gazebo_run.py` (several run dirs → `runs/summary.csv`, `--track mavlink` without Gazebo), `sitl_wind_sweep.py step` (second pymavlink client on tcp:5763 changes `SIM_*` params at set times during the flight).
- With the built-in `quad` model, buildings are not physical: a collision is not simulated. The evaluator checks the flown track against the bundle geometry instead (roof violations, clearance), which is what matters here.

## E0: confirm parameter names (10 min)

Fault parameter names change between ArduPilot versions. In the SITL build used (4.8.0-dev), run `param show SIM_*` in MAVProxy and record the real names of: RC failure, GPS disable, GPS glitch, motor failure/multiplier, battery voltage, wind. Write them into the table in E2 before any run. The names below are from the ArduPilot SITL docs and forum and are not verified on this build.

## E1: nominal batch (built-in `quad`, faster than real time)

1. Add 3–4 destination pads to a region at about 1, 2 and 4 km from the depot (`launch_simulation.py --depot … --dest … --box-m …` builds a new region). Check each with the route clearance check. `thiru_1500` failed this before, so pick land pads with open ground.
2. Matrix: pads × 4 presets × 3 wind cases (`config.BENCHMARK_WIND_CASES`: calm, sw_monsoon, ne_monsoon; same wind into the planner via `--wind-override` and into SITL via `SIM_WIND_SPD/DIR`, turbulence 0.3 × speed as in the sweep) × 3 repeats. About 100–150 flights.
3. Run SITL with `--speedup` (e.g. 5) and `--model quad`. Small batch loop over `run_sim_mission.py` → `sitl_mission_runner.py` → `evaluate_gazebo_run.py --track mavlink`. Only new code: the loop script (shell or about 40 lines of Python).
4. Pass criteria per flight (all from `metrics.json`): `completed` true, `roof_violations` 0, restricted-zone incursions 0, xtrack p95 < `SIM_EDGE_BUFFER_M`, landing offset < `SIM_LAND_TOL_M` (3 m).
5. Report: pass rate, and mean/p95/max of xtrack, vertical error and landing offset per wind case. Worst flight shown as a figure.

## E2: fault injection

Use the `sitl_wind_sweep.py step` mechanism (a second client sets a param at a time offset). Change only enough to take any `NAME VALUE` at a time offset. Inject mid-cruise, at about 50 % of the route. One flight per fault × 2 routes (short, long) × calm + sw_monsoon.

| Fault | SITL param (confirm in E0) | Expected response (set the failsafe first) | Pass |
|---|---|---|---|
| RC loss | `SIM_RC_FAIL 1` | `FS_THR_ENABLE` → RTL (or SmartRTL) | returns and lands, 0 roof violations |
| GPS loss | `SIM_GPS1_ENABLE 0` (older builds: `SIM_GPS_DISABLE 1`) | EKF failsafe → LAND / ALTHOLD | descends without drift into a building footprint |
| GPS glitch | `SIM_GPS_GLITCH_X/Y` (forum reports it may not trigger failsafe) | EKF rejects, or failsafe | record what happens; no pass/fail claim |
| Low battery | `SIM_BATT_VOLTAGE` below `BATT_LOW_VOLT`, then `BATT_CRT_VOLT` | `BATT_FS_LOW_ACT` RTL, `BATT_FS_CRT_ACT` LAND | action fires at the threshold |
| Weak motor | `SIM_ENGINE_MUL` 0.7 on one motor (`SIM_ENGINE_FAIL` selects it) | keeps flying, larger tilt | completes or lands under control |
| Geofence breach | fence slightly inside the route | `FENCE_ACTION` RTL | stops at the fence |

The important check is the **return path**. Plain RTL climbs to `RTL_ALT` and flies straight home, which can cross buildings or a restricted zone the planner avoided. For each RTL case, run the evaluator on the return leg too. Expected finding: plain RTL is only safe if `RTL_ALT` ≥ tallest roof in the region + margin. If it fails, set SmartRTL (`FS_*` action = SmartRTL, retraces the flown path) and re-run. Put the chosen failsafe settings into `gazebo/sitl_overrides.parm` and later into the real drone's params (Plan D H1).

## E3: gust limit (finish Plan A gust 1)

1. Hover-hold per step instead of a moving mission (LOITER at one point), so wind steps are not confused with climb and acceleration.
2. Speeds 0–14 m/s in 2 m/s steps, 30 s per step, wind from 4 directions, 3 repeats each.
3. Per step: max position error from the hold point and max tilt. Limit speed = first step where error > `SIM_EDGE_BUFFER_M` or tilt > 25°.
4. Repeat on the moving mission (existing `step`) as a second view.
5. Find published wind limits for F450-class drones (Plan A gust 2). Set `NO_GO_GUST_KMH` = lower of (SITL limit, published) × 0.7. Record the source for each number in `config.py`.
6. Limitation to state: SITL `quad` dynamics ≠ F450. After the drone is weighed (Plan D H1), set the SITL frame mass to match and re-run once.

## E4: ground-station import check (closes open item)

1. Export one mission per preset: `.waypoints` from `Implementation/mission_export.py` and `.plan` from `Simulation/`.
2. Open each in Windows QGroundControl and in Mission Planner. Connect to SITL, upload, download again.
3. Compare item by item against the file: count, command, frame 3, altitude (±0.1 m), lat/lon (±1e-7°). `sitl_mission_runner.py` already does this for pymavlink; this step checks the GCS tools an operator would use.
4. Fly one uploaded from QGC. Screenshot for the report.

## E5: Gazebo spot checks

Gazebo runs slowly (RTF 0.69), so fly 4–6 representative E1 cases in Gazebo (each preset, one windy) and confirm metrics match the `quad` batch within noise. This shows the batch is not an artefact of the simpler model.

## E6: decision latency

Time from tags entered to mission uploaded and read back (Tier 2 + export + upload), over SITL TCP, 20 runs. Gives the software part of the latency number. The radio part comes from Plan D H2.

## Deliverables

`Simulation/runs/validation/` (git-ignored runs) + a committed `summary.csv` and `summary.md` (pass rate, metric table, fault table filled, gust limit). Update the project context status and open defect 7 (gust).

## Limits to state in the report

SITL physics is not the F450. No GPS multipath or urban signal loss model. Building collisions are checked geometrically, not simulated. Wind is uniform with simple turbulence, no building wake.

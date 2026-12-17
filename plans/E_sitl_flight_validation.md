# Plan E: flight-stack validation in SITL (no hardware)

**Status (2026-12-18): E0-E3 and E6 run, E4 and E5 partly. E4 GUI steps are yours.** Everything here ran in WSL on ArduCopter SITL 4.8.0-dev (`9dd2e0f3`). Question answered: ArduPilot flies the planner's missions inside the clearance limits in SITL, and two failsafe settings were wrong. Evidence in `Simulation/validation/summary.md` (+ `summary.csv`, worst-flight figure); raw runs in `Simulation/runs/validation/` (git-ignored).

| Step | Status | Result |
|---|---|---|
| E0 parameter names | done | Names confirmed on this build, table below. Old names `SIM_GPS_DISABLE`, `SIM_GPS_GLITCH_X` do not exist; RTL params are `RTL_ALT_M` (default 15 m), `RTL_SPEED_MS`. |
| E1 nominal batch | done, smaller than planned | New region `val_4km` (6 km box, 200 m lattice, pads about 1.0 / 2.0 / 3.9 km from the depot). 4 presets x 3 winds x 3 pads = 34 cases, which collapse to 16 distinct routes (presets often pick the same route). 16 of 16 flights passed. xtrack p95 0.33-0.56 m, max 1.8 m, vertical max 0.2 m, landing offset under 0.2 m, 0 roof violations, 0 restricted-zone incursions. |
| E1 repeats | not useful | Repeats of one mission in SITL are almost identical (RMSE 0.18 / 0.18 / 0.19 m), so 3 repeats add nothing. One flight per route was used instead. |
| E2 fault injection | done | 64 flights (8 faults, short 1.4 km and long 4.3 km route, calm and 25 km/h). See fault table. |
| E3 gust limit | done | Hover hold, 12 wind directions: tilt reaches 25 deg at 10 m/s (36 km/h) mean wind, hits the 30 deg limit at 12 m/s, position holds until 12 m/s and is lost at 14 m/s (50 km/h) in 4 of 12 directions. Moving mission: cross-wind error 8-9 m at 10 m/s, 64-67 m at 12 m/s. Limit is about 10 m/s (36 km/h) mean wind. |
| E3 published limits | partly | No published wind rating exists for a bare F450 frame. Comparable small commercial quads: DJI Mini 3 Pro 10 m/s, Mini 4 Pro 10.7 m/s, Air 3S / Mavic 3 Pro 12 m/s (manufacturer wind-tunnel figures, heliguy.com knowledge base). Same size of number as SITL. |
| E4 GCS import | automated part done, GUI part open | `.waypoints` and `.plan` files parse back identical to `mission.json`, and upload + read-back through pymavlink shows 0 differences on 4 missions. Open: QGroundControl / Mission Planner clicks (steps below). |
| E5 Gazebo spot checks | partly | See Gazebo section. Calm only (the Gazebo world has no wind). |
| E6 latency | done | 20 runs: tags to mission uploaded and read back 355 ms mean, 385 ms p95. Tier 2 itself 0.8 ms. |

### E0: parameter names (verified on this build)

| Use | Name | Notes |
|---|---|---|
| RC loss | `SIM_RC_FAIL` | 1 = no pulses |
| GPS off | `SIM_GPS1_ENABLE` | 0 = off |
| GPS glitch | `SIM_GPS1_GLTCH_X/Y/Z` | degrees; 0.0005 deg latitude (about 55 m) used |
| Battery | `SIM_BATT_VOLTAGE` | with `BATT_LOW_VOLT`, `BATT_CRT_VOLT`, `BATT_FS_LOW_ACT`, `BATT_FS_CRT_ACT` |
| Weak motor | `SIM_ENGINE_FAIL` (mask of motors) + `SIM_ENGINE_MUL` (thrust scale) | MUL 0 = dead motor, 0.7 used on motor 1 |
| Wind | `SIM_WIND_SPD`, `_DIR` (from), `_TURB`, `_TC` | work with built-in `quad` only |
| Return | `RTL_ALT_M` 15, `FS_THR_ENABLE`, `SRTL_*`, `FENCE_*` | `FS_EKF_ACTION` has no SmartRTL option |

### E2: fault results (details in `summary.md`)

| Fault | ArduPilot defaults | With the new failsafe settings |
|---|---|---|
| RC loss, mid-route and during climb | RTL, lands at the depot (0.3 m), 0 roof violations, 8 of 8 | SmartRTL, same, 8 of 8 |
| Low battery (10.6 V) | nothing happens (no action configured), flight completes | RTL (`rtl` variant) or SmartRTL, lands at the depot, 8 of 8 |
| Critical battery (10.0 V) | nothing happens | LAND in place (`rtl` variant) or SmartRTL (`smartrtl` variant) |
| GPS loss | EKF failsafe LAND in place: 2 of 4 runs landed on a roof (37 and 7 samples inside a building footprint, worst 11.7 m below the roof line). Both were the 25 km/h wind runs, where the vehicle drifts onto buildings while it descends. | not fixable by a setting: SmartRTL needs GPS |
| GPS glitch of 55 m | no failsafe; EKF accepts it; the vehicle flew the mission and landed 55 m from the pad | same |
| Weak motor (70 % on one) | flight completes, normal landing | same |
| Geofence breach | RTL, lands at the depot | SmartRTL |

Plain RTL return path: from any route node of the 16 routes, the straight line home at the current altitude clears every roof by at least 30 m and crosses no restricted zone (analytic check, `sitl_validation_batch.py rtl`). RTL flights also showed 0 violations. Not covered: the tallest tower in the box is 107 m above home (105 m tagged height); a route flown at 60 m that is forced to turn back over it would not clear. `RTL_ALT_M` 15 m is too low for any region with roofs above 15 m, so rely on SmartRTL.

Settings now in `gazebo/sitl_overrides.parm`: `FS_THR_ENABLE 4`, `BATT_FS_LOW_ACT 3`, `BATT_FS_CRT_ACT 4`, `FENCE_ACTION 3`, battery thresholds for a 3S pack. Copy them to the real drone (Plan D H1) and set the battery thresholds from the real pack. The GPS-loss result is an open risk (needs a second GPS, optical flow or an accepted risk statement).

### E3: hover-hold table (12 directions, 30 s per step, turbulence 0.3 x mean)

| Mean wind m/s (km/h) | Max position error m | Max tilt deg |
|---|---|---|
| 0 | 0.01 | 0.2 |
| 4 (14) | 0.18 | 6.9 |
| 8 (29) | 0.30 | 17.5 |
| 10 (36) | 0.37 | 25.3 |
| 12 (43) | 0.58 | 30.0 (limit) |
| 14 (50) | 11.1 | 30.1 |

Proposed `NO_GO_GUST_KMH`: SITL limit about 36 km/h mean wind, published comparable about 36-43 km/h, so 0.7 x 36 = 25 km/h (the placeholder is 45 km/h). Not changed here (`Implementation/config.py` is outside this work). Caveats: SITL `quad` is not an F450 (default `copter.parm` gains and drag, ANGLE_MAX 30 deg), the limit is in mean wind, and a gust is mean plus turbulence. The planner's own 25 km/h benchmark wind sits exactly at the proposed limit.

### E4: manual steps (yours)

1. Start a SITL in WSL: `arducopter -w --model quad --speedup 1 --home 12.9786830,80.2541400,3.816,0 --defaults ~/ardupilot/Tools/autotest/default_params/copter.parm,Simulation/gazebo/sitl_overrides.parm --serial0 udpclient:<windows ip>:14550 --serial1 tcp:5762` (Windows IP: `ip route show default`).
2. Open QGroundControl; it connects on UDP 14550. Plan view: Open `Simulation/missions/<run>/mission.plan`, press Upload. Press Download into a new plan and compare the item list (count 15, TAKEOFF, WAYPOINTs, LAND) and altitudes (relative, same values within 0.1 m).
3. Mission Planner: connect UDP 14550, Plan, Load WP File `mission.waypoints`, Write WPs, then Read WPs and compare the grid with the file.
4. In QGC press Start Mission and take a screenshot of the flown path for the report.
5. Also load the dashboard export (`Implementation/mission_export.py`, ends in RTL, no TAKEOFF item): note that AUTO from the ground needs a takeoff first.

### Gazebo (E5)

`Simulation/gazebo/headless_flight.sh <region> <mission>` flies one mission in Gazebo Harmonic without a GUI (world built for `val_4km`, 16 881 buildings, 30 m terrain mesh). Three calm flights (1.4 km and 2.1 km routes; the 1.4 km one twice, before and after the new failsafe settings): all landed and disarmed within 0.02 m of the pad, 0 roof violations, real-time factor 0.78-0.80. Against the same missions in the built-in `quad` model (both scored on the EKF track): cross-track RMSE 0.08 / 0.09 m and 0.12 / 0.12 m, max 1.2-1.5 vs 1.1-1.3 m, flight time within 4 s, so the batch is not an artefact of the simpler model for these calm cases. Not done: windy Gazebo cases (the world has no wind), the other presets (they pick the same route as the flown one) and the 4 km routes (about 20 minutes each). The Gazebo ground-truth pose log (`gz_pose.csv`) came out empty in server-only mode, so these flights are scored on the MAVLink track.

### What is still open

- E4 GUI steps (above).
- GPS-loss safety (above) and the published-limit search for the real F450 build.
- Repeat E3 and E2 on the weighed F450 once Plan D H1 gives the mass and pack voltage.
- Gazebo with wind: the world has none.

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

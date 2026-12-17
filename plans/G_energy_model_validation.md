# Plan G: energy model against measured flight data (no hardware)

**Status: PARTLY DONE 2026-12-18.** G1, G2, G3 and G5 ran on the CMU M100 data (all offline, `Implementation/energy_validation.py`). G4 needs you to run eCalc by hand (inputs below). Question answered: does the energy proxy and battery check predict real energy use, and how much does payload and wind change it?

| Step | State | Result (M100 data, 186 flights, 558 level cruise legs) |
|---|---|---|
| G1 get and read data | done | 209 flights in `Implementation/cache/cmu_m100/`; M100 take-off mass 3.68 / 3.93 / 4.18 kg, 6S TB48D battery, 5 Hz. Flight 76 is labelled 750 g (paper lists only 0/250/500 g), kept out of the fits |
| G2 fit each term | done | mass exponent k 1.41 (95 % CI 1.31 to 1.51, model 1.5 is inside); BETA_HEAD 0.13 (0.07 to 0.19, model 0.40 is outside); BETA_CROSS 0.05 (0.02 to 0.09, model 0.15 outside); tailwind gives no saving (coefficient +0.08, flight-mean-wind variant +0.02 with CI through 0), so the clamp is fine; lowest Wh/km is at 12 m/s, 10 m/s is 10 % higher |
| G3 hold-out | done, PASS | 70/30 split by flight, 56 test flights: MAPE 2.4 % fitted, 2.9 % current constants, 7.1 % with no mass or wind term. Worst underprediction 8.5 % fitted, 12.0 % current (100 random splits: worst 10.9 % / 14.6 %). The 20 % reserve absorbs up to 25 % (measured/predicted - 1), so it covers all of these |
| G4 F450 scale | partial: you run eCalc | M100 side done: 13.0 Wh/km at 10 m/s = 3.5 Wh/km/kg; hover 472 W = 128 W/kg. Naive scale to 1.5 kg gives about 5.3 Wh/km against `K_CAL_WH_PER_KM` 6.0 (same order). eCalc inputs written below |
| G5 effect on the planner | done | 72 cases x 4 presets: 71 of 288 results already HOLD under the current constants (34 of 72 for W3). Fitted exponent alone: 0 feasible -> HOLD, 6 HOLD -> feasible, 2 picks change. Fitted BETA + exponent with full re-search: 0 -> HOLD, 13 HOLD -> feasible, 2 picks change. `K_CAL` matters far more: K x1.5 sends 73 more results to HOLD, K x2 sends 124 |

What this means: the shape of the model holds on real data (mass, speed, wind direction of effect). The two guessed wind constants are about 3 times too high (safe side). The unknown that can change report conclusions is the absolute scale `K_CAL_WH_PER_KM`, which only eCalc and the Plan D flights can set. Full numbers: `Implementation/outputs/energy_validation/summary.md`.

## Facts (what exists)

The model has two parts:

1. Edge energy proxy (`module1_graph_builder.energy_cost`): ε = d · (1 + |grade| + `BETA_HEAD`·max(0, HW)/`V_CRUISE_KMH` + `BETA_CROSS`·CW/`V_CRUISE_KMH`). `BETA_HEAD` 0.40, `BETA_CROSS` 0.15, `V_CRUISE_KMH` 36. Tailwind gives no benefit (kept so the A* heuristic stays admissible).
2. Battery Wh (`module4_tier2_payload.route_energy_wh`): Wh = `K_CAL_WH_PER_KM` (6.0) × ε × ((m_uav + m_payload) / m_uav)^1.5, with `M_UAV_KG` 1.5, `BATTERY_WH` 74, reserve 20 %, payload 0.25 / 0.5 / 1.0 kg.

None of these numbers is measured. Plan A battery steps wait for the drone, and no datasheet thrust table exists for the exact motor/prop.

## Dataset

Rodrigues et al., "In-flight positional and energy use data set of a DJI Matrice 100 quadcopter for small package delivery", *Scientific Data* 8 (2021), DOI 10.1038/s41597-021-00930-x. Data on figshare, DOI 10.6084/m9.figshare.13814225. 209 flights, 2019, payload 0 / 250 / 500 g, cruise 4–12 m/s, altitude 25–100 m, about 5 Hz GPS, IMU, battery voltage and current, and an onboard ultrasonic anemometer.

Different airframe (M100, heavier than an F450). So use it to test the **shape** of the model (how energy changes with payload, wind and climb), not the absolute Wh/km.

## G1: get and read the data

1. Download from figshare into `Implementation/cache/cmu_m100/` (git-ignored). Read the paper's data description: column names, units, flight IDs, how payload and speed are labelled, the M100's empty mass and battery.
2. Per flight: power = voltage × current, energy = ∫ power dt, ground distance from GPS.
3. Split each flight into phases: take-off/climb, cruise, descent/landing (from altitude and speed). Our model only covers cruise plus grade, so fit on cruise segments and report the take-off + landing energy separately.

## G2: test each term

Use cruise segments (constant commanded speed, at least 20 s).

| Model term | Test | Output |
|---|---|---|
| Mass exponent 1.5 | Mean cruise power per payload group (0 / 250 / 500 g) at the same speed; fit P ∝ m_total^k (log-log) | measured k with CI vs 1.5 |
| Headwind `BETA_HEAD` | Air-relative wind from the anemometer → headwind HW per segment. Fit energy per km ratio vs HW / airspeed | measured β_head vs 0.40 |
| Crosswind `BETA_CROSS` | Same, crosswind component | measured β_cross vs 0.15 |
| Tailwind = no benefit | Energy per km on tailwind segments vs calm | how conservative the clamp is (%) |
| Grade term | Climb / descent segments: extra energy per metre climbed vs the d·|grade| term | measured vs model |
| Speed | Energy per km vs cruise speed | best speed; check `V_CRUISE_KMH` 36 (10 m/s) is sensible |

Fit with plain least squares (`numpy`). No new dependencies.

## G3: hold-out prediction (the headline number)

1. Fit `K_CAL` (as Wh per km of proxy at empty mass) plus whichever terms changed in G2 on 70 % of flights, chosen by flight ID, not by segment.
2. Predict total cruise energy of the other 30 % flights with (a) the current model and constants and (b) the fitted ones.
3. Report MAPE and the worst underprediction. Underprediction is the dangerous direction: the battery check says OK and the drone runs short.
4. Pass (M100): fitted model MAPE < 15 %, and the 20 % reserve covers the worst underprediction. If not, raise `BATTERY_RESERVE` to cover it.

## G4: move it to the F450

1. Keep the **shape** from G2 (exponent, wind terms).
2. Absolute scale for the F450 (`K_CAL`, hover power): use eCalc (xcoptercalc) with the exact Plan D parts (F450, 2212 920KV, 1045 props, 4S 5200 mAh, 30 A ESC, weighed take-off mass when known). Record the eCalc inputs and outputs in the plan, as Plan A step 6 asks.
3. Cross-check: M100 measured Wh per km per kg vs the eCalc F450 Wh per km per kg should be within the same order. If not, write down why.
4. Plan D H3 hover tests replace the eCalc scale later; the plan stays the same.

### eCalc inputs for G4 (run by hand at ecalc.ch, "xcoptercalc")

Enter these, one run per payload (0, 0.25, 0.5, 1.0 kg), copy outputs into this plan:

| eCalc field | Value |
|---|---|
| Model type, frame | multicopter, 4 rotors, F450 (frame size 450 mm); weights: eCalc asks per part, use datasheet or weighed values, only the total take-off weight below matters most |
| Motor | generic 2212, KV 920, 4 pcs |
| Propeller | 10 x 4.5 in (1045), 2 blades |
| ESC | 30 A continuous, 4 pcs |
| Battery | LiPo 4S, 5200 mAh, 40C, 14.8 V nominal (about 77 Wh) |
| Controller / extras | Pixhawk-class flight controller + GPS + receiver (enter the weighed mass so the take-off weight below is met) |
| Take-off weight | about 1.35 kg (Plan D estimate) + payload 0 / 0.25 / 0.5 / 1.0 kg |
| Flight conditions | sea level (Chennai), 30 C, 1013 hPa |
| Read back | hover power (W) and hover current (A), total drive efficiency, max flight time, "optimum range speed" and "range" (km) at 10 m/s if offered, thrust-to-weight at each payload |

How to use the outputs: Wh per km at 36 km/h = (electrical power at 10 m/s forward flight, if eCalc gives it; otherwise use hover power as a lower bound) / 36. Compare with `K_CAL_WH_PER_KM` 6.0 (that constant is Wh per km of proxy at 1.5 kg) and with the M100 side above (about 5.3 Wh/km after naive mass scaling). Also compare eCalc hover power at 1.35 / 1.60 / 1.85 / 2.35 kg with the model's mass^1.5 rule: the ratio P(2.35) / P(1.35) should be near 1.75^1.5 = 2.3 (the M100 data support 1.4 to 1.5). If eCalc gives hover power per kg far from the M100's 128 W/kg, write down why (props, motor efficiency). Plan D H3 hover tests replace this later.

## G5: effect on the planner

1. Put the fitted constants into `config.py` (with source comments) on a branch.
2. Re-run Tier 2 battery filtering (`select_detailed`) over the 72 saved `benchmarks_real_full` cases. `K_CAL` and the mass exponent only change the battery check, so the saved fronts can be reused. If `BETA_HEAD` / `BETA_CROSS` change, edge costs and fronts change too: rebuild the graphs offline and re-search, the same way `run_weight_sensitivity.py --research` does.
3. Report: how many preset × case results change between feasible and HOLD, and how many Tier 2 picks change. This shows whether the unmeasured constants ever changed a conclusion in the report.

## Proposed constants (not applied: `config.py` untouched; for the team to decide)

| constant | now | M100 evidence | proposal |
|---|---|---|---|
| mass exponent (hard-coded `** 1.5` in `module4_tier2_payload.route_energy_wh`) | 1.5 | 1.41 (1.31 to 1.51) | keep 1.5: inside the CI and the safe side; the M100 data only reach 1.14x mass, W3 is 1.67x |
| `BETA_HEAD` | 0.40 | 0.13 (0.07 to 0.19); 0.12 with flight-mean wind | keep 0.40 as a safe upper bound until Plan D flights, or use 0.13 with the comment "M100 fit, CMU 2021"; the report can say the guess is conservative by about 3x |
| `BETA_CROSS` | 0.15 | 0.05 (0.02 to 0.09) | same as above |
| tailwind clamp | no benefit | tailwind coefficient +0.08 / +0.02, no saving seen | keep the clamp |
| `V_CRUISE_KMH` | 36 | energy per km still falls from 10 to 12 m/s (-9 %), 10 m/s is not the optimum but is on the flat part | keep |
| battery reserve | 0.20 | worst cruise underprediction 8.5 % to 14.6 % (limit 25 %) | keep 0.20; note the model covers cruise legs only, see take-off/landing below |
| `K_CAL_WH_PER_KM` | 6.0 | cannot be set from the M100 | eCalc (G4), then Plan D hover and loop tests |

Also found: at the M100 test altitudes (25 to 100 m, about 3 minute flights) cruise legs are only 36 % of the flight energy; take-off climb 19 %, landing descent 25 %, turns and hover 20 %. The planner's edge energy and the battery check cover only the cruise part. A real delivery flies longer legs so the cruise share is larger, but the check should add a take-off + landing allowance, or the reserve must cover it. Measured climb costs 0.36 of the model's grade term per metre (the model overcharges climbing) and descent saves energy while the model charges it, so the grade term is conservative.

## Deliverables

`Implementation/energy_validation.py` (one script: load, segment, fit, hold-out, plots) + one small unittest for the segmenting and the fit on synthetic data. Output to `Implementation/outputs/energy_validation/` (`summary.md`, fit table, prediction plot). Update `config.py` comments, the Plan A battery status, and project context open defect 7.

## Limits to state in the report

Measured wind is the on-board anemometer averaged per leg, not a forecast, so the hold-out error is optimistic about wind; the fixed-ground-speed flights mean the fitted wind terms are the effect at fixed ground speed; the anemometer compass offset was estimated from the data (-16 deg, true wind must agree across the 3 legs), not from a datasheet. Wind in the data reaches 9 m/s (benchmark wind 6.9 m/s is inside). Cruise legs are 8 to 60 s (the plan asked 20 s; at 10 to 12 m/s a leg is about 12 s). Different, heavier airframe (M100). Payload only up to 500 g, our class W3 is 1.0 kg, so the exponent above 500 g is an extrapolation. One test site, 2019. Battery ageing and temperature not modelled. Real F450 numbers still come from the Plan D hover tests.

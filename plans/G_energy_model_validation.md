# Plan G: energy model against measured flight data (no hardware)

**Status: OPEN 2026-12-17.** Nothing run yet. Question answered: does the energy proxy and battery check predict real energy use, and how much does payload and wind change it?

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

## G5: effect on the planner

1. Put the fitted constants into `config.py` (with source comments) on a branch.
2. Re-run Tier 2 battery filtering (`select_detailed`) over the 72 saved `benchmarks_real_full` cases. `K_CAL` and the mass exponent only change the battery check, so the saved fronts can be reused. If `BETA_HEAD` / `BETA_CROSS` change, edge costs and fronts change too: rebuild the graphs offline and re-search, the same way `run_weight_sensitivity.py --research` does.
3. Report: how many preset × case results change between feasible and HOLD, and how many Tier 2 picks change. This shows whether the unmeasured constants ever changed a conclusion in the report.

## Deliverables

`Implementation/energy_validation.py` (one script: load, segment, fit, hold-out, plots) + one small unittest for the segmenting and the fit on synthetic data. Output to `Implementation/outputs/energy_validation/` (`summary.md`, fit table, prediction plot). Update `config.py` comments, the Plan A battery status, and project context open defect 7.

## Limits to state in the report

Different, heavier airframe (M100). Payload only up to 500 g, our class W3 is 1.0 kg, so the exponent above 500 g is an extrapolation. One test site, 2019. Battery ageing and temperature not modelled. Real F450 numbers still come from the Plan D hover tests.

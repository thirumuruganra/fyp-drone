# Plan G: energy model vs CMU DJI M100 flights

Data: 186 flights, 558 level cruise legs (triangular routes, 0 / 250 / 500 g, 4-12 m/s). Anemometer compass offset estimated at -16 deg (within-flight wind spread 1.36 m/s vs 1.95 at 0 deg, 177 flights). Wind per leg = anemometer mean, not a forecast.

## G2 fitted terms

| term | current model | fitted M100 |
|---|---|---|
| mass exponent k, joint fit | 1.5 | 1.41 (95 % CI 1.31 to 1.51) |
| mass exponent k, mass only | 1.5 | 1.38 (95 % CI 1.27 to 1.49) |
| BETA_HEAD | 0.4 | 0.13 (95 % CI 0.07 to 0.19) |
| BETA_CROSS | 0.15 | 0.05 (95 % CI 0.02 to 0.09) |
| tailwind coefficient | 0 (clamped) | 0.08 (95 % CI 0.03 to 0.13) |

Robustness, wind taken as the flight-mean ground wind (steady-wind assumption, less leg noise): k 1.40, BETA_HEAD 0.12 (0.06 to 0.18), BETA_CROSS 0.05 (0.00 to 0.09), tailwind 0.02 (-0.03 to 0.06).

Wind range in the data: headwind 5th-95th percentile -3.4 to 4.0 m/s (extremes -8.8 / 7.7; benchmark winds of 25 km/h = 6.9 m/s are inside this), crosswind 95th percentile 6.5 m/s (V_CRUISE = 10 m/s). Legs with headwind > 2 m/s use 5.8 % more energy than the no-wind model; legs with tailwind > 2 m/s use 5.4 % (negative = saving the planner's clamp ignores).

### Energy per km vs speed (calm, 3.68 kg, Wh/km)

| speed m/s | Wh/km | 95 % CI |
|---|---|---|
| 4 | 31.1 | 30.5 to 31.6 |
| 6 | 20.9 | 20.5 to 21.3 |
| 8 | 15.9 | 15.6 to 16.2 |
| 10 | 13.0 | 12.7 to 13.2 |
| 12 | 11.8 | 11.6 to 12.0 |

Lowest energy per km in the data: 12 m/s. Planner V_CRUISE = 10 m/s.

### Grade term (extra energy per metre of height change vs hover, as a multiple of the model's d*|grade| cost)

Hover power from 4 hover flights: 472 W at 3.68 kg.

| phase | flights | extra Wh per metre | multiple of model (1.0 = model right) |
|---|---|---|---|
| climb | 139 | 0.0051 | 0.36 (95 % CI 0.32 to 0.41) |
| descent | 139 | -0.0078 | -0.54 (95 % CI -0.60 to -0.48) |

Climbing/descending cruise legs (R7, tiny sample), measured / level-model energy: flight 278 grade +0.17: 1.09, flight 279 grade +0.19: 1.07, flight 279 grade +0.27: 1.42

### Where the flight energy goes (mean share of total flight energy, R1 flights)

cruise legs 36.0 %, take-off climb 19.3 %, landing descent 24.9 %, turns / accelerations / hover 19.8 %. The planner's edge energy covers only the cruise legs.

## G3 hold-out (70 / 30 split by flight, seed 42)

130 training flights, 56 test flights. Prediction = summed cruise-leg energy per flight, using each leg's measured wind. Each variant refits only the speed scale A on training flights; 'current' keeps k 1.5 / BETA 0.40 / 0.15 / tail 0, 'speed_only' ignores mass and wind, 'fitted' refits every term.

| variant | MAPE | worst underprediction (pred vs measured) | worst measured / pred - 1 | 20 % reserve covers it (<= 25 %) |
|---|---|---|---|---|
| speed_only | 7.1 % | -11.3 % | 12.8 % | yes |
| current | 2.9 % | -12.0 % | 13.6 % | yes |
| fitted | 2.4 % | -8.5 % | 9.3 % | yes |

Plan G pass test (fitted MAPE < 15 % and the 20 % reserve covers the worst underprediction): **PASS** on the M100 cruise energy.

Repeated random 70 / 30 splits (100 splits):

| variant | MAPE mean +- sd | worst underprediction, median / worst split | splits where reserve covers worst flight |
|---|---|---|---|
| speed_only | 7.0 % +- 0.6 % | -13.5 % / -20.4 % | 99.0 % |
| current | 3.2 % +- 0.3 % | -12.3 % / -14.6 % | 100.0 % |
| fitted | 2.9 % +- 0.2 % | -9.1 % / -10.9 % | 100.0 % |

Flight 76 is labelled 750 g in parameters.csv (the paper lists only 0 / 250 / 500 g). Excluded from fits; fitted model predicts 17.8 Wh vs 17.4 Wh measured on its legs (extrapolation check, one flight).

## G4 M100 side of the F450 scale check

M100 at 10 m/s, 3.68 kg, calm: 13.0 Wh/km = 3.53 Wh/km/kg. Hover 472 W = 128 W/kg.
Naive scale to an F450 of 1.5 kg (power proportional to mass, 10 m/s = 36 km/h): hover about 193 W, 5.3 Wh/km from the hover-power scaling or 5.3 Wh/km from the cruise-per-kg scaling, against K_CAL_WH_PER_KM 6.0. Indicative only (different disk loading, props, efficiency); the eCalc run in plan G step G4 replaces it.

## Limits

- Different, heavier airframe (DJI M100, 3.68 kg, 6S): shape of the model is tested, not absolute Wh/km.
- Payload only up to 500 g (mass ratio 1.14). The planner's W3 = 1.0 kg is 1.67x airframe mass, so the exponent there is an extrapolation.
- Wind comes from a body-mounted anemometer averaged over each leg (rotor wash and mast effects, noisy): errors in the wind inputs bias wind terms towards zero.
- Ground speed is held at the commanded value, so a headwind raises airspeed; the planner assumes a fixed airspeed. The fitted wind terms are the effect at fixed ground speed.
- Cruise legs 8-60 s long (the plan asked for 20 s; at 10-12 m/s a leg is only about 12 s), one test site, 2019, battery ageing and temperature not modelled.
- Hold-out error is optimistic about wind: the planner will use a forecast, not the wind measured on the leg.

## G5 effect on the planner (72 saved real-area cases x 4 presets)

Constants applied in-process only (config.py untouched): k 1.41, BETA_HEAD 0.13, BETA_CROSS 0.05. K_CAL_WH_PER_KM stays 6.0: the M100 cannot set the F450 scale, so it is swept x0.5 / 1.5 / 2 instead. Baseline = current constants, battery-filtered selection (72 cases).

| scenario | preset results feasible -> HOLD | HOLD -> feasible | pick changed (feasible both) | pick same |
|---|---|---|---|---|
| k_fitted | 0 | 6 | 2 | 215 |
| K_x0.5 | 0 | 68 | 2 | 215 |
| K_x1.5 | 73 | 0 | 4 | 140 |
| K_x2 | 124 | 0 | 2 | 91 |
| beta_k_fitted_research | 0 | 13 | 2 | 215 |

Baseline (current constants): 217 of 288 preset results feasible, 71 HOLD (the saved benchmark picks ignore the battery filter, so HOLD cases are picks the battery check would not release).

Per preset (baseline HOLD count / HOLD under fitted k / HOLD under beta+k re-search):

| preset | W | baseline HOLD | k_fitted HOLD | beta+k re-search HOLD |
|---|---|---|---|---|
| fragile_medical | 1 | 10 | 9 | 8 |
| emergency_medicine | 1 | 10 | 9 | 8 |
| disaster_relief | 3 | 34 | 31 | 29 |
| mixed_cargo | 2 | 17 | 16 | 13 |

Re-search runs truncated by the explore cap: 0 of 72.

Notes: W3 = 1.0 kg is beyond the 0.5 kg the M100 data cover, so any W3 flip from the fitted exponent is an extrapolation. Pick change = the selected route path differs from the baseline pick (both feasible).

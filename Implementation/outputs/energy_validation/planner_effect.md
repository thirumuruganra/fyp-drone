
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

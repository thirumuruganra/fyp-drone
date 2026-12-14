# Plan A: battery, gust limit and risk weights

## Where these are now (`Implementation/config.py`)

- **Battery** (lines 189–194, guessed): `M_UAV_KG` 1.5, `BATTERY_WH` 74, `K_CAL_WH_PER_KM` 6.0, payload masses 0.25/0.5/1.0 kg. `route_energy_wh()` in `module4_tier2_payload.py` assumes power grows with total mass^1.5.
- **Gust limit**: `NO_GO_GUST_KMH = 45` (line 125), guessed.
- **Risk weights**: the 11 values in `RISK_WEIGHTS`, guessed.

## Battery (needs the drone, see Plan D)

1. Weigh the built drone and set `M_UAV_KG` to the real figure.
2. Calibrate the power module. Battery numbers are only as good as this step.
3. Hover test: hover for 60 s with no payload, then 0.25, 0.5 and 1.0 kg. Read current and voltage from the flight logs. Fit power against mass and check whether the 1.5 power rule holds. If not, change the power in `route_energy_wh`.
4. Flight test: fly a fixed loop at cruise speed and measure Wh per km. That sets `K_CAL_WH_PER_KM`.
5. Usable battery: drain to about 3.5 V per cell to find real usable Wh in place of the nominal 74 Wh. Keep the 20% reserve.
6. Until the drone flies, put a datasheet estimate (motor/prop thrust tables) in place of the guesses, and record where each number comes from.

## Gust limit

1. Run SITL wind tests: raise the simulated wind and turbulence in steps and find where route error or tilt hits its limit. Uses the existing simulation runner, no new code.
2. Cross-check against published wind limits for F450-class drones.
3. Outdoors, only confirm well below the limit. Never fly at it.

## Risk weights

No crash data exists, so make the weights defensible rather than "calibrated".

1. **AHP**: the guide and the team compare the 11 hazards in pairs, which produces weights plus a consistency check (CR < 0.1). Standard, citable method.
2. **Population weight**: tie it to the SORA ground-risk classes. `population_class()` already uses SORA-style classes.
3. **Sensitivity test**: change each weight by ±50% on the 72 saved real-area results and report how many Tier 2 picks change. Needs one small new script and no new search runs, because the saved results can be reused.
4. Report section: "weights justified by AHP, picks stable within X%".

## Order

AHP weights and the sensitivity test can run any time. Battery steps 1–5 wait for the first flights (Plan D, H3). Gust SITL tests can run any time.

## Status (2026-12-14)

| Step | Status | Notes |
|---|---|---|
| Battery 1-5 | blocked | Need the built drone (Plan D, H3). |
| Battery 6, datasheet estimate | blocked, no source | No published thrust/current table found for 2212 920KV + 1045 prop on 3S/4S. Closest: T-Motor MN2212 V2.0 KV920 table (11.1 V, 9545B prop only) at store.tmotor.com/product/mn2212-v2-motor-navigator-type.html; a retailer blog claims about 1000 g at about 16 A for 2212 920KV + 1045, no measured data. Neither is the exact combination, so nothing was estimated. Do a bench test or use eCalc. |
| Gust 1, SITL wind sweep | partial, run once | `Simulation/sitl_wind_sweep.py` (+ `Simulation/tests/test_wind_sweep.py`). Ran in WSL against ArduCopter SITL, built-in `quad` physics (wind params do not act with `--model JSON`), mission `thiru_demo_dest0_emergency_medicine`, 15 s steps, turbulence 0.3 x speed, wind from 90 deg. See below. |
| Gust 2, published F450 limits | open | Not done. |
| Gust 3, outdoor confirm | open | Needs the drone. |
| Risk weights 1, AHP | tool done, matrix needs people | `Implementation/ahp.py` + `ahp_pairwise_template.csv` (all 1s = placeholder). The team and the guide must fill the 11 x 11 matrix; then `python ahp.py ahp_pairwise_template.csv` prints weights and CR. Weights sum to 1 while `RISK_WEIGHTS` sums to 4.70, so rescale before replacing. |
| Risk weights 2, population vs SORA | checked, not changed | See below. |
| Risk weights 3, sensitivity | done | `Implementation/run_weight_sensitivity.py` -> `Implementation/outputs/weight_sensitivity/`. See below. |
| Risk weights 4, report section | open | Wait for the AHP matrix; the sensitivity numbers below can go in as they are. |

### Sensitivity result

Each of the 11 weights scaled by 0.5 and 1.5 (not renormalised, as in module 1), 72 saved real-area cases, 4 presets: 6336 (case, preset, perturbation) combinations.

- Saved-front method (re-cost the saved NAMOA* routes, drop newly dominated ones, re-run Tier 2): picks unchanged in 88.7 %.
- Full NAMOA* re-search on every perturbed graph (also run, `--research`, 6 area workers): unchanged in 84.5 %. The saved-front number is optimistic by about 4 points because routes off the baseline front are not reconsidered.
- Most sensitive: population (x0.5: 57.6 % unchanged on re-search), nfz (61.5 % / 65.3 %), building (75.7 % / 73.3 %), water, comm, terrain. Least: wind (89.6-91.7 %). Weights that cannot change a pick in this benchmark: obstacle (synthetic only), gust (the fixed wind cases set gust = mean wind), weather (clear sky), so their stability says nothing.
- Per preset (re-search): fragile_medical 79.9 %, mixed_cargo 83.7 %, emergency_medicine 86.4 %, disaster_relief 88.1 % unchanged.
- Reading: no weight is irrelevant to the picks. The ground-risk weights (population, nfz, building) matter most, which is also where the AHP judgement should be spent.

### Gust sweep result (one flight, indicative only)

Max cross-track and tilt per 15 s step (SITL default copter.parm, not the Iris or an F450): 0 m/s tilt 0.3 deg; 4 m/s (14 km/h) cross-track 0.19 m; 8 m/s (29 km/h) 1.5 m; 10 m/s (36 km/h) 3.9 m, tilt 30 deg; 12 m/s (43 km/h) 35 m. With the placeholder limits (5 m or 25 deg) the first crossing is at 4 m/s, but that early tilt is probably the climb and cruise-acceleration phases, not wind (not separated). The cross-track blow-up at 10-12 m/s mean wind (36-43 km/h, with turbulence) is the usable signal and sits near the `NO_GO_GUST_KMH = 45` placeholder. Limits: single flight, steps are confounded with mission phase, built-in SITL quad dynamics. Next: hover-hold per step and several repeats, then cross-check with published F450 limits before changing the constant.

### population_class() vs SORA

Only the ordering lines up: gathering/assembly highest (1.0), then commercial 0.7, major road 0.6, residential 0.5, industrial 0.3. SORA ground-risk classes are population-density bands on a log scale (and a controlled-area class), not land-use classes, so the linear 0.3-1.0 values are judgement, not SORA numbers. "Anything else = 0" has no SORA counterpart (sparsely populated is still above controlled ground). Which of commercial, road and residential is denser is area and time dependent. Not changed. If the report claims SORA alignment, map density bands to values instead; the exact SORA table was not re-checked in this session.

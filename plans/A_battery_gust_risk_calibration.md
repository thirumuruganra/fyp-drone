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

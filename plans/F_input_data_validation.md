# Plan F: are the planner's inputs true? (no hardware)

**Status: OPEN 2026-12-17.** Nothing run yet. Question answered: are the OSM buildings, restricted zones, DEM and weather forecast accurate enough for the routes to be safe in the real city?

The planner's safety margins only hold if the map is right. A missing or too-low building, a missing no-fly zone or a forecast that says GO on a gusty day are the real-world failures that sim cannot catch, because sim uses the same data.

## Facts (what exists)

- Building height (`env_data.building_height_m`): `height=*` → `building:levels` × `LEVEL_HEIGHT_M` (3 m) → type default (`BUILDING_DEFAULT_HEIGHT_M`: residential 9, commercial 15, other 10 m). Node altitude = ground + max(`H_CRUISE_AGL` 60 m, building + `CLEARANCE` 15 m).
- OSM source: Dec 2026 Geofabrik PBF → `Implementation/cache/osm_*.gpkg`, 6 benchmark areas (`config.BENCHMARK_AREAS`).
- DEM: `DEM_PROVIDER_TYPE = "COP30"` via OpenTopography (`OPENTOPO_API_KEY` in `.env`). Fixture range −6.1…26.2 m.
- Weather: `env_data.fetch_weather()` (Open-Meteo forecast). Gate: `WeatherSnapshot.no_go_reasons()` with `NO_GO_GUST_KMH` 45, `NO_GO_PRECIP_MM_H`, `NO_GO_VISIBILITY_M` 1000, thunderstorm codes.

## F1: building heights

1. **Height source share.** For each benchmark area count buildings by source: `height` tag / levels / type default. Expect most Chennai buildings to fall in the default class. Report it; this says how much of the height data is a guess.
2. **Sample.** Draw 30 buildings per area (180 total), stratified by source class and footprint size. Small script writes `id, lat, lon, osm_height_m, source` to CSV for checking.
3. **Ground truth, two independent sources:**
   - Google Open Buildings 2.5D Temporal (Earth Engine `GOOGLE/Research/open-buildings-temporal/v1`, band `building_height`, 2023, effective 4 m resolution, South Asia covered). Take the max height inside each footprint. It's a satellite model, not a survey, so treat it as a second opinion, not the truth.
   - Campus: measure 15–20 SSN buildings yourselves (floor count × measured floor height, or a laser rangefinder / clinometer app from a known distance). Also measure these against Open Buildings to see how far that source is off.
4. **Metrics:** bias, MAE, and above all the **underestimate** share: OSM height lower than the truth by more than 5 m, and by more than `CLEARANCE` (15 m). Only underestimates are dangerous; overestimates only cost distance.
5. **Pass:** no building underestimated by more than `CLEARANCE`. If any are, either raise `CLEARANCE`, or use max(OSM, Open Buildings) in `building_height_m()` and re-run the clearance check.

## F2: missing buildings (OSM completeness)

A building that isn't in OSM is invisible to the planner.

1. On a 200 m grid (the lattice spacing) per area, compare OSM footprint area against Open Buildings presence (fractional count / presence > 0.5).
2. Report completeness % per area, and list cells with many Open Buildings detections but no OSM footprints.
3. Look at the worst 10 cells in satellite imagery. If tall buildings are missing near lattice edges, that's a real defect to report and fix (add them from Open Buildings, or mark those cells high-risk).

## F3: restricted zones

1. For each area, list the OSM restricted / military / aerodrome polygons the planner uses (`ZoneIndex`).
2. Compare by eye with the Digital Sky airspace map (red and yellow zones) for Chennai, especially the airport (Meenambakkam) and naval/military sites near the coast.
3. Report each zone Digital Sky has that OSM is missing or shrinks. Missing zone near a route = defect. Fix: add the missing polygons as a manual layer (the demo already has `--manual-nfz`).

## F4: terrain (DEM)

1. Get SRTMGL1 and ALOS (AW3D30) for the same 6 boxes through the existing OpenTopography provider (same key, change `DEM_PROVIDER_TYPE`).
2. Per lattice node: COP30 − SRTM, COP30 − ALOS. Report the spread (p95, max).
3. Check 10 campus points against phone GPS (±5–10 m, rough) or a known survey benchmark if the college has one.
4. Expected conclusion: Chennai is flat (about −6…26 m), so DEM error is a few metres against a 60 m cruise height and does not matter for clearance. State it with the numbers. COP30 is a surface model: it may include some buildings and trees, which makes the altitudes higher (safe side) but can push nodes toward the 120 m AGL limit. Count how many nodes are near 120 m and would change.

## F5: weather forecast vs measurement

1. **Forecast:** Open-Meteo Historical Forecast API (`historical-forecast-api.open-meteo.com`, archive from 2021): hourly `wind_speed_10m`, `wind_direction_10m`, `wind_gusts_10m`, precipitation, weather code for the Chennai airport point, all of 2025 (both monsoons).
2. **Measured:** METAR for Chennai airport (VOMM) from the Iowa Environmental Mesonet ASOS/METAR archive (confirm the India network code on its download page). METAR gives 10 m wind every 30 min, gusts only when gusty, present weather (thunderstorm, rain), visibility.
3. **Metrics:** wind speed bias and MAE, direction error when the wind is above 10 km/h, gust bias.
4. **Gate check (the key number):** run `no_go_reasons()` on the forecast and on the observation for each hour. Contingency table: forecast GO / observed NO-GO is a **false GO** (the dangerous one), and the reverse is a false HOLD (lost deliveries). Report both rates.
5. **Store refresh rate:** replay a year of hourly forecasts through `ParetoStore` staleness (3 h expiry, drift thresholds) and count rebuilds per day. Shows how often Tier 1 actually re-runs in Chennai weather, using existing code.
6. Caveats to state: airport anemometer at 10 m, one point; flight is at 60 m (the code scales with the power law, `ALPHA_SHEAR` 0.25, which this test does not check); urban wind differs from the open airport.
7. If the false-GO rate is high: lower the gate thresholds in `config.py` by the measured forecast bias, and record why.

## Optional F6: population exposure

Population is the most sensitive risk weight (Plan A). Compare `population_class()` land-use values against a WorldPop 100 m density grid per lattice cell (rank correlation). Only if time allows; the AHP work in Plan A matters more.

## Deliverables

`Implementation/outputs/data_validation/` (CSV per check + `summary.md`), any manual NFZ polygons added, any changed constants in `config.py` with the source of each. Update the project context status. Commit only the summary and scripts; raw downloads stay in `cache/` (git-ignored).

## Limits to state in the report

Open Buildings heights are model estimates. The campus ground truth is one site. The weather check is one station. OSM changes over time (snapshot dates are in the manifests).

# Plan F: are the planner's inputs true? (no hardware)

**Status: PARTLY DONE 2026-12-18.** The parts that need no person ran with real data: building heights and completeness against Google Open Buildings, the DEM cross-check, and a full year of forecast against airport observations. Still needs you: the campus height measurements, the satellite look at the worst cells, the Digital Sky comparison and the campus GPS altitudes. Question answered: are the OSM buildings, restricted zones, DEM and weather forecast accurate enough for the routes to be safe in the real city?

All code is `Implementation/data_validation.py` (one script, sub-commands). Results: `Implementation/outputs/data_validation/` (`summary.md` first). Raw downloads: `Implementation/cache/data_validation/` (git-ignored).

| Step | State | One-line answer |
|---|---|---|
| F1 building heights | done vs Open Buildings, campus pending you | 99.1% of heights are the type default (a guess). Open Buildings says OSM is more than 15 m too low for 0.9% of buildings (large ones), and in 176 of 5,766 planner cells (3%) the flight altitude is below Open Buildings' tallest roof |
| F2 missing buildings | done | 97-99% of built cells have OSM buildings, except Sholinganallur: 56% |
| F3 restricted zones | exported, comparison pending you | OSM zones cover only 39% of the 5 km circle round the airport; the 526 zone features are mostly small government offices and airport parts |
| F4 DEM | done, campus GPS pending you | COP30 vs SRTM/AW3D30: 95% of nodes within 4.3-5.6 m; no node newly breaks the 120 m limit |
| F5 weather | done | Forecast wind is 3 km/h too low, but forecast gusts are 10 km/h too high. 34% of 2025 hours would HOLD; forecast misses 38% of the hours that were really NO-GO (mostly thunderstorms) |
| F6 population | not done (optional) | |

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
5. **Pass:** no building underestimated by more than `CLEARANCE`. **Result so far: not passed** (against Open Buildings; see Results). If any are, either raise `CLEARANCE`, or use max(OSM, Open Buildings) in `building_height_m()` and re-run the clearance check.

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

## How to re-run (from `Implementation/`, `PYTHONUTF8=1`)

```
python data_validation.py ob-fetch --campus     # ~190 MB of Open Buildings windows via range reads, ~20 min (needs: pip install tifffile)
python data_validation.py buildings             # F1 + F2   (--osm-cache <folder with osm_*.gpkg> if cache/ is elsewhere)
python data_validation.py zones                 # F3 export
python data_validation.py dem                   # F4, needs OPENTOPO_API_KEY in .env
python data_validation.py weather-fetch && python data_validation.py weather     # F5
python data_validation.py campus                # F1 campus template + F4 campus GPS template
python data_validation.py campus-score <filled f1_campus_template.csv>
python data_validation.py summary
```

## Results (2026-12-18, what actually ran)

**F1/F2.** Open Buildings 2.5D Temporal 2023 tiles are about 1 GB each, but they are cloud-optimised, so the script reads only the 4 m overview window of each area (6 areas + campus, about 190 MB in all). Registration looks right: OSM footprint share and Open Buildings built share correlate 0.57-0.83 per area. Of 180,119 OSM buildings, 99.1% use the type default height, 0.9% levels, 0.02% a height tag. OSM minus Open Buildings: bias +0.8 to +2.7 m per area (defaults are on average too high), MAE 3.3-4.3 m. The dangerous side: for buildings of at least 100 m2 that Open Buildings confirms, OSM is more than 5 m too low for 3.3% and more than `CLEARANCE` (15 m) too low for 0.92% (largest gap 83 m). On the planner's own 200 m cells the check is harsher: Open Buildings' tallest roof is more than 15 m above the OSM-based cell height in 958 of 5,766 cells, and the planned altitude is below that roof in 176 cells (88 if the 95th-percentile roof is used, because the maximum is noisy). Cells with flight altitude below the Open Buildings roof: Sholinganallur 42 (also only 56% complete), T. Nagar 33, Velachery 32, Thiruvanmiyur 30, Anna Nagar 24, Guindy 15. Biggest single gaps: Thiruvanmiyur east near 12.983 N, 80.246 E (OMR IT corridor, roofs of 80-93 m against a default of 10 m), Velachery, T. Nagar. This does not prove errors: Open Buildings is a model. It says where to look, and the 10 worst cells per area are in `f1_worst_height_cells.csv`.

**F3.** `f3_restricted_zones.geojson` holds the 360 unique OSM zone geometries. 190 of the 526 features are `office=government` (ward offices, BSNL, water board), 104 airport gates, 123 taxiways, 19 military land. Each small point gets a 100 m hard no-fly circle, so the planner is over-strict near government offices and has no airport buffer: OSM zones cover 39% of the 5 km circle round the airport reference point (where OSM data exists).

**F4.** COP30 minus SRTMGL1: bias +1.0 to +2.3 m, p95 4.4-5.6 m, max 10-15 m. COP30 minus AW3D30: bias -0.9 to +0.4 m, p95 4.3-5.2 m, max 19-55 m (AW3D30 has a few outliers). Against a 60 m cruise height this is small. 3 nodes are already blocked above 120 m AGL (tall buildings), none newly break it if COP30 reads high.

**F5.** One year (2025) of Open-Meteo historical forecast against METAR VOMM, 8,758 matched hours. Wind speed 10 m: forecast minus METAR bias -3.0 km/h, MAE 4.1 km/h (SW monsoon bias -4.8). Direction (both above 10 km/h): MAE 19 degrees, 90% within 37 degrees. Gate (forecast through the planner's own path, observations lifted the same way): observed NO-GO 533 h (gusts 296, thunderstorm 261, visibility 28). The forecast said GO in 200 of them (missed 38%; thunderstorms are the problem: the forecast weather code flags only 23 of 261 observed thunderstorm hours; gusts alone: 15% missed, 11% in daylight). The forecast said HOLD in 2,663 h that were observed GO (30% of all hours, 39% of daylight hours): the forecast gust is about 10 km/h above the METAR gust. Careful: METAR only reports a gust when it is at least 10 kt above the mean, so quiet hours have unknown gusts and part of this "false HOLD" is missing observation information. Store replay: a mission request every hour gives 8.7 rebuilds/day, daylight only 4.7/day (reasons: 3 h expiry about 45%, go/no-go flips about 40%, gusts, direction, speed).

## Proposed changes (not applied; evidence above)

1. `building_height_m` callers / `LatticeAirspaceBuilder`: use max(OSM height, Open Buildings height) per cell. That raises the flight altitude in 382 of 5,766 cells (6.6%) and 3 cells would pass 120 m AGL (blocked, correct). Raising `CLEARANCE` alone barely helps (176 cells below a roof at 15 m, 161 at 25 m, 138 at 35 m), because the gap is 50-80 m, not 15 m.
2. Airport buffer: decide after the Digital Sky comparison whether the airport entry of `MANUAL_NO_FLY_ZONES` should be on by default (OSM alone covers 39% of the 5 km circle).
3. Thunderstorm gate: the forecast weather code cannot be trusted alone. Add a day-of check against live METAR/lightning, or a CAPE-based test, before relying on GO.
4. Gust gate: do not lower `NO_GO_GUST_KMH`; forecast gust is already high (34% HOLD). Re-tune only after the drone has measured gusts, since the observed gust here is a floor.

## What you must do by hand

1. Open `f1_worst_height_cells.csv` and `f2_worst_cells.csv` in Google Earth/Maps and see if the tall buildings are real (about 10 minutes for 20 cells). Real ones prove the defect.
2. Measure 15-20 campus buildings; fill `measured_height_m` and `method` in `f1_campus_template.csv` (50 SSN buildings listed, OSM and Open Buildings heights pre-filled); run `campus-score`. This is the only ground truth for Open Buildings.
3. F3 comparison (steps below).
4. Stand at the 10 points in `f4_campus_dem_template.csv` with a phone GPS (accuracy 5-10 m) and fill `gps_altitude_m`.

### F3 manual steps (Digital Sky)

1. Open the Digital Sky airspace map (digitalsky.dgca.gov.in, "Airspace Map") and zoom to Chennai.
2. Load `f3_restricted_zones.geojson` and `f3_manual_zone_centres.geojson` into geojson.io (or Google Earth) on a second tab.
3. For the airport, naval/military sites, Raj Bhavan and Guindy National Park, note each red/yellow polygon that has no OSM polygon, or a much smaller OSM one. Record name, rough centre and radius.
4. Any missing zone near a lattice box is a defect: add it to `config.MANUAL_NO_FLY_ZONES` (or fix OSM) and set `USE_MANUAL_NO_FLY_ZONES = True`.

## Deliverables

`Implementation/outputs/data_validation/` (CSV per check + `summary.md`), any manual NFZ polygons added, any changed constants in `config.py` with the source of each. Commit only the summary and scripts; raw downloads stay in `cache/` (git-ignored).

## Limits to state in the report

Open Buildings heights are model estimates. The campus ground truth is one site. The weather check is one station. OSM changes over time (snapshot dates are in the manifests).

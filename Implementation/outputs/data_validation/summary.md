# Plan F summary: are the planner's inputs true?

Generated 2026-12-18 02:08. Every number comes from the CSVs in this folder; steps that did not run say so.

## Headlines

- F1: 180119 OSM buildings in the six 6.4 km boxes; 99.1% take their height from the type default (a guess), 0.9% from levels, 0.02% from a height tag.
- F1 (buildings >= 100 m2 that Open Buildings confirms, n=92772): OSM is lower than Open Buildings by more than 5 m for 3.3% and by more than CLEARANCE (15 m) for 0.92% of buildings (largest gap 83 m). Open Buildings is a model, so these are candidates to check, not proven errors.
- F1 (all buildings, n=180119): OSM is lower than Open Buildings by more than 5 m for 2.0% and by more than CLEARANCE (15 m) for 0.56% of buildings (largest gap 83 m). Open Buildings is a model, so these are candidates to check, not proven errors.
- F1 on the planner's 200 m cells (5766 nodes): Open Buildings' tallest roof exceeds the OSM-based cell height by more than CLEARANCE in 958 cells; the planned flight altitude is below that roof in 176 cells (88 when the 95th-percentile roof is used instead of the maximum).
- F2 completeness (Open Buildings-built cells that also contain OSM footprints): thiruvanmiyur 98%, t_nagar 99%, guindy 97%, anna_nagar 97%, velachery 98%, sholinganallur 56%.
- F3: 526 OSM restricted features exported (360 unique); OSM zones cover 39% of the 5 km circle around the airport reference point where OSM data exist (the planner has no airport buffer unless --manual-nfz is on). Mix: {'office=government': 190, 'boundary=protected_area': 3, 'landuse=military': 19, 'amenity=prison': 3, 'military=base': 7, 'aeroway=gate': 104, 'aeroway=windsock': 4, 'aeroway=tower': 2, 'aeroway=holding_position': 9, 'aeroway=navigationaid': 3, 'aeroway=runway': 5, 'aeroway=taxiway': 123, 'aeroway=stopway': 2, 'aeroway=jet_bridge': 12, 'aeroway=apron': 12, 'aeroway=aerodrome': 2, 'aeroway=hangar': 21, 'aeroway=terminal': 3, 'military=barracks': 2}.
- F4: COP30 minus SRTMGL1 p95 |diff| 4.4-5.6 m, minus AW3D30 4.3-5.2 m (all six areas); nodes already blocked above 120 m AGL: 3; extra nodes that would pass 120 m if COP30 reads high: 0.
- F5 wind speed (10 m, 8758 hours): forecast minus METAR bias -3.047 km/h, MAE 4.074 km/h.
- F5 gate, all hours: observed NO-GO 533 h of 8758; forecast said GO in 200 of them (missed 38%); forecast said HOLD in 2663 h that were observed GO (30% of all hours).
- F5 gate, daylight: observed NO-GO 319 h of 4378; forecast said GO in 84 of them (missed 26%); forecast said HOLD in 1693 h that were observed GO (39% of all hours).
- F5 store: every hour, 24 h: 8.679 rebuilds/day; daylight hours only: 4.691 rebuilds/day.

## F1 building heights (OSM vs Open Buildings 2.5D Temporal 2023)

### Where the heights come from

| area | buildings | n_height | n_levels | n_default | share_height | share_levels | share_default | mean_osm_height_m |
|---|---|---|---|---|---|---|---|---|
| thiruvanmiyur | 17234 | 9 | 192 | 17033 | 0.0005 | 0.0111 | 0.9883 | 10.03 |
| t_nagar | 42615 | 1 | 470 | 42144 | 0.0 | 0.011 | 0.9889 | 10.06 |
| guindy | 36851 | 2 | 284 | 36565 | 0.0001 | 0.0077 | 0.9922 | 10.04 |
| anna_nagar | 40803 | 2 | 286 | 40515 | 0.0 | 0.007 | 0.9929 | 9.99 |
| velachery | 33911 | 18 | 158 | 33735 | 0.0005 | 0.0047 | 0.9948 | 10.01 |
| sholinganallur | 8705 | 1 | 247 | 8457 | 0.0001 | 0.0284 | 0.9715 | 10.32 |

### OSM minus Open Buildings per building (negative = OSM too low), buildings >= 100 m2 confirmed by Open Buildings

| area | osm_source | n | bias_m | mae_m | under_gt_5m_share | under_gt_clearance_share | max_under_m |
|---|---|---|---|---|---|---|---|
| thiruvanmiyur | all | 9278 | 1.5835 | 3.307 | 0.0408 | 0.0117 | 82.7969 |
| thiruvanmiyur | height | 7 | -0.9198 | 14.363 | 0.5714 | 0.1429 | 21.9453 |
| thiruvanmiyur | levels | 139 | -3.2617 | 4.6817 | 0.2014 | 0.0719 | 56.8828 |
| thiruvanmiyur | default | 9132 | 1.6591 | 3.2776 | 0.038 | 0.0107 | 82.7969 |
| t_nagar | all | 23203 | 1.5459 | 3.2998 | 0.0473 | 0.0133 | 76.8594 |
| t_nagar | height | 1 | 0.9922 | 0.9922 | 0.0 | 0.0 | 0.0 |
| t_nagar | levels | 357 | -4.6869 | 6.508 | 0.3389 | 0.1064 | 53.0859 |
| t_nagar | default | 22845 | 1.6433 | 3.2497 | 0.0428 | 0.0118 | 76.8594 |
| guindy | all | 18536 | 2.5193 | 3.4276 | 0.0247 | 0.0067 | 60.2422 |
| guindy | height | 2 | -9.5586 | 12.3867 | 0.5 | 0.5 | 21.9453 |
| guindy | levels | 206 | -6.8535 | 8.1323 | 0.4563 | 0.1602 | 46.5703 |
| guindy | default | 18328 | 2.626 | 3.3738 | 0.0198 | 0.0049 | 60.2422 |
| anna_nagar | all | 17990 | 2.1953 | 3.2755 | 0.0258 | 0.0061 | 78.9844 |
| anna_nagar | height | 2 | 6.1992 | 6.1992 | 0.0 | 0.0 | 0.0 |
| anna_nagar | levels | 170 | -2.7378 | 3.7115 | 0.1647 | 0.0471 | 32.4609 |
| anna_nagar | default | 17818 | 2.2419 | 3.271 | 0.0245 | 0.0057 | 78.9844 |
| velachery | all | 21112 | 2.7157 | 3.5027 | 0.0185 | 0.0062 | 82.7969 |
| velachery | height | 15 | -1.2574 | 6.8673 | 0.3333 | 0.0667 | 21.9453 |
| velachery | levels | 117 | -6.3163 | 7.0765 | 0.3761 | 0.1368 | 56.8828 |
| velachery | default | 20980 | 2.7689 | 3.4804 | 0.0163 | 0.0054 | 82.7969 |
| sholinganallur | all | 2653 | 0.8418 | 4.3411 | 0.0972 | 0.0275 | 73.7266 |
| sholinganallur | height | 1 | 20.0625 | 20.0625 | 0.0 | 0.0 | 0.0 |
| sholinganallur | levels | 219 | -3.2832 | 4.9979 | 0.2831 | 0.0548 | 55.7734 |
| sholinganallur | default | 2433 | 1.2053 | 4.2755 | 0.0806 | 0.0251 | 73.7266 |

Full table (all buildings too): `f1_height_vs_openbuildings.csv`.

### F1 + F2 on the planner's 200 m cells

| area | cells | ob_built_cells | ob_built_cells_with_osm | completeness_cells | osm_area_over_ob_area | corr_osm_density_vs_ob_frac | cells_ob_taller_gt5m | cells_ob_taller_gt_clearance | cells_flight_below_ob_roof | cells_flight_below_ob_p95_roof | cells_roof_margin_lt_clearance | max_ob_minus_osm_m |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| thiruvanmiyur | 961 | 500 | 491 | 0.982 | 0.6515 | 0.818 | 296 | 117 | 30 | 22 | 54 | 83.0 |
| t_nagar | 961 | 887 | 882 | 0.9944 | 0.7262 | 0.648 | 536 | 236 | 33 | 11 | 87 | 71.9 |
| guindy | 961 | 713 | 690 | 0.9677 | 0.6687 | 0.796 | 398 | 139 | 15 | 2 | 66 | 60.2 |
| anna_nagar | 961 | 860 | 835 | 0.9709 | 0.5901 | 0.574 | 422 | 131 | 24 | 9 | 47 | 79.0 |
| velachery | 961 | 714 | 701 | 0.9818 | 0.6146 | 0.828 | 334 | 136 | 32 | 17 | 65 | 76.8 |
| sholinganallur | 961 | 428 | 241 | 0.5631 | 0.3675 | 0.651 | 546 | 199 | 42 | 27 | 64 | 88.1 |

Files to look at on satellite imagery: `f1_worst_height_cells.csv` (OB roof far above OSM), `f2_worst_cells.csv` (OB built, OSM empty). Check-by-hand sample: `f1_sample_for_checking.csv`. Campus: `f1_campus_template.csv`, then `python data_validation.py campus-score <filled.csv>`.

## F3 restricted zones

```
{
 "features": 526,
 "unique_geometries": 360,
 "by_kind": {
  "office=government": 190,
  "boundary=protected_area": 3,
  "landuse=military": 19,
  "amenity=prison": 3,
  "military=base": 7,
  "aeroway=gate": 104,
  "aeroway=windsock": 4,
  "aeroway=tower": 2,
  "aeroway=holding_position": 9,
  "aeroway=navigationaid": 3,
  "aeroway=runway": 5,
  "aeroway=taxiway": 123,
  "aeroway=stopway": 2,
  "aeroway=jet_bridge": 12,
  "aeroway=apron": 12,
  "aeroway=aerodrome": 2,
  "aeroway=hangar": 21,
  "aeroway=terminal": 3,
  "military=barracks": 2
 },
 "maa_5km": {
  "points_in_5km_circle": 1800,
  "points_with_osm_data": 976,
  "covered_by_osm_zone": 381,
  "coverage_share": 0.39,
  "airport_ref_point_inside_osm_zone": true
 }
}
```

Exported for the manual Digital Sky overlay: `f3_restricted_zones.geojson` (+ `.csv`), `f3_manual_zone_centres.geojson`. Steps are in `plans/F_input_data_validation.md`.

## F4 DEM

| area | nodes | cop30_min_m | cop30_max_m | cop30_minus_srtm_bias_m | cop30_minus_srtm_p95_abs_m | cop30_minus_srtm_max_abs_m | cop30_minus_aw3d30_bias_m | cop30_minus_aw3d30_p95_abs_m | cop30_minus_aw3d30_max_abs_m | nodes_agl_ge_105m | nodes_already_blocked_gt_120m | nodes_that_would_exceed_120m_if_cop30_is_high |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| thiruvanmiyur | 961 | -1.9 | 20.4 | 1.09 | 4.402 | 11.2 | 0.137 | 4.303 | 40.62 | 1 | 1 | 0 |
| t_nagar | 961 | 0.5 | 20.8 | 1.137 | 4.906 | 10.77 | -0.92 | 5.182 | 32.81 | 0 | 0 | 0 |
| guindy | 961 | 1.0 | 73.9 | 1.676 | 5.122 | 11.04 | 0.133 | 4.826 | 30.08 | 0 | 0 | 0 |
| anna_nagar | 961 | 3.6 | 22.6 | 0.967 | 4.45 | 10.85 | -0.752 | 4.452 | 18.96 | 0 | 0 | 0 |
| velachery | 961 | -3.0 | 22.8 | 2.296 | 5.578 | 10.17 | 0.253 | 4.68 | 55.42 | 6 | 2 | 0 |
| sholinganallur | 961 | -0.4 | 20.2 | 1.556 | 5.055 | 14.55 | 0.368 | 4.582 | 24.59 | 0 | 0 | 0 |

Campus GPS check: `f4_campus_dem_template.csv` (fill `gps_altitude_m` with the phone reading).

## F5 weather (Open-Meteo historical forecast vs METAR VOMM, 2025)

### Wind errors (forecast minus METAR; direction rows are in degrees)

| season | metric | n | bias_kmh | mae_kmh | rmse_kmh | corr | note |
|---|---|---|---|---|---|---|---|
| all | wind speed 10 m | 8758 | -3.047 | 4.074 | 5.181 | 0.685 |  |
| all | gust 10 m (obs gust = speed when none reported) | 8758 | 9.762 | 10.401 | 12.255 | 0.701 |  |
| all | gust 10 m, hours with a reported gust | 287 | 0.591 | 9.385 | 11.823 | -0.012 |  |
| all | direction, both > 10 km/h (deg) | 3755 | -10.57 | 19.28 | 27.15 |  | bias/mae/rmse in degrees; p90 abs error 37.0 |
| sw_monsoon (Jun-Sep) | wind speed 10 m | 2928 | -4.812 | 5.489 | 6.628 | 0.516 |  |
| sw_monsoon (Jun-Sep) | gust 10 m (obs gust = speed when none reported) | 2928 | 8.028 | 9.175 | 11.046 | 0.591 |  |
| sw_monsoon (Jun-Sep) | gust 10 m, hours with a reported gust | 190 | -1.032 | 8.484 | 11.089 | 0.021 |  |
| sw_monsoon (Jun-Sep) | direction, both > 10 km/h (deg) | 1515 | -5.43 | 19.32 | 30.07 |  | bias/mae/rmse in degrees; p90 abs error 39.0 |
| ne_monsoon (Oct-Dec) | wind speed 10 m | 2207 | -1.379 | 3.373 | 4.335 | 0.711 |  |
| ne_monsoon (Oct-Dec) | gust 10 m (obs gust = speed when none reported) | 2207 | 10.928 | 11.415 | 13.138 | 0.744 |  |
| ne_monsoon (Oct-Dec) | gust 10 m, hours with a reported gust | 61 | 4.476 | 10.885 | 12.534 | -0.321 |  |
| ne_monsoon (Oct-Dec) | direction, both > 10 km/h (deg) | 824 | -12.59 | 18.28 | 23.5 |  | bias/mae/rmse in degrees; p90 abs error 34.0 |
| dry (Jan-May) | wind speed 10 m | 3623 | -2.637 | 3.357 | 4.236 | 0.804 |  |
| dry (Jan-May) | gust 10 m (obs gust = speed when none reported) | 3623 | 10.453 | 10.774 | 12.621 | 0.799 |  |
| dry (Jan-May) | gust 10 m, hours with a reported gust | 36 | 2.572 | 11.6 | 14.111 | -0.01 |  |
| dry (Jan-May) | direction, both > 10 km/h (deg) | 1416 | -14.88 | 19.83 | 25.79 |  | bias/mae/rmse in degrees; p90 abs error 37.0 |

### GO / NO-GO contingency (false GO = forecast GO while observed NO-GO)

| forecast | reason | subset | hours | obs_nogo_hours | fcst_nogo_hours | false_go | false_hold | missed_nogo_share | false_hold_per_hour |
|---|---|---|---|---|---|---|---|---|---|
| forecast 80 m (planner path) | all reasons | all hours | 8758 | 533 | 2996 | 200 | 2663 | 0.37523 | 0.30406 |
| forecast 80 m (planner path) | all reasons | daylight | 4378 | 319 | 1928 | 84 | 1693 | 0.26332 | 0.38671 |
| forecast 80 m (planner path) | gusts | all hours | 8758 | 296 | 2937 | 46 | 2687 | 0.15541 | 0.30681 |
| forecast 80 m (planner path) | gusts | daylight | 4378 | 230 | 1900 | 26 | 1696 | 0.11304 | 0.38739 |
| forecast 80 m (planner path) | thunderstorm | all hours | 8758 | 261 | 67 | 238 | 44 | 0.91188 | 0.00502 |
| forecast 80 m (planner path) | thunderstorm | daylight | 4378 | 84 | 37 | 73 | 26 | 0.86905 | 0.00594 |
| forecast 80 m (planner path) | low visibility | all hours | 8758 | 28 | 10 | 28 | 10 | 1.0 | 0.00114 |
| forecast 80 m (planner path) | low visibility | daylight | 4378 | 22 | 2 | 22 | 2 | 1.0 | 0.00046 |
| forecast 80 m (planner path) | heavy rain | all hours | 8758 | 0 | 49 | 0 | 49 |  | 0.00559 |
| forecast 80 m (planner path) | heavy rain | daylight | 4378 | 0 | 19 | 0 | 19 |  | 0.00434 |

### Forecast gust threshold sweep (observed gate fixed at config.NO_GO_GUST_KMH)

| forecast_gust_threshold_kmh | false_go | false_hold | missed_nogo_share | false_go_per_hour | false_hold_per_hour |
|---|---|---|---|---|---|
| 20.0 | 1 | 7854 | 0.00338 | 0.00011 | 0.89678 |
| 22.5 | 2 | 7611 | 0.00676 | 0.00023 | 0.86903 |
| 25.0 | 4 | 7300 | 0.01351 | 0.00046 | 0.83352 |
| 27.5 | 6 | 6923 | 0.02027 | 0.00069 | 0.79048 |
| 30.0 | 11 | 6434 | 0.03716 | 0.00126 | 0.73464 |
| 32.5 | 16 | 5900 | 0.05405 | 0.00183 | 0.67367 |
| 35.0 | 19 | 5273 | 0.06419 | 0.00217 | 0.60208 |
| 37.5 | 21 | 4599 | 0.07095 | 0.0024 | 0.52512 |
| 40.0 | 26 | 3942 | 0.08784 | 0.00297 | 0.4501 |
| 42.5 | 32 | 3331 | 0.10811 | 0.00365 | 0.38034 |
| 45.0 | 46 | 2687 | 0.15541 | 0.00525 | 0.30681 |
| 47.5 | 64 | 2172 | 0.21622 | 0.00731 | 0.248 |
| 50.0 | 84 | 1687 | 0.28378 | 0.00959 | 0.19262 |

### ParetoStore replay (a mission request each hour through the real staleness rules)

| requests | hours_replayed | rebuilds | rebuilds_per_day | max_rebuilds_in_a_day | days_with_zero_rebuilds | reason_no stored front | reason_expired | reason_go/no-go flip | reason_gusts | reason_wind direction | reason_wind speed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| every hour, 24 h | 8758 | 3168 | 8.679 | 16 | 0 | 1 | 1430 | 1254 | 755 | 537 | 238 |
| daylight hours only | 4378 | 1710 | 4.691 | 9 | 0 | 1 | 917 | 756 | 516 | 462 | 204 |

## Limits
Open Buildings heights are satellite model estimates at 4 m effective resolution, not a survey; its maximum over a 200 m cell is biased high by single noisy pixels. METAR reports a gust only when it is at least 10 kt above the mean, so hours without a reported gust have an unknown real gust: the observed NO-GO count for gusts is a floor, and 'false HOLD' is partly that missing information. The weather check is one station (airport, 10 m anemometer, open terrain). OSM is a Dec 2026 snapshot. F6 (population) not done.

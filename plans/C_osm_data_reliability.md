# Plan C: flaky OSM fetches and fake test data

**Status: DONE 2026-12-14.** Follow-ups: downloaded PBF now used automatically before Overpass (online runs); fixtures cover the full 6.4 km lattice box; DEM fixture is a real COP30 clip. Eval maps unchanged (18 lattices rebuilt, identical to the manifest).

## Facts

- Real OSM data for all 6 benchmark areas is already cached in `Implementation/cache/osm_*.gpkg` (5–18 MB each, not in git).
- The test fixtures in `Implementation/tests/fixtures/` are hand-drawn, not real data.
- When a fetch fails, `fetch_osm_layers()` (`env_data.py`) silently falls back to empty layers and the script still exits with code 0.

## Steps

1. **[DONE 2026-12-13]** **Fail loudly**: if not `--offline` and every layer comes back empty, raise an error unless `--allow-empty` is given. Apply to `Implementation/run_demo_osm.py` and `Simulation/prepare_sim_region.py`. `run_real_benchmarks.py` already refuses areas with 0 buildings.
2. **[DONE 2026-12-13]** **Real fixtures**: change `tests/fixtures/make_fixtures.py` to cut a small box (about 2 km) out of the cached Thiruvanmiyur data in place of the hand-drawn shapes. Commit that small cut and record the OSM snapshot date.
3. **[DONE 2026-12-13: code + test (`fetch_osm_layers(pbf_path=...)` / env `OSM_PBF_PATH`); Geofabrik `southern-zone-latest.osm.pbf` (561 MB, 2026-12-13, md5 be60dfc7…) in `Implementation/cache/pbf/` (git-ignored); read vs Oct gpkg caches, 6 areas × 4 layers: all within ±2 % except anna_nagar restricted 31 → 36; ~84–127 s per area. Oct caches kept (eval report numbers come from them).]** **No Overpass dependence**: download the Geofabrik extract for southern India (`.osm.pbf`) once and read it with geopandas, whose GDAL backend reads `.osm.pbf` directly. No new library needed. Overpass becomes a fallback only.
4. **[DONE 2026-12-13: `--prepare` already wrote `layer_counts`; test `CachedLayerCountTests` added]** **Layer counts**: save layer counts in `areas_manifest.json` and add a test that the cached data matches those counts.
5. **[line: OSM snapshot dated 2026-10-18, frozen for reproducibility]** Report line: "OSM snapshot dated X, frozen for reproducibility".

## Order

Step 1 is a small code change, do first. Steps 2–4 any time before the final report.

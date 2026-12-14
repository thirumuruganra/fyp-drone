"""
Regenerate the offline fixtures:

    python tests/fixtures/make_fixtures.py

  dem_thiruvanmiyur.json              hand-made DEM grid (ElevationGrid JSON), NOT real
  osm_{buildings,restricted,water,landuse}_thiruvanmiyur.geojson
                                      REAL OpenStreetMap, clipped to a BOX_M box around the
                                      centre from the cached GeoPackage (needs cache/ fetched
                                      once), simplified, tags trimmed to what the code reads
  osm_snapshot.json                   source, snapshot date (cache file mtime), box, counts

Only the DEM is a synthetic stand-in (shaped like SRTM); the OSM layers are real data.
"""
import json
import math
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

import config as cfg
from env_data import _OSM_KEEP as OSM_KEEP, FIXTURE_LAYER_FILES, LocalFrame

BOX_M = 2000.0
COMMENT = ("Hand-made fixture for offline runs and tests; NOT real data. "
           "Regenerate with tests/fixtures/make_fixtures.py")
OSM_COMMENT = ("Real OpenStreetMap data clipped from the cache, see osm_snapshot.json. "
               "Regenerate with tests/fixtures/make_fixtures.py")


def make_dem():
    step = 0.005
    n = 15
    lat_s = cfg.CENTER_LAT - step * (n - 1) / 2
    lon_w = cfg.CENTER_LON - step * (n - 1) / 2
    values = []
    for i in range(n):
        row = []
        for j in range(n):
            west = 1.0 - j / (n - 1)                        # coast in the east, higher inland
            bump = 1.5 * math.sin(i / 2.0) * math.cos(j / 3.0)
            row.append(round(2.0 + 9.0 * west + bump, 2))
        values.append(row)
    d = {"_comment": COMMENT, "lat_south": lat_s, "lon_west": lon_w,
         "dlat": step, "dlon": step, "values": values}
    (HERE / "dem_thiruvanmiyur.json").write_text(json.dumps(d, indent=1), encoding="utf-8")


def make_osm_layers():
    """Clip the four OSM layers to a BOX_M box around the centre from the real cached GeoPackage."""
    import geopandas as gpd
    import shapely
    from shapely.geometry import box

    src = HERE.parents[1] / cfg.CACHE_DIR / f"osm_{cfg.CENTER_LAT:.4f}_{cfg.CENTER_LON:.4f}_{int(cfg.OSM_FETCH_RADIUS_M)}.gpkg"
    if not src.exists():
        raise SystemExit(f"{src} missing: fetch real OSM first (run_real_benchmarks.py --prepare)")
    frame = LocalFrame(cfg.CENTER_LAT, cfg.CENTER_LON)
    (s, w), (n, e) = frame.to_latlon(-BOX_M / 2, -BOX_M / 2), frame.to_latlon(BOX_M / 2, BOX_M / 2)
    keep = [c for c in OSM_KEEP if c != "name"]
    counts = {}
    for name, fname in FIXTURE_LAYER_FILES.items():
        gdf = gpd.read_file(src, layer=name).clip(box(w, s, e, n))
        gdf = gdf[~gdf.is_empty]
        gdf["geometry"] = shapely.set_precision(gdf.geometry.simplify(1e-5), 1e-6)   # ~1 m, ~0.1 m grid
        gdf = gdf[~gdf.is_empty]
        feats = json.loads(gdf[[c for c in keep if c in gdf.columns] + ["geometry"]].to_json(drop_id=True))["features"]
        for f in feats:
            f["properties"] = {k: v for k, v in f["properties"].items() if v is not None}
        fc = {"type": "FeatureCollection", "_comment": OSM_COMMENT, "features": feats}
        (HERE / fname).write_text(json.dumps(fc, separators=(",", ":")), encoding="utf-8")
        counts[name] = len(feats)
    snapshot = {"source": "OpenStreetMap contributors (ODbL), fetched via Overpass/OSMnx by env_data.fetch_osm_layers",
                "cache_file": src.name,
                "snapshot_date": datetime.fromtimestamp(src.stat().st_mtime).date().isoformat(),
                "centre": [cfg.CENTER_LAT, cfg.CENTER_LON], "box_m": BOX_M, "layer_counts": counts}
    (HERE / "osm_snapshot.json").write_text(json.dumps(snapshot, indent=1), encoding="utf-8")


if __name__ == "__main__":
    make_dem()
    make_osm_layers()
    print("fixtures written to", HERE)

"""
Regenerate the offline fixtures:

    python tests/fixtures/make_fixtures.py          # needs OPENTOPO_API_KEY (.env) for the DEM

  dem_thiruvanmiyur.json              REAL Copernicus GLO-30 DEM (OpenTopography COP30) over the
                                      BOX_M box, ElevationGrid JSON, rounded to 0.1 m
  osm_{buildings,restricted,water,landuse}_thiruvanmiyur.geojson
                                      REAL OpenStreetMap, clipped to the BOX_M box around the
                                      centre from the cached GeoPackage (needs cache/ fetched
                                      once), simplified, tags trimmed to what the code reads
  osm_snapshot.json                   sources, snapshot dates, box, counts

BOX_M = lattice box + one lattice spacing each side, so the offline lattice sees real data everywhere.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

import config as cfg
from env_data import (_OSM_KEEP as OSM_KEEP, FIXTURE_DEM, FIXTURE_LAYER_FILES, ElevationGrid, LocalFrame,
                      OpenTopographyProvider, load_dotenv)

BOX_M = cfg.BOX_M + 2 * cfg.LATTICE_SPACING_M
DEM_COMMENT = ("Real Copernicus GLO-30 DEM (OpenTopography COP30) clipped to the fixture box, see "
               "osm_snapshot.json. Regenerate with tests/fixtures/make_fixtures.py")
OSM_COMMENT = ("Real OpenStreetMap data clipped from the cache, see osm_snapshot.json. "
               "Regenerate with tests/fixtures/make_fixtures.py")


def _box():
    frame = LocalFrame(cfg.CENTER_LAT, cfg.CENTER_LON)
    (s, w), (n, e) = frame.to_latlon(-BOX_M / 2, -BOX_M / 2), frame.to_latlon(BOX_M / 2, BOX_M / 2)
    return s, w, n, e


def make_dem():
    """Clip the real COP30 DEM to the fixture box (one OpenTopography request)."""
    import requests
    load_dotenv()
    p = OpenTopographyProvider()
    if not p.api_key:
        raise SystemExit(f"set {cfg.OPENTOPO_ENV_KEY} (.env) to regenerate the DEM fixture")
    s, w, n, e = _box()
    resp = requests.get(p.URL, params={"demtype": p.demtype, "outputFormat": "AAIGrid", "API_Key": p.api_key,
                                       "south": s, "north": n, "west": w, "east": e}, timeout=120)
    resp.raise_for_status()
    g = ElevationGrid.from_aaigrid(resp.text)
    if not np.isfinite(g.values).all():
        raise SystemExit("DEM clip has no-data cells")
    d = {"_comment": DEM_COMMENT, "lat_south": g.lat_south, "lon_west": g.lon_west,
         "dlat": g.dlat, "dlon": g.dlon, "values": np.round(g.values, 1).tolist()}
    (HERE / FIXTURE_DEM).write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
    return {"source": f"Copernicus GLO-30 via OpenTopography ({p.demtype})",
            "fetched": datetime.now().date().isoformat(), "shape": list(g.values.shape)}


def make_osm_layers(dem: dict):
    """Clip the four OSM layers to a BOX_M box around the centre from the real cached GeoPackage."""
    import geopandas as gpd
    import shapely
    from shapely.geometry import box

    src = HERE.parents[1] / cfg.CACHE_DIR / f"osm_{cfg.CENTER_LAT:.4f}_{cfg.CENTER_LON:.4f}_{int(cfg.OSM_FETCH_RADIUS_M)}.gpkg"
    if not src.exists():
        raise SystemExit(f"{src} missing: fetch real OSM first (run_real_benchmarks.py --prepare)")
    s, w, n, e = _box()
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
    snapshot = {"source": "OpenStreetMap contributors (ODbL), cached by env_data.fetch_osm_layers (Overpass or Geofabrik .osm.pbf)",
                "cache_file": src.name,
                "snapshot_date": datetime.fromtimestamp(src.stat().st_mtime).date().isoformat(),
                "centre": [cfg.CENTER_LAT, cfg.CENTER_LON], "box_m": BOX_M, "layer_counts": counts,
                "dem": dem}
    (HERE / "osm_snapshot.json").write_text(json.dumps(snapshot, indent=1), encoding="utf-8")


if __name__ == "__main__":
    make_osm_layers(make_dem())
    print("fixtures written to", HERE)

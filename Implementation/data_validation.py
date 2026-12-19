"""
data_validation.py — Plan F: are the planner's inputs true?  (plans/F_input_data_validation.md)

Sub-commands (run from Implementation/, PYTHONUTF8=1 on Windows):
    ob-fetch        download the Open Buildings 2.5D Temporal 2023 window of each area (HTTP range reads)
    buildings       F1 height source share + sample + vs Open Buildings, F2 completeness (needs ob-fetch)
    zones           F3 export OSM restricted zones (GeoJSON/CSV) for the manual Digital Sky overlay
    dem             F4 COP30 vs SRTMGL1 vs AW3D30 at the lattice nodes (OpenTopography, key in .env)
    weather-fetch   F5 download Open-Meteo historical forecast + IEM METAR (VOMM) for one year
    weather         F5 wind errors, GO/HOLD contingency table, threshold sweep, ParetoStore replay
    campus          F1 campus template CSV (campus buildings from the PBF) + DEM points template
    campus-score    score a filled campus template (bias, MAE, underestimates)
    summary         write outputs/data_validation/summary.md from the key numbers

Downloads are untrusted data: stored under cache/data_validation/, parsed only (never executed).
Optional dependency for ob-fetch: tifffile (the Open Buildings tiles are GeoTIFFs).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

import config as cfg
import env_data as ed
from module5_evaluation import write_csv

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache" / "data_validation"
OUT = HERE / "outputs" / "data_validation"
UA = {"User-Agent": cfg.OVERPASS_USER_AGENT}
GCS = "https://storage.googleapis.com/open-buildings-temporal-data/v1"
OB_MANIFESTS = ("39", "3b")            # S2 level-2 cells covering Chennai, UTM 44N, mid-2023
OB_EPSG, OB_RES_M, OB_HALF_M = 32644, 4.0, 3400.0     # 8x overview = 4 m = the dataset's effective resolution
# SSN College of Engineering, Kalavakkam: approximate; the campus step re-centres on the OSM
# feature whose name contains "SSN".
CAMPUS = {"id": "ssn_campus", "name": "SSN College of Engineering", "center": (12.7520, 80.1960)}
MAA = (12.9941, 80.1709)               # Chennai airport reference point (config.MANUAL_NO_FLY_ZONES)
SPACING, BOX = cfg.LATTICE_SPACING_M, cfg.BOX_M
PRESENT = 0.5                          # Open Buildings presence cut-off
BIG_FOOTPRINT_M2 = 100.0               # OB's effective pixel is 4 m (16 m2); small footprints are noise
MONTHS = {"sw_monsoon (Jun-Sep)": (6, 7, 8, 9), "ne_monsoon (Oct-Dec)": (10, 11, 12),
          "dry (Jan-May)": (1, 2, 3, 4, 5)}


# ─────────────────────────────────────────────────────────────────────────────
#  Pure metric helpers (unit-tested)
# ─────────────────────────────────────────────────────────────────────────────

def height_source(tags) -> str:
    """Which branch of env_data.building_height_m gives the height: height | levels | default."""
    h = ed._first_number(tags.get("height"))
    if h is not None and h > 0:
        return "height"
    lv = ed._first_number(tags.get("building:levels"))
    return "levels" if lv is not None and lv > 0 else "default"


def height_metrics(osm, truth, clearance: float = cfg.CLEARANCE, big: float = 5.0) -> dict:
    """OSM height minus truth: bias, MAE, RMSE and the dangerous side (OSM too LOW)."""
    d = np.asarray(osm, float) - np.asarray(truth, float)
    n = len(d)
    if n == 0:
        return {"n": 0}
    out = {"n": n, "bias_m": d.mean(), "mae_m": np.abs(d).mean(), "rmse_m": math.sqrt((d ** 2).mean()),
           "max_under_m": max(0.0, float((-d).max()))}
    for name, lim in (("5m", big), ("clearance", clearance)):
        k = int((d < -lim).sum())
        out[f"under_gt_{name}_n"], out[f"under_gt_{name}_share"] = k, k / n
    return {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in out.items()}


def stratified_pick(rows, n, key_class, key_size, per_class=None):
    """n rows: equal quota per class (short classes give theirs to the rest), evenly spaced over footprint size."""
    classes = {}
    for r in rows:
        classes.setdefault(key_class(r), []).append(r)
    quota = {c: 0 for c in classes}
    left = n
    while left > 0 and any(quota[c] < len(classes[c]) for c in classes):
        for c in classes:
            if left > 0 and quota[c] < len(classes[c]):
                quota[c] += 1
                left -= 1
    picked = []
    for c, lst in classes.items():
        lst = sorted(lst, key=key_size)
        k = quota[c]
        picked += [lst[int((i + 0.5) * len(lst) / k)] for i in range(k)] if k else []
    return picked


def contingency(fcst_nogo, obs_nogo) -> dict:
    """Forecast vs observed NO-GO (booleans). False GO = forecast GO while observed NO-GO."""
    f, o = np.asarray(fcst_nogo, bool), np.asarray(obs_nogo, bool)
    tp, fp, fn, tn = int((f & o).sum()), int((f & ~o).sum()), int((~f & o).sum()), int((~f & ~o).sum())
    n = tp + fp + fn + tn
    r = lambda a, b: round(a / b, 5) if b else None
    return {"hours": n, "both_nogo": tp, "false_hold": fp, "false_go": fn, "both_go": tn,
            "obs_nogo_hours": tp + fn, "fcst_nogo_hours": tp + fp,
            "missed_nogo_share": r(fn, tp + fn),            # false GO among the hours that were really NO-GO
            "false_go_per_hour": r(fn, n),
            "false_hold_share_of_holds": r(fp, tp + fp),    # lost deliveries among the HOLDs issued
            "false_hold_per_hour": r(fp, n)}


def angle_error(a, b):
    """Signed smallest angle a - b in degrees, (-180, 180]."""
    d = (np.asarray(a, float) - np.asarray(b, float) + 180.0) % 360.0 - 180.0
    return np.where(d == -180.0, 180.0, d)


def parse_metar_csv(text: str) -> list:
    """IEM asos.py CSV (onlycomma, missing=M) → rows with SI-ish units; wind in km/h, visibility in m."""
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        def num(k):
            v = r.get(k, "M")
            return None if v in ("M", "", None) else float(v)
        t = datetime.strptime(r["valid"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        kt, gust, vis, p = num("sknt"), num("gust"), num("vsby"), num("p01i")
        rows.append({"time": t,
                     "speed": None if kt is None else kt * 1.852,
                     "dir": num("drct"),
                     "gust": None if gust is None else gust * 1.852,
                     "vis_m": None if vis is None else round(vis * 1609.344 / 100.0) * 100.0,   # METAR steps are 100 m: 0.62 mile = 1000 m, not 998
                     "precip_mm": None if p is None else p * 25.4,
                     "ts": "TS" in (r.get("wxcodes") or "")})
    return rows


def metar_hourly(rows: list) -> dict:
    """Group METAR/SPECI reports into UTC hours [H:00, H:59]: mean wind, max gust, min visibility, TS flag."""
    by = {}
    for r in rows:
        by.setdefault(r["time"].strftime("%Y-%m-%dT%H:00"), []).append(r)
    out = {}
    for h, lst in by.items():
        sp = [r["speed"] for r in lst if r["speed"] is not None]
        if not sp:
            continue
        first = min(lst, key=lambda r: r["time"])
        gusts = [r["gust"] if r["gust"] is not None else r["speed"] for r in lst if r["speed"] is not None]
        vis = [r["vis_m"] for r in lst if r["vis_m"] is not None]
        pr = [r["precip_mm"] for r in lst if r["precip_mm"] is not None]
        out[h] = {"speed": float(np.mean(sp)), "dir": first["dir"], "gust": float(max(gusts)),
                  "gust_reported": any(r["gust"] is not None for r in lst),
                  "vis_m": min(vis) if vis else None, "precip_mm": max(pr) if pr else 0.0,
                  "ts": any(r["ts"] for r in lst), "reports": len(lst)}
    return out


def forecast_snapshot(hourly: dict, i: int, use_80m: bool = True) -> ed.WeatherSnapshot:
    """One Open-Meteo hourly row → WeatherSnapshot through the planner's own parse_open_meteo()."""
    t = hourly["time"][i]
    cur = {"time": t, "wind_speed_10m": hourly["wind_speed_10m"][i], "wind_direction_10m": hourly["wind_direction_10m"][i],
           "wind_gusts_10m": hourly["wind_gusts_10m"][i], "precipitation": hourly["precipitation"][i],
           "weather_code": hourly["weather_code"][i], "visibility": hourly["visibility"][i]}
    payload = {"current": cur, "hourly": {"time": [t]}}
    if use_80m:
        payload["hourly"].update(wind_speed_80m=[hourly["wind_speed_80m"][i]],
                                 wind_direction_80m=[hourly["wind_direction_80m"][i]])
    return ed.parse_open_meteo(payload, 12.9944, 80.1805)


def observed_snapshot(hour: str, o: dict) -> ed.WeatherSnapshot:
    """METAR hour → WeatherSnapshot (10 m wind lifted to flight height by the same power law)."""
    cur = {"time": hour, "wind_speed_10m": o["speed"], "wind_direction_10m": o["dir"] or 0.0,
           "wind_gusts_10m": o["gust"], "precipitation": o["precip_mm"],
           "weather_code": 95 if o["ts"] else 0, "visibility": o["vis_m"]}
    return ed.parse_open_meteo({"current": cur, "hourly": {"time": [hour]}}, 12.9944, 80.1805)


def replay_store(snaps: list, times: list, valid_hours: float = cfg.FRONT_VALID_HOURS) -> dict:
    """Run hourly snapshots through ParetoStore.staleness(): count rebuilds and their reasons."""
    import networkx as nx
    from pareto_store import ParetoStore, graph_hash
    store, G, rec, rows = ParetoStore(root=str(CACHE / "_unused")), nx.DiGraph(), None, []
    for t, s in zip(times, snaps):
        reasons = store.staleness(rec, G, s, now=t, front_max=None)
        if reasons:
            rec = {"graph_hash": graph_hash(G), "front_max": None, "weather_snapshot": s.to_dict(),
                   "valid_until": (t + timedelta(hours=valid_hours)).isoformat(), "truncated": False}
            rows.append((t, reasons))
    kinds = {}
    for _, rs in rows:
        for r in rs:
            k = ("no stored front" if r.startswith("no stored") else "expired" if r.startswith("expired")
                 else "wind speed" if r.startswith("wind speed") else "wind direction" if r.startswith("wind direction")
                 else "gusts" if r.startswith("gusts") else "go/no-go flip" if "flipped" in r else r)
            kinds[k] = kinds.get(k, 0) + 1
    days = max(1.0, (times[-1] - times[0]).total_seconds() / 86400.0 + 1.0 / 24)
    return {"hours": len(times), "rebuilds": len(rows), "rebuilds_per_day": round(len(rows) / days, 3),
            "reasons": kinds, "rebuild_times": [t for t, _ in rows]}


# ─────────────────────────────────────────────────────────────────────────────
#  Shared I/O
# ─────────────────────────────────────────────────────────────────────────────

def areas(ids=None) -> list:
    ids = ids.split(",") if isinstance(ids, str) else ids
    return [x for x in cfg.BENCHMARK_AREAS if not ids or x["id"] in ids]


def load_layers(area: dict, osm_cache: str) -> dict:
    return ed.fetch_osm_layers(area["center"][0], area["center"][1], offline=True, cache_dir=osm_cache)


def keys_update(step: str, data: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "key_numbers.json"
    cur = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    cur[step] = data
    path.write_text(json.dumps(cur, indent=1, default=str), encoding="utf-8")


def keys_get() -> dict:
    path = OUT / "key_numbers.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def utm():
    from pyproj import Transformer
    return (Transformer.from_crs("epsg:4326", f"epsg:{OB_EPSG}", always_xy=True),
            Transformer.from_crs(f"epsg:{OB_EPSG}", "epsg:4326", always_xy=True))


def lattice_nodes(center) -> tuple:
    """lat, lon, x_m, y_m of the planner's lattice nodes (6 km box, 200 m spacing, before SCC pruning)."""
    k = np.arange(-BOX / 2, BOX / 2 + 1e-6, SPACING)
    xs, ys = np.meshgrid(k, k)
    xs, ys = xs.ravel(), ys.ravel()
    lat, lon = ed.LocalFrame(*center).to_latlon(xs, ys)
    return lat, lon, xs, ys


# ─────────────────────────────────────────────────────────────────────────────
#  Open Buildings 2.5D Temporal: range reads of the 8x overview of the COG tiles
# ─────────────────────────────────────────────────────────────────────────────

class RangeFile(io.RawIOBase):
    """Read-only file over HTTP range requests with a small block cache (what tifffile needs)."""

    def __init__(self, url: str, size: int, block: int = 1 << 18):
        self.url, self.size, self.block, self.pos, self.cache, self.bytes = url, size, block, 0, {}, 0

    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.size + off
        return self.pos

    def read(self, n=-1):
        import requests
        n = self.size - self.pos if n < 0 or self.pos + n > self.size else n
        out, end = [], self.pos + n
        while self.pos < end:
            i = self.pos // self.block
            if i not in self.cache:
                a, b = i * self.block, min((i + 1) * self.block, self.size) - 1
                r = requests.get(self.url, headers={**UA, "Range": f"bytes={a}-{b}"}, timeout=90)
                r.raise_for_status()
                self.cache[i] = r.content
                self.bytes += len(r.content)
            o = self.pos - i * self.block
            chunk = self.cache[i][o:o + end - self.pos]
            out.append(chunk)
            self.pos += len(chunk)
        return b"".join(out)

    def readinto(self, b):
        d = self.read(len(b))
        b[:len(d)] = d
        return len(d)


def ob_tile_list() -> list:
    """(url, x_west, y_south, x_east, y_north) of every 2023 tile over Chennai, from the public manifests."""
    import requests
    CACHE.joinpath("open_buildings").mkdir(parents=True, exist_ok=True)
    out = []
    for tok in OB_MANIFESTS:
        p = CACHE / "open_buildings" / f"manifest_{tok}_{OB_EPSG}_2023.json"
        if not p.exists():
            r = requests.get(f"{GCS}/manifests/{tok}_EPSG_{OB_EPSG}_2023_06_30.json", headers=UA, timeout=120)
            r.raise_for_status()
            p.write_bytes(r.content)
        m = json.loads(p.read_text(encoding="utf-8"))
        prefix = m["uriPrefix"].replace("gs://open-buildings-temporal-data/", "https://storage.googleapis.com/open-buildings-temporal-data/")
        for s in m["tilesets"][0]["sources"]:
            a, w, h = s["affineTransform"], s["dimensions"]["width"], s["dimensions"]["height"]
            x0, y1 = a["translateX"], a["translateY"]
            out.append((prefix + s["uris"][0], x0, y1 + h * a["scaleY"], x0 + w * a["scaleX"], y1))
    return out


def _inflate_float_tile(raw: bytes, ty: int, tx: int) -> np.ndarray:
    """Deflate + TIFF floating-point predictor 3 (tifffile needs imagecodecs for it): undo byte delta, unshuffle bytes."""
    import zlib
    b = np.frombuffer(zlib.decompress(raw), np.uint8).reshape(ty, 4 * tx)
    b = np.cumsum(b, axis=1, dtype=np.uint8).reshape(ty, 4, tx)[:, ::-1, :]   # planes are stored MSB first
    return np.ascontiguousarray(b.transpose(0, 2, 1)).view("<f4").reshape(ty, tx)


def _read_level(tif, fh, level_w, rows, cols):
    """Window [rows) x [cols) of the page whose width is level_w, as float32 (3, h, w); -99 → NaN."""
    page = next(p for p in tif.pages if p.shape[-1] == level_w)
    ty, tx = page.tile
    nty, ntx = -(-page.shape[1] // ty), -(-page.shape[2] // tx)
    out = np.full((3, rows[1] - rows[0], cols[1] - cols[0]), np.nan, np.float32)
    for band in range(3):
        for r in range(rows[0] // ty, (rows[1] - 1) // ty + 1):
            for c in range(cols[0] // tx, (cols[1] - 1) // tx + 1):
                i = band * nty * ntx + r * ntx + c
                fh.seek(page.dataoffsets[i])
                seg = _inflate_float_tile(fh.read(page.databytecounts[i]), ty, tx)
                y0, x0 = r * ty, c * tx
                ya, yb = max(y0, rows[0]), min(y0 + ty, rows[1], page.shape[1])
                xa, xb = max(x0, cols[0]), min(x0 + tx, cols[1], page.shape[2])
                out[band, ya - rows[0]:yb - rows[0], xa - cols[0]:xb - cols[0]] = seg[ya - y0:yb - y0, xa - x0:xb - x0]
    out[out == -99.0] = np.nan
    return out


def ob_window(area: dict, half_m: float = OB_HALF_M, tiles=None) -> Path:
    """Download (range reads) a (2*half_m)^2 window of the 4 m overview around the area; cache as .npz."""
    import requests
    import tifffile
    path = CACHE / "open_buildings" / f"{area['id']}.npz"
    if path.exists():
        return path
    fwd, _ = utm()
    cx, cy = fwd.transform(area["center"][1], area["center"][0])
    n = int(2 * half_m / OB_RES_M)
    gx0, gy1 = math.floor((cx - half_m) / OB_RES_M) * OB_RES_M, math.ceil((cy + half_m) / OB_RES_M) * OB_RES_M
    xc = gx0 + OB_RES_M * (np.arange(n) + 0.5)
    yc = gy1 - OB_RES_M * (np.arange(n) + 0.5)
    grid = np.full((3, n, n), np.nan, np.float32)
    used, fetched = 0, 0
    for url, x0, ys, x1, yn in (tiles or ob_tile_list()):
        if x1 < xc[0] or x0 > xc[-1] or yn < yc[-1] or ys > yc[0]:
            continue
        size = int(requests.head(url, headers=UA, timeout=60).headers["Content-Length"])
        fh = RangeFile(url, size)
        tif = tifffile.TiffFile(fh)
        full_w = tif.pages[0].shape[-1]
        lvl_w = -(-full_w // int(round(OB_RES_M / 0.5)))
        col = np.floor((xc - x0) / OB_RES_M).astype(int)
        row = np.floor((yn - yc) / OB_RES_M).astype(int)
        cin, rin = (col >= 0) & (col < lvl_w), (row >= 0) & (row < lvl_w)
        if not cin.any() or not rin.any():
            continue
        r0, r1, c0, c1 = row[rin].min(), row[rin].max() + 1, col[cin].min(), col[cin].max() + 1
        win = _read_level(tif, fh, lvl_w, (r0, r1), (c0, c1))
        rr, cc = np.where(rin)[0], np.where(cin)[0]
        sub = win[:, row[rr] - r0][:, :, col[cc] - c0]
        grid[:, rr[:, None], cc[None, :]] = np.where(np.isnan(grid[:, rr[:, None], cc[None, :]]), sub,
                                                     grid[:, rr[:, None], cc[None, :]])
        used += 1
        fetched += fh.bytes
    if not used:
        raise RuntimeError(f"no Open Buildings tile covers {area['id']}")
    np.savez_compressed(path, grid=grid, x0=gx0, y1=gy1, res=OB_RES_M,
                        bands=np.array(["building_fractional_count", "building_height", "building_presence"]))
    print(f"[OB] {area['id']}: {used} tile(s), {fetched / 1e6:.1f} MB read -> {path.name}")
    return path


def ob_load(area_id: str):
    p = CACHE / "open_buildings" / f"{area_id}.npz"
    if not p.exists():
        return None
    z = np.load(p)
    return {"grid": z["grid"], "x0": float(z["x0"]), "y1": float(z["y1"]), "res": float(z["res"])}


def ob_cell_stats(ob: dict, x, y, half_m: float):
    """Per UTM point: OB built fraction, max and 95th-percentile height (presence-gated) over the square cell around it."""
    g, res = ob["grid"], ob["res"]
    height, pres = g[1], g[2]
    built = np.where(np.isnan(pres), np.nan, (pres >= PRESENT).astype(float))
    hmax = np.where(pres >= PRESENT, height, np.nan)
    frac, top, p95 = (np.full(len(x), np.nan) for _ in range(3))
    for k, (px, py) in enumerate(zip(x, y)):
        c0, c1 = int((px - half_m - ob["x0"]) // res), int((px + half_m - ob["x0"]) // res) + 1
        r0, r1 = int((ob["y1"] - py - half_m) // res), int((ob["y1"] - py + half_m) // res) + 1
        if c0 < 0 or r0 < 0 or c1 > g.shape[2] or r1 > g.shape[1]:
            continue
        b = built[r0:r1, c0:c1]
        if np.isfinite(b).any():
            frac[k] = np.nanmean(b)
            if np.isfinite(hmax[r0:r1, c0:c1]).any():
                top[k], p95[k] = np.nanmax(hmax[r0:r1, c0:c1]), np.nanpercentile(hmax[r0:r1, c0:c1], 95)
            else:
                top[k] = p95[k] = 0.0
    return frac, top, p95


def cmd_ob_fetch(args):
    tiles = ob_tile_list()
    for a in areas(args.areas) + ([CAMPUS] if args.campus else []):
        try:
            ob_window(a, 1200.0 if a is CAMPUS else OB_HALF_M, tiles)
        except Exception as exc:
            print(f"[OB] {a['id']} FAILED: {type(exc).__name__}: {exc}")


# ─────────────────────────────────────────────────────────────────────────────
#  F1 + F2: building heights and completeness
# ─────────────────────────────────────────────────────────────────────────────

def area_buildings(area: dict, osm_cache: str):
    """Polygon buildings of the lattice box: dicts with local+UTM geometry, height, source, tags."""
    import shapely
    layers = load_layers(area, osm_cache)
    gdf = layers["buildings"]
    fwd, _ = utm()
    frame = ed.LocalFrame(*area["center"])
    half = BOX / 2 + SPACING
    cx, cy = fwd.transform(area["center"][1], area["center"][0])
    rows = []
    for i, (geom, (_, row)) in enumerate(zip(gdf.geometry, gdf.iterrows())):
        if geom is None or geom.is_empty or geom.geom_type not in ("Polygon", "MultiPolygon"):
            continue
        c = geom.centroid
        x, y = frame.to_local(c.y, c.x)
        if abs(float(x)) > half or abs(float(y)) > half:
            continue
        gu = shapely.transform(geom, lambda xy: np.column_stack(fwd.transform(xy[:, 0], xy[:, 1])))
        tags = {k: row.get(k) for k in ("building", "building:levels", "height", "name")}
        rows.append({"row_id": i, "lat": c.y, "lon": c.x, "geom_utm": gu, "area_m2": gu.area, "geom": geom,
                     "osm_height_m": ed.building_height_m(tags), "source": height_source(tags),
                     "building": tags["building"] or "", "name": tags["name"] or ""})
    return rows, layers


def ob_for_buildings(rows: list, ob: dict) -> None:
    """Add ob_height_m (max inside footprint) and ob_presence (mean inside) to each row; NaN if outside the window."""
    import shapely
    g, res = ob["grid"], ob["res"]
    for r in rows:
        r["ob_height_m"], r["ob_presence"] = np.nan, np.nan
        x0, y0, x1, y1 = r["geom_utm"].bounds
        c0, c1 = int((x0 - ob["x0"]) // res), int((x1 - ob["x0"]) // res) + 1
        r0, r1 = int((ob["y1"] - y1) // res), int((ob["y1"] - y0) // res) + 1
        if c0 < 0 or r0 < 0 or c1 > g.shape[2] or r1 > g.shape[1]:
            continue
        xs = ob["x0"] + res * (np.arange(c0, c1) + 0.5)
        ys = ob["y1"] - res * (np.arange(r0, r1) + 0.5)
        X, Y = np.meshgrid(xs, ys)
        m = shapely.contains_xy(r["geom_utm"], X, Y)
        if not m.any():                                  # footprint smaller than a pixel: take the pixel under the centroid
            c = r["geom_utm"].centroid
            cc, rr = int((c.x - ob["x0"]) // res), int((ob["y1"] - c.y) // res)
            if 0 <= cc < g.shape[2] and 0 <= rr < g.shape[1]:
                h, p = g[1, rr, cc], g[2, rr, cc]
            else:
                continue
        else:
            hh, pp = g[1, r0:r1, c0:c1][m], g[2, r0:r1, c0:c1][m]
            h = np.nanmax(hh) if np.isfinite(hh).any() else np.nan
            p = np.nanmean(pp) if np.isfinite(pp).any() else np.nan
        r["ob_height_m"], r["ob_presence"] = float(h), float(p)


def cmd_buildings(args):
    share_rows, sample_rows, metric_rows, node_rows, cell_rows, worst_rows, tall_rows = [], [], [], [], [], [], []
    have_ob = False
    allb = []
    for a in areas(args.areas):
        rows, layers = area_buildings(a, args.osm_cache)
        ob = ob_load(a["id"])
        have_ob |= ob is not None
        if ob is not None:
            ob_for_buildings(rows, ob)
        n = len(rows)
        cnt = {s: sum(r["source"] == s for r in rows) for s in ("height", "levels", "default")}
        share_rows.append({"area": a["id"], "buildings": n, **{f"n_{k}": v for k, v in cnt.items()},
                           **{f"share_{k}": round(v / max(n, 1), 4) for k, v in cnt.items()},
                           "mean_osm_height_m": round(float(np.mean([r["osm_height_m"] for r in rows])), 2)})
        pool = [r for r in rows if r["area_m2"] >= 40.0]
        for r in stratified_pick(pool, args.sample, lambda r: r["source"], lambda r: r["area_m2"]):
            sample_rows.append({"area": a["id"], "row_id": r["row_id"], "lat": round(r["lat"], 6), "lon": round(r["lon"], 6),
                                "footprint_m2": round(r["area_m2"], 1), "osm_height_m": round(r["osm_height_m"], 1),
                                "source": r["source"], "building": r["building"], "name": r["name"],
                                "ob_height_m": "" if not np.isfinite(r.get("ob_height_m", np.nan)) else round(r["ob_height_m"], 1),
                                "check_height_m": ""})
        for r in rows:
            r["area"] = a["id"]
        allb += rows
        if ob is None:
            continue
        # F1 per-building comparison
        for sub, test in (("all_with_ob_height", lambda r: np.isfinite(r["ob_height_m"])),
                          ("confirmed_ge100m2", lambda r: np.isfinite(r["ob_height_m"]) and r["ob_presence"] >= PRESENT
                           and r["area_m2"] >= BIG_FOOTPRINT_M2)):
            for src in ("all", "height", "levels", "default"):
                pick = [r for r in rows if test(r) and (src == "all" or r["source"] == src)]
                metric_rows.append({"area": a["id"], "subset": sub, "osm_source": src,
                                    **height_metrics([r["osm_height_m"] for r in pick], [r["ob_height_m"] for r in pick])})
        # F1 node clearance + F2 completeness on the lattice cells
        lat, lon, xs, ys = lattice_nodes(a["center"])
        frame = ed.LocalFrame(*a["center"])
        bi = ed.BuildingIndex.from_gdf(layers["buildings"], frame)
        osm_max = bi.max_height_in_cells(xs, ys, SPACING / 2)
        dens, _ = bi.cell_density_height(xs, ys, SPACING / 2)
        fwd, _ = utm()
        ux, uy = fwd.transform(lon, lat)
        frac, top, p95 = ob_cell_stats(ob, ux, uy, SPACING / 2)
        agl = np.maximum(cfg.H_CRUISE_AGL, osm_max + cfg.CLEARANCE)
        ok = np.isfinite(frac)
        for k in np.where(ok)[0]:
            node_rows.append({"area": a["id"], "lat": round(float(lat[k]), 6), "lon": round(float(lon[k]), 6),
                              "osm_cell_max_m": round(float(osm_max[k]), 1), "ob_cell_max_m": round(float(top[k]), 1), "ob_cell_p95_m": round(float(p95[k]), 1),
                              "osm_density": round(float(dens[k]), 4), "ob_built_frac": round(float(frac[k]), 4),
                              "flight_agl_m": round(float(agl[k]), 1)})
        d = top[ok] - osm_max[ok]
        margin = agl[ok] - top[ok]
        built = frac[ok] >= 0.10
        covered = built & (dens[ok] >= 0.02)
        cell_rows.append({
            "area": a["id"], "cells": int(ok.sum()), "ob_built_cells": int(built.sum()),
            "ob_built_cells_with_osm": int(covered.sum()),
            "completeness_cells": round(covered.sum() / max(built.sum(), 1), 4),
            "osm_area_over_ob_area": round(float(dens[ok].sum() / max(frac[ok].sum(), 1e-9)), 4),
            "corr_osm_density_vs_ob_frac": round(float(np.corrcoef(dens[ok], frac[ok])[0, 1]), 3),
            "cells_ob_taller_gt5m": int((d > 5).sum()), "cells_ob_taller_gt_clearance": int((d > cfg.CLEARANCE).sum()),
            "cells_flight_below_ob_roof": int((margin < 0).sum()),
            "cells_flight_below_ob_p95_roof": int((agl[ok] - p95[ok] < 0).sum()),
            "cells_roof_margin_lt_clearance": int((margin < cfg.CLEARANCE).sum()),
            "max_ob_minus_osm_m": round(float(d.max()), 1)})
        tall = np.where(ok, np.nan_to_num(top - osm_max, nan=-1.0), -1)
        for k in np.argsort(-tall)[:10]:
            tall_rows.append({"area": a["id"], "lat": round(float(lat[k]), 6), "lon": round(float(lon[k]), 6),
                              "ob_cell_max_m": round(float(top[k]), 1), "osm_cell_max_m": round(float(osm_max[k]), 1),
                              "ob_minus_osm_m": round(float(tall[k]), 1), "flight_agl_m": round(float(agl[k]), 1),
                              "to_do": "check roof height on satellite/street view; if real, tag it or raise CLEARANCE"})
        gap = np.where(ok, frac - dens, -1)
        for k in np.argsort(-gap)[:10]:
            worst_rows.append({"area": a["id"], "lat": round(float(lat[k]), 6), "lon": round(float(lon[k]), 6),
                               "ob_built_frac": round(float(frac[k]), 3), "osm_density": round(float(dens[k]), 3),
                               "ob_cell_max_m": round(float(top[k]), 1), "osm_cell_max_m": round(float(osm_max[k]), 1),
                               "to_do": "view in satellite imagery: tall buildings missing from OSM?"})
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / "f1_height_source_share.csv", share_rows)
    write_csv(OUT / "f1_sample_for_checking.csv", sample_rows)
    if have_ob:
        write_csv(OUT / "f1_height_vs_openbuildings.csv", metric_rows)
        write_csv(OUT / "f1_node_clearance.csv", node_rows)
        write_csv(OUT / "f2_completeness_by_area.csv", cell_rows)
        write_csv(OUT / "f2_worst_cells.csv", worst_rows)
        write_csv(OUT / "f1_worst_height_cells.csv", tall_rows)
        keys_update("f1_f2", {"ob_available": True})
    else:
        print("[F1] Open Buildings windows missing (run ob-fetch): only the source share and the sample were written")
        keys_update("f1_f2", {"ob_available": False})
    tot = sum(r["buildings"] for r in share_rows)
    print(f"[F1] {tot} buildings; default share "
          f"{sum(r['n_default'] for r in share_rows) / max(tot, 1):.1%}")


# ─────────────────────────────────────────────────────────────────────────────
#  F3: restricted zones export
# ─────────────────────────────────────────────────────────────────────────────

def cmd_zones(args):
    import geopandas as gpd
    import shapely
    fwd, _ = utm()
    tag_cols = ["aeroway", "military", "landuse", "amenity", "boundary", "leisure", "office"]
    rows, feats, seen = [], [], set()
    parts = {a["id"]: load_layers(a, args.osm_cache)["restricted"] for a in areas(args.areas)}
    for a in areas(args.areas):
        g = parts[a["id"]]
        for i, (geom, (_, r)) in enumerate(zip(g.geometry, g.iterrows())):
            if geom is None or geom.is_empty:
                continue
            kind = next((f"{k}={r[k]}" for k in tag_cols if r.get(k) and ed.OSM_LAYER_TAGS["restricted"][k] is True
                         or r.get(k) in (ed.OSM_LAYER_TAGS["restricted"][k] if ed.OSM_LAYER_TAGS["restricted"][k] is not True else ())), "?")
            gu = shapely.transform(geom, lambda xy: np.column_stack(fwd.transform(xy[:, 0], xy[:, 1])))
            c = geom.centroid
            cx, cy = ed.LocalFrame(*a["center"]).to_local(c.y, c.x)
            rows.append({"area": a["id"], "kind": kind, "name": r.get("name") or "", "geometry_type": geom.geom_type,
                         "area_km2": round(gu.area / 1e6, 4), "lat": round(c.y, 6), "lon": round(c.x, 6),
                         "dist_from_area_centre_km": round(math.hypot(float(cx), float(cy)) / 1000, 2)})
            if geom.wkb_hex not in seen:
                seen.add(geom.wkb_hex)
                feats.append({"type": "Feature", "geometry": json.loads(shapely.to_geojson(geom)),
                              "properties": {"kind": kind, "name": r.get("name") or "", "area": a["id"]}})
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / "f3_restricted_zones.csv", rows)
    (OUT / "f3_restricted_zones.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8")
    man = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {"name": n, "radius_m": r, "note": "config.MANUAL_NO_FLY_ZONES, approximate, NOT used by default"}}
           for n, lat, lon, r in cfg.MANUAL_NO_FLY_ZONES]
    (OUT / "f3_manual_zone_centres.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": man}), encoding="utf-8")
    # How much of the 5 km circle around the airport do OSM zones cover (only where OSM data exists)?
    frame = ed.LocalFrame(*MAA)
    zones = ed.ZoneIndex.from_restricted(gpd.GeoDataFrame(
        {"geometry": [g for p in parts.values() for g in p.geometry]}, crs="EPSG:4326"), frame, manual=())
    r_ax, th = np.meshgrid(np.arange(100, 5001, 100.0), np.radians(np.arange(0, 360, 10)))
    px, py = (r_ax * np.cos(th)).ravel(), (r_ax * np.sin(th)).ravel()
    plat, plon = frame.to_latlon(px, py)
    in_data = np.zeros(len(px), bool)
    for a in areas(args.areas):
        ax, ay = ed.LocalFrame(*a["center"]).to_local(plat, plon)
        in_data |= np.hypot(ax, ay) <= cfg.OSM_FETCH_RADIUS_M
    cov = zones.contains(px, py)
    maa = {"points_in_5km_circle": int(len(px)), "points_with_osm_data": int(in_data.sum()),
           "covered_by_osm_zone": int((cov & in_data).sum()),
           "coverage_share": round(float((cov & in_data).sum() / max(in_data.sum(), 1)), 3),
           "airport_ref_point_inside_osm_zone": bool(zones.contains([0.0], [0.0])[0])}
    by_kind = {}
    for r in rows:
        by_kind[r["kind"]] = by_kind.get(r["kind"], 0) + 1
    keys_update("f3", {"features": len(rows), "unique_geometries": len(feats), "by_kind": by_kind, "maa_5km": maa})
    print(f"[F3] {len(rows)} features ({len(feats)} unique); MAA 5 km circle coverage {maa['coverage_share']:.0%} "
          f"of the {maa['points_with_osm_data']} sampled points that have OSM data; kinds {by_kind}")


# ─────────────────────────────────────────────────────────────────────────────
#  F4: DEM cross-check
# ─────────────────────────────────────────────────────────────────────────────

def pct(a, q):
    return round(float(np.percentile(np.abs(a), q)), 3) if len(a) else None


def cmd_dem(args):
    ed.load_dotenv()
    if not os.environ.get(cfg.OPENTOPO_ENV_KEY):
        print(f"[F4] no {cfg.OPENTOPO_ENV_KEY}: nothing fetched")
        keys_update("f4", {"status": "blocked: no OpenTopography key"})
        return
    node_rows, sum_rows, fail = [], [], []
    for a in areas(args.areas):
        lat, lon, xs, ys = lattice_nodes(a["center"])
        coords = list(zip(lat.tolist(), lon.tolist()))
        z = {}
        for dem in ("COP30", "SRTMGL1", "AW3D30"):
            try:
                z[dem], _ = ed.fetch_elevations(coords, [ed.OpenTopographyProvider(demtype=dem)],
                                                cache_dir=str(CACHE / f"dem_{dem}"))
                if _ == "flat":
                    raise RuntimeError("provider unavailable")
            except Exception as exc:
                fail.append(f"{a['id']}/{dem}: {type(exc).__name__}")
        if len(z) < 3:
            continue
        layers = load_layers(a, args.osm_cache)
        bi = ed.BuildingIndex.from_gdf(layers["buildings"], ed.LocalFrame(*a["center"]))
        agl = np.maximum(cfg.H_CRUISE_AGL, bi.max_height_in_cells(xs, ys, SPACING / 2) + cfg.CLEARANCE)
        d_s, d_a = z["COP30"] - z["SRTMGL1"], z["COP30"] - z["AW3D30"]
        over = np.maximum(0.0, np.maximum(d_s, d_a))      # COP30 above the other DEMs = possibly above true ground
        for k in range(len(lat)):
            node_rows.append({"area": a["id"], "lat": round(float(lat[k]), 6), "lon": round(float(lon[k]), 6),
                              "cop30_m": round(float(z["COP30"][k]), 2), "srtm_m": round(float(z["SRTMGL1"][k]), 2),
                              "aw3d30_m": round(float(z["AW3D30"][k]), 2), "agl_planned_m": round(float(agl[k]), 1)})
        row = {"area": a["id"], "nodes": len(lat), "cop30_min_m": round(float(z["COP30"].min()), 1),
               "cop30_max_m": round(float(z["COP30"].max()), 1)}
        for name, d in (("cop30_minus_srtm", d_s), ("cop30_minus_aw3d30", d_a)):
            row.update({f"{name}_bias_m": round(float(d.mean()), 3), f"{name}_p95_abs_m": pct(d, 95),
                        f"{name}_max_abs_m": round(float(np.abs(d).max()), 2)})
        row.update({"nodes_agl_ge_105m": int((agl >= cfg.H_MAX_AGL - cfg.CLEARANCE).sum()),
                    "nodes_already_blocked_gt_120m": int((agl > cfg.H_MAX_AGL).sum()),
                    "nodes_that_would_exceed_120m_if_cop30_is_high": int((agl + over > cfg.H_MAX_AGL).sum()
                                                                         - (agl > cfg.H_MAX_AGL).sum())})
        sum_rows.append(row)
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / "f4_dem_nodes.csv", node_rows)
    write_csv(OUT / "f4_dem_summary.csv", sum_rows)
    keys_update("f4", {"areas_done": [r["area"] for r in sum_rows], "failed": fail})
    print(f"[F4] {len(sum_rows)} areas done; failures: {fail or 'none'}")


# ─────────────────────────────────────────────────────────────────────────────
#  F5: weather forecast vs METAR
# ─────────────────────────────────────────────────────────────────────────────

OM_HIST = "https://historical-forecast-api.open-meteo.com/v1/forecast"
IEM = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
STATION = {"icao": "VOMM", "lat": 12.9944, "lon": 80.1805}


def cmd_weather_fetch(args):
    import requests
    d = CACHE / "weather"
    d.mkdir(parents=True, exist_ok=True)
    y = args.year
    fc = d / f"om_hist_forecast_{y}.json"
    if not fc.exists():
        r = requests.get(OM_HIST, params={
            "latitude": STATION["lat"], "longitude": STATION["lon"], "start_date": f"{y}-01-01", "end_date": f"{y}-12-31",
            "hourly": "wind_speed_10m,wind_direction_10m,wind_gusts_10m,wind_speed_80m,wind_direction_80m,"
                      "precipitation,weather_code,visibility", "wind_speed_unit": "kmh", "timezone": "GMT"},
            headers=UA, timeout=180)
        r.raise_for_status()
        fc.write_bytes(r.content)
    mt = d / f"metar_{STATION['icao']}_{y}.csv"
    if not mt.exists():
        r = requests.get(IEM, params=[("station", STATION["icao"]), ("data", "sknt"), ("data", "drct"), ("data", "gust"),
                                      ("data", "vsby"), ("data", "p01i"), ("data", "wxcodes"), ("data", "metar"),
                                      ("year1", y), ("month1", 1), ("day1", 1), ("year2", y + 1), ("month2", 1), ("day2", 1),
                                      ("tz", "Etc/UTC"), ("format", "onlycomma"), ("missing", "M"), ("trace", "T"),
                                      ("report_type", 3), ("report_type", 4)], headers=UA, timeout=300)
        r.raise_for_status()
        mt.write_bytes(r.content)
    print(f"[F5] forecast {fc.stat().st_size / 1e6:.2f} MB, METAR {mt.stat().st_size / 1e6:.2f} MB")


def stats(f, o):
    f, o = np.asarray(f, float), np.asarray(o, float)
    d = f - o
    return {"n": len(d), "bias_kmh": round(float(d.mean()), 3), "mae_kmh": round(float(np.abs(d).mean()), 3),
            "rmse_kmh": round(float(math.sqrt((d ** 2).mean())), 3),
            "corr": round(float(np.corrcoef(f, o)[0, 1]), 3) if len(d) > 2 else None}


def cmd_weather(args):
    y = args.year
    fc = json.loads((CACHE / "weather" / f"om_hist_forecast_{y}.json").read_text(encoding="utf-8"))["hourly"]
    obs = metar_hourly(parse_metar_csv((CACHE / "weather" / f"metar_{STATION['icao']}_{y}.csv").read_text(encoding="utf-8")))
    times, f_ops, f_10, o_sn, hours = [], [], [], [], []
    wind_rows = []
    for i, h in enumerate(fc["time"]):
        if h not in obs or any(fc[k][i] is None for k in ("wind_speed_10m", "wind_direction_10m", "wind_gusts_10m",
                                                          "wind_speed_80m", "wind_direction_80m")):
            continue
        o = obs[h]
        for k in ("precipitation", "weather_code", "visibility"):
            fc[k][i] = fc[k][i] if fc[k][i] is not None else (0 if k != "visibility" else cfg.VIS_CLEAR_M)
        if o["vis_m"] is None:
            o["vis_m"] = cfg.VIS_CLEAR_M
        hours.append(h)
        times.append(datetime.strptime(h, "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc))
        f_ops.append(forecast_snapshot(fc, i, True))
        f_10.append(forecast_snapshot(fc, i, False))
        o_sn.append(observed_snapshot(h, o))
        wind_rows.append((i, o))
    n = len(hours)
    if n == 0:
        raise SystemExit("no overlapping forecast/observation hours")
    fi = np.array([i for i, _ in wind_rows])
    f_sp, f_dir, f_gu = (np.array(fc[k], float)[fi] for k in ("wind_speed_10m", "wind_direction_10m", "wind_gusts_10m"))
    o_sp = np.array([o["speed"] for _, o in wind_rows])
    o_gu = np.array([o["gust"] for _, o in wind_rows])
    o_dir = np.array([np.nan if o["dir"] is None else o["dir"] for _, o in wind_rows])
    o_rep = np.array([o["gust_reported"] for _, o in wind_rows])
    mon = np.array([t.month for t in times])
    # wind errors
    err_rows = []
    for season, ms in [("all", range(1, 13))] + list(MONTHS.items()):
        s = np.isin(mon, list(ms))
        err_rows.append({"season": season, "metric": "wind speed 10 m", **stats(f_sp[s], o_sp[s])})
        err_rows.append({"season": season, "metric": "gust 10 m (obs gust = speed when none reported)", **stats(f_gu[s], o_gu[s])})
        if (s & o_rep).any():
            err_rows.append({"season": season, "metric": "gust 10 m, hours with a reported gust", **stats(f_gu[s & o_rep], o_gu[s & o_rep])})
        sd = s & (f_sp > 10) & (o_sp > 10) & np.isfinite(o_dir)
        if sd.any():
            e = angle_error(f_dir[sd], o_dir[sd])
            err_rows.append({"season": season, "metric": "direction, both > 10 km/h (deg)", "n": int(sd.sum()),
                             "bias_kmh": round(float(e.mean()), 2), "mae_kmh": round(float(np.abs(e).mean()), 2),
                             "rmse_kmh": round(float(math.sqrt((e ** 2).mean())), 2), "corr": None,
                             "note": "bias/mae/rmse in degrees; p90 abs error %.1f" % np.percentile(np.abs(e), 90)})
    # gate contingency: all reasons together and each reason alone, all hours and daylight (06:30-18:30 IST) only
    day = np.array([1 <= t.hour <= 12 for t in times])
    gate_rows, per_reason = [], {}
    kinds = {"all reasons": "", "gusts": "gusts", "thunderstorm": "thunderstorm", "low visibility": "low visibility", "heavy rain": "heavy rain"}
    for label, fsn in (("forecast 80 m (planner path)", f_ops), ("forecast 10 m lifted by power law", f_10)):
        for kind, kw in kinds.items():
            fno = np.array([any(kw in r for r in s.no_go_reasons()) for s in fsn])
            ono = np.array([any(kw in r for r in s.no_go_reasons()) for s in o_sn])
            for sub, m in (("all hours", np.ones(n, bool)), ("daylight", day)):
                gate_rows.append({"forecast": label, "reason": kind, "subset": sub, **contingency(fno[m], ono[m])})
    for s in o_sn:
        for r in s.no_go_reasons():
            for kind, kw in kinds.items():
                if kw and kw in r:
                    per_reason[kind] = per_reason.get(kind, 0) + 1
    # gust threshold sweep: planner gate on obs fixed at NO_GO_GUST_KMH
    ogust = np.array([s.gust_kmh for s in o_sn])
    fgust = np.array([s.gust_kmh for s in f_ops])
    sweep = []
    for thr in np.arange(20.0, 50.1, 2.5):
        c = contingency(fgust > thr, ogust > cfg.NO_GO_GUST_KMH)
        sweep.append({"forecast_gust_threshold_kmh": float(thr), **{k: c[k] for k in (
            "false_go", "false_hold", "missed_nogo_share", "false_go_per_hour", "false_hold_per_hour")}})
    # gust gate on the unlifted 10 m values, for reference of the lift factor
    # ParetoStore replay: a mission request every hour, and only in daylight (store persists overnight)
    rp_rows = []
    for label, m in (("every hour, 24 h", np.ones(n, bool)), ("daylight hours only", day)):
        rp = replay_store([x for x, k in zip(f_ops, m) if k], [t for t, k in zip(times, m) if k])
        per = {}
        for t in rp["rebuild_times"]:
            per[t.date()] = per.get(t.date(), 0) + 1
        perday = np.array([per.get(d, 0) for d in sorted({t.date() for t in times})])
        rp_rows.append({"requests": label, "hours_replayed": rp["hours"], "rebuilds": rp["rebuilds"],
                        "rebuilds_per_day": rp["rebuilds_per_day"], "max_rebuilds_in_a_day": int(perday.max()),
                        "days_with_zero_rebuilds": int((perday == 0).sum()),
                        **{f"reason_{k}": v for k, v in rp["reasons"].items()}})
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / "f5_wind_errors.csv", err_rows)
    write_csv(OUT / "f5_gate_contingency.csv", gate_rows)
    write_csv(OUT / "f5_gust_threshold_sweep.csv", sweep)
    write_csv(OUT / "f5_store_replay.csv", rp_rows)
    hourly_rows = [{"hour_utc": h, "fcst_speed10": round(float(f_sp[k]), 1), "obs_speed10": round(float(o_sp[k]), 1),
                    "fcst_gust_flight": round(f_ops[k].gust_kmh, 1), "obs_gust_flight": round(o_sn[k].gust_kmh, 1),
                    "fcst_nogo": ";".join(f_ops[k].no_go_reasons()), "obs_nogo": ";".join(o_sn[k].no_go_reasons())}
                   for k, h in enumerate(hours) if f_ops[k].no_go_reasons() or o_sn[k].no_go_reasons()]
    write_csv(OUT / "f5_nogo_hours.csv", hourly_rows)
    keys_update("f5", {"hours_compared": n, "obs_hours_in_year": len(obs), "obs_nogo_reasons_hours": per_reason,
                       "replay": rp_rows})
    print(f"[F5] {n} hours compared; store replay {[(r['requests'], r['rebuilds_per_day']) for r in rp_rows]}; obs NO-GO reasons {per_reason}")


# ─────────────────────────────────────────────────────────────────────────────
#  Campus (F1 step 3) and scoring
# ─────────────────────────────────────────────────────────────────────────────

def cmd_campus(args):
    import shapely
    ed.load_dotenv()
    pbf = args.pbf or os.path.join(args.osm_cache, cfg.OSM_PBF_DEFAULT)
    c0 = CAMPUS["center"]
    layers = ed._layers_from_osm_file(pbf, c0[0], c0[1], 1500.0)
    b = layers["buildings"]
    # re-centre on the OSM college feature named SSN, if any
    named = [(g, r) for g, (_, r) in zip(layers["landuse"].geometry, layers["landuse"].iterrows()) if "ssn" in str(r.get("name", "")).lower()]
    named += [(g, r) for g, (_, r) in zip(b.geometry, b.iterrows()) if "ssn" in str(r.get("name", "")).lower()]
    centre = shapely.union_all([g for g, _ in named]).centroid if named else None
    lat0, lon0 = (centre.y, centre.x) if centre is not None else c0
    print(f"[Campus] {'OSM feature named SSN found' if named else 'no SSN-named feature: using approximate centre'} -> {lat0:.5f}, {lon0:.5f}")
    frame = ed.LocalFrame(lat0, lon0)
    fwd, _ = utm()
    rows = []
    for i, (geom, (_, r)) in enumerate(zip(b.geometry, b.iterrows())):
        if geom is None or geom.is_empty or geom.geom_type not in ("Polygon", "MultiPolygon"):
            continue
        cpt = geom.centroid
        x, y = frame.to_local(cpt.y, cpt.x)
        if math.hypot(float(x), float(y)) > args.campus_radius:
            continue
        gu = shapely.transform(geom, lambda xy: np.column_stack(fwd.transform(xy[:, 0], xy[:, 1])))
        tags = {k: r.get(k) for k in ("building", "building:levels", "height", "name")}
        rows.append({"row_id": i, "lat": cpt.y, "lon": cpt.x, "geom_utm": gu, "area_m2": gu.area,
                     "osm_height_m": ed.building_height_m(tags), "source": height_source(tags),
                     "building": tags["building"] or "", "name": tags["name"] or ""})
    try:
        ob_window({**CAMPUS, "center": (lat0, lon0)}, 1200.0)
        ob_for_buildings(rows, ob_load(CAMPUS["id"]))
    except Exception as exc:
        print(f"[Campus] Open Buildings unavailable ({type(exc).__name__}: {exc}); ob_height_m left empty")
        for r in rows:
            r["ob_height_m"] = np.nan
    out = [{"building_id": f"C{k + 1:03d}", "osm_row_id": r["row_id"], "name": r["name"], "building": r["building"],
            "lat": round(r["lat"], 6), "lon": round(r["lon"], 6), "footprint_m2": round(r["area_m2"], 1),
            "osm_height_m": round(r["osm_height_m"], 1), "osm_source": r["source"],
            "ob_height_m": "" if not np.isfinite(r.get("ob_height_m", np.nan)) else round(r["ob_height_m"], 1),
            "measured_height_m": "", "method": "", "notes": ""}
           for k, r in enumerate(sorted(rows, key=lambda r: -r["area_m2"]))]
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / "f1_campus_template.csv", out)
    # F4 step 3: 10 campus points for phone-GPS altitude; DEM values pre-filled
    pts = [(lat0 + dy / 111_320.0, lon0 + dx / (111_320.0 * math.cos(math.radians(lat0))))
           for dx, dy in ((0, 0), (250, 0), (-250, 0), (0, 250), (0, -250), (180, 180), (-180, 180), (180, -180), (-180, -180), (400, 0))]
    dem = {}
    if os.environ.get(cfg.OPENTOPO_ENV_KEY):
        for d in ("COP30", "SRTMGL1", "AW3D30"):
            try:
                dem[d], _ = ed.fetch_elevations(pts, [ed.OpenTopographyProvider(demtype=d)], cache_dir=str(CACHE / f"dem_{d}"))
            except Exception:
                pass
    write_csv(OUT / "f4_campus_dem_template.csv", [
        {"point": k + 1, "lat": round(la, 6), "lon": round(lo, 6),
         **{f"{d.lower()}_m": round(float(dem[d][k]), 2) for d in dem}, "gps_altitude_m": "", "notes": ""}
        for k, (la, lo) in enumerate(pts)])
    keys_update("campus", {"centre": [round(lat0, 5), round(lon0, 5)], "ssn_feature_found": bool(named), "buildings": len(out)})
    print(f"[Campus] {len(out)} buildings within {args.campus_radius:.0f} m -> f1_campus_template.csv (fill measured_height_m)")


def cmd_campus_score(args):
    rows = list(csv.DictReader(open(args.csv, encoding="utf-8")))
    use = [r for r in rows if r.get("measured_height_m", "").strip()]
    if not use:
        raise SystemExit("no measured_height_m values filled in")
    truth = [float(r["measured_height_m"]) for r in use]
    out = [{"source": "osm", **height_metrics([float(r["osm_height_m"]) for r in use], truth)}]
    ob = [(float(r["ob_height_m"]), t) for r, t in zip(use, truth) if r.get("ob_height_m", "").strip()]
    if ob:
        out.append({"source": "open_buildings", **height_metrics([a for a, _ in ob], [t for _, t in ob])})
        out.append({"source": "max(osm, open_buildings)",
                    **height_metrics([max(float(r["osm_height_m"]), float(r["ob_height_m"])) for r, _ in zip(use, truth) if r.get("ob_height_m", "").strip()],
                                     [t for _, t in ob])})
    write_csv(OUT / "f1_campus_scores.csv", out)
    for r in out:
        print(r)


# ─────────────────────────────────────────────────────────────────────────────
#  Summary
# ─────────────────────────────────────────────────────────────────────────────

def md_table(path: Path, cols=None, where=None) -> str:
    if not path.exists():
        return "_not run_\n"
    rows = [r for r in csv.DictReader(open(path, encoding="utf-8")) if where is None or where(r)]
    if not rows:
        return "_no rows_\n"
    cols = cols or list(rows[0])
    head = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    return head + "".join("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |\n" for r in rows)


def rows_of(name: str) -> list:
    p = OUT / name
    return list(csv.DictReader(open(p, encoding="utf-8"))) if p.exists() else []


def headline() -> list:
    """Plain numbers computed from the CSVs (nothing typed by hand)."""
    out = []
    sh = rows_of("f1_height_source_share.csv")
    if sh:
        n = sum(int(r["buildings"]) for r in sh)
        d = sum(int(r["n_default"]) for r in sh)
        out.append(f"- F1: {n} OSM buildings in the six 6.4 km boxes; {d / n:.1%} take their height from the type default "
                   f"(a guess), {sum(int(r['n_levels']) for r in sh) / n:.1%} from levels, {sum(int(r['n_height']) for r in sh) / n:.2%} from a height tag.")
    m = [r for r in rows_of("f1_height_vs_openbuildings.csv") if r["osm_source"] == "all"]
    for sub, label in (("confirmed_ge100m2", "buildings >= 100 m2 that Open Buildings confirms"), ("all_with_ob_height", "all buildings")):
        rr = [r for r in m if r["subset"] == sub]
        if rr:
            n = sum(int(r["n"]) for r in rr)
            out.append(f"- F1 ({label}, n={n}): OSM is lower than Open Buildings by more than 5 m for "
                       f"{sum(int(r['under_gt_5m_n']) for r in rr) / n:.1%} and by more than CLEARANCE ({cfg.CLEARANCE:g} m) for "
                       f"{sum(int(r['under_gt_clearance_n']) for r in rr) / n:.2%} of buildings (largest gap {max(float(r['max_under_m']) for r in rr):.0f} m). "
                       f"Open Buildings is a model, so these are candidates to check, not proven errors.")
    c = rows_of("f2_completeness_by_area.csv")
    if c:
        out.append(f"- F1 on the planner's 200 m cells ({sum(int(r['cells']) for r in c)} nodes): Open Buildings' tallest roof exceeds the OSM-based cell height by more than "
                   f"CLEARANCE in {sum(int(r['cells_ob_taller_gt_clearance']) for r in c)} cells; the planned flight altitude is below that roof in "
                   f"{sum(int(r['cells_flight_below_ob_roof']) for r in c)} cells ({sum(int(r['cells_flight_below_ob_p95_roof']) for r in c)} when the 95th-percentile roof is used instead of the maximum).")
        out.append("- F2 completeness (Open Buildings-built cells that also contain OSM footprints): " +
                   ", ".join(f"{r['area']} {float(r['completeness_cells']):.0%}" for r in c) + ".")
    z = keys_get().get("f3")
    if z:
        out.append(f"- F3: {z['features']} OSM restricted features exported ({z['unique_geometries']} unique); OSM zones cover "
                   f"{z['maa_5km']['coverage_share']:.0%} of the 5 km circle around the airport reference point where OSM data exist "
                   f"(the planner has no airport buffer unless --manual-nfz is on). Mix: {z['by_kind']}.")
    d = rows_of("f4_dem_summary.csv")
    if d:
        out.append("- F4: COP30 minus SRTMGL1 p95 |diff| " + f"{min(float(r['cop30_minus_srtm_p95_abs_m']) for r in d):.1f}-{max(float(r['cop30_minus_srtm_p95_abs_m']) for r in d):.1f} m, "
                   f"minus AW3D30 {min(float(r['cop30_minus_aw3d30_p95_abs_m']) for r in d):.1f}-{max(float(r['cop30_minus_aw3d30_p95_abs_m']) for r in d):.1f} m (all six areas); "
                   f"nodes already blocked above 120 m AGL: {sum(int(r['nodes_already_blocked_gt_120m']) for r in d)}; "
                   f"extra nodes that would pass 120 m if COP30 reads high: {sum(int(r['nodes_that_would_exceed_120m_if_cop30_is_high']) for r in d)}.")
    w = [r for r in rows_of("f5_wind_errors.csv") if r["season"] == "all"]
    g = [r for r in rows_of("f5_gate_contingency.csv") if r["forecast"].startswith("forecast 80") and r["reason"] == "all reasons"]
    if w and g:
        sp = next(r for r in w if r["metric"] == "wind speed 10 m")
        out.append(f"- F5 wind speed (10 m, {sp['n']} hours): forecast minus METAR bias {sp['bias_kmh']} km/h, MAE {sp['mae_kmh']} km/h.")
        for r in g:
            out.append(f"- F5 gate, {r['subset']}: observed NO-GO {r['obs_nogo_hours']} h of {r['hours']}; forecast said GO in {r['false_go']} of them "
                       f"(missed {float(r['missed_nogo_share']):.0%}); forecast said HOLD in {r['false_hold']} h that were observed GO "
                       f"({float(r['false_hold_per_hour']):.0%} of all hours).")
    rp = rows_of("f5_store_replay.csv")
    if rp:
        out.append("- F5 store: " + "; ".join(f"{r['requests']}: {r['rebuilds_per_day']} rebuilds/day" for r in rp) + ".")
    return out


def cmd_summary(args):
    k = keys_get()
    confirmed = lambda r: r["subset"] == "confirmed_ge100m2"
    parts = ["# Plan F summary: are the planner's inputs true?\n",
             f"\nGenerated {datetime.now():%Y-%m-%d %H:%M}. Every number comes from the CSVs in this folder; steps that did not run say so.\n",
             "\n## Headlines\n\n", "\n".join(headline()) + "\n",
             "\n## F1 building heights (OSM vs Open Buildings 2.5D Temporal 2023)\n\n### Where the heights come from\n\n",
             md_table(OUT / "f1_height_source_share.csv"),
             "\n### OSM minus Open Buildings per building (negative = OSM too low), buildings >= 100 m2 confirmed by Open Buildings\n\n",
             md_table(OUT / "f1_height_vs_openbuildings.csv",
                      ["area", "osm_source", "n", "bias_m", "mae_m", "under_gt_5m_share", "under_gt_clearance_share", "max_under_m"], confirmed),
             "\nFull table (all buildings too): `f1_height_vs_openbuildings.csv`.\n",
             "\n### F1 + F2 on the planner's 200 m cells\n\n", md_table(OUT / "f2_completeness_by_area.csv"),
             "\nFiles to look at on satellite imagery: `f1_worst_height_cells.csv` (OB roof far above OSM), `f2_worst_cells.csv` (OB built, OSM empty). "
             "Check-by-hand sample: `f1_sample_for_checking.csv`. Campus: `f1_campus_template.csv`, then `python data_validation.py campus-score <filled.csv>`.\n",
             "\n## F3 restricted zones\n\n```\n" + json.dumps(k.get("f3", "not run"), indent=1) + "\n```\n",
             "\nExported for the manual Digital Sky overlay: `f3_restricted_zones.geojson` (+ `.csv`), `f3_manual_zone_centres.geojson`. Steps are in `plans/F_input_data_validation.md`.\n",
             "\n## F4 DEM\n\n", md_table(OUT / "f4_dem_summary.csv"),
             "\nCampus GPS check: `f4_campus_dem_template.csv` (fill `gps_altitude_m` with the phone reading).\n",
             "\n## F5 weather (Open-Meteo historical forecast vs METAR VOMM, 2025)\n\n### Wind errors (forecast minus METAR; direction rows are in degrees)\n\n",
             md_table(OUT / "f5_wind_errors.csv"),
             "\n### GO / NO-GO contingency (false GO = forecast GO while observed NO-GO)\n\n",
             md_table(OUT / "f5_gate_contingency.csv", ["forecast", "reason", "subset", "hours", "obs_nogo_hours", "fcst_nogo_hours", "false_go", "false_hold",
                                                        "missed_nogo_share", "false_hold_per_hour"],
                      lambda r: r["forecast"].startswith("forecast 80")),
             "\n### Forecast gust threshold sweep (observed gate fixed at config.NO_GO_GUST_KMH)\n\n", md_table(OUT / "f5_gust_threshold_sweep.csv"),
             "\n### ParetoStore replay (a mission request each hour through the real staleness rules)\n\n", md_table(OUT / "f5_store_replay.csv"),
             "\n## Limits\nOpen Buildings heights are satellite model estimates at 4 m effective resolution, not a survey; its maximum over a 200 m cell is biased high by single noisy pixels. "
             "METAR reports a gust only when it is at least 10 kt above the mean, so hours without a reported gust have an unknown real gust: "
             "the observed NO-GO count for gusts is a floor, and 'false HOLD' is partly that missing information. "
             "The weather check is one station (airport, 10 m anemometer, open terrain). OSM is a Dec 2026 snapshot. F6 (population) not done.\n"]
    (OUT / "summary.md").write_text("".join(parts), encoding="utf-8")
    print(f"[summary] wrote {OUT / 'summary.md'}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--osm-cache", default=cfg.CACHE_DIR, help="folder holding osm_<lat>_<lon>_4500.gpkg (default: cache/)")
    p.add_argument("--areas", help="comma-separated area ids (default: all 6)")
    sub = p.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("ob-fetch")
    o.add_argument("--campus", action="store_true", help="also fetch the campus window")
    b = sub.add_parser("buildings")
    b.add_argument("--sample", type=int, default=30, help="buildings per area for the check sample")
    sub.add_parser("zones")
    sub.add_parser("dem")
    for n in ("weather-fetch", "weather"):
        w = sub.add_parser(n)
        w.add_argument("--year", type=int, default=2025)
    c = sub.add_parser("campus")
    c.add_argument("--pbf", help="OSM extract (default <osm-cache>/pbf/southern-zone-latest.osm.pbf)")
    c.add_argument("--campus-radius", type=float, default=500.0)
    s = sub.add_parser("campus-score")
    s.add_argument("csv", help="filled f1_campus_template.csv")
    sub.add_parser("summary")
    args = p.parse_args(argv)
    {"ob-fetch": cmd_ob_fetch, "buildings": cmd_buildings, "zones": cmd_zones, "dem": cmd_dem,
     "weather-fetch": cmd_weather_fetch, "weather": cmd_weather, "campus": cmd_campus,
     "campus-score": cmd_campus_score, "summary": cmd_summary}[args.cmd](args)


if __name__ == "__main__":
    main()

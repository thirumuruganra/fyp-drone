"""
Plan E batch driver: many ArduCopter SITL flights in parallel (built-in `quad` physics, any --speedup).

    python sitl_validation_batch.py fly missions/<run_id> [...] --batch e1 --repeats 3 --parallel 8 --speedup 5
    python sitl_validation_batch.py fly missions/<run_id> --batch e2 --fault rc_loss --variant smartrtl
    python sitl_validation_batch.py fly missions/<run_id> --batch e3b --sweep --speedup 1 --wind-dir 90
    python sitl_validation_batch.py hover --batch e3 --dirs 0 90 180 270 --repeats 3
    python sitl_validation_batch.py latency missions/<run_id> --runs 20

Per flight: own SITL (own cwd, ports 5762/5763 + 10 x slot) with the mission's wind (SIM_WIND_*, turbulence
0.3 x speed) and any fault/variant parameters in a per-case defaults file, the unchanged sitl_mission_runner.py,
and (faults) `sitl_wind_sweep.py set` injecting the fault.  Evaluation uses the built-in physics' true position
(`sim_state.csv`).  Results: runs/validation/<batch>/results.csv (+ the run directories).
Run inside WSL (SITL binary: $FYP_ARDUPILOT_DIR/build/sitl/bin/arducopter, default ~/ardupilot).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import queue
import re
import shutil
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import _paths
import sim_config as scfg

AP = Path(os.environ.get("FYP_ARDUPILOT_DIR", Path.home() / "ardupilot"))
SITL_BIN = AP / "build/sitl/bin/arducopter"
WORK = Path(os.environ.get("FYP_SITL_WORK", Path.home() / "e_work"))        # per-slot cwd (eeprom, logs)
TURB_RATIO = 0.3                                                            # SIM_WIND_TURB = ratio x speed
HOME_FALLBACK = "12.978683,80.254140,3.816,0"                               # hover tests: no map needed

# fault name -> [(when, SITL param, value)].  when: "mid" = half way through the route items, "t0" = AUTO start.
FAULTS = {
    "rc_loss": [("mid", "SIM_RC_FAIL", 1)],
    "rc_loss_early": [("seq2", "SIM_RC_FAIL", 1)],                         # during the take-off climb
    "gps_loss": [("mid", "SIM_GPS1_ENABLE", 0)],
    "gps_glitch": [("mid", "SIM_GPS1_GLTCH_X", 0.0005)],                  # degrees of latitude, ~55 m
    "batt_low": [("mid", "SIM_BATT_VOLTAGE", 10.6)],                      # below BATT_LOW_VOLT
    "batt_crit": [("mid", "SIM_BATT_VOLTAGE", 10.0)],                     # below BATT_CRT_VOLT
    "weak_motor": [("mid", "SIM_ENGINE_MUL", 0.7), ("mid", "SIM_ENGINE_FAIL", 1)],
    "fence": [("t0", "FENCE_RADIUS", "half_distance"), ("t0", "FENCE_ENABLE", 1)],
}
# failsafe variants layered over sitl_overrides.parm (name -> param lines)
VARIANTS = {
    # ArduPilot's own defaults for these parameters, spelled out because sitl_overrides.parm now sets the smartrtl values
    "default": {"FS_THR_ENABLE": 1, "BATT_LOW_VOLT": 10.5, "BATT_CRT_VOLT": 0, "BATT_FS_LOW_ACT": 0, "BATT_FS_CRT_ACT": 0,
                "FENCE_ACTION": 1},
    "rtl": {"FS_THR_ENABLE": 1, "BATT_LOW_VOLT": 10.8, "BATT_CRT_VOLT": 10.2, "BATT_FS_LOW_ACT": 2, "BATT_FS_CRT_ACT": 1,
            "FENCE_ACTION": 1},   # 3S: 3.6 / 3.4 V per cell
    "smartrtl": {"BATT_LOW_VOLT": 10.8, "BATT_CRT_VOLT": 10.2, "FS_THR_ENABLE": 4, "BATT_FS_LOW_ACT": 3,
                 "BATT_FS_CRT_ACT": 4, "FENCE_ACTION": 3},   # 3 = SmartRTL or RTL; 4 = SmartRTL or Land; no SmartRTL option for FS_EKF_ACTION
}


def fault_events(fault: str, meta: dict) -> list:
    """[(WHEN for `set`, NAME, VALUE)] for this mission; mid = the middle route item."""
    mid = (3 + len(meta["items"]) - 2) // 2
    half = round(depot_dest_m(meta) / 2, 1)
    return [(f"seq{mid}" if w == "mid" else w, n, half if v == "half_distance" else v) for w, n, v in FAULTS[fault]]


def depot_dest_m(meta: dict) -> float:
    from sitl_mission_runner import haversine_m
    d, e = meta["pads"]["depot"], meta["pads"]["dest"]
    return haversine_m(d["lat"], d["lon"], e["lat"], e["lon"])


def wind_params(meta: dict, dir_deg=None, speed_ms=None) -> dict:
    w = meta["weather"]
    v = w["wind_speed_kmh"] / 3.6 if speed_ms is None else speed_ms
    if v <= 0:
        return {}
    return {"SIM_WIND_SPD": round(v, 3), "SIM_WIND_DIR": w["wind_dir_from_deg"] if dir_deg is None else dir_deg,
            "SIM_WIND_TURB": round(TURB_RATIO * v, 3), "SIM_WIND_TC": 2.0}


def start_sitl(slot: int, home: str, params: dict, speedup: float, cwd: Path):
    cwd.mkdir(parents=True, exist_ok=True)
    (cwd / "eeprom.bin").unlink(missing_ok=True)
    parm = cwd / "case.parm"
    parm.write_text("".join(f"{k} {v}\n" for k, v in params.items()), encoding="utf-8")
    d = AP / "Tools/autotest/default_params"
    log = open(cwd / "sitl.log", "w")
    port = 5762 + 10 * slot
    proc = subprocess.Popen(
        [str(SITL_BIN), "-w", "--model", "quad", "--speedup", str(speedup), "--home", home,
         "--defaults", f"{d / 'copter.parm'},{_paths.SITL_OVERRIDES},{parm}",
         "--serial0", f"udpclient:127.0.0.1:{14550 + 10 * slot}", "--serial1", f"tcp:{port}", "--serial2", f"tcp:{port + 1}"],
        cwd=cwd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    end = time.time() + 30
    while time.time() < end:
        import socket
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return proc, port
        time.sleep(0.5)
    proc.kill()
    raise RuntimeError(f"SITL slot {slot} never opened port {port}")


def stop_proc(proc):
    if proc is not None and proc.poll() is None:
        import signal
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)


def modes_flown(events_csv: Path) -> str:
    if not events_csv.exists():
        return ""
    with open(events_csv, newline="", encoding="utf-8") as fh:
        modes = [r["name"] for r in csv.DictReader(fh) if r["kind"] == "mode"]
    return ">".join(m for i, m in enumerate(modes) if i == 0 or m != modes[i - 1])


def run_case(case: dict, slots: "queue.Queue") -> dict:
    slot = slots.get()
    sim = Path(__file__).resolve().parent
    py = sys.executable
    out_root = _paths.RUNS_DIR / "validation" / case["batch"]
    sitl = ev = None
    try:
        meta = json.loads((Path(case["mission"]) / "mission.json").read_text(encoding="utf-8"))
        depot = meta["pads"]["depot"]
        home = f"{depot['lat']:.7f},{depot['lon']:.7f},{meta['h_home_amsl_m']:.3f},0"
        params = {**wind_params(meta, case.get("wind_dir"), case.get("wind_ms")), **VARIANTS[case["variant"]]}
        cwd = WORK / f"slot{slot}"
        sitl, port = start_sitl(slot, home, params, case["speedup"], cwd)
        url = f"tcp:127.0.0.1:{port}"
        for stale in ("events.csv", "wind_steps.csv"):
            (cwd / stale).unlink(missing_ok=True)
        helper = None
        if case["fault"]:
            ev_args = [a for e in fault_events(case["fault"], meta) for a in ("--event", *map(str, e))]
            helper = [py, str(sim / "sitl_wind_sweep.py"), "set", "--url", f"tcp:127.0.0.1:{port + 1}",
                      "--out", str(cwd / "events.csv"), *ev_args]
        elif case.get("sweep"):
            helper = [py, str(sim / "sitl_wind_sweep.py"), "step", "--url", f"tcp:127.0.0.1:{port + 1}",
                      "--out", str(cwd / "wind_steps.csv"), "--dwell-s", str(case["sweep_dwell_s"]),
                      "--dir-deg", str(case["wind_dir"]), "--speeds", *map(str, case["sweep_speeds"])]
        if helper:
            ev = subprocess.Popen(helper, cwd=sim, stdout=open(cwd / "helper.log", "w"), stderr=subprocess.STDOUT)
        t0 = time.time()
        r = subprocess.run([py, "-u", str(sim / "sitl_mission_runner.py"), case["mission"], "--url", url,
                            "--no-gz-log", "--timeout", str(case["timeout_s"])],
                           cwd=sim, capture_output=True, text=True, timeout=case["timeout_s"] + 120)
        wall_s = time.time() - t0
        if ev is not None:
            try:
                ev.wait(20)
            except subprocess.TimeoutExpired:
                ev.kill()
        m = re.search(r"Run logs → (\S.*)", r.stdout)
        if not m:
            return {**case, "ok": False, "error": (r.stdout + r.stderr)[-300:]}
        run_dir = Path(m.group(1).strip())
        return finish_case(case, run_dir, out_root, cwd, wall_s, r.returncode)
    except Exception as exc:                                                   # one bad flight must not stop a batch
        return {**case, "ok": False, "error": f"{type(exc).__name__}: {exc}"}
    finally:
        stop_proc(ev)
        stop_proc(sitl)
        slots.put(slot)


def finish_case(case, run_dir: Path, out_root: Path, cwd: Path, wall_s: float, rc: int) -> dict:
    import evaluate_gazebo_run as ev
    ekf = ev.evaluate(run_dir, plots=False, prefer="mavlink")
    m = ev.evaluate(run_dir, plots=False, prefer="sim")                       # true position; writes metrics.json
    row = {**{k: v for k, v in case.items() if k not in ("mission", "sweep_speeds")},
           "mission": Path(case["mission"]).name, "ok": True, "runner_rc": rc, "wall_s": round(wall_s, 1),
           "xtrack_p95_ekf_m": ekf["xtrack_p95_m"], "modes": modes_flown(cwd / "events.csv"),
           **{k: m[k] for k in ("status", "completed", "landing_offset_m", "flight_time_s", "xtrack_rmse_m",
                               "xtrack_p95_m", "xtrack_max_m", "vert_rmse_m", "vert_max_abs_m",
                               "min_roof_clearance_m", "roof_violations", "restricted_incursions",
                               "planned_distance_m", "flown_distance_m", "point_type")}}
    region = json.loads((run_dir / "mission.json").read_text(encoding="utf-8"))["region_id"]
    xyz = ev.load_track(run_dir, ev.RegionBundle.load(region), "sim")[2]
    row["end_xy_from_depot_m"] = round(float(np.hypot(*xyz[-1, :2])), 1)
    row["max_alt_m"] = round(float(xyz[:, 2].max()), 1)
    final = out_root / run_dir.name
    out_root.mkdir(parents=True, exist_ok=True)
    for name in ("wind_steps.csv", "events.csv"):
        if (cwd / name).exists():
            shutil.copy(cwd / name, run_dir / name)
    shutil.move(str(run_dir), str(final))
    row["run_dir"] = str(final)
    return row


# ── commands ──────────────────────────────────────────────────────────────────

def write_rows(batch_dir: Path, rows: list) -> None:
    batch_dir.mkdir(parents=True, exist_ok=True)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(batch_dir / "results.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def cmd_fly(a) -> int:
    cases = []
    for mission in a.missions:
        for fault in a.fault or [None]:
            for variant in a.variant:
                for rep in range(a.repeats):
                    base = {"batch": a.batch, "mission": str(Path(mission).resolve()), "repeat": rep, "fault": fault,
                            "variant": variant, "speedup": a.speedup, "timeout_s": a.timeout, "wind_dir": a.wind_dir,
                            "sweep": a.sweep, "sweep_dwell_s": a.sweep_dwell_s, "sweep_speeds": a.sweep_speeds}
                    cases.append({**base, "id": f"{Path(mission).name}_{fault}_{variant}_{rep}"})
    slots = queue.Queue()
    for i in range(a.slot_base, a.slot_base + a.parallel):
        slots.put(i)
    rows = []
    with ThreadPoolExecutor(a.parallel) as pool:
        for i, row in enumerate(pool.map(lambda c: run_case(c, slots), cases), 1):
            rows.append(row)
            print(f"[Batch] {i}/{len(cases)} {row['id']}: " + (
                f"{row['status']} completed={row['completed']} xt95={row['xtrack_p95_m']} viol={row['roof_violations']} "
                f"modes={row['modes']}" if row["ok"] else f"FAILED {row['error']}"), flush=True)
            write_rows(_paths.RUNS_DIR / "validation" / a.batch, rows)
    return 0


def cmd_hover(a) -> int:
    sim = Path(__file__).resolve().parent
    slots = queue.Queue()
    for i in range(a.slot_base, a.slot_base + a.parallel):
        slots.put(i)
    out = _paths.RUNS_DIR / "validation" / a.batch
    out.mkdir(parents=True, exist_ok=True)

    def one(job):
        slot = slots.get()
        proc = None
        try:
            d, rep = job
            cwd = WORK / f"slot{slot}"
            proc, port = start_sitl(slot, HOME_FALLBACK, {}, a.speedup, cwd)
            f = out / f"hover_dir{d}_rep{rep}.csv"
            subprocess.run([sys.executable, str(sim / "sitl_wind_sweep.py"), "hover", "--url", f"tcp:127.0.0.1:{port}",
                            "--dir-deg", str(d), "--out", str(f), "--dwell-s", str(a.dwell_s)],
                           cwd=sim, stdout=open(out / f"hover_dir{d}_rep{rep}.log", "w"), stderr=subprocess.STDOUT, timeout=1800)
            return f.exists()
        finally:
            stop_proc(proc)
            slots.put(slot)
    jobs = [(d, r) for d in a.dirs for r in range(a.repeats)]
    with ThreadPoolExecutor(a.parallel) as pool:
        print("[Hover] done:", list(pool.map(one, jobs)))
    return 0


def rtl_return_rows(meta: dict, bundle, checker) -> list:
    """Plain RTL from every route item: straight line to the depot at the current altitude (cruise > RTL_ALT_M).
    One row per item: roof clearance on that line (planner rule: >= SIM_ROOF_CLEARANCE_M), restricted zones crossed,
    and the altitude (m above home) that line would need to clear its roofs with that margin."""
    import shapely
    pf, depot = bundle.planner_frame, meta["pads"]["depot"]
    d_xy = tuple(float(v) for v in pf.to_local(depot["lat"], depot["lon"]))
    zones = [shapely.transform(g, lambda xy: np.column_stack(pf.to_local(xy[:, 1], xy[:, 0])))
             for g in bundle.layer("restricted").geometry if g is not None and g.geom_type in ("Polygon", "MultiPolygon")]
    rows = []
    for it in meta["items"][3:-1]:                                                  # route items + above-destination
        z = it["alt"] + meta["h_home_amsl_m"]
        p_xy = tuple(float(v) for v in pf.to_local(it["lat"], it["lon"]))
        r = checker.segment(p_xy, d_xy, z, z, check_terrain=False, check_ceiling=False)
        line = shapely.LineString([p_xy, d_xy])
        rows.append({"item": it["index"], "alt_above_home_m": round(it["alt"], 1),
                     "min_roof_clearance_m": None if math.isinf(r.min_roof_clearance_m) else round(r.min_roof_clearance_m, 1),
                     "roof_ok": r.ok, "restricted_zones_crossed": sum(bool(line.intersects(zn)) for zn in zones),
                     "alt_needed_above_home_m": None if r.ok else round(it["alt"] + scfg.SIM_ROOF_CLEARANCE_M - r.min_roof_clearance_m, 1)})
    return rows


def cmd_rtl(a) -> int:
    from route_clearance import ClearanceChecker
    from sim_region import RegionBundle
    rows = []
    for m in a.missions:
        meta = json.loads((Path(m) / "mission.json").read_text(encoding="utf-8"))
        bundle = RegionBundle.load(meta["region_id"])
        checker = ClearanceChecker.from_bundle(bundle)
        pts = rtl_return_rows(meta, bundle, checker)
        bad = [r for r in pts if not r["roof_ok"] or r["restricted_zones_crossed"]]
        rows.append({"mission": Path(m).name, "points": len(pts), "roof_unsafe": sum(not r["roof_ok"] for r in pts),
                     "nfz_crossed": sum(bool(r["restricted_zones_crossed"]) for r in pts),
                     "worst_roof_clearance_m": min((r["min_roof_clearance_m"] for r in pts if r["min_roof_clearance_m"] is not None), default=None),
                     "max_alt_needed_above_home_m": max((r["alt_needed_above_home_m"] for r in bad if r["alt_needed_above_home_m"]), default=None)})
        print("[RTL]", rows[-1], flush=True)
    write_rows(_paths.RUNS_DIR / "validation" / a.batch, rows)
    return 0


def percentile(vals, q):
    return float(np.percentile(vals, q)) if len(vals) else math.nan


def cmd_latency(a) -> int:
    """Tags in → Tier 2 pick → mission built + checked + written → uploaded and read back, over SITL TCP."""
    import io
    from contextlib import redirect_stdout
    import run_sim_mission as rsm
    from module4_tier2_payload import PAYLOAD_PRESETS, TierTwoSelector
    from pareto_store import front_from_record
    from route_clearance import connect_pad
    from sim_mission_export import build_sim_mission
    from sim_region import RegionBundle
    from sitl_mission_runner import SitlLink, verify_readback
    meta = json.loads((Path(a.mission) / "mission.json").read_text(encoding="utf-8"))
    bundle = RegionBundle.load(meta["region_id"])
    weather = rsm.WeatherSnapshot.from_dict(meta["weather"])
    G, checker, key = rsm.build_graph(bundle, a.spacing_m, weather)
    dest = next(p for p in bundle.pads["destinations"] if p["name"] == meta["pads"]["dest"]["name"])
    dep, dst = connect_pad(G, bundle.pads["depot"], checker), connect_pad(G, dest, checker)
    store = rsm.ParetoStore(str(bundle.root / "fronts"))
    record, rebuilt, _ = store.get_or_build(
        G, dep.node, dst.node, location=f"sim-{bundle.region_id}", weather=weather, max_explored=200_000,
        extra_identity={"bundle_hash": bundle.bundle_hash, "graph_key": key, "hard_clearance": True},
        valid_hours=scfg.SIM_FRONT_VALID_HOURS)
    if rebuilt:
        print("[Latency] WARNING: front was rebuilt, not reused; rerun for clean numbers")
    selector = TierTwoSelector(front_from_record(record), no_go_reasons=weather.no_go_reasons())
    proc, port = start_sitl(a.slot, f"{bundle.depot[0]:.7f},{bundle.depot[1]:.7f},{bundle.h_home:.3f},0", {}, 1.0, WORK / "latency")
    rows = []
    try:
        link = SitlLink(f"tcp:127.0.0.1:{port}")
        link.set_intervals()
        link.wait_home()
        presets = list(PAYLOAD_PRESETS)
        for i in range(a.runs):
            name = presets[i % len(presets)]
            tags = tuple(PAYLOAD_PRESETS[name][k] for k in "FWUP")
            t0 = time.perf_counter()
            with redirect_stdout(io.StringIO()):
                sel = selector.select_detailed(*tags, graph=G, output_name=name, output_dir=str(WORK / "latency/sel"))
            t1 = time.perf_counter()
            out = rsm.plan_mission(bundle, G, checker, record, sel, bundle.pads["depot"], dest, f"latency_{i}",
                                   WORK / "latency/missions", {"weather": weather.to_dict(), "label": name})
            t2 = time.perf_counter()
            items = build_sim_mission(sel.path, bundle.pads["depot"], dest, bundle.h_home)
            link.upload(items)
            diffs = verify_readback(items, link.download())
            t3 = time.perf_counter()
            rows.append({"run": i, "preset": name, "tier2_ms": round(1e3 * (t1 - t0), 2),
                         "plan_check_write_ms": round(1e3 * (t2 - t1), 1), "upload_readback_ms": round(1e3 * (t3 - t2), 1),
                         "total_ms": round(1e3 * (t3 - t0), 1), "readback_ok": not diffs})
    finally:
        stop_proc(proc)
    out_dir = _paths.RUNS_DIR / "validation" / "e6"
    write_rows(out_dir, rows)
    tot = [r["total_ms"] for r in rows]
    print(f"[Latency] {len(rows)} runs, total ms: mean {statistics.mean(tot):.1f}, p95 {percentile(tot, 95):.1f}, max {max(tot):.1f}; "
          f"readback ok {sum(r['readback_ok'] for r in rows)}/{len(rows)}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fly")
    f.add_argument("missions", nargs="+")
    f.add_argument("--batch", required=True)
    f.add_argument("--repeats", type=int, default=1)
    f.add_argument("--parallel", type=int, default=8)
    f.add_argument("--slot-base", type=int, default=0, help="first SITL slot (ports 5762+10 x slot); offset to run two batches at once")
    f.add_argument("--speedup", type=float, default=5.0)
    f.add_argument("--timeout", type=float, default=1500.0, help="wall seconds per flight (runner)")
    f.add_argument("--fault", nargs="+", choices=sorted(FAULTS), help="one or more; every mission x fault x variant")
    f.add_argument("--variant", nargs="+", choices=sorted(VARIANTS), default=["default"])
    f.add_argument("--sweep", action="store_true", help="step the wind during the flight (speedup 1)")
    f.add_argument("--sweep-speeds", type=float, nargs="+", default=[0, 2, 4, 6, 8, 10, 12, 14])
    f.add_argument("--sweep-dwell-s", type=float, default=25.0)
    f.add_argument("--wind-dir", type=float, default=None, help="override the mission's wind direction (from, deg)")
    h = sub.add_parser("hover")
    h.add_argument("--batch", required=True)
    h.add_argument("--dirs", type=float, nargs="+", default=[0, 90, 180, 270])
    h.add_argument("--repeats", type=int, default=3)
    h.add_argument("--parallel", type=int, default=8)
    h.add_argument("--slot-base", type=int, default=0)
    h.add_argument("--speedup", type=float, default=5.0)
    h.add_argument("--dwell-s", type=float, default=30.0)
    r = sub.add_parser("rtl", help="offline: is a straight RTL from each route item clear of roofs / restricted zones?")
    r.add_argument("missions", nargs="+")
    r.add_argument("--batch", default="e2_rtl_analytic")
    lat = sub.add_parser("latency")
    lat.add_argument("mission")
    lat.add_argument("--runs", type=int, default=20)
    lat.add_argument("--spacing-m", type=float, default=200.0)
    lat.add_argument("--slot", type=int, default=0)
    a = p.parse_args(argv)
    return {"fly": cmd_fly, "hover": cmd_hover, "latency": cmd_latency, "rtl": cmd_rtl}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())

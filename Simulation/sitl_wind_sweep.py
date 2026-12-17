"""
Gust-limit sweep (Plan A, gust step 1): raise ArduPilot SITL wind in steps while the
normal runner flies a mission, then read cross-track error and tilt per step.

Wind (SIM_WIND_SPD / _TURB / _DIR) only acts in the built-in physics (`--model quad`);
with `--model JSON` the wind comes from the Gazebo world instead.

    # SITL (WSL): arducopter -w --model quad --speedup 1 --home <depot lat,lon,AMSL,0> \\
    #     --defaults .../copter.parm,gazebo/sitl_overrides.parm --serial1 tcp:5762 --serial2 tcp:5763
    python sitl_mission_runner.py missions/<run> --no-gz-log --allow-fixture     # terminal A
    python sitl_wind_sweep.py step --url tcp:127.0.0.1:5763 --out wind_steps.csv  # terminal B (arm first)
    python sitl_wind_sweep.py analyse runs/<run> wind_steps.csv                   # after landing

`analyse` joins the steps with the run's attitude.csv / global_position.csv and prints one
row per step: max cross-track to the planned route, max roll/pitch, and the first step
that crosses a limit.  The limits are PLACEHOLDERS (see --help), set them with the guide.

Plan E additions (autopilot time, so they hold at any `--speedup`):
    python sitl_wind_sweep.py set --url tcp:127.0.0.1:5763 --event seq5 SIM_RC_FAIL 1 --out events.csv
        any `NAME VALUE` during the runner's AUTO flight; WHEN = t<sec after AUTO start> | seq<mission item>;
        also logs every flight-mode change (the failsafe response)
    python sitl_wind_sweep.py hover --url tcp:127.0.0.1:5762 --dir-deg 90 --out hover_90.csv
        take off, hold one point in GUIDED, step the wind, max position error + tilt per step (no mission)
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import time
from pathlib import Path

import numpy as np

import sim_config as scfg


def schedule(speeds_ms, dwell_s: float, turb_ratio: float) -> list[dict]:
    """One row per step: mean wind and turbulence (m/s), start offset (s) from the first step."""
    return [{"t_off_s": i * dwell_s, "wind_ms": float(v), "turb_ms": round(turb_ratio * v, 3)}
            for i, v in enumerate(speeds_ms)]


def first_limit(rows: list[dict], xt_limit_m: float, tilt_limit_deg: float, err_key: str = "max_xtrack_m"):
    """First step whose max cross-track (hover: max_err_m) or tilt exceeds its limit (None = never)."""
    return next((r for r in rows if r[err_key] > xt_limit_m or r["max_tilt_deg"] > tilt_limit_deg), None)


def parse_when(text: str) -> tuple:
    """'t30' = 30 s of autopilot time after AUTO starts; 'seq5' = once mission item 5 is current."""
    for kind, cast in (("seq", int), ("t", float)):
        if text.startswith(kind):
            return kind, cast(text[len(kind):])
    raise ValueError(f"event time {text!r}: use t<seconds> or seq<item>")


def is_due(when: tuple, t_s: float, seq) -> bool:
    return t_s >= when[1] if when[0] == "t" else seq is not None and seq >= when[1]


def local_offset_m(lat0: float, lon0: float, lat: float, lon: float) -> float:
    """Horizontal distance (m) between two nearby lat/lon points (equirectangular)."""
    dn = (lat - lat0) * 111320.0
    de = (lon - lon0) * 111320.0 * math.cos(math.radians(lat0))
    return math.hypot(dn, de)


def run_steps(args) -> int:
    from sitl_mission_runner import SitlLink                    # sets the MAVLink env vars
    link = SitlLink(args.url)
    steps = schedule(args.speeds, args.dwell_s, args.turb_ratio)
    wait_auto(link)
    for name, val in (("SIM_WIND_DIR", args.dir_deg), ("SIM_WIND_TC", 2.0)):
        link.set_param(name, val)
    t0, out = time.time(), []
    for s in steps:
        while time.time() - t0 < s["t_off_s"]:
            link.recv(timeout=0.5)
        ok = link.set_param("SIM_WIND_SPD", s["wind_ms"]) and link.set_param("SIM_WIND_TURB", s["turb_ms"])
        out.append(dict(s, wall_s=round(time.time(), 3), param_ok=int(ok)))
        print(f"[Sweep] wind {s['wind_ms']} m/s turb {s['turb_ms']} m/s (set={ok})")
        if not link.m.motors_armed():
            print("[Sweep] vehicle disarmed, stopping")
            break
    while time.time() - t0 < steps[-1]["t_off_s"] + args.dwell_s and link.m.motors_armed():
        link.recv(timeout=0.5)
    link.set_param("SIM_WIND_SPD", 0)
    link.set_param("SIM_WIND_TURB", 0)
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    return 0


def wait_auto(link) -> None:
    print("[Sweep] waiting for AUTO + armed …")
    while not (link.m.motors_armed() and link.m.flightmode == "AUTO"):
        link.recv({"HEARTBEAT"}, timeout=1.0)


def run_events(args) -> int:
    from sitl_mission_runner import SitlLink
    link = SitlLink(args.url)
    link.set_intervals()                           # stream rates are per serial port
    pending = [(parse_when(w), n, float(v)) for w, n, v in args.event]
    wait_auto(link)
    t0, seq, mode, rows, t_s = link.sim_ms, None, link.m.flightmode, [], 0.0

    def log(kind, name, value, ok=""):
        rows.append({"kind": kind, "wall_s": round(time.time(), 3), "sim_s": round(t_s, 2),
                     "name": name, "value": value, "ok": ok})
    log("mode", mode, "")
    while link.m.motors_armed() and t_s < args.timeout_s:
        msg = link.recv(timeout=0.5)
        t_s = (link.sim_ms - t0) / 1000.0
        if msg is not None and msg.get_type() == "MISSION_CURRENT":
            seq = msg.seq
        if link.m.flightmode != mode:
            mode = link.m.flightmode
            log("mode", mode, "")
            print(f"[Events] t={t_s:.1f}s mode → {mode}")
        for ev in [e for e in pending if is_due(e[0], t_s, seq)]:
            pending.remove(ev)
            ok = link.set_param(ev[1], ev[2])
            log("param", ev[1], ev[2], int(ok))
            print(f"[Events] t={t_s:.1f}s seq={seq} {ev[1]}={ev[2]} (set={ok})")
    log("end", "disarmed" if not link.m.motors_armed() else "timeout", "")
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return 0


def run_hover(args) -> int:
    from sitl_mission_runner import SitlLink
    link = SitlLink(args.url)
    link.set_intervals()
    link.wait_home()
    for name, val in (("SIM_WIND_DIR", args.dir_deg), ("SIM_WIND_TC", 2.0), ("SIM_WIND_SPD", 0), ("SIM_WIND_TURB", 0)):
        link.set_param(name, val)
    link.set_mode("GUIDED")
    link.arm()
    link.command(link.ml.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, args.alt_m)
    while link.position is None or link.position[2] < 0.95 * args.alt_m:
        link.recv({"GLOBAL_POSITION_INT"}, timeout=1.0)
    # stay in GUIDED (holds the take-off point): LOITER with no RC input reads throttle at minimum and descends
    end = link.sim_ms + 10000                      # settle 10 s, then the hold point is where it sits
    while link.sim_ms < end:
        link.recv(timeout=0.5)
    hold = link.position
    out = []
    for v in args.speeds:
        link.set_param("SIM_WIND_SPD", v)
        link.set_param("SIM_WIND_TURB", round(args.turb_ratio * v, 3))
        end, err, tilt = link.sim_ms + args.dwell_s * 1000, [], []
        while link.sim_ms < end and link.m.motors_armed():
            msg = link.recv(timeout=0.5)
            if msg is None:
                continue
            if msg.get_type() == "GLOBAL_POSITION_INT":
                err.append(local_offset_m(hold[0], hold[1], msg.lat / 1e7, msg.lon / 1e7))
            elif msg.get_type() == "ATTITUDE":
                tilt.append(math.degrees(max(abs(msg.roll), abs(msg.pitch))))
        out.append({"dir_deg": args.dir_deg, "wind_ms": float(v), "turb_ms": round(args.turb_ratio * v, 3),
                    "max_err_m": round(max(err, default=math.nan), 2), "max_tilt_deg": round(max(tilt, default=math.nan), 1),
                    "alt_loss_m": round(args.alt_m - min(hold[2], link.position[2]), 2) if link.position else math.nan})
        print(f"[Hover] {v} m/s: err {out[-1]['max_err_m']} m, tilt {out[-1]['max_tilt_deg']} deg")
        if not link.m.motors_armed():
            print("[Hover] vehicle disarmed (crash?), stopping")
            break
    link.set_param("SIM_WIND_SPD", 0)
    link.set_param("SIM_WIND_TURB", 0)
    link.set_mode("LAND")
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    return 0


def analyse(run_dir: Path, steps_csv: Path, dwell_s: float) -> list[dict]:
    import evaluate_gazebo_run as ev
    from sim_region import RegionBundle
    meta = json.loads((run_dir / "mission.json").read_text(encoding="utf-8"))
    bundle = RegionBundle.load(meta["region_id"])
    wall, _, xyz, _ = ev.load_track(run_dir, bundle, prefer="mavlink")
    seq = ev.mission_seq_at(run_dir, wall)
    plan = np.asarray(meta["planned_world_xyz"], dtype=float)[1:-1]     # same cruise polyline as evaluate()
    cruise = (seq >= 3) & (seq <= len(meta["items"]) - 2)
    xt = np.full(len(wall), np.nan)
    if cruise.any():
        xt[cruise] = ev.polyline_errors(xyz[cruise], plan)[0]
    att = ev._read_csv(run_dir / "attitude.csv")
    tilt = np.degrees(np.maximum(np.abs(att["roll"]), np.abs(att["pitch"])))
    rows = []
    with open(steps_csv, newline="", encoding="utf-8") as fh:
        for s in csv.DictReader(fh):
            t0 = float(s["wall_s"])
            win, awin = (wall >= t0) & (wall < t0 + dwell_s), (att["wall_s"] >= t0) & (att["wall_s"] < t0 + dwell_s)
            ok_xt, ok_tilt = np.isfinite(xt[win]), awin.any()
            rows.append({"wind_ms": float(s["wind_ms"]), "turb_ms": float(s["turb_ms"]),
                         "wind_kmh": round(3.6 * float(s["wind_ms"]), 1),
                         "max_xtrack_m": round(float(np.nanmax(xt[win])), 2) if ok_xt.any() else float("nan"),
                         "max_tilt_deg": round(float(tilt[awin].max()), 1) if ok_tilt else float("nan")})
    return rows


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("step", help="step the SITL wind during an AUTO flight")
    s.add_argument("--url", default="tcp:127.0.0.1:5763", help="second SITL serial port (the runner uses 5762)")
    s.add_argument("--out", type=Path, default=Path("wind_steps.csv"))
    s.add_argument("--speeds", type=float, nargs="+", default=[0, 2, 4, 6, 8, 10, 12], help="SIM_WIND_SPD steps, m/s")
    s.add_argument("--dwell-s", type=float, default=10.0)
    s.add_argument("--turb-ratio", type=float, default=0.3, help="SIM_WIND_TURB = ratio x speed (judgement)")
    s.add_argument("--dir-deg", type=float, default=90.0, help="SIM_WIND_DIR, direction wind comes FROM")
    e = sub.add_parser("set", help="set SITL parameters at a time / mission item during an AUTO flight")
    e.add_argument("--url", default="tcp:127.0.0.1:5763")
    e.add_argument("--event", nargs=3, action="append", required=True, metavar=("WHEN", "NAME", "VALUE"))
    e.add_argument("--out", type=Path, default=Path("events.csv"))
    e.add_argument("--timeout-s", type=float, default=3000.0, help="autopilot seconds after AUTO start")
    h = sub.add_parser("hover", help="GUIDED hold while the wind steps up (no mission, vehicle must be disarmed)")
    h.add_argument("--url", default="tcp:127.0.0.1:5762")
    h.add_argument("--out", type=Path, default=Path("hover.csv"))
    h.add_argument("--speeds", type=float, nargs="+", default=[0, 2, 4, 6, 8, 10, 12, 14])
    h.add_argument("--dwell-s", type=float, default=30.0, help="autopilot seconds per step")
    h.add_argument("--turb-ratio", type=float, default=0.3)
    h.add_argument("--dir-deg", type=float, default=90.0)
    h.add_argument("--alt-m", type=float, default=30.0)
    a = sub.add_parser("analyse", help="per-step cross-track and tilt from a finished run")
    a.add_argument("run_dir", type=Path)
    a.add_argument("steps_csv", type=Path)
    a.add_argument("--dwell-s", type=float, default=10.0)
    a.add_argument("--xtrack-m", type=float, default=scfg.SIM_EDGE_BUFFER_M,
                   help="PLACEHOLDER limit = planner's edge buffer (drone + tracking error), sim_config")
    a.add_argument("--tilt-deg", type=float, default=25.0,
                   help="PLACEHOLDER limit, judgement; ArduCopter ANGLE_MAX default is 30 deg")
    args = p.parse_args(argv)
    if args.cmd == "step":
        return run_steps(args)
    if args.cmd == "set":
        return run_events(args)
    if args.cmd == "hover":
        return run_hover(args)
    rows = analyse(args.run_dir, args.steps_csv, args.dwell_s)
    print(f"{'wind m/s':>9} {'km/h':>6} {'turb':>5} {'xtrack max m':>13} {'tilt max deg':>13}")
    for r in rows:
        print(f"{r['wind_ms']:>9} {r['wind_kmh']:>6} {r['turb_ms']:>5} {r['max_xtrack_m']:>13} {r['max_tilt_deg']:>13}")
    hit = first_limit(rows, args.xtrack_m, args.tilt_deg)
    print(f"\nlimit (xtrack > {args.xtrack_m} m or tilt > {args.tilt_deg} deg): "
          + (f"first at {hit['wind_ms']} m/s = {hit['wind_kmh']} km/h mean wind" if hit else "not reached"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""
Plan E4, automated part: exported mission files -> parsed back -> uploaded to SITL -> downloaded, item by item.

    python gcs_import_check.py missions/<run_id> [--url tcp:127.0.0.1:5762] [--impl-export]

Files checked per mission dir: `mission.waypoints` (QGC WPL 110, as Mission Planner/QGC read it) and `mission.plan`
(QGC JSON), parsed independently and compared with each other and with mission.json; with --impl-export also the
planner's own export (`Implementation/mission_export.export_qgc_wpl`, the dashboard format: no TAKEOFF, ends in RTL).
Each parsed file is then uploaded over MAVLink and read back (the same protocol QGC and Mission Planner use).
The QGC / Mission Planner GUI steps stay manual (see plans/E_sitl_flight_validation.md, E4).
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

import _paths  # noqa: F401
from mission_export import export_qgc_wpl, parse_qgc_wpl
from sim_mission_export import items_from_plan, load_mission

LATLON_TOL_DEG = 1e-7
ALT_TOL_M = 0.1


def diff_items(a, b, label_a="a", label_b="b") -> list:
    """Differences between two MissionItem lists, item 0 (home row) excluded: count, command, frame, position, params."""
    if len(a) != len(b):
        return [f"item count {label_a}={len(a)} {label_b}={len(b)}"]
    out = []
    for x, y in zip(a[1:], b[1:]):
        bad = [n for n in ("command", "frame") if getattr(x, n) != getattr(y, n)]
        if x.command < 80:                                          # NAV_* carry a position; DO_* carry only parameters
            bad += [n for n, tol in (("lat", LATLON_TOL_DEG), ("lon", LATLON_TOL_DEG), ("alt", ALT_TOL_M))
                    if abs(getattr(x, n) - getattr(y, n)) > tol]
        bad += [n for n in ("p1", "p2", "p3") if abs(getattr(x, n) - getattr(y, n)) > 1e-3]
        if bad:
            out.append(f"item {x.index}: {','.join(bad)} differ ({label_a} {x.command}/{x.frame}/{x.lat:.7f},{x.lon:.7f},{x.alt:.2f}"
                       f" vs {label_b} {y.command}/{y.frame}/{y.lat:.7f},{y.lon:.7f},{y.alt:.2f})")
    return out


def check_mission(mdir: Path, link=None, impl_export: bool = False) -> dict:
    from sitl_mission_runner import verify_readback
    meta, ref = load_mission(mdir)
    parsed = {"waypoints": parse_qgc_wpl((mdir / "mission.waypoints").read_text(encoding="utf-8")),
              "plan": items_from_plan(json.loads((mdir / "mission.plan").read_text(encoding="utf-8")))}
    res = {"mission": mdir.name, "items": len(ref),
           "waypoints_vs_json": diff_items(parsed["waypoints"], ref, "waypoints", "json"),
           "plan_vs_json": diff_items(parsed["plan"], ref, "plan", "json")}
    if impl_export:
        from module4_tier2_payload import SelectionResult
        sel_file = next(mdir.glob("selection_*.json"))
        with tempfile.TemporaryDirectory() as tmp:
            f = export_qgc_wpl(SelectionResult(**json.loads(sel_file.read_text(encoding="utf-8"))), Path(tmp) / "m.waypoints",
                               home_alt_amsl=meta["h_home_amsl_m"])
            parsed["impl_waypoints"] = parse_qgc_wpl(f.read_text(encoding="utf-8"))
        res["impl_items"] = len(parsed["impl_waypoints"])
    if link is not None:
        for name, items in parsed.items():
            try:
                link.upload(items)
                res[f"{name}_readback"] = verify_readback(items, link.download())
            except Exception as exc:
                res[f"{name}_readback"] = [f"{type(exc).__name__}: {exc}"]
    return res


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("missions", nargs="+")
    p.add_argument("--url", default=None, help="SITL MAVLink URL; omitted = file checks only")
    p.add_argument("--impl-export", action="store_true")
    p.add_argument("--out", type=Path, default=None, help="write the results as JSON")
    a = p.parse_args(argv)
    link = None
    if a.url:
        from sitl_mission_runner import SitlLink
        link = SitlLink(a.url)
        link.set_intervals()
    results = [check_mission(Path(m).resolve(), link, a.impl_export) for m in a.missions]
    for r in results:
        problems = {k: v for k, v in r.items() if isinstance(v, list) and v}
        print(f"[E4] {r['mission']}: {r['items']} items, " + ("OK" if not problems else f"DIFFS {problems}"))
    if a.out:
        a.out.write_text(json.dumps(results, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

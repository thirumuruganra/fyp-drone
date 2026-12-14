"""
Operator dashboard (NiceGUI, opens in the browser).

    python dashboard.py                       # http://localhost:8080
    python dashboard.py --link udpin:0.0.0.0:14551

Loads the stored Tier 1 pair (graph + Pareto front, written by run_demo_osm.py /
run_demo_syn.py), lets the operator pick a payload type or set the four tags,
re-runs Tier 2 live, shows every Pareto route on a map, and hands the mission to
QGroundControl two ways:

  * Save to QGroundControl: `.plan` into QGC's Missions folder (Plan -> Open).
  * Upload to drone: MAVLink upload + read-back over a pymavlink link string.
    SITL: tcp:127.0.0.1:5762 (spare SITL port, QGC keeps UDP 14550).
    Radio: MAVProxy shares the COM port:
      mavproxy.py --master=COM5,57600 --out=udp:127.0.0.1:14550 --out=udp:127.0.0.1:14551
    then QGC connects on 14550 and the dashboard on udpin:0.0.0.0:14551.

Mission = Simulation/sim_mission_export.build_sim_mission (TAKEOFF -> speed ->
route -> over destination -> LAND), the sequence flown in Gazebo. Arming and
mode changes stay in QGroundControl.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sys
import time

import config
from mission_export import serialize_qgc_wpl, waypoints_from_selection
from module1_graph_builder import AirspaceGraphBuilder
from module2_tier1_moastar import TierOneEngine
from module4_tier2_payload import (PAYLOAD_PRESETS, SelectionResult, TierTwoSelector,
                                   route_energy_wh, validate_payload_tags)


BASE_DIR = Path(__file__).resolve().parent
SIM_DIR = BASE_DIR.parent / "Simulation"
DEFAULT_GRAPH_PATH = BASE_DIR / "pareto_front_storage" / "airspace_graph.pkl"
DEFAULT_FRONT_PATH = BASE_DIR / "pareto_front_storage" / "pareto_front.pkl"
LOCAL_MISSIONS_DIR = BASE_DIR / "outputs" / "missions"
DEFAULT_LINK = "tcp:127.0.0.1:5762"
TAGS = {"F": ("Fragility", 1, 5), "W": ("Payload weight class", 1, 3),
        "U": ("Urgency", 1, 3), "P": ("Priority", 1, 5)}
CUSTOM = "custom"


def load_dashboard_artifacts(
    graph_path: str | Path = DEFAULT_GRAPH_PATH,
    front_path: str | Path = DEFAULT_FRONT_PATH,
):
    graph = AirspaceGraphBuilder.load(str(graph_path))
    front = TierOneEngine.load(str(front_path))
    return graph, front


def select_payload_route(G, pareto_front, F: int, W: int, U: int, P: int, *,
                         write_outputs: bool = True) -> SelectionResult:
    validate_payload_tags(F, W, U, P)
    selector = TierTwoSelector(pareto_front, no_go_reasons=G.graph.get("no_go_reasons"))
    return selector.select_detailed(F, W, U, P, graph=G, output_name="dashboard", write_outputs=write_outputs)


def route_node_ids(result: SelectionResult) -> list:
    return [wp["node"] for wp in result.path if wp.get("node") is not None]


# ── QGroundControl hand-off ─────────────────────────────────────────────────

def _sim_modules():
    """Simulation/ mission builder + pymavlink runner (imported lazily: pymavlink optional)."""
    if str(SIM_DIR) not in sys.path:
        sys.path.insert(0, str(SIM_DIR))
    import sim_mission_export
    import sitl_mission_runner
    return sim_mission_export, sitl_mission_runner


def qgc_missions_dir(appdata: str | None = None) -> Path:
    """QGC's own Missions folder (savePath from its Windows .ini), else outputs/missions."""
    root = Path(appdata or os.environ.get("APPDATA") or BASE_DIR) / "QGroundControl"
    for ini in sorted(root.glob("*.ini")):
        m = re.search(r"^savePath=(.+)$", ini.read_text(encoding="utf-8", errors="ignore"), re.M)
        if m:
            return Path(m.group(1).strip()) / "Missions"
    return LOCAL_MISSIONS_DIR


def mission_items(result: SelectionResult) -> tuple:
    """(MissionItem list, home AMSL) — depot pad = first route node, destination pad = last."""
    sme, _ = _sim_modules()
    pts = sme.route_points(waypoints_from_selection(result))   # raises on HOLD / missing altitudes
    h_home = pts[0]["alt_amsl_m"] - pts[0]["agl_m"]
    return sme.build_sim_mission(result.path, pts[0], pts[-1], h_home), h_home


def save_qgc_plan(result: SelectionResult, name: str = CUSTOM, *, qgc_dir: str | Path | None = None,
                  local_dir: str | Path = LOCAL_MISSIONS_DIR) -> Path:
    """`.plan` into QGC's Missions folder; `.waypoints` + selection JSON into outputs/missions."""
    sme, _ = _sim_modules()
    items, h_home = mission_items(result)
    stem = f"b28_{name}_{datetime.now():%Y%m%d_%H%M%S}"
    qgc_dir, local_dir = Path(qgc_dir or qgc_missions_dir()), Path(local_dir)
    qgc_dir.mkdir(parents=True, exist_ok=True)
    local_dir.mkdir(parents=True, exist_ok=True)
    plan = qgc_dir / f"{stem}.plan"
    plan.write_text(json.dumps(sme.to_qgc_plan(items, h_home), indent=2), encoding="utf-8")
    (local_dir / f"{stem}.waypoints").write_text(serialize_qgc_wpl(items), encoding="utf-8")
    (local_dir / f"{stem}.json").write_text(json.dumps(asdict(result), indent=2, default=str), encoding="utf-8")
    return plan


def upload_mission(items: list, url: str, link_factory=None) -> list:
    """Upload over MAVLink and read back; returns read-back differences (empty = identical)."""
    _, runner = _sim_modules()
    link = (link_factory or runner.SitlLink)(url, timeout=10.0)
    try:
        link.upload(items)
        return runner.verify_readback(items, link.download())
    finally:
        link.m.close()


# ── UI ──────────────────────────────────────────────────────────────────────

# What each preset favours, in the operator's words (tile subtitle).
PRESET_HINTS = {"fragile_medical": "Gentlest, lowest-risk air", "emergency_medicine": "Fastest arrival",
                "disaster_relief": "Heavy load, saves battery", "mixed_cargo": "Balanced trade-off"}
TAG_NAMES = {"F": "Fragility", "W": "Weight class", "U": "Urgency", "P": "Priority"}
MIX = (("distance", "Shorter", "m1"), ("energy", "Battery", "m2"), ("risk", "Safer", "m3"))

CSS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root { --paper:#F2F4F3; --ink:#1C2830; --muted:#66757E; --line:#D5DCDF; --card:#FFFFFF; --magenta:#C2187A;
        --amber:#B26B00; --amber-bg:#F6EBDA; --go:#2E7D5B; --go-bg:#E3EFE9; --alt:#8A98A0;
        --m2:#5B7F95; --m3:#A9BCC8; --on-primary:#FFFFFF;
        --tiles:grayscale(1) contrast(.72) brightness(1.1); --r:8px; }
body { --q-primary:#1C2830 !important; }   /* NiceGUI writes Quasar colours inline on <body> */
.body--dark { --q-primary:#C9D6DD !important; --q-dark:#1E2932 !important; --q-dark-page:#172028 !important; }
/* night chart: same roles, inverted tiles, brighter magenta for contrast on slate */
.body--dark { --paper:#172028; --ink:#E4EAED; --muted:#93A3AC; --line:#2C3943; --card:#1E2932; --magenta:#E5509F;
              --amber:#E8A93C; --amber-bg:#3A2D15; --go:#6FCF9E; --go-bg:#1D3A2E; --alt:#5E6E78;
              --m2:#7FA3B8; --m3:#46606F; --on-primary:#172028;
              --tiles:grayscale(1) invert(1) brightness(.62) contrast(1.05); }
body { background:var(--paper); color:var(--ink); font-family:'Barlow',system-ui,'Segoe UI',sans-serif;
       font-feature-settings:'tnum'; -webkit-font-smoothing:antialiased; }
.nicegui-content { padding:0; gap:0; }
.app { display:grid; grid-template-columns:400px 1fr; width:100%; height:100vh; }
.panel { overflow-y:auto; padding:18px 26px; display:flex; flex-direction:column; gap:18px;
         border-right:1px solid var(--line); scrollbar-width:none; }
.panel::-webkit-scrollbar, .compare::-webkit-scrollbar { display:none; }   /* fits the screen; still scrolls on very short ones */
@media (min-width:901px) { html, body { overflow:hidden; } }
.map-wrap { position:relative; height:100vh; }
.map-wrap .nicegui-leaflet { width:100%; height:100%; }
.leaflet-tile-pane { filter:var(--tiles); opacity:.85; }
.leaflet-container { background:var(--paper); }
.leaflet-bar { border-radius:var(--r) !important; overflow:hidden; }
.leaflet-bar a { background:var(--card); color:var(--ink); border-color:var(--line); border-radius:0 !important; }
.leaflet-control-attribution { background:color-mix(in srgb, var(--paper) 80%, transparent) !important; color:var(--muted); }
.leaflet-container .leaflet-control-attribution a { color:var(--muted); }
path.alt-route { stroke:var(--alt); }
path.route-casing { stroke:var(--paper); }
path.route-line { stroke:var(--magenta); }
path.pin-depot { stroke:var(--paper); fill:var(--ink); }
path.pin-drop { stroke:var(--paper); fill:var(--magenta); }
.mix .m1, .mix-legend .m1 { background:var(--ink); }
.mix .m2, .mix-legend .m2 { background:var(--m2); }
.mix .m3, .mix-legend .m3 { background:var(--m3); }
.theme-btn { color:var(--muted); }
.top { display:flex; align-items:center; justify-content:space-between; gap:12px; margin-top:8px; }
.title { font-size:24px; font-weight:600; letter-spacing:-.01em; line-height:1.15; }
.sub { font-size:13px; color:var(--muted); }
.pill { font-size:13px; font-weight:500; padding:4px 10px; border-radius:999px; white-space:nowrap;
        display:inline-flex; align-items:center; gap:6px; }
.pill::before { content:''; width:7px; height:7px; border-radius:50%; background:currentColor; }
.pill.go { color:var(--go); background:var(--go-bg); }
.pill.hold { color:var(--amber); background:var(--amber-bg); }
.step { display:flex; flex-direction:column; gap:10px; }
.step-head { display:flex; align-items:center; gap:10px; font-size:16px; font-weight:600; }
.step-head .muted { margin-left:auto; font-weight:400; }
.step-num { width:22px; height:22px; border-radius:50%; border:1.5px solid var(--ink); font-size:12px;
            display:inline-flex; align-items:center; justify-content:center; }
.tiles { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
.tile { all:unset; box-sizing:border-box; cursor:pointer; padding:8px 12px; border-radius:var(--r);
        background:var(--card); color:var(--ink); border:1px solid var(--line); display:flex; flex-direction:column; gap:2px; }
.tile:hover { border-color:var(--muted); }
.tile:focus-visible { outline:2px solid var(--magenta); outline-offset:2px; }
.tile.on { border-color:var(--magenta); box-shadow:inset 0 0 0 1px var(--magenta); }
.tile b { font-size:14px; font-weight:600; }
.tile span { font-size:12.5px; color:var(--muted); }
.tag-row { display:grid; grid-template-columns:88px 1fr 36px; align-items:center; gap:12px; font-size:14px; height:24px; }
.tag-val { text-align:right; color:var(--muted); }
.stats { display:grid; grid-template-columns:repeat(3,1fr); gap:12px; }
.stat b { font-size:24px; font-weight:500; line-height:1.1; }
.stat small { font-size:12px; color:var(--muted); }
.stat .lbl { font-size:13px; color:var(--muted); margin-left:3px; }
.mix { display:flex; height:8px; gap:2px; border-radius:4px; overflow:hidden; }
.mix-legend { display:flex; justify-content:space-between; font-size:12.5px; color:var(--muted); }
.mix-legend i { display:inline-block; width:8px; height:8px; border-radius:2px; margin-right:5px; }
.muted { font-size:12.5px; color:var(--muted); }
.warn { font-size:13.5px; color:var(--amber); }
.status { font-size:12.5px; color:var(--muted); }
.pair { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
.compare { background:var(--card) !important; color:var(--ink); border-radius:12px; max-height:82vh; overflow:auto;
           scrollbar-width:none; min-width:360px; }
.q-btn.bg-primary .q-btn__content { color:var(--on-primary); }   /* Quasar's layered .text-white !important beats ours on .q-btn */
.q-btn.q-btn { text-transform:none; font-family:inherit; font-weight:500; letter-spacing:0; border-radius:var(--r); }
.q-field--outlined .q-field__control { border-radius:var(--r); }
.q-table, .q-table__card { font-family:inherit; background:transparent; color:var(--ink); }
.leaflet-tooltip.pin { background:var(--ink); color:var(--paper); border:0; border-radius:4px; box-shadow:none;
                       font:500 12px 'Barlow',sans-serif; padding:2px 7px; }
.leaflet-tooltip.pin::before { display:none; }
@media (max-width:900px) {
  .app { grid-template-columns:1fr; height:auto; }
  .map-wrap { height:55vh; order:-1; }
  .panel { border-right:0; overflow:visible; }
}
</style>
"""


def build_page(G, front, link_default: str) -> None:
    from nicegui import run, ui

    ui.add_head_html(CSS)
    reasons = G.graph.get("no_go_reasons") or []
    usable_wh = config.BATTERY_WH * (1.0 - config.BATTERY_RESERVE)
    latlon = lambda path: [[G.nodes[n]["lat"], G.nodes[n]["lon"]] for n in path]   # noqa: E731
    n_routes = len(front)
    state = {"preset": "mixed_cargo", "result": None, "t_tags": time.perf_counter(), "layers": [], "syncing": False}

    with ui.element("div").classes("app"):
        with ui.element("div").classes("panel"):
            # title + weather
            with ui.element("div"):
                with ui.element("div").classes("top").style("margin-top:0"):
                    ui.label("Delivery route planner").classes("title")
                    theme = ui.button(icon="brightness_auto", on_click=lambda: cycle_theme()) \
                        .props('flat dense title="Theme: follows your system" aria-label="Theme: follows your system"') \
                        .classes("theme-btn")
                with ui.element("div").classes("top"):
                    w = G.graph.get("weather")
                    ui.label(f"Wind {w.get('wind_speed_kmh', 0):.0f} km/h, gusts {w.get('gust_kmh', 0):.0f} km/h"
                             if isinstance(w, dict) else "No weather snapshot").classes("sub")
                    ui.label("Hold" if reasons else "Clear to fly").classes(f"pill {'hold' if reasons else 'go'}")
            if reasons:
                ui.label("Weather hold: " + "; ".join(reasons)).classes("warn")

            # 1 payload
            with ui.element("div").classes("step"):
                with ui.element("div").classes("step-head"):
                    ui.label("1").classes("step-num")
                    ui.label("What are you sending?")
                    custom_tag = ui.label("Custom").classes("muted")
                tiles = {}
                with ui.element("div").classes("tiles"):
                    for key, p in PAYLOAD_PRESETS.items():
                        with ui.element("button").classes("tile") as t:
                            name = p["label"].replace("\n", " ")
                            ui.html(f"<b>{name[0] + name[1:].lower()}</b>", sanitize=False)
                            ui.html(f"<span>{PRESET_HINTS[key]}</span>", sanitize=False)
                        t.on("click", lambda _e, k=key: pick(k))
                        tiles[key] = t
                sliders = {}
                for k, (_, lo, hi) in TAGS.items():
                    with ui.element("div").classes("tag-row"):
                        ui.label(TAG_NAMES[k])
                        sliders[k] = ui.slider(min=lo, max=hi, step=1,
                                               value=PAYLOAD_PRESETS[state["preset"]][k]).props("markers snap dense")
                        ui.label().classes("tag-val").bind_text_from(sliders[k], "value", lambda v, h=hi: f"{int(v)}/{h}")

            # 2 route
            with ui.element("div").classes("step"):
                with ui.element("div").classes("step-head"):
                    ui.label("2").classes("step-num")
                    ui.label("Chosen route")
                route_box = ui.element("div").classes("step")
                with ui.dialog() as compare, ui.card().classes("compare"):
                    ui.label(f"All {n_routes} candidate routes").classes("step-head")
                    table = ui.table(columns=[
                        {"name": c, "label": lbl, "field": c, "align": "left"} for c, lbl in (
                            ("pick", ""), ("dist", "km"), ("wh", "Wh"), ("risk", "Risk"), ("score", "Score"))
                    ], rows=[], row_key="id", pagination=0).classes("w-full").props("dense flat hide-bottom")
                    ui.button("Close", on_click=compare.close).props("flat").classes("self-end")
                ui.button(f"Compare all {n_routes} routes", icon="table_rows", on_click=compare.open) \
                    .props("flat dense").classes("self-start")

            # 3 send
            with ui.element("div").classes("step"):
                with ui.element("div").classes("step-head"):
                    ui.label("3").classes("step-num")
                    ui.label("Send to QGroundControl")
                mission_note = ui.label().classes("warn")
                link = ui.input("Drone connection", value=link_default).props("dense outlined").classes("w-full")
                with ui.element("div").classes("pair"):
                    save_btn = ui.button("Save plan", icon="save_alt").props("unelevated") \
                        .tooltip(f"Saves a .plan file to {qgc_missions_dir()}")
                    up_btn = ui.button("Upload to drone", icon="upload").props("outline")
                status = ui.label("Arm and start the flight from QGroundControl.").classes("status")   # results replace the hint

        # map
        with ui.element("div").classes("map-wrap"):
            m = ui.leaflet(center=tuple(latlon(front[0][1])[0]), zoom=14, options={"zoomSnap": 0.25})
            m.layers.clear()                                  # drop default OSM tiles before first render
            m.tile_layer(url_template="https://tile.openstreetmap.org/{z}/{x}/{y}.png",   # greyed in CSS
                         options={"attribution": '&copy; <a href="https://openstreetmap.org">OpenStreetMap</a>',
                                  "maxZoom": 19})
            for _, path in front:
                m.generic_layer(name="polyline", args=[latlon(path), {"className": "alt-route", "weight": 1.5, "opacity": 0.7}])
            route0 = latlon(front[0][1])
            pins = [m.generic_layer(name="circleMarker", args=[pt, {"radius": 7, "weight": 2, "fillOpacity": 1, "className": cls}])
                    for pt, cls in ((route0[0], "pin-depot"), (route0[-1], "pin-drop"))]
            pts = [pt for _, path in front for pt in latlon(path)]
            bounds = [[min(p[0] for p in pts), min(p[1] for p in pts)], [max(p[0] for p in pts), max(p[1] for p in pts)]]

            def on_map_init() -> None:
                m.run_map_method("invalidateSize")
                m.run_map_method("fitBounds", bounds, {"padding": [70, 70]})
                for layer, text in zip(pins, ("Depot", "Drop-off")):
                    m.run_layer_method(layer.id, "bindTooltip", text,
                                       {"permanent": True, "direction": "right", "offset": [8, 0], "className": "pin"})
            m.on("init", on_map_init)

    dark = ui.dark_mode(None)                          # None = follow the OS setting
    THEMES = ((None, "brightness_auto", "follows your system"), (True, "dark_mode", "dark"), (False, "light_mode", "light"))

    def cycle_theme() -> None:
        i = next(k for k, (v, _, _) in enumerate(THEMES) if v is dark.value)
        value, icon, name = THEMES[(i + 1) % len(THEMES)]
        dark.value = value
        theme.props(f'icon={icon} title="Theme: {name}" aria-label="Theme: {name}"')

    def refresh() -> None:
        t = {k: int(s.value) for k, s in sliders.items()}
        r = state["result"] = select_payload_route(G, front, t["F"], t["W"], t["U"], t["P"], write_outputs=False)
        state["t_tags"] = time.perf_counter()
        for key, tile in tiles.items():
            tile.classes(add="on") if key == state["preset"] else tile.classes(remove="on")
        custom_tag.set_visibility(state["preset"] == CUSTOM)
        route_box.clear()
        with route_box:
            if r.hold_advisory:
                ui.label(r.hold_advisory).classes("warn")
            if r.cost_vector:
                beaten = [sum(g[i] < r.cost_vector[i] - 1e-9 for g, _ in front) for i in range(3)]
                with ui.element("div").classes("stats"):
                    for value, label, note in (
                            (f"{r.cost_vector[0]:.2f}", "km", f"{beaten[0]} of {n_routes} shorter" if beaten[0] else "Shortest"),
                            (f"{route_energy_wh(r.cost_vector[1], t['W']):.1f}", "Wh", f"of {usable_wh:.0f} Wh usable"),
                            (f"{r.cost_vector[2]:.2f}", "risk", f"{beaten[2]} of {n_routes} lower" if beaten[2] else "Lowest")):
                        ui.html(f"<b>{value}</b><span class='lbl'>{label}</span><br><small>{note}</small>", sanitize=False).classes("stat")
            ui.html("<div class='mix'>" + "".join(
                f"<div class='{c}' style='flex:{r.weights[k]:.4f}'></div>" for k, _, c in MIX) + "</div>"
                "<div class='mix-legend' style='margin-top:6px'>" + "".join(
                f"<span><i class='{c}'></i>{name} {r.weights[k] * 100:.0f}%</span>" for k, name, c in MIX)
                + "</div>", sanitize=False)
        table.rows = [{"pick": "●" if i == r.selected_index else "", "id": i, "dist": f"{g[0]:.2f}",
                       "wh": f"{route_energy_wh(g[1], t['W']):.1f}", "risk": f"{g[2]:.2f}",
                       "score": f"{r.normalised_scores[i]:.3f}"} for i, (g, _) in enumerate(front)]
        table.update()
        for layer in state["layers"]:
            m.remove_layer(layer)
        state["layers"] = []
        if r.selected_index is not None:
            line = latlon(route_node_ids(r))
            state["layers"] = [m.generic_layer(name="polyline", args=[line, {"className": "route-casing", "weight": 9, "opacity": 0.9}]),
                               m.generic_layer(name="polyline", args=[line, {"className": "route-line", "weight": 5}])]
            for pin in pins:                                   # keep pins above the route
                m.run_layer_method(pin.id, "bringToFront")
        try:
            mission_items(r)
            mission_note.text = ""
            save_btn.enable()
            up_btn.enable()
        except Exception as exc:               # HOLD, no altitudes (synthetic graph), pymavlink missing
            mission_note.text = f"Can't build a mission: {exc}"
            save_btn.disable()
            up_btn.disable()

    def pick(key: str) -> None:
        state["preset"] = key
        state["syncing"] = True                         # slider events mid-update must not flip to Custom
        for k, s in sliders.items():
            s.set_value(PAYLOAD_PRESETS[key][k])
        state["syncing"] = False
        refresh()

    def on_slider(_e) -> None:
        if state["syncing"]:
            return
        if state["preset"] != CUSTOM and any(int(s.value) != PAYLOAD_PRESETS[state["preset"]][k]
                                             for k, s in sliders.items()):
            state["preset"] = CUSTOM
        refresh()

    def on_save() -> None:
        try:
            plan = save_qgc_plan(state["result"], state["preset"])
            status.text = f"Saved {plan.name}"
            ui.notify(f"Saved {plan.name} to QGroundControl", type="positive")
        except Exception as exc:
            status.text = f"Not saved: {exc}"
            ui.notify(f"Not saved: {exc}", type="negative")

    async def on_upload() -> None:
        up_btn.disable()
        try:
            items, _ = mission_items(state["result"])
            status.text = f"Connecting to {link.value}…"
            diffs = await run.io_bound(upload_mission, items, link.value)
            dt = time.perf_counter() - state["t_tags"]
            if diffs:
                status.text = "Uploaded, but the drone reports a different mission: " + "; ".join(diffs)
                ui.notify("Uploaded, read-back differs", type="warning")
            else:
                status.text = f"Uploaded {len(items)} items and verified, {dt:.1f} s after the payload was set."
                ui.notify("Uploaded to drone. QGroundControl shows it in Plan view.", type="positive")
        except Exception as exc:
            status.text = f"Upload failed: {exc}. Check the drone is on and the connection string is right."
            ui.notify("Upload failed", type="negative")
        finally:
            up_btn.enable()

    for s in sliders.values():
        s.on_value_change(on_slider)
    save_btn.on_click(on_save)
    up_btn.on_click(on_upload)
    refresh()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--graph", default=str(DEFAULT_GRAPH_PATH))
    p.add_argument("--front", default=str(DEFAULT_FRONT_PATH))
    p.add_argument("--link", default=DEFAULT_LINK, help="pymavlink connection string for Upload")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--no-browser", action="store_true")
    args = p.parse_args(argv)

    from nicegui import ui

    G, front = load_dashboard_artifacts(args.graph, args.front)

    @ui.page("/")
    def index():
        build_page(G, front, args.link)

    ui.run(title="Delivery route planner", port=args.port, reload=False, show=not args.no_browser)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

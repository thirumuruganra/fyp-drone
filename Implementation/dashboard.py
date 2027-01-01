"""
Operator dashboard (NiceGUI, opens in the browser or its own window).

    python dashboard.py                       # http://localhost:8080
    python dashboard.py --native              # desktop window (needs pywebview)
    python dashboard.py --link udpin:0.0.0.0:14551

Loads the stored Tier 1 pair (graph + Pareto front, written by run_demo_osm.py /
run_demo_syn.py), lets the operator move the start and destination by clicking the
map (snapped to the nearest lattice node; Tier 1 re-run through ParetoStore, so a
pair planned before is reused), pick a payload type or set the four tags,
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

import networkx as nx

import config
from mission_export import serialize_qgc_wpl, waypoints_from_selection
from module1_graph_builder import AirspaceGraphBuilder, haversine_km
from module2_tier1_moastar import TierOneEngine
from module4_tier2_payload import (PAYLOAD_PRESETS, SelectionResult, TierTwoSelector,
                                   route_energy_wh, validate_payload_tags)
from pareto_store import ParetoStore, front_from_record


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


def snap_click(G, lat: float, lon: float, nodes=None):
    """Nearest lattice node to a map click; ValueError when the click lies off the planning area."""
    nodes = list(nodes if nodes is not None else G.nodes)
    dist = lambda n: haversine_km(lat, lon, G.nodes[n]["lat"], G.nodes[n]["lon"])   # noqa: E731
    node = min(nodes, key=dist)
    spacing_km = G.graph.get("spacing_km") or G.graph.get("spacing_m", 200) / 1000
    if dist(node) > 1.5 * spacing_km:
        raise ValueError(f"{dist(node) * 1000:.0f} m off the planning area")
    return node


def plan_between(G, source, target) -> tuple:
    """Tier 1 front for a new start/destination pair (stored front reused while still valid)."""
    record, _, _ = ParetoStore().get_or_build(G, source, target, verbose=False)
    return front_from_record(record), record["truncated"]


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
FAVOURS = {"distance": "a short flight", "energy": "saving battery", "risk": "safe air"}
MIX = (("distance", "Shorter", "c-dist"), ("energy", "Battery", "c-batt"), ("risk", "Safer", "c-safe"))


def route_story(front, cost, weights) -> str:
    """One plain sentence: what this payload favours and how the pick sits among the other routes."""
    shorter = sum(g[0] < cost[0] - 1e-9 for g, _ in front)
    safer = sum(g[2] < cost[2] - 1e-9 for g, _ in front)
    part = lambda k, word: f"none is {word}" if k == 0 else f"{k} {'is' if k == 1 else 'are'} {word}"   # noqa: E731
    lean = max(FAVOURS, key=lambda k: weights[k])
    return (f"This payload favours {FAVOURS[lean]} ({weights[lean] * 100:.0f}%). Of {len(front)} routes, "
            f"{part(shorter, 'shorter')} and {part(safer, 'safer')}, but none scores higher for it.")


def tradeoff_svg(front, selected) -> str:
    """Distance (x) vs risk (y) for every route on the front; the pick in magenta, drawn last."""
    W, H, L, R, T, B = 300, 132, 30, 7, 24, 20
    ds, rs = [g[0] for g, _ in front], [g[2] for g, _ in front]
    sx = lambda v: L + (v - min(ds)) / ((max(ds) - min(ds)) or 1) * (W - L - R)   # noqa: E731
    sy = lambda v: H - B - (v - min(rs)) / ((max(rs) - min(rs)) or 1) * (H - B - T)   # noqa: E731
    dots = "".join(
        f"<circle class='{'pick' if i == selected else 'dot'}' cx='{sx(g[0]):.1f}' cy='{sy(g[2]):.1f}' "
        f"r='{7 if i == selected else 5}'><title>{g[0]:.2f} km, risk {g[2]:.2f}</title></circle>"
        for i, (g, _) in sorted(enumerate(front), key=lambda e: e[0] == selected))
    return (f"<svg class='plot' viewBox='0 0 {W} {H}' role='img' aria-label='Distance against risk for all routes'>"
            f"<line class='axis' x1='{L}' y1='{H - B}' x2='{W - R}' y2='{H - B}'/>"
            f"<line class='axis' x1='{L}' y1='{T}' x2='{L}' y2='{H - B}'/>"
            f"<text x='{L - 5}' y='{T + 4}' text-anchor='end'>{max(rs):.1f}</text>"
            f"<text x='{L - 5}' y='{H - B}' text-anchor='end'>{min(rs):.1f}</text>"
            f"<text x='0' y='12'>Risk</text>"
            f"<text x='{L}' y='{H - 4}'>{min(ds):.2f}</text>"
            f"<text x='{(L + W - R) / 2}' y='{H - 4}' text-anchor='middle'>Distance, km</text>"
            f"<text x='{W - R}' y='{H - 4}' text-anchor='end'>{max(ds):.2f}</text>{dots}</svg>")


CSS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600&family=Saira+Semi+Condensed:wght@500;600&display=swap" rel="stylesheet">
<style>
/* Calm instrument over a tinted chart. Every neutral leans to hue 245; magenta = active route (avionics convention);
   one colour per objective: distance blue, battery ochre, safety green. */
:root { --paper:oklch(.965 .008 245); --card:oklch(.995 .003 245); --ink:oklch(.26 .03 245); --muted:oklch(.5 .025 245);
        --line:oklch(.9 .012 245); --alt:oklch(.58 .035 245); --magenta:oklch(.55 .22 350); --on-primary:oklch(.99 .003 245);
        --amber:oklch(.56 .13 65); --amber-bg:oklch(.94 .04 75); --go:oklch(.5 .11 160); --go-bg:oklch(.94 .035 160);
        --c-dist:oklch(.48 .12 255); --c-batt:oklch(.74 .14 80); --c-safe:oklch(.62 .12 165);
        --shadow:0 1px 2px oklch(.3 .03 245 / .08), 0 14px 36px -10px oklch(.3 .03 245 / .22);
        --tiles:grayscale(1) sepia(.25) hue-rotate(165deg) saturate(1.4) contrast(.78) brightness(1.07);
        --r:8px; }
body { --q-primary:oklch(.26 .03 245) !important; }   /* NiceGUI writes Quasar colours inline on <body> */
.body--dark { --q-primary:oklch(.86 .02 245) !important; --q-dark:oklch(.235 .02 245) !important;
              --q-dark-page:oklch(.19 .018 245) !important; }
.body--dark { --paper:oklch(.19 .018 245); --card:oklch(.235 .02 245); --ink:oklch(.93 .01 245); --muted:oklch(.7 .02 245);
              --line:oklch(.33 .02 245); --alt:oklch(.6 .03 245); --magenta:oklch(.7 .19 350); --on-primary:oklch(.19 .018 245);
              --amber:oklch(.8 .13 75); --amber-bg:oklch(.32 .05 75); --go:oklch(.8 .12 160); --go-bg:oklch(.31 .05 160);
              --c-dist:oklch(.72 .1 250); --c-batt:oklch(.8 .13 80); --c-safe:oklch(.74 .11 165);
              --shadow:0 1px 2px oklch(0 0 0 / .3), 0 14px 36px -10px oklch(0 0 0 / .55);
              --tiles:grayscale(1) invert(1) sepia(.2) hue-rotate(170deg) saturate(1.3) brightness(.78) contrast(1.02); }
body { background:var(--paper); color:var(--ink); font-family:'Barlow',system-ui,'Segoe UI',sans-serif; font-size:14px;
       line-height:1.45; -webkit-font-smoothing:antialiased; }
.body--dark { line-height:1.52; }   /* light type on dark reads thinner */
.nicegui-content { padding:0; gap:0; }
@media (min-width:901px) { html, body { overflow:hidden; } }
.app { position:relative; width:100%; height:100vh; overflow:hidden; }
.map-wrap { position:absolute; inset:0; }
.map-wrap .nicegui-leaflet { width:100%; height:100%; }
.sheet { position:absolute; z-index:1000; background:var(--card); border:1px solid var(--line); border-radius:14px;
         box-shadow:var(--shadow); }
.panel { top:16px; left:16px; bottom:16px; width:384px; padding:20px 22px; display:flex; flex-direction:column; gap:20px;
         overflow-y:auto; scrollbar-width:none; }
.why { right:16px; bottom:28px; width:344px; padding:16px 18px 10px; display:flex; flex-direction:column; gap:10px; }
.panel::-webkit-scrollbar, .compare::-webkit-scrollbar { display:none; }   /* fits the screen; still scrolls on very short ones */
.leaflet-tile-pane { filter:var(--tiles); }
.leaflet-container { background:var(--paper); font-family:inherit; }
.map-wrap .leaflet-top.leaflet-left { left:auto; right:16px; top:16px; }   /* zoom clear of the panel */
.map-wrap .leaflet-top.leaflet-left .leaflet-control { margin:0; }
.leaflet-bar { border-radius:var(--r) !important; overflow:hidden; border:1px solid var(--line) !important; box-shadow:var(--shadow) !important; }
.leaflet-bar a { background:var(--card); color:var(--ink); border-color:var(--line); border-radius:0 !important; }
.leaflet-control-attribution { background:color-mix(in oklch, var(--paper) 80%, transparent) !important; color:var(--muted); }
.leaflet-container .leaflet-control-attribution a { color:var(--muted); }
path.alt-route { stroke:var(--alt); }
path.route-casing { stroke:var(--card); }
path.route-line { stroke:var(--magenta); }
path.pin-depot { stroke:var(--card); fill:var(--ink); }
path.pin-drop { stroke:var(--card); fill:var(--magenta); }
path.area { stroke:var(--muted); }
.placing .leaflet-container, .placing .leaflet-grab, .placing path.alt-route { cursor:crosshair; }
.end input { font-variant-numeric:tabular-nums; }
.end-dot { width:10px; height:10px; border-radius:50%; background:var(--ink); }
.end-dest .end-dot { background:var(--magenta); }
.end.on .q-field__control { box-shadow:inset 0 0 0 2px var(--magenta); }
.leaflet-tooltip.pin { background:var(--ink); color:var(--card); border:0; border-radius:4px; box-shadow:none;
                       font:500 12px 'Barlow',sans-serif; padding:2px 7px; }
.leaflet-tooltip.pin::before { display:none; }
.title, .readout b, .step-num { font-family:'Saira Semi Condensed','Barlow',sans-serif; font-variant-numeric:tabular-nums; }
.title { font-size:20px; font-weight:600; letter-spacing:.01em; line-height:1.2; }
.top { display:flex; align-items:center; justify-content:space-between; gap:12px; }
.theme-btn { color:var(--muted); }
.sub, .muted, .status { font-size:12px; color:var(--muted); }
.warn { font-size:14px; color:var(--amber); }
.pill { font-size:12px; font-weight:500; padding:3px 10px; border-radius:999px; white-space:nowrap;
        display:inline-flex; align-items:center; gap:6px; }
.pill::before { content:''; width:7px; height:7px; border-radius:50%; background:currentColor; }
.pill.go { color:var(--go); background:var(--go-bg); }
.pill.hold { color:var(--amber); background:var(--amber-bg); }
.step { display:flex; flex-direction:column; gap:10px; }
.step-head { display:flex; align-items:center; gap:10px; font-size:16px; font-weight:600; }
.step-head .muted { margin-left:auto; font-weight:400; }
.step-num { width:22px; height:22px; border-radius:50%; border:1.5px solid var(--ink); font-size:13px; font-weight:600;
            display:inline-flex; align-items:center; justify-content:center; }
.tiles { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
.tile { all:unset; box-sizing:border-box; cursor:pointer; padding:8px 12px; border-radius:var(--r);
        background:var(--paper); color:var(--ink); border:1px solid var(--line); display:flex; flex-direction:column; gap:2px;
        transition:border-color .15s cubic-bezier(.22,1,.36,1); }
.tile:hover { border-color:var(--muted); }
.tile:focus-visible { outline:2px solid var(--magenta); outline-offset:2px; }
.tile.on { border-color:var(--magenta); box-shadow:inset 0 0 0 1px var(--magenta);
           background:color-mix(in oklch, var(--magenta) 6%, var(--card)); }
.tile b { font-size:14px; font-weight:600; }
.tile span { font-size:12px; color:var(--muted); }
.tag-row { display:grid; grid-template-columns:88px 1fr 32px; align-items:center; gap:12px; height:24px; }
.tag-val { text-align:right; color:var(--muted); font-variant-numeric:tabular-nums; }
.readouts { display:grid; grid-template-columns:repeat(3,1fr); gap:12px; }
.readout b { display:block; font-size:28px; font-weight:500; line-height:1.05; }
.readout em { font:normal 400 13px 'Barlow',sans-serif; color:var(--muted); margin-left:3px; }
.readout span { font-size:12px; color:var(--muted); }
.story { font-size:14px; line-height:1.45; }
.plot { display:block; width:100%; height:auto; overflow:visible; }
.plot .dot { fill:var(--alt); fill-opacity:.45; stroke:var(--alt); stroke-width:1; }
.plot .pick { fill:var(--magenta); stroke:var(--card); stroke-width:2; }
.plot .axis { stroke:var(--line); stroke-width:1; }
.plot text { fill:var(--muted); font:12px 'Barlow',sans-serif; }
.mix { display:flex; height:8px; gap:2px; border-radius:4px; overflow:hidden; }
.mix-legend { display:flex; justify-content:space-between; font-size:12px; color:var(--muted); margin-top:6px; }
.mix-legend i { display:inline-block; width:8px; height:8px; border-radius:2px; margin-right:5px; }
.c-dist { background:var(--c-dist); } .c-batt { background:var(--c-batt); } .c-safe { background:var(--c-safe); }
.pair { display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:8px; }
@media (max-width:420px) { .pair { grid-template-columns:1fr; } }   /* too narrow for two equal buttons: stack them */
.pair .q-btn__content { flex-wrap:nowrap; white-space:nowrap; }
.compare { background:var(--card) !important; color:var(--ink); border-radius:14px; max-height:82vh; overflow:auto;
           scrollbar-width:none; min-width:360px; }
.q-btn.bg-primary .q-btn__content { color:var(--on-primary); }   /* Quasar's layered .text-white !important beats ours on .q-btn */
.q-btn.q-btn { text-transform:none; font-family:inherit; font-weight:500; letter-spacing:0; border-radius:var(--r); }
.q-field--outlined .q-field__control { border-radius:var(--r); }
.q-table, .q-table__card { font-family:inherit; background:transparent; color:var(--ink); }
@media (max-width:900px) {
  .app { height:auto; overflow:visible; display:flex; flex-direction:column; gap:12px; padding-bottom:12px; }
  .map-wrap { position:relative; height:55vh; }
  .sheet { position:static; width:auto; margin:0 12px; }
  .panel { overflow:visible; }
}
@media (prefers-reduced-motion:reduce) { .tile { transition:none; } }
</style>
"""


def build_page(G, front, link_default: str) -> None:
    from nicegui import run, ui

    ui.add_head_html(CSS)
    reasons = G.graph.get("no_go_reasons") or []
    usable_wh = config.BATTERY_WH * (1.0 - config.BATTERY_RESERVE)
    latlon = lambda path: [[G.nodes[n]["lat"], G.nodes[n]["lon"]] for n in path]   # noqa: E731
    reachable = max(nx.strongly_connected_components(G), key=len)   # any two of these have a path
    state = {"preset": "mixed_cargo", "result": None, "t_tags": time.perf_counter(), "layers": [], "syncing": False,
             "front": front, "alt": [], "ends": {"start": front[0][1][0], "dest": front[0][1][-1]},
             "placing": None, "planning": False, "pad": {}}

    def box(pts):
        return [[min(p[0] for p in pts), min(p[1] for p in pts)], [max(p[0] for p in pts), max(p[1] for p in pts)]]

    with ui.element("div").classes("app"):
        # map: full bleed; the two sheets float over it
        with ui.element("div").classes("map-wrap") as map_wrap:
            m = ui.leaflet(center=tuple(latlon(front[0][1])[0]), zoom=14, options={"zoomSnap": 0.25})
            m.layers.clear()                                  # drop default OSM tiles before first render
            m.tile_layer(url_template="https://tile.openstreetmap.org/{z}/{x}/{y}.png",   # tinted in CSS
                         options={"attribution": '&copy; <a href="https://openstreetmap.org">OpenStreetMap</a>',
                                  "maxZoom": 19})
            m.generic_layer(name="rectangle", args=[box(latlon(reachable)), {   # where start/destination can go
                "className": "area", "weight": 1, "dashArray": "4 4", "fill": False, "interactive": False}])
            route0 = latlon(front[0][1])
            pins = {key: m.generic_layer(name="circleMarker", args=[pt, {"radius": 7, "weight": 2, "fillOpacity": 1, "className": cls}])
                    for key, pt, cls in (("start", route0[0], "pin-depot"), ("dest", route0[-1], "pin-drop"))}
            bounds = box([pt for _, path in front for pt in latlon(path)])

            async def on_map_init() -> None:
                m.run_map_method("invalidateSize")
                wide = await ui.run_javascript("window.innerWidth > 900")
                pad = {"paddingTopLeft": [430, 60], "paddingBottomRight": [220, 60]} if wide else {"paddingTopLeft": [30, 30], "paddingBottomRight": [80, 30]}
                m.run_map_method("fitBounds", bounds, pad)    # keep the routes clear of both sheets
                state["pad"] = pad
                for key, text in (("start", "Start"), ("dest", "Destination")):
                    m.run_layer_method(pins[key].id, "bindTooltip", text,
                                       {"permanent": True, "direction": "right", "offset": [8, 0], "className": "pin"})
            m.on("init", on_map_init)
            m.on("map-click", lambda e: on_map_click(e))

        with ui.element("div").classes("sheet panel"):
            # title + weather
            with ui.element("div").classes("step").style("gap:6px"):
                with ui.element("div").classes("top"):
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

            # 1 start + destination: type "lat, lon" + Enter, or press the pin and click the map
            with ui.element("div").classes("step"):
                with ui.element("div").classes("step-head"):
                    ui.label("1").classes("step-num")
                    ui.label("Where to?")
                end_in = {}
                for key, name in (("start", "Start"), ("dest", "Destination")):
                    end_in[key] = ui.input(name).props('dense outlined spellcheck=false inputmode=decimal') \
                        .classes(f"w-full end end-{key}").tooltip("Latitude, longitude. Press Enter to plan.")
                    with end_in[key].add_slot("prepend"):
                        ui.element("span").classes("end-dot")
                    with end_in[key].add_slot("append"):
                        ui.button(icon="place", on_click=lambda _e, k=key: place(k)) \
                            .props(f'flat dense round title="Pick {name.lower()} on the map" aria-label="Pick {name.lower()} on the map"')
                    end_in[key].on("keydown.enter", lambda _e: on_typed())
                where_note = ui.label("Type latitude, longitude in both and press Enter, or press the pin and click inside "
                                      "the dashed area.").classes("status")

            # 2 payload
            with ui.element("div").classes("step"):
                with ui.element("div").classes("step-head"):
                    ui.label("2").classes("step-num")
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

            # 3 route
            with ui.element("div").classes("step"):
                with ui.element("div").classes("step-head"):
                    ui.label("3").classes("step-num")
                    ui.label("Chosen route")
                route_box = ui.element("div").classes("step")

            # 4 send
            with ui.element("div").classes("step"):
                with ui.element("div").classes("step-head"):
                    ui.label("4").classes("step-num")
                    ui.label("Send to QGroundControl")
                mission_note = ui.label().classes("warn")
                link = ui.input("Drone connection", value=link_default).props("dense outlined").classes("w-full")
                with ui.element("div").classes("pair"):
                    save_btn = ui.button("Save plan", icon="save_alt").props("unelevated") \
                        .tooltip(f"Saves a .plan file to {qgc_missions_dir()}")
                    up_btn = ui.button("Upload to drone", icon="upload").props("outline")
                status = ui.label("Arm and start the flight from QGroundControl.").classes("status")   # results replace the hint

        # why this route
        with ui.element("div").classes("sheet why"):
            ui.label("Why this route").classes("step-head")
            why_box = ui.element("div").classes("step")
            with ui.dialog() as compare, ui.card().classes("compare"):
                compare_title = ui.label().classes("step-head")
                table = ui.table(columns=[
                    {"name": c, "label": lbl, "field": c, "align": "left"} for c, lbl in (
                        ("pick", ""), ("dist", "km"), ("wh", "Wh"), ("risk", "Risk"), ("score", "Score"))
                ], rows=[], row_key="id", pagination=0).classes("w-full").props("dense flat hide-bottom")
                ui.button("Close", on_click=compare.close).props("flat").classes("self-end")
            compare_btn = ui.button(icon="table_rows", on_click=compare.open) \
                .props("flat dense").classes("self-start")

    dark = ui.dark_mode(None)                          # None = follow the OS setting
    THEMES = ((None, "brightness_auto", "follows your system"), (True, "dark_mode", "dark"), (False, "light_mode", "light"))

    def cycle_theme() -> None:
        i = next(k for k, (v, _, _) in enumerate(THEMES) if v is dark.value)
        value, icon, name = THEMES[(i + 1) % len(THEMES)]
        dark.value = value
        theme.props(f'icon={icon} title="Theme: {name}" aria-label="Theme: {name}"')

    def refresh() -> None:
        t = {k: int(s.value) for k, s in sliders.items()}
        front = state["front"]
        r = state["result"] = select_payload_route(G, front, t["F"], t["W"], t["U"], t["P"], write_outputs=False)
        state["t_tags"] = time.perf_counter()
        for key, tile in tiles.items():
            tile.classes(add="on") if key == state["preset"] else tile.classes(remove="on")
        custom_tag.set_visibility(state["preset"] == CUSTOM)
        route_box.clear()
        why_box.clear()
        with route_box:
            if r.hold_advisory:
                ui.label(r.hold_advisory).classes("warn")
            if r.cost_vector:
                with ui.element("div").classes("readouts"):
                    for value, unit, note in (
                            (f"{r.cost_vector[0]:.2f}", "km", "Flight distance"),
                            (f"{route_energy_wh(r.cost_vector[1], t['W']):.1f}", "Wh", f"of {usable_wh:.0f} Wh usable"),
                            (f"{r.cost_vector[2]:.2f}", "", "Risk exposure")):
                        ui.html(f"<b>{value}<em>{unit}</em></b><span>{note}</span>", sanitize=False).classes("readout")
        with why_box:
            if r.cost_vector:
                ui.label(route_story(front, r.cost_vector, r.weights)).classes("story")
            else:
                ui.label("No route can be flown for this payload right now (see the hold note).").classes("story")
            ui.html(tradeoff_svg(front, r.selected_index), sanitize=False)
            ui.html("<div class='muted' style='margin-bottom:6px'>How this payload weighs it</div><div class='mix'>" + "".join(
                f"<div class='{c}' style='flex:{r.weights[k]:.4f}'></div>" for k, _, c in MIX) + "</div>"
                "<div class='mix-legend'>" + "".join(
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
            for pin in pins.values():                          # keep pins above the route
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

    def show_ends() -> None:
        for key, name in (("start", "Start"), ("dest", "Destination")):
            lat, lon = latlon([state["ends"][key]])[0]
            on = state["placing"] == key
            end_in[key].value = f"{lat:.5f}, {lon:.5f}"
            m.run_layer_method(pins[key].id, "setLatLng", [lat, lon])
            end_in[key].props(f'label="{name}: click the map…"' if on else f'label="{name}"')
            end_in[key].classes(add="on") if on else end_in[key].classes(remove="on")
        map_wrap.classes(add="placing") if state["placing"] else map_wrap.classes(remove="placing")

    def draw_alternatives() -> None:
        for layer in state["alt"]:
            m.remove_layer(layer)
        state["alt"] = [m.generic_layer(name="polyline", args=[latlon(path), {"className": "alt-route", "weight": 1.5, "opacity": 0.7}])
                        for _, path in state["front"]]
        n = len(state["front"])
        compare_title.text = f"All {n} candidate routes"
        compare_btn.text = f"Compare all {n} routes"

    def place(key: str) -> None:
        state["placing"] = None if state["placing"] == key else key     # second press cancels
        show_ends()

    async def on_map_click(e) -> None:
        if state["placing"] is not None:
            await set_ends({state["placing"]: (e.args["latlng"]["lat"], e.args["latlng"]["lng"])})

    async def on_typed() -> None:
        """Enter in either field applies both, so text typed in the other one is never dropped."""
        points = {}
        for key, inp in end_in.items():
            nums = re.findall(r"-?\d+(?:\.\d+)?", inp.value or "")
            if len(nums) != 2:
                ui.notify("Type latitude, longitude, for example 12.98570, 80.24371", type="warning")
                return
            points[key] = (float(nums[0]), float(nums[1]))
        await set_ends(points, fit=True)

    async def set_ends(points: dict, fit: bool = False) -> None:
        """Snap clicked or typed points to the lattice, re-run Tier 1, redraw; old pair kept on failure."""
        if state["planning"]:
            ui.notify("Still planning the last pair. Try again in a moment.", type="warning")
            return
        old = state["ends"]
        try:
            ends = old | {key: snap_click(G, lat, lon, reachable) for key, (lat, lon) in points.items()}
        except ValueError as exc:
            ui.notify(f"Pick a point inside the dashed area: that point is {exc}.", type="warning")
            show_ends()
            return
        if ends["start"] == ends["dest"]:
            ui.notify("Start and destination must be different points.", type="warning")
            show_ends()
            return
        state["ends"], state["placing"], state["planning"] = ends, None, True
        show_ends()
        where_note.text = "Planning routes…"
        new, truncated, problem = [], False, "No route between those points. Try another spot."
        try:
            new, truncated = await run.io_bound(plan_between, G, state["ends"]["start"], state["ends"]["dest"])
        except Exception as exc:
            problem = f"Planning failed: {exc}"
        finally:
            state["planning"] = False
        if not new:                                     # keep the previous pair and its routes
            state["ends"] = old
            show_ends()
            where_note.text = problem
            return
        state["front"] = new
        where_note.text = f"{len(new)} candidate routes." + (
            " Search budget hit, the list may be incomplete." if truncated else "")
        draw_alternatives()
        refresh()
        if fit:                                         # a typed point may be off screen
            m.run_map_method("fitBounds", box([pt for _, path in new for pt in latlon(path)]), state["pad"])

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
    show_ends()
    draw_alternatives()
    refresh()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--graph", default=str(DEFAULT_GRAPH_PATH))
    p.add_argument("--front", default=str(DEFAULT_FRONT_PATH))
    p.add_argument("--link", default=DEFAULT_LINK, help="pymavlink connection string for Upload")
    p.add_argument("--port", type=int, default=None, help="default 8080; --native picks a free port")
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--native", action="store_true", help="open in a desktop window instead of the browser")
    args = p.parse_args(argv)

    from nicegui import ui

    G, front = load_dashboard_artifacts(args.graph, args.front)

    @ui.page("/")
    def index():
        build_page(G, front, args.link)

    ui.run(title="Delivery route planner", port=args.port, reload=False, show=not args.no_browser,
           native=args.native, window_size=(1280, 820) if args.native else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

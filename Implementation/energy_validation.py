"""
energy_validation.py — Plan G: does the energy model match measured drone flights?
==================================================================================
Data: Rodrigues et al. 2021, Sci. Data 8:143, DOI 10.1038/s41597-021-00930-x (CMU, DJI Matrice 100,
209 flights, payload 0 / 250 / 500 g, cruise 4-12 m/s, triangular route, on-board anemometer).
Files live in cache/cmu_m100/ (parameters.csv, flights.zip -> flights/flights/<id>.csv).  Parsed
with numpy only; nothing from the files is ever executed.

Model under test (module1 energy_cost + module4 route_energy_wh), per leg of length d:
    e [Wh/km] = A(speed) * (m / m0)^k * (1 + bh*max(0,HW)/V + bc*CW/V + bt*max(0,-HW)/V)
  current constants: k = 1.5, bh = BETA_HEAD 0.40, bc = BETA_CROSS 0.15, bt = 0 (tailwind clamp)
  V = V_CRUISE (10 m/s).  A(speed) absorbs the airframe scale (K_CAL), so absolute Wh/km is NOT
  tested here (M100 3.68 kg vs F450 1.5 kg); only the shape (mass, wind, grade, speed) is.

Subcommands (run from Implementation/):
    python energy_validation.py fit                 # G1-G4: segment, fit terms, bootstrap, hold-out
    python energy_validation.py planner [--workers 6] [--cases-dir ...]   # G5: effect on the planner
Output: outputs/energy_validation/ (summary.md, fit_table.csv, legs.csv, flights.csv,
        holdout.csv, group_power.csv, fit_results.json, prediction.png, planner_effect.csv)

shortcuts: leg wind = anemometer mean over the leg (not a forecast), so the hold-out is optimistic
about wind knowledge; the compass offset of the anemometer angle is estimated from the data (the
true wind must agree between the 3 legs of a flight), not taken from a datasheet.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import config as cfg

trapz = getattr(np, "trapezoid", None) or np.trapz   # numpy 1.x / 2.x
DATA = HERE / "cache" / "cmu_m100"
OUT = HERE / "outputs" / "energy_validation"
M0_KG = 3.68                 # paper: take-off mass without payload (3680 g)
V_REF = cfg.V_CRUISE_KMH / 3.6   # m/s, wind terms are divided by this (same ratio as km/h / km/h)
SPEEDS = (4.0, 6.0, 8.0, 10.0, 12.0)
CURRENT = dict(k=1.5, bh=cfg.BETA_HEAD, bc=cfg.BETA_CROSS, bt=0.0)
FREE = ("k", "bh", "bc", "bt")
LEVEL_GRADE = 0.05           # |dz|/d below this = level cruise leg
RESERVE_COVER = 1.0 / (1.0 - cfg.BATTERY_RESERVE) - 1.0   # obs/pred - 1 the 20 % reserve absorbs (25 %)


# ───────────────────────────── G1: load + segment ─────────────────────────────

def smooth(v, k=5):
    return np.convolve(v, np.ones(k) / k, mode="same")


def wh(P, t, i, j):
    return float(trapz(P[i:j + 1], t[i:j + 1]) / 3600.0)


def read_flights(data: Path = DATA):
    """Yield (id, parameters row, structured array) for every flight CSV."""
    root = data / "flights" / "flights"
    root = root if root.is_dir() else data / "flights"
    with open(data / "parameters.csv", newline="") as f:
        par = {int(r["flight"]): r for r in csv.DictReader(f)}
    for fid, p in sorted(par.items()):
        fp = root / f"{fid}.csv"
        if fp.exists():
            yield fid, p, np.genfromtxt(fp, delimiter=",", names=True)


def find_legs(a, cmd: float):
    """
    Cruise cores of one flight: moving runs (speed > 0.6 cmd, gaps < 1.5 s) split where the GPS
    track turns > 25 deg, then trimmed to the span where speed >= 0.8 cmd; core >= 3 s.
    Returns [(i, j)] sample index pairs (inclusive).
    """
    t = a["time"]
    n = len(t)
    lat0 = math.radians(a["position_y"][0])
    x = (a["position_x"] - a["position_x"][0]) * 111320.0 * math.cos(lat0)
    y = (a["position_y"] - a["position_y"][0]) * 110540.0
    v = smooth(np.hypot(a["velocity_x"], a["velocity_y"]))
    idx = np.where(v > 0.6 * cmd)[0]
    runs, legs = [], []
    if len(idx):
        s = p = idx[0]
        for i in idx[1:]:
            if t[i] - t[p] > 1.5:
                runs.append((s, p))
                s = i
            p = i
        runs.append((s, p))
    for s, e in runs:
        k = 5
        brg = [math.degrees(math.atan2(x[min(i + k, n - 1)] - x[i], y[min(i + k, n - 1)] - y[i])) % 360
               for i in range(s, e + 1)]
        cuts = [s] + [s + j for j in range(1, len(brg))
                      if abs((brg[j] - brg[j - 1] + 180) % 360 - 180) > 25] + [e + 1]
        for c0, c1 in zip(cuts[:-1], cuts[1:]):
            fast = [i for i in range(c0, c1) if v[i] >= 0.8 * cmd]
            if len(fast) >= 3 and t[fast[-1]] - t[fast[0]] >= 3.0:
                legs.append((fast[0], fast[-1]))
    return legs, x, y


def leg_row(a, i, j, x, y):
    """Measured quantities of one cruise core (air vector stored at compass offset 0)."""
    t = a["time"]
    P = a["battery_voltage"] * a["battery_current"]
    sp = np.hypot(a["velocity_x"], a["velocity_y"])
    dur = t[j] - t[i]
    d = float(trapz(sp[i:j + 1], t[i:j + 1]))
    dx, dy = x[j] - x[i], y[j] - y[i]
    hd = math.atan2(dx, dy)
    ang = np.radians(a["wind_angle"][i:j + 1])
    s = a["wind_speed"][i:j + 1]
    z = smooth(a["position_z"])
    return dict(t0=float(t[i]), dur=float(dur), d_m=d, E_wh=wh(P, t, i, j), vg=d / dur,
                hd=hd, va_e=float(np.mean(s * np.sin(ang))), va_n=float(np.mean(s * np.cos(ang))),
                airspeed=float(np.mean(s)), dz=float(z[j] - z[i]), z=float(z[i]))


def wind_terms(rows, offset_deg: float):
    """Headwind HW and crosswind CW (m/s, along / across the ground track) per leg row."""
    o = math.radians(offset_deg)
    for r in rows:
        e = r["va_e"] * math.cos(o) + r["va_n"] * math.sin(o)
        n = r["va_n"] * math.cos(o) - r["va_e"] * math.sin(o)
        ue, un = math.sin(r["hd"]), math.cos(r["hd"])
        r["HW"] = e * ue + n * un - r["vg"]          # airspeed along track minus ground speed
        r["CW"] = abs(e * un - n * ue)
    return rows


def mean_wind_terms(rows, offset_deg: float):
    """Copy of rows with HW / CW from the flight-mean ground wind (steady-wind assumption, less leg noise)."""
    o, by = math.radians(offset_deg), {}
    for r in rows:
        e = r["va_e"] * math.cos(o) + r["va_n"] * math.sin(o)
        n = r["va_n"] * math.cos(o) - r["va_e"] * math.sin(o)
        by.setdefault(r["flight"], []).append((r["vg"] * math.sin(r["hd"]) - e, r["vg"] * math.cos(r["hd"]) - n))
    out = []
    for r in rows:
        w = np.mean(by[r["flight"]], axis=0)
        ue, un = math.sin(r["hd"]), math.cos(r["hd"])
        out.append(dict(r, HW=-(w[0] * ue + w[1] * un), CW=abs(w[0] * un - w[1] * ue)))
    return out


def estimate_offset(rows, grid=range(-40, 21, 2)):
    """Anemometer compass offset: the ground wind vg - va must agree across a flight's 3 legs."""
    by = {}
    for r in rows:
        by.setdefault(r["flight"], []).append(r)
    trip = [v for v in by.values() if len(v) == 3]
    def spread(off):
        o, tot = math.radians(off), []
        for legs in trip:
            w = []
            for r in legs:
                e = r["va_e"] * math.cos(o) + r["va_n"] * math.sin(o)
                n = r["va_n"] * math.cos(o) - r["va_e"] * math.sin(o)
                w.append((r["vg"] * math.sin(r["hd"]) - e, r["vg"] * math.cos(r["hd"]) - n))
            tot.append(np.std(np.array(w), axis=0).mean())
        return float(np.mean(tot))
    sc = {o: spread(o) for o in grid}
    best = min(sc, key=sc.get)
    return best, sc[best], sc[0], len(trip)


def flight_phases(a, cores, cmd):
    """Energy split of one flight: take-off climb, cruise cores, descent, rest (turns, accel, hover)."""
    t, P = a["time"], a["battery_voltage"] * a["battery_current"]
    air = np.where(P > 50)[0]
    if not len(air) or not cores:
        return None
    f0, f1 = int(air[0]), int(air[-1])
    z = smooth(a["position_z"])
    zc = float(np.median([z[i] for i, _ in cores]))
    up = next((k for k in range(f0, f1) if z[k] >= zc - 2.0), None)
    dn = next((k for k in range(f1, f0, -1) if z[k] >= zc - 2.0), None)
    if up is None or dn is None or not up < cores[0][0] or not dn > cores[-1][1]:
        return None
    cruise = sum(wh(P, t, i, j) for i, j in cores)
    climb, desc, tot = wh(P, t, f0, up), wh(P, t, dn, f1), wh(P, t, f0, f1)
    return dict(E_total=tot, E_climb=climb, E_cruise=cruise, E_descent=desc,
                E_other=tot - climb - cruise - desc,
                climb_dz=float(z[up] - z[f0]), climb_s=float(t[up] - t[f0]),
                P_climb=climb * 3600 / (t[up] - t[f0]),
                desc_dz=float(z[dn] - z[f1]), desc_s=float(t[f1] - t[dn]),
                P_desc=desc * 3600 / (t[f1] - t[dn]))


def build_tables(data: Path = DATA):
    """Per-leg rows, per-flight rows, hover power (H flights, 0 g)."""
    legs, flights, hover = [], [], []
    for fid, p, a in read_flights(data):
        cmd, pay, route = float(p["speed"]), float(p["payload"]), p["route"]
        if route == "H":
            P = a["battery_voltage"] * a["battery_current"]
            hover.append(float(np.mean(P[P > 50])))
            continue
        if route not in ("R1", "R6", "R7") or cmd not in SPEEDS:
            continue
        cores, x, y = find_legs(a, cmd)
        for n, (i, j) in enumerate(cores):
            r = leg_row(a, i, j, x, y)
            r.update(flight=fid, leg=n, cmd=cmd, payload_g=pay, m_kg=M0_KG + pay / 1000.0,
                     route=route, alt=p["altitude"], date=p["date"])
            legs.append(r)
        ph = flight_phases(a, cores, cmd)
        if ph:
            ph.update(flight=fid, cmd=cmd, payload_g=pay, m_kg=M0_KG + pay / 1000.0, route=route,
                      alt=p["altitude"], n_legs=len(cores))
            flights.append(ph)
    return legs, flights, hover


# ───────────────────────────── G2: fit ─────────────────────────────

def arrays(rows):
    """Fit arrays from leg rows (wind terms already attached)."""
    g = lambda k: np.array([r[k] for r in rows], dtype=float)
    return dict(ci=np.array([SPEEDS.index(r["cmd"]) for r in rows]), lm=np.log(g("m_kg") / M0_KG),
                xh=np.maximum(g("HW"), 0) / V_REF, xc=g("CW") / V_REF, xt=np.maximum(-g("HW"), 0) / V_REF,
                d=g("d_m") / 1000.0, E=g("E_wh"), fl=g("flight").astype(int))


def predict(th, X):
    """Leg energy (Wh) = d * A * (m/m0)^k * (1 + wind terms); th holds lnA (5) + k, bh, bc, bt."""
    f = np.maximum(1 + th["bh"] * X["xh"] + th["bc"] * X["xc"] + th["bt"] * X["xt"], 0.05)
    return X["d"] * np.exp(th["lnA"])[X["ci"]] * np.exp(th["k"] * X["lm"]) * f


def fit(X, free=FREE, init=None):
    """Levenberg-Marquardt on ln(pred/obs); `free` shape terms move, the rest stay at `init`/CURRENT.
    A per speed level is then rescaled so the summed energy matches (no log-bias underprediction)."""
    th = dict(CURRENT, **(init or {}))
    lnA = np.array([math.log(max((X["E"][X["ci"] == c] / X["d"][X["ci"] == c]).mean(), 1e-3))
                    if (X["ci"] == c).any() else 0.0 for c in range(len(SPEEDS))])
    names = list(free)
    pack = lambda: np.concatenate([lnA, [th[k] for k in names]])
    def resid(v):
        t2 = dict(th, lnA=v[:len(SPEEDS)], **dict(zip(names, v[len(SPEEDS):])))
        return np.log(predict(t2, X)) - np.log(X["E"])
    v, lam = pack(), 1e-3
    r = resid(v)
    for _ in range(60):
        J = np.empty((len(r), len(v)))
        for q in range(len(v)):
            h = np.zeros_like(v); h[q] = 1e-6
            J[:, q] = (resid(v + h) - resid(v - h)) / 2e-6
        step = np.linalg.solve(J.T @ J + lam * np.eye(len(v)), -J.T @ r)
        r2 = resid(v + step)
        if r2 @ r2 < r @ r:
            v, r, lam = v + step, r2, lam / 3
            if np.abs(step).max() < 1e-9:
                break
        else:
            lam *= 5
    th.update(zip(names, v[len(SPEEDS):]))
    th["lnA"] = v[:len(SPEEDS)].copy()
    ratio = predict(th, X)
    for c in range(len(SPEEDS)):
        m = X["ci"] == c
        if m.any():
            th["lnA"][c] += math.log(X["E"][m].sum() / ratio[m].sum())
    return th


def subset(X, mask):
    return {k: v[mask] for k, v in X.items()}


def bootstrap(X, n=500, seed=1, **kw):
    """Fit again on n resamples of whole flights; returns the list of parameter dicts."""
    rng = np.random.default_rng(seed)
    ids = np.unique(X["fl"])
    out = []
    for _ in range(n):
        pick = rng.choice(ids, len(ids))
        out.append(fit(subset(X, np.concatenate([np.where(X["fl"] == f)[0] for f in pick])), **kw))
    return out


def ci(boot, key, q=(2.5, 97.5)):
    return tuple(float(x) for x in np.percentile([b[key] for b in boot], q))


# ───────────────────────────── G3: hold-out ─────────────────────────────

def flight_energy(X, pred):
    """Per-flight summed cruise energy: observed and predicted."""
    ids = np.unique(X["fl"])
    return ids, np.array([X["E"][X["fl"] == f].sum() for f in ids]), np.array([pred[X["fl"] == f].sum() for f in ids])


def split(ids, seed, frac=0.7):
    p = np.random.default_rng(seed).permutation(ids)
    k = int(round(frac * len(p)))
    return set(p[:k]), set(p[k:])


def holdout(X, seed):
    """Fit three variants on 70 % of flights, predict flight cruise energy of the other 30 %."""
    tr, te = split(np.unique(X["fl"]), seed)
    mtr, mte = np.isin(X["fl"], list(tr)), np.isin(X["fl"], list(te))
    Xtr, Xte = subset(X, mtr), subset(X, mte)
    variants = {"current": fit(Xtr, free=()),
                "fitted": fit(Xtr, free=FREE),
                "speed_only": fit(Xtr, free=(), init=dict(k=0.0, bh=0.0, bc=0.0, bt=0.0))}
    res = {}
    for name, th in variants.items():
        ids, obs, pr = flight_energy(Xte, predict(th, Xte))
        err = (pr - obs) / obs
        res[name] = dict(ids=ids, obs=obs, pred=pr, mape=float(np.abs(err).mean()),
                         worst_under=float(err.min()), worst_obs_over_pred=float((obs / pr - 1).max()),
                         th=th)
    return res, sorted(tr), sorted(te)


# ───────────────────────────── driver: fit ─────────────────────────────

def write_csv(path: Path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def climb_terms(flights, hover_w, th10, boot_seed=2, n=500):
    """Extra Wh per metre climbed (take-off) / descended (landing) vs hover, as a multiple of the
    model's d*|grade| cost (= A(10 m/s)*(m/m0)^k / 1000 Wh per metre)."""
    p_h = float(np.mean(hover_w))
    out = {"hover_w": p_h, "n_hover": len(hover_w)}
    for tag, dz, dt, pw in (("climb", "climb_dz", "climb_s", "P_climb"), ("descent", "desc_dz", "desc_s", "P_desc")):
        vals, mult = [], []
        for f in flights:
            rate = abs(f[dz]) / f[dt]
            if abs(f[dz]) < 10 or rate < 0.3:
                continue
            ph = p_h * (f["m_kg"] / M0_KG) ** th10["k"]
            extra = (f[pw] - ph) / rate / 3600.0           # Wh per metre
            model = math.exp(th10["lnA"][SPEEDS.index(10.0)]) * (f["m_kg"] / M0_KG) ** th10["k"] / 1000.0
            vals.append(extra); mult.append(extra / model)
        rng = np.random.default_rng(boot_seed)
        bm = [np.mean(rng.choice(mult, len(mult))) for _ in range(n)]
        out[tag] = dict(n=len(vals), wh_per_m=float(np.mean(vals)), mult=float(np.mean(mult)),
                        mult_ci=tuple(float(x) for x in np.percentile(bm, (2.5, 97.5))))
    return out


def run_fit(args):
    OUT.mkdir(parents=True, exist_ok=True)
    legs, flights, hover = build_tables(Path(args.data))
    off, spread_best, spread_zero, n3 = estimate_offset([r for r in legs if r["route"] == "R1"])
    wind_terms(legs, off)
    for r in legs:
        r["grade"] = r["dz"] / r["d_m"]
        r["e_wh_km"] = r["E_wh"] / (r["d_m"] / 1000.0)
    main = [r for r in legs if abs(r["grade"]) < LEVEL_GRADE and r["payload_g"] <= 500 and r["route"] in ("R1", "R6")
            and r["E_wh"] > 0 and r["d_m"] > 30]
    X = arrays(main)
    n_fl = len(np.unique(X["fl"]))
    write_csv(OUT / "legs.csv", legs)
    write_csv(OUT / "flights.csv", flights)

    # mass exponent, mass only (no wind terms) and joint
    th_m = fit(X, free=("k",), init=dict(bh=0, bc=0, bt=0))
    boot_m = bootstrap(X, args.boot, free=("k",), init=dict(bh=0, bc=0, bt=0))
    th = fit(X)
    boot = bootstrap(X, args.boot)
    Xm = arrays(mean_wind_terms(main, off))           # robustness: flight-mean wind instead of per-leg wind
    th_mw, boot_mw = fit(Xm), bootstrap(Xm, args.boot)
    # tailwind: share of legs, energy vs the same model without the wind terms
    tail = X["xt"] > 0.2
    th_nw = dict(th, bh=0, bc=0, bt=0)
    tail_vs_calm = float((X["E"][tail] / predict(th_nw, subset(X, tail))).mean() - 1) if tail.any() else float("nan")
    head = X["xh"] > 0.2
    head_vs_calm = float((X["E"][head] / predict(th_nw, subset(X, head))).mean() - 1) if head.any() else float("nan")
    A_cmd = {f"{c:g}": float(math.exp(th["lnA"][i])) for i, c in enumerate(SPEEDS) if (X["ci"] == i).any()}
    A_ci = {f"{c:g}": tuple(float(x) for x in np.percentile([math.exp(b["lnA"][i]) for b in boot], (2.5, 97.5)))
            for i, c in enumerate(SPEEDS) if (X["ci"] == i).any()}
    best_speed = min(A_cmd, key=A_cmd.get)

    # payload-group table
    grp = []
    for c in SPEEDS:
        for pay in (0.0, 250.0, 500.0):
            s = [r for r in main if r["cmd"] == c and r["payload_g"] == pay]
            if s:
                grp.append(dict(cmd_ms=c, payload_g=pay, legs=len(s), flights=len({r["flight"] for r in s}),
                                mean_power_w=float(np.mean([r["E_wh"] * 3600 / r["dur"] for r in s])),
                                mean_wh_per_km=float(np.mean([r["e_wh_km"] for r in s]))))
    write_csv(OUT / "group_power.csv", grp)

    # hold-out: fixed seed headline + repeated splits
    SEED = 42
    ho, tr, te = holdout(X, SEED)
    reps = [holdout(X, 1000 + s)[0] for s in range(args.splits)]
    rep = {n: dict(mape_mean=float(np.mean([r[n]["mape"] for r in reps])), mape_sd=float(np.std([r[n]["mape"] for r in reps])),
                   worst_under_min=float(min(r[n]["worst_under"] for r in reps)),
                   worst_under_median=float(np.median([r[n]["worst_under"] for r in reps])),
                   cover_share=float(np.mean([r[n]["worst_obs_over_pred"] <= RESERVE_COVER for r in reps])))
           for n in ("current", "fitted", "speed_only")}
    write_csv(OUT / "holdout.csv",
              [dict(flight=int(f), cmd=float(next(r["cmd"] for r in main if r["flight"] == f)),
                    payload_g=float(next(r["payload_g"] for r in main if r["flight"] == f)), obs_wh=float(o),
                    **{f"pred_{n}_wh": float(ho[n]["pred"][q]) for n in ho})
               for q, (f, o) in enumerate(zip(ho["current"]["ids"], ho["current"]["obs"]))])

    # 750 g flight (not in the paper's 0/250/500 labels): predicted with the fitted model
    odd = [r for r in legs if r["payload_g"] > 500 and abs(r["grade"]) < LEVEL_GRADE]
    odd_cmp = None
    if odd:
        Xo = arrays(odd)
        odd_cmp = dict(flight=int(odd[0]["flight"]), obs=float(Xo["E"].sum()), pred=float(predict(th, Xo).sum()),
                       payload_g=odd[0]["payload_g"])
    # grade legs (R7 climbing cruise legs) vs level model
    steep = [r for r in legs if abs(r["grade"]) >= LEVEL_GRADE and r["payload_g"] <= 500 and r["E_wh"] > 0 and r["cmd"] in SPEEDS]
    steep_cmp = []
    if steep:
        Xs = arrays(steep)
        for r, p in zip(steep, predict(th, Xs)):
            steep_cmp.append(dict(flight=int(r["flight"]), grade=r["grade"], obs_over_level_pred=r["E_wh"] / float(p)))

    fl_ok = [f for f in flights if f["route"] == "R1" and f["payload_g"] <= 500]
    ph = {k: float(np.mean([f[k] / f["E_total"] for f in fl_ok])) for k in ("E_climb", "E_cruise", "E_descent", "E_other")}
    cl = climb_terms(fl_ok, hover, th)

    # G4 side: M100 numbers
    A10 = A_cmd["10"]
    p_h = cl["hover_w"]
    g4 = dict(A10_wh_km=A10, wh_km_per_kg=A10 / M0_KG, hover_w=p_h, hover_w_per_kg=p_h / M0_KG,
              f450_hover_w_indic=p_h / M0_KG * cfg.M_UAV_KG,
              f450_wh_km_indic=p_h / M0_KG * cfg.M_UAV_KG / cfg.V_CRUISE_KMH,
              f450_wh_km_prop_mass=A10 / M0_KG * cfg.M_UAV_KG)

    res = dict(n_legs=len(main), n_flights=n_fl, offset_deg=off, offset_spread=spread_best, spread_at_zero=spread_zero,
               offset_flights=n3, theta=dict(th, lnA=[float(x) for x in th["lnA"]]),
               ci={k: ci(boot, k) for k in FREE},
               mean_wind={k: [float(th_mw[k]), *ci(boot_mw, k)] for k in FREE},
               k_mass_only=th_m["k"], k_mass_only_ci=ci(boot_m, "k"), A_cmd=A_cmd, A_ci=A_ci, best_speed=best_speed,
               tail_vs_nowind=tail_vs_calm, head_vs_nowind=head_vs_calm, n_tail=int(tail.sum()), n_head=int(head.sum()),
               holdout={n: {k: v for k, v in ho[n].items() if k in ("mape", "worst_under", "worst_obs_over_pred")} for n in ho},
               n_splits=args.splits, holdout_fitted_params={k: float(ho["fitted"]["th"][k]) for k in FREE}, n_train=len(tr), n_test=len(te),
               repeated=rep, phase_share=ph, climb=cl, odd=odd_cmp, steep=steep_cmp, g4=g4,
               wind_mean_ms={k: float(np.mean(v)) for k, v in (("HW", [r["HW"] for r in main]), ("CW", [r["CW"] for r in main]))},
               hw_range=[float(np.percentile([r["HW"] for r in main], 5)), float(np.percentile([r["HW"] for r in main], 95))],
               hw_minmax=[float(min(r["HW"] for r in main)), float(max(r["HW"] for r in main))],
               cw_p95=float(np.percentile([r["CW"] for r in main], 95)))
    (OUT / "fit_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    rows = [dict(term="mass exponent k (joint fit)", model=1.5, fitted=th["k"], ci_lo=res["ci"]["k"][0], ci_hi=res["ci"]["k"][1]),
            dict(term="mass exponent k (mass only, no wind terms)", model=1.5, fitted=th_m["k"], ci_lo=res["k_mass_only_ci"][0], ci_hi=res["k_mass_only_ci"][1]),
            dict(term="BETA_HEAD", model=cfg.BETA_HEAD, fitted=th["bh"], ci_lo=res["ci"]["bh"][0], ci_hi=res["ci"]["bh"][1]),
            dict(term="BETA_CROSS", model=cfg.BETA_CROSS, fitted=th["bc"], ci_lo=res["ci"]["bc"][0], ci_hi=res["ci"]["bc"][1]),
            dict(term="tailwind coefficient (model clamps to 0)", model=0.0, fitted=th["bt"], ci_lo=res["ci"]["bt"][0], ci_hi=res["ci"]["bt"][1])]
    rows += [dict(term=f"{n} (flight-mean wind variant)", model=m, fitted=res["mean_wind"][k][0], ci_lo=res["mean_wind"][k][1], ci_hi=res["mean_wind"][k][2])
             for n, m, k in (("k", 1.5, "k"), ("BETA_HEAD", cfg.BETA_HEAD, "bh"), ("BETA_CROSS", cfg.BETA_CROSS, "bc"), ("tailwind coefficient", 0.0, "bt"))]
    rows += [dict(term=f"A(speed {c} m/s) Wh/km at 3.68 kg, calm", model="n/a (airframe scale)", fitted=A_cmd[c],
                  ci_lo=A_ci[c][0], ci_hi=A_ci[c][1]) for c in A_cmd]
    rows += [dict(term=f"grade term: extra Wh/m {t} vs model d*|grade| (multiplier)", model=1.0, fitted=cl[t]["mult"],
                  ci_lo=cl[t]["mult_ci"][0], ci_hi=cl[t]["mult_ci"][1]) for t in ("climb", "descent")]
    write_csv(OUT / "fit_table.csv", rows)
    plot(ho, X, th, A_cmd, A_ci, main)
    (OUT / "summary_fit.md").write_text(fit_summary(res, grp), encoding="utf-8")
    (OUT / "summary.md").write_text(fit_summary(res, grp), encoding="utf-8")
    print((OUT / "summary.md").read_text(encoding="utf-8"))


def plot(ho, X, th, A_cmd, A_ci, main):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
    o = ho["current"]["obs"]
    lim = [0, max(o.max(), ho["current"]["pred"].max(), ho["fitted"]["pred"].max()) * 1.05]
    ax[0].plot(lim, lim, "k-", lw=0.8)
    ax[0].fill_between(lim, [l * 0.8 for l in lim], [l * 1.0 for l in lim], color="0.9", label="pred 0-20 % low")
    for n, c in (("speed_only", "tab:gray"), ("current", "tab:red"), ("fitted", "tab:blue")):
        ax[0].scatter(o, ho[n]["pred"], s=14, c=c, label=f"{n} MAPE {100*ho[n]['mape']:.1f} %")
    ax[0].set_xlabel("measured cruise energy per flight (Wh)"); ax[0].set_ylabel("predicted (Wh)")
    ax[0].set_title("Hold-out flights (30 %)"); ax[0].legend(fontsize=8)
    cs = [float(c) for c in A_cmd]
    ax[1].errorbar(cs, [A_cmd[f"{c:g}"] for c in cs], yerr=[[A_cmd[f"{c:g}"] - A_ci[f"{c:g}"][0] for c in cs],
                   [A_ci[f"{c:g}"][1] - A_cmd[f"{c:g}"] for c in cs]], fmt="o-")
    ax[1].axvline(V_REF, ls="--", c="gray"); ax[1].set_xlabel("commanded ground speed (m/s)")
    ax[1].set_ylabel("Wh/km, calm, 3.68 kg"); ax[1].set_title("Energy per km vs speed (dashed = V_CRUISE)")
    hw = np.array([r["HW"] for r in main]); e = np.array([r["e_wh_km"] for r in main])
    base = np.array([math.exp(th["lnA"][SPEEDS.index(r["cmd"])]) * (r["m_kg"] / M0_KG) ** th["k"] for r in main])
    ax[2].scatter(hw, e / base, s=8, alpha=0.5)
    xs = np.linspace(hw.min(), hw.max(), 50)
    ax[2].plot(xs, 1 + np.where(xs > 0, th["bh"], th["bt"]) * np.abs(xs) / V_REF, "b-", label="fitted")
    ax[2].plot(xs, 1 + np.where(xs > 0, cfg.BETA_HEAD, 0) * np.abs(xs) / V_REF, "r--", label="current model")
    ax[2].set_xlabel("headwind (+) / tailwind (-) per leg (m/s)"); ax[2].set_ylabel("energy / calm-mass-speed baseline")
    ax[2].legend(); ax[2].set_title("Wind term (crosswind not shown)")
    fig.tight_layout(); fig.savefig(OUT / "prediction.png", dpi=130); plt.close(fig)


def pct(x):
    return f"{100*x:.1f} %"


def fit_summary(R, grp):
    th, c = R["theta"], R["ci"]
    f = lambda k: f"{th[k]:.2f} (95 % CI {c[k][0]:.2f} to {c[k][1]:.2f})"
    h = R["holdout"]
    rp = R["repeated"]
    L = ["# Plan G: energy model vs CMU DJI M100 flights", "",
         f"Data: {R['n_flights']} flights, {R['n_legs']} level cruise legs (triangular routes, 0 / 250 / 500 g, 4-12 m/s). "
         f"Anemometer compass offset estimated at {R['offset_deg']} deg (within-flight wind spread {R['offset_spread']:.2f} m/s "
         f"vs {R['spread_at_zero']:.2f} at 0 deg, {R['offset_flights']} flights). Wind per leg = anemometer mean, not a forecast.", "",
         "## G2 fitted terms", "",
         "| term | current model | fitted M100 |", "|---|---|---|",
         f"| mass exponent k, joint fit | 1.5 | {f('k')} |",
         f"| mass exponent k, mass only | 1.5 | {R['k_mass_only']:.2f} (95 % CI {R['k_mass_only_ci'][0]:.2f} to {R['k_mass_only_ci'][1]:.2f}) |",
         f"| BETA_HEAD | {cfg.BETA_HEAD} | {f('bh')} |",
         f"| BETA_CROSS | {cfg.BETA_CROSS} | {f('bc')} |",
         f"| tailwind coefficient | 0 (clamped) | {f('bt')} |", "",
         f"Robustness, wind taken as the flight-mean ground wind (steady-wind assumption, less leg noise): k {R['mean_wind']['k'][0]:.2f}, "
         f"BETA_HEAD {R['mean_wind']['bh'][0]:.2f} ({R['mean_wind']['bh'][1]:.2f} to {R['mean_wind']['bh'][2]:.2f}), "
         f"BETA_CROSS {R['mean_wind']['bc'][0]:.2f} ({R['mean_wind']['bc'][1]:.2f} to {R['mean_wind']['bc'][2]:.2f}), "
         f"tailwind {R['mean_wind']['bt'][0]:.2f} ({R['mean_wind']['bt'][1]:.2f} to {R['mean_wind']['bt'][2]:.2f}).", "",
         f"Wind range in the data: headwind 5th-95th percentile {R['hw_range'][0]:.1f} to {R['hw_range'][1]:.1f} m/s (extremes {R['hw_minmax'][0]:.1f} / {R['hw_minmax'][1]:.1f}; benchmark winds of 25 km/h = 6.9 m/s are inside this), crosswind 95th percentile {R['cw_p95']:.1f} m/s "
         f"(V_CRUISE = {V_REF:.0f} m/s). Legs with headwind > 2 m/s use {pct(R['head_vs_nowind'])} more energy than the no-wind model; "
         f"legs with tailwind > 2 m/s use {pct(R['tail_vs_nowind'])} (negative = saving the planner's clamp ignores).", "",
         "### Energy per km vs speed (calm, 3.68 kg, Wh/km)", "", "| speed m/s | Wh/km | 95 % CI |", "|---|---|---|"]
    L += [f"| {s} | {R['A_cmd'][s]:.1f} | {R['A_ci'][s][0]:.1f} to {R['A_ci'][s][1]:.1f} |" for s in R["A_cmd"]]
    cl = R["climb"]
    L += ["", f"Lowest energy per km in the data: {R['best_speed']} m/s. Planner V_CRUISE = 10 m/s.", "",
          "### Grade term (extra energy per metre of height change vs hover, as a multiple of the model's d*|grade| cost)", "",
          f"Hover power from {cl['n_hover']} hover flights: {cl['hover_w']:.0f} W at 3.68 kg.", "",
          "| phase | flights | extra Wh per metre | multiple of model (1.0 = model right) |", "|---|---|---|---|"]
    L += [f"| {t} | {cl[t]['n']} | {cl[t]['wh_per_m']:.4f} | {cl[t]['mult']:.2f} (95 % CI {cl[t]['mult_ci'][0]:.2f} to {cl[t]['mult_ci'][1]:.2f}) |"
          for t in ("climb", "descent")]
    if R["steep"]:
        L += ["", "Climbing/descending cruise legs (R7, tiny sample), measured / level-model energy: " +
              ", ".join(f"flight {s['flight']} grade {s['grade']:+.2f}: {s['obs_over_level_pred']:.2f}" for s in R["steep"])]
    ps = R["phase_share"]
    L += ["", "### Where the flight energy goes (mean share of total flight energy, R1 flights)", "",
          f"cruise legs {pct(ps['E_cruise'])}, take-off climb {pct(ps['E_climb'])}, landing descent {pct(ps['E_descent'])}, "
          f"turns / accelerations / hover {pct(ps['E_other'])}. The planner's edge energy covers only the cruise legs.", "",
          "## G3 hold-out (70 / 30 split by flight, seed 42)", "",
          f"{R['n_train']} training flights, {R['n_test']} test flights. Prediction = summed cruise-leg energy per flight, using each leg's measured wind. "
          "Each variant refits only the speed scale A on training flights; 'current' keeps k 1.5 / BETA 0.40 / 0.15 / tail 0, 'speed_only' ignores mass and wind, 'fitted' refits every term.", "",
          "| variant | MAPE | worst underprediction (pred vs measured) | worst measured / pred - 1 | 20 % reserve covers it (<= 25 %) |", "|---|---|---|---|---|"]
    for n in ("speed_only", "current", "fitted"):
        L.append(f"| {n} | {pct(h[n]['mape'])} | {pct(h[n]['worst_under'])} | {pct(h[n]['worst_obs_over_pred'])} | "
                 f"{'yes' if h[n]['worst_obs_over_pred'] <= RESERVE_COVER else 'NO'} |")
    ok = h["fitted"]["mape"] < 0.15 and h["fitted"]["worst_obs_over_pred"] <= RESERVE_COVER
    L += ["", f"Plan G pass test (fitted MAPE < 15 % and the 20 % reserve covers the worst underprediction): **{'PASS' if ok else 'FAIL'}** on the M100 cruise energy.",
          "", f"Repeated random 70 / 30 splits ({R['n_splits']} splits):", "",
          "| variant | MAPE mean +- sd | worst underprediction, median / worst split | splits where reserve covers worst flight |", "|---|---|---|---|"]
    for n in ("speed_only", "current", "fitted"):
        L.append(f"| {n} | {pct(rp[n]['mape_mean'])} +- {pct(rp[n]['mape_sd'])} | {pct(rp[n]['worst_under_median'])} / {pct(rp[n]['worst_under_min'])} | {pct(rp[n]['cover_share'])} |")
    if R["odd"]:
        o = R["odd"]
        L += ["", f"Flight {o['flight']} is labelled {o['payload_g']:.0f} g in parameters.csv (the paper lists only 0 / 250 / 500 g). "
              f"Excluded from fits; fitted model predicts {o['pred']:.1f} Wh vs {o['obs']:.1f} Wh measured on its legs (extrapolation check, one flight)."]
    g = R["g4"]
    L += ["", "## G4 M100 side of the F450 scale check", "",
          f"M100 at 10 m/s, 3.68 kg, calm: {g['A10_wh_km']:.1f} Wh/km = {g['wh_km_per_kg']:.2f} Wh/km/kg. Hover {g['hover_w']:.0f} W = {g['hover_w_per_kg']:.0f} W/kg.",
          f"Naive scale to an F450 of {cfg.M_UAV_KG} kg (power proportional to mass, 10 m/s = 36 km/h): hover about {g['f450_hover_w_indic']:.0f} W, "
          f"{g['f450_wh_km_indic']:.1f} Wh/km from the hover-power scaling or {g['f450_wh_km_prop_mass']:.1f} Wh/km from the cruise-per-kg scaling, against K_CAL_WH_PER_KM {cfg.K_CAL_WH_PER_KM}. "
          "Indicative only (different disk loading, props, efficiency); the eCalc run in plan G step G4 replaces it.", "",
          "## Limits", "",
          "- Different, heavier airframe (DJI M100, 3.68 kg, 6S): shape of the model is tested, not absolute Wh/km.",
          "- Payload only up to 500 g (mass ratio 1.14). The planner's W3 = 1.0 kg is 1.67x airframe mass, so the exponent there is an extrapolation.",
          "- Wind comes from a body-mounted anemometer averaged over each leg (rotor wash and mast effects, noisy): errors in the wind inputs bias wind terms towards zero.",
          "- Ground speed is held at the commanded value, so a headwind raises airspeed; the planner assumes a fixed airspeed. The fitted wind terms are the effect at fixed ground speed.",
          "- Cruise legs 8-60 s long (the plan asked for 20 s; at 10-12 m/s a leg is only about 12 s), one test site, 2019, battery ageing and temperature not modelled.",
          "- Hold-out error is optimistic about wind: the planner will use a forecast, not the wind measured on the leg."]
    return "\n".join(L) + "\n"


# ───────────────────────────── G5: planner effect ─────────────────────────────

def mass_map(k: float):
    """payload kg dict such that ((m+p')/m)^1.5 == ((m+p)/m)^k (module4 hard-codes the exponent 1.5)."""
    m = cfg.M_UAV_KG
    return {w: m * (((m + p) / m) ** (k / 1.5) - 1.0) for w, p in cfg.PAYLOAD_MASS_KG.items()}


def status(front, k, kmul=1.0):
    """{preset: (feasible, selected node path or None)} for one front under exponent k and K_CAL x kmul."""
    from module4_tier2_payload import PAYLOAD_PRESETS, TierTwoSelector
    sel = TierTwoSelector(front)
    out = {}
    for name, t in PAYLOAD_PRESETS.items():
        r = sel.select_detailed(t["F"], t["W"], t["U"], t["P"], write_outputs=False,
                                k_cal_wh_per_km=cfg.K_CAL_WH_PER_KM * kmul, payload_mass_kg=mass_map(k))
        out[name] = (r.hold_advisory is None, None if r.hold_advisory else tuple(sel.pareto_front[r.selected_index][1]))
    return out


def _group_job(job):
    """One area: baseline + saved-front scenarios, and a full re-search with fitted BETA terms."""
    import os
    from module1_graph_builder import apply_weather
    from module2_tier1_moastar import TierOneEngine
    from run_real_benchmarks import area_environment, build_area_graph, select_areas, wind_snapshot
    area_id, cases_dir, th, kmuls = job
    area = select_areas([area_id])[0]
    cases = [c for c in (json.loads(p.read_text()) for p in sorted(Path(cases_dir).glob("*.json")))
             if c["labels"]["area"] == area_id and c["namoa_front"]]
    env = area_environment(area, offline=True, use_fixtures=False)
    rows = []
    b0 = (cfg.BETA_HEAD, cfg.BETA_CROSS)
    try:
        for box_m in sorted({c["labels"]["box_m"] for c in cases}):
            base = build_area_graph(area, float(box_m), cases[0]["settings"]["spacing_m"], env, True)
            for wind in sorted({c["labels"]["wind"] for c in cases if c["labels"]["box_m"] == box_m}):
                group = [c for c in cases if c["labels"]["box_m"] == box_m and c["labels"]["wind"] == wind]
                snap = wind_snapshot(area, wind)
                G0 = base.copy()
                apply_weather(G0, snap)
                for c in group:       # guard: caches + current constants reproduce the saved fronts
                    err = max(abs(sum(G0[u][v]["cost"][i] for u, v in zip(p[:-1], p[1:])) - g[i])
                              for g, p in c["namoa_front"] for i in range(3))
                    if err > 1e-3:
                        raise RuntimeError(f"{c['key']}: rebuilt graph does not reproduce the saved front (err {err:.2e})")
                G = base.copy()
                cfg.BETA_HEAD, cfg.BETA_CROSS = th["bh"], th["bc"]
                apply_weather(G, snap)
                cfg.BETA_HEAD, cfg.BETA_CROSS = b0
                for c in group:
                    front0 = [(g, p) for g, p in c["namoa_front"]]
                    lab = c["labels"]
                    row = dict(case=c["key"], area=lab["area"], wind=wind, od=lab["od"], box_m=lab["box_m"], front=len(front0),
                               min_energy=min(g[1] for g, _ in front0))
                    base_st = status(front0, 1.5)
                    scen = {"k_fitted": status(front0, th["k"])}
                    for km in kmuls:
                        scen[f"K_x{km:g}"] = status(front0, 1.5, km)
                    # re-search on the graph with fitted BETA (exponent also fitted)
                    eng = TierOneEngine(G, c["source"], c["target"], max_explored=c["settings"]["max_explored"])
                    front1 = eng.run()
                    scen["beta_k_fitted_research"] = status(front1, th["k"])
                    row["re_truncated"] = int(bool(eng.truncated))
                    for name in base_st:
                        row[f"base_{name}"] = base_st[name][0]
                        for s, st in scen.items():
                            row[f"{s}_{name}"] = st[name][0]
                            row[f"{s}_{name}_pick_same"] = int(st[name][1] == base_st[name][1]) if (st[name][0] and base_st[name][0]) else ""
                    rows.append(row)
                print(f"[G5] {area_id} {box_m} m {wind}: {len(group)} case(s)", flush=True)
    finally:
        cfg.BETA_HEAD, cfg.BETA_CROSS = b0
    return rows


def run_planner(args):
    from multiprocessing import Pool
    from module4_tier2_payload import PAYLOAD_PRESETS
    from run_real_benchmarks import select_areas
    R = json.loads((OUT / "fit_results.json").read_text(encoding="utf-8"))
    th = R["theta"]
    kmuls = (0.5, 1.5, 2.0)
    jobs = [(a["id"], args.cases_dir, th, kmuls) for a in select_areas(None)]
    with Pool(min(args.workers, len(jobs))) as pool:
        rows = [r for rs in pool.map(_group_job, jobs) for r in rs]
    write_csv(OUT / "planner_effect.csv", rows)
    presets = list(PAYLOAD_PRESETS)
    scen = ["k_fitted"] + [f"K_x{k:g}" for k in kmuls] + ["beta_k_fitted_research"]
    L = ["", "## G5 effect on the planner (72 saved real-area cases x 4 presets)", "",
         f"Constants applied in-process only (config.py untouched): k {th['k']:.2f}, BETA_HEAD {th['bh']:.2f}, BETA_CROSS {th['bc']:.2f}. "
         f"K_CAL_WH_PER_KM stays {cfg.K_CAL_WH_PER_KM}: the M100 cannot set the F450 scale, so it is swept x0.5 / 1.5 / 2 instead. "
         f"Baseline = current constants, battery-filtered selection ({len(rows)} cases).", "",
         "| scenario | preset results feasible -> HOLD | HOLD -> feasible | pick changed (feasible both) | pick same |", "|---|---|---|---|---|"]
    base_hold = sum(1 for r in rows for p in presets if not r[f"base_{p}"])
    base_feas = len(rows) * len(presets) - base_hold
    for s in scen:
        a = sum(1 for r in rows for p in presets if r[f"base_{p}"] and not r[f"{s}_{p}"])
        b = sum(1 for r in rows for p in presets if not r[f"base_{p}"] and r[f"{s}_{p}"])
        same = sum(1 for r in rows for p in presets if r[f"{s}_{p}_pick_same"] == 1)
        diff = sum(1 for r in rows for p in presets if r[f"{s}_{p}_pick_same"] == 0)
        L.append(f"| {s} | {a} | {b} | {diff} | {same} |")
    L += ["", f"Baseline (current constants): {base_feas} of {len(rows) * len(presets)} preset results feasible, {base_hold} HOLD "
          "(the saved benchmark picks ignore the battery filter, so HOLD cases are picks the battery check would not release).", "",
          "Per preset (baseline HOLD count / HOLD under fitted k / HOLD under beta+k re-search):", "",
          "| preset | W | baseline HOLD | k_fitted HOLD | beta+k re-search HOLD |", "|---|---|---|---|---|"]
    for p in presets:
        L.append(f"| {p} | {PAYLOAD_PRESETS[p]['W']} | {sum(1 for r in rows if not r[f'base_{p}'])} | "
                 f"{sum(1 for r in rows if not r[f'k_fitted_{p}'])} | {sum(1 for r in rows if not r[f'beta_k_fitted_research_{p}'])} |")
    L += ["", f"Re-search runs truncated by the explore cap: {sum(r['re_truncated'] for r in rows)} of {len(rows)}.", "",
          "Notes: W3 = 1.0 kg is beyond the 0.5 kg the M100 data cover, so any W3 flip from the fitted exponent is an extrapolation. "
          "Pick change = the selected route path differs from the baseline pick (both feasible)."]
    (OUT / "planner_effect.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (OUT / "summary.md").write_text((OUT / "summary_fit.md").read_text(encoding="utf-8") + "\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def main(argv=None):
    p = argparse.ArgumentParser(description="Plan G: energy model vs measured M100 flights")
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fit")
    f.add_argument("--data", default=str(DATA))
    f.add_argument("--boot", type=int, default=500)
    f.add_argument("--splits", type=int, default=100)
    g = sub.add_parser("planner")
    g.add_argument("--cases-dir", default="outputs/benchmarks_real_full/cases")
    g.add_argument("--workers", type=int, default=6)
    args = p.parse_args(argv)
    {"fit": run_fit, "planner": run_planner}[args.cmd](args)


if __name__ == "__main__":
    main()

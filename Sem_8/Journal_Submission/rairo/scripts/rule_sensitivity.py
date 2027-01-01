"""How much do picks depend on the tag multipliers (3, 2, 2) and on gamma?  -> ../data/rule_sensitivity.json"""
import json
from itertools import product
from pathlib import Path

import numpy as np

from rules import TAGS, normalise

HERE = Path(__file__).resolve().parents[1]
CASES = HERE.parents[2] / "Implementation/outputs/benchmarks_real_full_v3/cases"


def picks(N, mult, gamma):
    W = np.array([[mult[0] * U, mult[1] * w, mult[2] * F] for F, w, U, _ in TAGS], float)
    g = np.array([gamma if P >= 4 else 1.0 for *_, P in TAGS])[:, None]
    W = (W / W.sum(1, keepdims=True)) ** g
    return ((W / W.sum(1, keepdims=True)) @ N.T).argmin(1)


fronts = []
for f in sorted(CASES.glob("*.json")):
    d = json.loads(f.read_text())
    if d["labels"]["od"] != "far":
        C = np.array([g for g, _ in d["namoa_front"]])
        span = np.ptp(C, axis=0)
        fronts.append(normalise(C, C.min(0), np.where(span > 1e-9, span, 0.0)))
base = [picks(N, (3, 2, 2), 1.07) for N in fronts]
out = {}
for name, mult, gamma in [("equal (1,1,1)", (1, 1, 1), 1.07), ("range-balanced (1,1,0.6)", (1, 1, .6), 1.07),
                          *[(f"{o} x{s}", tuple(m * (s if i == k else 1) for i, m in enumerate((3, 2, 2))), 1.07)
                            for (k, o), s in product(enumerate(("urgency", "weight", "fragility")), (0.5, 1.5))],
                          *[(f"gamma {g}", (3, 2, 2), g) for g in (1.0, 1.5, 2.0, 3.0)]]:
    out[name] = round(float(np.mean([np.mean(picks(N, mult, gamma) == b) for N, b in zip(fronts, base)])), 4)
pr = [(i, TAGS.index((*t[:3], 5))) for i, t in enumerate(TAGS) if t[3] == 1]
out["priority changes pick, share"] = {str(g): round(float(np.mean([np.mean([p[i] != p[j] for i, j in pr]) for p in
                                       (picks(N, (3, 2, 2), g) for N in fronts)])), 4) for g in (1.07, 1.5, 2.0, 3.0)}
(HERE / "data/rule_sensitivity.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))

"""Panel check: first-pass S3 (500 nodes, seed 303). NAMOA* 115 vs MOPSO 38."""
import sys, time, json, random, itertools
sys.path.insert(0, sys.argv[1])  # first-pass Implementation snapshot
import numpy as np, networkx as nx
from run_benchmarks import build_scenario
from module2_tier1_moastar import TierOneEngine, pareto_dominates
from module3_baselines import mopso_baseline, route_cost

G, s, t = build_scenario(500, 303)
print("graph", G.number_of_nodes(), G.number_of_edges(), "s,t", s, t)

t0 = time.perf_counter()
eng = TierOneEngine(G, s, t, max_explored=260_000)
front = eng.run()
print(f"NAMOA* routes {len(front)} in {time.perf_counter()-t0:.1f}s")

# 1. validity: recomputed cost, simple path, mutual non-dominance
costs = [route_cost(G, p) for _, p in front]
bad = sum(not np.allclose(c, g, atol=1e-6) for c, (g, _) in zip(costs, front))
simple = sum(len(set(p)) == len(p) for _, p in front)
dom = sum(pareto_dominates(a, b) for a, b in itertools.permutations(costs, 2))
print(f"cost mismatch {bad}, simple paths {simple}/{len(front)}, dominated pairs {dom}")

# 2. duplicates: identical cost vectors / near-identical
for dec in (6, 4, 3, 2):
    print(f"distinct cost vectors @ {dec} dp: {len({tuple(np.round(c, dec)) for c in costs})}")
uniq_paths = len({tuple(p) for _, p in front})
print("distinct paths", uniq_paths)

# 3. independent check: weighted-sum Dijkstra optima must sit on NAMOA* front
rng = np.random.default_rng(0)
cset = np.array(costs)
span = np.maximum(cset.max(0) - cset.min(0), 1e-9)
missed, found = 0, set()
for _ in range(400):
    w = rng.dirichlet([1, 1, 1]) / span
    p = nx.dijkstra_path(G, s, t, weight=lambda u, v, a: w[0]*a["distance"] + w[1]*a["energy"] + w[2]*a["risk"])
    c = np.array(route_cost(G, p))
    hit = np.where(np.all(np.abs(cset - c) < 1e-6, axis=1))[0]
    if len(hit): found.add(int(hit[0]))
    else: missed += 1
print(f"weighted-sum optima: {len(found)} distinct supported points, all on NAMOA* front: {missed == 0}")

# 4. MOPSO at first-pass budget (24 swarm, 30 iters, 2 reps, archive 60) and bigger budgets
def pooled(runs):
    pts = [r for run in runs for r in run]
    nd = [c for c, _ in pts if not any(pareto_dominates(o, c) for o, _ in pts)]
    return {tuple(np.round(c, 6)) for c in nd}

namoa_set = {tuple(np.round(c, 6)) for c in costs}
for sw, it, reps, arch in [(24, 30, 2, 60), (24, 30, 2, 500), (100, 200, 1, 500), (100, 200, 5, 500)]:
    t0 = time.perf_counter()
    runs = [mopso_baseline(G, s, t, seed=303 + r, swarm_size=sw, iterations=it, archive_size=arch).routes for r in range(reps)]
    P = pooled(runs)
    beats = sum(any(pareto_dominates(m, n) for m in P) for n in namoa_set)
    print(f"MOPSO {sw}x{it}x{reps} arch {arch}: per-run {[len(r) for r in runs]}, pooled ND {len(P)}, "
          f"on NAMOA* front {len(P & namoa_set)}, NAMOA* pts beaten {beats}, {time.perf_counter()-t0:.0f}s", flush=True)

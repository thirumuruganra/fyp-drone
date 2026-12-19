"""
Module 3 - Benchmark Planners
=============================
FYP B28: Payload-Aware Two-Tier UAV Route Planning

Planners the benchmark compares with the NAMOA* Tier 1 engine:
  * Exact, published, re-implemented here from the papers' pseudocode:
      emoa_star   EMOA*  - Ren et al., SoCS 2022 (arXiv:2202.08992); the frontier is the
                  sorted array + binary search of the journal version (TOA*-BS, AIJ 2024)
      ltmoa_star  LTMOA* - Hernandez et al., IJCAI 2023 (doi:10.24963/ijcai.2023/850)
      tmda        T-MDA  - Maristany de las Casas et al., Networks 82(3), 2023 (arXiv:2110.10978)
  * Approximate:
      mopso_baseline  "Tuned MOPSO" - our own MOPSO-style search (settings: tune_mopso.py)
      pymoo_mopso     MOPSO-CD from the pymoo library, library default coefficients

The exact planners use the same heuristic as NAMOA* (ideal_heuristic, also the papers' own)
and count it in runtime_s.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import defaultdict, deque
from dataclasses import dataclass
import heapq
import random
import time
from typing import Iterable

import networkx as nx
import numpy as np

from module1_graph_builder import haversine_km
from module2_tier1_moastar import (ideal_heuristic, pareto_dominates, update_pareto_front,
                                   weakly_dominates)


OBJECTIVES = ("distance", "energy", "risk")
TOL = 1e-9                    # same dominance tolerance as TierOneEngine


@dataclass
class BaselineResult:
    method: str
    routes: list[tuple[list[float], list]]
    runtime_s: float
    metadata: dict


def route_cost(G: nx.DiGraph, path: list) -> list[float]:
    """Return [distance, energy, risk] cumulative cost for a valid path."""
    if len(path) < 2:
        return [0.0, 0.0, 0.0]

    d = e = r = 0.0                      # plain floats: one numpy array per edge was most of the cost
    for u, v in zip(path[:-1], path[1:]):
        if not G.has_edge(u, v):
            raise ValueError(f"Invalid route edge: {u!r} -> {v!r}")
        edge = G[u][v]
        d, e, r = d + edge["distance"], e + edge["energy"], r + edge["risk"]
    return [round(float(x), 6) for x in (d, e, r)]


def is_valid_route(G: nx.DiGraph, path: Iterable, source, target) -> bool:
    """Check source, target, and edge continuity."""
    path = list(path)
    if not path or path[0] != source or path[-1] != target:
        return False
    return all(G.has_edge(u, v) for u, v in zip(path[:-1], path[1:]))


def nondominated_routes(routes: list[tuple[list[float], list]],
                        tol: float = TOL) -> list[tuple[list[float], list]]:
    """
    Non-dominated, de-duplicated routes.  Dominance is tested within `tol`, so a
    route that ties another up to float noise (costs summed in another order,
    e.g. MOPSO re-costing vs NAMOA labels) cannot survive next to a route that
    beats it in the other objectives.
    """
    front: list[tuple[list[float], list]] = []
    for costs, path in routes:
        cost_vec = [float(x) for x in costs]
        if any(weakly_dominates(g, cost_vec, tol) for g, _ in front):
            continue                                   # dominated or duplicate
        front = [(g, p) for g, p in front if not weakly_dominates(cost_vec, g, tol)]
        front.append((cost_vec, list(path)))
    return front


# ─────────────────────────────────────────────────────────────────────────────
#  Exact planners: EMOA*, LTMOA*, T-MDA
# ─────────────────────────────────────────────────────────────────────────────

def _exact_result(method, t0, labels, solution_ids, expanded, truncated) -> BaselineResult:
    """Rebuild solution paths from (node, g, parent id) labels."""
    routes = []
    for lid in solution_ids:
        path, cur = [], lid
        while cur != -1:
            path.append(labels[cur][0])
            cur = labels[cur][2]
        routes.append((list(labels[lid][1]), path[::-1]))
    # labels tied on the first objective can pop in float-noise order: drop the beaten one
    routes = sorted(nondominated_routes(routes), key=lambda x: tuple(x[0]))
    return BaselineResult(method, routes, time.perf_counter() - t0,
                          {"expanded": expanded, "truncated": truncated})


class _ArrayFrontier:
    """LTMOA*: unsorted array of truncated cost vectors, linear scan."""

    def __init__(self):
        self.items: list = []

    def dominates(self, b) -> bool:
        b0, b1 = b[0] + TOL, b[1] + TOL
        for a in self.items:
            if a[0] <= b0 and a[1] <= b1:
                return True
        return False

    def add(self, b) -> None:
        self.items = [a for a in self.items if not (b[0] <= a[0] and b[1] <= a[1])]
        self.items.append(b)


class _SortedFrontier:
    """EMOA* (three objectives): truncated vectors sorted on the first value, so the second falls."""

    def __init__(self):
        self.items: list = []

    def dominates(self, b) -> bool:
        i = bisect_right(self.items, (b[0] + TOL, float("inf"))) - 1
        return i >= 0 and self.items[i][1] <= b[1] + TOL

    def add(self, b) -> None:
        i = j = bisect_left(self.items, b)
        while j < len(self.items) and self.items[j][1] >= b[1]:
            j += 1
        self.items[i:j] = [b]


def _truncated_search(G, source, target, max_explored, method, frontier) -> BaselineResult:
    """
    Search loop shared by EMOA* (SoCS 2022, Alg. 1) and LTMOA* (IJCAI 2023, Alg. 5).

    OPEN is lexicographic on f = g + h, so the first objective never falls at a node and is
    left out of every dominance check. Both check at generation and again at extraction;
    they differ only in the frontier data structure.
    """
    t0 = time.perf_counter()
    h = ideal_heuristic(G, source, target)
    labels = [(source, (0.0, 0.0, 0.0), -1)]
    closed = defaultdict(frontier)                      # node -> truncated g of expanded labels
    goal = closed[target]
    open_set = [(h[source], 0)]
    solutions, expanded, truncated = [], 0, False

    while open_set:
        if expanded >= max_explored:
            truncated = True
            break
        f, lid = heapq.heappop(open_set)
        u, g, _ = labels[lid]
        if closed[u].dominates(g[1:]) or goal.dominates(f[1:]):
            continue
        closed[u].add(g[1:])
        if u == target:
            solutions.append(lid)
            continue
        expanded += 1
        for v in G.successors(u):
            if v not in h:
                continue
            edge, hv = G[u][v], h[v]
            g_new = (g[0] + edge["distance"], g[1] + edge["energy"], g[2] + edge["risk"])
            f_new = (g_new[0] + hv[0], g_new[1] + hv[1], g_new[2] + hv[2])
            if closed[v].dominates(g_new[1:]) or goal.dominates(f_new[1:]):
                continue
            labels.append((v, g_new, lid))
            heapq.heappush(open_set, (f_new, len(labels) - 1))
    return _exact_result(method, t0, labels, solutions, expanded, truncated)


def emoa_star(G: nx.DiGraph, source, target, max_explored: int = 200_000) -> BaselineResult:
    return _truncated_search(G, source, target, max_explored, "emoa", _SortedFrontier)


def ltmoa_star(G: nx.DiGraph, source, target, max_explored: int = 200_000) -> BaselineResult:
    return _truncated_search(G, source, target, max_explored, "ltmoa", _ArrayFrontier)


def tmda(G: nx.DiGraph, source, target, max_explored: int = 200_000) -> BaselineResult:
    """
    Targeted Multiobjective Dijkstra (Alg. 1 of the paper).

    The queue holds at most one path per node, the lexicographically smallest; other
    explored paths wait in one list per arc (NQP) and are tried again when that node's
    queue path is extracted. The paper's optional dominance bound is not used: it prunes
    little ("weak in most practical instances") and never changes the result.
    """
    t0 = time.perf_counter()
    h = ideal_heuristic(G, source, target)
    labels = [(source, (0.0, 0.0, 0.0), -1)]
    f_of = [h[source]]
    permanent = defaultdict(list)                       # node -> costs of its efficient paths
    waiting = defaultdict(deque)                        # arc (u, v) -> label ids, lexicographic
    in_queue = {source: 0}                              # node -> label id of its queue path
    heap = [(h[source], 0)]                             # decreaseKey = push again, skip stale
    expanded, truncated = 0, False

    def covered(costs, x) -> bool:
        a, b, c = x[0] + TOL, x[1] + TOL, x[2] + TOL
        for p in costs:
            if p[0] <= a and p[1] <= b and p[2] <= c:
                return True
        return False

    def enqueue(v, lid):
        in_queue[v] = lid
        heapq.heappush(heap, (f_of[lid], lid))

    solutions = []
    at_target = permanent[target]
    while heap:
        if expanded >= max_explored:
            truncated = True
            break
        _, lid = heapq.heappop(heap)
        v, g, _ = labels[lid]
        if in_queue.get(v) != lid:
            continue
        del in_queue[v]
        permanent[v].append(g)

        best = None                                     # nextQueuePath
        for u in G.predecessors(v):
            queue = waiting.get((u, v))
            while queue:
                c = queue[0]
                if covered(at_target, f_of[c]) or covered(permanent[v], labels[c][1]):
                    queue.popleft()
                    continue
                if best is None or f_of[c] < f_of[best[0]]:
                    best = (c, queue)
                break
        if best is not None:
            best[1].popleft()
            enqueue(v, best[0])

        if v == target:
            solutions.append(lid)
            continue
        expanded += 1
        for w in G.successors(v):                       # propagate
            if w not in h:
                continue
            edge, hw = G[v][w], h[w]
            g_new = (g[0] + edge["distance"], g[1] + edge["energy"], g[2] + edge["risk"])
            f_new = (g_new[0] + hw[0], g_new[1] + hw[1], g_new[2] + hw[2])
            if covered(at_target, f_new) or covered(permanent[w], g_new):
                continue
            labels.append((w, g_new, lid))
            f_of.append(f_new)
            new, old = len(labels) - 1, in_queue.get(w)
            if old is None:
                enqueue(w, new)
            elif f_new < f_of[old]:
                waiting[(labels[labels[old][2]][0], w)].appendleft(old)
                enqueue(w, new)
            else:
                waiting[(v, w)].append(new)
    return _exact_result("tmda", t0, labels, solutions, expanded, truncated)


# ─────────────────────────────────────────────────────────────────────────────
#  Tuned MOPSO (our own MOPSO-style search)
# ─────────────────────────────────────────────────────────────────────────────

def _archive_add(archive: list[tuple[list[float], list]], item: tuple[list[float], list], limit: int):
    """Add path to non-dominated archive, dedupe by node sequence, trim by diversity."""
    g_new, path_new = item
    if any(tuple(path_new) == tuple(path) for _, path in archive):
        return
    # np.allclose(g_new, g, atol=1e-9) written out: same test, ~20x faster on 3 floats
    if any(all(abs(a - b) <= 1e-9 + 1e-5 * abs(b) for a, b in zip(g_new, g)) for g, _ in archive):
        return
    update_pareto_front(archive, g_new, path_new)
    if len(archive) <= limit:
        return

    costs = np.array([g for g, _ in archive], dtype=float)
    mins = costs.min(axis=0)
    spans = np.maximum(costs.max(axis=0) - mins, 1e-12)
    norm = (costs - mins) / spans
    centroid = norm.mean(axis=0)
    keep_scores = np.linalg.norm(norm - centroid, axis=1)
    keep_idx = np.argsort(keep_scores)[-limit:]
    archive[:] = [archive[int(i)] for i in keep_idx]


def _random_walk_path(
    G: nx.DiGraph,
    source,
    target,
    rng: random.Random,
    bias: np.ndarray | None = None,
    max_steps: int | None = None,
) -> list | None:
    """
    Construct a valid simple path by stochastic next-hop choice.

    bias is an objective weight vector used to prefer lower scalar edge cost.
    The function falls back to None if the walk reaches a dead end.
    """
    max_steps = max_steps or max(12, int(G.number_of_nodes() * 1.5))
    path = [source]
    visited = {source}
    current = source

    for _ in range(max_steps):
        if current == target:
            return path

        candidates = [v for v in G.successors(current) if v not in visited]
        if not candidates:
            return None

        scored = []
        for v in candidates:
            edge_cost = np.array([
                G[current][v]["distance"],
                G[current][v]["energy"],
                G[current][v]["risk"],
            ], dtype=float)
            scalar = float(edge_cost @ bias) if bias is not None else float(edge_cost.sum())
            try:
                scalar += 0.25 * haversine_km(G.nodes[v]["y"], G.nodes[v]["x"],
                                              G.nodes[target]["y"], G.nodes[target]["x"])
            except (KeyError, TypeError):
                pass
            scored.append((v, scalar))

        scores = np.array([s for _, s in scored], dtype=float)
        scores = scores - scores.min()
        temperature = max(float(scores.std()), 1e-6)
        probs = np.exp(-scores / temperature)
        probs = probs / probs.sum()
        pick = rng.choices([v for v, _ in scored], weights=probs.tolist(), k=1)[0]
        path.append(pick)
        visited.add(pick)
        current = pick

    return path if current == target else None


def _repair_path(G: nx.DiGraph, prefix: list, target, objective_weights: np.ndarray) -> list | None:
    """Append a shortest suffix from prefix end to target, avoiding existing nodes when possible."""
    if not prefix:
        return None
    current = prefix[-1]
    blocked = set(prefix[:-1])
    if current in blocked or target in blocked:
        return None
    wd, we, wr = (float(x) for x in objective_weights)

    def weight(u, v, attrs):
        if u in blocked or v in blocked:
            return None                     # hides the edge; copying G per repair was >half of MOPSO runtime
        return wd * attrs["distance"] + we * attrs["energy"] + wr * attrs["risk"]

    try:
        suffix = nx.shortest_path(G, current, target, weight=weight)
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None
    return prefix[:-1] + suffix


def _guided_particle_path(
    G: nx.DiGraph,
    source,
    target,
    rng: random.Random,
    pbest: list | None,
    leader: list | None,
    weights: np.ndarray,
    guide_prob: float = 0.70,
) -> list | None:
    """Discrete PSO move: preserve a prefix, then repair with weighted shortest suffix."""
    guides = [p for p in (pbest, leader) if p]
    if guides and rng.random() < guide_prob:
        guide = rng.choice(guides)
        cut = rng.randint(1, max(1, len(guide) - 1))
        repaired = _repair_path(G, guide[:cut], target, weights)
        if repaired and is_valid_route(G, repaired, source, target):
            return repaired
    return _random_walk_path(G, source, target, rng, bias=weights)


def mopso_baseline(
    G: nx.DiGraph,
    source,
    target,
    seed: int = 42,
    swarm_size: int = 30,
    iterations: int = 40,
    archive_size: int = 60,
    guide_prob: float = 0.70,
    accept_prob: float = 0.35,
) -> BaselineResult:
    """
    Tuned MOPSO: compact MOPSO-style baseline for graph routes.

    Particles are valid source-target paths. Each iteration samples a random
    objective preference vector, follows personal/global guide paths when useful,
    repairs to the target with a weighted shortest suffix, and stores only
    non-dominated valid paths in the archive.
    """
    rng = random.Random(seed)
    t0 = time.perf_counter()

    objective_weights = [
        np.array([1.0, 0.0, 0.0]),
        np.array([0.0, 1.0, 0.0]),
        np.array([0.0, 0.0, 1.0]),
        np.array([1.0, 1.0, 1.0]) / 3.0,
    ]
    particles: list[list] = []

    for weights in objective_weights:
        try:
            path = _repair_path(G, [source], target, weights)
            if path and is_valid_route(G, path, source, target):
                particles.append(path)
        except nx.NetworkXException:
            pass

    attempts = 0
    while len(particles) < swarm_size and attempts < swarm_size * 20:
        attempts += 1
        weights = np.array([rng.random(), rng.random(), rng.random()], dtype=float)
        weights = weights / weights.sum()
        path = _random_walk_path(G, source, target, rng, bias=weights)
        if path and is_valid_route(G, path, source, target):
            particles.append(path)

    if not particles:
        fallback = nx.shortest_path(G, source, target, weight="distance")
        particles = [fallback]

    pbest = list(particles)
    pbest_costs = [route_cost(G, p) for p in pbest]
    archive: list[tuple[list[float], list]] = []
    for path in particles:
        _archive_add(archive, (route_cost(G, path), path), archive_size)

    for _ in range(iterations):
        next_particles = []
        for idx, path in enumerate(particles):
            leader = rng.choice(archive)[1] if archive else path
            weights = np.array([rng.random(), rng.random(), rng.random()], dtype=float)
            weights = weights / weights.sum()
            candidate = _guided_particle_path(
                G, source, target, rng, pbest[idx % len(pbest)], leader, weights, guide_prob
            )
            if not candidate or not is_valid_route(G, candidate, source, target):
                candidate = path

            cand_cost = route_cost(G, candidate)
            old_cost = pbest_costs[idx % len(pbest)]
            if pareto_dominates(cand_cost, old_cost) or (
                not pareto_dominates(old_cost, cand_cost) and rng.random() < accept_prob
            ):
                pbest[idx % len(pbest)] = candidate
                pbest_costs[idx % len(pbest)] = cand_cost

            _archive_add(archive, (cand_cost, candidate), archive_size)
            next_particles.append(candidate)
        particles = next_particles

    runtime_s = time.perf_counter() - t0
    return BaselineResult(
        method="tuned_mopso",
        routes=archive,
        runtime_s=runtime_s,
        metadata={
            "seed": seed,
            "swarm_size": swarm_size,
            "iterations": iterations,
            "archive_size": archive_size,
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
#  MOPSO-CD from pymoo
# ─────────────────────────────────────────────────────────────────────────────

PYMOO_WAYPOINTS = 1              # best of 1, 2, 3 on the tune_mopso.py tuning instances


def pymoo_mopso(G: nx.DiGraph, source, target, seed: int = 42, swarm_size: int = 100,
                iterations: int = 200, archive_size: int = 500) -> BaselineResult:
    """
    pymoo's MOPSO_CD with its default coefficients and the same route budget as Tuned MOPSO.

    pymoo moves particles through a box of real numbers, so a particle encodes a route:
    PYMOO_WAYPOINTS map positions (snapped to the nearest usable node) and one objective
    weight vector per leg. Legs are weighted shortest paths; loops are cut out.
    """
    # imported here: module 5 and the demos import this file and do not need pymoo
    from pymoo.algorithms.moo.mopso_cd import MOPSO_CD
    from pymoo.core.problem import Problem
    from pymoo.optimize import minimize
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra

    t0 = time.perf_counter()
    nodes = list(G.nodes)
    index = {n: i for i, n in enumerate(nodes)}
    edges = sorted((index[u], index[v], d["distance"], d["energy"], d["risk"])
                   for u, v, d in G.edges(data=True))
    costs = np.array([e[2:] for e in edges], dtype=float)
    graph = csr_matrix((np.ones(len(edges)), ([e[0] for e in edges], [e[1] for e in edges])),
                       shape=(len(nodes), len(nodes)))      # row-sorted: graph.data follows edges
    s, t = index[source], index[target]
    usable = np.array(sorted(index[n] for n in
                             (nx.descendants(G, source) | {source}) & (nx.ancestors(G, target) | {target})))
    xy = np.array([[G.nodes[nodes[i]]["x"], G.nodes[nodes[i]]["y"]] for i in usable], dtype=float)
    low = xy.min(axis=0)
    xy = (xy - low) / np.maximum(xy.max(axis=0) - low, 1e-12)
    n_weights = 3 * (PYMOO_WAYPOINTS + 1)

    def decode(x) -> list:
        spots = x[n_weights:].reshape(-1, 2)
        stops = [int(usable[np.argmin(((xy - p) ** 2).sum(axis=1))]) for p in spots] + [t]
        path, seen, a = [s], {s: 0}, s
        for leg, stop in enumerate(stops):
            weights = x[3 * leg:3 * leg + 3] + 1e-6     # all-zero weights would drop every edge
            graph.data = costs @ weights
            _, pred = dijkstra(graph, indices=a, return_predecessors=True)
            if stop != a and pred[stop] < 0:            # one-way edges: waypoint out of reach, skip it
                continue
            part, b = [], stop
            while b != a:
                part.append(b)
                b = int(pred[b])
            for n in reversed(part):
                if n in seen:                           # loop: go back to the first visit
                    for gone in path[seen[n] + 1:]:
                        del seen[gone]
                    del path[seen[n] + 1:]
                else:
                    seen[n] = len(path)
                    path.append(n)
            a = stop
        return [nodes[i] for i in path]

    class RouteProblem(Problem):
        def __init__(self):
            super().__init__(n_var=n_weights + 2 * PYMOO_WAYPOINTS, n_obj=3, xl=0.0, xu=1.0)

        def _evaluate(self, X, out, *args, **kwargs):
            out["F"] = np.array([route_cost(G, decode(x)) for x in X])

    class SeededMOPSO(MOPSO_CD):
        def _update_archive(self, pop):
            # pymoo 0.6.2 adds the swarm to the trimmed archive once more and, on overflow, cuts it
            # to 100 at random without using the seed. Leave room for it; the next call here trims.
            archive = super()._update_archive(pop)
            archive.max_size = self.archive_size + self.pop_size
            return archive

    # pymoo evaluates one extra starting swarm, like Tuned MOPSO: swarm x (iterations + 1) routes
    result = minimize(RouteProblem(), SeededMOPSO(pop_size=swarm_size, archive_size=archive_size),
                      ("n_gen", iterations), seed=seed)
    paths = [decode(x) for x in np.atleast_2d(result.algorithm.archive.get("X"))]
    routes = nondominated_routes([(route_cost(G, p), p) for p in paths])
    return BaselineResult("pymoo_mopso", routes, time.perf_counter() - t0,
                          {"seed": seed, "evaluations": int(result.algorithm.evaluator.n_eval)})

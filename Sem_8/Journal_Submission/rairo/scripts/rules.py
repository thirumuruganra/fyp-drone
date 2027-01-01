"""Tag weights and selection rules shared by the analysis scripts."""
from fractions import Fraction
from itertools import product

import numpy as np

GAMMA = 1.07
TAGS = list(product(range(1, 6), range(1, 4), range(1, 4), (1, 5)))      # P matters only as P < 4 / P >= 4
PRESETS = {"fragile": (5, 1, 1, 3), "emergency": (1, 1, 3, 5), "relief": (1, 3, 1, 2), "mixed": (3, 2, 2, 3)}
RULES = ("p1", "p2", "p4", "cheb", "topsis")
TOL = 1e-9


def weights(F, W, U, P):
    w = np.array([3.0 * U, 2.0 * W, 2.0 * F])                            # distance, energy, risk
    w /= w.sum()
    if P >= 4:
        w = w ** GAMMA
        w /= w.sum()
    return w


WT = np.array([weights(*t) for t in TAGS])                               # (90, 3)


def normalise(A, lo, span):
    return np.where(span > 0, (A - lo) / np.where(span > 0, span, 1.0), 0.0)


def scores(N, rule):
    """(tags, routes) matrix, smaller is better, N = normalised costs."""
    if rule[0] == "p":
        return WT @ (N ** int(rule[1:])).T
    if rule == "cheb":                                                   # ties: smallest plain sum, then route index
        rank = np.empty(len(N))
        rank[np.lexsort((np.arange(len(N)), np.round(N.sum(1), 9)))] = np.arange(len(N))
        return np.round((WT[:, None, :] * N[None]).max(axis=2), 9) + 1e-10 * rank / len(N)
    near = np.sqrt(((WT[:, None, :] * N[None]) ** 2).sum(axis=2))        # TOPSIS: closeness to ideal vs anti-ideal
    far = np.sqrt(((WT[:, None, :] * (1 - N)[None]) ** 2).sum(axis=2))
    return near / np.maximum(near + far, 1e-15)


def ranges(A):
    """(lowest, span) per objective; span 0 when an objective is constant."""
    span = np.ptp(A, axis=0)
    return A.min(0), np.where(span > 1e-9, span, 0.0)


def payoff_ranges(C):
    """Ranges guessed from the single-objective optima alone (lexicographic ties), i.e. from three scalar searches."""
    return ranges(C[[min(range(len(C)), key=lambda i: (round(C[i, k], 9), *np.round(C[i], 9))) for k in range(3)]])


def efficient(A):
    """Mask of the routes in A that no other route in A dominates."""
    le, lt = (A[:, None] <= A[None] + 1e-9).all(2), (A[:, None] < A[None] - 1e-9).any(2)
    return ~(le & lt).any(0)


def waste(NA, N):
    """Per route in NA: how much some efficient route in N improves all objectives that vary at once (0 = not strictly dominated)."""
    used = np.ptp(N, axis=0) > 0
    return np.maximum((NA[:, None][..., used] - N[None][..., used]).min(2).max(1), 0.0) if used.any() else np.zeros(len(NA))


def judge_old(Old, Re, C, rule):
    """
    Loss of picks made from stored routes after the costs changed; C = exact new front.
      stale     old costs and old ranges
      updated   new costs of the stored routes, dominated ones dropped, ranges of what is left
      rescaled  as updated, but ranges from the payoff table of the new costs (three scalar searches)
      missing   the best stored route for the true score: loss from absent routes alone
    """
    N, NR = normalise(C, *ranges(C)), normalise(Re, *ranges(C))
    exact, judge, w = scores(N, rule), scores(NR, rule), waste(NR, N)
    keep = np.flatnonzero(efficient(Re))
    t = np.arange(len(TAGS))
    picks = {"stale": scores(normalise(Old, *ranges(Old)), rule).argmin(1),
             "updated": keep[scores(normalise(Re[keep], *ranges(Re[keep])), rule).argmin(1)],
             "rescaled": keep[scores(normalise(Re[keep], *payoff_ranges(C)), rule).argmin(1)],
             "missing": judge.argmin(1)}
    out = {}
    for name, p in picks.items():
        reg = np.maximum(judge[t, p] - exact.min(1), 0)
        out |= {f"{name}_mean": float(reg.mean()), f"{name}_max": float(reg.max()), f"{name}_waste": float(w[p].mean()),
                f"{name}_same": float(np.mean(np.all(np.abs(Re[p] - C[exact.argmin(1)]) < 2e-5, axis=1)))}
    return out


def supported(C):
    """
    True where some strictly positive weight vector makes the route optimal for a weighted sum.

    Exact: costs are saved to 5 decimals, so they are integers after scaling. An LP solver's tolerance accepts near ties
    that only the weight (1, 0, 0) supports. Here the weight triangle is cut by w.(c_j - c_i) >= 0 for every other route j.
    """
    Z = [[round(x * 10**5) for x in row] for row in C.tolist()]
    out = []
    for i, ci in enumerate(Z):
        poly = [(Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))]
        for j, cj in enumerate(Z):
            if j == i:
                continue
            side = [sum(w * (b - a) for w, a, b in zip(v, ci, cj)) for v in poly]
            cut = []
            for k, (v, s) in enumerate(zip(poly, side)):
                u, r = poly[(k + 1) % len(poly)], side[(k + 1) % len(poly)]
                if s >= 0:
                    cut.append(v)
                if s * r < 0:
                    cut.append(tuple(x + s / (s - r) * (y - x) for x, y in zip(v, u)))
            poly = cut
            if not poly:
                break
        out.append(bool(poly) and all(sum(v[k] for v in poly) > 0 for k in range(3)))   # corner mean lies inside the region
    return np.array(out)


# self-check: ends and a lower middle point are supported, a point above the line between the ends is not
assert supported(np.array([[0, 2, 1], [1, .9, 1], [2, 0, 1]])).all()
assert supported(np.array([[0, 2, 1], [1, 1.00001, 1], [2, 0, 1]])).tolist() == [True, False, True]
# second route ties for the shortest and is not below the hull elsewhere: only (1, 0, 0) supports it
assert supported(np.array([[1, 5, 1], [1, 4, 4], [1, 1, 5], [2, 1, 1]])).tolist() == [True, False, True, True]

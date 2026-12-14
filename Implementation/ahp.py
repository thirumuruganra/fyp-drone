"""
ahp.py — Analytic Hierarchy Process weights (Plan A, risk weights step 1).
==========================================================================
Pairwise comparison matrix -> principal-eigenvector weights + Saaty consistency ratio
(CR = CI / RI, CI = (λmax − n) / (n − 1); CR < 0.1 = acceptable).

HOW TO RUN (from Implementation/):
    python ahp.py ahp_pairwise_template.csv
CSV: first row = labels, first column = labels, cells = Saaty 1–9 ratio of the ROW hazard
to the COLUMN hazard ("3", "1/3"); `#` lines ignored.  Labels must be the RISK_WEIGHTS keys.
"""

from __future__ import annotations

import csv
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

# Saaty random index (average CI of random reciprocal matrices) by matrix size n.
# shortcut: n = 11..15 as commonly cited from Saaty's extended table, not re-verified here;
# n <= 10 match the published 500-matrix table.  Check against the primary source before citing.
RI = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49,
      11: 1.51, 12: 1.48, 13: 1.56, 14: 1.57, 15: 1.59}
CR_LIMIT = 0.1


def ahp(A, tol: float = 1e-3) -> tuple[np.ndarray, float, float, float]:
    """Return (weights summing to 1, λmax, CI, CR) of a reciprocal pairwise matrix."""
    A = np.asarray(A, dtype=float)
    n = A.shape[0]
    if A.ndim != 2 or A.shape[1] != n:
        raise ValueError(f"matrix must be square, got shape {A.shape}")
    if n not in RI:
        raise ValueError(f"no random index for n = {n} (supported 1–{max(RI)})")
    if not np.all(A > 0):
        raise ValueError("all entries must be positive")
    if np.abs(A * A.T - 1.0).max() > tol:
        raise ValueError("matrix is not reciprocal (a_ij · a_ji must be 1)")
    vals, vecs = np.linalg.eig(A)
    i = int(vals.real.argmax())
    w = np.abs(vecs[:, i].real)
    w /= w.sum()
    lam = float(vals[i].real)
    ci = (lam - n) / (n - 1) if n > 1 else 0.0
    return w, lam, ci, (ci / RI[n] if RI[n] else 0.0)


def read_matrix(path) -> tuple[list[str], np.ndarray]:
    lines = [ln for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    rows = list(csv.reader(lines))
    labels = [c.strip() for c in rows[0][1:]]
    if [r[0].strip() for r in rows[1:]] != labels:
        raise ValueError("row labels must equal column labels, same order")
    return labels, np.array([[float(Fraction(c.strip())) for c in r[1:]] for r in rows[1:]])


def main(argv=None) -> int:
    import config as cfg
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    labels, A = read_matrix(argv[0])
    if sorted(labels) != sorted(cfg.RISK_WEIGHTS):
        raise ValueError(f"labels must be the RISK_WEIGHTS keys {sorted(cfg.RISK_WEIGHTS)}")
    w, lam, ci, cr = ahp(A)
    if np.all(A == 1):
        print("WARNING: every cell is 1 = the unfilled template, these equal weights mean nothing\n")
    weights = dict(zip(labels, w))
    print(f"lambda_max = {lam:.4f}   CI = {ci:.4f}   CR = {cr:.4f}  "
          + ("OK (< 0.1)" if cr < CR_LIMIT else "TOO INCONSISTENT: revise the judgements"))
    print("\nweights in config.RISK_WEIGHTS order (sum = 1; current RISK_WEIGHTS sum "
          f"= {sum(cfg.RISK_WEIGHTS.values()):.2f}, so rescale before replacing them):")
    for k in cfg.RISK_WEIGHTS:
        print(f'    "{k}": {weights[k]:.4f},   # current {cfg.RISK_WEIGHTS[k]}')
    return 0 if cr < CR_LIMIT else 1


if __name__ == "__main__":
    sys.exit(main())

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import ahp
import config as cfg

# Saaty's school-selection criteria matrix (Saaty 1980 "The Analytic Hierarchy Process";
# also in Saaty 1990 "How to make a decision"): learning, friends, school life, vocational
# training, college prep, music classes.  Published priorities .32 .14 .03 .13 .24 .14.
# Matrix and priorities are from the literature as remembered; not re-fetched when written.
# lambda_max is not asserted for that reason.
SCHOOL = [[1, 4, 3, 1, 3, 4],
          [1 / 4, 1, 7, 3, 1 / 5, 1],
          [1 / 3, 1 / 7, 1, 1 / 5, 1 / 5, 1 / 6],
          [1, 1 / 3, 5, 1, 1, 1 / 3],
          [1 / 3, 5, 5, 1, 1, 3],
          [1 / 4, 1, 6, 3, 1 / 3, 1]]


class AhpTests(unittest.TestCase):
    def test_saaty_school_example_weights(self):
        w, lam, ci, cr = ahp.ahp(SCHOOL)
        np.testing.assert_allclose(w, [.32, .14, .03, .13, .24, .14], atol=0.01)
        self.assertAlmostEqual(w.sum(), 1.0)
        self.assertGreater(cr, ahp.CR_LIMIT)          # this textbook matrix is itself inconsistent

    def test_consistent_matrix_has_zero_cr(self):
        v = np.array([4.0, 2.0, 1.0, 0.5])            # a_ij = v_i / v_j is perfectly consistent
        w, lam, ci, cr = ahp.ahp(np.outer(v, 1 / v))
        np.testing.assert_allclose(w, v / v.sum())
        self.assertAlmostEqual(lam, 4.0)
        self.assertAlmostEqual(cr, 0.0, places=9)

    def test_rejects_bad_matrices(self):
        for bad in ([[1, 2, 3], [1, 1, 1]],              # not square
                    [[1, 2], [0.4, 1]],                  # not reciprocal
                    [[1, -2], [-0.5, 1]]):               # not positive
            with self.assertRaises(ValueError):
                ahp.ahp(bad)

    def test_template_reads_and_matches_risk_weight_keys(self):
        labels, A = ahp.read_matrix(Path(__file__).resolve().parents[1] / "ahp_pairwise_template.csv")
        self.assertEqual(labels, list(cfg.RISK_WEIGHTS))
        self.assertEqual(A.shape, (11, 11))
        self.assertAlmostEqual(ahp.ahp(A)[3], 0.0, places=9)

    def test_fractions_in_csv(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "m.csv"
            f.write_text("# c\nh,a,b\na,1,3\nb,1/3,1\n")
            self.assertAlmostEqual(ahp.read_matrix(f)[1][1][0], 1 / 3)


if __name__ == "__main__":
    unittest.main()

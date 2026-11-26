import unittest
import numpy as np

from quant_portfolio.pipeline import cvar, drawdown, project_simplex


class CoreTests(unittest.TestCase):
    def test_simplex_projection(self):
        w = project_simplex(np.array([-1.0, 0.2, 2.0]))
        self.assertTrue(np.all(w >= 0))
        self.assertAlmostEqual(float(w.sum()), 1.0, places=10)

    def test_cvar_tail(self):
        losses = np.array([-1.0, 0.0, 1.0, 5.0])
        self.assertAlmostEqual(cvar(losses, 0.75), 5.0)

    def test_drawdown_is_nonpositive(self):
        dd = drawdown(np.array([1.0, 1.1, 0.9, 1.2]))
        self.assertTrue(np.all(dd <= 1e-12))
        self.assertAlmostEqual(float(dd[2]), 0.9 / 1.1 - 1.0)

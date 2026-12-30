"""Pure-python self-check for the Phewa Lake water module helpers (no bpy)."""
import importlib
import inspect
import math
import os
import sys
import unittest

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import lake, waves, weather  # noqa: E402


class TestGrid(unittest.TestCase):
    def test_far_offsets(self):
        offs = lake.far_offsets(1000.0)
        self.assertEqual(offs[0], lake.FAR_FIRST)
        self.assertEqual(offs[-1], 1000.0)
        diffs = np.diff([0.0] + offs)
        self.assertTrue(np.all(diffs > 0.0))
        ratios = diffs[1:-1] / diffs[:-2]
        self.assertTrue(np.allclose(ratios, lake.FAR_RATIO))
        self.assertLessEqual(diffs[-1], diffs[-2] * lake.FAR_RATIO + 1e-9)
        self.assertEqual(lake.far_offsets(0.0), [])

    def test_grid_covers_lake_without_gaps(self):
        xs, far_y, near_s = lake.grid_axes()
        self.assertEqual(len(xs), 275)
        self.assertEqual(len(far_y), 9)
        self.assertEqual(len(near_s), lake.NEAR_NY)
        self.assertAlmostEqual(xs[0], lake.LAKE[0])
        self.assertAlmostEqual(xs[-1], lake.LAKE[2])
        self.assertAlmostEqual(far_y[0], lake.LAKE[1])
        self.assertAlmostEqual(near_s[0], 0.0)
        self.assertAlmostEqual(near_s[-1], 1.0)
        self.assertTrue(np.all(np.diff(xs) > 0.0))
        self.assertTrue(np.all(np.diff(far_y) > 0.0))
        # near box density
        near_xs = xs[(xs >= lake.NEAR_BOX[0] - 1e-9) & (xs <= lake.NEAR_BOX[2] + 1e-9)]
        self.assertEqual(len(near_xs), lake.NEAR_NX)
        self.assertLessEqual(float(np.diff(near_xs).max()), 3.0)
        # first far step right after the near box
        self.assertAlmostEqual(xs[xs > lake.NEAR_BOX[2]].min() - lake.NEAR_BOX[2], lake.FAR_FIRST)
        self.assertAlmostEqual(lake.NEAR_BOX[1] - far_y[far_y < lake.NEAR_BOX[1]].max(), lake.FAR_FIRST)
        # 2-D coords follow the curved shore with no gaps / inversion
        X, Y = lake.grid_coords()
        self.assertEqual(X.shape, (len(far_y) + len(near_s) - 1, len(xs)))
        self.assertTrue(np.allclose(X[0], xs))
        self.assertTrue(np.allclose(Y[-1], lake.shore_y(xs) + lake.SHORE_OVERHANG))
        self.assertTrue(np.all(np.diff(Y, axis=0) > 0.0))
        self.assertLessEqual(float(np.diff(Y[len(far_y):], axis=0).max()), 2.1)

    def test_shaped_shore(self):
        self.assertEqual(float(lake.shore_y(0.0)), lake.SHORE_Y)
        self.assertEqual(float(lake.shore_y(lake.SHORE_TOWN_HALF)), lake.SHORE_Y)
        self.assertEqual(float(lake.shore_y(-lake.SHORE_TOWN_HALF)), lake.SHORE_Y)
        # both sides have a bay (water pushes north of SHORE_Y) and a rocky point (land juts south)
        xs = np.linspace(-lake.SHORE_BANK_END, lake.SHORE_BANK_END, 3001)
        sy = lake.shore_y(xs)
        self.assertGreater(float(sy.max()), 2.0)
        self.assertLess(float(sy.min()), -35.0)
        self.assertLess(float(lake.shore_y(-348.0)), -40.0)      # west rocky point
        self.assertLess(float(lake.shore_y(338.0)), -38.0)       # east rocky point
        self.assertGreater(float(lake.shore_y(-430.0)), 3.0)     # west bay
        self.assertGreater(float(lake.shore_y(424.0)), 5.0)      # east bay
        # smooth (no jumps) across each side
        for sgn in (-1.0, 1.0):
            seg = lake.shore_y(np.linspace(sgn * lake.SHORE_TOWN_HALF, sgn * lake.SHORE_BANK_END, 8001))
            self.assertLess(float(np.abs(np.diff(seg)).max()), 0.6)
        # scalar / vector consistency and shore_dist sign
        self.assertAlmostEqual(float(lake.shore_y(300.0)), float(lake.shore_y(np.array([300.0]))[0]))
        self.assertEqual(float(lake.shore_dist(-400.0, float(lake.shore_y(-400.0)))), 0.0)
        self.assertEqual(float(lake.shallow_t(0.0, 0.0)), 1.0)     # bay water shallows toward its bank
        self.assertEqual(float(lake.shallow_t(0.0, -400.0)), 0.0)


class TestWeightsAndDepth(unittest.TestCase):
    def test_lod_weight(self):
        xs = np.array([-340.0, 0.0, 340.0, -150.0])
        ys = np.array([-12.0, -80.0, -150.0, -150.0])
        self.assertTrue(np.allclose(lake.lod_weight(xs, ys), 1.0))
        self.assertEqual(float(lake.lod_weight(340.0 + lake.LOD_FALLOFF, -80.0)), 0.0)
        self.assertEqual(float(lake.lod_weight(0.0, -150.0 - lake.LOD_FALLOFF)), 0.0)
        self.assertEqual(float(lake.lod_weight(9000.0, -2800.0)), 0.0)
        mid = float(lake.lod_weight(340.0 + 0.5 * lake.LOD_FALLOFF, -80.0))
        self.assertTrue(0.0 < mid < 1.0)

    def test_shore_atten(self):
        self.assertAlmostEqual(float(lake.shore_atten(0.0)), lake.SHORE_ATTEN_MIN)
        self.assertAlmostEqual(float(lake.shore_atten(lake.SHORE_ATTEN_SPAN)), 1.0)
        self.assertAlmostEqual(float(lake.shore_atten(55.0)), 1.0)
        v = lake.shore_atten(np.linspace(0.0, 60.0, 50))
        self.assertTrue(np.all(np.diff(v) >= -1e-12))

    def test_island_and_depth(self):
        self.assertAlmostEqual(float(lake.island_de(*lake.TEMPLE)), -0.5 * (lake.ISLAND_RX + lake.ISLAND_RY))
        self.assertAlmostEqual(float(lake.island_de(lake.TEMPLE[0] + lake.ISLAND_RX, lake.TEMPLE[1])), 0.0, places=6)
        self.assertEqual(float(lake.shallow_t(0.0, lake.SHORE_Y)), 1.0)
        self.assertEqual(float(lake.shallow_t(0.0, -400.0)), 0.0)
        self.assertEqual(float(lake.shallow_t(lake.TEMPLE[0] + lake.ISLAND_RX, lake.TEMPLE[1])), 1.0)
        self.assertAlmostEqual(float(lake.depth_m(0.0, lake.SHORE_Y)), lake.BASE_DEPTH)
        self.assertAlmostEqual(float(lake.depth_m(0.0, -400.0)), lake.BASE_DEPTH + lake.DEEP_DROP)
        self.assertAlmostEqual(float(lake.depth_m(*lake.TEMPLE)), lake.BASE_DEPTH)
        d = lake.depth_m(0.0, np.linspace(lake.SHORE_Y, -400.0, 80))
        self.assertTrue(np.all(np.diff(d) >= -1e-12))
        # same depth profile on a curved bay bank as at the straight shore (relative to shore_y)
        xb = 426.0
        sb = float(lake.shore_y(xb))
        self.assertAlmostEqual(float(lake.depth_m(xb, sb)),
                               float(lake.depth_m(0.0, lake.SHORE_Y)), places=9)
        self.assertAlmostEqual(float(lake.depth_m(xb, sb - 20.0)),
                               float(lake.depth_m(0.0, lake.SHORE_Y - 20.0)), places=9)

    def test_absorption_alpha(self):
        self.assertAlmostEqual(float(lake.absorption_alpha(lake.BASE_DEPTH, 0.0)), lake.ALPHA_MIN)
        self.assertAlmostEqual(float(lake.absorption_alpha(0.0, 0.0)), lake.ALPHA_MIN)
        deep = float(lake.absorption_alpha(lake.BASE_DEPTH + lake.DEEP_DROP, 0.0))
        self.assertGreater(deep, 0.99)
        self.assertGreater(float(lake.absorption_alpha(lake.BASE_DEPTH, 1.0)), lake.ALPHA_MIN)
        d = np.linspace(lake.BASE_DEPTH, lake.BASE_DEPTH + lake.DEEP_DROP, 30)
        a = lake.absorption_alpha(d, 0.3)
        self.assertTrue(np.all(np.diff(a) >= -1e-12))
        self.assertTrue(np.all((a >= 0.0) & (a <= 1.0)))

    def test_foam_union(self):
        self.assertTrue(np.allclose(lake.foam_union(0.3, 0.5), 1.0 - 0.7 * 0.5))
        self.assertTrue(np.allclose(lake.foam_union(0.0, 0.0), 0.0))
        self.assertTrue(np.allclose(lake.foam_union(1.0, 0.2), 1.0))
        self.assertTrue(np.allclose(lake.foam_union(0.2, 0.4, 0.5),
                                    1.0 - 0.8 * 0.6 * 0.5))


class TestWaveParity(unittest.TestCase):
    def test_vector_matches_scalar_sample_and_foam(self):
        rng = np.random.default_rng(4)
        xs = rng.uniform(-120.0, 120.0, 48)
        ys = rng.uniform(-160.0, -12.0, 48)
        for storm in (0.0, 0.26, 0.6, 1.0):
            for t in (0.0, 1.7, 6.4, 13.25):
                wf = lake.wave_field(xs, ys, t, storm=storm)
                for i in range(len(xs)):
                    s = waves.sample(xs[i], ys[i], t, storm)
                    for key in ("x", "y", "z", "nx", "ny", "nz", "jacobian", "foam", "slope_x", "slope_y"):
                        self.assertAlmostEqual(float(wf[key][i]), s[key], places=9, msg=(key, storm, t, i))
                ff = lake.foam_field(xs, ys, t, storm=storm)
                for i in (0, 13, 47):
                    self.assertAlmostEqual(float(ff[i]), waves.foam_at(xs[i], ys[i], t, storm), places=9)

    def test_calm_foam_zero_and_storm_foam_present(self):
        xs, ys = np.meshgrid(np.linspace(-120, 120, 25), np.linspace(-140, -14, 20))
        calm_max = max(float(lake.foam_field(xs, ys, t, storm=0.26).max()) for t in (0.0, 2.0, 5.0))
        self.assertEqual(calm_max, 0.0)
        rough = max(float(lake.foam_field(xs, ys, t, storm=1.0).max()) for t in (0.0, 2.0, 5.0))
        self.assertGreater(rough, 0.2)

    def test_default_storm_source(self):
        a = lake.wave_field(np.array([10.0]), np.array([-50.0]), 4.0)["z"][0]
        b = waves.sample(10.0, -50.0, 4.0)["z"]
        self.assertAlmostEqual(float(a), b, places=9)
        self.assertAlmostEqual(float(a), lake.wave_field(np.array([10.0]), np.array([-50.0]), 4.0,
                                                         storm=weather.storm_at(4.0))["z"][0], places=12)


class TestModuleHygiene(unittest.TestCase):
    def test_import_has_no_bpy(self):
        self.assertNotIn("bpy", sys.modules)
        mod = importlib.reload(lake)
        self.assertNotIn("bpy", sys.modules)
        self.assertTrue(callable(mod.build))

    def test_build_signature(self):
        sig = inspect.signature(lake.build)
        self.assertEqual(list(sig.parameters), ["rng", "lk", "t"])
        self.assertEqual(sig.parameters["t"].default, 0.0)


if __name__ == "__main__":
    unittest.main()

"""Pure-python self-check for phewa.buoyancy + phewa.cloth (no bpy needed)."""
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import buoyancy, cloth  # noqa: E402


class TestBuoyancy(unittest.TestCase):
    def test_core_imports_without_bpy(self):
        self.assertNotIn("bpy", sys.modules)

    def test_ten_point_float_fit_on_sloped_plane(self):
        layout = buoyancy.probe_layout()
        self.assertEqual(len(layout), 10)
        self.assertEqual(len(set(round(ly, 6) for _, ly in layout)), 5)
        # h = dz + sx*lx + sy*ly in the local (starboard, forward) frame
        samples = [(lx, ly, 0.3 + 0.05 * lx - 0.08 * ly) for lx, ly in layout]
        dz, sx, sy = buoyancy.fit_float(samples)
        self.assertAlmostEqual(dz, 0.3, places=9)
        self.assertAlmostEqual(sx, 0.05, places=9)
        self.assertAlmostEqual(sy, -0.08, places=9)

    def test_ten_point_fit_recovers_rotated_world_plane(self):
        # world plane h = 0.25 + 0.07*X - 0.09*Y; float at (x, y) with yaw
        x0, y0, yaw = -70.0, -27.0, 0.7
        c, s = math.cos(yaw), math.sin(yaw)

        def h(wx, wy, t, storm):
            return 0.25 + 0.07 * wx - 0.09 * wy

        samples = []
        for lx, ly in buoyancy.probe_layout():
            wx, wy = buoyancy.to_world(x0, y0, yaw, lx, ly)
            samples.append((lx, ly, h(wx, wy, 0.0, 0.0)))
        dz, sx, sy = buoyancy.fit_float(samples)
        self.assertAlmostEqual(dz, 0.25 + 0.07 * x0 - 0.09 * y0, places=9)
        self.assertAlmostEqual(sx, 0.07 * c - 0.09 * s, places=9)
        self.assertAlmostEqual(sy, -0.07 * s - 0.09 * c, places=9)

    def test_collinear_diya_layout_gets_one_dimensional_slope(self):
        samples = [(x, 0.0, 0.4 - 0.12 * x) for x in (-0.18, 0.0, 0.18)]
        dz, sx, sy = buoyancy.fit_float(samples)
        self.assertAlmostEqual(dz, 0.4, places=9)
        self.assertAlmostEqual(sx, -0.12, places=9)
        self.assertEqual(sy, 0.0)

    def test_calm_storm_amplitude_and_clamps(self):
        self.assertAlmostEqual(buoyancy.max_tilt(0.0), math.radians(12.0), places=9)
        self.assertAlmostEqual(buoyancy.max_tilt(1.0), math.radians(22.0), places=9)
        self.assertAlmostEqual(buoyancy.max_tilt(5.0), math.radians(22.0), places=9)
        self.assertAlmostEqual(buoyancy.max_tilt(-1.0), math.radians(12.0), places=9)
        p, r = buoyancy.tilt_from_slopes(100.0, 100.0, 0.0)
        self.assertAlmostEqual(p, math.radians(12.0), places=9)
        self.assertAlmostEqual(r, -math.radians(12.0), places=9)
        p, r = buoyancy.tilt_from_slopes(100.0, 100.0, 1.0)
        self.assertAlmostEqual(p, math.radians(22.0), places=9)
        self.assertAlmostEqual(r, -math.radians(22.0), places=9)

        def scan(storm):
            zs, ps, rs = [], [], []
            for k in range(120):
                t = k * 0.25
                dz, p, r = buoyancy.boat_pose(-70.0, -27.0, 0.2, t, storm)
                zs.append(dz)
                ps.append(abs(math.degrees(p)))
                rs.append(abs(math.degrees(r)))
            return zs, ps, rs

        zc, pc, rc = scan(0.0)
        zs, ps, rs = scan(1.0)
        self.assertLessEqual(max(pc), 12.0 + 1e-6)
        self.assertLessEqual(max(rc), 12.0 + 1e-6)
        self.assertLessEqual(max(ps), 22.0 + 1e-6)
        self.assertLessEqual(max(rs), 22.0 + 1e-6)
        # storm visibly larger in heave and tilt
        self.assertGreater(max(ps), 2.0 * max(pc))
        self.assertGreater(max(rs), 2.0 * max(rc))
        self.assertGreater(max(zs) - min(zs), 1.5 * (max(zc) - min(zc)))
        for vals in (zc, pc, rc, zs, ps, rs):
            for v in vals:
                self.assertTrue(math.isfinite(v))

    def test_diya_pose_bounded_and_finite(self):
        for storm, lim in ((0.0, 10.0), (1.0, 18.0)):
            ps, rs, zs = [], [], []
            for k in range(120):
                dz, p, r = buoyancy.diya_pose(-8.0, -44.0, 0.3, k * 0.25, storm)
                zs.append(dz)
                ps.append(abs(math.degrees(p)))
                rs.append(abs(math.degrees(r)))
            self.assertLessEqual(max(ps), lim + 1e-6)
            self.assertLessEqual(max(rs), lim + 1e-6)
            self.assertGreater(max(ps) + max(rs), 0.5)
            for vals in (zs, ps, rs):
                for v in vals:
                    self.assertTrue(math.isfinite(v))


class TestCloth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = cloth.simulate_flag()
        cls.const_wind = lambda t, period=cloth.PERIOD, phase=0.0, base=1.0, gust=0.8: 1.0
        cls.rc = cloth.simulate_flag(wind_fn=cls.const_wind)

    def _free(self, r):
        return [k for k in range(len(r["rest"])) if k >= r["cols"]]

    def _pinned(self, r):
        return list(range(r["cols"]))

    def test_core_imports_without_bpy(self):
        self.assertNotIn("bpy", sys.modules)

    def test_constant_wind_bellies_to_one_side(self):
        free = self._free(self.rc)
        for ki, snap in enumerate(self.rc["keys"]):
            ys = [snap[k][1] for k in free]
            self.assertGreater(min(ys), 0.0, "key %d had vertices behind the rest plane" % ki)
            self.assertGreater(sum(ys) / len(ys), 0.02, "key %d barely bellies" % ki)
        self.assertGreater(self.rc["max_side"], 0.10)

    def test_gust_increases_displacement(self):
        self.assertGreater(self.r["max_offset"], self.rc["max_offset"] * 1.10)
        self.assertGreater(self.r["max_side"], self.rc["max_side"] * 1.10)
        ws = [cloth.wind_at(k * 0.05) for k in range(int(cloth.PERIOD / 0.05))]
        self.assertGreater(max(ws), min(ws) * 2.0)
        self.assertAlmostEqual(cloth.wind_at(1.3), cloth.wind_at(1.3 + cloth.PERIOD), places=9)

    def test_loop_seam_continuity(self):
        self.assertLess(self.r["seam_error"], 1e-3)
        self.assertLess(self.rc["seam_error"], 1e-3)
        for t in (0.0, 0.37, 1.999, 2.001, 3.9):
            wa = cloth.shape_weights(t)
            wb = cloth.shape_weights(t + cloth.PERIOD)
            self.assertEqual(len(wa), cloth.N_KEYS)
            self.assertAlmostEqual(sum(wa), 1.0, places=9)
            for a, b in zip(wa, wb):
                self.assertAlmostEqual(a, b, places=12)
            self.assertGreaterEqual(min(wa), 0.0)
        # weights are continuous across a key boundary
        eps = 1e-4
        for k in range(1, cloth.N_KEYS):
            tk = k * cloth.PERIOD / cloth.N_KEYS
            wa = cloth.shape_weights(tk - eps)
            wb = cloth.shape_weights(tk + eps)
            self.assertLess(max(abs(a - b) for a, b in zip(wa, wb)), 1e-3)
        # and across the loop seam (period wrap)
        wa = cloth.shape_weights(eps)
        wb = cloth.shape_weights(cloth.PERIOD - eps)
        self.assertLess(max(abs(a - b) for a, b in zip(wa, wb)), 1e-3)

    def test_pinned_edge_stays_put(self):
        self.assertEqual(self.r["pinned_error"], 0.0)
        self.assertEqual(self.rc["pinned_error"], 0.0)
        for r in (self.r, self.rc):
            for snap in r["keys"]:
                for k in self._pinned(r):
                    self.assertEqual(snap[k], (0.0, 0.0, 0.0))

    def test_fixed_timestep_determinism(self):
        again = cloth.simulate_flag()
        self.assertEqual(again["keys"], self.r["keys"])
        self.assertEqual(again["seam_error"], self.r["seam_error"])
        self.assertEqual(len(self.r["keys"]), cloth.N_KEYS)

    def test_no_nan_and_realistic_max_deflection(self):
        for r in (self.r, self.rc):
            for p in r["rest"]:
                for v in p:
                    self.assertTrue(math.isfinite(v))
            for snap in r["keys"]:
                for pt in snap:
                    for v in pt:
                        self.assertTrue(math.isfinite(v))
            self.assertLessEqual(r["pinned_error"], 0.0)
        # flag is 0.20 x 0.26 m: gusty deflection should be clearly visible but under ~0.45 m
        self.assertGreater(self.r["max_offset"], 0.10)
        self.assertLess(self.r["max_offset"], 0.45)
        self.assertGreater(self.r["mean_side"], 0.05)
        self.assertLess(self.r["mean_side"], 0.30)
        # the baked keys must actually differ from each other (visible gust cycle)
        free = self._free(self.r)
        k0, k_peak = self.r["keys"][0], self.r["keys"][3]
        diff = max(math.dist(k0[k], k_peak[k]) for k in free)
        self.assertGreater(diff, 0.05)
        self.assertEqual(len(self.r["rest"]), cloth.SIM_COLS * cloth.SIM_ROWS)
        self.assertLessEqual(len(self.r["rest"]), 30)


if __name__ == "__main__":
    unittest.main()

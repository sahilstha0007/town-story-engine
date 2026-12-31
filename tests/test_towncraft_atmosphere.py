"""Pure-python tests for phewa.town_atmosphere helpers (no bpy at import)."""
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import town_atmosphere as atm  # noqa: E402


class TestHazeFactor(unittest.TestCase):
    def test_zero_at_or_before_start(self):
        for d in (-100.0, 0.0, 44.9, 45.0):
            self.assertEqual(atm.haze_factor(d), 0.0)

    def test_matches_sets_formula(self):
        for d in (45.0, 60.0, 100.0, 250.0, 1000.0):
            want = 0.40 * (1.0 - math.exp(-max(0.0, d - 45.0) / 150.0))
            self.assertAlmostEqual(atm.haze_factor(d), want, places=12)
        for kw in (dict(start=60.0, scale=160.0, max=0.72),
                   dict(start=30.0, scale=50.0, max=0.85),
                   dict(start=70.0, scale=190.0, max=0.32)):
            d = kw["start"] + kw["scale"]
            want = kw["max"] * (1.0 - math.exp(-1.0))
            self.assertAlmostEqual(atm.haze_factor(d, **kw), want, places=12)

    def test_monotonic_and_bounded(self):
        prev = 0.0
        for d in range(-50, 3000, 25):
            f = atm.haze_factor(d)
            self.assertGreaterEqual(f, prev)
            self.assertGreaterEqual(f, 0.0)
            self.assertLessEqual(f, 0.40)
            prev = f
        self.assertAlmostEqual(atm.haze_factor(1e9), 0.40, places=6)


class TestMistAlpha(unittest.TestCase):
    def test_zero_below_and_at_zero_top(self):
        self.assertEqual(atm.mist_alpha(-5.0), 0.0)
        self.assertEqual(atm.mist_alpha(-0.001, 0.2), 0.0)
        self.assertAlmostEqual(atm.mist_alpha(0.0, 0.12), 0.12, places=12)

    def test_monotonic_nonincreasing_and_bounded(self):
        for la in (0.05, 0.12, 0.16, 0.3):
            prev = atm.mist_alpha(0.0, la)
            for k in range(1, 400):
                h = k * 0.05
                a = atm.mist_alpha(h, la)
                self.assertLessEqual(a, prev + 1e-15)
                self.assertLessEqual(a, la)
                self.assertGreaterEqual(a, 0.0)
                prev = a
        self.assertGreater(atm.mist_alpha(0.5, 0.12), atm.mist_alpha(5.0, 0.12))


class TestLayerLayout(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(atm.layer_layout(), atm.layer_layout())
        self.assertEqual(atm.layer_layout({"haze": {"color": "#112233"}}),
                         atm.layer_layout({"haze": {"color": "#112233"}}))

    def test_shape_counts_kinds(self):
        L = atm.layer_layout()
        self.assertTrue(4 <= len(L) <= 6)
        kinds = {d["kind"] for d in L}
        self.assertEqual(kinds, {"far_lake", "shore", "valley", "town_back"})
        names = [d["name"] for d in L]
        self.assertEqual(len(names), len(set(names)))
        for d in L:
            for k in ("name", "kind", "center", "size", "height", "alpha", "yaw", "color"):
                self.assertIn(k, d)
            self.assertTrue(d["name"].startswith("town_atm_"))
            self.assertTrue(len(d["center"]) == 3)
            self.assertTrue(len(d["size"]) == 2)
            self.assertGreater(d["size"][0], 0.0)
            self.assertGreater(d["size"][1], 0.0)
            self.assertGreater(d["height"], 0.0)
            self.assertTrue(0.05 <= d["alpha"] <= 0.16)

    def test_bounds_and_placement(self):
        L = atm.layer_layout()
        for d in L:
            x, y, z = d["center"]
            sx, sy = d["size"]
            self.assertGreaterEqual(x - sx * 0.5, -800.0)
            self.assertLessEqual(x + sx * 0.5, 800.0)
            self.assertGreaterEqual(y - sy * 0.5, -900.0)
            self.assertLessEqual(y + sy * 0.5, 300.0)
            if d["kind"] == "far_lake":
                self.assertLessEqual(y + sy * 0.5, -180.0)
            if d["kind"] == "shore":
                self.assertTrue(x + sx * 0.5 < -30.0 or x - sx * 0.5 > 30.0)
                self.assertTrue(-25.0 <= y <= -10.0)
            if d["kind"] == "town_back":
                self.assertTrue(150.0 <= y <= 230.0)
                self.assertTrue(2.0 <= z <= 8.0)

    def test_color_default_and_override(self):
        self.assertEqual({d["color"] for d in atm.layer_layout()}, {"#dba98c"})
        self.assertEqual({d["color"] for d in atm.layer_layout(None)}, {"#dba98c"})
        self.assertEqual({d["color"] for d in atm.layer_layout({})}, {"#dba98c"})
        self.assertEqual({d["color"] for d in atm.layer_layout({"haze": None})}, {"#dba98c"})
        self.assertEqual({d["color"] for d in atm.layer_layout({"haze": {"color": "#cfe6f4"}})},
                         {"#cfe6f4"})

    def test_apply_stub(self):
        self.assertEqual(atm.apply({"haze": {"color": "#abcdef"}}), {"haze": {"color": "#abcdef"}})
        self.assertEqual(atm.apply(), {"haze": None})


if __name__ == "__main__":
    unittest.main()

"""Pure-python tests for phewa.particles and phewa.pbr helpers (no bpy at import)."""
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import particles, pbr  # noqa: E402


class TestParticlesHelpers(unittest.TestCase):
    def test_hash_deterministic_bounds(self):
        for i in range(0, 500, 7):
            for salt in (0, 1, 3, 42):
                a = particles.hash01(i, salt)
                self.assertEqual(a, particles.hash01(i, salt))
                self.assertTrue(0.0 <= a < 1.0)

    def test_storm_gate_and_zero_rain(self):
        self.assertEqual(particles.rain_count(0.0), 0)
        self.assertEqual(particles.rain_count(0.3), 0)
        self.assertEqual(particles.rain_count(0.55), 0)
        self.assertEqual(particles.storm_gate(0.0), 0.0)
        self.assertEqual(particles.storm_gate(0.55), 0.0)
        self.assertGreater(particles.rain_count(0.6), 0)
        self.assertGreater(particles.rain_count(0.9), particles.rain_count(0.7))
        self.assertTrue(particles.RAIN_MIN <= particles.rain_count(0.6) <= particles.RAIN_MAX)
        self.assertEqual(particles.rain_count(1.0), particles.RAIN_MAX)
        self.assertEqual(particles.rain_count(5.0), particles.RAIN_MAX)
        self.assertEqual(particles.rain_count(-2.0), 0)

    def test_storm_gate_monotonic(self):
        prev = 0.0
        for k in range(0, 21):
            g = particles.storm_gate(k / 20.0)
            self.assertGreaterEqual(g, prev)
            self.assertTrue(0.0 <= g <= 1.0)
            prev = g

    def test_wrap_coords(self):
        for v in (-1000.0, -3.3, 0.0, 5.5, 999.9):
            w = particles.wrap(v, -95.0, 35.0)
            self.assertTrue(-95.0 <= w < 35.0)
            self.assertAlmostEqual(w, -95.0 + ((v + 95.0) % 130.0))
        self.assertAlmostEqual(particles.wrap(35.0, -95.0, 35.0), -95.0)
        self.assertAlmostEqual(particles.wrap(20.0, 20.0, 10.0), 20.0)

    def test_rain_velocity_slant_and_speed(self):
        v0 = particles.rain_velocity(0.0)
        v1 = particles.rain_velocity(1.0)
        self.assertLess(v1[2], 0.0)
        self.assertGreater(abs(v1[0]), abs(v0[0]))
        self.assertGreater(abs(v1[1]), abs(v0[1]))
        sp0 = math.sqrt(sum(c * c for c in v0))
        sp1 = math.sqrt(sum(c * c for c in v1))
        self.assertGreater(sp0, 10.0)
        self.assertLess(sp1, 40.0)
        d, sp = particles.streak_direction(0.8)
        self.assertAlmostEqual(math.sqrt(sum(c * c for c in d)), 1.0)
        self.assertAlmostEqual(sp, math.sqrt(sum(c * c for c in particles.rain_velocity(0.8))))

    def test_streak_spec_finite_near_brighter_longer(self):
        near, far = [], []
        for i in range(800):
            sp = particles.streak_spec(i, 1.0)
            for k, v in sp.items():
                self.assertTrue(math.isfinite(v), (i, k, v))
            self.assertTrue(particles.RAIN_BOX_X[0] <= sp["x"] <= particles.RAIN_BOX_X[1])
            self.assertTrue(particles.RAIN_BOX_Y[0] <= sp["y"] <= particles.RAIN_BOX_Y[1])
            self.assertTrue(0.0 <= sp["z"] <= particles.RAIN_BOX_Z)
            self.assertEqual(sp["length"], particles.streak_spec(i, 1.0)["length"])
            (near if sp["y"] > 0.0 else far).append(sp)
        self.assertTrue(near and far)
        self.assertGreater(max(s["length"] for s in near), max(s["length"] for s in far))
        self.assertGreater(max(s["alpha"] for s in near), max(s["alpha"] for s in far))

    def test_mist_density_and_drift(self):
        self.assertLess(particles.mist_density(0.0), 0.15)
        self.assertGreater(particles.mist_density(1.0), particles.mist_density(0.3))
        self.assertLess(particles.mist_density(1.0), 0.6)
        prev = -1.0
        for k in range(11):
            d = particles.mist_density(k / 10.0)
            self.assertGreaterEqual(d, prev)
            prev = d
        for t in (0.0, 2.5, 60.0):
            self.assertTrue(math.isfinite(particles.mist_drift(0.8, t, 1.2)))
        self.assertEqual(particles.mist_density(-1.0), particles.mist_density(0.0))

    def test_fireflies_deterministic_range_and_night_visibility(self):
        alphas_dusk, alphas_night = [], []
        for i in range(60):
            a = particles.firefly_state(i, 12.0, night=False)
            b = particles.firefly_state(i, 12.0, night=False)
            self.assertEqual(a, b)
            for k in ("x", "y", "z", "alpha", "flicker"):
                self.assertTrue(math.isfinite(a[k]), (i, k))
            x0, y0, z0 = particles.firefly_base(i)
            self.assertTrue(-150.0 <= x0 <= 150.0)
            self.assertTrue(-16.0 <= y0 <= -6.0)
            self.assertGreater(a["z"], 0.0)
            self.assertLess(abs(a["x"] - x0), 3.5)
            self.assertTrue(0.0 <= a["alpha"] <= 1.0)
            alphas_dusk.append(a["alpha"])
            alphas_night.append(particles.firefly_state(i, 12.0, night=True)["alpha"])
        self.assertGreater(sum(alphas_night), sum(alphas_dusk) * 1.4)
        self.assertLess(max(alphas_dusk), 0.6)

    def test_fireflies_avoid_bazaar_lane(self):
        # bazaar lane camera path sits around y 61..69; fireflies stay at the lakefront
        for i in range(0, particles.FIREFLY_COUNT, 5):
            _x, y, _z = particles.firefly_base(i)
            self.assertLess(y, 0.0)

    def test_spray_and_ghat_alpha(self):
        self.assertEqual(particles.spray_alpha(0.0, 0.0, wisp=False), 0.0)
        self.assertGreater(particles.spray_alpha(0.8, 1.0), particles.spray_alpha(0.8, 0.1))
        self.assertGreater(particles.spray_alpha(0.5, 0.2, wisp=True), particles.spray_alpha(0.5, 0.2, wisp=False))
        for t in (0.0, 1.3, 9.9):
            for s in (0.0, 0.3, 1.0):
                a = particles.ghat_wisp_alpha(t, s, 0.4)
                self.assertTrue(0.0 <= a <= 0.5)
        self.assertTrue(0.0 <= particles.spray_alpha(2.0, 2.0) <= 0.82)


class TestPbrHelpers(unittest.TestCase):
    def test_wetness_monotonic_clamped(self):
        vals = [pbr.wetness(k / 10.0) for k in range(-2, 13)]
        self.assertEqual(vals, sorted(vals))
        for v in vals:
            self.assertTrue(0.0 <= v <= 0.85)
        self.assertEqual(pbr.wetness(0.0), pbr.wetness(-1.0))
        self.assertEqual(pbr.wetness(1.0), pbr.wetness(4.0))
        self.assertGreater(pbr.wetness(0.3), pbr.wetness(0.0))
        self.assertGreater(pbr.wetness(1.0), pbr.wetness(0.3))

    def test_skip_list(self):
        self.assertTrue(pbr.is_skipped("town_lake"))
        self.assertTrue(pbr.is_skipped("PHEWA_rain"))
        self.assertTrue(pbr.is_skipped("phewa_mist"))
        self.assertTrue(pbr.is_skipped(""))
        self.assertFalse(pbr.is_skipped("town_stone"))
        self.assertFalse(pbr.is_skipped("prop_9c7a38"))

    def test_material_role_names(self):
        self.assertEqual(pbr.material_role("window_warm"), "light")
        self.assertEqual(pbr.material_role("town_winlit_1"), "light")
        self.assertEqual(pbr.material_role("bulb_warm"), "light")
        self.assertEqual(pbr.material_role("lampglow"), "light")
        self.assertEqual(pbr.material_role("town_stone_wall"), "stone")
        self.assertEqual(pbr.material_role("town_wetsand"), "shore")
        self.assertEqual(pbr.material_role("willow_leaf"), "foliage")
        self.assertEqual(pbr.material_role("pine"), "foliage")
        self.assertEqual(pbr.material_role("reed_moss"), "foliage")
        self.assertIsNone(pbr.material_role("unknown_material"))
        self.assertIsNone(pbr.material_role("town_lake"))
        self.assertIsNone(pbr.material_role("phewa_rain"))

    def test_prop_role_and_boat_colour_roles(self):
        self.assertEqual(pbr.prop_role_role("metal"), "brass")
        self.assertEqual(pbr.prop_role_role("rope"), "rope")
        self.assertEqual(pbr.prop_role_role("dark"), "oak")
        self.assertEqual(pbr.prop_role_role("trim"), "oak")
        self.assertEqual(pbr.prop_role_role("hull"), "paint")
        self.assertEqual(pbr.prop_role_role("stripe"), "paint")
        self.assertIsNone(pbr.prop_role_role("cloth"))
        self.assertEqual(pbr.boat_color_role("#9c7a38"), "brass")
        self.assertEqual(pbr.boat_color_role("#c4ad86"), "rope")
        self.assertEqual(pbr.boat_color_role("#472f1d"), "oak")
        self.assertEqual(pbr.boat_color_role("#2f6f8f"), "paint")
        self.assertEqual(pbr.material_role("prop_2f6f8f", "hull"), "paint")
        self.assertEqual(pbr.material_role("prop_744e30", "wood"), "oak")
        # dark hue with moderate sat classifies as brass; dark desaturated as iron
        self.assertEqual(pbr.boat_color_role("#2e3033"), "iron")
        self.assertIsNone(pbr.boat_color_role("nope"))

    def test_hex_linear(self):
        c = pbr._hex_linear("#ffffff")
        self.assertAlmostEqual(c[0], 1.0, places=5)
        self.assertAlmostEqual(c[1], 1.0, places=5)
        self.assertAlmostEqual(c[2], 1.0, places=5)
        d = pbr._hex_linear("#000000")
        self.assertEqual(d[:3], (0.0, 0.0, 0.0))
        self.assertAlmostEqual(pbr._rgb_hex((1.0, 1.0, 1.0)), "#ffffff")


if __name__ == "__main__":
    unittest.main()

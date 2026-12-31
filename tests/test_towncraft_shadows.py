"""Pure-python self-check for phewa.town_shadows (no bpy needed)."""
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import town_shadows  # noqa: E402


class TestSoftenSunAngle(unittest.TestCase):
    def test_imports_without_bpy(self):
        self.assertNotIn("bpy", sys.modules)

    def test_clamps_into_degree_band(self):
        lo = math.radians(3.0)
        hi = math.radians(6.0)
        self.assertAlmostEqual(town_shadows.soften_sun_angle(0.0), lo, places=12)
        self.assertAlmostEqual(town_shadows.soften_sun_angle(math.radians(1.5)), lo, places=12)
        self.assertAlmostEqual(town_shadows.soften_sun_angle(math.radians(4.0)), math.radians(4.0), places=12)
        self.assertAlmostEqual(town_shadows.soften_sun_angle(math.radians(9.0)), hi, places=12)

    def test_custom_bounds_and_monotonic(self):
        vals = [town_shadows.soften_sun_angle(math.radians(d), 2.0, 5.0) for d in (-1, 0, 2, 3.5, 5, 8)]
        self.assertAlmostEqual(vals[0], math.radians(2.0), places=12)
        self.assertAlmostEqual(vals[-1], math.radians(5.0), places=12)
        self.assertTrue(all(b >= a for a, b in zip(vals, vals[1:])))

    def test_idempotent_and_float(self):
        a = town_shadows.soften_sun_angle(math.radians(8.0))
        self.assertIsInstance(a, float)
        self.assertEqual(town_shadows.soften_sun_angle(a), a)


class TestSoftenPointSize(unittest.TestCase):
    def test_zero_negative_to_lo(self):
        self.assertEqual(town_shadows.soften_point_size(0.0), 0.45)
        self.assertEqual(town_shadows.soften_point_size(-2.0), 0.45)

    def test_gain_and_clamps(self):
        self.assertAlmostEqual(town_shadows.soften_point_size(0.5), 0.59, places=12)
        self.assertEqual(town_shadows.soften_point_size(0.1), 0.45)
        self.assertEqual(town_shadows.soften_point_size(5.0), 0.95)

    def test_monotonic(self):
        vals = [town_shadows.soften_point_size(s) for s in (0.0, 0.2, 0.4, 0.6, 0.8, 1.2)]
        self.assertTrue(all(b >= a for a, b in zip(vals, vals[1:])))


class TestShadowSettings(unittest.TestCase):
    def test_keys_rt_vs_non_rt(self):
        rt = town_shadows.shadow_settings(rt=True)
        off = town_shadows.shadow_settings(rt=False)
        self.assertEqual(set(rt), set(off))
        self.assertTrue(rt["use_shadows"])
        self.assertTrue(off["use_shadows"])
        self.assertFalse(rt["use_volumetric_shadows"])
        self.assertFalse(off["use_volumetric_shadows"])
        self.assertEqual(rt["shadow_ray_count"], 2)
        self.assertEqual(off["shadow_ray_count"], 1)
        self.assertEqual(rt["shadow_step_count"], 6)
        self.assertEqual(off["shadow_step_count"], 4)
        self.assertEqual(rt["shadow_resolution_scale"], 1.0)
        self.assertEqual(off["shadow_resolution_scale"], 0.75)
        self.assertEqual(rt["light_threshold"], 0.01)

    def test_returns_fresh_dict(self):
        a = town_shadows.shadow_settings()
        a["use_shadows"] = False
        self.assertTrue(town_shadows.shadow_settings()["use_shadows"])

    def test_apply_requires_bpy(self):
        if town_shadows.bpy is None:
            with self.assertRaises(RuntimeError):
                town_shadows.apply()

    def test_apply_eevee_only_supported_keys(self):
        class EE:
            use_shadows = False
            shadow_resolution_scale = 0.5

        class Scene:
            eevee = EE()

        sc = Scene()
        applied = town_shadows.apply_eevee(sc, rt=False)
        self.assertEqual(applied, {"use_shadows": True, "shadow_resolution_scale": 0.75})
        self.assertTrue(sc.eevee.use_shadows)
        self.assertEqual(sc.eevee.shadow_resolution_scale, 0.75)
        self.assertFalse(hasattr(sc.eevee, "use_raytracing"))
        self.assertEqual(town_shadows.apply_eevee(None), {})


if __name__ == "__main__":
    unittest.main()

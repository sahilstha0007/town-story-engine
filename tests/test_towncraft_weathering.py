"""Pure-python tests for phewa.town_weathering (no bpy at import)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import town_weathering as tw  # noqa: E402


class TestWeatherStrength(unittest.TestCase):
    def test_wall_classes(self):
        for name in ("town_nbrick", "town_nwhite", "town_nochre", "town_nstone", "town_wood",
                     "town_darkwood", "town_tin", "town_nslate", "town_ntile", "town_roof_tile"):
            s = tw.weather_strength(name)
            self.assertIsNotNone(s, name)
            self.assertTrue(0.5 <= s <= 1.0, (name, s))
        # by-class ordering + known stone target
        self.assertGreater(tw.weather_strength("town_nbrick"), tw.weather_strength("town_tin"))
        self.assertGreaterEqual(tw.weather_strength("town_nstone"), 0.5)

    def test_ground_lower(self):
        for name in ("town_road", "town_pave", "town_ground", "town_kerb", "town_lane"):
            s = tw.weather_strength(name)
            self.assertIsNotNone(s, name)
            self.assertTrue(0.2 <= s <= 0.45, (name, s))
        self.assertLess(tw.weather_strength("town_road"), tw.weather_strength("town_nbrick"))

    def test_skipped(self):
        for name in (None, "", "phewa_mist", "phewa_anything", "town_lake", "town_shore_foam",
                     "town_glint_0", "town_leaf", "pkp_pine_a", "town_grass", "pkp_moss",
                     "town_reeds", "pkp_lotus_lav", "pkp_willow_a", "town_water", "town_foam",
                     "town_nwin", "town_nwinlit", "town_winnight", "town_lamp", "town_glow_x",
                     "town_steam", "town_population", "town_signboard", "town_post_0",
                     "town_poster_1", "pkp_glass", "town_sand", "town_wetsand", "town_trunk"):
            self.assertIsNone(tw.weather_strength(name), name)

    def test_range_all(self):
        for name in ("town_nbrick", "town_nplaster", "town_nstone", "town_nwood", "town_ntin",
                     "town_nslate", "town_road", "town_pave"):
            s = tw.weather_strength(name)
            self.assertTrue(0.0 <= s <= 1.0)

    def test_apply_and_build_callable(self):
        self.assertTrue(callable(tw.apply))
        self.assertTrue(callable(tw.build_decals))
        if tw.bpy is None:
            with self.assertRaises(RuntimeError):
                tw.apply()
            with self.assertRaises(RuntimeError):
                tw.build_decals()


class TestDecalLayout(unittest.TestCase):
    def _surface_of(self, d):
        """List of pavement regions containing the decal centre (lane strips included)."""
        hits = []
        x, y, z = d["x"], d["y"], d["z"]
        for key in ("promenade", "road", "footpath", "bazaar"):
            x0, y0, x1, y1 = tw.SURFACES[key]["rect"]
            if x0 <= x <= x1 and y0 <= y <= y1 and abs(z - tw.SURFACES[key]["z"]) < 1e-6:
                hits.append(key)
        ln = tw.SURFACES["lanes"]
        if ln["y0"] <= y <= ln["y1"] and abs(z - ln["z"]) < 1e-6:
            if any(abs(x - cx) <= ln["half_width"] + 1e-6 for cx in ln["centers"]):
                hits.append("lanes")
        return hits

    def test_count_and_determinism(self):
        a = tw.decal_layout(0)
        b = tw.decal_layout(0)
        self.assertEqual(a, b)
        self.assertTrue(10 <= len(a) <= 14)
        c = tw.decal_layout(3)
        self.assertTrue(10 <= len(c) <= 14)
        self.assertNotEqual(a, c)
        self.assertEqual(len(a), len(tw.decal_layout()))

    def test_fields_ranges_and_surfaces(self):
        layout = tw.decal_layout(0)
        keys = {"x", "y", "z", "rx", "ry", "yaw", "kind", "alpha"}
        seen_kinds = set()
        for d in layout:
            self.assertEqual(set(d.keys()), keys)
            self.assertIn(d["kind"], tw.DECAL_KINDS)
            seen_kinds.add(d["kind"])
            self.assertTrue(0.35 <= d["rx"] <= 1.1, d)
            self.assertTrue(0.35 <= d["ry"] <= 1.1, d)
            self.assertTrue(0.0 < d["alpha"] <= 1.0, d)
            self.assertTrue(-180.0 <= d["x"] <= 180.0, d)
            self.assertGreater(d["y"], tw.SHORE_Y + 0.4, d)
            self.assertTrue(-180.0 <= d["y"] <= 140.0, d)
            hits = self._surface_of(d)
            self.assertTrue(hits, d)
            # never over the ghat/apron water zone (promenade/road are outside |x| <= 24)
            self.assertFalse(d["y"] < -5.5 and abs(d["x"]) < 24.0, d)
        self.assertEqual(seen_kinds, set(tw.DECAL_KINDS))

    def test_every_surface_used_and_fully_inside(self):
        layout = tw.decal_layout(0)
        used = set()
        for d in layout:
            hits = self._surface_of(d)
            used.update(hits)
            if "lanes" in hits and "bazaar" not in hits:
                ln = tw.SURFACES["lanes"]
                self.assertTrue(any(abs(d["x"] - cx) + d["rx"] <= ln["half_width"] + 1e-6
                                    for cx in ln["centers"]), d)
                self.assertLess(abs(d["x"] - min(ln["centers"], key=lambda c: abs(d["x"] - c))), 3.3)
        self.assertTrue({"promenade", "road", "footpath", "bazaar", "lanes"} <= used, used)

    def test_quad_z_slots(self):
        self.assertEqual(tw.DECAL_LIFT, 0.014)
        self.assertAlmostEqual(tw.SURFACES["promenade"]["quad_z"], 0.054)
        self.assertAlmostEqual(tw.SURFACES["road"]["quad_z"], 0.059)
        self.assertAlmostEqual(tw.SURFACES["footpath"]["quad_z"], 0.056)
        self.assertAlmostEqual(tw.SURFACES["bazaar"]["quad_z"], 0.057)
        self.assertAlmostEqual(tw.SURFACES["lanes"]["quad_z"], 0.052)

    def test_seeds_all_valid(self):
        for seed in range(12):
            for d in tw.decal_layout(seed):
                self.assertTrue(10 <= len(tw.decal_layout(seed)) <= 14)
                self.assertTrue(self._surface_of(d), (seed, d))
                self.assertGreater(d["y"], tw.SHORE_Y + 0.4)


if __name__ == "__main__":
    unittest.main()

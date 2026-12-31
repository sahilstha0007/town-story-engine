"""Pure-python tests for phewa.town_bevel.should_bevel (no bpy at import)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import town_bevel  # noqa: E402


class TestShouldBevel(unittest.TestCase):
    def test_templates(self):
        for name in ("town_newari_tall", "town_newari_wide", "town_ghar_hill", "town_ghar_slate",
                     "town_shop_lakeside", "town_shop_small", "town_hill_a", "town_hill_b"):
            self.assertTrue(town_bevel.should_bevel(name, 400), name)

    def test_prefab_prefixes(self):
        for name in ("town_stall", "town_stall.001", "town_waterfront", "town_waterfront.002",
                     "town_street_life", "town_street_life.001", "town_aarati_pavilion",
                     "town_mod_ghat", "town_props_bench", "town_props_stall.003"):
            self.assertTrue(town_bevel.should_bevel(name, 800), name)

    def test_blocked_names(self):
        for name in ("town_lake", "town_shore_foam", "town_glint_0", "phewa_water", "town_ground",
                     "town_vegetation", "town_hill_terrain", "town_bank_grass_w", "town_ghat",
                     "gable", "Plane.001", "town_props_lake", "town_stall_foam",
                     "", None):
            self.assertFalse(town_bevel.should_bevel(name, 300), repr(name))

    def test_size_limits(self):
        self.assertTrue(town_bevel.should_bevel("town_newari_tall", 12000, 12000))
        self.assertFalse(town_bevel.should_bevel("town_newari_tall", 12001))
        self.assertFalse(town_bevel.should_bevel("town_newari_tall", 0))
        self.assertFalse(town_bevel.should_bevel("town_newari_tall", None))
        self.assertTrue(town_bevel.should_bevel("town_newari_tall", 500, 500))
        self.assertFalse(town_bevel.should_bevel("town_newari_tall", 501, 500))
        self.assertTrue(town_bevel.should_bevel("town_stall", 12, 100))

    def test_deterministic(self):
        samples = ["town_newari_tall", "town_waterfront.001", "town_lake", None, "town_props_box"]
        first = [town_bevel.should_bevel(n, 500) for n in samples]
        for _ in range(5):
            self.assertEqual([town_bevel.should_bevel(n, 500) for n in samples], first)

    def test_prefab_roots_not_blocked_by_own_prefix(self):
        # "town_waterfront" contains "water" but must stay selected; blocked tokens apply after the prefix.
        for prefix in town_bevel.PREFAB_PREFIXES:
            self.assertTrue(town_bevel.should_bevel(prefix, 100), prefix)

    def test_bake_requires_bpy(self):
        if town_bevel.bpy is None:
            with self.assertRaises(RuntimeError):
                town_bevel.bake_bevels()


if __name__ == "__main__":
    unittest.main()

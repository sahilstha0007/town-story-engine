"""Pure-python self-check for the shared Phewa wave field + weather curve (no bpy)."""
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import waves, weather  # noqa: E402


class TestWaves(unittest.TestCase):
    def test_six_trains_wavelength_order(self):
        tr = waves.trains(0.0)
        self.assertEqual(len(tr), 6)
        wl = [t["wavelength"] for t in tr]
        self.assertEqual(wl, sorted(wl, reverse=True))
        self.assertAlmostEqual(wl[0], 130.0)
        self.assertAlmostEqual(wl[-1], 15.0)
        self.assertEqual(len({round(t["dx"], 3) for t in tr}), 6)

    def test_deterministic_and_finite(self):
        a = waves.sample(12.0, -55.0, 7.3, 0.4)
        b = waves.sample(12.0, -55.0, 7.3, 0.4)
        self.assertEqual(a, b)
        for k, v in a.items():
            self.assertTrue(math.isfinite(v), k)
        n = math.sqrt(a["nx"] ** 2 + a["ny"] ** 2 + a["nz"] ** 2)
        self.assertAlmostEqual(n, 1.0, places=9)

    def test_storm_grows_waves_and_foam_only_in_storm(self):
        calm = max(abs(waves.height(x, y, 3.0, 0.0)) for x in range(-40, 41, 20) for y in range(-80, -19, 20))
        rough = max(abs(waves.height(x, y, 3.0, 1.0)) for x in range(-40, 41, 20) for y in range(-80, -19, 20))
        self.assertGreater(rough, calm * 2.5)
        self.assertEqual(waves.foam_at(0.0, -60.0, 1.0, 0.0), 0.0)
        foam = max(waves.foam_at(x, y, t, 1.0)
                   for x in range(-40, 41, 8) for y in range(-100, -19, 16) for t in (0.0, 1.7, 3.4, 5.1))
        self.assertGreater(foam, 0.3)
        self.assertTrue(0.0 <= foam <= 1.0)

    def test_continuous_height(self):
        z0 = waves.height(5.0, -50.0, 2.0, 0.3)
        z1 = waves.height(5.0, -50.0, 2.001, 0.3)
        self.assertLess(abs(z1 - z0), 0.02)

    def test_foam_never_out_of_range(self):
        for x in range(-30, 31, 15):
            for y in (-20.0, -60.0, -120.0):
                for t in (0.0, 11.0, 23.5):
                    f = waves.foam_at(x, y, t, 1.2)
                    self.assertGreaterEqual(f, 0.0)
                    self.assertLessEqual(f, 1.0)


class TestWeather(unittest.TestCase):
    def setUp(self):
        self._old = os.environ.pop("POKHARA_STORM", None)

    def tearDown(self):
        os.environ.pop("POKHARA_STORM", None)
        if self._old is not None:
            os.environ["POKHARA_STORM"] = self._old

    def test_storm_bounds_and_calm_default(self):
        for t in (0.0, 12.0, 25.0, 50.0, 82.0, 200.0):
            s = weather.storm_at(t)
            self.assertTrue(0.0 <= s <= 1.0)
            self.assertLess(s, 0.4)   # default look stays calm
        self.assertGreater(weather.storm_at(12.0), weather.storm_at(50.0))

    def test_env_override(self):
        os.environ["POKHARA_STORM"] = "0.9"
        self.assertAlmostEqual(weather.storm_at(50.0), 0.9)
        os.environ["POKHARA_STORM"] = "bogus"
        self.assertLess(weather.storm_at(50.0), 0.4)

    def test_flash_only_when_stormy_and_flickers(self):
        self.assertEqual(weather.flash_at(15.0, storm=0.2), 0.0)
        self.assertEqual(weather.flash_at(100.0, storm=1.0), 0.0)
        vals = [weather.flash_at(3.6 + i * 0.02, storm=1.0) for i in range(20)]
        self.assertGreater(max(vals), 0.7)
        self.assertLess(min(vals), max(vals) * 0.5)
        self.assertTrue(all(0.0 <= v <= 1.0 for v in vals))


if __name__ == "__main__":
    unittest.main()

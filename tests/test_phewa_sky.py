"""Pure-python self-check for the Phewa sky/weather coupling + fractal lightning (no bpy).

    python3 -m unittest tests.test_phewa_sky
"""
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import sky, lightning, weather  # noqa: E402


class _NoStormEnv(unittest.TestCase):
    def setUp(self):
        self._old = os.environ.pop("POKHARA_STORM", None)

    def tearDown(self):
        os.environ.pop("POKHARA_STORM", None)
        if self._old is not None:
            os.environ["POKHARA_STORM"] = self._old


class TestSky(_NoStormEnv):
    def test_storm_effective_keeps_default_weather_warm(self):
        self.assertEqual(sky.storm_effective(0.0), 0.0)
        self.assertEqual(sky.storm_effective(0.30), 0.0)
        self.assertGreater(sky.storm_effective(0.6), 0.0)
        self.assertLess(sky.storm_effective(0.6), 1.0)
        self.assertAlmostEqual(sky.storm_effective(0.90), 1.0)
        self.assertAlmostEqual(sky.storm_effective(1.0), 1.0)
        prev = -1.0
        for i in range(101):
            v = sky.storm_effective(i / 100.0)
            self.assertGreaterEqual(v, prev)
            self.assertTrue(0.0 <= v <= 1.0)
            prev = v

    def test_default_weather_curve_stays_in_calm_band(self):
        for i in range(0, 87):
            st = sky.sky_state(float(i))
            self.assertLessEqual(st["storm"], 0.31, i)
            self.assertEqual(st["storm_eff"], 0.0, i)
            self.assertEqual(st["flash"], 0.0, i)
            self.assertGreater(st["sun_factor"], 0.85)
            self.assertLess(st["sun_factor"], 1.0)

    def test_drift_is_slow_linear_and_deterministic(self):
        self.assertEqual(sky.drift_offset(0.0), (0.0, 0.0))
        d5 = sky.drift_offset(5.0)
        d10 = sky.drift_offset(10.0)
        self.assertAlmostEqual(d5[0], sky.DRIFT[0] * 5.0)
        self.assertAlmostEqual(d5[1], sky.DRIFT[1] * 5.0)
        self.assertAlmostEqual(d10[0], 2.0 * d5[0])
        self.assertGreater(d5[0], 0.0)
        self.assertGreater(d5[1], 0.0)
        # 60 s of drift is a small fraction of one cloud cell (no strobing)
        self.assertLess(abs(sky.drift_offset(60.0)[0]), 1.5)
        self.assertEqual(sky.drift_offset(7.25), sky.drift_offset(7.25))

    def test_storm_and_flash_modulate_lights(self):
        calm = sky.sky_state(2.0, storm=0.1)
        self.assertEqual(calm["flash"], 0.0)
        self.assertAlmostEqual(calm["sun_factor"], 1.0 - 0.35 * 0.1)
        storm = sky.sky_state(2.0, storm=1.0)
        self.assertEqual(storm["storm_eff"], 1.0)
        self.assertEqual(storm["flash"], 0.0)
        self.assertAlmostEqual(storm["sun_factor"], 0.65)
        self.assertAlmostEqual(storm["light_factor"], 0.70)
        self.assertLess(storm["cam_factor"], 1.0)
        flash = sky.sky_state(3.6, storm=1.0)
        self.assertGreater(flash["flash"], 0.95)
        self.assertAlmostEqual(flash["sun_factor"], 0.65 + 0.9 * flash["flash"])
        self.assertGreater(flash["sun_factor"], 1.4)
        self.assertGreater(flash["light_factor"], storm["light_factor"])

    def test_hex_is_linear_and_opaque(self):
        c = sky._hex("#ffffff")
        self.assertEqual(c, (1.0, 1.0, 1.0, 1.0))
        self.assertEqual(sky._hex("#000000"), (0.0, 0.0, 0.0, 1.0))
        mid = sky._hex("#808080")
        self.assertLess(mid[0], 0.25)       # sRGB 0.5 -> linear ~0.216


class TestLightningGeometry(unittest.TestCase):
    P0 = (-165.0, -760.0, 250.0)
    P1 = (-150.0, -760.0, 6.0)

    def setUp(self):
        self.bolt = lightning.fractal_bolt(42, self.P0, self.P1)

    def test_deterministic_and_seed_sensitive(self):
        again = lightning.fractal_bolt(42, self.P0, self.P1)
        self.assertEqual(self.bolt, again)
        other = lightning.fractal_bolt(43, self.P0, self.P1)
        self.assertNotEqual(self.bolt["strokes"][0]["points"], other["strokes"][0]["points"])
        self.assertEqual(len(self.bolt["strokes"]), len(other["strokes"]))

    def test_main_channel_endpoints_and_split_count(self):
        main = self.bolt["strokes"][0]["points"]
        self.assertEqual(len(main), 2 ** lightning.SPLITS + 1)
        self.assertEqual(main[0], self.P0)
        self.assertEqual(main[-1], self.P1)
        segs = [math.dist(a, b) for a, b in zip(main, main[1:])]
        self.assertTrue(all(s > 1e-6 for s in segs))
        self.assertLess(max(segs), 0.2 * math.dist(self.P0, self.P1))
        # midpoint displacement actually jitters off the straight line
        off = max(math.hypot(p[0] - self.P0[0], p[2] - self.P0[2]) for p in main[1:-1])
        self.assertGreater(off, 2.0)
        for p in main:
            for v in p:
                self.assertTrue(math.isfinite(v))

    def test_branch_continuity_count_and_parents(self):
        strokes = self.bolt["strokes"]
        self.assertGreaterEqual(len(strokes), 6)
        branches = [s for s in strokes[1:] if s["level"] == 1]
        subs = [s for s in strokes[1:] if s["level"] == 2]
        self.assertGreaterEqual(len(branches), 4)
        self.assertGreaterEqual(len(subs), 2)
        for i, st in enumerate(strokes[1:], start=1):
            parent = strokes[st["parent"]]
            self.assertIsNotNone(st["root_index"])
            self.assertLess(st["parent"], i)
            self.assertEqual(st["points"][0], parent["points"][st["root_index"]])
            self.assertGreater(st["root_index"], 0)
            self.assertLess(st["root_index"], len(parent["points"]) - 1)
            self.assertEqual(len(st["points"]), 2 ** (lightning.BRANCH_SPLITS - (st["level"] - 1)) + 1)
            self.assertGreater(math.dist(st["points"][0], st["points"][-1]), 10.0)

    def test_shrinking_thickness(self):
        strokes = self.bolt["strokes"]
        main = strokes[0]
        for st in strokes:
            self.assertLess(st["w1"], st["w0"])
            ws = [lightning.stroke_width(st, u) for u in (0.0, 0.25, 0.5, 0.75, 1.0)]
            self.assertTrue(all(b < a for a, b in zip(ws, ws[1:])), st["level"])
        for st in strokes[1:]:
            self.assertLess(st["w0"], strokes[st["parent"]]["w0"])
        self.assertLess(main["w1"], main["w0"])

    def test_geometry_is_valid_and_glow_is_wider(self):
        vc, fc = lightning.bolt_geometry(self.bolt, 1.0)
        vg, fg = lightning.bolt_geometry(self.bolt, lightning.GLOW_SCALE)
        n_pts = sum(len(s["points"]) for s in self.bolt["strokes"])
        self.assertEqual(len(vc), 4 * n_pts)
        self.assertEqual(len(vg), 4 * n_pts)
        self.assertEqual(len(fc), sum(2 * (len(s["points"]) - 1) for s in self.bolt["strokes"]))
        self.assertEqual(len(fc), len(fg))
        for verts, faces in ((vc, fc), (vg, fg)):
            for f in faces:
                self.assertEqual(len(f), 4)
                self.assertEqual(len(set(f)), 4)
                self.assertTrue(all(0 <= k < len(verts) for k in f))
            for p in verts:
                self.assertTrue(all(math.isfinite(v) for v in p))
        # glow ribbon vertices sit farther from the channel centre than the core on average
        d_core = sum(math.dist(a, b) for a, b in zip(vc[:400:4], vc[1:400:4]))
        d_glow = sum(math.dist(a, b) for a, b in zip(vg[:400:4], vg[1:400:4]))
        self.assertGreater(d_glow, d_core * 2.0)
        # endpoint rings hug the requested root / tip
        self.assertLess(math.dist(vc[0], self.P0), 6.0)
        last = 4 * (len(self.bolt["strokes"][0]["points"]) - 1)
        self.assertLess(math.dist(vc[last], self.P1), 3.0)


class TestLightningGating(_NoStormEnv):
    def test_default_weather_never_shows_lightning(self):
        t = 0.0
        while t <= 86.0:
            st = lightning.strike_state(t)
            self.assertFalse(st["active"], t)
            self.assertEqual(st["flash"], 0.0)
            self.assertEqual(st["bolt"], -1)
            self.assertEqual(st["core"], 0.0)
            self.assertEqual(st["sun"], 0.0)
            self.assertEqual(st["point"], 0.0)
            t += 0.05

    def test_storm_gate_and_flash_threshold(self):
        self.assertFalse(lightning.strike_state(3.6, storm=0.3)["active"])
        self.assertFalse(lightning.strike_state(3.6, storm=0.5)["active"])
        self.assertFalse(lightning.strike_state(3.6, storm=0.55)["active"])   # strict >
        self.assertFalse(lightning.strike_state(3.6, storm=0.57)["active"])   # flash still < 0.05
        st = lightning.strike_state(3.6, storm=1.0)
        self.assertTrue(st["active"])
        self.assertEqual(st["strike"], 0)
        self.assertEqual(st["bolt"], lightning.STRIKE_BOLTS[0])
        self.assertGreater(st["flash"], 0.95)
        self.assertTrue(30.0 <= st["core"] <= 80.0)
        self.assertGreater(st["glow"], 0.0)
        self.assertGreater(st["sun"], 0.0)
        self.assertGreater(st["point"], 0.0)

    def test_visible_only_inside_flash_windows(self):
        windows = [(t0 - 0.05, t0 + weather.FLASH_SPAN + 0.05) for t0, _ in weather.FLASH_TIMES]
        active_times = []
        t = 0.0
        while t <= 86.0:
            st = lightning.strike_state(t, storm=1.0)
            inside = any(a <= t <= b for a, b in windows)
            if st["active"]:
                active_times.append(t)
                self.assertTrue(inside, t)
                self.assertGreater(st["flash"], 0.05, t)
                self.assertTrue(0 <= st["bolt"] < len(lightning.BOLT_SPECS))
                self.assertEqual(st["bolt"], lightning.STRIKE_BOLTS[st["strike"]])
                self.assertGreater(st["core"], 0.0)
            elif inside:
                # inside a window but below the 0.05 flash cutoff is allowed; never active outside
                pass
            t += 0.02
        self.assertGreater(len(active_times), 20)
        # every scheduled strike produces an active moment at its start time
        for i, (t0, inten) in enumerate(weather.FLASH_TIMES):
            st = lightning.strike_state(t0, storm=1.0)
            self.assertTrue(st["active"], t0)
            self.assertEqual(st["strike"], i)
            self.assertEqual(st["bolt"], lightning.STRIKE_BOLTS[i])
            self.assertAlmostEqual(st["flash"], min(1.0, inten), places=6)
            self.assertGreaterEqual(st["core"], 30.0 * inten)

    def test_bolt_placement_and_strike_map(self):
        self.assertEqual(len(lightning.STRIKE_BOLTS), len(weather.FLASH_TIMES))
        self.assertTrue(all(0 <= b < len(lightning.BOLT_SPECS) for b in lightning.STRIKE_BOLTS))
        self.assertEqual(len(set(lightning.STRIKE_BOLTS)), len(lightning.BOLT_SPECS))
        east = 0
        for i, (root, tip) in enumerate(lightning.BOLT_SPECS):
            self.assertLess(root[1], -300.0, i)
            self.assertTrue(120.0 <= root[2] <= 350.0, i)
            self.assertLess(tip[2], 20.0, i)
            self.assertGreater(root[2] - tip[2], 150.0, i)
            if 50.0 <= root[0] <= 400.0:
                east += 1
        self.assertGreaterEqual(east, 3)
        # first bolt is ahead of the hero camera (x within +-30 of -165 at y=-760, z 235..260)
        self.assertTrue(-200.0 <= lightning.BOLT_SPECS[0][0][0] <= -120.0)
        # the hill overlook strike (last scheduled) maps to the hill bolt at x=-300, y=-320
        self.assertEqual(lightning.STRIKE_BOLTS[-1], 3)
        self.assertEqual(lightning.BOLT_SPECS[3][0][:2], (-300.0, -320.0))


if __name__ == "__main__":
    unittest.main()

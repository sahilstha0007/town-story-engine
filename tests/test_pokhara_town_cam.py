import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bounce", "clips", "pokhara_town"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
import story
import townplan as tp

STEP = 0.5
PAD = 0.6


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 <= 1e-18:
        return math.hypot(px - ax, py - ay)
    u = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + u * dx), py - (ay + u * dy))


def _house_rects():
    rects = []
    for p in tp.house_plots(7):
        rects.append((p["x"] - p["w"] / 2.0, p["y"] - p["d"] / 2.0,
                      p["x"] + p["w"] / 2.0, p["y"] + p["d"] / 2.0))
    for p in tp.hill_plots(11):
        hw, hd = 3.0 * p["scale"], 2.5 * p["scale"]
        rects.append((p["x"] - hw, p["y"] - hd, p["x"] + hw, p["y"] + hd))
    return rects


class TestPokharaTownCam(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.times = []
        cls.samples = []
        t = 0.0
        while t <= story.DUR + 1e-9:
            eye, look = story.eye_look(t)
            cls.times.append(t)
            cls.samples.append((t, eye, look))
            t += STEP

    def test_api_and_constants(self):
        self.assertEqual(story.DUR, 86.0)
        self.assertEqual(story.FPS, 24)
        self.assertEqual(round(story.DUR * story.FPS), 2064)
        self.assertEqual(len(self.samples), 173)
        self.assertTrue(story.STILL_TIMES and sorted(story.STILL_TIMES) == list(story.STILL_TIMES))
        self.assertTrue(all(0.0 <= x <= story.DUR for x in story.STILL_TIMES))
        # stills span the beats: lakeside, lane, bazaar, lane/hill, overlook
        for lo, hi in ((0, 14), (14, 28), (28, 38), (38, 62), (62, 74), (74, 86)):
            self.assertTrue(any(lo <= x <= hi for x in story.STILL_TIMES), (lo, hi))
        # telephoto lens on the Himalaya reveals, wider in lanes/bazaar
        self.assertLessEqual(story.lens(2.0), 34.0)
        self.assertLessEqual(story.lens(85.0), 34.0)
        self.assertGreaterEqual(story.lens(48.0), 45.0)
        for _, eye, look in self.samples:
            pass
        t = 0.0
        while t <= story.DUR:
            self.assertTrue(24.0 <= story.lens(t) <= 60.0, (t, story.lens(t)))
            t += STEP
        self.assertEqual(story.still_name(2), "still_02s.png")
        self.assertEqual(story.still_name(2.5), "still_02.5s.png")
        self.assertEqual(story.eye_look(0.0), story.eye_look(-5.0))
        self.assertEqual(story.eye_look(story.DUR), story.eye_look(200.0))
        for _, eye, look in self.samples:
            self.assertEqual(len(eye), 3)
            self.assertEqual(len(look), 3)
            self.assertTrue(all(math.isfinite(v) for v in (*eye, *look)))
        # story.py is pure Python (no bpy)
        self.assertNotIn("bpy", sys.modules)

    def test_arch_leg_clearance(self):
        legs = []
        for ax, ay, ayaw in tp.bazaar_arch_placements():
            r = math.radians(ayaw)
            c, s = math.cos(r), math.sin(r)
            for lx in (-3.35, 3.35):
                legs.append((ax + lx * c, ay + lx * s))
        hw = 0.48  # leg pier half-width
        for t, (x, y, z), _ in self.samples:
            for lx, ly in legs:
                self.assertGreater(math.hypot(x - lx, y - ly) - hw, 0.8, (t, x, y, lx, ly))

    def test_house_clearance(self):
        rects = _house_rects()
        for t, (x, y, z), _ in self.samples:
            for r in rects:
                inside = (r[0] - PAD < x < r[2] + PAD) and (r[1] - PAD < y < r[3] + PAD)
                self.assertFalse(inside, (t, x, y, r))

    def test_walkable_corridors(self):
        walk = tp.walkable_rects()
        path = tp.hill_path_points()
        hw = tp.HILL_PATH_WIDTH / 2.0
        for t, (x, y, z), _ in self.samples:
            in_walk = any(w[0] <= x <= w[2] and w[1] <= y <= w[3] for w in walk)
            on_hill_path = (y >= tp.LANE_Y1 and any(
                _seg_dist(x, y, a[0], a[1], b[0], b[1]) <= hw
                for a, b in zip(path, path[1:])))
            self.assertTrue(in_walk or on_hill_path, (t, x, y))

    def test_never_below_terrain(self):
        for t, (x, y, z), _ in self.samples:
            ground = max(0.0, tp.hill_z(x, y))
            self.assertGreaterEqual(z, ground + 1.2, (t, x, y, z, ground))
            if t >= story.HILL_T0:
                self.assertAlmostEqual(z, ground + story.EYE_H, places=6)

    def test_bounds_and_look_sane(self):
        prev = None
        for t, eye, look in self.samples:
            x, y, z = eye
            self.assertTrue(-180.0 <= x <= 180.0, (t, eye))
            self.assertTrue(tp.SHORE_Y - 0.5 <= y <= tp.HILL_Y1, (t, eye))
            self.assertTrue(1.2 <= z <= 40.0, (t, eye))
            vx, vy, vz = look[0] - x, look[1] - y, look[2] - z
            d = math.sqrt(vx * vx + vy * vy + vz * vz)
            self.assertAlmostEqual(d, 10.0, places=5)
            self.assertGreater(math.hypot(vx, vy), 1.0)
            pitch = math.atan2(vz, math.hypot(vx, vy))
            self.assertLess(abs(pitch), 0.6, (t, math.degrees(pitch)))
            self.assertTrue(-300.0 <= look[0] <= 300.0 and -900.0 <= look[1] <= 300.0, (t, look))
            self.assertTrue(0.0 <= look[2] <= 60.0, (t, look))
            if prev is not None:
                pt, pe, pl = prev
                self.assertLess(math.dist(pe, eye), 8.0, (pt, t))  # no teleport (>16 m/s)
                v0 = [pl[i] - pe[i] for i in range(3)]
                v1 = [look[i] - eye[i] for i in range(3)]
                n0, n1 = math.sqrt(sum(v * v for v in v0)), d
                cosang = max(-1.0, min(1.0, sum(a * b for a, b in zip(v0, v1)) / (n0 * n1)))
                self.assertLess(math.degrees(math.acos(cosang)), 30.0, (pt, t))
            prev = (t, eye, look)

    def test_beats(self):
        samples = self.samples
        # 0-14 s: ghat / promenade reveal
        t0, e0, l0 = samples[0]
        self.assertTrue(-11.5 <= e0[1] <= -6.0 and -22.0 <= e0[0] <= 22.0, e0)
        self.assertTrue(l0[1] < e0[1], "opens looking out over the lake")
        for t, (x, y, z), _ in samples:
            if t <= 14.0:
                self.assertTrue(-11.5 - 1e-6 <= y <= -6.0 + 1e-6, (t, x, y))

        # 14-28 s: jetty / ticket kiosk
        d_kiosk = min(math.hypot(x + 68.0, y + 9.2)
                      for t, (x, y, z), _ in samples if 14.0 <= t <= 30.0)
        self.assertLessEqual(d_kiosk, 4.0)

        # 28-38 s: cross lane x=-55, road pass visible at 30.5 s
        self.assertTrue(any(abs(x + 55.0) <= 0.05 and y >= 4.0
                            for t, (x, y, z), _ in samples if 28.0 <= t <= 42.0))
        e305, l305 = story.eye_look(30.5)
        self.assertLessEqual(abs(e305[0] + 55.0), 2.5)
        self.assertGreater(l305[1], e305[1], "looking north up lane x=-55 at 30.5 s")

        # 38-62 s: under arch x=-55, along bazaar y=65, under arch x=55
        self.assertTrue(any(abs(x + 55.0) <= 1.0 and abs(y - 65.0) <= 0.01
                            for t, (x, y, z), _ in samples if 40.0 <= t <= 46.0))
        bz = [(t, x, y) for t, (x, y, z), _ in samples if 42.5 <= t <= 62.0]
        self.assertTrue(all(61.0 <= y <= 69.0 for t, x, y in bz))
        self.assertLessEqual(min(x for t, x, y in bz), -54.0)
        self.assertGreaterEqual(max(x for t, x, y in bz), 54.0)
        self.assertTrue(any(abs(x - 55.0) <= 1.0 and abs(y - 65.0) <= 0.01
                            for t, x, y in bz))
        e54, _ = story.eye_look(54.0)
        self.assertTrue(-55.0 <= e54[0] <= 55.0 and 61.0 <= e54[1] <= 69.0, e54)

        # 62-74 s: lane x=+55 then hill footpath with hill_z > 0
        self.assertTrue(any(abs(x - 55.0) <= 0.05 and y > 69.0
                            for t, (x, y, z), _ in samples if 62.0 <= t <= 70.3))
        self.assertTrue(any(tp.hill_z(x, y) > 0.0 and y > 140.0
                            for t, (x, y, z), _ in samples if 70.3 <= t <= 86.0))

        # 74-86 s: final elevated overlook looking south over town/lake
        for t, eye, look in samples:
            if t >= 84.0:
                self.assertGreater(eye[2], 10.0, (t, eye))
                self.assertGreater(eye[1], 140.0, (t, eye))
                self.assertLess(look[1], eye[1] - 1.0, (t, eye, look))


if __name__ == "__main__":
    unittest.main()

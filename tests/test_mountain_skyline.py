"""Pure self-check for phewa.mountain_skyline (no bpy).

    python3 -m unittest tests.test_mountain_skyline
"""
import os
import sys
import types
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import mountain_skyline as ms  # noqa: E402


def _peaks(pts, floor=0.5):
    return [i for i in range(1, len(pts) - 1)
            if pts[i][1] > pts[i - 1][1] and pts[i][1] > pts[i + 1][1] and pts[i][1] > floor]


class TestSkylinePoints(unittest.TestCase):
    def setUp(self):
        self.pts = ms.skyline_points()

    def test_deterministic(self):
        self.assertEqual(ms.skyline_points(), self.pts)
        self.assertEqual(ms.skyline_points(), ms.skyline_points())
        self.assertEqual(ms.skyline_segs(), ms.skyline_segs())
        self.assertIsNot(ms.skyline_points(), self.pts)

    def test_sorted_and_bounded(self):
        self.assertGreaterEqual(len(self.pts), 300, "research skyline is a dense profile")
        xs = [p[0] for p in self.pts]
        for a, b in zip(xs, xs[1:]):
            self.assertLess(a, b)
        self.assertGreaterEqual(xs[0], -30.0)
        self.assertLessEqual(xs[-1], 70.0)
        for _, r in self.pts:
            self.assertGreaterEqual(r, 0.20)
            self.assertLessEqual(r, 0.95)

    def test_endpoints(self):
        self.assertAlmostEqual(self.pts[0][0], -30.0, places=6)
        self.assertTrue(0.20 <= self.pts[0][1] <= 0.40)
        self.assertTrue(66.0 <= self.pts[-1][0] <= 70.0)
        self.assertTrue(0.20 <= self.pts[-1][1] <= 0.40)

    def test_peaks_left_and_right(self):
        idx = _peaks(self.pts)
        self.assertGreaterEqual(len(idx), 8)
        self.assertTrue(any(self.pts[i][0] < 0.0 for i in idx), "need peaks left of hero")
        self.assertTrue(any(12.0 <= self.pts[i][0] <= 28.0 for i in idx), "need peaks right of hero")
        self.assertGreaterEqual(max(r for a, r in self.pts if -22.0 <= a <= 0.0), 0.80)
        self.assertGreaterEqual(max(r for a, r in self.pts if 15.0 <= a <= 30.0), 0.75)

    def test_rough_silhouette(self):
        # dense profile with many direction changes, not a handful of straight cones
        rs = [p[1] for p in self.pts]
        turns = 0
        for i in range(1, len(rs) - 1):
            if (rs[i] - rs[i - 1]) * (rs[i + 1] - rs[i]) < 0.0:
                turns += 1
        self.assertGreaterEqual(turns, 25)

    def test_segs(self):
        segs = ms.skyline_segs()
        pts = self.pts
        self.assertGreaterEqual(len(segs), 3)
        self.assertAlmostEqual(segs[0][0], pts[0][0], places=6)
        self.assertAlmostEqual(segs[-1][1], pts[-1][0], places=6)
        for a, b, step in segs:
            self.assertLess(a, b)
            self.assertGreater(step, 0.0)
            self.assertLessEqual(step, 0.20)
        for s0, s1 in zip(segs, segs[1:]):
            self.assertAlmostEqual(s0[1], s1[0], places=6)


class TestBuildGuard(unittest.TestCase):
    def test_raises_without_bpy(self):
        with mock.patch.object(ms, "bpy", None):
            with self.assertRaises(RuntimeError):
                ms.build()

    def test_build_clears_and_calls_skyline_layer(self):
        removed = {"objects": [], "meshes": []}

        class _Coll(list):
            def __init__(self, key, items):
                super().__init__(items)
                self.key = key

            def remove(self, item, do_unlink=False):
                super().remove(item)
                removed[self.key].append(item)

        old_objs = [
            types.SimpleNamespace(name=n, data=types.SimpleNamespace(users=0))
            for n in ("him_range", "him_skyline_old", "him_other")
        ]
        data = types.SimpleNamespace(
            objects=_Coll("objects", old_objs),
            meshes=_Coll("meshes", [o.data for o in old_objs[:2]]),
        )
        calls = []

        def fake_layer(name, segs, pts, matl, **kw):
            calls.append((name, segs, pts, matl, kw))
            ob = types.SimpleNamespace(name=name, type="MESH", data=types.SimpleNamespace(users=1))
            data.objects.append(ob)
            return ob

        fake_hi = types.SimpleNamespace(_materials=lambda: {"range": "MAT"}, _skyline_layer=fake_layer)
        fake_bpy = types.SimpleNamespace(data=data)
        with mock.patch.object(ms, "bpy", fake_bpy), mock.patch.dict(sys.modules, {"himalaya": fake_hi}):
            out = ms.build()
            self.assertEqual([o.name for o in out], ["him_range"])
            self.assertEqual([o.name for o in removed["objects"]], ["him_range", "him_skyline_old"])
            self.assertEqual(len(removed["meshes"]), 2)
            self.assertTrue(all(r is old_objs[0].data or r is old_objs[1].data for r in removed["meshes"]))
            self.assertEqual([o.name for o in data.objects], ["him_other", "him_range"])
            name, segs, pts, matl, kw = calls[0]
            self.assertEqual((name, segs, pts, matl), ("him_range", ms.skyline_segs(), ms.skyline_points(), "MAT"))
            self.assertEqual(kw, {"seed": 74, "face_noise": 0.14, "crag": 0.14, "spur_amp": 0.34, "gully_amp": 0.14})
            # idempotent second call replaces him_range
            out2 = ms.build()
            self.assertEqual([o.name for o in out2], ["him_range"])
            self.assertEqual(len(calls), 2)
            self.assertEqual([o.name for o in data.objects], ["him_other", "him_range"])
            self.assertEqual(len(removed["meshes"]), 2)


if __name__ == "__main__":
    unittest.main()

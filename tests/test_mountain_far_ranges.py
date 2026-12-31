"""Pure-python self-check for phewa/mountain_far_ranges.py (no bpy required).

    python3 -m unittest tests.test_mountain_far_ranges
"""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import mountain_far_ranges as mfr  # noqa: E402

NEAR_RADIUS = 4300.0


def _lum(rgb):
    return 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]


def _peaks(points):
    """Local maxima (deg, ratio) with stricter neighbours, plus the saddle lows between them."""
    peaks, saddles = [], []
    for i in range(1, len(points) - 1):
        a, b, c = points[i - 1][1], points[i][1], points[i + 1][1]
        if b > a and b > c:
            peaks.append(points[i])
    for (i, j) in zip(range(len(peaks) - 1), range(1, len(peaks))):
        a, b = peaks[i][0], peaks[j][0]
        between = [r for d, r in points if a < d < b]
        if between:
            saddles.append(min(between))
    return peaks, saddles


class TestLayout(unittest.TestCase):
    def test_deterministic_and_fresh(self):
        a, b = mfr.ranges(), mfr.ranges()
        self.assertEqual(a, b)
        self.assertIsNot(a, b)
        self.assertIsNot(a[0], b[0])
        a[0]["points"].append((999.0, 0.0))
        self.assertEqual(mfr.ranges(), b)

    def test_layer_count_and_names(self):
        layers = mfr.ranges()
        self.assertGreaterEqual(len(layers), 2)
        self.assertLessEqual(len(layers), 3)
        names = [l["name"] for l in layers]
        self.assertEqual(len(names), len(set(names)))
        for n in names:
            self.assertTrue(n.startswith(mfr.PREFIX), n)
            self.assertTrue(n.startswith("him_far_range_"), n)

    def test_radii_bounds_increasing_behind_near_range(self):
        radii = [l["radius"] for l in mfr.ranges()]
        for r in radii:
            self.assertGreaterEqual(r, 5600.0)
            self.assertLessEqual(r, 8200.0)
            self.assertGreater(r, NEAR_RADIUS)
        for lo, hi in zip(radii, radii[1:]):
            self.assertLess(lo, hi)

    def test_bearings_segments_and_knots(self):
        for l in mfr.ranges():
            segs = l["segs"]
            self.assertTrue(segs, l["name"])
            prev = None
            for s in segs:
                self.assertEqual(len(s), 3, l["name"])
                d0, d1, step = s
                self.assertLess(d0, d1, l["name"])
                self.assertGreater(step, 0.0, l["name"])
                if prev is not None:
                    self.assertAlmostEqual(prev, d0, places=6)
                prev = d1
            lo_b, hi_b = segs[0][0], segs[-1][1]
            self.assertLessEqual(lo_b, -28.0, l["name"])
            self.assertGreaterEqual(hi_b, 78.0, l["name"])
            self.assertGreaterEqual(lo_b, -45.0, l["name"])
            self.assertLessEqual(hi_b, 90.0, l["name"])
            pts = l["points"]
            self.assertGreaterEqual(len(pts), 6, l["name"])
            degs = [p[0] for p in pts]
            self.assertEqual(degs, sorted(degs), l["name"])
            self.assertEqual(len(degs), len(set(degs)), l["name"])
            self.assertGreaterEqual(degs[0], lo_b, l["name"])
            self.assertLessEqual(degs[-1], hi_b, l["name"])
            self.assertEqual(degs[0], lo_b, l["name"])
            self.assertEqual(degs[-1], hi_b, l["name"])

    def test_ratios_bounds_endpoints_and_peaks(self):
        layers = mfr.ranges()
        far_max = layers[-1]["radius"]
        for l in layers:
            pts = l["points"]
            ratios = [r for _, r in pts]
            self.assertGreaterEqual(min(ratios), 0.04, l["name"])
            self.assertLessEqual(max(ratios), 0.46, l["name"])
            limit = 0.42 if l["radius"] == far_max else 0.45
            self.assertLessEqual(max(ratios), limit, l["name"])
            self.assertLessEqual(ratios[0], 0.06, l["name"])
            self.assertLessEqual(ratios[-1], 0.06, l["name"])
            self.assertGreaterEqual(ratios[0], 0.04, l["name"])
            self.assertGreaterEqual(ratios[-1], 0.04, l["name"])
            peaks, saddles = _peaks(pts)
            self.assertGreaterEqual(len(peaks), 2, l["name"])
            self.assertLessEqual(len(peaks), 4, l["name"])
            for (pd, pr), lo in zip(peaks, saddles):
                self.assertLess(lo, pr, l["name"])
            # every peak stands clear of every saddle
            self.assertLess(max(saddles), min(r for _, r in peaks), l["name"])

    def test_colors_valid_pale_and_washed_with_distance(self):
        hex_re = re.compile(r"^#[0-9a-f]{6}$")
        prev_lum = -1.0
        prev_haze = -1.0
        for l in mfr.ranges():
            c = l["color"]
            self.assertRegex(c, hex_re, l["name"])
            rgb = mfr.hex_rgb(c)
            self.assertEqual(len(rgb), 3)
            for ch in rgb:
                self.assertTrue(0.0 <= ch <= 1.0)
                self.assertGreaterEqual(ch, 0.60)  # pale, high-key
            sat = max(rgb) - min(rgb)
            self.assertLessEqual(sat, 0.35, l["name"])
            lum = _lum(rgb)
            self.assertGreater(lum, prev_lum, l["name"])
            prev_lum = lum
            self.assertIn("haze", l)
            self.assertGreater(l["haze"], 0.0)
            self.assertLess(l["haze"], 1.0)
            self.assertGreater(l["haze"], prev_haze, l["name"])
            prev_haze = l["haze"]

    def test_geometry_params_present_and_gentle(self):
        for l in mfr.ranges():
            for k in ("seed", "face_noise", "crag", "spur_amp", "gully_amp"):
                self.assertIn(k, l, l["name"])
            self.assertIsInstance(l["seed"], int)
            self.assertGreater(l["face_noise"], 0.0)
            self.assertLessEqual(l["face_noise"], 0.2)
            self.assertGreaterEqual(l["crag"], 0.0)
            self.assertLessEqual(l["crag"], 0.2)
            self.assertGreater(l["spur_amp"], 0.0)
            self.assertLessEqual(l["spur_amp"], 0.3)
            self.assertGreater(l["gully_amp"], 0.0)
            self.assertLessEqual(l["gully_amp"], 0.2)
        seeds = [l["seed"] for l in mfr.ranges()]
        self.assertEqual(len(seeds), len(set(seeds)))

    def test_pale_palette_helper_bounds(self):
        for l in mfr.ranges():
            for hz in (0.0, l["haze"], 1.0):
                pal = mfr.pale_palette(l["color"], hz)
                for key in ("base", "rock", "snow", "wash"):
                    self.assertIn(key, pal)
                    self.assertEqual(len(pal[key]), 3)
                    for ch in pal[key]:
                        self.assertTrue(0.0 <= ch <= 1.0, (l["name"], key, ch))
                self.assertGreaterEqual(_lum(pal["snow"]), _lum(pal["rock"]))
            lo = _lum(mfr.pale_palette(l["color"], 0.0)["rock"])
            hi = _lum(mfr.pale_palette(l["color"], 1.0)["rock"])
            self.assertGreater(hi, lo, l["name"])
            mid = _lum(mfr.pale_palette(l["color"], l["haze"])["rock"])
            self.assertGreaterEqual(mid, lo)
            self.assertLessEqual(mid, hi)
        with self.assertRaises(ValueError):
            mfr.hex_rgb("nope")

    def test_build_raises_without_bpy(self):
        old = mfr.bpy
        try:
            mfr.bpy = None
            with self.assertRaises(RuntimeError):
                mfr.build()
        finally:
            mfr.bpy = old


if __name__ == "__main__":
    unittest.main()

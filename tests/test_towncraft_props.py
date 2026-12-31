"""Pure-python tests for phewa.town_props (ITEM 6 street props: poles, wires, crate clusters).

Run with: python3 tests/test_towncraft_props.py   (no bpy / Blender needed)
"""
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import town_props as tp  # noqa: E402

LANES = (-110.0, -55.0, 0.0, 55.0, 110.0)
STALLS = ((-150.0, 63.6), (-100.0, 66.4), (-70.0, 64.0), (26.0, 63.1),
          (95.0, 66.4), (145.0, 63.6))
# existing bazaar / footpath props that crates must keep clear of
OTHER_PROPS = (
    (-84.0, 3.0), (-86.0, -2.3),                       # bus shelter, parked bus
    (-140.0, 69.6), (-100.0, 69.6), (-70.0, 69.6), (-35.0, 69.6), (0.0, 69.6),
    (35.0, 69.6), (70.0, 69.6), (100.0, 69.6), (140.0, 69.6),   # bazaar lamps N
    (-118.0, 60.4), (-42.0, 60.4), (18.0, 60.4), (82.0, 60.4), (128.0, 60.4),  # lamps S
    (-98.4, 60.15), (-34.0, 60.15), (18.0, 60.15), (62.0, 60.15),  # trash bins
    (-46.5, 66.55), (30.8, 66.3),                      # street cart, street dog
    (-130.0, 4.4), (-60.0, 4.4), (0.0, 4.4), (30.0, 4.4), (85.0, 4.4), (130.0, 4.4),
)
# conservative crate footprint half-extents (pallet 1.32 x 0.88 + rotation margin)
HX, HY = 0.70, 0.48
M_KEYS = ("wood", "darkwood", "moss_stone", "lightstone", "tin", "metal_dark",
          "rubber_dark", "rope", "canvas_cream", "canvas_teal", "marigold",
          "leaf_mid", "terracotta")


class StubBatch:
    """Pure-python mirror of sets.Batch box/cone (same vertex/face layout, no bpy)."""

    def __init__(self, name):
        self.name = name
        self.parts = {}

    def box(self, center, size, material, yaw=0.0):
        cx, cy, cz = center
        sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        vs, fs = self.parts.setdefault(material, ([], []))
        o = len(vs)
        for (x, y, z) in ((-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
                          (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)):
            vs.append((cx + x * c - y * s, cy + x * s + y * c, cz + z))
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            fs.append(tuple(o + i for i in f))

    def cone(self, center, r0, r1, h, material, sides=7, rot=0.0):
        cx, cy, cz = center
        vs, fs = self.parts.setdefault(material, ([], []))
        o = len(vs)
        for k in range(sides):
            a = rot + 2 * math.pi * k / sides
            vs.append((cx + r0 * math.cos(a), cy + r0 * math.sin(a), cz))
        if r1 > 1e-4:
            for k in range(sides):
                a = rot + 2 * math.pi * k / sides
                vs.append((cx + r1 * math.cos(a), cy + r1 * math.sin(a), cz + h))
            for k in range(sides):
                k2 = (k + 1) % sides
                fs.append((o + k, o + k2, o + sides + k2, o + sides + k))
            fs.append(tuple(o + sides + k for k in range(sides)))
        else:
            vs.append((cx, cy, cz + h))
            for k in range(sides):
                fs.append((o + k, o + (k + 1) % sides, o + sides))
        fs.append(tuple(o + k for k in reversed(range(sides))))


def _rect_dist(px, py, rect):
    x0, y0, x1, y1 = rect
    dx = max(x0 - px, 0.0, px - x1)
    dy = max(y0 - py, 0.0, py - y1)
    return math.hypot(dx, dy)


def _stub_materials():
    return {k: k for k in M_KEYS}


def _assemble(seed=0):
    lay = tp.layout(seed)
    import random
    bu = StubBatch("town_props_utility")
    bc = StubBatch("town_props_crates")
    wires = tp._assemble(bu, bc, _stub_materials(), lay, random.Random(9001 + seed))
    return lay, bu, bc, wires


def _stats(batch):
    verts = tris = 0
    lo = [1e9, 1e9, 1e9]
    hi = [-1e9, -1e9, -1e9]
    for m, (vs, fs) in batch.parts.items():
        assert m is not None, "material cannot be None"
        assert vs and fs, "empty part"
        verts += len(vs)
        for v in vs:
            assert len(v) == 3 and all(math.isfinite(c) for c in v), f"non-finite vert {v}"
            for k in range(3):
                lo[k] = min(lo[k], v[k])
                hi[k] = max(hi[k], v[k])
        for f in fs:
            assert len(f) >= 3 and all(0 <= i < len(vs) for i in f), f"bad face {f}"
            tris += len(f) - 2
    return verts, tris, tuple(lo), tuple(hi)


def _signature(batch):
    return {m: (len(vs), tuple(tuple(round(c, 5) for c in v) for v in vs), tuple(fs))
            for m, (vs, fs) in batch.parts.items()}


class TestLayout(unittest.TestCase):
    def test_deterministic(self):
        for seed in (0, 7, 42):
            self.assertEqual(tp.layout(seed), tp.layout(seed))
        self.assertEqual(tp.layout(0), tp.layout(0))
        self.assertEqual(tp.layout(0), tp.layout())

    def test_poles_bounds_spacing(self):
        poles = tp.layout(0)["poles"]
        self.assertGreaterEqual(len(poles), 9)
        xs = sorted(p["x"] for p in poles)
        self.assertLessEqual(xs[0], -155.0)
        self.assertGreaterEqual(xs[-1], 155.0)
        self.assertTrue(all(-160.0 <= x <= 160.0 for x in xs))
        for x in xs:
            for lane in LANES:
                self.assertGreaterEqual(abs(x - lane), 4.5, f"pole x={x} too close to lane {lane}")
        for a, b in zip(xs, xs[1:]):
            self.assertGreaterEqual(b - a, 30.0 - 1e-6, f"gap {b - a:.2f} too small")
            self.assertLessEqual(b - a, 40.0 + 1e-6, f"gap {b - a:.2f} too big")
        for p in poles:
            self.assertAlmostEqual(p["y"], 1.95, delta=0.1)
            self.assertGreaterEqual(_rect_dist(p["x"], p["y"], tp.BUS_SHELTER), 5.0)
            for prop_x, prop_y in OTHER_PROPS:
                self.assertGreater(math.hypot(p["x"] - prop_x, p["y"] - prop_y), 1.0)
            for key in ("x", "y", "yaw", "height", "seed"):
                self.assertIn(key, p)
            self.assertGreater(p["height"], 6.5)

    def test_pole_gear_and_junction_boxes(self):
        lay = tp.layout(0)
        self.assertEqual(sum(1 for p in lay["poles"] if p["transformer"]), 2)
        jb = lay["junction_boxes"]
        self.assertEqual(len(jb), 2)
        jpoles = [p for p in lay["poles"] if p["junction"]]
        self.assertEqual(len(jpoles), len(jb))
        for (jx, jy, jz) in jb:
            d = min(math.hypot(jx - p["x"], jy - p["y"]) for p in jpoles)
            self.assertLessEqual(d, 0.6)
            self.assertTrue(1.0 <= jz <= 2.2)

    def test_crate_clusters_bounds_and_corridors(self):
        for seed in (0, 3, 19):
            lay = tp.layout(seed)
            cl = lay["crate_clusters"]
            self.assertTrue(5 <= len(cl) <= 6)
            self.assertEqual(len(cl), 6)
            for (x, y, yaw, kind, cseed) in cl:
                self.assertIn(kind, tp.CRATE_KINDS)
                self.assertTrue(60.8 <= y <= 69.2)
                self.assertTrue(-160.0 <= x <= 160.0)
                c, s = abs(math.cos(math.radians(yaw))), abs(math.sin(math.radians(yaw)))
                ex = HX * c + HY * s
                ey = HX * s + HY * c
                self.assertGreaterEqual(y - ey, 60.8, f"cluster {(x, y)} dips below bazaar edge")
                self.assertLessEqual(y + ey, 69.2, f"cluster {(x, y)} pokes past bazaar edge")
                self.assertGreaterEqual(x - ex, -160.0)
                self.assertLessEqual(x + ex, 160.0)
                if abs(x) < 62.0:
                    self.assertTrue(y + ey <= 63.2 or y - ey >= 66.8,
                                    f"cluster {(x, y)} inside camera corridor")
                for lane in LANES:
                    self.assertGreaterEqual(abs(x - lane), 5.0, f"cluster x={x} near lane {lane}")
                self.assertGreater(abs(x - (-55.0)), 5.0)
                self.assertGreater(abs(x - 55.0), 5.0)

    def test_crate_adjacency_and_existing_props(self):
        cl = tp.layout(0)["crate_clusters"]
        for (x, y, _yaw, _kind, _s) in cl:
            d_stalls = sorted(math.hypot(x - sx, y - sy) for sx, sy in STALLS)
            self.assertLessEqual(d_stalls[0], 5.0, f"cluster {(x, y)} not beside a stall")
            self.assertGreaterEqual(d_stalls[1], 10.0, f"cluster {(x, y)} between two stalls")
            for ox, oy in OTHER_PROPS:
                self.assertGreater(math.hypot(x - ox, y - oy), 1.5,
                                   f"cluster {(x, y)} hits existing prop {(ox, oy)}")
        used = [min(range(len(STALLS)), key=lambda i: math.hypot(x - STALLS[i][0], y - STALLS[i][1]))
                for (x, y, _yaw, _kind, _s) in cl]
        self.assertEqual(sorted(used), list(range(len(STALLS))))


class TestGeometry(unittest.TestCase):
    def test_assembly_stats_budget_and_ground(self):
        lay, bu, bc, wires = _assemble(0)
        vu, tu, lou, hiu = _stats(bu)
        vc, tc, loc, hic = _stats(bc)
        self.assertEqual(wires, 3 * (len(lay["poles"]) - 1))
        self.assertEqual(len(bu.parts["rubber_dark"][0]), wires * tp.WIRE_SEGS * 8)
        self.assertLess(vu + vc, 6000, "poly budget exceeded")
        self.assertGreater(vu + vc, 2500)
        self.assertAlmostEqual(loc[2], tp.GROUND_Z, places=5)
        self.assertAlmostEqual(lou[2], tp.GROUND_Z, places=5)
        self.assertLess(hic[2], tp.GROUND_Z + 1.0)
        self.assertLess(hiu[2], tp.GROUND_Z + 7.6)
        # wire runs live on the footpath strip y 1..4 and sag below crossarm height but stay high
        wvs = bu.parts["rubber_dark"][0]
        self.assertGreater(min(v[1] for v in wvs), 1.0)
        self.assertLess(max(v[1] for v in wvs), 4.0)
        self.assertLess(min(v[2] for v in wvs), tp.GROUND_Z + tp.POLE_ATTACH_Z - 0.5)
        self.assertGreater(min(v[2] for v in wvs), 5.5)

    def test_crate_geometry_bounds_and_corridor(self):
        _lay, _bu, bc, _wires = _assemble(0)
        vs = [v for vs_, _f in bc.parts.values() for v in vs_]
        self.assertTrue(vs)
        self.assertGreaterEqual(min(v[0] for v in vs), -160.0)
        self.assertLessEqual(max(v[0] for v in vs), 160.0)
        self.assertGreaterEqual(min(v[1] for v in vs), 60.8)
        self.assertLessEqual(max(v[1] for v in vs), 69.2)
        for v in vs:
            if abs(v[0]) < 62.0:
                self.assertTrue(v[1] <= 63.2 or v[1] >= 66.8,
                                f"crate vertex {v} inside camera corridor")
            for lane in LANES:
                self.assertGreater(abs(v[0] - lane), 3.5, f"crate vertex {v} in lane {lane}")

    def test_prefabs_standalone_and_deterministic(self):
        M = _stub_materials()
        for kind in tp.CRATE_KINDS:
            b = StubBatch("t")
            tp.crate_cluster(b, M, 1.0, 2.0, 0.045, 12.0, kind=kind, seed=5)
            v, t, lo, hi = _stats(b)
            self.assertGreater(v, 40)
            self.assertAlmostEqual(lo[2], 0.045, places=5)
            self.assertLess(hi[2], 1.0)
            b2 = StubBatch("t2")
            tp.crate_cluster(b2, M, 1.0, 2.0, 0.045, 12.0, kind=kind, seed=5)
            self.assertEqual(_signature(b), _signature(b2))
        for kw in ({}, {"transformer": True}, {"junction": True}):
            b = StubBatch("p")
            tp.utility_pole(b, M, 0.0, 1.95, 0.045, 90.0, 3, **kw)
            v, t, lo, hi = _stats(b)
            self.assertGreater(v, 60)
            self.assertAlmostEqual(lo[2], 0.045, places=5)
            self.assertGreater(hi[2], 7.2)

    def test_seed_changes_layout_and_geometry(self):
        _l0, bu0, bc0, _w0 = _assemble(0)
        _l1, bu1, bc1, _w1 = _assemble(1)
        self.assertNotEqual(tp.layout(0)["crate_clusters"], tp.layout(1)["crate_clusters"])
        self.assertNotEqual(_signature(bc0), _signature(bc1))
        _l0b, bu0b, bc0b, _w0b = _assemble(0)
        self.assertEqual(_signature(bu0), _signature(bu0b))
        self.assertEqual(_signature(bc0), _signature(bc0b))


if __name__ == "__main__":
    unittest.main(verbosity=2)

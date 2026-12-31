"""Pure-Python tests for bounce/render/setlib/phewa/town_kit.py (no bpy).

    python3 -m unittest tests.test_towncraft_kit
"""
import math
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENDER = os.path.join(ROOT, "bounce", "render")
KIT_DIR = os.path.join(RENDER, "setlib", "phewa")
for p in (KIT_DIR, RENDER):
    if p not in sys.path:
        sys.path.insert(0, p)

import town_kit  # noqa: E402
import townplan as tp  # noqa: E402

# full props_materials("town_pkp") key set (PALETTE + PROP_PALETTE)
PM_KEYS = {
    "bark", "leaf_dark", "leaf_mid", "leaf_sun", "pine_a", "pine_b",
    "grass_root", "grass_tip", "grass_straw", "reed",
    "flower_w", "flower_y", "flower_p", "moss_stone", "lightstone",
    "wood", "darkwood", "sign_cream", "brick", "slate", "tin", "metal_dark",
    "rubber_dark", "glass_dark", "bulb_warm", "window_warm",
    "canvas_cream", "canvas_red", "canvas_teal", "canvas_blue", "canvas_white",
    "marigold", "terracotta", "kayak_red", "kayak_yellow", "kayak_teal",
    "vest_orange", "vest_red", "vest_blue", "cow_white", "cow_tan", "cow_dark", "rope",
    "stupa_white", "stupa_shade", "gold", "gold_bright", "brass", "flame", "diya_glow",
    "lotus_pad", "lotus_pink", "lotus_lav", "willow_a", "willow_b",
}

BAZAAR_STALLS = ((-150.0, 63.6), (-100.0, 66.4), (-70.0, 64.0),
                 (26.0, 63.1), (95.0, 66.4), (145.0, 63.6))


def _aabb(item):
    """Axis-aligned world footprint of a placement (w, d, yaw)."""
    a = math.radians(item["yaw"])
    hx, hy = item["w"] / 2.0, item["d"] / 2.0
    ex = abs(hx * math.cos(a)) + abs(hy * math.sin(a))
    ey = abs(hx * math.sin(a)) + abs(hy * math.cos(a))
    return (item["x"] - ex, item["y"] - ey, item["x"] + ex, item["y"] + ey)


def _overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def _all_items(data):
    return [(kind, item) for kind in ("planters", "dharas", "benches")
            for item in data[kind]]


def _static_rects():
    rects = [
        ("ghat_keepout", (-25.0, -13.0, 25.0, -5.0)),
        ("kiosk", (-82.27, -11.0, -78.93, -8.2)),
        ("kayak_rack", (-64.85, -11.26, -61.55, -9.95)),
        ("lifejacket_rack", (-59.22, -11.18, -56.78, -10.72)),
        ("aarati", (-110.1, -12.1, -101.9, -6.1)),
    ]
    for bx in town_kit.PROMENADE_BENCH_XS:
        rects.append(("prom_bench", (bx - 1.9, -7.35, bx + 1.9, -6.45)))
    for bx in town_kit.PROMENADE_BOLLARD_XS:
        rects.append(("prom_bollard", (bx - 0.23, -6.58, bx + 0.23, -6.12)))
    for bx, by in town_kit.LANE_BOLLARDS:
        rects.append(("bazaar_bollard", (bx - 0.23, by - 0.23, bx + 0.23, by + 0.23)))
    for tx, ty in town_kit.TRASH_BINS:
        rects.append(("trash_bin", (tx - 0.33, ty - 0.33, tx + 0.33, ty + 0.33)))
    for sx, sy in BAZAAR_STALLS:
        rects.append(("bazaar_stall", (sx - 2.05, sy - 1.13, sx + 2.05, sy + 1.13)))
    for ax, ay, ayaw in tp.bazaar_arch_placements():
        r = math.radians(ayaw)
        c, s = math.cos(r), math.sin(r)
        for lx in (-3.35, 3.35):
            px, py = ax + lx * c, ay + lx * s
            rects.append(("arch_leg", (px - 0.48, py - 0.48, px + 0.48, py + 0.48)))
    return rects


class TestTownKitLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = town_kit.layout(0)

    def test_layout_api_and_counts(self):
        d = town_kit.layout(0)
        self.assertEqual(set(d.keys()), {"planters", "dharas", "benches"})
        self.assertGreaterEqual(len(d["planters"]), 8)
        self.assertLessEqual(len(d["planters"]), 14)
        self.assertGreaterEqual(len(d["dharas"]), 2)
        self.assertLessEqual(len(d["dharas"]), 3)
        self.assertEqual(len(d["benches"]), 4)
        for kind, item in _all_items(d):
            for key in ("x", "y", "yaw", "w", "d", "seed"):
                self.assertIn(key, item, (kind, item))
                self.assertTrue(math.isfinite(item[key]), (kind, key, item[key]))
            self.assertGreater(item["w"], 0.0)
            self.assertGreater(item["d"], 0.0)
            self.assertIn(item["zone"], ("promenade", "bazaar", "verge", "lane"), (kind, item))
        zones = {k: {it["zone"] for it in d[k]} for k in d}
        self.assertEqual(zones["planters"], {"promenade", "bazaar", "verge"})
        self.assertEqual(zones["dharas"], {"bazaar", "verge"})
        self.assertEqual(zones["benches"], {"bazaar", "lane"})
        # promenade water-edge planters sit at y ~ -10.95, north of the camera centreline
        prom = [it for it in d["planters"] if it["zone"] == "promenade"]
        self.assertTrue(prom)
        for it in prom:
            self.assertAlmostEqual(it["y"], -10.95, delta=0.15)

    def test_layout_deterministic_and_seed_varies_content(self):
        self.assertEqual(town_kit.layout(0), town_kit.layout(0))
        self.assertEqual(town_kit.layout(7), town_kit.layout(7))
        self.assertNotEqual(town_kit.layout(0), town_kit.layout(1))
        for seed in (0, 1, 2, 7, 42):
            d = town_kit.layout(seed)
            self.assertEqual(len(d["planters"]), len(self.data["planters"]))
            self.assertEqual(len(d["dharas"]), len(self.data["dharas"]))
            self.assertEqual(len(d["benches"]), len(self.data["benches"]))

    def test_layout_in_town_bounds(self):
        for seed in (0, 5):
            for kind, item in _all_items(town_kit.layout(seed)):
                x0, y0, x1, y1 = _aabb(item)
                self.assertGreaterEqual(x0, town_kit.X_MIN, (kind, item))
                self.assertLessEqual(x1, town_kit.X_MAX, (kind, item))
                self.assertGreater(y0, -12.0, (kind, item))
                self.assertLess(y1, 140.0, (kind, item))

    def test_no_static_prop_or_keepout_collisions(self):
        rects = _static_rects()
        for seed in (0, 3):
            for kind, item in _all_items(town_kit.layout(seed)):
                box = _aabb(item)
                for name, rect in rects:
                    self.assertFalse(_overlap(box, rect), (kind, item, name, rect, box))

    def test_no_house_collisions(self):
        houses = [(p["x"] - p["w"] / 2.0, p["y"] - p["d"] / 2.0,
                   p["x"] + p["w"] / 2.0, p["y"] + p["d"] / 2.0) for p in tp.house_plots(7)]
        for kind, item in _all_items(self.data):
            box = _aabb(item)
            for h in houses:
                self.assertFalse(_overlap(box, (-0.2 + h[0], -0.2 + h[1], 0.2 + h[2], 0.2 + h[3])),
                                 (kind, item, h))

    def test_camera_corridors_clear(self):
        # 1. promenade centreline band y in [-10.2, -8.2]
        centre = (-176.0, -10.2, 176.0, -8.2)
        for kind, item in _all_items(self.data):
            self.assertFalse(_overlap(_aabb(item), centre), (kind, item))
        # 2. camera lanes x=-55 / x=55 (|x-lane|<4 for y 4..140) + x=55 jog
        bands = [(-59.0, 4.0, -51.0, 140.0), (51.0, 4.0, 59.0, 140.0), (54.0, 65.0, 58.0, 76.0)]
        for kind, item in _all_items(self.data):
            box = _aabb(item)
            for band in bands:
                self.assertFalse(_overlap(box, band), (kind, item, band, box))
        # 3. bazaar camera corridor |y-65| < 1.8 for |x| < 62
        corridor = (-62.0, 65.0 - 1.8, 62.0, 65.0 + 1.8)
        for kind, item in _all_items(self.data):
            self.assertFalse(_overlap(_aabb(item), corridor), (kind, item, corridor))

    def test_promenade_water_edge_planters_clear_of_centreline(self):
        for item in self.data["planters"]:
            if item["zone"] != "promenade":
                continue
            x0, y0, x1, y1 = _aabb(item)
            self.assertLess(y1, -10.2)
            self.assertGreater(y0, -11.5)  # north of the kerb / shoreline


class _StubBatch:
    """Geometry-only stand-in for sets.Batch (no bpy)."""

    def __init__(self, name="stub"):
        self.name = name
        self.parts = {}

    def box(self, center, size, material, yaw=0.0):
        cx, cy, cz = center
        sx, sy, sz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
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
        for k in range(sides):
            a = rot + 2.0 * math.pi * k / sides
            vs.append((cx + r0 * math.cos(a), cy + r0 * math.sin(a), cz))
        if r1 > 1e-4:
            for k in range(sides):
                a = rot + 2.0 * math.pi * k / sides
                vs.append((cx + r1 * math.cos(a), cy + r1 * math.sin(a), cz + h))
        else:
            vs.append((cx, cy, cz + h))

    def signature(self):
        return {m: (len(vs), tuple(tuple(round(c, 5) for c in v) for v in vs))
                for m, (vs, fs) in self.parts.items()}


class TestTownKitPrefabs(unittest.TestCase):
    PM = {k: k for k in PM_KEYS}

    def _run(self, fn, seed, x=12.0, y=-7.0, z=0.045, yaw=90.0):
        b = _StubBatch()
        fn(b, self.PM, x, y, z, yaw, seed)
        return b

    def test_prefab_geometry_bounds_and_materials(self):
        cases = (
            ("planter_stone", town_kit.planter, 4, 1.16, 0.56, 0.70, 1.00),
            ("planter_terracotta", town_kit.planter, 5, 1.16, 0.56, 0.70, 1.00),
            ("dhara", town_kit.dhara, 0, 1.60, 0.94, 1.75, 2.05),
            ("bench", town_kit.bench, 0, 1.72, 0.64, 0.85, 1.20),
        )
        for name, fn, seed, w, d, zlo, zhi in cases:
            with self.subTest(name=name):
                b = self._run(fn, seed)
                self.assertTrue(b.parts, name)
                xs, ys, zs, tris = [], [], [], 0
                for mat_key, (vs, fs) in b.parts.items():
                    self.assertIn(mat_key, PM_KEYS, (name, mat_key))
                    self.assertTrue(vs and fs, (name, mat_key))
                    for v in vs:
                        self.assertEqual(len(v), 3)
                        self.assertTrue(all(math.isfinite(c) for c in v), (name, v))
                        xs.append(v[0])
                        ys.append(v[1])
                        zs.append(v[2])
                    for f in fs:
                        self.assertGreaterEqual(len(f), 3)
                        self.assertTrue(all(0 <= i < len(vs) for i in f), (name, f))
                        tris += len(f) - 2
                self.assertAlmostEqual(min(zs), 0.045, places=6, msg=name)
                self.assertTrue(zlo <= max(zs) <= zhi, (name, min(zs), max(zs)))
                # yaw=90 swaps local X/Y extents; placement stays centred on (12, -7)
                self.assertLessEqual(max(xs) - min(xs), d + 0.02, name)
                self.assertLessEqual(max(ys) - min(ys), w + 0.02, name)
                self.assertLess(abs((min(xs) + max(xs)) / 2.0 - 12.0), 0.15, name)
                self.assertLess(abs((min(ys) + max(ys)) / 2.0 + 7.0), 0.15, name)
                self.assertGreater(len(b.parts), 2, name)  # uses several palette keys
                self.assertLess(tris, 800, (name, tris))

    def test_prefab_deterministic_for_fixed_seed(self):
        for fn, seed in ((town_kit.planter, 4), (town_kit.planter, 5),
                         (town_kit.dhara, 7), (town_kit.bench, 3)):
            b1 = self._run(fn, seed)
            b2 = self._run(fn, seed)
            self.assertEqual(b1.signature(), b2.signature(), (fn.__name__, seed))
        # planter style parity: even = stone (uses moss_stone), odd = terracotta
        self.assertIn("moss_stone", self._run(town_kit.planter, 4).parts)
        self.assertIn("terracotta", self._run(town_kit.planter, 5).parts)
        self.assertNotEqual(self._run(town_kit.planter, 4).signature(),
                            self._run(town_kit.planter, 6).signature())

    def test_build_requires_bpy(self):
        orig = town_kit.bpy
        try:
            town_kit.bpy = None
            with self.assertRaises(RuntimeError):
                town_kit.build(PM=self.PM)
        finally:
            town_kit.bpy = orig


class _FakeMesh:
    def __init__(self, name):
        self.name = name
        self.users = 0


class _FakeObjects(list):
    def remove(self, ob, do_unlink=False):
        list.remove(self, ob)
        me = getattr(ob, "data", None)
        if me is not None and hasattr(me, "users"):
            me.users = max(0, me.users - 1)


class _FakeBpy:
    def __init__(self):
        self.data = type("Data", (), {})()
        self.data.objects = _FakeObjects()
        self.data.meshes = _FakeObjects()


class _FakeObj:
    def __init__(self, name, mesh):
        self.name = name
        self.type = "MESH"
        self.data = mesh
        mesh.users += 1
        self.tags = {}

    def __setitem__(self, k, v):
        self.tags[k] = v

    def __getitem__(self, k):
        return self.tags[k]


class TestTownKitBuildWithFakeBpy(unittest.TestCase):
    PM = {k: k for k in PM_KEYS}

    def test_build_idempotent_and_marks_craft_kit(self):
        fake_bpy = _FakeBpy()

        class FakeBatch:
            def __init__(self, name):
                self.name = name
                self.counts = {}

            def box(self, center, size, material, yaw=0.0):
                self.counts[material] = self.counts.get(material, 0) + 1

            def cone(self, center, r0, r1, h, material, sides=7, rot=0.0):
                self.counts[material] = self.counts.get(material, 0) + 1

            def build(self, shadows=True):
                obs = []
                for key in sorted(self.counts):
                    me = _FakeMesh(self.name)
                    fake_bpy.data.meshes.append(me)
                    ob = _FakeObj(self.name, me)
                    fake_bpy.data.objects.append(ob)
                    obs.append(ob)
                return obs

        orig_bpy, orig_batch = town_kit.bpy, town_kit.Batch
        try:
            town_kit.bpy, town_kit.Batch = fake_bpy, FakeBatch
            # pre-existing prefab + orphan mesh + unrelated object must be handled correctly
            fake_bpy.data.meshes.append(_FakeMesh("town_mod_orphan"))
            stale_me = _FakeMesh("town_mod_stale")
            fake_bpy.data.meshes.append(stale_me)
            stale = _FakeObj("town_mod_stale", stale_me)
            fake_bpy.data.objects.append(stale)
            keep_me = _FakeObj("keep_me", _FakeMesh("other_mesh"))
            fake_bpy.data.meshes.append(keep_me.data)
            fake_bpy.data.objects.append(keep_me)

            stats = town_kit.build(PM=self.PM)
            expected = town_kit.layout(0)
            self.assertEqual(stats["planters"], len(expected["planters"]))
            self.assertEqual(stats["dharas"], len(expected["dharas"]))
            self.assertEqual(stats["benches"], len(expected["benches"]))
            self.assertGreater(stats["objects"], 0)
            self.assertNotIn(stale, fake_bpy.data.objects)
            self.assertNotIn(stale_me, fake_bpy.data.meshes)
            self.assertEqual([m.name for m in fake_bpy.data.meshes].count("town_mod_orphan"), 0)
            self.assertIn(keep_me, fake_bpy.data.objects)
            mod_obs = [o for o in fake_bpy.data.objects if o.name.startswith("town_mod_")]
            self.assertEqual(len(mod_obs), stats["objects"])
            self.assertTrue(all(o.tags.get("craft_kit") is True for o in mod_obs))
            names = {o.name for o in mod_obs}
            self.assertTrue(any(n.startswith("town_mod_planters") for n in names))
            self.assertTrue(any(n.startswith("town_mod_dharas") for n in names))
            self.assertTrue(any(n.startswith("town_mod_benches") for n in names))

            n_obj, n_mesh = len(fake_bpy.data.objects), len(fake_bpy.data.meshes)
            stats2 = town_kit.build(rng=random.Random(5), PM=self.PM)
            self.assertEqual(stats2["planters"], stats["planters"])
            self.assertEqual(stats2["dharas"], stats["dharas"])
            self.assertEqual(stats2["benches"], stats["benches"])
            self.assertEqual(len(fake_bpy.data.objects), n_obj)
            self.assertEqual(len(fake_bpy.data.meshes), n_mesh)
            mod_obs2 = [o for o in fake_bpy.data.objects if o.name.startswith("town_mod_")]
            self.assertEqual(len(mod_obs2), stats2["objects"])
            self.assertIn(keep_me, fake_bpy.data.objects)
            for m in fake_bpy.data.meshes:
                if m.name.startswith("town_mod_"):
                    self.assertGreaterEqual(m.users, 1)
        finally:
            town_kit.bpy, town_kit.Batch = orig_bpy, orig_batch


if __name__ == "__main__":
    unittest.main()

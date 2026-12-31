"""Pure-python tests for phewa.town_variation (no Blender/bpy required)."""
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import town_variation as tv  # noqa: E402


class TestPureHelpers(unittest.TestCase):
    def test_hash01_deterministic_range_and_salt_spread(self):
        vals = []
        for i in range(400):
            a = tv.hash01(i, 0)
            self.assertEqual(a, tv.hash01(i, 0))
            self.assertTrue(0.0 <= a < 1.0, (i, a))
            vals.append(a)
        self.assertGreater(len(set(vals)), 350)
        self.assertLess(abs(sum(vals) / len(vals) - 0.5), 0.06)
        salt_vals = [tv.hash01(7, s) for s in range(50)]
        self.assertGreater(len(set(salt_vals)), 45)
        self.assertNotEqual(tv.hash01(7, 0), tv.hash01(7, 1))

    def test_pick_deterministic(self):
        opts = ("a", "b", "c", "d")
        picks = [tv.pick(s, opts) for s in range(200)]
        self.assertEqual(picks, [tv.pick(s, opts) for s in range(200)])
        self.assertTrue(set(picks) == set(opts))
        self.assertIsNone(tv.pick(1, ()))
        self.assertEqual(tv.pick(3, ["x"]), "x")

    def test_tint_rgb_bounds_center(self):
        for seed in range(300):
            r, g, b = tv.tint_rgb(seed)
            for v in (r, g, b):
                self.assertTrue(math.isfinite(v))
                self.assertTrue(0.88 <= v <= 1.13, (seed, v))
            self.assertTrue(0.92 <= g <= 1.08)
            self.assertNotAlmostEqual(r, b, places=6)
            self.assertAlmostEqual((r + b) / 2.0, g, places=9)
        rs = [tv.tint_rgb(s)[0] for s in range(200)]
        bs = [tv.tint_rgb(s)[2] for s in range(200)]
        gs = [tv.tint_rgb(s)[1] for s in range(200)]
        self.assertLess(abs(sum(gs) / len(gs) - 1.0), 0.01)
        self.assertGreater(max(rs) - min(rs), 0.10)
        self.assertLess(abs(sum(rs) / len(rs) - sum(bs) / len(bs)), 0.03)
        r, g, b = tv.tint_rgb(5, warm=0.02, bright=0.04)
        for v in (r, g, b):
            self.assertTrue(0.94 <= v <= 1.065)
        self.assertEqual(tv.tint_rgb(5), tv.tint_rgb(5))

    def test_is_variation_material_positive(self):
        for name in ("town_nbrick", "town_nslate", "town_ntile", "town_nstone",
                     "town_nwhite", "town_nochre", "town_nteal", "town_nrose", "town_nsand",
                     "town_ntimber", "town_ndark", "town_nwood",
                     "town_wood", "town_darkwood", "town_stone", "town_lightstone",
                     "town_pave", "town_kerb", "town_tin", "town_pot", "town_trunk",
                     "town_pkp_wood", "town_pkp_darkwood", "town_pkp_moss_stone",
                     "town_pkp_lightstone", "town_pkp_brick", "town_pkp_slate",
                     "town_pkp_terracotta", "town_pkp_tin", "town_pkp_metal_dark",
                     "town_ghat_pot"):
            self.assertTrue(tv.is_variation_material(name), name)

    def test_is_variation_material_negative_and_skip(self):
        for name in ("", None, "town_grass", "town_leaf", "town_leaf2", "town_sand",
                     "town_wetsand", "town_moss", "town_road", "town_soil",
                     "town_pkp_leaf_dark", "town_pkp_rope", "town_pkp_bark",
                     # skip rules override positive tokens
                     "phewa_masonry", "phewa_pbr_town_wood", "town_lake",
                     "town_shore_foam", "town_glint", "town_glint_2",
                     "town_sign_0", "town_pkp_sign_cream", "town_post_0",
                     "town_poster", "town_nwindow", "town_winlit", "town_ntile_winlit",
                     "town_lamp", "town_steam", "town_population", "town_pop_abc"):
            self.assertFalse(tv.is_variation_material(name), name)

    def test_apply_requires_bpy(self):
        if tv.bpy is None:
            with self.assertRaises(RuntimeError):
                tv.apply()


class _Sock:
    def __init__(self, name="", default=0.0):
        self.name = name
        self.default_value = default
        self.links = []
        self.is_linked = False


class _Link:
    def __init__(self, from_socket):
        self.from_socket = from_socket


class _SockColl:
    def __init__(self, specs):
        self._d = {n: _Sock(n, d) for n, d in specs}

    def __getitem__(self, k):
        if isinstance(k, int):
            return list(self._d.values())[k]
        return self._d[k]

    def values(self):
        return self._d.values()


class _Node:
    def __init__(self, ntype):
        self.type = ntype
        self.name = ntype
        self.blend_type = ""
        self.data_type = ""
        self.clamp = False
        if ntype == "BSDF_PRINCIPLED":
            self.inputs = _SockColl([("Base Color", (0.5, 0.4, 0.3, 1.0))])
            self.outputs = _SockColl([])
        elif ntype == "ShaderNodeRGB":
            self.inputs = _SockColl([])
            self.outputs = _SockColl([("Color", (0.2, 0.1, 0.1, 1.0))])
        elif ntype == "ShaderNodeObjectInfo":
            self.inputs = _SockColl([])
            self.outputs = _SockColl([("Random", 0.0)])
        elif ntype == "ShaderNodeMapRange":
            self.inputs = _SockColl([("Value", 0.0), ("From Min", 0.0), ("From Max", 1.0),
                                     ("To Min", 0.0), ("To Max", 1.0)])
            self.outputs = _SockColl([("Result", 0.0)])
        elif ntype == "ShaderNodeMix":
            self.inputs = _SockColl([(i, 0.0) for i in range(8)])
            self.outputs = _SockColl([(i, (0, 0, 0, 1)) for i in range(3)])
        elif ntype == "ShaderNodeHueSaturation":
            self.inputs = _SockColl([(n, 1.0) for n in
                                     ("Fac", "Hue", "Saturation", "Value", "Color")])
            self.outputs = _SockColl([("Color", (0, 0, 0, 1))])
        else:
            self.inputs = _SockColl([])
            self.outputs = _SockColl([])


class _Nodes(list):
    def new(self, ntype):
        n = _Node(ntype)
        self.append(n)
        return n


class _LinkMgr:
    def __init__(self, nt):
        self.nt = nt

    def new(self, a, b):
        for lk in list(b.links):
            self.remove(lk)
        b.links.append(_Link(a))
        b.is_linked = True

    def remove(self, lk):
        for n in self.nt.nodes:
            for s in list(n.inputs.values()) + list(n.outputs.values()):
                if lk in s.links:
                    s.links.remove(lk)
                    s.is_linked = bool(s.links)


class _NT:
    def __init__(self, linked=False):
        self.nodes = _Nodes()
        self.links = _LinkMgr(self)
        self.bsdf = self.nodes.new("BSDF_PRINCIPLED")
        if linked:
            src = self.nodes.new("ShaderNodeRGB")
            self.links.new(src.outputs[0], self.bsdf.inputs["Base Color"])


class _Mat(dict):
    def __init__(self, name, users=1, linked=False, principled=True):
        super().__init__()
        self.name = name
        self.users = users
        self.use_nodes = True
        self.node_tree = _NT(linked)
        if not principled:
            self.node_tree.bsdf.type = "EMISSION"


class _FakeData:
    def __init__(self, mats):
        self.materials = mats


class TestApplyWithFakeBpy(unittest.TestCase):
    def test_apply_wraps_preserves_link_and_is_idempotent(self):
        m1 = _Mat("town_nbrick", linked=True)
        m2 = _Mat("town_pkp_wood")
        m3 = _Mat("town_grass")
        m4 = _Mat("town_lake")
        m5 = _Mat("town_nslate", users=0)
        m6 = _Mat("town_tin", principled=False)
        old_bpy = tv.bpy
        tv.bpy = type("B", (), {"data": _FakeData([m1, m2, m3, m4, m5, m6])})()
        try:
            orig_src = m1.node_tree.bsdf.inputs["Base Color"].links[0].from_socket
            orig_nodes = len(m1.node_tree.nodes)
            st = tv.apply()
            self.assertEqual(st["materials"], 2)
            self.assertEqual(st["nodes"], 10)
            self.assertEqual(st["roles"], {"masonry": 1, "timber": 1})
            self.assertTrue(m1.get("craft_variation"))
            self.assertEqual(len(m1.node_tree.nodes), orig_nodes + 5)
            self.assertLessEqual(st["nodes"] / max(1, st["materials"]), 8)
            hs = m1.node_tree.nodes[-1]
            self.assertEqual(hs.type, "ShaderNodeHueSaturation")
            base = m1.node_tree.bsdf.inputs["Base Color"]
            self.assertTrue(base.is_linked)
            self.assertIs(base.links[0].from_socket, hs.outputs["Color"])
            # existing Base Color source still feeds the multiply Mix (never dropped)
            mul = [n for n in m1.node_tree.nodes
                   if n.type == "ShaderNodeMix" and n.blend_type == "MULTIPLY"][0]
            self.assertIs(mul.inputs[6].links[0].from_socket, orig_src)
            for m in (m3, m4, m5, m6):
                self.assertFalse(m.get("craft_variation"))
            st2 = tv.apply()
            self.assertEqual(st2, {"materials": 0, "nodes": 0, "roles": {}})
            self.assertEqual(len(m1.node_tree.nodes), orig_nodes + 5)
        finally:
            tv.bpy = old_bpy


if __name__ == "__main__":
    unittest.main()

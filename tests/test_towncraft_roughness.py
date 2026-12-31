"""Pure-python tests for phewa.town_roughness (no Blender/bpy required)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import town_roughness as tr  # noqa: E402


class TestClassMapping(unittest.TestCase):
    def test_positive_classes(self):
        cases = {
            "town_nbrick": "masonry", "town_brick_wall": "masonry", "town_nwhite": "masonry",
            "town_nochre": "masonry", "town_nteal": "masonry", "town_nrose": "masonry",
            "town_nsand": "masonry", "town_plaster": "masonry",
            "town_stone": "stone", "town_lightstone": "stone", "town_nstone": "stone",
            "town_pave": "stone", "town_kerb": "stone", "town_concrete": "stone",
            "town_wood": "wood", "town_darkwood": "wood", "town_ntimber": "wood",
            "town_trunk": "wood", "town_nwood": "wood", "town_ndark": "wood",
            "pkp_wood": "wood", "pkp_darkwood": "wood", "pkp_bark": "wood",
            "town_nmetal": "metal", "town_tin": "metal", "town_gold": "metal",
            "pkp_metal_dark": "metal", "pkp_iron_gate": "metal", "town_kettle": "metal",
            "town_road": "ground", "town_asphalt": "ground", "town_gravel": "ground",
            "town_sand": "ground", "town_wetsand": "ground", "town_soil": "ground",
            "town_roof_tin": "roof", "town_nslate": "roof", "town_ntile": "roof",
            "town_terracotta": "roof", "pkp_slate": "roof", "pkp_tile": "roof",
        }
        for name, cls in cases.items():
            self.assertEqual(tr.roughness_material_class(name), cls, name)
            self.assertIn(cls, tr.CLASSES)

    def test_negative_and_skipped(self):
        for name in (None, "", "   ", 0):
            self.assertIsNone(tr.roughness_material_class(name))
        skipped = (
            "phewa_rain", "PHEWA_Mist", "town_lake", "town_shore_foam",
            "town_glint", "town_glint_01", "window_warm", "town_winlit_0", "town_nwin",
            "town_nwinnight", "town_lamp", "lampglow", "town_glow", "bulb_warm",
            "town_steam", "pkp_population", "town_sign_0", "town_post_0", "poster_a",
            "signpost", "town_glass", "town_leaf", "town_leaf2", "pine", "town_grass",
            "town_ghat_moss", "pkp_moss_stone", "reed", "lotus_pad", "willow_a",
            "flower_y", "marigold", "pkp_mari1", "town_nshut_teal", "town_puddle",
            "town_nred", "town_nblue", "town_ngreen", "town_hill", "town_tactile",
            "unknown_material",
        )
        for name in skipped:
            self.assertIsNone(tr.roughness_material_class(name), name)

    def test_deterministic(self):
        names = ("town_stone", "town_wood", "town_lake", "town_tin", "town_grass")
        a = [tr.roughness_material_class(n) for n in names]
        b = [tr.roughness_material_class(n) for n in names]
        self.assertEqual(a, b)


class TestFactor(unittest.TestCase):
    def test_bounds_and_endpoints(self):
        self.assertAlmostEqual(tr.roughness_factor(0.0, 0.16), 1.0 - 0.08)
        self.assertAlmostEqual(tr.roughness_factor(1.0, 0.16), 1.16)
        for amp in (0.0, 0.12, 0.16, 0.5, 2.0, -1.0):
            for k in range(21):
                n = k / 20.0
                f = tr.roughness_factor(n, amp)
                self.assertEqual(f, tr.roughness_factor(n, amp))
                self.assertGreaterEqual(f, 0.6)
                self.assertLessEqual(f, 1.8)
        # previous model (out of range) clamps to endpoints
        self.assertEqual(tr.roughness_factor(-5.0, 0.16), tr.roughness_factor(0.0, 0.16))
        self.assertEqual(tr.roughness_factor(5.0, 0.16), tr.roughness_factor(1.0, 0.16))
        self.assertEqual(tr.roughness_factor(0.5, 0.0), 1.0)

    def test_monotonic(self):
        for amp in (0.0, 0.08, 0.12, 0.16, 0.4):
            prev = tr.roughness_factor(0.0, amp)
            for k in range(1, 101):
                cur = tr.roughness_factor(k / 100.0, amp)
                self.assertGreaterEqual(cur, prev)
                prev = cur

    def test_params_and_node_budget(self):
        for cls in tr.CLASSES:
            scale, amp = tr.ROUGH_PARAMS[cls]
            self.assertGreater(scale, 0.0)
            self.assertTrue(0.0 < amp <= 0.4)
            self.assertLessEqual(tr.ROUGH_NODES_PER_MATERIAL, 8)
        lo, hi = tr.ROUGH_NOISE_RANGE
        self.assertTrue(0.0 < lo < hi < 1.0)
        self.assertEqual(tr.ROUGH_MIN, 0.02)
        self.assertEqual(tr.ROUGH_MAX, 1.0)


class TestApplyGuard(unittest.TestCase):
    def test_apply_without_bpy_raises(self):
        if tr.bpy is not None:
            self.skipTest("bpy present; guard only applies without Blender")
        with self.assertRaises(RuntimeError):
            tr.apply()


# ------------------------------------------------------------------ minimal fake bpy for apply()
class _Sock:
    def __init__(self, default=0.0):
        self.default_value = default
        self.links = []

    @property
    def is_linked(self):
        return bool(self.links)


class _In:
    def __init__(self, d):
        self._d = d

    def __getitem__(self, k):
        return self._d[k]

    def __setitem__(self, k, v):
        self._d[k] = v


class _Node:
    def __init__(self, ntype, inputs, outputs):
        self.type = ntype
        self.inputs = _In(inputs)
        self.outputs = _In(outputs)
        for s in (outputs.values() if isinstance(outputs, dict) else outputs):
            if isinstance(s, _Sock):
                s.node = self
        self.operation = None
        self.use_clamp = False
        self.clamp = False


class _Nodes(list):
    def new(self, idname):
        if idname == "ShaderNodeTexCoord":
            n = _Node("TEX_COORD", {}, {"Object": _Sock(), "UV": _Sock(), "Generated": _Sock()})
        elif idname == "ShaderNodeTexNoise":
            n = _Node("TEX_NOISE", {k: _Sock() for k in
                                    ("Vector", "Scale", "Detail", "Roughness", "Distortion")},
                      {"Fac": _Sock()})
        elif idname == "ShaderNodeMapRange":
            n = _Node("MAP_RANGE", {k: _Sock() for k in
                                    ("Value", "From Min", "From Max", "To Min", "To Max")},
                      {"Result": _Sock()})
        elif idname == "ShaderNodeMath":
            n = _Node("MATH", [_Sock(), _Sock(), _Sock()], [_Sock()])
        else:
            raise AssertionError(idname)
        self.append(n)
        return n


class _Link:
    def __init__(self, a, b):
        self.from_socket = a
        self.to_socket = b


class _Links(list):
    def new(self, a, b):
        lk = _Link(a, b)
        a.links.append(lk)
        b.links.append(lk)
        self.append(lk)
        return lk

    def remove(self, lk):
        lk.from_socket.links.remove(lk)
        lk.to_socket.links.remove(lk)
        list.remove(self, lk)


class _Tree:
    def __init__(self):
        self.nodes = _Nodes()
        self.links = _Links()


class _Mat(dict):
    def __init__(self, name, rough=0.8, users=1, linked=False):
        super().__init__()
        self.name = name
        self.users = users
        self.use_nodes = True
        self.node_tree = _Tree()
        nt = self.node_tree
        self.bsdf = _Node("BSDF_PRINCIPLED", {"Roughness": _Sock(rough), "Base Color": _Sock()}, {})
        nt.nodes.append(self.bsdf)
        self.old_src = None
        if linked:
            old = _Node("TEX_IMAGE", {}, {"Color": _Sock(0.7)})
            nt.nodes.append(old)
            self.old_src = old.outputs["Color"]
            nt.links.new(self.old_src, self.bsdf.inputs["Roughness"])


class _Data:
    def __init__(self, mats):
        self.materials = mats


class _FakeBpy:
    def __init__(self, mats):
        self.data = _Data(mats)


class TestApplyFake(unittest.TestCase):
    def _run(self, mats):
        from unittest import mock
        fake = _FakeBpy(mats)
        with mock.patch.object(tr, "bpy", fake):
            return tr.apply()

    def test_apply_default_roughness_and_idempotent(self):
        stone = _Mat("town_stone", rough=0.88)
        wood = _Mat("town_wood", rough=0.72, linked=True)
        unused = _Mat("town_wood_dead", rough=0.7, users=0)
        skipped = _Mat("town_lake", rough=0.05)
        window = _Mat("window_warm", rough=0.6)
        mats = [stone, wood, unused, skipped, window]
        stats = self._run(mats)
        self.assertEqual(stats, {"materials": 2, "classes": {"stone": 1, "wood": 1}, "nodes": 10})
        self.assertTrue(stone.get("craft_roughness"))
        self.assertTrue(wood.get("craft_roughness"))
        self.assertIsNone(unused.get("craft_roughness"))
        self.assertIsNone(skipped.get("craft_roughness"))
        self.assertIsNone(window.get("craft_roughness"))
        self.assertEqual(len(unused.node_tree.nodes), 1)
        for m, cls, old_val in ((stone, "stone", 0.88), (wood, "wood", 0.72)):
            nt = m.node_tree
            rs = m.bsdf.inputs["Roughness"]
            self.assertTrue(rs.is_linked)
            mx = rs.links[0].from_socket
            mx_node = mx.node
            self.assertEqual(mx_node.operation, "MAXIMUM")
            self.assertEqual(mx_node.inputs[1].default_value, tr.ROUGH_MIN)
            self.assertTrue(mx_node.use_clamp)
            mul_sock = mx_node.inputs[0].links[0].from_socket
            mul_node = mul_sock.node
            self.assertEqual(mul_node.operation, "MULTIPLY")
            self.assertTrue(mul_node.use_clamp)
            # MapRange node sits on factor input of MULTIPLY
            mr_node = mul_node.inputs[1].links[0].from_socket.node
            self.assertEqual(mr_node.type, "MAP_RANGE")
            scale, amp = tr.ROUGH_PARAMS[cls]
            self.assertAlmostEqual(mr_node.inputs["To Min"].default_value, tr.roughness_factor(0.0, amp))
            self.assertAlmostEqual(mr_node.inputs["To Max"].default_value, tr.roughness_factor(1.0, amp))
            self.assertEqual(mr_node.inputs["From Min"].default_value, tr.ROUGH_NOISE_RANGE[0])
            self.assertEqual(mr_node.inputs["From Max"].default_value, tr.ROUGH_NOISE_RANGE[1])
            noise = mr_node.inputs["Value"].links[0].from_socket.node
            self.assertEqual(noise.type, "TEX_NOISE")
            self.assertAlmostEqual(noise.inputs["Scale"].default_value, scale)
            tc = noise.inputs["Vector"].links[0].from_socket.node
            self.assertEqual(tc.type, "TEX_COORD")
        # default roughness multiplied as constant
        mul_s = next(n for n in stone.node_tree.nodes if n.type == "MATH" and n.operation == "MULTIPLY")
        self.assertFalse(mul_s.inputs[0].is_linked)
        self.assertAlmostEqual(mul_s.inputs[0].default_value, 0.88)
        # linked roughness chain preserved and wrapped
        mul_w = next(n for n in wood.node_tree.nodes if n.type == "MATH" and n.operation == "MULTIPLY")
        self.assertTrue(mul_w.inputs[0].is_linked)
        self.assertIs(mul_w.inputs[0].links[0].from_socket, wood.old_src)
        self.assertEqual(len(wood.old_src.links), 1)
        # second call is a no-op
        before = (len(stone.node_tree.nodes), len(wood.node_tree.nodes))
        stats2 = self._run(mats)
        self.assertEqual(stats2, {"materials": 0, "classes": {}, "nodes": 0})
        self.assertEqual((len(stone.node_tree.nodes), len(wood.node_tree.nodes)), before)


if __name__ == "__main__":
    unittest.main()

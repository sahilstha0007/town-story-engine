"""Pure self-check for phewa.mountain_clouds (no real bpy; fake-bpy build idempotency).

    python3 -m unittest tests.test_mountain_clouds
"""
import math
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import mountain_clouds as mc  # noqa: E402


# ------------------------------------------------------------------ fake bpy (minimal surface used by build)


class _Sock:
    def __init__(self):
        self.default_value = None
        self.links = []


class _Sockets(dict):
    def __getitem__(self, k):
        if k not in self:
            self[k] = _Sock()
        return dict.__getitem__(self, k)


class _Node:
    def __init__(self, kind):
        self.type = kind
        self.inputs = _Sockets()
        self.outputs = _Sockets()
        self.operation = ""
        self.use_clamp = False
        self.clamp = False


class _Nodes(list):
    def new(self, kind):
        n = _Node(kind)
        self.append(n)
        return n

    def remove(self, n):
        if n in self:
            list.remove(self, n)


class _Links:
    def new(self, a, b):
        return object()


class _NodeTree:
    def __init__(self):
        self.nodes = _Nodes()
        self.links = _Links()


class _Mat(dict):
    def __init__(self, name):
        super().__init__()
        self.name = name
        self.use_nodes = False
        self.node_tree = _NodeTree()
        self.use_backface_culling = True


class _UvData:
    def __init__(self):
        self.uv = []

    def foreach_set(self, key, vals):
        if key == "uv":
            self.uv = list(vals)


class _UvLayer:
    def __init__(self, name):
        self.name = name
        self.data = _UvData()


class _UvLayers(list):
    def new(self, name="UVMap"):
        u = _UvLayer(name)
        self.append(u)
        return u


class _Mesh:
    def __init__(self, name):
        self.name = name
        self.users = 0
        self.verts = []
        self.edges = []
        self.faces = []
        self.materials = []
        self.uv_layers = _UvLayers()

    def from_pydata(self, verts, edges, faces):
        self.verts = list(verts)
        self.edges = list(edges)
        self.faces = list(faces)

    def update(self):
        pass


class _Obj:
    def __init__(self, name, data):
        self.name = name
        self.data = data
        self.location = (0.0, 0.0, 0.0)
        self.rotation_euler = (0.0, 0.0, 0.0)
        self.visible_shadow = True
        self.visible_diffuse = True
        self.visible_glossy = True
        data.users += 1


class _Objs(list):
    def new(self, name, data):
        return _Obj(name, data)

    def link(self, ob):
        if ob not in self:
            self.append(ob)

    def remove(self, ob, do_unlink=False):
        if ob in self:
            list.remove(self, ob)
            if getattr(ob, "data", None) is not None:
                ob.data.users = max(0, ob.data.users - 1)


class _Meshes(list):
    def new(self, name):
        me = _Mesh(name)
        self.append(me)
        return me

    def remove(self, me):
        if me in self:
            list.remove(self, me)


class _Mats(list):
    def new(self, name):
        m = _Mat(name)
        self.append(m)
        return m

    def remove(self, m, do_unlink=False):
        if m in self:
            list.remove(self, m)


class _FakeBpy:
    def __init__(self):
        self.data = type("D", (), {})()
        self.data.objects = _Objs()
        self.data.meshes = _Meshes()
        self.data.materials = _Mats()
        self.context = type("C", (), {})()
        self.context.scene = type("S", (), {})()
        self.context.scene.collection = type("Coll", (), {})()
        self.context.scene.collection.objects = self.data.objects


# ------------------------------------------------------------------ pure layout tests


class TestLayout(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(mc.layout(), mc.layout())
        self.assertEqual(mc.layout(7), mc.layout(7))
        self.assertIsNot(mc.layout(7), mc.layout(7))

    def test_seed_varies_placement(self):
        a, b = mc.layout(0), mc.layout(1)
        self.assertNotEqual([c["center"] for c in a], [c["center"] for c in b])
        self.assertEqual([c["name"] for c in a], [c["name"] for c in b])
        self.assertEqual([c["kind"] for c in a], [c["kind"] for c in b])
        for c0, c1 in zip(a, b):
            for v0, v1 in zip(c0["center"], c1["center"]):
                self.assertLess(abs(v1 - v0), 150.0)

    def test_shape_counts_kinds_names(self):
        L = mc.layout()
        self.assertTrue(6 <= len(L) <= 9, len(L))
        kinds = {c["kind"] for c in L}
        self.assertEqual(kinds, {"summit_wisp", "slope_veil", "valley_mist"})
        names = [c["name"] for c in L]
        self.assertEqual(len(names), len(set(names)))
        allowed_colors = {"#f3d2c0", "#b9b8d8", "#dba98c"}
        for c in L:
            for k in ("name", "kind", "center", "width", "height", "yaw", "alpha", "color", "seed"):
                self.assertIn(k, c)
            self.assertTrue(c["name"].startswith(mc.PREFIX))
            self.assertEqual(len(c["center"]), 3)
            self.assertGreater(c["width"], 0.0)
            self.assertGreater(c["height"], 0.0)
            self.assertIn(c["color"], allowed_colors)
            self.assertEqual(c["color"], mc.COLORS[c["kind"]])
            self.assertEqual(c["seed"], 0)

    def test_bounds_and_alpha(self):
        for seed in range(12):
            for c in mc.layout(seed):
                x, y, z = c["center"]
                self.assertGreaterEqual(x, -3400.0)
                self.assertLessEqual(x, 1400.0)
                self.assertGreaterEqual(y, -4300.0)
                self.assertLessEqual(y, -900.0)
                self.assertGreaterEqual(z, 60.0)
                self.assertLessEqual(z, 1700.0)
                # card extents also stay inside the x range (soft veil never clips an edge)
                self.assertGreaterEqual(x - c["width"] * 0.5, -3400.0 - 1e-6)
                self.assertLessEqual(x + c["width"] * 0.5, 1400.0 + 1e-6)
                self.assertGreaterEqual(c["alpha"], 0.08)
                self.assertLessEqual(c["alpha"], 0.36)
                self.assertGreaterEqual(c["yaw"], -20.0)
                self.assertLessEqual(c["yaw"], 20.0)
                if c["kind"] == "summit_wisp":
                    self.assertGreaterEqual(c["alpha"], 0.10)
                    self.assertLessEqual(c["alpha"], 0.22)
                elif c["kind"] == "valley_mist":
                    self.assertGreaterEqual(c["alpha"], 0.18)
                    self.assertLessEqual(c["alpha"], 0.34)
                    self.assertGreaterEqual(y, -1700.0)
                    self.assertLessEqual(y, -1100.0)
                    self.assertGreaterEqual(z, 120.0)
                    self.assertLessEqual(z, 260.0)
                elif c["kind"] == "slope_veil":
                    self.assertGreaterEqual(z, 300.0)
                    self.assertLessEqual(z, 750.0)

    def test_summit_keepout(self):
        summit = mc.SUMMIT
        for seed in range(20):
            for c in mc.layout(seed):
                if c["kind"] != "summit_wisp":
                    continue
                sep = mc.angular_sep_deg(c["center"])
                self.assertGreaterEqual(sep, 6.0, "%s seed %d only %.2f deg from summit"
                                        % (c["name"], seed, sep))
                x, _, z = c["center"]
                self.assertTrue(abs(x - summit[0]) >= 500.0 or z >= summit[2],
                                "%s not offset laterally or above crest" % c["name"])

    def test_slope_veils_clear_peak_face(self):
        for seed in range(8):
            for c in mc.layout(seed):
                if c["kind"] == "slope_veil":
                    self.assertGreater(mc.angular_sep_deg(c["center"]), 12.0)


# ------------------------------------------------------------------ build guard + fake-bpy build


class TestBuild(unittest.TestCase):
    def test_raises_without_bpy(self):
        with mock.patch.object(mc, "bpy", None):
            with self.assertRaises(RuntimeError):
                mc.build()

    def test_fake_bpy_build_idempotent(self):
        fake = _FakeBpy()
        with mock.patch.object(mc, "bpy", fake):
            first = mc.build()
            cards = mc.layout()
            self.assertEqual(len(first), len(cards))
            self.assertLessEqual(len(fake.data.materials), 4)
            self.assertEqual(len(fake.data.materials), len({c["kind"] for c in cards}))
            names = [o.name for o in first]
            self.assertEqual(len(names), len(set(names)))
            for ob, spec in zip(first, cards):
                self.assertEqual(ob.name, spec["name"])
                self.assertTrue(ob.name.startswith(mc.PREFIX))
                me = ob.data
                self.assertLessEqual(len(me.verts), 100)
                self.assertEqual(len(me.faces), 8)
                self.assertEqual(len(me.uv_layers[0].data.uv), len(me.faces) * 4 * 2)
                self.assertEqual(len(me.materials), 1)
                self.assertEqual(tuple(ob.location), spec["center"])
                self.assertAlmostEqual(ob.rotation_euler[2], math.radians(spec["yaw"]), places=6)
                self.assertFalse(ob.visible_shadow)
                self.assertFalse(ob.visible_diffuse)
                self.assertFalse(ob.visible_glossy)
            for m in fake.data.materials:
                self.assertTrue(m.name.startswith(mc.PREFIX))
                self.assertEqual(m.surface_render_method, "BLENDED")
                self.assertFalse(m.use_backface_culling)
                self.assertTrue(m["no_haze"])
                self.assertTrue(m["craft_clouds"])
                kinds = {n.type for n in m.node_tree.nodes}
                for k in ("ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeMixShader",
                          "ShaderNodeTexNoise", "ShaderNodeMapping"):
                    self.assertIn(k, kinds)
                noise = [n for n in m.node_tree.nodes if n.type == "ShaderNodeTexNoise"][0]
                self.assertGreaterEqual(noise.inputs["Detail"].default_value, 3.0)
                self.assertLessEqual(noise.inputs["Detail"].default_value, 4.0)
            # second build replaces everything in place
            first_ref = first[0]
            second = mc.build()
            self.assertEqual(len(second), len(cards))
            self.assertEqual(len(fake.data.objects), len(cards))
            self.assertEqual(len(fake.data.meshes), len(cards))
            self.assertEqual(len(fake.data.materials), len({c["kind"] for c in cards}))
            self.assertNotIn(first_ref, fake.data.objects)
            self.assertEqual([o.name for o in second], names)


if __name__ == "__main__":
    unittest.main()

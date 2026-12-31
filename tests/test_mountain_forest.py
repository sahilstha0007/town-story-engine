"""Pure-python tests for phewa.mountain_forest (layout, bounds, vertex budget, fake-bpy build)."""
import math
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import mountain_forest as mf  # noqa: E402


def _bands():
    bands, crest_h, crest_y, band_z, x0, x1 = mf._geometry()
    return (mf._pick_band(bands, "mid"), mf._pick_band(bands, "far"),
            crest_h, crest_y, band_z, x0, x1)


class TestLayout(unittest.TestCase):
    def test_deterministic_same_seed(self):
        self.assertEqual(mf.tree_layout(0), mf.tree_layout(0))
        self.assertEqual(mf.tree_layout(7), mf.tree_layout(7))

    def test_seed_varies(self):
        a = mf.tree_layout(0)
        b = mf.tree_layout(1)
        self.assertNotEqual(a, b)
        pa = {(t[0], t[1]) for t in a}
        pb = {(t[0], t[1]) for t in b}
        self.assertLess(len(pa & pb), 0.1 * min(len(pa), len(pb)))

    def test_count_and_vertex_budget(self):
        for seed in range(6):
            lay = mf.tree_layout(seed)
            self.assertGreaterEqual(len(lay), 450, seed)
            self.assertLessEqual(len(lay), 800, seed)
            v, t = mf.geometry_counts(lay)
            self.assertEqual(v, len(lay) * mf.VERTS_PER_TREE)
            self.assertEqual(t, len(lay) * mf.TRIS_PER_TREE)
            self.assertLessEqual(v, 12000, f"seed {seed}: {v} verts over 12k")
            self.assertEqual(mf.VERTS_PER_TREE, 12)
            self.assertEqual(mf.TRIS_PER_TREE, 16)

    def test_bounds_fields_and_surface(self):
        mid, far, crest_h, crest_y, band_z, x0, x1 = _bands()
        self.assertIsNotNone(mid)
        self.assertIsNotNone(far)
        lay = mf.tree_layout(0)
        y_lo = min(mid["crest_y"], far["crest_y"]) - 30.0
        y_hi = max(b["front_y"] + 0.45 * (b["crest_y"] - b["front_y"])
                   for b in (mid, far)) + 30.0
        n_mid = n_far = n_ridge = 0
        for t in lay:
            self.assertEqual(len(t), 7)
            x, y, z, h, r, var, sd = t
            for v in (x, y, z, h, r):
                self.assertTrue(math.isfinite(v))
            self.assertGreaterEqual(x, x0)
            self.assertLessEqual(x, x1)
            self.assertGreaterEqual(x, mf.X_LO)
            self.assertLessEqual(x, mf.X_HI)
            self.assertGreaterEqual(y, y_lo)
            self.assertLessEqual(y, y_hi)
            self.assertGreater(z, 0.0)
            ch = max(crest_h(x, mid), crest_h(x, far))
            self.assertLessEqual(z, ch + 4.01, (x, y, z, ch))
            rm = abs(z - band_z(x, y, mid))
            rf = abs(z - band_z(x, y, far))
            self.assertLessEqual(min(rm, rf), 0.01, (x, y, z))
            if rm < rf:
                n_mid += 1
            else:
                n_far += 1
            if min(abs(y - crest_y(x, mid)), abs(y - crest_y(x, far))) <= 22.0:
                n_ridge += 1
            self.assertGreaterEqual(h, 7.0)
            self.assertLessEqual(h, 18.0)
            self.assertGreaterEqual(r, 2.5)
            self.assertLessEqual(r, 5.5)
            self.assertIn(var, (0, 1))
            self.assertIsInstance(sd, int)
        self.assertGreater(n_mid, 150, "too few trees on mid band")
        self.assertGreater(n_far, 150, "too few trees on far band")
        self.assertGreater(n_ridge, 100, "no treeline along crests")

    def test_variants_and_clustering(self):
        lay = mf.tree_layout(0)
        variants = [t[5] for t in lay]
        self.assertGreater(variants.count(0), 100)
        self.assertGreater(variants.count(1), 100)
        pts = [(t[0], t[1]) for t in lay]
        near = 0
        for i, (x, y) in enumerate(pts):
            if any(abs(x - px) <= 80.0 and abs(y - py) <= 80.0
                   for j, (px, py) in enumerate(pts) if j != i):
                near += 1
        self.assertGreater(near / len(pts), 0.75, "trees do not read as clusters/groves")


class TestBuildGuard(unittest.TestCase):
    def test_build_requires_bpy(self):
        with mock.patch.object(mf, "bpy", None):
            with self.assertRaises(RuntimeError):
                mf.build()

    def test_fake_bpy_build_and_idempotency(self):
        fake = _FakeBpy()
        with mock.patch.object(mf, "bpy", fake):
            objs = mf.build()
            self.assertEqual(len(objs), 1)
            ob = objs[0]
            self.assertEqual(ob.name, mf.OBJECT_NAME)
            self.assertFalse(ob.visible_shadow)
            me = ob.data
            n = len(mf.tree_layout(0))
            self.assertEqual(len(me.verts), n * mf.VERTS_PER_TREE)
            self.assertEqual(len(me.polygons), n * mf.TREE_TIERS * (mf.TREE_SIDES + 1))
            self.assertLessEqual(len(me.verts), 12000)
            self.assertEqual(len(me.materials), 2)
            self.assertEqual({p.material_index for p in me.polygons}, {0, 1})
            self.assertTrue(all(p.use_smooth is False for p in me.polygons))
            self.assertEqual(len(fake.data.objects), 1)
            self.assertEqual(len(fake.data.meshes), 1)
            self.assertEqual(len(fake.data.materials), 2)
            names0 = {m.name for m in fake.data.materials}
            for m in me.materials:
                self.assertTrue(m.use_nodes)
                self.assertNotIn("no_haze", m)
                types = [nd.type for nd in m.node_tree.nodes]
                self.assertIn("BSDF_PRINCIPLED", types)
                self.assertIn("TEX_NOISE", types)
                self.assertNotIn("EMISSION", types)
                b = next(nd for nd in m.node_tree.nodes if nd.type == "BSDF_PRINCIPLED")
                self.assertGreaterEqual(b.inputs["Roughness"].default_value, 0.9)
                self.assertGreaterEqual(len(m.node_tree.links), 3)

            objs2 = mf.build()
            self.assertEqual(len(objs2), 1)
            self.assertIsNot(objs2[0], ob)
            self.assertEqual(len(fake.data.objects), 1)
            self.assertEqual(len(fake.data.meshes), 1)
            self.assertEqual(len(fake.data.materials), 2)
            self.assertEqual({m.name for m in fake.data.materials}, names0)
            self.assertEqual(len(objs2[0].data.verts), len(me.verts))


# ------------------------------------------------------------------ tiny fake bpy

class _Socket:
    def __init__(self):
        self.default_value = None


class _Inputs(dict):
    def __init__(self, names):
        super().__init__((n, _Socket()) for n in names)


_NODE_TYPES = {
    "ShaderNodeBsdfPrincipled": "BSDF_PRINCIPLED",
    "ShaderNodeOutputMaterial": "OUTPUT_MATERIAL",
    "ShaderNodeNewGeometry": "NEW_GEOMETRY",
    "ShaderNodeTexNoise": "TEX_NOISE",
    "ShaderNodeValToRGB": "VALTORGB",
}


class _Node:
    def __init__(self, typ):
        self.type = _NODE_TYPES.get(typ, typ)
        self.name = typ
        if typ == "ShaderNodeBsdfPrincipled":
            self.inputs = _Inputs(["Base Color", "Roughness", "Specular IOR Level"])
            self.outputs = _Inputs(["BSDF"])
        elif typ == "ShaderNodeOutputMaterial":
            self.inputs = _Inputs(["Surface"])
            self.outputs = _Inputs([])
        elif typ == "ShaderNodeNewGeometry":
            self.inputs = _Inputs([])
            self.outputs = _Inputs(["Position"])
        elif typ == "ShaderNodeTexNoise":
            self.inputs = _Inputs(["Vector", "Scale", "Detail", "Roughness", "Distortion"])
            self.outputs = _Inputs(["Fac"])
        elif typ == "ShaderNodeValToRGB":
            self.inputs = _Inputs(["Fac"])
            self.outputs = _Inputs(["Color"])
            self.color_ramp = _Ramp()
        else:
            self.inputs = _Inputs([])
            self.outputs = _Inputs([])


class _Ramp:
    def __init__(self):
        self.elements = [_Elem(), _Elem()]


class _Elem:
    def __init__(self):
        self.position = 0.0
        self.color = (0.0, 0.0, 0.0, 1.0)


class _Nodes(list):
    def new(self, typ):
        n = _Node(typ)
        self.append(n)
        return n


class _Links(list):
    def new(self, a, b):
        self.append((a, b))
        return a


class _Tree:
    def __init__(self):
        self.nodes = _Nodes([_Node("ShaderNodeBsdfPrincipled"), _Node("ShaderNodeOutputMaterial")])
        self.links = _Links()


class _Mat(dict):
    def __init__(self, name):
        super().__init__()
        self.name = name
        self.users = 0
        self.use_nodes = True
        self.node_tree = _Tree()


class _Poly:
    def __init__(self):
        self.material_index = 0
        self.use_smooth = False


class _SlotList(list):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner

    def append(self, mat):
        super().append(mat)
        mat.users += 1


class _Mesh:
    def __init__(self, name):
        self.name = name
        self.users = 0
        self.verts = []
        self.faces = []
        self.polygons = []
        self.materials = _SlotList(self)

    def from_pydata(self, verts, edges, faces):
        self.verts = list(verts)
        self.faces = list(faces)
        self.polygons = [_Poly() for _ in faces]

    def update(self):
        pass


class _Object:
    def __init__(self, name, data):
        self.name = name
        self.data = data
        self.type = "MESH"
        self.visible_shadow = True
        self.parent = None


class _NamedColl(list):
    def get(self, name):
        for it in self:
            if it.name == name:
                return it
        return None


class _Objects(_NamedColl):
    def new(self, name, data):
        ob = _Object(name, data)
        if data is not None:
            data.users = getattr(data, "users", 0) + 1
        self.append(ob)
        return ob

    def remove(self, ob, do_unlink=False):
        for i, o in enumerate(self):
            if o is ob:
                del self[i]
                break
        if ob.data is not None and hasattr(ob.data, "users"):
            ob.data.users = max(0, ob.data.users - 1)


class _Meshes(_NamedColl):
    def new(self, name):
        me = _Mesh(name)
        self.append(me)
        return me

    def remove(self, me):
        for i, m in enumerate(self):
            if m is me:
                del self[i]
                break
        for mat in me.materials:
            mat.users = max(0, mat.users - 1)


class _Materials(_NamedColl):
    def new(self, name):
        mat = _Mat(name)
        self.append(mat)
        return mat

    def remove(self, mat):
        for i, m in enumerate(self):
            if m is mat:
                del self[i]
                break


class _FakeBpy:
    def __init__(self):
        self.data = type("Data", (), {})()
        self.data.objects = _Objects()
        self.data.meshes = _Meshes()
        self.data.materials = _Materials()
        linked = []
        coll = type("Coll", (), {"objects": type("Objs", (), {"link": staticmethod(linked.append)})()})()
        self.context = type("Ctx", (), {"scene": type("Scene", (), {"collection": coll})()})()
        self.linked = linked


if __name__ == "__main__":
    unittest.main()

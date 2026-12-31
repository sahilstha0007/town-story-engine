"""Pure-Python self-check for bounce/render/setlib/himalaya_hills.py (no Blender needed).

    python3 -m unittest tests.test_mountain_hills

Uses a tiny in-process bpy/node-tree stub to exercise the material builders, mesh builders and
build() contract (node/vertex budgets, object names, determinism) without importing Blender.
"""
import math
import os
import sys
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

import himalaya_hills as H  # noqa: E402


# ------------------------------------------------------------------ minimal bpy / node-tree stub

_NODE_TYPES = {
    "ShaderNodeBsdfPrincipled": "BSDF_PRINCIPLED",
    "ShaderNodeOutputMaterial": "OUTPUT_MATERIAL",
    "ShaderNodeEmission": "EMISSION",
    "ShaderNodeTexImage": "TEX_IMAGE",
    "ShaderNodeTexNoise": "TEX_NOISE",
    "ShaderNodeValToRGB": "VALTORGB",
    "ShaderNodeTexCoord": "TEX_COORD",
}
_RGBA_IN = ("Color", "A", "B", "Base Color", "Emission Color")


class _Sock:
    def __init__(self, node, key, out=False):
        self.node, self.key, self.is_output = node, key, out
        rgba = (node.type == "MIX" and not out and key in (6, 7)) or (not out and key in _RGBA_IN)
        self.default_value = (0.0, 0.0, 0.0, 1.0) if rgba else 0.0
        self.is_linked = False


class _SockMap:
    def __init__(self, node, out=False):
        self.node, self.out, self.d = node, out, {}
    def __getitem__(self, k):
        if k not in self.d:
            self.d[k] = _Sock(self.node, k, self.out)
        return self.d[k]


class _Node:
    def __init__(self, typ):
        self.bl_idname = typ
        self.type = _NODE_TYPES.get(typ, typ.replace("ShaderNode", "").upper())
        self.inputs = _SockMap(self)
        self.outputs = _SockMap(self, True)


class _Nodes(list):
    def new(self, typ, **kw):
        n = _Node(typ)
        for k, v in kw.items():
            setattr(n, k, v)
        self.append(n)
        return n
    def clear(self):
        del self[:]


class _Links(list):
    def new(self, a, b):
        if b.is_linked:
            raise RuntimeError("socket already linked: %s.%s" % (b.node.type, b.key))
        b.is_linked = True
        self.append((a, b))
        return b


class _Tree:
    def __init__(self):
        self.nodes = _Nodes()
        self.links = _Links()


class _Material:
    def __init__(self, name, nodes_on=True):
        self.name = name
        self.props = {}
        self._tree = None
        self.use_backface_culling = False
        self.use_transparency_overlap = False
        if nodes_on:
            self.use_nodes = True
    @property
    def node_tree(self):
        return self._tree
    @property
    def use_nodes(self):
        return self._tree is not None
    @use_nodes.setter
    def use_nodes(self, v):
        if v and self._tree is None:
            self._tree = _Tree()
            self._tree.nodes.new("ShaderNodeBsdfPrincipled")
            self._tree.nodes.new("ShaderNodeOutputMaterial")
    def __setitem__(self, k, v):
        self.props[k] = v
    def __getitem__(self, k):
        return self.props[k]


class _Image:
    def __init__(self, name):
        self.name = name
        self.colorspace_settings = types.SimpleNamespace(name="sRGB")


class _Mesh:
    def __init__(self, name):
        self.name = name
        self.verts = []
        self.faces = []
        self.materials = []
        self.polygons = []
        self.uv_layers = self
    def from_pydata(self, verts, edges, faces):
        self.verts = [tuple(v) for v in verts]
        self.faces = [tuple(f) for f in faces]
        self.polygons = [types.SimpleNamespace(vertices=f, use_smooth=False, material_index=0) for f in faces]
    def new(self, name=None):
        return types.SimpleNamespace(data=[types.SimpleNamespace(uv=None) for _ in range(len(self.verts))])
    def update(self):
        pass


class _MeshList(list):
    def new(self, name):
        m = _Mesh(name)
        self.append(m)
        return m


class _MatStore(dict):
    def new(self, name):
        m = _Material(name)
        self[name] = m
        return m


class _ImgStore(dict):
    def load(self, path):
        im = _Image("img_" + os.path.basename(path))
        self[im.name] = im
        return im


class _Obj:
    def __init__(self, name, data):
        self.name, self.data, self.type = name, data, "MESH"
        self.location = (0.0, 0.0, 0.0)
        self.parent = None
        self.visible_shadow = True


class _ObjList(list):
    def new(self, name, data):
        o = _Obj(name, data)
        self.append(o)
        return o
    def link(self, o):
        self.append(o)


def _install_fake_bpy():
    bpy = types.ModuleType("bpy")
    bpy.data = types.SimpleNamespace(materials=_MatStore(), images=_ImgStore(),
                                     meshes=_MeshList(), objects=_ObjList())
    scene = types.SimpleNamespace(collection=types.SimpleNamespace(objects=_ObjList()))
    bpy.context = types.SimpleNamespace(
        scene=scene, view_layer=types.SimpleNamespace(update=lambda: None))
    return bpy


# ------------------------------------------------------------------ pure helpers

class PureHelpersTest(unittest.TestCase):
    def test_aerial_tint_bounds_monotonic_and_deterministic(self):
        lo, hi = H.aerial_tint(0.0), H.aerial_tint(1.0)
        self.assertEqual(H.aerial_tint(-2.0), lo)
        self.assertEqual(H.aerial_tint(5.0), hi)
        self.assertEqual(lo, H.hexcol(H._AERIAL_T0)[:3])
        self.assertEqual(hi, H.hexcol(H._AERIAL_T1)[:3])
        self.assertEqual(H.aerial_tint(0.37), H.aerial_tint(0.37))
        lum = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
        ts = [i / 20.0 for i in range(21)]
        cols = [H.aerial_tint(t) for t in ts]
        for c in cols:
            self.assertEqual(len(c), 3)
            self.assertTrue(all(math.isfinite(v) and 0.0 <= v <= 1.0 for v in c), c)
        for a, b in zip(cols, cols[1:]):
            self.assertLessEqual(lum(a), lum(b) + 1e-12)
            self.assertLessEqual(a[0] - a[2], b[0] - b[2] + 1e-12)  # warms from cool to rose

    def test_band_palette_t_order_bounds_and_errors(self):
        self.assertEqual([H.band_palette_t(i) for i in range(len(H.BAND_ORDER))],
                         [i / (len(H.BAND_ORDER) - 1) for i in range(len(H.BAND_ORDER))])
        self.assertEqual(H.band_palette_t("near"), 0.0)
        self.assertEqual(H.band_palette_t("haze"), 1.0)
        self.assertEqual(H.band_palette_t("far"), H.band_palette_t(2))
        ts = [H.band_palette_t(name) for name in H.BAND_ORDER]
        self.assertEqual(ts, sorted(ts))
        self.assertLess(ts[0], ts[-1])
        with self.assertRaises(IndexError):
            H.band_palette_t(-1)
        with self.assertRaises(IndexError):
            H.band_palette_t(len(H.BAND_ORDER))
        with self.assertRaises(ValueError):
            H.band_palette_t("unknown")

    def test_palette_matches_band_order_and_aerial_depth(self):
        self.assertEqual(set(H._PALETTE), set(H.BAND_ORDER))
        hazes = []
        for name in H.BAND_ORDER:
            pal = H._PALETTE[name]
            for key in ("low", "high", "meadow", "field", "rock", "dark", "shadow", "strata",
                        "warm", "rim", "haze_col", "tex"):
                self.assertIn(key, pal, (name, key))
            expected = H.aerial_tint(H.band_palette_t(name))
            self.assertAlmostEqual(pal["haze_col"][0], expected[0], places=9)
            self.assertAlmostEqual(pal["haze_col"][1], expected[1], places=9)
            self.assertAlmostEqual(pal["haze_col"][2], expected[2], places=9)
            hazes.append(pal["haze"])
        self.assertEqual(hazes, sorted(hazes))
        self.assertLess(hazes[0], hazes[-1])

    def test_crest_offset_and_height_are_deterministic_and_finite(self):
        for band in H._BANDS:
            xs = [H.X0 + (H.X1 - H.X0) * i / 120.0 for i in range(121)]
            offs = [H.band_crest_offset(x, band) for x in xs]
            offs2 = [H.band_crest_offset(x, band) for x in xs]
            hs = [H.band_crest_h(x, band) for x in xs]
            self.assertEqual(offs, offs2)
            self.assertTrue(all(math.isfinite(v) for v in offs + hs))
            self.assertGreater(max(offs) - min(offs), 2.0, band["name"])
            self.assertTrue(all(h >= 8.0 for h in hs), band["name"])
            self.assertLess(max(abs(v) for v in offs), 80.0, band["name"])
            # grid ends taper down below the lake plane (side walls hidden), middle stays a real ridge
            self.assertLess(H._edge_taper(H.X0, 50.0), 0.0)
            self.assertLess(H._edge_taper(H.X1, 50.0), 0.0)
            self.assertAlmostEqual(H._edge_taper(0.0, 50.0), 50.0, places=6)
            mid = H.band_crest_h(0.0, band)
            self.assertGreater(mid, 20.0)

    def test_crest_silhouette_varies_between_bands(self):
        xs = [-900.0 + 23.0 * i for i in range(60)]
        profiles = [tuple(round(H.band_crest_offset(x, b), 6) for x in xs) for b in H._BANDS]
        self.assertEqual(len(set(profiles)), len(H._BANDS))

    def test_vertex_budget_from_constants(self):
        rows = len(H._FRONT_T) + len(H._BACK_Q)
        expected = sum(b["nx"] * rows for b in H._BANDS)
        self.assertEqual(H.band_vertex_count(), expected)
        self.assertLessEqual(expected, H._TOTAL_VERTEX_CAP)
        self.assertGreater(expected, 50000)
        self.assertEqual(len(H._BANDS), 4)
        self.assertEqual([b["name"] for b in H._BANDS],
                         ["him_hills_near", "him_hills_mid", "him_hills_far", "him_hills_haze"])
        self.assertEqual(len(H._FOG_CARDS), 4)
        self.assertLessEqual(H._ADDED_NODE_BUDGET, 10)


# ------------------------------------------------------------------ fake-Blender behaviour

class FakeBlenderTest(unittest.TestCase):
    def setUp(self):
        self._orig_bpy = H.bpy
        self._had_bpy = "bpy" in sys.modules
        self._orig_mod_bpy = sys.modules.get("bpy")
        self.fake_bpy = _install_fake_bpy()
        sys.modules["bpy"] = self.fake_bpy
        H.bpy = self.fake_bpy

    def tearDown(self):
        H.bpy = self._orig_bpy
        if self._had_bpy:
            sys.modules["bpy"] = self._orig_mod_bpy
        else:
            sys.modules.pop("bpy", None)

    def test_module_imports_without_real_bpy(self):
        if self._orig_bpy is None:
            self.assertIsNone(self._orig_bpy)

    def test_material_node_budgets(self):
        for key in H.BAND_ORDER:
            m = H._hill_mat(key, H._PALETTE[key])
            n = len(m.node_tree.nodes)
            cap = H._NODE_BASELINE[key] + H._ADDED_NODE_BUDGET
            self.assertLessEqual(n, cap, "%s material has %d nodes (cap %d)" % (key, n, cap))
            self.assertGreater(n, 40)
            self.assertTrue(m["no_haze"])
            self.assertTrue(any(nd.type == "BSDF_PRINCIPLED" for nd in m.node_tree.nodes))
            self.assertTrue(any(nd.type == "EMISSION" for nd in m.node_tree.nodes) is False)
        for k in range(len(H._FOG_CARDS)):
            m = H._fog_card_mat(k)
            n = len(m.node_tree.nodes)
            cap = H._NODE_BASELINE["fog"] + H._ADDED_NODE_BUDGET
            self.assertLessEqual(n, cap)
            self.assertTrue(m["no_haze"])

    def test_band_mesh_layout_deterministic(self):
        rows = len(H._FRONT_T) + len(H._BACK_Q)
        for band in H._BANDS:
            m1 = H._band_mesh(band["name"], band)
            m2 = H._band_mesh(band["name"], band)
            self.assertEqual(m1.verts, m2.verts)
            self.assertEqual(m1.faces, m2.faces)
            self.assertEqual(len(m1.verts), band["nx"] * rows)
            self.assertEqual(len(m1.faces), (band["nx"] - 1) * (rows - 1))
            xs = [v[0] for v in m1.verts]
            ys = [v[1] for v in m1.verts]
            zs = [v[2] for v in m1.verts]
            self.assertAlmostEqual(min(xs), H.X0)
            self.assertAlmostEqual(max(xs), H.X1)
            self.assertLessEqual(max(ys), band["front_y"] + 0.001)
            self.assertTrue(all(math.isfinite(v) for v in zs))
            self.assertGreater(max(zs), 10.0)
            self.assertLess(min(zs), 0.0)
            for f in m1.faces[:50] + m1.faces[-50:]:
                self.assertTrue(all(0 <= i < len(m1.verts) for i in f))

    def test_build_contract_names_verts_and_rebuild(self):
        objs = H.build()
        names = [o.name for o in objs]
        self.assertEqual(names[:4], ["him_hills_near", "him_hills_mid", "him_hills_far", "him_hills_haze"])
        self.assertEqual(names[4:], ["him_fog_card_%d" % k for k in range(4)])
        self.assertEqual(len(objs), 8)
        self.assertTrue(all(o.type == "MESH" and o.parent is None for o in objs))
        total = sum(len(o.data.verts) for o in objs)
        self.assertEqual(total, H.band_vertex_count() + 4 * 4)
        self.assertLessEqual(total, H._TOTAL_VERTEX_CAP)
        for o in objs:
            self.assertEqual(len(o.data.materials), 1)
            self.assertTrue(o.data.materials[0]["no_haze"])
        self.assertTrue(all(o.visible_shadow is False for o in objs))

        # deterministic geometry + material reuse on rebuild
        geo1 = [(o.name, tuple(o.data.verts)) for o in objs]
        n_mats = len(self.fake_bpy.data.materials)
        objs2 = H.build()
        geo2 = [(o.name, tuple(o.data.verts)) for o in objs2]
        self.assertEqual(geo1, geo2)
        self.assertEqual(len(self.fake_bpy.data.materials), n_mats)
        self.assertEqual(len(self.fake_bpy.context.scene.collection.objects), 16)

    def test_build_rejects_bad_scale(self):
        with self.assertRaises(ValueError):
            H.build(scale=0.0)
        with self.assertRaises(ValueError):
            H.build(scale=-2.0)
        self.assertEqual(self.fake_bpy.data.objects, [])

    def test_build_without_bpy_raises_runtime_error(self):
        H.bpy = None
        with self.assertRaises(RuntimeError):
            H.build()
        with self.assertRaises(ValueError):
            H.build(scale=0.0)


if __name__ == "__main__":
    unittest.main()

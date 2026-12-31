"""Pure-python tests for phewa.mountain_massif (no Blender/bpy required)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import mountain_massif as mm  # noqa: E402


class TestPureHelpers(unittest.TestCase):
    def test_clamp01(self):
        self.assertEqual(mm.clamp01(-3.0), 0.0)
        self.assertEqual(mm.clamp01(0.25), 0.25)
        self.assertEqual(mm.clamp01(9.0), 1.0)
        self.assertEqual(mm.clamp01(float("nan")), 0.0)
        self.assertEqual(mm.clamp01(float("inf")), 0.0)

    def test_snowline_bounds_monotonic_deterministic(self):
        self.assertEqual(mm.snowline_alt(0.0), 0.0)
        self.assertEqual(mm.snowline_alt(1.0), 1.0)
        lo = mm.SNOW_THRESHOLD - 0.5 * mm.SNOW_WIDTH
        hi = mm.SNOW_THRESHOLD + 0.5 * mm.SNOW_WIDTH
        self.assertAlmostEqual(mm.snowline_alt(lo), 0.0, places=9)
        self.assertAlmostEqual(mm.snowline_alt(hi), 1.0, places=9)
        self.assertAlmostEqual(mm.snowline_alt(mm.SNOW_THRESHOLD), 0.5, places=9)
        prev = -1.0
        for k in range(101):
            z = k / 100.0
            a = mm.snowline_alt(z)
            b = mm.snowline_alt(z)
            self.assertEqual(a, b)
            self.assertTrue(0.0 <= a <= 1.0)
            self.assertGreaterEqual(a, prev - 1e-12)
            prev = a
        self.assertEqual(mm.snowline_alt(-5.0), 0.0)
        self.assertEqual(mm.snowline_alt(5.0), 1.0)
        self.assertEqual(mm.snowline_alt(mm.SNOW_THRESHOLD, width=0.0), 1.0)
        self.assertEqual(mm.snowline_alt(mm.SNOW_THRESHOLD - 0.01, width=0.0), 0.0)

    def test_shoulder_mask_bounds_monotonic(self):
        self.assertEqual(mm.shoulder_mask(-1.0), 0.0)
        self.assertEqual(mm.shoulder_mask(0.0), 0.0)
        self.assertEqual(mm.shoulder_mask(1.0), 1.0)
        self.assertEqual(mm.shoulder_mask(0.24), 0.0)
        self.assertEqual(mm.shoulder_mask(0.62), 1.0)
        prev = -1.0
        for k in range(101):
            s = k / 100.0
            a = mm.shoulder_mask(s)
            self.assertEqual(a, mm.shoulder_mask(s))
            self.assertTrue(0.0 <= a <= 1.0)
            self.assertGreaterEqual(a, prev - 1e-12)
            prev = a

    def test_tone_contrast(self):
        self.assertAlmostEqual(mm.tone_contrast(0.5), 0.5, places=9)
        self.assertAlmostEqual(mm.tone_contrast(0.3, 0.0), 0.3, places=9)
        self.assertEqual(mm.tone_contrast(-1.0), 0.0)
        self.assertEqual(mm.tone_contrast(2.0), 1.0)
        for amt in (0.0, 0.16, 0.4, -0.1):
            prev = -1.0
            for k in range(101):
                v = k / 100.0
                c = mm.tone_contrast(v, amt)
                self.assertEqual(c, mm.tone_contrast(v, amt))
                self.assertTrue(0.0 <= c <= 1.0)
                self.assertGreaterEqual(c, prev - 1e-12)
                prev = c
        self.assertLess(mm.tone_contrast(0.2, 0.2), 0.2)
        self.assertGreater(mm.tone_contrast(0.8, 0.2), 0.8)

    def test_sun_tint_cool_to_warm(self):
        cool = mm.sun_tint(-1.0)
        warm = mm.sun_tint(1.0)
        mid = mm.sun_tint(0.42)
        for rgb in (cool, mid, warm):
            self.assertEqual(len(rgb), 3)
            self.assertEqual(rgb, tuple(rgb))
            for c in rgb:
                self.assertTrue(0.0 <= c <= 1.0)
        self.assertGreater(cool[2], cool[0])   # blue-violet shadow
        self.assertGreater(warm[0], warm[2])   # pale gold sun
        self.assertEqual(cool, mm.sun_tint(-5.0))
        self.assertEqual(warm, mm.sun_tint(5.0))
        self.assertLess(sum(cool), sum(warm))

    def test_snow_tint_snowline_and_shoulder(self):
        low = mm.snow_tint(0.0)
        high = mm.snow_tint(1.0)
        self.assertEqual(low, mm.snow_tint(0.0))
        for a, b in zip(low, high):
            self.assertTrue(0.0 <= a <= 1.0)
            self.assertTrue(0.0 <= b <= 1.0)
        self.assertLess(sum(low), sum(high))
        prev = -1.0
        for k in range(101):
            z = k / 100.0
            t = mm.snow_tint(z, 0.35)
            self.assertGreaterEqual(sum(t), prev - 1e-12)
            prev = sum(t)
        self.assertLessEqual(sum(mm.snow_tint(0.8, 0.9)), sum(mm.snow_tint(0.8, 0.0)) + 1e-12)

    def test_ramp_constants_from_helpers(self):
        self.assertEqual(len(mm.SNOW_STOPS), 3)
        self.assertEqual(len(mm.SUN_STOPS), 3)
        for stops in (mm.SNOW_STOPS, mm.SUN_STOPS):
            positions = [p for p, _ in stops]
            self.assertEqual(positions, sorted(positions))
            for p, col in stops:
                self.assertTrue(0.0 <= p <= 1.0)
                self.assertEqual(len(col), 3)
                for c in col:
                    self.assertTrue(0.0 <= c <= 1.0)
        self.assertAlmostEqual(mm.SNOW_STOPS[0][1][0], mm.snow_tint(mm.SNOW_RAMP_POS[0], 0.35)[0])
        self.assertAlmostEqual(mm.SUN_STOPS[2][1][0], mm.sun_tint(mm.SUN_RAMP_POS[2])[0])


# ------------------------------------------------------------------ fake bpy
class _Link:
    def __init__(self, from_socket, to_socket):
        self.from_socket = from_socket
        self.to_socket = to_socket


class _Sock:
    def __init__(self, name, default=None):
        self.name = name
        self.default_value = default
        self.links = []

    @property
    def is_linked(self):
        return bool(self.links)


class _Socks:
    def __init__(self, items):
        self._named = {}
        self._list = []
        for name, default in items:
            s = _Sock(name, default)
            self._list.append(s)
            self._named[name] = s

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._list[key]
        return self._named[key]

    def __iter__(self):
        return iter(self._list)

    def __len__(self):
        return len(self._list)


class _RampElement:
    def __init__(self, position=0.0, color=(0.0, 0.0, 0.0, 1.0)):
        self.position = position
        self.color = color


class _RampElements(list):
    def new(self, position):
        e = _RampElement(position)
        self.append(e)
        return e


class _Ramp:
    def __init__(self):
        self.elements = _RampElements([_RampElement(0.0), _RampElement(1.0, (1, 1, 1, 1))])
        self.interpolation = "LINEAR"


_SPECS = {
    "BSDF_PRINCIPLED": (["Base Color", "Roughness", "Normal", "Emission Color", "Emission Strength"],
                        ["BSDF"]),
    "EMISSION": (["Color", "Strength"], ["Emission"]),
    "OUTPUT_MATERIAL": (["Surface"], []),
    "NEW_GEOMETRY": ([], ["Position", "Normal"]),
    "SEPXYZ": (["Vector"], ["X", "Y", "Z"]),
    "VECT_MATH": (["Vector0", "Vector1"], ["Vector", "Value"]),
    "MAP_RANGE": (["Value", "From Min", "From Max", "To Min", "To Max"], ["Result"]),
    "VALTORGB": (["Fac"], ["Color", "Alpha"]),
    "BRIGHT_CONTRAST": (["Color", "Bright", "Contrast"], ["Color"]),
    "MIX": ([str(i) for i in range(8)], ["0", "1", "2"]),
    "TEX_NOISE": (["Vector", "Scale", "Detail", "Roughness", "Distortion"], ["Fac", "Color"]),
    "BUMP": (["Strength", "Distance", "Height", "Normal"], ["Normal"]),
    "RGB": ([], ["Color"]),
    "TEX_IMAGE": ([], ["Color"]),
}


_TYPE_MAP = {
    "ShaderNodeNewGeometry": "NEW_GEOMETRY",
    "ShaderNodeSeparateXYZ": "SEPXYZ",
    "ShaderNodeVectorMath": "VECT_MATH",
    "ShaderNodeMapRange": "MAP_RANGE",
    "ShaderNodeValToRGB": "VALTORGB",
    "ShaderNodeBrightContrast": "BRIGHT_CONTRAST",
    "ShaderNodeMix": "MIX",
    "ShaderNodeTexNoise": "TEX_NOISE",
    "ShaderNodeBump": "BUMP",
    "ShaderNodeBsdfPrincipled": "BSDF_PRINCIPLED",
    "ShaderNodeEmission": "EMISSION",
    "ShaderNodeOutputMaterial": "OUTPUT_MATERIAL",
    "ShaderNodeRGB": "RGB",
    "ShaderNodeTexImage": "TEX_IMAGE",
}


class _Node:
    def __init__(self, idname):
        ntype = _TYPE_MAP.get(idname, idname)
        self.type = ntype
        self.name = idname
        self.blend_type = ""
        self.data_type = ""
        self.operation = ""
        self.noise_dimensions = ""
        self.clamp = False
        self.color_ramp = _Ramp() if ntype == "VALTORGB" else None
        ins, outs = _SPECS.get(ntype, ([], []))
        defaults = {}
        if ntype == "BSDF_PRINCIPLED":
            defaults = {"Base Color": (0.5, 0.5, 0.5, 1.0), "Roughness": 0.5,
                        "Emission Color": (0.0, 0.0, 0.0, 1.0), "Emission Strength": 0.0}
        elif ntype == "EMISSION":
            defaults = {"Color": (0.8, 0.7, 0.6, 1.0), "Strength": 1.3}
        self.inputs = _Socks([(n, defaults.get(n)) for n in ins])
        self.outputs = _Socks([(n, None) for n in outs])


class _Nodes(list):
    def new(self, ntype):
        n = _Node(ntype)
        self.append(n)
        return n


class _Links:
    def __init__(self, nt):
        self.nt = nt

    def new(self, a, b):
        for lk in list(b.links):
            self.remove(lk)
        lk = _Link(a, b)
        a.links.append(lk)
        b.links.append(lk)
        return lk

    def remove(self, lk):
        if lk in lk.to_socket.links:
            lk.to_socket.links.remove(lk)
        if lk in lk.from_socket.links:
            lk.from_socket.links.remove(lk)


class _NT:
    def __init__(self, kind="principled", linked_base=False, linked_normal=False,
                 unlinked_base=False):
        self.nodes = _Nodes()
        self.links = _Links(self)
        out = self.nodes.new("OUTPUT_MATERIAL")
        self.out = out
        if kind == "emission":
            src = self.nodes.new("TEX_IMAGE")
            self.src = src
            em = self.nodes.new("EMISSION")
            self.bsdf = None
            self.links.new(src.outputs["Color"], em.inputs["Color"])
            self.links.new(em.outputs["Emission"], out.inputs["Surface"])
        else:
            self.src = self.nodes.new("RGB")
            self.src.outputs["Color"].default_value = (0.42, 0.36, 0.30, 1.0)
            bsdf = self.nodes.new("BSDF_PRINCIPLED")
            self.bsdf = bsdf
            if linked_base:
                self.links.new(self.src.outputs["Color"], bsdf.inputs["Base Color"])
            elif unlinked_base:
                bsdf.inputs["Base Color"].default_value = (0.33, 0.44, 0.55, 1.0)
            self.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        if linked_normal and self.bsdf is not None:
            nm = self.nodes.new("RGB")
            self.normal_src = nm
            self.links.new(nm.outputs["Color"], self.bsdf.inputs["Normal"])


class _Mat(dict):
    def __init__(self, name, nt=None, use_nodes=True):
        super().__init__()
        self.name = name
        self.use_nodes = use_nodes
        self.node_tree = nt


class _Mats(list):
    def get(self, name, default=None):
        for m in self:
            if m.name == name:
                return m
        return default


class _Bpy:
    def __init__(self, mats):
        class _Data:
            pass
        self.data = _Data()
        self.data.materials = _Mats(mats)


def _nodes_of_type(nt, ntype):
    return [n for n in nt.nodes if n.type == ntype]


def _upstream_nodes(nt, sock):
    seen = set()
    stack = [sock]
    while stack:
        s = stack.pop()
        for lk in s.links:
            src = lk.from_socket
            node = src
            # find owning node for src socket
            for n in nt.nodes:
                if any(o is src for o in n.outputs):
                    node = n
                    break
            if node not in seen:
                seen.add(node)
                for inp in node.inputs:
                    if inp.links:
                        stack.append(inp)
    return seen


class TestApply(unittest.TestCase):
    def tearDown(self):
        mm.bpy = None

    def test_requires_bpy(self):
        mm.bpy = None
        with self.assertRaises(RuntimeError):
            mm.apply()

    def test_missing_material_guard(self):
        mm.bpy = _Bpy([])
        st = mm.apply()
        self.assertEqual(st, {"materials": 0, "nodes": 0, "skipped": "missing"})

    def test_principled_wraps_base_preserves_source_and_is_idempotent(self):
        nt = _NT(kind="principled", linked_base=True)
        old_src = nt.src.outputs["Color"]
        old_link_src = nt.bsdf.inputs["Base Color"].links[0].from_socket
        self.assertIs(old_link_src, old_src)
        n0 = len(nt.nodes)
        m = _Mat("him_dem", nt)
        mm.bpy = _Bpy([m])
        st = mm.apply()
        added = len(nt.nodes) - n0
        self.assertEqual(st["materials"], 1)
        self.assertEqual(st["nodes"], added)
        self.assertGreater(added, 0)
        self.assertLessEqual(added, 14)
        self.assertTrue(m.get("craft_massif"))
        # original source node retained and now feeds the new layer; Base Color stays linked
        self.assertIn(nt.src, nt.nodes)
        base = nt.bsdf.inputs["Base Color"]
        self.assertTrue(base.is_linked)
        self.assertIsNot(base.links[0].from_socket, old_src)
        chain = _upstream_nodes(nt, base)
        self.assertIn(nt.src, chain)
        self.assertTrue(any(n.type == "BRIGHT_CONTRAST" for n in chain))
        self.assertTrue(any(n.type == "VALTORGB" for n in chain))
        # bump into Normal, roughness map added
        normals = _nodes_of_type(nt, "BUMP")
        self.assertEqual(len(normals), 1)
        self.assertTrue(nt.bsdf.inputs["Normal"].is_linked)
        self.assertTrue(nt.bsdf.inputs["Roughness"].is_linked)
        self.assertTrue(any(n.type == "TEX_NOISE" for n in nt.nodes))
        self.assertTrue(any(n.type == "MAP_RANGE" for n in _upstream_nodes(nt, nt.bsdf.inputs["Roughness"])))
        # idempotent
        st2 = mm.apply()
        self.assertEqual(st2, {"materials": 0, "nodes": 0})
        self.assertEqual(len(nt.nodes), n0 + added)
        self.assertTrue(m.get("craft_massif"))

    def test_unlinked_base_default_is_wrapped(self):
        nt = _NT(kind="principled", unlinked_base=True)
        n0 = len(nt.nodes)
        m = _Mat("him_dem", nt)
        mm.bpy = _Bpy([m])
        st = mm.apply()
        self.assertEqual(st["materials"], 1)
        self.assertLessEqual(st["nodes"], 14)
        self.assertEqual(st["nodes"], len(nt.nodes) - n0)
        self.assertTrue(nt.bsdf.inputs["Base Color"].is_linked)
        bcs = _nodes_of_type(nt, "BRIGHT_CONTRAST")
        self.assertEqual(len(bcs), 1)

    def test_existing_normal_link_is_left_alone(self):
        nt = _NT(kind="principled", linked_base=True, linked_normal=True)
        orig = nt.bsdf.inputs["Normal"].links[0].from_socket
        m = _Mat("him_dem", nt)
        mm.bpy = _Bpy([m])
        st = mm.apply()
        self.assertEqual(st["materials"], 1)
        self.assertLessEqual(st["nodes"], 13)
        self.assertEqual(_nodes_of_type(nt, "BUMP"), [])
        self.assertIs(nt.bsdf.inputs["Normal"].links[0].from_socket, orig)

    def test_legacy_emission_material_graded_within_budget(self):
        nt = _NT(kind="emission")
        n0 = len(nt.nodes)
        strength0 = nt.em.inputs["Strength"].default_value if hasattr(nt, "em") else None
        m = _Mat("him_dem", nt)
        mm.bpy = _Bpy([m])
        st = mm.apply()
        added = len(nt.nodes) - n0
        self.assertEqual(st["materials"], 1)
        self.assertEqual(st["nodes"], added)
        self.assertLessEqual(added, 14)
        self.assertGreater(added, 0)
        # stays camera-only emissive: no Principled added, Output still driven by Emission
        self.assertEqual(len(_nodes_of_type(nt, "BSDF_PRINCIPLED")), 0)
        ems = _nodes_of_type(nt, "EMISSION")
        self.assertEqual(len(ems), 1)
        self.assertIs(nt.out.inputs["Surface"].links[0].from_socket, ems[0].outputs["Emission"])
        self.assertTrue(ems[0].inputs["Color"].is_linked)
        self.assertIn(nt.src, _upstream_nodes(nt, ems[0].inputs["Color"]))
        if strength0 is not None:
            self.assertEqual(ems[0].inputs["Strength"].default_value, strength0)
        self.assertTrue(m.get("craft_massif"))
        self.assertEqual(mm.apply(), {"materials": 0, "nodes": 0})

    def test_material_without_shader_is_skipped(self):
        nt = _NT(kind="principled")
        nt.nodes[:] = [n for n in nt.nodes if n.type not in ("BSDF_PRINCIPLED", "RGB")]
        m = _Mat("him_dem", nt)
        mm.bpy = _Bpy([m])
        st = mm.apply()
        self.assertEqual(st, {"materials": 0, "nodes": 0, "skipped": "no_shader"})
        self.assertNotIn("craft_massif", m)

    def test_no_nodes_material_guard(self):
        m = _Mat("him_dem", None, use_nodes=False)
        mm.bpy = _Bpy([m])
        st = mm.apply()
        self.assertEqual(st, {"materials": 0, "nodes": 0, "skipped": "no_nodes"})


if __name__ == "__main__":
    unittest.main()

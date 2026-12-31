"""Pure-python tests for phewa.town_normal (no bpy at import)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import pbr, town_normal  # noqa: E402


class _Sock:
    def __init__(self):
        self.default_value = None
        self.links = []

    @property
    def is_linked(self):
        return bool(self.links)


class _Node:
    def __init__(self, ntype):
        self.type = ntype
        self.name = ntype
        self.inputs = {}
        self.outputs = {}
        if ntype == "BSDF_PRINCIPLED":
            self.inputs["Normal"] = _Sock()
        elif ntype == "ShaderNodeTexCoord":
            self.outputs["Object"] = _Sock()
        elif ntype == "ShaderNodeMapping":
            self.inputs = {"Vector": _Sock(), "Scale": _Sock()}
            self.outputs["Vector"] = _Sock()
        elif ntype == "ShaderNodeTexNoise":
            self.inputs = {k: _Sock() for k in ("Scale", "Detail", "Roughness", "Vector")}
            self.outputs["Fac"] = _Sock()
        elif ntype == "ShaderNodeTexVoronoi":
            self.inputs = {k: _Sock() for k in ("Scale", "Detail", "Vector")}
            self.outputs["Distance"] = _Sock()
        elif ntype == "ShaderNodeBump":
            self.inputs = {k: _Sock() for k in ("Strength", "Distance", "Height", "Normal")}
            self.outputs["Normal"] = _Sock()


class _Nodes(list):
    def new(self, ntype):
        n = _Node(ntype)
        self.append(n)
        return n


class _Links:
    def __init__(self):
        self.count = 0

    def new(self, a, b):
        a.links.append(b)
        b.links.append(a)
        self.count += 1


class _Tree:
    def __init__(self):
        self.nodes = _Nodes()
        self.links = _Links()
        self.nodes.new("BSDF_PRINCIPLED")


class _Mat(dict):
    def __init__(self, name, users=1, linked_normal=False):
        super().__init__()
        self.name = name
        self.users = users
        self.use_nodes = True
        self.node_tree = _Tree()
        if linked_normal:
            bsdf = next(n for n in self.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            src = _Node("ShaderNodeNormalMap")
            src.outputs["Normal"] = _Sock()
            self.node_tree.links.new(src.outputs["Normal"], bsdf.inputs["Normal"])


class _Bpy:
    def __init__(self, mats):
        class _Data:
            pass
        self.data = _Data()
        self.data.materials = mats


class TestBumpSpec(unittest.TestCase):
    def test_kinds_and_tokens(self):
        cases = {
            "town_nbrick": "brick", "town_brick": "brick",
            "town_nwhite": "plaster", "town_nochre": "plaster", "town_nteal": "plaster",
            "town_nrose": "plaster", "town_nsand": "plaster", "town_plaster": "plaster",
            "town_nstone": "stone", "town_pave": "stone", "town_kerb": "stone",
            "town_concrete": "stone", "town_lightstone": "stone", "moss_stone": "stone",
            "town_wood": "wood", "town_ntimber": "wood", "town_darkwood": "wood",
            "town_trunk": "wood", "town_woodplank": "wood",
            "town_tin": "metal", "town_nmetal": "metal", "town_iron": "metal",
            "town_gold": "metal", "town_nrust": "metal",
            "town_nslate": "roof", "town_ntile": "roof", "town_roof": "roof",
            "town_terracotta": "roof",
            "town_road": "ground", "town_asphalt": "ground", "town_ground": "ground",
            "town_gravel": "ground", "town_soil": "ground",
        }
        for name, kind in cases.items():
            spec = town_normal.bump_spec(name)
            self.assertIsNotNone(spec, name)
            self.assertEqual(spec["kind"], kind, name)

    def test_skip_names(self):
        skipped = [
            None, "", "phewa_pbr", "phewa_lake", "town_glint", "town_glint_strip",
            "town_lake", "town_shore_foam", "town_nwin", "town_nwinlit", "town_nwinnight",
            "town_lamp", "town_glow", "town_steam", "town_population", "town_sign",
            "town_poster", "town_post", "town_glass", "town_leaf", "town_leaf2", "town_pine_a",
            "town_water", "town_foam", "town_puddle", "town_paintline", "town_tactile",
            "town_grass", "town_hill", "town_nshut_teal", "town_emission_glow", "random_thing",
        ]
        for name in skipped:
            self.assertIsNone(town_normal.bump_spec(name), repr(name))

    def test_bounds_and_wood_stretch(self):
        names = ["town_nbrick", "town_nwhite", "town_nstone", "town_wood", "town_tin",
                 "town_nslate", "town_road"]
        for name in names:
            spec = town_normal.bump_spec(name)
            self.assertEqual(set(spec) - {"stretch"},
                             {"kind", "scale", "strength", "distance", "detail", "texture"})
            self.assertGreater(spec["scale"], 0.0)
            self.assertGreater(spec["detail"], 0.0)
            self.assertTrue(0.10 <= spec["strength"] <= 0.35, name)
            self.assertTrue(0.012 <= spec["distance"] <= 0.04, name)
        wood = town_normal.bump_spec("town_wood")
        self.assertIn("stretch", wood)
        self.assertEqual(len(wood["stretch"]), 3)
        self.assertNotIn("stretch", town_normal.bump_spec("town_nbrick"))

    def test_deterministic(self):
        for name in ("town_nbrick", "town_nwhite", "town_nstone", "town_wood", "town_tin",
                     "town_nslate", "town_road"):
            self.assertEqual(town_normal.bump_spec(name), town_normal.bump_spec(name))


class TestApply(unittest.TestCase):
    def tearDown(self):
        town_normal.bpy = None

    def test_apply_without_bpy_raises(self):
        town_normal.bpy = None
        with self.assertRaises(RuntimeError):
            town_normal.apply()

    def test_apply_idempotent_skips_linked_and_unused(self):
        mats = [
            _Mat("town_nbrick"),
            _Mat("town_nwhite"),
            _Mat("town_nbrick_mapped", linked_normal=True),
            _Mat("town_tin", users=0),
            _Mat("town_lake"),
            _Mat("town_glass"),
        ]
        town_normal.bpy = _Bpy(mats)
        s1 = town_normal.apply()
        self.assertEqual(s1["materials"], 2)
        self.assertEqual(s1["kinds"], {"brick": 1, "plaster": 1})
        self.assertGreater(s1["nodes"], 0)
        for m in mats[:2]:
            self.assertTrue(m.get("craft_bump"))
        self.assertNotIn("craft_bump", mats[2])
        bsdf = next(n for n in mats[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        self.assertTrue(bsdf.inputs["Normal"].is_linked)
        n_before = len(mats[0].node_tree.nodes)
        s2 = town_normal.apply()
        self.assertEqual(s2, {"materials": 0, "kinds": {}, "nodes": 0})
        self.assertEqual(len(mats[0].node_tree.nodes), n_before)


if __name__ == "__main__":
    unittest.main()

"""Pure-python tests for phewa.town_ao (no bpy at import)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import town_ao  # noqa: E402


class TestAoFactor(unittest.TestCase):
    def test_bounds_and_clamps(self):
        th, s = 0.55, 0.32
        self.assertAlmostEqual(town_ao.ao_factor(0.0, th, s), 1.0 - s)
        self.assertAlmostEqual(town_ao.ao_factor(-10.0, th, s), 1.0 - s)
        self.assertAlmostEqual(town_ao.ao_factor(th, th, s), 1.0)
        self.assertAlmostEqual(town_ao.ao_factor(99.0, th, s), 1.0)
        mid = town_ao.ao_factor(th * 0.5, th, s)
        self.assertAlmostEqual(mid, 1.0 - s * 0.5, places=6)

    def test_monotonic(self):
        prev = -1.0
        for k in range(-20, 221):
            z = k * 0.01
            f = town_ao.ao_factor(z)
            self.assertGreaterEqual(f, 1.0 - town_ao.AO_STRENGTH - 1e-12)
            self.assertLessEqual(f, 1.0)
            self.assertGreaterEqual(f, prev - 1e-12)
            prev = f

    def test_zero_strength_or_height(self):
        self.assertEqual(town_ao.ao_factor(0.0, 0.5, 0.0), 1.0)
        self.assertEqual(town_ao.ao_factor(0.0, 0.0, 0.32), 1.0)
        self.assertEqual(town_ao.ao_factor(-1.0, -1.0, 0.5), 1.0)


class TestIsAoMaterial(unittest.TestCase):
    def test_positives(self):
        for name in (
            "nbrick", "town_nbrick", "town_nstone", "town_nslate", "town_ntile",
            "town_nwhite", "town_nochre", "town_nteal", "town_nrose", "town_nsand",
            "town_ntimber", "town_ndark", "town_nwood", "town_wood", "town_darkwood",
            "town_stone", "town_lightstone", "town_tin", "town_pot", "town_ghat_pot",
            "terracotta", "town_trunk",
            "town_pkp_wood", "town_pkp_darkwood", "town_pkp_terracotta", "town_pkp_slate",
            "town_pkp_brick", "town_pkp_tin", "town_pkp_metal_dark", "town_pkp_sign_cream",
            "town_pkp_canvas_cream", "town_pkp_canvas_teal", "town_pkp_moss_stone",
            "town_pkp_lightstone", "pkp_wood", "pv_pkp_canvas_red",
        ):
            self.assertTrue(town_ao.is_ao_material(name), name)

    def test_negatives(self):
        for name in (
            None, "", "   ", "phewa_wet", "phewa_pbr_gloss", "town_lake", "town_shore_foam",
            "town_glint", "town_glint_2",
            "town_ground", "town_prom", "town_road", "town_foot", "town_bazaar", "town_lane",
            "town_kerb", "town_pave", "town_grass", "town_sand", "town_wetsand",
            "town_tactile", "town_paintline", "town_drain", "town_puddle", "town_soil",
            "town_pkp_leaf_dark", "town_pkp_leaf_mid", "town_pkp_leaf_sun",
            "town_pkp_grass_tip", "town_pkp_grass_straw", "town_pkp_flower_w",
            "town_pkp_marigold", "town_pkp_pine_a", "town_pkp_reed", "town_pkp_bark",
            "town_pkp_window_warm", "town_pkp_bulb_warm", "town_pkp_glass_dark",
            "town_nwin", "town_nwinlit", "town_lamp", "town_sign_0", "town_post_0",
            "town_poster", "town_glass", "town_steam", "town_leaf", "town_moss",
            "town_ghat_moss", "town_grass_town", "town_waterfall",
            "him_ridge", "town_hill", "town_hill_3d", "town_hill_meadow",
            "town_valley_ridge", "town_valley_far", "town_bank_1",
            "population_body", "town_population_skin", "random_effect_mat",
        ):
            self.assertFalse(town_ao.is_ao_material(name), name)
        for name in ("town_nsand", "town_nrose", "town_pkp_moss_stone", "town_pkp_sign_cream"):
            self.assertTrue(town_ao.is_ao_material(name), name)


# ------------------------------------------------------------------ fake bpy for apply()
class _Link:
    def __init__(self, src):
        self.from_socket = src
        self.from_node = src.owner


class _Sock:
    def __init__(self, default=0.0):
        self.default_value = default
        self._ls = []

    @property
    def links(self):
        return self._ls

    @property
    def is_linked(self):
        return bool(self._ls)


_NODE_IO = {
    "ShaderNodeTexCoord": ((), ("Object",)),
    "ShaderNodeSeparateXYZ": (("0",), ("Z",)),
    "ShaderNodeMapRange": (("Value", "From Min", "From Max", "To Min", "To Max"), ("Result",)),
    "ShaderNodeHueSaturation": (("Hue", "Saturation", "Value", "Fac", "Color"), ("Color",)),
    "ShaderNodeRGB": ((), ("Color",)),
    "BSDF_PRINCIPLED": (("Base Color",), ()),
    "OUTPUT_MATERIAL": ((), ()),
}


class _IO(dict):
    def __init__(self, names):
        super().__init__((k, _Sock()) for k in names)

    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)


class _Node:
    def __init__(self, ntype):
        self.type = ntype
        self.name = ntype
        ins, outs = _NODE_IO[ntype]
        self.inputs = _IO(ins)
        self.outputs = _IO(outs)
        self.clamp = False
        self.interpolation_type = "LINEAR"
        for sock in list(self.inputs.values()) + list(self.outputs.values()):
            sock.owner = self


class _Links:
    def __init__(self, tree):
        self.tree = tree

    def new(self, src, dst):
        dst._ls.append(_Link(src))

    def remove(self, link):
        for node in self.tree.nodes._items:
            for sock in list(node.inputs.values()) + list(node.outputs.values()):
                if link in sock._ls:
                    sock._ls.remove(link)


class _Nodes:
    def __init__(self):
        self._items = []

    def new(self, ntype):
        n = _Node(ntype)
        n.name = "%s_%d" % (ntype, len(self._items))
        self._items.append(n)
        return n

    def __iter__(self):
        return iter(self._items)


class _Tree:
    def __init__(self):
        self.nodes = _Nodes()
        self.links = _Links(self)


class _Mat(dict):
    def __init__(self, name, users=1, nodes=()):
        super().__init__()
        self.name = name
        self.users = users
        self.use_nodes = True
        self.node_tree = _Tree()
        for ntype in nodes:
            self.node_tree.nodes.new(ntype)


class _Data:
    def __init__(self, mats):
        self.materials = mats


class TestApplyWithFakeBpy(unittest.TestCase):
    def _scene(self):
        def mat_with_base(name, linked, users=1, bsdf=True):
            m = _Mat(name, users=users, nodes=("BSDF_PRINCIPLED", "OUTPUT_MATERIAL") if bsdf else ("OUTPUT_MATERIAL",))
            if bsdf:
                b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                if linked:
                    rgb = m.node_tree.nodes.new("ShaderNodeRGB")
                    m.node_tree.links.new(rgb.outputs["Color"], b.inputs["Base Color"])
                    m._src = rgb.outputs["Color"]
                else:
                    b.inputs["Base Color"].default_value = (0.8, 0.4, 0.2, 1.0)
            return m

        wall = mat_with_base("town_nbrick", linked=True)
        prop = mat_with_base("town_pkp_wood", linked=False)
        mats = [
            wall, prop,
            mat_with_base("town_ground", linked=False),
            mat_with_base("town_pkp_leaf_mid", linked=False),
            mat_with_base("town_nstone", linked=False, users=0),
            mat_with_base("town_nslate", linked=False, bsdf=False),
        ]
        return wall, prop, mats

    def test_apply_wraps_and_is_idempotent(self):
        wall, prop, mats = self._scene()
        old = town_ao.bpy
        town_ao.bpy = type("B", (), {"data": _Data(mats)})()
        try:
            stats = town_ao.apply()
            self.assertEqual(stats, {"materials": 2, "nodes": 8})
            self.assertTrue(wall.get("craft_ao"))
            self.assertTrue(prop.get("craft_ao"))
            for m in mats[2:]:
                self.assertFalse(m.get("craft_ao"), m.name)
            for m, height in ((wall, town_ao.AO_HEIGHT_WALL), (prop, town_ao.AO_HEIGHT_PROP)):
                nt = m.node_tree
                b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
                link = b.inputs["Base Color"].links[0]
                hsv = link.from_node
                self.assertEqual(hsv.type, "ShaderNodeHueSaturation")
                mr = next(n for n in nt.nodes if n.name == "CraftAO_Range")
                self.assertTrue(mr.clamp)
                self.assertEqual(mr.interpolation_type, "SMOOTHSTEP")
                self.assertAlmostEqual(mr.inputs["From Max"].default_value, height)
                self.assertAlmostEqual(mr.inputs["To Min"].default_value, 1.0 - town_ao.AO_STRENGTH)
                self.assertTrue(hsv.inputs["Value"].is_linked)
            wall_hsv = next(n for n in wall.node_tree.nodes if n.name == "CraftAO_Mul")
            self.assertIs(wall_hsv.inputs["Color"].links[0].from_socket, wall._src)
            prop_hsv = next(n for n in prop.node_tree.nodes if n.name == "CraftAO_Mul")
            self.assertEqual(tuple(prop_hsv.inputs["Color"].default_value), (0.8, 0.4, 0.2, 1.0))
            self.assertEqual(town_ao.apply(), {"materials": 0, "nodes": 0})
        finally:
            town_ao.bpy = old


class TestApplyEevee(unittest.TestCase):
    def test_guards_missing_and_unwritable(self):
        class EE:
            use_raytracing = False
            use_fast_gi = False
            fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
            fast_gi_distance = 1.0
            fast_gi_resolution = "1"
            use_shadows = False
            shadow_resolution_scale = 0.5

            @property
            def gi_diffuse_bounces(self):
                return 0

            @gi_diffuse_bounces.setter
            def gi_diffuse_bounces(self, v):
                raise TypeError("unsupported")

        class Scene:
            eevee = EE()

        applied = town_ao.apply_eevee(Scene())
        self.assertNotIn("gi_diffuse_bounces", applied)
        self.assertNotIn("shadow_step_count", applied)
        self.assertEqual(applied["use_raytracing"], True)
        self.assertEqual(applied["fast_gi_method"], "GLOBAL_ILLUMINATION")
        self.assertEqual(applied["fast_gi_distance"], 4.0)
        self.assertEqual(applied["use_shadows"], True)
        self.assertEqual(town_ao.apply_eevee(None), {})
        self.assertEqual(town_ao.apply_eevee(type("S", (), {})()), {})


if __name__ == "__main__":
    unittest.main()

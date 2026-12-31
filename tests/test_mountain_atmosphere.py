"""Pure-python tests for phewa.mountain_atmosphere (no bpy at import)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import mountain_atmosphere as ma  # noqa: E402


class TestAerialMix(unittest.TestCase):
    def test_zero_at_or_before_start(self):
        for d in (-1000.0, 0.0, 1499.9, 1500.0):
            self.assertEqual(ma.aerial_mix(d), 0.0)

    def test_matches_exponential_formula(self):
        for d in (1500.0, 2000.0, 5300.0, 20000.0):
            want = 0.55 * (1.0 - __import__("math").exp(-max(0.0, d - 1500.0) / 3800.0))
            self.assertAlmostEqual(ma.aerial_mix(d), want, places=12)
        self.assertAlmostEqual(ma.aerial_mix(2500.0, 1000.0, 1500.0, 0.3),
                               0.3 * (1.0 - __import__("math").exp(-1.0)), places=12)

    def test_monotonic_and_bounded(self):
        prev = 0.0
        for d in range(-500, 20001, 100):
            f = ma.aerial_mix(d)
            self.assertGreaterEqual(f, prev - 1e-15)
            self.assertGreaterEqual(f, 0.0)
            self.assertLessEqual(f, 0.55)
            prev = f
        self.assertAlmostEqual(ma.aerial_mix(1e9), 0.55, places=6)

    def test_edge_args(self):
        self.assertEqual(ma.aerial_mix(5000.0, max=0.0), 0.0)
        self.assertEqual(ma.aerial_mix(5000.0, start=1000.0, scale=0.0, max=0.3), 0.3)
        self.assertEqual(ma.aerial_mix(float("nan")), 0.0)
        self.assertEqual(ma.aerial_mix(5000.0, max=-1.0), 0.0)
        self.assertEqual(ma.aerial_mix("3000"), ma.aerial_mix(3000.0))

    def test_deterministic(self):
        for d in (0.0, 1400.0, 3333.0, 9000.0):
            self.assertEqual(ma.aerial_mix(d), ma.aerial_mix(d))


class TestTints(unittest.TestCase):
    def test_horizon_color_endpoints_and_bounds(self):
        lo = ma.horizon_color(-20.0)
        self.assertEqual(lo, ma.horizon_color(0.0))
        hi = ma.horizon_color(45.0)
        self.assertEqual(hi, ma.horizon_color(200.0))
        self.assertEqual(lo, ma.HORIZON_TINT)
        self.assertEqual(hi, ma.SHADOW_TINT)
        # warm horizon (r > b) -> cool lavender aloft (b > r)
        self.assertGreater(lo[0], lo[2])
        self.assertGreater(hi[2], hi[0])
        prev = lo
        for e in range(0, 46, 3):
            c = ma.horizon_color(e)
            for ch in c:
                self.assertGreaterEqual(ch, 0.0)
                self.assertLessEqual(ch, 1.0)
            self.assertLessEqual(c[0], prev[0] + 1e-12)
            self.assertGreaterEqual(c[2], prev[2] - 1e-12)
            prev = c
        self.assertEqual(ma.horizon_color(float("nan")), ma.horizon_color(0.0))

    def test_aerial_tint_bounds_and_determinism(self):
        for d in (-100.0, 0.0, 1500.0, 4000.0, 8000.0, 50000.0):
            for lit in (-1.0, 0.0, 0.5, 1.0, 2.0):
                for elev in (-10.0, 0.0, 20.0, 90.0):
                    c = ma.aerial_tint(d, lit, elev)
                    self.assertEqual(c, ma.aerial_tint(d, lit, elev))
                    self.assertEqual(len(c), 3)
                    for ch in c:
                        self.assertGreaterEqual(ch, 0.0)
                        self.assertLessEqual(ch, 1.0)

    def test_aerial_tint_lit_and_distance_axes(self):
        shadow = ma.aerial_tint(0.0, lit=0.0)
        warm = ma.aerial_tint(0.0, lit=1.0)
        self.assertEqual(shadow, ma.SHADOW_TINT)
        self.assertEqual(warm, ma.WARM_TINT)
        self.assertGreater(warm[0], warm[2])
        self.assertGreater(shadow[2], shadow[0])
        # lit clamped at both ends
        self.assertEqual(ma.aerial_tint(0.0, lit=-5.0), shadow)
        self.assertEqual(ma.aerial_tint(0.0, lit=5.0), warm)
        # at zero distance no airlight pull; at far distance tint drifts toward horizon colour
        far = ma.aerial_tint(100000.0, lit=1.0, elev_deg=0.0)
        near = ma.aerial_tint(0.0, lit=1.0, elev_deg=0.0)
        self.assertNotEqual(far, near)
        want = tuple(near[i] + (ma.HORIZON_TINT[i] - near[i]) * 0.35 for i in range(3))
        for i in range(3):
            self.assertAlmostEqual(far[i], want[i], places=9)
        # monotone drift from near to far (distance to horizon airlight shrinks)
        def dist_to_air(c, air=ma.HORIZON_TINT):
            return sum(abs(c[i] - air[i]) for i in range(3))
        prev = dist_to_air(ma.aerial_tint(0.0, lit=0.8, elev_deg=0.0))
        for d in range(1400, 14000, 400):
            cur = dist_to_air(ma.aerial_tint(d, lit=0.8, elev_deg=0.0))
            self.assertLessEqual(cur, prev + 1e-12)
            prev = cur

    def test_hex_to_linear(self):
        self.assertEqual(ma.hex_to_linear("#000000"), (0.0, 0.0, 0.0))
        self.assertEqual(ma.hex_to_linear("#ffffff"), (1.0, 1.0, 1.0))
        with self.assertRaises(ValueError):
            ma.hex_to_linear("nope")


class TestTargets(unittest.TestCase):
    def test_positives(self):
        for name in (
            "him_snow", "him_shoulder", "him_mid", "him_foothill", "him_range",
            "him_range_far", "him_far_range_east", "him_dem",
            "town_hills_near", "town_hills_mid", "town_hills_far",
        ):
            self.assertTrue(ma.is_target(name), name)
            self.assertIsNotNone(ma.grade_for(name), name)
            tint = ma.material_tint(name)
            self.assertEqual(len(tint), 3)
            for ch in tint:
                self.assertTrue(0.0 <= ch <= 1.0)

    def test_negatives(self):
        for name in (
            None, "", "   ", "town_ground", "town_nbrick", "town_lake", "him",
            "town_hill", "hills_far", "him_fog_card", "town_hills_fog_0", "town_hills_fog_3",
            "him_cloud_card", "him_terrain_card", "him_sky", "town_hills_forest_card",
            "him_emission", "town_hills_mist_card",
        ):
            self.assertFalse(ma.is_target(name), name)
            self.assertIsNone(ma.grade_for(name), name)
            self.assertIsNone(ma.material_tint(name), name)

    def test_grade_values(self):
        self.assertEqual(ma.grade_for("him_range_far")["max"], 0.20)
        self.assertEqual(ma.grade_for("him_far_range_west")["max"], 0.20)
        self.assertEqual(ma.grade_for("him_far_range_west"), ma.grade_for("him_range_far"))
        self.assertEqual(ma.grade_for("town_hills_far")["max"], 0.40)
        self.assertEqual(ma.grade_for("town_hills_mid")["max"], 0.22)
        self.assertEqual(ma.grade_for("town_hills_near")["max"], 0.08)
        # dark/dense far hills slightly more hazed than far snow range
        self.assertGreater(ma.grade_for("town_hills_far")["max"], ma.grade_for("him_range_far")["max"])
        # grade_for returns a copy (mutating does not leak)
        g = ma.grade_for("him_snow")
        g["max"] = 9.0
        self.assertNotEqual(ma.grade_for("him_snow")["max"], 9.0)
        for name, g in (("him_far_range_x", ma.grade_for("him_far_range_x")),
                        ("town_hills_extra", ma.grade_for("town_hills_extra")),
                        ("him_unknown", ma.grade_for("him_unknown"))):
            self.assertGreater(g["max"], 0.0, name)
            self.assertLessEqual(g["max"], 0.40, name)
            self.assertGreater(g["scale"], 0.0, name)


# ------------------------------------------------------------------ fake bpy for apply()
class _Sock:
    def __init__(self, default=0.0):
        self.default_value = default
        self._ls = []
        self.owner = None

    @property
    def links(self):
        return self._ls

    @property
    def is_linked(self):
        return bool(self._ls)


class _Link:
    def __init__(self, src):
        self.from_socket = src
        self.from_node = src.owner


class _IO(dict):
    def __init__(self, names, default=0.0):
        super().__init__((k, _Sock(default)) for k in names)

    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)


_NODE_IO = {
    "ShaderNodeNewGeometry": ((), ("Position", "Normal")),
    "ShaderNodeVectorMath": (("0", "1"), ("Vector", "Value")),
    "ShaderNodeMapRange": (("Value", "From Min", "From Max", "To Min", "To Max"), ("Result",)),
    "ShaderNodeMix": (tuple(str(i) for i in range(8)), ()),  # 8 inputs; 3 outputs added below
    "BSDF_PRINCIPLED": (("Base Color", "Emission Color", "Emission Strength"), ()),
    "OUTPUT_MATERIAL": ((), ()),
    "ShaderNodeRGB": ((), ("Color",)),
    "ShaderNodeEmission": (("Color", "Strength"), ()),
}


class _Node:
    def __init__(self, ntype):
        self.type = ntype
        self.name = ntype
        ins, outs = _NODE_IO[ntype]
        self.inputs = _IO(ins)
        self.outputs = _IO(outs)
        if ntype == "ShaderNodeMix":
            self.outputs = _IO(("Result", "Result_1", "Result_2"))
        if ntype == "ShaderNodeVectorMath":
            self.operation = "ADD"
        if ntype == "ShaderNodeMapRange":
            self.clamp = False
            self.interpolation_type = "LINEAR"
        if ntype == "ShaderNodeMix":
            self.data_type = "FLOAT"
            self.blend_type = "MIX"
        for sock in list(self.inputs.values()) + list(self.outputs.values()):
            sock.owner = self


class _Links:
    def __init__(self, tree):
        self.tree = tree

    def new(self, src, dst):
        # real Blender: a new link into an already-linked single input replaces the old link
        for lk in list(dst._ls):
            dst._ls.remove(lk)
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
        if ntype not in _NODE_IO:
            raise KeyError("unsupported node type in fake bpy: %s" % ntype)
        n = _Node(ntype)
        n.name = "%s_%d" % (ntype, len(self._items))
        self._items.append(n)
        return n

    def __iter__(self):
        return iter(self._items)

    def __len__(self):
        return len(self._items)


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


def _principled_mat(name, linked_base=True, linked_emission=True, users=1, base=(0.8, 0.4, 0.2, 1.0)):
    m = _Mat(name, users=users, nodes=("BSDF_PRINCIPLED", "OUTPUT_MATERIAL"))
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Emission Strength"].default_value = 0.6
    if linked_base:
        rgb = nt.nodes.new("ShaderNodeRGB")
        nt.links.new(rgb.outputs["Color"], b.inputs["Base Color"])
        m._base_src = rgb.outputs["Color"]
    else:
        b.inputs["Base Color"].default_value = base
    if linked_emission:
        rgb2 = nt.nodes.new("ShaderNodeRGB")
        nt.links.new(rgb2.outputs["Color"], b.inputs["Emission Color"])
        m._em_src = rgb2.outputs["Color"]
    else:
        b.inputs["Emission Color"].default_value = (0.1, 0.1, 0.1, 1.0)
    return m


class TestApplyWithFakeBpy(unittest.TestCase):
    def _scene(self):
        snow = _principled_mat("him_snow", linked_base=True, linked_emission=True)
        far = _principled_mat("him_range_far", linked_base=False, linked_emission=False)
        far_e = _principled_mat("him_far_range_east", linked_base=True, linked_emission=False)
        h_far = _principled_mat("town_hills_far", linked_base=True, linked_emission=True)
        h_mid = _principled_mat("town_hills_mid", linked_base=True, linked_emission=False)
        h_near = _principled_mat("town_hills_near", linked_base=False, linked_emission=False)
        # non-targets / skipped
        dem = _Mat("him_dem", nodes=("ShaderNodeEmission", "OUTPUT_MATERIAL"))
        fog = _Mat("town_hills_fog_0", nodes=("ShaderNodeEmission", "OUTPUT_MATERIAL"))
        cloud = _principled_mat("him_cloud_card")
        ground = _principled_mat("town_ground")
        unused = _principled_mat("him_mid", users=0)
        tagged = _principled_mat("him_shoulder")
        tagged["craft_atmos"] = True
        mats = [snow, far, far_e, h_far, h_mid, h_near, dem, fog, cloud, ground, unused, tagged]
        return dict(snow=snow, far=far, far_e=far_e, h_far=h_far, h_mid=h_mid, h_near=h_near,
                    dem=dem, fog=fog, cloud=cloud, ground=ground, unused=unused, tagged=tagged,
                    mats=mats)

    def test_runtime_error_without_bpy(self):
        old = ma.bpy
        ma.bpy = None
        try:
            with self.assertRaises(RuntimeError):
                ma.apply()
            with self.assertRaises(RuntimeError):
                ma.apply({"haze": {"start": 1.0}})
        finally:
            ma.bpy = old

    def test_apply_wraps_tags_and_is_idempotent(self):
        sc = self._scene()
        old = ma.bpy
        ma.bpy = type("B", (), {"data": _Data(sc["mats"])})()
        try:
            before = {id(m): len(m.node_tree.nodes) for m in sc["mats"]}
            stats = ma.apply()
            self.assertEqual(stats, {"materials": 6, "nodes": 38, "no_haze": 6})
            for key in ("snow", "far", "far_e", "h_far", "h_mid", "h_near"):
                m = sc[key]
                self.assertTrue(m.get("craft_atmos"), key)
                self.assertTrue(m.get("no_haze"), key)
                added = len(m.node_tree.nodes) - before[id(m)]
                self.assertLessEqual(added, 10, key)
                self.assertGreaterEqual(added, 6, key)
                b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                mix = b.inputs["Base Color"].links[0].from_node
                self.assertEqual(mix.type, "ShaderNodeMix")
                self.assertEqual(mix.data_type, "RGBA")
                self.assertEqual(len(b.inputs["Base Color"].links), 1)
                # A input preserves the original Base Color link (or its default when unlinked)
                if getattr(m, "_base_src", None) is not None:
                    self.assertIs(mix.inputs[6].links[0].from_socket, m._base_src)
                else:
                    self.assertEqual(tuple(mix.inputs[6].default_value), (0.8, 0.4, 0.2, 1.0))
                # B input is the material tint (linear rgb, alpha 1)
                tint = ma.material_tint(key_name := m.name)
                got = tuple(mix.inputs[7].default_value)
                self.assertEqual(got, (tint[0], tint[1], tint[2], 1.0), key_name)
                # factor chain: MapRange fed by LENGTH of XY-flattened eye-relative position
                mr = next(n for n in m.node_tree.nodes if n.name == "MtnAtmos_Range")
                self.assertTrue(mr.clamp)
                self.assertIs(mix.inputs[0].links[0].from_socket, mr.outputs["Result"])
                grade = ma.grade_for(m.name)
                self.assertAlmostEqual(mr.inputs["From Min"].default_value, grade["start"])
                self.assertAlmostEqual(mr.inputs["From Max"].default_value,
                                       grade["start"] + ma.MAPRANGE_TAIL * grade["scale"])
                self.assertAlmostEqual(mr.inputs["To Min"].default_value, 0.0)
                self.assertAlmostEqual(mr.inputs["To Max"].default_value, grade["max"])
                ln = mr.inputs["Value"].links[0].from_node
                self.assertEqual(ln.type, "ShaderNodeVectorMath")
                self.assertEqual(ln.operation, "LENGTH")
                flat = ln.inputs[0].links[0].from_node
                self.assertEqual(flat.operation, "MULTIPLY")
                self.assertEqual(tuple(flat.inputs[1].default_value), (1.0, 1.0, 0.0))
                sub = flat.inputs[0].links[0].from_node
                self.assertEqual(sub.operation, "SUBTRACT")
                self.assertEqual(tuple(sub.inputs[1].default_value), ma.FALLBACK_EYE[:2] + (0.0,))
                self.assertEqual(sub.inputs[0].links[0].from_node.type, "ShaderNodeNewGeometry")

            # linked emission graded too; unlinked emission untouched
            for key in ("snow", "h_far"):
                m = sc[key]
                b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                emix = b.inputs["Emission Color"].links[0].from_node
                self.assertEqual(emix.type, "ShaderNodeMix")
                self.assertIs(emix.inputs[6].links[0].from_socket, m._em_src)
                self.assertIs(emix.inputs[0].links[0].from_socket,
                              next(n for n in m.node_tree.nodes if n.name == "MtnAtmos_Range").outputs["Result"])
            for key in ("far", "far_e", "h_mid", "h_near"):
                m = sc[key]
                b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                self.assertEqual(tuple(b.inputs["Emission Color"].default_value), (0.1, 0.1, 0.1, 1.0))
                self.assertEqual(len(b.inputs["Emission Color"].links), 0)

            # hills vs mountain grading params
            mr_h = next(n for n in sc["h_far"].node_tree.nodes if n.name == "MtnAtmos_Range")
            self.assertAlmostEqual(mr_h.inputs["To Max"].default_value, 0.40)
            self.assertAlmostEqual(mr_h.inputs["From Min"].default_value, ma._HILLS["start"])
            mr_m = next(n for n in sc["far"].node_tree.nodes if n.name == "MtnAtmos_Range")
            self.assertAlmostEqual(mr_m.inputs["To Max"].default_value, 0.20)
            self.assertAlmostEqual(mr_m.inputs["From Min"].default_value, ma._MOUNTAIN["start"])

            # untouched materials
            for key in ("dem", "fog", "cloud", "ground", "unused", "tagged"):
                m = sc[key]
                if key != "tagged":
                    self.assertFalse(m.get("craft_atmos"), key)
                self.assertEqual(len(m.node_tree.nodes), before[id(m)], key)
            self.assertFalse(sc["dem"].get("no_haze"))
            self.assertEqual(sc["tagged"]["craft_atmos"], True)

            # idempotent
            counts = {id(m): len(m.node_tree.nodes) for m in sc["mats"]}
            self.assertEqual(ma.apply(), {"materials": 0, "nodes": 0, "no_haze": 0})
            self.assertEqual({id(m): len(m.node_tree.nodes) for m in sc["mats"]}, counts)
        finally:
            ma.bpy = old

    def test_lk_accepted_and_user_only(self):
        m = _principled_mat("him_mid", linked_base=True, linked_emission=False, users=2)
        old = ma.bpy
        ma.bpy = type("B", (), {"data": _Data([m])})()
        try:
            st = ma.apply({"haze": {"color": "#dba98c", "start": 40.0, "scale": 200.0, "max": 0.5}})
            self.assertEqual(st, {"materials": 1, "nodes": 6, "no_haze": 1})
            self.assertEqual(ma.apply(None), {"materials": 0, "nodes": 0, "no_haze": 0})
        finally:
            ma.bpy = old


if __name__ == "__main__":
    unittest.main()

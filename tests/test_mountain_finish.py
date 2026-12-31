"""Pure-python tests for phewa.mountain_finish (no Blender/bpy required)."""
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import mountain_finish as mf  # noqa: E402


class TestHelpers(unittest.TestCase):
    def test_rim_factor_bounds_monotonic(self):
        for power in (0.5, 1.0, 2.4, 4.0):
            for strength in (0.0, 0.1, 0.22, 0.35, 0.9, -0.2):
                prev = -1.0
                cap = max(0.0, min(strength, mf.RIM_MAX))
                for k in range(41):
                    f = k / 40.0
                    r = mf.rim_factor(f, power, strength)
                    self.assertEqual(r, mf.rim_factor(f, power, strength))
                    self.assertGreaterEqual(r, 0.0)
                    self.assertLessEqual(r, cap + 1e-12)
                    self.assertGreaterEqual(r, prev)
                    prev = r
        self.assertEqual(mf.rim_factor(0.0), 0.0)
        self.assertAlmostEqual(mf.rim_factor(1.0, 2.4, 0.22), 0.22)
        self.assertAlmostEqual(mf.rim_factor(1.0, 2.4, 5.0), mf.RIM_MAX)
        self.assertLessEqual(mf.RIM_STRENGTH, 0.35)
        self.assertEqual(mf.rim_factor(2.0, 2.4, 0.22), mf.rim_factor(1.0, 2.4, 0.22))

    def test_glint_roughness_clamped(self):
        self.assertAlmostEqual(mf.glint_roughness(0.95), 0.95 * 0.88)
        self.assertEqual(mf.glint_roughness(0.1), 0.28)
        self.assertAlmostEqual(mf.glint_roughness(2.0), 0.88)
        self.assertEqual(mf.glint_roughness(2.0, 0.0), 0.95)
        for base in (0.0, 0.3, 0.6, 0.95, 1.0):
            for amount in (0.0, 0.12, 0.5, 1.0):
                r = mf.glint_roughness(base, amount)
                self.assertEqual(r, mf.glint_roughness(base, amount))
                self.assertGreaterEqual(r, 0.28)
                self.assertLessEqual(r, 0.95)

    def test_shadow_fill_tint(self):
        self.assertEqual(mf.shadow_fill(1.0), (1.0, 1.0, 1.0))
        full = mf.shadow_fill(0.0, amount=1.0)
        self.assertAlmostEqual(full[0], 0.78)
        self.assertAlmostEqual(full[1], 0.84)
        self.assertAlmostEqual(full[2], 1.0)
        prev = mf.shadow_fill(0.0)
        for k in range(21):
            cur = mf.shadow_fill(k / 20.0)
            self.assertEqual(cur, mf.shadow_fill(k / 20.0))
            for c0, c1 in zip(prev, cur):
                self.assertGreaterEqual(c1, c0 - 1e-12)
            prev = cur
        for c in mf.shadow_fill(0.0, amount=0.18):
            self.assertGreaterEqual(c, 0.9)
            self.assertLessEqual(c, 1.0)

    def test_mountain_target(self):
        for name in ("him_dem", "him_range_far", "him_far_range_a_mat", "HIM_FAR_RANGE_C"):
            self.assertTrue(mf.mountain_target(name), name)
        for name in (None, "", "him_snow", "him_shoulder", "him_foothill", "him_hill",
                     "him_forest", "him_far_range_cloud", "fog_him_range_far", "town_hill"):
            self.assertFalse(mf.mountain_target(name), name)


# ------------------------------------------------------------------ minimal fake bpy
class _Sock:
    def __init__(self, default=0.0):
        self.default_value = default
        self.links = []

    @property
    def is_linked(self):
        return bool(self.links)


class _Sockets:
    def __init__(self, named, ordered=None):
        self._named = named
        self._ordered = ordered if ordered is not None else list(named.values())

    def __getitem__(self, k):
        if isinstance(k, int):
            return self._ordered[k]
        return self._named[k]

    def __contains__(self, k):
        if isinstance(k, str):
            return k in self._named
        return len(self._ordered) > k

    def __iter__(self):
        return iter(self._ordered)


class _Node:
    def __init__(self, ntype, inputs, outputs):
        self.type = ntype
        self.inputs = inputs
        self.outputs = outputs
        for s in list(outputs):
            if isinstance(s, _Sock):
                s.node = self


class _Nodes(list):
    def new(self, idname):
        if idname == "ShaderNodeLayerWeight":
            n = _Node("LAYER_WEIGHT",
                      _Sockets({"Blend": _Sock(0.5), "Normal": _Sock()}),
                      _Sockets({"Fresnel": _Sock(), "Facing": _Sock()}))
        elif idname == "ShaderNodeMath":
            n = _Node("MATH", _Sockets({}, [_Sock(), _Sock(), _Sock()]), _Sockets({}, [_Sock()]))
            n.operation = None
            n.use_clamp = False
        elif idname == "ShaderNodeMix":
            ins = [_Sock() for _ in range(8)]
            n = _Node("MIX", _Sockets({}, ins), _Sockets({}, [_Sock(), _Sock(), _Sock()]))
            n.data_type = "FLOAT"
            n.blend_type = "MIX"
        elif idname == "ShaderNodeNewGeometry":
            n = _Node("NEW_GEOMETRY", _Sockets({}),
                      _Sockets({"Position": _Sock(), "Normal": _Sock()}))
        elif idname == "ShaderNodeSeparateXYZ":
            n = _Node("SEP_XYZ", _Sockets({"Vector": _Sock()}, [_Sock()]),
                      _Sockets({"X": _Sock(), "Y": _Sock(), "Z": _Sock()}))
        elif idname == "ShaderNodeMapRange":
            names = ("Value", "From Min", "From Max", "To Min", "To Max")
            n = _Node("MAP_RANGE", _Sockets({k: _Sock() for k in names}),
                      _Sockets({"Result": _Sock()}))
            n.clamp = False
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
    def __init__(self, name, users=1, principled=True, base_linked=False, em_linked=False,
                 rough=0.95, rough_linked=False, em_default=(0.1, 0.1, 0.1, 1.0),
                 base_default=(0.5, 0.5, 0.5, 1.0)):
        super().__init__()
        self.name = name
        self.users = users
        self.use_nodes = True
        self.node_tree = _Tree()
        nt = self.node_tree
        if principled:
            b = _Node("BSDF_PRINCIPLED", _Sockets({
                "Base Color": _Sock(base_default),
                "Roughness": _Sock(rough),
                "Emission Color": _Sock(em_default),
                "Emission Strength": _Sock(0.44),
            }), _Sockets({}))
            nt.nodes.append(b)
            self.bsdf = b
            self.old_base = self.old_em = self.old_rough = None
            if base_linked:
                src = _Node("TEX_IMAGE", _Sockets({}), _Sockets({"Color": _Sock()}))
                nt.nodes.append(src)
                self.old_base = src.outputs["Color"]
                nt.links.new(self.old_base, b.inputs["Base Color"])
            if em_linked:
                src = _Node("TEX_IMAGE", _Sockets({}), _Sockets({"Color": _Sock()}))
                nt.nodes.append(src)
                self.old_em = src.outputs["Color"]
                nt.links.new(self.old_em, b.inputs["Emission Color"])
            if rough_linked:
                src = _Node("TEX_IMAGE", _Sockets({}), _Sockets({"Color": _Sock()}))
                nt.nodes.append(src)
                self.old_rough = src.outputs["Color"]
                nt.links.new(self.old_rough, b.inputs["Roughness"])
        else:
            self.bsdf = None


class _Data:
    def __init__(self, mats):
        self.materials = mats


class _FakeBpy:
    def __init__(self, mats):
        self.data = _Data(mats)


def _run(mats):
    with mock.patch.object(mf, "bpy", _FakeBpy(mats)):
        return mf.apply()


class TestApplyGuard(unittest.TestCase):
    def test_apply_without_bpy_raises(self):
        with mock.patch.object(mf, "bpy", None):
            with self.assertRaises(RuntimeError):
                mf.apply()


class TestApplyFake(unittest.TestCase):
    def _mats(self):
        dem = _Mat("him_dem", base_linked=True, em_linked=True, rough=0.8)
        far = _Mat("him_range_far", base_linked=True, em_linked=False, rough=0.95)
        fara = _Mat("him_far_range_a_mat", base_linked=False, em_linked=False,
                    rough=0.5, rough_linked=True)
        hill = _Mat("him_hill")
        forest = _Mat("him_forest")
        cloud = _Mat("him_far_range_cloud")
        fog = _Mat("fog_mat")
        snow = _Mat("him_snow")
        done = _Mat("him_far_range_done")
        done["craft_finish"] = True
        unused = _Mat("him_far_range_unused", users=0)
        nop = _Mat("him_far_range_nop", principled=False)
        return [dem, far, fara, hill, forest, cloud, fog, snow, done, unused, nop]

    def test_target_selection_counts_and_budget(self):
        mats = self._mats()
        stats = _run(mats)
        self.assertEqual(stats, {"materials": 3, "nodes": 24})
        for m in (mats[0], mats[1], mats[2]):
            self.assertTrue(m.get("craft_finish"), m.name)
            added = [n for n in m.node_tree.nodes if n.type in
                     ("LAYER_WEIGHT", "MATH", "MIX", "NEW_GEOMETRY", "SEP_XYZ", "MAP_RANGE")]
            self.assertLessEqual(len(added), mf.MAX_NODES)
            self.assertEqual(len(added), 8, m.name)
        for m in mats[3:]:
            if m.name == "him_far_range_done":
                self.assertTrue(m.get("craft_finish"))
                self.assertEqual(len(m.node_tree.nodes), 1)
                continue
            self.assertFalse(m.get("craft_finish"), m.name)
            self.assertFalse(any(n.type in ("LAYER_WEIGHT", "MAP_RANGE")
                                 for n in m.node_tree.nodes), m.name)

    def test_wiring_preserves_existing_links(self):
        mats = self._mats()
        dem, far, fara = mats[:3]
        _run(mats)

        # --- linked Emission Color wrapped by ADD mix with gold and rim factor
        nt = dem.node_tree
        b = dem.bsdf
        self.assertTrue(b.inputs["Emission Color"].is_linked)
        add = b.inputs["Emission Color"].links[0].from_socket.node
        self.assertEqual((add.type, add.data_type, add.blend_type), ("MIX", "RGBA", "ADD"))
        self.assertIs(add.inputs[6].links[0].from_socket, dem.old_em)
        self.assertEqual(len(dem.old_em.links), 1)
        gold = add.inputs[7].default_value
        self.assertAlmostEqual(gold[0], 1.0, places=3)
        self.assertGreater(gold[1], gold[2])
        fac = add.inputs[0].links[0].from_socket
        mul = fac.node
        self.assertEqual((mul.type, mul.operation), ("MATH", "MULTIPLY"))
        self.assertTrue(mul.use_clamp)
        self.assertAlmostEqual(mul.inputs[1].default_value, mf.RIM_STRENGTH)
        pw = mul.inputs[0].links[0].from_socket.node
        self.assertEqual((pw.type, pw.operation), ("MATH", "POWER"))
        self.assertAlmostEqual(pw.inputs[1].default_value, mf.RIM_POWER)
        lw = pw.inputs[0].links[0].from_socket.node
        self.assertEqual(lw.type, "LAYER_WEIGHT")
        self.assertEqual(pw.inputs[0].links[0].from_socket, lw.outputs["Facing"])
        self.assertLessEqual(mf.RIM_STRENGTH, 0.35)
        # emission strength untouched
        self.assertAlmostEqual(b.inputs["Emission Strength"].default_value, 0.44)

        # --- unlinked Emission Color: old default kept in mix A, mix output now drives socket
        nt = far.node_tree
        b = far.bsdf
        add = b.inputs["Emission Color"].links[0].from_socket.node
        self.assertEqual(add.blend_type, "ADD")
        self.assertFalse(add.inputs[6].is_linked)
        self.assertEqual(tuple(add.inputs[6].default_value), (0.1, 0.1, 0.1, 1.0))

        # --- Base Color: existing link preserved and wrapped by MULTIPLY mix
        mul = dem.bsdf.inputs["Base Color"].links[0].from_socket.node
        self.assertEqual((mul.type, mul.blend_type), ("MIX", "MULTIPLY"))
        self.assertIs(mul.inputs[6].links[0].from_socket, dem.old_base)
        self.assertEqual(len(dem.old_base.links), 1)
        tint = mul.inputs[7].default_value
        self.assertAlmostEqual(tint[0], mf.shadow_fill(0.0)[0])
        self.assertAlmostEqual(tint[1], mf.shadow_fill(0.0)[1])
        self.assertAlmostEqual(tint[2], 1.0)
        mr = mul.inputs[0].links[0].from_socket.node
        self.assertEqual(mr.type, "MAP_RANGE")
        self.assertTrue(mr.clamp)
        sep = mr.inputs["Value"].links[0].from_socket.node
        self.assertEqual(sep.type, "SEP_XYZ")
        geo = sep.inputs[0].links[0].from_socket.node
        self.assertEqual(geo.type, "NEW_GEOMETRY")

        # --- unlinked Base Color default is fed into the multiply mix
        mul_a = fara.bsdf.inputs["Base Color"].links[0].from_socket.node
        self.assertFalse(mul_a.inputs[6].is_linked)
        self.assertEqual(tuple(mul_a.inputs[6].default_value), (0.5, 0.5, 0.5, 1.0))

    def test_roughness_and_idempotence(self):
        mats = self._mats()
        dem, far, fara = mats[:3]
        old_rough_src = fara.old_rough
        _run(mats)
        # unlinked roughness lowered via helper constant (no nodes)
        self.assertAlmostEqual(dem.bsdf.inputs["Roughness"].default_value, mf.glint_roughness(0.8))
        self.assertAlmostEqual(far.bsdf.inputs["Roughness"].default_value, mf.glint_roughness(0.95))
        self.assertAlmostEqual(far.bsdf.inputs["Roughness"].default_value, 0.836)
        # linked roughness left alone
        self.assertTrue(fara.bsdf.inputs["Roughness"].is_linked)
        self.assertIs(fara.bsdf.inputs["Roughness"].links[0].from_socket, old_rough_src)
        # idempotent second call
        before = [len(m.node_tree.nodes) for m in mats]
        stats2 = _run(mats)
        self.assertEqual(stats2, {"materials": 0, "nodes": 0})
        self.assertEqual([len(m.node_tree.nodes) for m in mats], before)


if __name__ == "__main__":
    unittest.main()

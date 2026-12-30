"""Unit tests for bounce/core/realism/surface_normal.py (feature 11, R6 + R15)."""
import copy
import math
import unittest

from bounce.core.realism import surface_normal as sn

R = math.radians


def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return ((1, 0, 0), (0, c, -s), (0, s, c))


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, 0, s), (0, 1, 0), (-s, 0, c))


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, -s, 0), (s, c, 0), (0, 0, 1))


def _mm(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _mv(a, v):
    return tuple(sum(a[i][k] * v[k] for k in range(3)) for i in range(3))


def up_from(pitch, roll, yaw):
    """World up vector after torso delta [-pitch, +roll, 0] on a character facing yaw."""
    return _mv(_rz(yaw), _mv(_ry(roll), _mv(_rx(-pitch), (0.0, 0.0, 1.0))))


def r6_frame(t, root=(0.0, 0.0, 0.0, 0.0), joints=None):
    if joints is None:
        joints = {"Torso": [0.1, 0.2, 0.3], "Head": [-0.05, 0.02, 0.1],
                  "Left Arm": [0.0, 0.0, 0.0], "Right Arm": [0.0, 0.0, 0.0],
                  "Left Leg": [0.0, 0.0, 0.0], "Right Leg": [0.0, 0.0, 0.0]}
    return {"t": t, "root": list(root), "joints": {k: list(v) for k, v in joints.items()}}


def r15_frame(t, root=(0.0, 0.0, 0.0, 0.0), joints=None, r15=None):
    fr = r6_frame(t, root, joints)
    if r15 is None:
        r15 = {"LowerTorso": [0.02, 0.0, 0.0], "UpperTorso": [0.03, 0.0, 0.05], "Head": [0.0, 0.0, 0.0],
               "LeftUpperArm": [0.0, 0.0, 0.0], "RightUpperArm": [0.0, 0.0, 0.0]}
    fr["r15_joints"] = {k: list(v) for k, v in r15.items()}
    return fr


def win(t0, t1, normal, point=None, blend=0.0):
    w = {"t0": t0, "t1": t1, "normal": list(normal), "blend": blend}
    if point is not None:
        w["point"] = list(point)
    return w


class TestSurfaceNormal(unittest.TestCase):
    def test_empty_and_no_surfaces(self):
        self.assertEqual(sn.apply([]), [])
        frames = [r6_frame(0.0), r6_frame(1.0)]
        out = sn.apply(frames, "R6", None)
        self.assertEqual(out, frames)
        self.assertIsNot(out, frames)
        self.assertIsNot(out[0], frames[0])
        self.assertEqual(sn.apply(frames, "R6", {"surfaces": []}), frames)
        self.assertEqual(sn.apply(frames, "R15", {"surfaces": []}), frames)

    def test_metadata(self):
        self.assertEqual(sn.NAME, "surface-normal")
        self.assertEqual(sn.RIGS, ("R6", "R15"))
        self.assertTrue(sn.TITLE)
        self.assertIn("surfaces", sn.PARAMS)

    def test_flat_normal_is_identity_r6_and_r15(self):
        params = {"surfaces": [win(0.0, 5.0, [0, 0, 1], blend=0.2)]}
        for frames, rig in (([r6_frame(0.0), r6_frame(1.0, (3.0, -2.0, 1.5, 0.7))], "R6"),
                            ([r15_frame(0.0), r15_frame(1.0, (3.0, -2.0, 1.5, 0.7))], "R15")):
            self.assertEqual(sn.apply(frames, rig, params), frames)
        # non-unit normal, still +z
        params = {"surfaces": [win(0.0, 5.0, [0, 0, 7.5], blend=0.0)]}
        frames = [r6_frame(1.0, (4.0, 4.0, 0.0, 1.2))]
        self.assertEqual(sn.apply(frames, "R6", params), frames)

    def test_forward_slope_pitch_sign_and_gaze_counter_r6(self):
        a = R(20.0)
        n = [0.0, math.sin(a), math.cos(a)]
        frames = [r6_frame(1.0)]
        out = sn.apply(frames, "R6", {"surfaces": [win(0.5, 1.5, n)]})
        torso = out[0]["joints"]["Torso"]
        head = out[0]["joints"]["Head"]
        self.assertAlmostEqual(torso[0], 0.1 - a, places=9)
        self.assertAlmostEqual(torso[1], 0.2, places=9)
        self.assertAlmostEqual(torso[2], 0.3, places=9)
        # head counter-rotates
        self.assertAlmostEqual(head[0], -0.05 + a, places=9)
        self.assertAlmostEqual(head[1], 0.02, places=9)
        self.assertAlmostEqual(head[2], 0.1, places=9)
        # the torso's up vector now points along the normal
        up = up_from(a, 0.0, 0.0)
        for got, want in zip(up, n):
            self.assertAlmostEqual(got, want, places=9)
        # plane through origin at y=0: root z unchanged
        self.assertEqual(out[0]["root"], [0.0, 0.0, 0.0, 0.0])

    def test_roll_sign_r6(self):
        a = R(20.0)
        n = [math.sin(a), 0.0, math.cos(a)]
        out = sn.apply([r6_frame(1.0)], "R6", {"surfaces": [win(0.5, 1.5, n)]})
        torso = out[0]["joints"]["Torso"]
        head = out[0]["joints"]["Head"]
        self.assertAlmostEqual(torso[0], 0.1, places=9)
        self.assertAlmostEqual(torso[1], 0.2 + a, places=9)
        self.assertAlmostEqual(head[0], -0.05, places=9)
        self.assertAlmostEqual(head[1], 0.02 - a, places=9)
        up = up_from(0.0, a, 0.0)
        for got, want in zip(up, n):
            self.assertAlmostEqual(got, want, places=9)

    def test_yaw_frame_and_non_unit_normal(self):
        a = R(20.0)
        yaw = math.pi / 2.0
        # yaw=90deg: forward = (-1, 0, 0); tilt toward forward is world -x
        n = [-math.sin(a), 0.0, math.cos(a)]
        out = sn.apply([r6_frame(1.0, (0.0, 0.0, 0.0, yaw))], "R6",
                       {"surfaces": [win(0.0, 2.0, [3.0 * n[0], 3.0 * n[1], 3.0 * n[2]])]})
        torso = out[0]["joints"]["Torso"]
        self.assertAlmostEqual(torso[0], 0.1 - a, places=9)
        self.assertAlmostEqual(torso[1], 0.2, places=9)
        up = up_from(a, 0.0, yaw)
        for got, want in zip(up, n):
            self.assertAlmostEqual(got, want, places=9)

    def test_root_height_raises_and_lowers(self):
        a = R(20.0)
        # normal leans back (-y): plane rises with y, terrain climbs forward
        n_up = [0.0, -math.sin(a), math.cos(a)]
        out = sn.apply([r6_frame(1.0, (0.0, 2.0, 0.0, 0.0))], "R6",
                       {"surfaces": [win(0.0, 2.0, n_up)]})
        self.assertAlmostEqual(out[0]["root"][2], 2.0 * math.tan(a), places=9)
        self.assertAlmostEqual(out[0]["joints"]["Torso"][0], 0.1 + a, places=9)  # lean back
        # normal leans forward (+y): plane falls with y
        n_dn = [0.0, math.sin(a), math.cos(a)]
        out = sn.apply([r6_frame(1.0, (0.0, 2.0, 0.5, 0.0))], "R6",
                       {"surfaces": [win(0.0, 2.0, n_dn)]})
        self.assertAlmostEqual(out[0]["root"][2], 0.5 - 2.0 * math.tan(a), places=9)
        # same plane, root at x/y along the slope contour: x offset does not change height for a y-slope
        out2 = sn.apply([r6_frame(1.0, (5.0, 2.0, 0.0, 0.0))], "R6",
                        {"surfaces": [win(0.0, 2.0, n_up)]})
        self.assertAlmostEqual(out2[0]["root"][2], 2.0 * math.tan(a), places=9)

    def test_point_and_ground_z(self):
        a = R(20.0)
        n = [0.0, -math.sin(a), math.cos(a)]
        # explicit plane point
        out = sn.apply([r6_frame(1.0, (0.0, 2.0, 0.0, 0.0))], "R6",
                       {"surfaces": [win(0.0, 2.0, n, point=[0.0, 0.0, 1.0])]})
        self.assertAlmostEqual(out[0]["root"][2], 1.0 + 2.0 * math.tan(a), places=9)
        # flat normal, ground_z offsets the whole plane
        frames = [r6_frame(1.0, (0.0, 0.0, 0.0, 0.0))]
        out = sn.apply(frames, "R6", {"ground_z": 2.0, "surfaces": [win(0.0, 2.0, [0, 0, 1])]})
        self.assertAlmostEqual(out[0]["root"][2], 2.0, places=9)
        self.assertEqual(out[0]["joints"], frames[0]["joints"])  # no tilt -> joints untouched
        # flat normal with point -> plane height = point z
        out = sn.apply(frames, "R6", {"surfaces": [win(0.0, 2.0, [0, 0, 1], point=[10.0, 20.0, 3.0])]})
        self.assertAlmostEqual(out[0]["root"][2], 3.0, places=9)
        # ground_z adds to a sloped plane
        out = sn.apply([r6_frame(1.0, (0.0, 2.0, 0.0, 0.0))], "R6",
                       {"ground_z": 1.0, "surfaces": [win(0.0, 2.0, n)]})
        self.assertAlmostEqual(out[0]["root"][2], 1.0 + 2.0 * math.tan(a), places=9)

    def test_wall_tilts_but_does_not_move_root(self):
        frames = [r6_frame(1.0, (5.0, 3.0, 2.0, 0.0))]
        out = sn.apply(frames, "R6", {"surfaces": [win(0.0, 2.0, [1.0, 0.0, 0.0], point=[0.0, 0.0, 0.0])]})
        torso = out[0]["joints"]["Torso"]
        self.assertAlmostEqual(torso[0], 0.1, places=9)
        self.assertAlmostEqual(torso[1], 0.2 + math.pi / 2.0, places=9)
        self.assertEqual(out[0]["root"], [5.0, 3.0, 2.0, 0.0])
        up = up_from(0.0, math.pi / 2.0, 0.0)
        for got, want in zip(up, (1.0, 0.0, 0.0)):
            self.assertAlmostEqual(got, want, places=9)
        # wall facing forward (+y): pure pitch
        out = sn.apply(frames, "R6", {"surfaces": [win(0.0, 2.0, [0.0, 1.0, 0.0])]})
        torso = out[0]["joints"]["Torso"]
        self.assertAlmostEqual(torso[0], 0.1 - math.pi / 2.0, places=9)
        self.assertAlmostEqual(torso[1], 0.2, places=9)
        self.assertEqual(out[0]["root"], [5.0, 3.0, 2.0, 0.0])
        # root at the same x,y with a vertical plane would divide by ~0; must stay finite + unchanged
        for v in out[0]["joints"]["Torso"]:
            self.assertTrue(math.isfinite(v))

    def test_r15_split_and_head_counter(self):
        a = R(20.0)
        n = [math.sin(a), 0.0, math.cos(a)]
        frames = [r15_frame(1.0, (0.0, 2.0, 0.0, 0.0))]
        out = sn.apply(frames, "R15", {"surfaces": [win(0.5, 1.5, [0.0, -math.sin(a), math.cos(a)])]})
        r15 = out[0]["r15_joints"]
        # roll = 0, pitch = -20deg (lean back): torso euler x = -pitch = +20deg, split 40/60
        self.assertAlmostEqual(r15["LowerTorso"][0], 0.02 + 0.4 * a, places=9)
        self.assertAlmostEqual(r15["UpperTorso"][0], 0.03 + 0.6 * a, places=9)
        self.assertAlmostEqual(r15["LowerTorso"][1], 0.0, places=9)
        self.assertAlmostEqual(r15["UpperTorso"][1], 0.0, places=9)
        # head counter full
        self.assertAlmostEqual(r15["Head"][0], -a, places=9)
        # semantic Torso untouched
        self.assertEqual(out[0]["joints"]["Torso"], frames[0]["joints"]["Torso"])
        self.assertAlmostEqual(out[0]["root"][2], 2.0 * math.tan(a), places=9)

        # sideways normal: roll split 40/60 with sign, head counter -roll
        out = sn.apply([r15_frame(1.0)], "R15", {"surfaces": [win(0.5, 1.5, n)]})
        r15 = out[0]["r15_joints"]
        self.assertAlmostEqual(r15["LowerTorso"][1], 0.4 * a, places=9)
        self.assertAlmostEqual(r15["UpperTorso"][1], 0.6 * a, places=9)
        self.assertAlmostEqual(r15["Head"][1], -a, places=9)
        # wall on R15: tilt applied, root unchanged
        out = sn.apply([r15_frame(1.0, (2.0, 2.0, 1.0, 0.0))], "R15",
                       {"surfaces": [win(0.5, 1.5, [0.0, 1.0, 0.0])]})
        self.assertAlmostEqual(out[0]["r15_joints"]["UpperTorso"][0], 0.03 - 0.6 * math.pi / 2.0, places=9)
        self.assertAlmostEqual(out[0]["r15_joints"]["LowerTorso"][0], 0.02 - 0.4 * math.pi / 2.0, places=9)
        self.assertAlmostEqual(out[0]["r15_joints"]["Head"][0], math.pi / 2.0, places=9)
        self.assertEqual(out[0]["root"], [2.0, 2.0, 1.0, 0.0])

    def test_r15_flat_normal_and_untouched_semantic_joints(self):
        frames = [r15_frame(0.0), r15_frame(0.5, (1.0, 2.0, 0.0, 0.3))]
        params = {"surfaces": [win(0.0, 2.0, [0, 0, 1], blend=0.1)]}
        self.assertEqual(sn.apply(frames, "R15", params), frames)

    def test_blend_is_continuous(self):
        a = R(20.0)
        n = [0.0, -math.sin(a), math.cos(a)]
        dt = 0.02
        frames = [r6_frame(round(i * dt, 6), (0.0, 1.0, 0.0, 0.0)) for i in range(101)]  # 0..2 s
        in_frames = copy.deepcopy(frames)
        out = sn.apply(frames, "R6", {"surfaces": [win(0.5, 1.5, n, blend=0.25)]})
        self.assertEqual(frames, in_frames)  # input unmutated
        for i, fr in enumerate(out):
            t = fr["t"]
            for v in fr["joints"]["Torso"] + fr["joints"]["Head"] + fr["root"]:
                self.assertTrue(math.isfinite(v), (i, t))
            w = max(0.0, min(1.0, (t - 0.5) / 0.25, (1.5 - t) / 0.25))
            self.assertAlmostEqual(fr["joints"]["Torso"][0], 0.1 + a * w, places=9)
            self.assertAlmostEqual(fr["joints"]["Head"][0], -0.05 - a * w, places=9)
            self.assertAlmostEqual(fr["root"][2], math.tan(a) * w, places=9)
            # continuity: step change bounded by ramp slope * dt + slack
            if i:
                prev = out[i - 1]
                self.assertLessEqual(abs(fr["joints"]["Torso"][0] - prev["joints"]["Torso"][0]),
                                     a * dt / 0.25 + 1e-9)
                self.assertLessEqual(abs(fr["root"][2] - prev["root"][2]),
                                     math.tan(a) * dt / 0.25 + 1e-9)
        # outside + at edges weight is zero -> exact original
        by_t = {fr["t"]: fr for fr in out}
        for t in (0.0, 0.3, 0.5, 1.5, 1.7, 2.0):
            self.assertEqual(by_t[t], frames[int(round(t / dt))])
        # ramp, 48% weight at t=0.62
        self.assertAlmostEqual(by_t[0.62]["joints"]["Torso"][0], 0.1 + a * 0.48, places=9)
        # plateau
        self.assertAlmostEqual(by_t[1.0]["joints"]["Torso"][0], 0.1 + a, places=9)

    def test_r15_blend_weight(self):
        a = R(20.0)
        n = [0.0, -math.sin(a), math.cos(a)]
        out = sn.apply([r15_frame(0.6, (0.0, 0.0, 0.0, 0.0))], "R15",
                       {"surfaces": [win(0.5, 1.5, n, blend=0.25)]})
        w = 0.4  # (0.6 - 0.5) / 0.25
        r15 = out[0]["r15_joints"]
        self.assertAlmostEqual(r15["UpperTorso"][0], 0.03 + 0.6 * a * w, places=9)
        self.assertAlmostEqual(r15["LowerTorso"][0], 0.02 + 0.4 * a * w, places=9)
        self.assertAlmostEqual(r15["Head"][0], -a * w, places=9)

    def test_multiple_windows_compose_in_time_and_overlap(self):
        a, b = R(10.0), R(15.0)
        frames = [r6_frame(0.5), r6_frame(1.5), r6_frame(2.5)]
        w1 = win(0.0, 1.0, [0.0, math.sin(a), math.cos(a)])
        w2 = win(1.0, 2.0, [math.sin(b), 0.0, math.cos(b)])
        w3 = win(2.0, 3.0, [0.0, -math.sin(a), math.cos(a)])
        out = sn.apply(frames, "R6", {"surfaces": [w1, w2, w3]})
        self.assertAlmostEqual(out[0]["joints"]["Torso"][0], 0.1 - a, places=9)
        self.assertAlmostEqual(out[0]["joints"]["Torso"][1], 0.2, places=9)
        self.assertAlmostEqual(out[1]["joints"]["Torso"][0], 0.1, places=9)
        self.assertAlmostEqual(out[1]["joints"]["Torso"][1], 0.2 + b, places=9)
        self.assertAlmostEqual(out[2]["joints"]["Torso"][0], 0.1 + a, places=9)
        # order of the list does not matter (additive)
        out_rev = sn.apply(frames, "R6", {"surfaces": [w3, w2, w1]})
        self.assertEqual(out, out_rev)
        # overlapping windows sum
        w4 = win(0.0, 2.0, [0.0, math.sin(a), math.cos(a)])
        w5 = win(0.0, 2.0, [math.sin(a), 0.0, math.cos(a)])
        out = sn.apply([r6_frame(1.0)], "R6", {"surfaces": [w4, w5]})
        self.assertAlmostEqual(out[0]["joints"]["Torso"][0], 0.1 - a, places=9)
        self.assertAlmostEqual(out[0]["joints"]["Torso"][1], 0.2 + a, places=9)

    def test_per_window_blend_and_default_blend(self):
        a = R(20.0)
        n = [0.0, math.sin(a), math.cos(a)]
        frames = [r6_frame(0.1)]
        # default blend 0.25 (window without "blend") -> at t=0.1 weight 0.4
        out = sn.apply(frames, "R6", {"surfaces": [{"t0": 0.0, "t1": 1.0, "normal": n}]})
        self.assertAlmostEqual(out[0]["joints"]["Torso"][0], 0.1 - a * 0.4, places=9)
        out = sn.apply(frames, "R6", {"blend": 0.1, "surfaces": [win(0.0, 1.0, n)]})
        self.assertAlmostEqual(out[0]["joints"]["Torso"][0], 0.1 - a * 1.0, places=9)
        out = sn.apply(frames, "R6", {"blend": 0.1, "surfaces": [win(0.0, 1.0, n, blend=0.5)]})
        self.assertAlmostEqual(out[0]["joints"]["Torso"][0], 0.1 - a * 0.2, places=9)

    def test_determinism_and_no_mutation(self):
        a = R(20.0)
        params = {"blend": 0.2, "surfaces": [win(0.0, 1.0, [0.0, -math.sin(a), math.cos(a)], point=[1.0, 2.0, 0.5])]}
        frames = [r6_frame(0.3, (1.0, 4.0, 0.0, 0.4)), r6_frame(0.7, (2.0, 5.0, 0.0, 0.4))]
        before = copy.deepcopy(frames)
        o1 = sn.apply(frames, "R6", params)
        o2 = sn.apply(frames, "R6", params)
        self.assertEqual(o1, o2)
        self.assertEqual(frames, before)
        self.assertEqual(params, {"blend": 0.2, "surfaces": [win(0.0, 1.0, [0.0, -math.sin(a), math.cos(a)], point=[1.0, 2.0, 0.5])]})
        # editing output does not touch input
        o1[0]["joints"]["Torso"][0] = 99.0
        o1[0]["root"][2] = 99.0
        self.assertEqual(frames, before)

        r15 = [r15_frame(0.5, (0.0, 0.0, 0.0, 0.0))]
        before15 = copy.deepcopy(r15)
        q1 = sn.apply(r15, "R15", params)
        q2 = sn.apply(r15, "R15", params)
        self.assertEqual(q1, q2)
        self.assertEqual(r15, before15)

    def test_single_frame_and_missing_joints(self):
        a = R(20.0)
        n = [0.0, math.sin(a), math.cos(a)]
        out = sn.apply([{"t": 1.0, "root": [0.0, 0.0, 0.0, 0.0], "joints": {}}], "R6",
                       {"surfaces": [win(0.0, 2.0, n)]})
        self.assertEqual(len(out), 1)
        self.assertAlmostEqual(out[0]["joints"]["Torso"][0], -a, places=9)
        self.assertAlmostEqual(out[0]["joints"]["Head"][0], a, places=9)
        # no "joints" key at all
        out = sn.apply([{"t": 1.0, "root": [0.0, 0.0, 0.0, 0.0]}], "R6",
                       {"surfaces": [win(0.0, 2.0, n)]})
        self.assertAlmostEqual(out[0]["joints"]["Torso"][0], -a, places=9)
        # R15 without r15_joints
        out = sn.apply([{"t": 1.0, "root": [0.0, 0.0, 0.0, 0.0], "joints": {"Torso": [0.0, 0.0, 0.0]}}], "R15",
                       {"surfaces": [win(0.0, 2.0, n)]})
        r15 = out[0]["r15_joints"]
        self.assertAlmostEqual(r15["LowerTorso"][0], -0.4 * a, places=9)
        self.assertAlmostEqual(r15["UpperTorso"][0], -0.6 * a, places=9)
        self.assertAlmostEqual(r15["Head"][0], a, places=9)
        self.assertEqual(out[0]["joints"]["Torso"], [0.0, 0.0, 0.0])

    def test_bad_inputs_are_safe(self):
        frames = [r6_frame(1.0), r15_frame(1.0)]
        bad = [
            win(0.0, 2.0, [0.0, 0.0, 0.0]),
            win(0.0, 2.0, [float("nan"), 0.0, 1.0]),
            win(0.0, 2.0, [1.0, 2.0]),
            win(2.0, 1.0, [0.0, 0.5, 0.8]),
            {"t0": 0.0, "t1": 2.0},
            "not a dict",
            win(0.0, 2.0, [0.0, 0.5, 0.8], point=[0.0, float("inf"), 0.0]),
        ]
        params = {"surfaces": bad}
        self.assertEqual(sn.apply(frames, "R6", params), frames)
        self.assertEqual(sn.apply(frames, "R15", params), frames)
        # unsupported rig / params not a dict
        self.assertEqual(sn.apply(frames, "R20", {"surfaces": [win(0.0, 2.0, [0.0, 0.5, 0.8])]}), frames)
        self.assertEqual(sn.apply(frames, "R6", "junk"), frames)
        # non-unit normal with a zero-tilt component and missing root
        out = sn.apply([{"t": 1.0}], "R6", {"surfaces": [win(0.0, 2.0, [0.0, 0.0, 1.0])]})
        self.assertEqual(out, [{"t": 1.0}])

    def test_t0_equals_t1_instant(self):
        a = R(20.0)
        n = [0.0, math.sin(a), math.cos(a)]
        frames = [r6_frame(0.99), r6_frame(1.0), r6_frame(1.01)]
        out = sn.apply(frames, "R6", {"surfaces": [win(1.0, 1.0, n, blend=0.0)]})
        self.assertEqual(out[0], frames[0])
        self.assertAlmostEqual(out[1]["joints"]["Torso"][0], 0.1 - a, places=9)
        self.assertEqual(out[2], frames[2])

    def test_max_tilt_deg_caps_wall_tilt_source_52(self):
        # Source spec: wall on the right, tilt 52 deg away from the wall (weight pulls down), not full 90.
        wall = [1.0, 0.0, 0.0]
        cap = 52.0
        # per-window cap; R6
        out = sn.apply([r6_frame(1.0, (5.0, 3.0, 2.0, 0.0))], "R6",
                       {"surfaces": [win(0.0, 2.0, wall, point=[0.0, 0.0, 0.0]) | {"max_tilt_deg": cap}]})
        torso, head = out[0]["joints"]["Torso"], out[0]["joints"]["Head"]
        self.assertAlmostEqual(torso[1], 0.2 + R(cap), places=9)
        self.assertAlmostEqual(torso[0], 0.1, places=9)
        self.assertAlmostEqual(head[1], 0.02 - R(cap), places=9)
        self.assertEqual(out[0]["root"], [5.0, 3.0, 2.0, 0.0])  # wall: root height untouched
        # feet are not faked: R6 leg joints untouched
        self.assertEqual(out[0]["joints"]["Left Leg"], [0.0, 0.0, 0.0])
        self.assertEqual(out[0]["joints"]["Right Leg"], [0.0, 0.0, 0.0])
        # up vector is 52 deg from world up toward the wall normal
        up = up_from(0.0, R(cap), 0.0)
        for got, want in zip(up, [math.sin(R(cap)), 0.0, math.cos(R(cap))]):
            self.assertAlmostEqual(got, want, places=9)
        # R15: 40/60 split of the capped tilt, head full counter, feet untouched (not faked)
        r15 = {"LowerTorso": [0.0, 0.0, 0.0], "UpperTorso": [0.0, 0.0, 0.0], "Head": [0.0, 0.0, 0.0],
               "LeftFoot": [0.1, 0.2, 0.3], "RightFoot": [-0.1, -0.2, -0.3]}
        frames = [r15_frame(1.0, (0.0, 0.0, 0.0, 0.0), r15=r15)]
        out = sn.apply(frames, "R15", {"max_tilt_deg": cap, "surfaces": [win(0.0, 2.0, wall)]})
        rj = out[0]["r15_joints"]
        self.assertAlmostEqual(rj["LowerTorso"][1], 0.4 * R(cap), places=9)
        self.assertAlmostEqual(rj["UpperTorso"][1], 0.6 * R(cap), places=9)
        self.assertAlmostEqual(rj["Head"][1], -R(cap), places=9)
        self.assertEqual(rj["LeftFoot"], [0.1, 0.2, 0.3])
        self.assertEqual(rj["RightFoot"], [-0.1, -0.2, -0.3])
        # per-window overrides global; default None = full 90 alignment (backward compatible)
        out = sn.apply([r6_frame(1.0)], "R6",
                       {"max_tilt_deg": 30.0,
                        "surfaces": [win(0.0, 2.0, wall) | {"max_tilt_deg": None}]})
        self.assertAlmostEqual(out[0]["joints"]["Torso"][1], 0.2 + math.pi / 2.0, places=9)
        out = sn.apply([r6_frame(1.0)], "R6",
                       {"max_tilt_deg": 30.0, "surfaces": [win(0.0, 2.0, wall)]})
        self.assertAlmostEqual(out[0]["joints"]["Torso"][1], 0.2 + R(30.0), places=9)
        # cap 0 = upright; cap above surface angle = unchanged full alignment
        out = sn.apply([r6_frame(1.0)], "R6",
                       {"surfaces": [win(0.0, 2.0, wall) | {"max_tilt_deg": 0.0}]})
        self.assertEqual(out, [r6_frame(1.0)])
        a = R(20.0)
        slope = [math.sin(a), 0.0, math.cos(a)]
        frames = [r6_frame(1.0)]
        full = sn.apply(frames, "R6", {"surfaces": [win(0.0, 2.0, slope)]})
        capped = sn.apply(frames, "R6", {"surfaces": [win(0.0, 2.0, slope) | {"max_tilt_deg": 60.0}]})
        self.assertEqual(capped, full)
        # forward wall with cap: pure pitch capped at 52
        out = sn.apply([r6_frame(1.0)], "R6",
                       {"surfaces": [win(0.0, 2.0, [0.0, 1.0, 0.0]) | {"max_tilt_deg": cap}]})
        self.assertAlmostEqual(out[0]["joints"]["Torso"][0], 0.1 - R(cap), places=9)
        self.assertAlmostEqual(out[0]["joints"]["Torso"][1], 0.2, places=9)

    def test_max_tilt_deg_azimuth_and_true_plane_height(self):
        # combined pitch+roll normal: capped up keeps the normal's horizontal azimuth and exact cap angle,
        # while root height still seats on the true plane normal.
        a = R(20.0)
        n = [math.sin(a) * 0.6, math.sin(a) * 0.8, math.cos(a)]
        cap = 12.0
        frames = [r6_frame(1.0, (0.0, 2.0, 0.0, 0.0))]
        out = sn.apply(frames, "R6", {"surfaces": [win(0.0, 2.0, n) | {"max_tilt_deg": cap}]})
        torso = out[0]["joints"]["Torso"]
        p, r = 0.1 - torso[0], torso[1] - 0.2
        # up in character yaw frame (yaw 0): (sin r cos p, sin p, cos r cos p)
        up = (math.sin(r) * math.cos(p), math.sin(p), math.cos(r) * math.cos(p))
        self.assertAlmostEqual(math.acos(max(-1.0, min(1.0, up[2]))), R(cap), places=9)
        h_mag = math.hypot(up[0], up[1])
        self.assertAlmostEqual(up[0] / h_mag, n[0] / math.hypot(n[0], n[1]), places=9)
        self.assertAlmostEqual(up[1] / h_mag, n[1] / math.hypot(n[0], n[1]), places=9)
        # true plane height at (0, 2): -(nx*0 + ny*2)/nz
        want_z = -2.0 * n[1] / n[2]
        self.assertAlmostEqual(out[0]["root"][2], want_z, places=9)
        # yaw rotates the capped azimuth with the character (cap follows normal in yaw frame)
        yaw = 0.9
        out = sn.apply([r6_frame(1.0, (0.0, 2.0, 0.0, yaw))], "R6",
                       {"surfaces": [win(0.0, 2.0, n) | {"max_tilt_deg": cap}]})
        torso = out[0]["joints"]["Torso"]
        p, r = 0.1 - torso[0], torso[1] - 0.2
        up_l = (math.sin(r) * math.cos(p), math.sin(p), math.cos(r) * math.cos(p))
        self.assertAlmostEqual(math.acos(max(-1.0, min(1.0, up_l[2]))), R(cap), places=9)
        # world horizontal azimuth preserved under local up: rotate (right, forward) by yaw -> (x, y)
        c, s = math.cos(yaw), math.sin(yaw)
        # right=(c,s), forward=(-s,c): up_world_xy = up_l[0]*right + up_l[1]*forward
        got_x = up_l[0] * c + up_l[1] * (-s)
        got_y = up_l[0] * s + up_l[1] * c
        self.assertAlmostEqual(got_x / math.hypot(got_x, got_y), n[0] / math.hypot(n[0], n[1]), places=9)
        self.assertAlmostEqual(got_y / math.hypot(got_x, got_y), n[1] / math.hypot(n[0], n[1]), places=9)

    def test_invalid_blend_and_tilt_caps_fall_back(self):
        a = R(20.0)
        n = [0.0, math.sin(a), math.cos(a)]
        frames = [r6_frame(0.1)]
        # invalid global blend falls back to PARAMS["blend"] (0.25) -> weight 0.4 at t=0.1
        out = sn.apply(frames, "R6",
                       {"blend": "bad", "surfaces": [{"t0": 0.0, "t1": 1.0, "normal": n}]})
        self.assertAlmostEqual(out[0]["joints"]["Torso"][0], 0.1 - a * 0.4, places=9)
        # invalid max_tilt_deg falls back to unlimited (window) / global (if valid)
        out = sn.apply(frames, "R6",
                       {"surfaces": [{"t0": 0.0, "t1": 1.0, "normal": [1.0, 0.0, 0.0],
                                      "max_tilt_deg": "bad", "blend": 0.0}]})
        self.assertAlmostEqual(out[0]["joints"]["Torso"][1], 0.2 + math.pi / 2.0, places=9)
        out = sn.apply(frames, "R6",
                       {"max_tilt_deg": 40.0,
                        "surfaces": [{"t0": 0.0, "t1": 1.0, "normal": [1.0, 0.0, 0.0],
                                      "max_tilt_deg": float("nan"), "blend": 0.0}]})
        self.assertAlmostEqual(out[0]["joints"]["Torso"][1], 0.2 + R(40.0), places=9)
        # caps clamp to [0, 180] and never produce non-finite values (ceiling normal too)
        for cap in (-10.0, 500.0):
            out = sn.apply(frames, "R6",
                           {"surfaces": [{"t0": 0.0, "t1": 1.0, "normal": [0.0, 0.0, -1.0],
                                          "blend": 0.0, "max_tilt_deg": cap}]})
            for v in out[0]["joints"]["Torso"] + out[0]["joints"]["Head"] + out[0]["root"]:
                self.assertTrue(math.isfinite(v), cap)


if __name__ == "__main__":
    unittest.main()

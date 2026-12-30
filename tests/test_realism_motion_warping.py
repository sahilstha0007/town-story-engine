"""Unit tests for bounce.core.realism.motion_warping (feature 10). Run from repo root:
    python3 -m unittest tests.test_realism_motion_warping
"""
import copy
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bounce.core.realism import motion_warping as mw  # noqa: E402


def make_frames(rig="R6", n=90, dt=1.0 / 30.0):
    frames = []
    for i in range(n):
        t = i * dt
        f = {
            "t": t,
            "root": [0.15 * i, 0.05 * i, 0.01 * i, 0.01 * i],
            "joints": {
                "Torso": [0.01 * i, 0.0, 0.0], "Head": [0.0, 0.0, 0.0],
                "Left Arm": [0.1, 0.2, 0.3], "Right Arm": [0.4, 0.5, 0.6],
                "Left Leg": [0.7, 0.8, 0.9], "Right Leg": [1.0, 1.1, 1.2],
            },
        }
        if rig == "R15":
            f["r15_joints"] = {k: [0.05, 0.04, 0.03] for k in (
                "LowerTorso", "UpperTorso", "Head", "LeftUpperArm", "LeftLowerArm", "LeftHand",
                "RightUpperArm", "RightLowerArm", "RightHand", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
                "RightUpperLeg", "RightLowerLeg", "RightFoot")}
        frames.append(f)
    return frames


def landmark(root, local):
    x, y, z, yaw = root
    c, s = math.cos(yaw), math.sin(yaw)
    lx, ly, lz = local
    return [x + lx * c - ly * s, y + lx * s + ly * c, z + lz]


def root_at(frames, t, eps=1e-9):
    for f in frames:
        if abs(f["t"] - t) < eps:
            return f["root"]
    raise AssertionError("no frame at t=%r" % (t,))


class MotionWarpingTest(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(mw.NAME, "motion-warping")
        self.assertEqual(mw.RIGS, ("R6", "R15"))
        self.assertIsInstance(mw.PARAMS, dict)
        self.assertTrue(callable(mw.apply))

    def test_no_warps_unchanged_copy(self):
        for rig in ("R6", "R15"):
            frames = make_frames(rig)
            before = copy.deepcopy(frames)
            for params in (None, {}, {"warps": []}, {"warps": None}):
                out = mw.apply(frames, rig=rig, params=params)
                self.assertEqual(out, before)
                self.assertIsNot(out, frames)
                self.assertIsNot(out[0], frames[0])
                self.assertIsNot(out[0]["root"], frames[0]["root"])
            self.assertEqual(frames, before)

    def test_unsupported_rig_and_empty(self):
        frames = make_frames("R6")
        before = copy.deepcopy(frames)
        out = mw.apply(frames, rig="R99", params={"warps": [{"t0": 0.0, "t1": 1.0, "t_hit": 0.5, "target": [9, 9, 9]}]})
        self.assertEqual(out, before)
        self.assertIsNot(out, frames)
        self.assertEqual(mw.apply([], rig="R6", params={"warps": [{"t0": 0, "t1": 1, "t_hit": 0.5, "target": [1, 1, 1]}]}), [])

    def test_before_t0_unchanged_hit_target_held(self):
        for rig in ("R6", "R15"):
            with self.subTest(rig=rig):
                frames = make_frames(rig)
                before = copy.deepcopy(frames)
                local = [0.6, 1.2, 2.4]
                target = [3.0, 6.5, 2.8]
                warp = {"t0": 0.2, "t_hit": 0.6, "t1": 1.2, "target": target, "landmark": local}
                out = mw.apply(frames, rig=rig, params={"warps": [warp]})
                self.assertEqual(frames, before)  # input untouched
                # before (and at) t0 unchanged
                for f_in, f_out in zip(before, out):
                    if f_in["t"] <= 0.2 + 1e-9:
                        self.assertEqual(f_out["root"], f_in["root"])
                    self.assertEqual(f_out["joints"], f_in["joints"])
                    if rig == "R15":
                        self.assertEqual(f_out["r15_joints"], f_in["r15_joints"])
                # landmark hits target at t_hit
                hit_root = root_at(out, 0.6)
                got = landmark(hit_root, local)
                for a, b in zip(got, target):
                    self.assertAlmostEqual(a, b, places=9)
                # delta consistent across [t_hit, t1]
                base_hit = root_at(before, 0.6)
                delta = [h - b for h, b in zip(hit_root[:3], base_hit[:3])]
                for f_in, f_out in zip(before, out):
                    t = f_in["t"]
                    if 0.6 - 1e-9 <= t <= 1.2 + 1e-9:
                        for k in range(3):
                            self.assertAlmostEqual(f_out["root"][k] - f_in["root"][k], delta[k], places=9)
                # frames before hit get a partial, monotone warp (fraction of the hit delta)
                fracs = []
                for f_in, f_out in zip(before, out):
                    if 0.2 < f_in["t"] < 0.6:
                        fracs.append((f_out["root"][0] - f_in["root"][0]) / delta[0])
                self.assertTrue(fracs)
                self.assertTrue(all(1e-6 < fr < 1.0 - 1e-6 for fr in fracs))
                self.assertEqual(fracs, sorted(fracs))
                # release after t1 rejoins the original track smoothly, then exact
                for f_in, f_out in zip(before, out):
                    if f_in["t"] >= 1.2 + mw.PARAMS["release"] - 1e-9:
                        self.assertEqual(f_out["root"], f_in["root"])
                self.assertTrue(any(0 < (f_out["root"][0] - f_in["root"][0]) / delta[0] < 1.0
                                    for f_in, f_out in zip(before, out) if 1.2 < f_in["t"] < 1.2 + mw.PARAMS["release"]))

    def test_default_landmark_zero_and_missing_target_fields(self):
        frames = make_frames("R6")
        before = copy.deepcopy(frames)
        out = mw.apply(frames, rig="R6", params={"warps": [{"t0": 0.0, "t1": 1.0, "t_hit": 0.5, "target": [2.0, 3.0, 4.0]}]})
        hit = root_at(out, 0.5)
        for k in range(3):
            self.assertAlmostEqual(hit[k], [2.0, 3.0, 4.0][k], places=9)
        self.assertEqual(hit[3], root_at(before, 0.5)[3])
        # warp with neither target nor yaw is a no-op
        out2 = mw.apply(frames, rig="R6", params={"warps": [{"t0": 0.0, "t1": 1.0, "t_hit": 0.5}]})
        self.assertEqual(out2, before)

    def test_yaw_warp_shortest_path(self):
        for rig in ("R6", "R15"):
            with self.subTest(rig=rig):
                # yaw starts at +170 deg, target -170 deg -> shortest is +20 deg, not -340 deg
                frames = make_frames(rig)
                for f in frames:
                    f["root"][3] = math.radians(170.0)
                start = math.radians(170.0)
                target = math.radians(-170.0)
                out = mw.apply(frames, rig=rig, params={"warps": [
                    {"t0": 0.2, "t_hit": 0.6, "t1": 1.0, "yaw": target}]})
                hit_yaw = root_at(out, 0.6)[3]
                self.assertAlmostEqual(math.cos(hit_yaw), math.cos(target), places=9)
                self.assertAlmostEqual(math.sin(hit_yaw), math.sin(target), places=9)
                dy = hit_yaw - start
                self.assertAlmostEqual(dy, math.radians(20.0), places=9)
                self.assertLess(abs(dy), math.pi)
                # monotone, continuous path lying between start and start+20 deg through the hold window
                yaws = [f["root"][3] for f in out if f["t"] <= 1.0 + 1e-9]
                for a, b in zip(yaws, yaws[1:]):
                    self.assertGreaterEqual(b - a, -1e-12)
                    self.assertLess(b - a, 0.1)
                self.assertLessEqual(max(yaws), start + math.radians(20.0) + 1e-9)
                # released yaw eases back to the original heading after t1 + release
                self.assertAlmostEqual(out[-1]["root"][3], start, places=9)
                # position part combined with yaw uses yaw at hit; landmark target still exact
                out2 = mw.apply(frames, rig=rig, params={"warps": [
                    {"t0": 0.2, "t_hit": 0.6, "t1": 1.0, "yaw": target, "target": [1.0, 2.0, 3.0],
                     "landmark": [0.5, 0.5, 1.0]}]})
                hit_root = root_at(out2, 0.6)
                got = landmark(hit_root, [0.5, 0.5, 1.0])
                for a, b in zip(got, [1.0, 2.0, 3.0]):
                    self.assertAlmostEqual(a, b, places=9)

    def test_continuity_no_pop(self):
        frames = make_frames("R6")
        dt = 1.0 / 30.0
        w1 = {"t0": 0.1, "t_hit": 0.5, "t1": 0.9, "target": [8.0, 5.0, 2.2], "landmark": [0.5, 1.0, 2.0]}
        w2 = {"t0": 0.2, "t_hit": 0.7, "t1": 1.0, "yaw": math.radians(100.0)}
        release = 0.5
        out = mw.apply(frames, rig="R6", params={"release": release, "warps": [w1, w2]})
        base_hit = root_at(frames, 0.5)
        hit_root = root_at(out, 0.5)
        d_pos = math.sqrt(sum((hit_root[k] - base_hit[k]) ** 2 for k in range(3)))
        # smootherstep max slope is 1.875; the warp delta can only move that fast inside rise/hold/release windows
        ramp = 0.5 - 0.1
        bound = 0.16 + 1.875 * d_pos * dt / min(ramp, release) + 0.01
        prev = None
        for f in out:
            cur = f["root"]
            if prev is not None:
                step = math.sqrt(sum((cur[k] - prev[k]) ** 2 for k in range(3)))
                self.assertLess(step, bound)  # no pop (base step ~0.16 studs/frame)
                self.assertLess(abs(cur[3] - prev[3]), 0.25)
            prev = cur
        # release disabled: delta holds forever past t1 and stays continuous
        out_hold = mw.apply(frames, rig="R6", params={"release": 0.0, "warps": [dict(w1, t1=10.0)]})
        hit_delta = [a - b for a, b in zip(root_at(out_hold, 0.5)[:3], root_at(frames, 0.5)[:3])]
        for f_in, f_out in zip(frames, out_hold):
            if f_in["t"] >= 0.5 - 1e-9:
                for k in range(3):
                    self.assertAlmostEqual(f_out["root"][k] - f_in["root"][k], hit_delta[k], places=9)
        # hard release (release=0) drops the delta at t1 without raising; documented as pop-prone
        out_hard = mw.apply(frames, rig="R6", params={"release": 0.0, "warps": [dict(w1, t1=1.0)]})
        self.assertEqual(out_hard[-1]["root"], frames[-1]["root"])

    def test_windows_outside_track_and_short_input_safe(self):
        frames = make_frames("R6", n=20)  # 0 .. 0.633 s
        before = copy.deepcopy(frames)
        # warp entirely after the track: all frames before t0 -> unchanged
        out = mw.apply(frames, rig="R6", params={"warps": [{"t0": 5.0, "t_hit": 5.5, "t1": 6.0, "target": [1, 1, 1]}]})
        self.assertEqual(out, before)
        # warp entirely before the track (released long ago): unchanged
        out = mw.apply(frames, rig="R6", params={"warps": [{"t0": -2.0, "t_hit": -1.5, "t1": -1.0, "target": [1, 1, 1]}]})
        self.assertEqual(out, before)
        # t_hit beyond last frame: safe, partial ramp only, no crash
        out = mw.apply(frames, rig="R6", params={"warps": [{"t0": 0.0, "t_hit": 5.0, "t1": 6.0, "target": [1, 1, 1]}]})
        self.assertEqual(len(out), len(before))
        self.assertEqual(out[0]["root"], before[0]["root"])
        self.assertNotEqual(out[-1]["root"], before[-1]["root"])
        # single frame
        one = [copy.deepcopy(before[5])]
        out1 = mw.apply(one, rig="R6", params={"warps": [{"t0": 0.0, "t_hit": one[0]["t"], "t1": 1.0, "target": [4, 5, 6]}]})
        self.assertEqual(len(out1), 1)
        for k in range(3):
            self.assertAlmostEqual(out1[0]["root"][k], [4, 5, 6][k], places=9)
        # missing root / joints / short root / malformed warps never raise
        weird = [
            {"t": 0.0},
            {"t": 0.1, "root": [1.0], "joints": {}},
            {"t": 0.2, "root": None},
            {"t": 0.3, "root": [1.0, 2.0, 3.0], "joints": {"Torso": [0, 0, 0]}},
        ]
        params = {"warps": [None, {}, {"t_hit": "x"}, {"t0": 0.0, "t_hit": 0.2, "t1": 0.3, "target": [5, 5, 5]}, 3]}
        outw = mw.apply(weird, rig="R6", params=params)
        self.assertEqual(len(outw), 4)
        self.assertEqual(copy.deepcopy(weird)[0], {"t": 0.0})
        for k in range(3):
            self.assertAlmostEqual(outw[2]["root"][k], 5.0, places=9)
        # missing t0/t1 default to t_hit; zero-length ramp still safe
        zero = mw.apply(before, rig="R6", params={"warps": [{"t0": 0.2, "t_hit": 0.2, "t1": 0.2, "target": [3, 3, 3]}]})
        self.assertEqual(zero[0]["root"], before[0]["root"])
        for k in range(3):
            self.assertAlmostEqual(zero[6]["root"][k], 3.0, places=9)

    def test_multiple_warps_compose_sequentially(self):
        for rig in ("R6", "R15"):
            with self.subTest(rig=rig):
                frames = make_frames(rig)
                before = copy.deepcopy(frames)
                w1 = {"t0": 0.1, "t_hit": 0.4, "t1": 0.8, "target": [5.0, 2.0, 1.0], "landmark": [0.5, 0.0, 1.0]}
                w2 = {"t0": 0.7, "t_hit": 1.1, "t1": 1.6, "target": [1.0, 8.0, 2.5], "landmark": [-0.5, 1.0, 0.5]}
                out = mw.apply(frames, rig=rig, params={"warps": [w1, w2]})
                # second warp computed against the once-warped trajectory: landmark hits w2 target at its hit
                got2 = landmark(root_at(out, 1.1), w2["landmark"])
                for a, b in zip(got2, w2["target"]):
                    self.assertAlmostEqual(a, b, places=9)
                # first warp still exact at its hit (windows don't overlap before 0.7)
                got1 = landmark(root_at(out, 0.4), w1["landmark"])
                for a, b in zip(got1, w1["target"]):
                    self.assertAlmostEqual(a, b, places=9)
                # single-warp run equals first step when second warp is absent
                out1 = mw.apply(frames, rig=rig, params={"warps": [w1]})
                self.assertNotEqual(out1, out)
                # static deltas: sequential 2-warp result at a t inside both hold windows = base + d1 + d2
                t = 0.8
                out_a = mw.apply(frames, rig=rig, params={"warps": [w1]})
                d1 = [a - b for a, b in zip(root_at(out_a, t)[:3], root_at(before, t)[:3])]
                d2 = [a - b for a, b in zip(root_at(out, t)[:3], root_at(out_a, t)[:3])]
                d = [a + b for a, b in zip(d1, d2)]
                for k in range(3):
                    self.assertAlmostEqual(root_at(out, t)[k] - root_at(before, t)[k], d[k], places=9)

    def test_landmark_at_fractional_hit_time(self):
        frames = make_frames("R6", n=40)
        t_hit = 0.5 + 0.5 / 30.0
        local = [0.3, -0.7, 2.0]
        target = [2.0, 4.0, 3.0]
        out = mw.apply(frames, rig="R6", params={"warps": [
            {"t0": 0.1, "t_hit": t_hit, "t1": 1.0, "target": target, "landmark": local}]})
        hit = mw._sample(out, t_hit)
        got = landmark(hit, local)
        # linear interpolation between frames leaves a tiny O(dt^2) sub-frame error; frame-aligned hits are exact
        for a, b in zip(got, target):
            self.assertLess(abs(a - b), 5e-3)

    def test_deterministic_and_unmutated(self):
        frames = make_frames("R15")
        before = copy.deepcopy(frames)
        params = {"warps": [
            {"t0": 0.1, "t_hit": 0.5, "t1": 0.9, "target": [8.0, 5.0, 2.2], "landmark": [0.5, 1.0, 2.0]},
            {"t0": 0.2, "t_hit": 0.7, "t1": 1.0, "yaw": -3.0},
        ]}
        p_before = copy.deepcopy(params)
        a = mw.apply(frames, rig="R15", params=params)
        b = mw.apply(frames, rig="R15", params=params)
        self.assertEqual(a, b)
        self.assertEqual(frames, before)
        self.assertEqual(params, p_before)
        a[0]["root"][0] = 12345.0
        self.assertEqual(b[0]["root"][0], mw.apply(frames, rig="R15", params=params)[0]["root"][0])
        self.assertEqual(frames, before)

    def test_retime_window_source_example(self):
        # Source rail example: flight .442 -> .802 s stretched to .36 -> .56 s; poses unchanged,
        # frames before/after shift by a constant so only the flight is evenly slower.
        for rig in ("R6", "R15"):
            with self.subTest(rig=rig):
                frames = make_frames(rig, n=61)  # 0 .. 2.0 s
                before = copy.deepcopy(frames)
                rt = {"t0": 0.442, "t1": 0.802, "to0": 0.36, "to1": 0.56}
                out = mw.apply(frames, rig=rig, params={"retimes": [rt]})
                self.assertEqual(frames, before)
                self.assertEqual(len(out), len(before))
                ts = [f["t"] for f in out]
                self.assertEqual(ts, sorted(ts))
                for f_in, f_out in zip(before, out):
                    t = f_in["t"]
                    if t <= rt["t0"]:
                        exp = t + (rt["to0"] - rt["t0"])
                    elif t >= rt["t1"]:
                        exp = t + (rt["to1"] - rt["t1"])
                    else:
                        exp = rt["to0"] + (t - rt["t0"]) * (rt["to1"] - rt["to0"]) / (rt["t1"] - rt["t0"])
                    self.assertAlmostEqual(f_out["t"], exp, places=12)
                    self.assertEqual(f_out["root"], f_in["root"])
                    self.assertEqual(f_out["joints"], f_in["joints"])
                    if rig == "R15":
                        self.assertEqual(f_out["r15_joints"], f_in["r15_joints"])
                # flight duration scales .36 -> .20 s, i.e. poses are played 0.2/0.36 as fast
                a = mw.apply(frames, rig=rig, params={"retimes": [{"t0": 0.442, "t1": 0.802, "to0": 0.40, "to1": 0.62}]})
                t_mid = [f["t"] for f in a if abs(f["root"][0] - 0.15 * 15) < 1e-9][0]
                # old frame at 0.5 lies 0.058 into flight -> new t = 0.40 + 0.058 * 0.22 / 0.36
                self.assertAlmostEqual(t_mid, 0.40 + (0.5 - 0.442) * (0.62 - 0.40) / (0.802 - 0.442), places=12)

    def test_retime_then_hold_warp_source_flow(self):
        # Retime the flight, then warp the retimed track to a new target and carry the offset for the roll.
        for rig in ("R6", "R15"):
            with self.subTest(rig=rig):
                frames = make_frames(rig, n=61)
                before = copy.deepcopy(frames)
                local = [0.0, 0.8, 2.0]  # e.g. hip/palm offset; root-only solver takes it as given
                target = [2.5, 12.0, 4.0]
                params = {
                    "retimes": [{"t0": 0.442, "t1": 0.802, "to0": 0.36, "to1": 0.56}],
                    "warps": [{"t0": 0.36, "t_hit": 0.56, "t1": 0.56, "target": target,
                               "landmark": local, "hold": True}],
                }
                out = mw.apply(frames, rig=rig, params=params)
                self.assertEqual(frames, before)
                # landmark hits target at the retimed palm-touch time
                hit_root = mw._sample(out, 0.56)
                for a, b in zip(landmark(hit_root, local), target):
                    self.assertAlmostEqual(a, b, places=4)  # sub-frame hit between retimed frames
                # everything after the flight keeps the same way offset (no release back to track)
                base = mw.apply(frames, rig=rig, params={"retimes": params["retimes"]})
                delta = [out[-1]["root"][k] - base[-1]["root"][k] for k in range(3)]
                for f_out, f_base in zip(out[-5:], base[-5:]):
                    for k in range(3):
                        self.assertAlmostEqual(f_out["root"][k] - f_base["root"][k], delta[k], places=9)
                # initial frames shifted before the ramp, poses intact
                self.assertEqual(out[0]["joints"], before[0]["joints"])
                # invalid / no-op retimes are skipped
                for rts in ([None, {}, {"t0": 1, "t1": 1, "to0": 0, "to1": 2}, {"t0": "x", "t1": 1},
                             {"t0": 0.0, "t1": 1.0, "to0": 2.0, "to1": 1.0}, 7], []):
                    o = mw.apply(frames, rig=rig, params={"retimes": rts})
                    self.assertEqual(o, before)

    def test_hold_keeps_position_and_yaw_forever(self):
        frames = make_frames("R6")
        before = copy.deepcopy(frames)
        warp = {"t0": 0.1, "t_hit": 0.5, "t1": 0.7, "target": [4.0, 3.0, 2.0], "yaw": 1.0, "hold": True}
        out = mw.apply(frames, rig="R6", params={"release": 0.2, "warps": [warp]})
        self.assertEqual(frames, before)
        # also honored when release <= 0
        out0 = mw.apply(frames, rig="R6", params={"release": 0.0, "warps": [warp]})
        self.assertEqual(out, out0)
        hit = root_at(out, 0.5)
        base = root_at(before, 0.5)
        dpos = [hit[k] - base[k] for k in range(3)]
        dyaw = hit[3] - base[3]
        for f_in, f_out in zip(before, out):
            if f_in["t"] >= 0.5 - 1e-9:
                for k in range(3):
                    self.assertAlmostEqual(f_out["root"][k] - f_in["root"][k], dpos[k], places=9)
                self.assertAlmostEqual(f_out["root"][3] - f_in["root"][3], dyaw, places=9)
        # default (no hold) still releases back to the track after t1 + release
        out_release = mw.apply(frames, rig="R6", params={"release": 0.2, "warps": [dict(warp, hold=False)]})
        self.assertEqual(out_release[-1]["root"], before[-1]["root"])

    def test_malformed_values_and_sampling_edges(self):
        frames = make_frames("R6", n=20)
        before = copy.deepcopy(frames)
        # scalar/string/bad-component roots, targets, landmarks, non-finite yaw/times and non-dict frames
        weird = [
            None,
            {"t": 0.0, "root": 5},
            {"t": 0.1, "root": [1.0, 2.0, 3.0, float("nan")], "joints": {}},
            {"t": 0.2, "root": ["bad", 1.0, 2.0, "inf"]},
            {"t": float("nan"), "root": [0, 0, 0, 0]},
            {"t": "bad", "root": [0, 0, 0, 0]},
            {"root": [1.0, 2.0, 3.0, 0.0]},  # missing t -> treated as 0 in sampling, skipped when applying
            {"t": 0.3, "root": None},
        ]
        weird_before = copy.deepcopy(weird)
        for bad in (
            {"t_hit": 0.2, "target": 5},
            {"t_hit": 0.2, "target": ["a", "b", "c"]},
            {"t_hit": 0.2, "target": [1.0, float("nan"), 2.0]},
            {"t_hit": 0.2, "yaw": "nan"},
            {"t_hit": 0.2, "yaw": float("inf")},
            {"t_hit": 0.2, "yaw": 0.5, "landmark": 7},
            {"t_hit": 0.2, "yaw": 0.5, "landmark": [float("inf"), 0, 0], "root": 1},
            "warp", 3, None,
        ):
            out = mw.apply(weird, rig="R6", params={"warps": [bad]})
            self.assertEqual(len(out), len(weird))
            for a, b in zip(out, weird_before):
                if isinstance(b, dict):
                    self.assertEqual(set(a.keys()), set(b.keys()))
                else:
                    self.assertIs(a, b)
            self.assertEqual(weird, weird_before)
        # valid warp still works on the malformed track and never crashes
        out = mw.apply(weird, rig="R6", params={"warps": [
            {"t0": 0.0, "t_hit": 0.2, "t1": 0.3, "target": [7.0, 8.0, 9.0]}]})
        for k in range(3):
            self.assertAlmostEqual(out[3]["root"][k], [7.0, 8.0, 9.0][k], places=9)
        # landmark/target malformed value on a warp without yaw is a no-op, not a partial move
        out_none = mw.apply(frames, rig="R6", params={"warps": [{"t_hit": 0.2, "target": 5}]})
        self.assertEqual(out_none, before)
        # non-finite release falls back to default
        a = mw.apply(frames, rig="R6", params={"release": "nan", "warps": [
            {"t0": 0.1, "t_hit": 0.4, "t1": 0.6, "target": [2.0, 2.0, 2.0]}]})
        b = mw.apply(frames, rig="R6", params={"warps": [
            {"t0": 0.1, "t_hit": 0.4, "t1": 0.6, "target": [2.0, 2.0, 2.0]}]})
        self.assertEqual(a, b)
        # unsorted input frames sample by time, not list order; shortest-path yaw interpolation
        unsorted = [
            {"t": 1.0, "root": [0.0, 0.0, 0.0, math.radians(-170.0)]},
            {"t": 0.0, "root": [0.0, 0.0, 0.0, math.radians(170.0)]},
        ]
        s = mw._sample(unsorted, 0.5)
        self.assertAlmostEqual(s[3], math.pi, places=9)
        out_u = mw.apply(unsorted, rig="R6", params={"warps": [
            {"t0": 0.0, "t_hit": 0.0, "t1": 1.0, "target": [3.0, 4.0, 5.0]}]})
        got = landmark(mw._sample(out_u, 0.5), [0, 0, 0])
        for a_, b_ in zip(got, [3.0, 4.0, 5.0]):
            self.assertAlmostEqual(a_, b_, places=9)
        # retimes ignore malformed frame times and non-dict frames
        out_r = mw.apply(weird, rig="R6", params={"retimes": [{"t0": 0.0, "t1": 1.0, "to0": 0.0, "to1": 2.0}]})
        self.assertEqual(len(out_r), len(weird))


if __name__ == "__main__":
    unittest.main()

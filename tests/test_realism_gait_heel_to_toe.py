"""Unit tests for bounce/core/realism/gait_heel_to_toe.py (no Blender needed).
Run from repo root: python3 -m unittest tests.test_realism_gait_heel_to_toe
"""
import copy
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from bounce.core.realism import gait_heel_to_toe as mod  # noqa: E402

DT = 1.0 / 60.0
STRIDE = 1.0
N = 60  # frames over exactly one stride cycle (0 .. 59/60 s)
AMP = math.radians(30.0)
HEEL = math.radians(18.0)
TOE = math.radians(25.0)


def _walk_frames(r15_existing=False):
    """Synthetic one-stride walk: left leg swing peaks forward (heel strike) at t=0, right at t=0.5s."""
    out = []
    for i in range(N):
        t = i * DT
        a = 2.0 * math.pi * t / STRIDE
        sl = AMP * math.cos(a)
        sr = -AMP * math.cos(a)
        fr = {
            "t": round(t, 6),
            "root": [1.0, 2.0, 0.0, 0.25],
            "joints": {
                "Torso": [0.0, 0.0, 0.0],
                "Head": [0.0, 0.0, 0.0],
                "Left Arm": [0.0, 0.0, 0.0],
                "Right Arm": [0.0, 0.0, 0.0],
                "Left Leg": [sl, 0.01, -0.02],
                "Right Leg": [sr, -0.01, 0.02],
            },
        }
        if r15_existing:
            fr["r15_joints"] = {
                "LeftUpperLeg": [sl, 0.0, 0.0],
                "RightUpperLeg": [sr, 0.0, 0.0],
                "LeftFoot": [0.10, -0.02, 0.03],
                "RightFoot": [-0.05, 0.0, 0.01],
            }
        out.append(fr)
    return out


def _rest_frames(r15=False):
    frames = []
    for i in range(5):
        fr = {
            "t": i * DT,
            "root": [0.0, 0.0, 0.0, 0.0],
            "joints": {"Left Leg": [0.0, 0.0, 0.0], "Right Leg": [0.0, 0.0, 0.0]},
        }
        if r15:
            fr["r15_joints"] = {"LeftFoot": [0.0, 0.0, 0.0], "RightFoot": [0.0, 0.0, 0.0]}
        frames.append(fr)
    return frames


class TestMetadata(unittest.TestCase):
    def test_contract_constants(self):
        self.assertEqual(mod.NAME, "gait-heel-to-toe")
        self.assertIsInstance(mod.TITLE, str)
        self.assertEqual(tuple(mod.RIGS), ("R6", "R15"))
        for k in ("step_period", "heel_deg", "toe_deg", "stance_frac", "phase_offset"):
            self.assertIn(k, mod.PARAMS)


class TestR15(unittest.TestCase):
    def test_phase_param_heel_flat_toe_and_additive(self):
        frames = _walk_frames(r15_existing=True)
        out = mod.apply(frames, rig="R15", params={"step_period": 0.5})
        # left t=0: phase 0 = heel strike (toe up, +x), existing 0.10 added
        l0 = out[0]["r15_joints"]["LeftFoot"]
        self.assertAlmostEqual(l0[0], 0.10 + HEEL, delta=1e-3)
        self.assertEqual(l0[1:], [-0.02, 0.03])
        # left t=0.2: phase 0.2 = flat between flat_end (0.12) and ball_start (0.372) -> unchanged 0.10
        l20 = out[12]["r15_joints"]["LeftFoot"]
        self.assertAlmostEqual(l20[0], 0.10, delta=1e-9)
        # left t=0.6: phase 0.6 = toe-off (toe down, -toe)
        l60 = out[36]["r15_joints"]["LeftFoot"]
        self.assertAlmostEqual(l60[0], 0.10 - TOE, delta=1e-3)
        # right at t=0 is at phase 0.5 (ball roll, between flat and toe-off): negative roll
        r0 = out[0]["r15_joints"]["RightFoot"]
        self.assertLess(r0[0], -0.05)
        self.assertGreater(r0[0], -0.05 - TOE + 1e-6)
        # right at t=0.5 is at phase 0.0 (heel strike for right)
        r30 = out[30]["r15_joints"]["RightFoot"]
        self.assertAlmostEqual(r30[0], -0.05 + HEEL, delta=1e-3)

    def test_derived_phase_signs(self):
        frames = _walk_frames(r15_existing=True)
        out = mod.apply(frames, rig="R15")
        # left near contact (t=0) toe-up positive
        self.assertGreater(out[0]["r15_joints"]["LeftFoot"][0] - 0.10, 0.7 * HEEL)
        # left near toe-off (t=0.6) toe-down negative
        self.assertLess(out[36]["r15_joints"]["LeftFoot"][0] - 0.10, -0.7 * TOE)
        # right near its contact (t=0.5) toe-up, near its toe-off (t=0.1? phase wraps 0.1+0.5=0.6 at t=0.1)
        self.assertGreater(out[30]["r15_joints"]["RightFoot"][0] + 0.05, 0.7 * HEEL)
        self.assertLess(out[6]["r15_joints"]["RightFoot"][0] + 0.05, -0.7 * TOE)

    def test_r15_missing_r15_joints_created_when_walking(self):
        frames = _walk_frames(r15_existing=False)
        for fr in frames:
            fr.pop("r15_joints", None)
        out = mod.apply(frames, rig="R15", params={"step_period": 0.5})
        self.assertIn("r15_joints", out[0])
        self.assertAlmostEqual(out[0]["r15_joints"]["LeftFoot"][0], HEEL, delta=1e-3)

    def test_r15_fallback_to_upper_leg_swing(self):
        frames = _walk_frames(r15_existing=True)
        for fr in frames:
            fr["joints"].pop("Left Leg")
            fr["joints"].pop("Right Leg")
        out = mod.apply(frames, rig="R15")
        self.assertGreater(out[0]["r15_joints"]["LeftFoot"][0] - 0.10, 0.5 * HEEL)


class TestR6(unittest.TestCase):
    def test_r6_twist_swing_raise_mapping(self):
        frames = _walk_frames(r15_existing=False)
        snap = copy.deepcopy(frames)
        out = mod.apply(frames, rig="R6", params={"step_period": 0.5})
        # left t=0 heel strike: x += swing share, y += raise share, z -= twist share
        l0 = out[0]["joints"]["Left Leg"]
        orig_l0 = snap[0]["joints"]["Left Leg"]
        self.assertAlmostEqual(l0[0], orig_l0[0] + 0.10 * HEEL, delta=1e-3)
        self.assertAlmostEqual(l0[1], orig_l0[1] + 0.12 * HEEL, delta=1e-3)
        self.assertAlmostEqual(l0[2], orig_l0[2] - 0.35 * HEEL, delta=1e-3)
        # left t=0.6 toe-off (negative roll): x down, y up, z positive
        l60 = out[36]["joints"]["Left Leg"]
        orig_l60 = snap[36]["joints"]["Left Leg"]
        self.assertAlmostEqual(l60[2], orig_l60[2] + 0.35 * TOE, delta=1e-3)
        self.assertLess(l60[0], orig_l60[0])
        # right at t=0 (phase 0.5, negative roll): mirrored y (negative) and z (negative)
        r0 = out[0]["joints"]["Right Leg"]
        self.assertLess(r0[1], -0.03)
        self.assertLess(r0[2], -0.05)
        # flat frame t=0.2 unchanged
        self.assertEqual(out[12]["joints"]["Left Leg"], snap[12]["joints"]["Left Leg"])

    def test_r6_derived_phase_signs(self):
        frames = _walk_frames(r15_existing=False)
        out = mod.apply(frames, rig="R6")
        l0 = out[0]["joints"]["Left Leg"]
        self.assertLess(l0[2], -0.2 * HEEL)
        l36 = out[36]["joints"]["Left Leg"]
        self.assertGreater(l36[2], 0.2 * TOE)


class TestSafety(unittest.TestCase):
    def test_zero_at_rest_both_rigs_and_with_cycle(self):
        for rig in ("R6", "R15"):
            frames = _rest_frames(r15=(rig == "R15"))
            for params in (None, {"step_period": 0.5}):
                out = mod.apply(frames, rig=rig, params=params)
                self.assertEqual(out, frames)

    def test_rest_frame_with_missing_joints_stays_missing(self):
        frames = [{"t": 0.0, "root": [0.0, 0.0, 0.0, 0.0]}]
        for rig in ("R6", "R15"):
            out = mod.apply(frames, rig=rig, params={"step_period": 0.5})
            self.assertEqual(out, frames)

    def test_input_not_mutated_and_root_untouched(self):
        frames = _walk_frames(r15_existing=True)
        snap = copy.deepcopy(frames)
        out = mod.apply(frames, rig="R15")
        self.assertEqual(frames, snap)
        self.assertIsNot(out, frames)
        for a, b in zip(frames, out):
            self.assertEqual(a["root"], b["root"])
        out[0]["r15_joints"]["LeftFoot"][0] = 99.0
        self.assertEqual(frames, snap)

    def test_deterministic(self):
        frames = _walk_frames(r15_existing=True)
        a = mod.apply(frames, rig="R15")
        b = mod.apply(frames, rig="R15")
        self.assertEqual(a, b)
        a6 = mod.apply(frames, rig="R6", params={"step_period": 0.25, "phase_offset": 0.3})
        b6 = mod.apply(frames, rig="R6", params={"step_period": 0.25, "phase_offset": 0.3})
        self.assertEqual(a6, b6)

    def test_empty_and_one_frame(self):
        self.assertEqual(mod.apply([]), [])
        self.assertEqual(mod.apply([], rig="R15"), [])
        frames = _walk_frames(r15_existing=True)
        one = [copy.deepcopy(frames[0])]
        snap = copy.deepcopy(one)
        for rig in ("R6", "R15"):
            out = mod.apply(one, rig=rig)
            self.assertEqual(out, snap)
            self.assertEqual(one, snap)

    def test_short_two_frames(self):
        frames = _walk_frames(r15_existing=True)[:2]
        snap = copy.deepcopy(frames)
        for rig in ("R6", "R15"):
            out = mod.apply(frames, rig=rig, params={"step_period": 0.5})
            self.assertEqual(len(out), 2)
            self.assertEqual(frames, snap)
            self.assertEqual(out[0]["root"], frames[0]["root"])

    def test_unsupported_rig_is_copy(self):
        frames = _walk_frames(r15_existing=True)
        out = mod.apply(frames, rig="R99")
        self.assertEqual(out, frames)
        self.assertIsNot(out, frames)

    def test_zero_amplitude_params_no_offsets(self):
        frames = _walk_frames(r15_existing=True)
        snap = copy.deepcopy(frames)
        out = mod.apply(frames, rig="R15", params={"step_period": 0.5, "heel_deg": 0.0, "toe_deg": 0.0})
        self.assertEqual(out, snap)

    def test_phase_offset_shifts_cycle(self):
        frames = _walk_frames(r15_existing=True)
        out = mod.apply(frames, rig="R15", params={"step_period": 0.5, "phase_offset": 0.6})
        # left at t=0 shifted to phase 0.6 -> toe-off
        self.assertAlmostEqual(out[0]["r15_joints"]["LeftFoot"][0], 0.10 - TOE, delta=1e-3)


def _moving_walk_frames(strides=1.0, times_scale=1.0):
    """One-stride walk whose root travels `strides` full strides in +y (stride = 2.89 m = 10.321 studs)."""
    stride_len = mod.PARAMS["stride_length"]
    out = _walk_frames(r15_existing=True)
    for i, fr in enumerate(out):
        t = i * DT * times_scale
        fr["t"] = round(t, 6)
        fr["root"] = [0.0, strides * stride_len * i / N, 0.0, 0.0]
    return out


class TestDistancePhase(unittest.TestCase):
    def test_root_travel_drives_phase_like_source_stride(self):
        frames = _moving_walk_frames()
        out = mod.apply(frames, rig="R15")
        # t=0 / distance 0 -> left heel strike
        self.assertAlmostEqual(out[0]["r15_joints"]["LeftFoot"][0], 0.10 + HEEL, delta=1e-3)
        # 0.6 stride covered -> left toe-off
        self.assertAlmostEqual(out[36]["r15_joints"]["LeftFoot"][0], 0.10 - TOE, delta=1e-3)
        # right is half a stride behind: distance 0.5 at t=0.5s -> right heel strike
        self.assertAlmostEqual(out[30]["r15_joints"]["RightFoot"][0], -0.05 + HEEL, delta=1e-3)
        # right at t=0 is at phase 0.5 -> inside ball roll, toe-down side
        r0 = out[0]["r15_joints"]["RightFoot"][0] - (-0.05)
        self.assertLess(r0, -0.5 * TOE)

    def test_phase_follows_distance_not_clock(self):
        a = _moving_walk_frames(strides=1.0, times_scale=1.0)
        b = _moving_walk_frames(strides=1.0, times_scale=2.0)  # same root positions, half the clock rate
        out_a = mod.apply(a, rig="R15")
        out_b = mod.apply(b, rig="R15")
        self.assertEqual([f["r15_joints"] for f in out_a], [f["r15_joints"] for f in out_b])

    def test_explicit_step_period_overrides_distance(self):
        frames = _moving_walk_frames(strides=2.0)  # covers 2 strides in 1 s
        out = mod.apply(frames, rig="R15", params={"step_period": 0.5})  # clock = 1 stride per s
        # clock phase at t=0.6s is 0.6 -> toe-off, whereas distance phase would be 0.2
        self.assertAlmostEqual(out[36]["r15_joints"]["LeftFoot"][0], 0.10 - TOE, delta=1e-3)

    def test_distance_disabled_falls_back_to_swing(self):
        moving = _moving_walk_frames(strides=2.0)
        fixed = _walk_frames(r15_existing=True)
        out_m = mod.apply(moving, rig="R15", params={"stride_length": 0.0})
        out_f = mod.apply(fixed, rig="R15")
        # identical swing-derived offset since root travel is ignored
        self.assertAlmostEqual(out_m[0]["r15_joints"]["LeftFoot"][0], out_f[0]["r15_joints"]["LeftFoot"][0], delta=1e-9)
        self.assertAlmostEqual(out_m[36]["r15_joints"]["LeftFoot"][0], out_f[36]["r15_joints"]["LeftFoot"][0], delta=1e-9)

    def test_moving_root_without_leg_swing_is_zeroed(self):
        frames = _moving_walk_frames()
        for fr in frames:
            fr["joints"]["Left Leg"] = [0.0, 0.0, 0.0]
            fr["joints"]["Right Leg"] = [0.0, 0.0, 0.0]
            fr["r15_joints"]["LeftUpperLeg"] = [0.0, 0.0, 0.0]
            fr["r15_joints"]["RightUpperLeg"] = [0.0, 0.0, 0.0]
        snap = copy.deepcopy(frames)
        for rig in ("R6", "R15"):
            out = mod.apply(frames, rig=rig)
            self.assertEqual(out, snap)
            self.assertEqual(frames, snap)

    def test_r6_distance_drive_uses_foot_roll_mapping(self):
        frames = _moving_walk_frames()
        out = mod.apply(frames, rig="R6")
        orig = frames[0]["joints"]["Left Leg"]
        l0 = out[0]["joints"]["Left Leg"]
        self.assertAlmostEqual(l0[0], orig[0] + 0.10 * HEEL, delta=1e-3)
        self.assertAlmostEqual(l0[2], orig[2] - 0.35 * HEEL, delta=1e-3)
        self.assertEqual(frames[0]["joints"]["Left Leg"], orig)  # input not mutated

    def test_backward_root_motion_still_cycles(self):
        frames = _moving_walk_frames()
        for fr in frames:
            fr["root"][1] = -fr["root"][1]
        out = mod.apply(frames, rig="R15")
        self.assertAlmostEqual(out[0]["r15_joints"]["LeftFoot"][0], 0.10 + HEEL, delta=1e-3)
        self.assertAlmostEqual(out[36]["r15_joints"]["LeftFoot"][0], 0.10 - TOE, delta=1e-3)

    def test_custom_stride_length_scales_phase(self):
        frames = _moving_walk_frames(strides=1.0)
        # half the stride length -> 2 full cycles over the same travel: same phase at t=0 and t=0.5
        out = mod.apply(frames, rig="R15", params={"stride_length": mod.PARAMS["stride_length"] * 0.5})
        self.assertAlmostEqual(out[0]["r15_joints"]["LeftFoot"][0], 0.10 + HEEL, delta=1e-3)
        self.assertAlmostEqual(out[30]["r15_joints"]["LeftFoot"][0], 0.10 + HEEL, delta=1e-3)


class TestRobustness(unittest.TestCase):
    def test_param_clamps_hold(self):
        frames = _moving_walk_frames()
        out = mod.apply(frames, rig="R15", params={
            "heel_deg": 999.0, "toe_deg": 999.0, "stance_frac": 0.99,
            "flat_frac": -5.0, "ball_frac": 9.0,
        })
        cap = math.radians(60.0) + 1e-9
        for fr in out:
            for k in ("LeftFoot", "RightFoot"):
                d = fr["r15_joints"][k][0]
                base = 0.10 if k == "LeftFoot" else -0.05
                self.assertLessEqual(abs(d - base), cap)

    def test_malformed_joint_values_do_not_raise_or_nan(self):
        frames = _moving_walk_frames()
        frames[0]["joints"]["Left Leg"] = ["x", None, float("nan")]
        frames[1]["joints"]["Right Leg"] = [None, 0.0]
        frames[2]["r15_joints"]["LeftFoot"] = "bad"
        out = mod.apply(frames, rig="R15")
        self.assertTrue(all(math.isfinite(x) for x in out[0]["r15_joints"]["LeftFoot"]))
        self.assertTrue(all(math.isfinite(x) for x in out[1]["r15_joints"]["RightFoot"]))
        def _numeric_finite(v):
            return isinstance(v, list) and all(isinstance(x, (int, float)) for x in v)
        for fr in out:
            for v in list(fr["r15_joints"].values()) + list(fr["joints"].values()):
                if _numeric_finite(v):
                    self.assertTrue(all(math.isfinite(x) for x in v))
        out6 = mod.apply(frames, rig="R6")
        self.assertTrue(all(math.isfinite(x) for x in out6[0]["joints"]["Left Leg"]))
        for fr in out6:
            for v in fr["joints"].values():
                if _numeric_finite(v):
                    self.assertTrue(all(math.isfinite(x) for x in v))

    def test_bad_timestamps_and_non_dict_frames(self):
        frames = _walk_frames(r15_existing=True)
        frames[0]["t"] = float("nan")
        frames[1]["t"] = "nope"
        frames[2]["t"] = float("inf")
        frames.append(None)
        snap = copy.deepcopy(frames)
        out = mod.apply(frames, rig="R15", params={"step_period": 0.5})
        self.assertEqual(len(out), len(frames))
        self.assertEqual(frames, snap)
        for fr in out:
            if isinstance(fr, dict):
                for v in fr["r15_joints"].values():
                    self.assertTrue(all(math.isfinite(x) for x in v))

    def test_bad_params_fall_back_to_defaults(self):
        frames = _walk_frames(r15_existing=True)
        params = {"step_period": "bad", "heel_deg": None, "toe_deg": float("nan"),
                  "stance_frac": "x", "phase_offset": None, "stride_length": None}
        out = mod.apply(frames, rig="R15", params=params)
        base = mod.apply(frames, rig="R15")
        self.assertEqual(out, base)
        self.assertEqual(params["heel_deg"], None)  # params dict not mutated

    def test_params_dict_not_mutated(self):
        frames = _walk_frames(r15_existing=True)
        params = {"step_period": 0.5, "heel_deg": 12.0}
        snap = dict(params)
        mod.apply(frames, rig="R15", params=params)
        self.assertEqual(params, snap)


if __name__ == "__main__":
    unittest.main()

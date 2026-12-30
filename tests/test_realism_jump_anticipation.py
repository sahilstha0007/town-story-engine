"""Unit tests for bounce/core/realism/jump_anticipation.py (feature 07).

    python3 -m unittest tests.test_realism_jump_anticipation
"""
import copy
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from bounce.core.realism import jump_anticipation as ja  # noqa: E402

FPS = 30.0
R15_BONES = (
    "LowerTorso", "UpperTorso", "Head",
    "LeftUpperArm", "LeftLowerArm", "LeftHand",
    "RightUpperArm", "RightLowerArm", "RightHand",
    "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
    "RightUpperLeg", "RightLowerLeg", "RightFoot",
)
R6_JOINTS = ("Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg")


def _frame(i, x, y, z, r15=False):
    fr = {
        "t": round(i / FPS, 5),
        "root": [x, y, z, 0.0],
        "joints": {name: [0.0, 0.0, 0.0] for name in R6_JOINTS},
    }
    if r15:
        fr["r15_joints"] = {b: [0.0, 0.0, 0.0] for b in R15_BONES}
    return fr


def make_jump(r15=False, ground=10, air=8, height=0.9):
    """Ground (z=0) -> crouch-free takeoff -> parabola -> landing (z=0)."""
    frames = []
    for i in range(ground):
        frames.append(_frame(i, 0.0, 0.0, 0.0, r15))
    takeoff = ground
    for j in range(air):
        u = (j + 1) / float(air + 1)
        z = height * 4.0 * u * (1.0 - u) + 0.2 * (1.0 - u)
        frames.append(_frame(ground + j, 0.0, 0.1 * (j + 1), z, r15))
    for k in range(6):
        frames.append(_frame(ground + air + k, 0.0, 0.1 * air, 0.0, r15))
    return frames, takeoff


class TestJumpAnticipation(unittest.TestCase):
    def _check_common(self, rig, r15):
        src, takeoff = make_jump(r15=r15)
        orig = copy.deepcopy(src)
        out = ja.apply(src, rig=rig)
        self.assertEqual(src, orig, "input must not be mutated")
        self.assertEqual(out, ja.apply(src, rig=rig), "deterministic")
        self.assertEqual(len(out), len(src))

        # horizontal root unchanged on every frame
        for a, b in zip(src, out):
            self.assertEqual(a["root"][0], b["root"][0])
            self.assertEqual(a["root"][1], b["root"][1])
            self.assertEqual(a["root"][3], b["root"][3])

        # crouch dip exists in the anticipation window, zero at takeoff
        window = range(max(0, takeoff - ja.PARAMS["anticipation_frames"]), takeoff)
        dip = max(0.0 - out[i]["root"][2] for i in window)
        self.assertGreater(dip, 0.2)
        self.assertLessEqual(dip, ja.PARAMS["crouch_depth"] + 1e-9)
        self.assertAlmostEqual(out[takeoff]["root"][2], src[takeoff]["root"][2])

        # takeoff time, air arc and landing preserved
        for i in range(takeoff, len(src)):
            self.assertAlmostEqual(out[i]["root"][2], src[i]["root"][2])
            self.assertEqual(out[i]["joints"], src[i]["joints"])

        # frames before the window untouched
        for i in range(0, max(0, takeoff - ja.PARAMS["anticipation_frames"])):
            self.assertEqual(out[i], src[i])

        # torso pitches forward (Torso x negative) and arms swing back (x negative)
        peak = out[takeoff - 2]
        self.assertLess(peak["joints"]["Torso"][0], -0.1)
        self.assertLess(peak["joints"]["Left Arm"][0], -0.1)
        self.assertLess(peak["joints"]["Right Arm"][0], -0.1)

        if r15:
            pj = peak["r15_joints"]
            self.assertLess(pj["UpperTorso"][0], 0.0)
            self.assertLess(pj["LowerTorso"][0], 0.0)
            for side in ("Left", "Right"):
                self.assertGreater(pj[side + "UpperLeg"][0], 0.0)
                self.assertLess(pj[side + "LowerLeg"][0], 0.0)
                self.assertGreater(pj[side + "Foot"][0], 0.0)
                # flat sole: upper + lower + foot == 0
                self.assertAlmostEqual(pj[side + "UpperLeg"][0] + pj[side + "LowerLeg"][0]
                                       + pj[side + "Foot"][0], 0.0, places=9)

    def test_r6(self):
        self._check_common("R6", r15=False)

    def test_r15(self):
        self._check_common("R15", r15=True)

    def test_flat_walk_unchanged(self):
        frames = []
        for i in range(20):
            z = -0.05 * (0.5 - 0.5 * math.cos(2 * math.pi * i / 8.0))
            frames.append(_frame(i, 0.2 * i, 0.0, z, r15=False))
        out = ja.apply(frames, rig="R6")
        self.assertEqual(out, frames)

    def test_existing_crouch_blends_not_double_dips(self):
        src, takeoff = make_jump(r15=False)
        for i in range(takeoff - 4, takeoff):
            src[i]["root"][2] -= 0.2
        out = ja.apply(src, rig="R6", params={"crouch_depth": 0.35})
        window = range(max(0, takeoff - ja.PARAMS["anticipation_frames"]), takeoff)
        dip = max(0.0 - out[i]["root"][2] for i in window)
        self.assertGreater(dip, 0.2)
        self.assertLessEqual(dip, 0.35 + 1e-6)
        # already deep enough -> unchanged copy
        src2, t2 = make_jump(r15=False)
        for i in range(t2 - 4, t2):
            src2[i]["root"][2] -= 0.4
        out2 = ja.apply(src2, rig="R6")
        self.assertEqual(out2, src2)
        self.assertIsNot(out2, src2)

    def test_empty_short_and_missing_joints(self):
        self.assertEqual(ja.apply([], rig="R6"), [])
        self.assertEqual(ja.apply([], rig="R15"), [])
        one = [_frame(0, 0.0, 0.0, 0.0, r15=True)]
        out1 = ja.apply(one, rig="R15")
        self.assertEqual(out1, one)
        self.assertIsNot(out1, one)
        # jump with joints/r15_joints missing must not raise
        src, takeoff = make_jump(r15=True)
        for fr in src:
            del fr["joints"]
            del fr["r15_joints"]
        out = ja.apply(src, rig="R15")
        self.assertLess(out[takeoff - 2]["root"][2], 0.0)
        self.assertIn("r15_joints", out[takeoff - 2])

    def test_unsupported_rig_copy(self):
        src, _ = make_jump()
        out = ja.apply(src, rig="R99")
        self.assertEqual(out, src)
        self.assertIsNot(out, src)

    def test_source_timing_defaults(self):
        # Source: left foot down -> hips lowest at 0.30 s (9 fr) -> toe-off at 0.47 s (14 fr).
        self.assertEqual(ja.PARAMS["anticipation_frames"], 14)
        self.assertEqual(ja.PARAMS["release_frames"], 5)
        self.assertEqual(ja.PARAMS["anticipation_frames"] - ja.PARAMS["release_frames"], 9)

    def test_source_timing_rise_peak_release(self):
        src, takeoff = make_jump(ground=30)
        self.assertEqual(takeoff, 30)
        out = ja.apply(src, rig="R6")
        depth = ja.PARAMS["crouch_depth"]
        start = takeoff - ja.PARAMS["anticipation_frames"]   # 16
        peak = takeoff - ja.PARAMS["release_frames"]         # 25
        for i in range(0, start):
            self.assertEqual(out[i], src[i])
        self.assertAlmostEqual(out[peak]["root"][2], -depth, places=9)
        rise = [out[i]["root"][2] for i in range(start, peak + 1)]
        for a, b in zip(rise, rise[1:]):
            self.assertGreaterEqual(a, b)   # sink grows -> z non-increasing
        rel = [out[i]["root"][2] - src[i]["root"][2] for i in range(peak, takeoff + 1)]
        for a, b in zip(rel, rel[1:]):
            self.assertLessEqual(a, b)      # release offsets return up to 0
        self.assertAlmostEqual(rel[-1], 0.0)
        # release_frames over the end: 5 frame intervals from peak to takeoff.
        self.assertEqual(len(rel) - 1, 5)
        self.assertEqual(out[takeoff], src[takeoff])

    def test_legacy_timing_params_backward_compatible(self):
        src, takeoff = make_jump(ground=30)
        out = ja.apply(src, rig="R6", params={"anticipation_frames": 8, "release_frames": 2})
        self.assertEqual(out[takeoff - 8]["root"][2], 0.0)
        self.assertAlmostEqual(out[takeoff - 2]["root"][2], -0.35, places=9)
        self.assertAlmostEqual(out[takeoff - 1]["root"][2], -0.175, places=9)
        self.assertEqual(out[takeoff], src[takeoff])

    def test_zero_release_and_disabled_params(self):
        src, takeoff = make_jump(ground=30)
        out = ja.apply(src, rig="R6", params={"anticipation_frames": 8, "release_frames": 0})
        # full crouch on the last pre-takeoff frame, then release at takeoff (no snap shortfall)
        self.assertAlmostEqual(out[takeoff - 1]["root"][2], -0.35, places=9)
        self.assertEqual(out[takeoff], src[takeoff])
        for zero in ({"anticipation_frames": 0}, {"anticipation_frames": -3}, {"crouch_depth": 0}):
            out0 = ja.apply(src, rig="R6", params=zero)
            self.assertEqual(out0, src)
            self.assertIsNot(out0, src)

    def test_ease_variants_and_unknown_ease(self):
        src, takeoff = make_jump(ground=30)
        for ease in ("smooth", "linear", "in", "out", "heavy"):
            out = ja.apply(src, rig="R6", params={"ease": ease})
            self.assertAlmostEqual(out[takeoff - 5]["root"][2], -0.35, places=9)
            self.assertAlmostEqual(out[takeoff - 1]["root"][2],
                                   -0.35 * (1.0 - ja._ease(0.8, ease)), places=9)
            self.assertEqual(out[takeoff], src[takeoff])
        self.assertEqual(ja.apply(src, rig="R6", params={"ease": "bogus"}),
                         ja.apply(src, rig="R6", params={"ease": "smooth"}))

    def test_window_clipped_near_clip_start(self):
        src, takeoff = make_jump(ground=4)
        self.assertEqual(takeoff, 4)
        out = ja.apply(src, rig="R6")
        self.assertEqual(len(out), len(src))
        self.assertEqual(out[0], src[0])          # rise starts at 0 at clip start
        self.assertAlmostEqual(out[1]["root"][2], -0.35, places=9)  # truncated peak
        self.assertEqual(out[takeoff], src[takeoff])
        for fr, base in zip(out, src):
            self.assertGreaterEqual(fr["root"][2], base["root"][2] - 0.35 - 1e-9)
        # one-frame window: full crouch one frame before takeoff, zero offset at takeoff
        out1 = ja.apply(src, rig="R6", params={"anticipation_frames": 1})
        self.assertAlmostEqual(out1[takeoff - 1]["root"][2], -0.35, places=9)
        self.assertEqual(out1[takeoff], src[takeoff])

    def test_r15_explicit_overrides_additive_and_elbows_untouched(self):
        src, takeoff = make_jump(r15=True, ground=30)
        for fr in src:
            r = fr["r15_joints"]
            r["LowerTorso"] = [0.10, 0.0, 0.0]
            r["UpperTorso"] = [0.20, 0.0, 0.0]
            r["Head"] = [0.05, 0.0, 0.0]
            r["LeftUpperArm"] = [0.20, 0.05, 0.0]
            r["RightUpperArm"] = [-0.10, -0.02, 0.0]
            r["LeftLowerArm"] = [0.70, 0.0, 0.0]
            r["RightLowerArm"] = [0.60, 0.0, 0.0]
            r["LeftHand"] = [0.30, 0.0, 0.0]
            r["RightHand"] = [-0.30, 0.0, 0.0]
        orig = copy.deepcopy(src)
        out = ja.apply(src, rig="R15")
        self.assertEqual(src, orig)
        pk = out[takeoff - 5]
        pitch = math.radians(ja.PARAMS["torso_pitch_deg"])
        arm = math.radians(ja.PARAMS["arm_back_deg"])
        r = pk["r15_joints"]
        self.assertAlmostEqual(r["LowerTorso"][0], 0.10 - 0.4 * pitch, places=9)
        self.assertAlmostEqual(r["UpperTorso"][0], 0.20 - 0.6 * pitch, places=9)
        self.assertAlmostEqual(r["Head"][0], 0.05 + 0.35 * pitch, places=9)
        self.assertAlmostEqual(r["LeftUpperArm"][0], 0.20 - arm, places=9)
        self.assertAlmostEqual(r["LeftUpperArm"][1], 0.05 + 0.15 * arm, places=9)
        self.assertAlmostEqual(r["RightUpperArm"][0], -0.10 - arm, places=9)
        self.assertAlmostEqual(r["RightUpperArm"][1], -0.02 - 0.15 * arm, places=9)
        self.assertEqual(r["LeftLowerArm"], [0.70, 0.0, 0.0])
        self.assertEqual(r["RightLowerArm"], [0.60, 0.0, 0.0])
        self.assertEqual(r["LeftHand"], [0.30, 0.0, 0.0])
        self.assertEqual(r["RightHand"], [-0.30, 0.0, 0.0])
        self.assertAlmostEqual(pk["joints"]["Torso"][0], -pitch, places=9)
        self.assertAlmostEqual(pk["joints"]["Left Arm"][0], -arm, places=9)
        for side in ("Left", "Right"):
            self.assertAlmostEqual(
                r[side + "UpperLeg"][0] + r[side + "LowerLeg"][0] + r[side + "Foot"][0],
                0.0, places=9)

    def test_r15_missing_r15_joints_keeps_procedural_arms(self):
        src, takeoff = make_jump(r15=True, ground=30)
        for fr in src:
            del fr["r15_joints"]
            fr["joints"]["Torso"] = [0.10, 0.0, 0.0]
            fr["joints"]["Left Leg"] = [0.20, 0.0, 0.0]
        out = ja.apply(src, rig="R15")
        pk = out[takeoff - 5]
        r = pk["r15_joints"]
        # Only bones the solver drives are created; elbows/wrists/torso/head stay procedural.
        self.assertEqual(set(r), {
            "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
            "RightUpperLeg", "RightLowerLeg", "RightFoot",
        })
        for b in ("LeftUpperArm", "LeftLowerArm", "LeftHand", "Head", "LowerTorso", "UpperTorso"):
            self.assertNotIn(b, r)
        pitch = math.radians(ja.PARAMS["torso_pitch_deg"])
        arm = math.radians(ja.PARAMS["arm_back_deg"])
        knee = math.radians(ja.PARAMS["knee_bend_deg"])
        self.assertAlmostEqual(r["LeftUpperLeg"][0], 0.20 + 0.5 * knee, places=9)
        self.assertAlmostEqual(r["LeftLowerLeg"][0], -knee, places=9)
        self.assertAlmostEqual(r["LeftFoot"][0], -0.20 + 0.5 * knee, places=9)
        for side in ("Left", "Right"):
            self.assertAlmostEqual(
                r[side + "UpperLeg"][0] + r[side + "LowerLeg"][0] + r[side + "Foot"][0],
                0.0, places=9)
        self.assertAlmostEqual(pk["joints"]["Left Arm"][0], -arm, places=9)
        self.assertAlmostEqual(pk["joints"]["Torso"][0], 0.10 - pitch, places=9)

    def test_tuple_and_partial_joint_entries_preserved(self):
        src, takeoff = make_jump(ground=30)
        for fr in src:
            fr["root"] = tuple(fr["root"])
            fr["joints"]["Torso"] = (0.1,)
            fr["joints"]["Left Arm"] = (0.2, 0.1)
        orig = copy.deepcopy(src)
        out = ja.apply(src, rig="R6")
        self.assertEqual(src, orig)
        pk = out[takeoff - 5]
        pitch = math.radians(ja.PARAMS["torso_pitch_deg"])
        arm = math.radians(ja.PARAMS["arm_back_deg"])
        self.assertEqual(len(pk["root"]), 4)
        self.assertEqual(pk["root"][:2], [0.0, 0.0])
        self.assertEqual(pk["root"][3], 0.0)
        self.assertAlmostEqual(pk["root"][2], -0.35, places=9)
        self.assertEqual(len(pk["joints"]["Torso"]), 3)
        self.assertAlmostEqual(pk["joints"]["Torso"][0], 0.1 - pitch, places=9)
        self.assertEqual(len(pk["joints"]["Left Arm"]), 3)
        self.assertAlmostEqual(pk["joints"]["Left Arm"][0], 0.2 - arm, places=9)
        self.assertAlmostEqual(pk["joints"]["Left Arm"][1], 0.1 + 0.15 * arm, places=9)

    def test_bad_params_rig_case_and_corrupt_frames(self):
        src, takeoff = make_jump(ground=30)
        out = ja.apply(src, rig="R6", params={
            "crouch_depth": "nope", "torso_pitch_deg": None, "release_frames": "x",
            "anticipation_frames": None, "min_air_frames": 0, "air_threshold": -1,
            "ease": "bogus", "unknown": 123,
        })
        self.assertEqual(len(out), len(src))
        self.assertAlmostEqual(out[takeoff - 5]["root"][2], -ja.PARAMS["crouch_depth"], places=9)
        self.assertEqual(ja.apply(src, rig="r15"), ja.apply(src, rig="R15"))
        self.assertEqual(ja.apply([None, None, None], rig="R6"), [None, None, None])
        self.assertEqual(ja.apply([{}, {}, {}], rig="R15"), [{}, {}, {}])
        mixed, t = make_jump(ground=30)
        mixed[t - 3] = None
        out_mixed = ja.apply(mixed, rig="R6")
        self.assertIsNone(out_mixed[t - 3])
        self.assertLess(out_mixed[t - 5]["root"][2], 0.0)


if __name__ == "__main__":
    unittest.main()

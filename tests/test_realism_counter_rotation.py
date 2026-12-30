import copy
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from bounce.core.realism import counter_rotation as cr  # noqa: E402

DT = 1.0 / 30.0


def frame(t, legs=(0.0, 0.0), torso=0.0, yaw=0.0, head=0.0, r15=False):
    fr = {
        "t": t,
        "root": [0.0, 0.0, 0.0, yaw],
        "joints": {
            "Torso": [0.0, 0.0, torso],
            "Head": [0.0, 0.0, head],
            "Left Arm": [0.0, 0.0, 0.0],
            "Right Arm": [0.0, 0.0, 0.0],
            "Left Leg": [legs[0], 0.0, 0.0],
            "Right Leg": [legs[1], 0.0, 0.0],
        },
    }
    if r15:
        fr["r15_joints"] = {k: [0.0, 0.0, 0.0] for k in (
            "LowerTorso", "UpperTorso", "Head",
            "LeftUpperArm", "LeftLowerArm", "LeftHand",
            "RightUpperArm", "RightLowerArm", "RightHand",
            "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
            "RightUpperLeg", "RightLowerLeg", "RightFoot",
        )}
    return fr


def walk_frames(rig, n=6, amp=0.5, yaw=0.0, torso=0.0, head=0.0, alternate=True):
    r15 = rig == "R15"
    out = []
    for i in range(n):
        s = 1.0 if (i % 2 == 0 or not alternate) else -1.0
        out.append(frame(i * DT, legs=(amp * s, -amp * s),
                         torso=torso, yaw=yaw, head=head, r15=r15))
    return out


def turn_frames(rig, n=8):
    r15 = rig == "R15"
    return [frame(i * DT, yaw=0.05 * i, r15=r15) for i in range(n)]


def z_off(out_frame, in_frame, rig):
    if rig == "R15":
        return (out_frame["r15_joints"]["LowerTorso"][2]
                - in_frame["r15_joints"]["LowerTorso"][2],
                out_frame["r15_joints"]["UpperTorso"][2]
                - in_frame["r15_joints"]["UpperTorso"][2])
    return (out_frame["joints"]["Torso"][2] - in_frame["joints"]["Torso"][2],
            out_frame["joints"]["Head"][2] - in_frame["joints"]["Head"][2])


class TestCounterRotation(unittest.TestCase):
    def test_metadata(self):
        self.assertEqual(cr.NAME, "counter-rotation")
        self.assertIn("R6", cr.RIGS)
        self.assertIn("R15", cr.RIGS)
        for k in ("stride_twist_deg", "turn_twist_deg", "punch_twist_deg",
                  "hip_share", "roll_ratio", "lag_frames", "max_twist_deg",
                  "head_counter"):
            self.assertIn(k, cr.PARAMS)

    def test_empty_and_short_and_missing(self):
        self.assertEqual(cr.apply([], "R6"), [])
        self.assertEqual(cr.apply([], "R15"), [])
        one = [{"t": 0.0}]
        out = cr.apply(one, "R6")
        self.assertEqual(out, one)
        out = cr.apply([{"t": 0.0, "root": [0, 0, 0, 0]}], "R15")
        self.assertEqual(out, copy.deepcopy([{"t": 0.0, "root": [0, 0, 0, 0]}]))
        # missing joints plus stride still must not raise
        odd = [{"t": 0.0, "joints": {"Left Leg": [0.4, 0, 0]}}, {"t": DT, "joints": {}}]
        res = cr.apply(odd, "R6")
        self.assertEqual(len(res), 2)
        # invalid / non-finite params fall back to defaults
        res = cr.apply(odd, "R6", {"hip_share": "bad", "max_twist_deg": float("nan"),
                                   "head_counter": 5.0})
        self.assertEqual(len(res), 2)

    def test_unsupported_rig_returns_copy(self):
        src = walk_frames("R6")
        out = cr.apply(src, "NOPE")
        self.assertEqual(out, src)
        self.assertIsNot(out, src)

    def test_at_rest_unchanged_both_rigs(self):
        for rig in ("R6", "R15"):
            r15 = rig == "R15"
            src = [frame(i * DT, r15=r15) for i in range(5)]
            snap = copy.deepcopy(src)
            out = cr.apply(src, rig)
            self.assertEqual(out, snap, rig)

    def test_walk_stride_opposite_sign_pelvis_chest(self):
        # R15: LowerTorso and local UpperTorso twist opposite; world pelvis/shoulder are 24-32 deg apart
        src = walk_frames("R15", n=6, amp=0.5, alternate=False)
        snap = copy.deepcopy(src)
        out = cr.apply(src, "R15")
        self.assertEqual(src, snap)
        for i in range(len(src)):
            lo, up = z_off(out[i], src[i], "R15")
            self.assertGreater(lo, 0.0, i)
            self.assertLess(up, 0.0, i)
            self.assertAlmostEqual(lo, -up * cr.PARAMS["hip_share"], places=5)
            # world shoulder twist = pelvis + local chest; relative = pelvis - shoulder = -up
            shoulder = lo + up
            self.assertLess(shoulder, 0.0, i)
            relative_deg = math.degrees(lo - shoulder)
            self.assertGreaterEqual(relative_deg, 24.0)
            self.assertLessEqual(relative_deg, 32.0)
            self.assertAlmostEqual(abs(math.degrees(lo)), 14.0, places=4)
            self.assertAlmostEqual(abs(math.degrees(shoulder)), 14.0, places=4)
            # subtle opposite roll counter, x untouched
            in_lo = src[i]["r15_joints"]["LowerTorso"]
            in_up = src[i]["r15_joints"]["UpperTorso"]
            out_lo = out[i]["r15_joints"]["LowerTorso"]
            out_up = out[i]["r15_joints"]["UpperTorso"]
            self.assertAlmostEqual(out_lo[0], in_lo[0])
            self.assertAlmostEqual(out_up[0], in_up[0])
            self.assertLess(out_lo[1], 0.0)
            self.assertGreater(out_up[1], 0.0)
        # R6: Torso twist vs Head counter-twist opposite signs
        src6 = walk_frames("R6", n=6, amp=0.5, alternate=False)
        out6 = cr.apply(src6, "R6")
        for i in range(len(src6)):
            tor, head = z_off(out6[i], src6[i], "R6")
            self.assertLess(tor, 0.0, i)
            self.assertGreater(head, 0.0, i)
            self.assertAlmostEqual(tor + head, 0.0, places=9)
            self.assertAlmostEqual(abs(math.degrees(tor)), 14.0, places=4)
            # Torso roll counter set, legs/root/arms untouched
            self.assertGreater(out6[i]["joints"]["Torso"][1], 0.0)
            self.assertEqual(out6[i]["root"], src6[i]["root"])
            self.assertEqual(out6[i]["joints"]["Left Leg"], src6[i]["joints"]["Left Leg"])
            self.assertEqual(out6[i]["joints"]["Right Leg"], src6[i]["joints"]["Right Leg"])
            self.assertEqual(out6[i]["joints"]["Left Arm"], src6[i]["joints"]["Left Arm"])
            self.assertEqual(out6[i]["joints"]["Right Arm"], src6[i]["joints"]["Right Arm"])

    def test_turn_without_stride_counter_twist(self):
        for rig in ("R6", "R15"):
            src = turn_frames(rig)
            out = cr.apply(src, rig)
            lo, up = z_off(out[4], src[4], rig)
            self.assertNotAlmostEqual(lo, 0.0, places=6, msg=rig)
            self.assertNotAlmostEqual(up, 0.0, places=6, msg=rig)
            self.assertLess(lo * up, 0.0, rig)

    def test_existing_torso_twist_drives_counter_rotation(self):
        for rig in ("R6", "R15"):
            r15 = rig == "R15"
            src = [frame(i * DT, torso=0.4, r15=r15) for i in range(4)]
            out = cr.apply(src, rig)
            lo, up = z_off(out[2], src[2], rig)
            self.assertNotAlmostEqual(lo, 0.0, places=6, msg=rig)
            self.assertLess(lo * up, 0.0, rig)
            if rig == "R15":
                # counter to the existing chest twist: pelvis offset negative, local chest offset positive
                self.assertLess(lo, 0.0)
                self.assertGreater(up, 0.0)

    def test_scales_with_stride_and_clamps_to_max(self):
        for rig in ("R6", "R15"):
            r15 = rig == "R15"
            def offset(amp, params=None):
                src = [frame(i * DT, legs=(amp, -amp), r15=r15) for i in range(3)]
                out = cr.apply(src, rig, params=params)
                return z_off(out[1], src[1], rig)[0]
            a = offset(0.2, {"lag_frames": 0.0})
            b = offset(0.4, {"lag_frames": 0.0})
            self.assertAlmostEqual(b, 2.0 * a, places=6, msg=rig)
            share = cr.PARAMS["hip_share"] if rig == "R15" else 1.0 - cr.PARAMS["hip_share"]
            max_deg = cr.PARAMS["max_twist_deg"]
            big = offset(10.0, {"lag_frames": 0.0})
            self.assertAlmostEqual(abs(big), math.radians(max_deg) * share,
                                   places=6, msg=rig)
            tight = offset(10.0, {"lag_frames": 0.0, "max_twist_deg": 8.0})
            self.assertAlmostEqual(abs(tight), math.radians(8.0) * share,
                                   places=6, msg=rig)

    def test_head_counter_keeps_gaze_on_r6(self):
        src = walk_frames("R6", n=4, amp=0.5, head=0.2)
        out = cr.apply(src, "R6")
        for i in range(len(src)):
            old_sum = src[i]["joints"]["Torso"][2] + src[i]["joints"]["Head"][2]
            new_sum = out[i]["joints"]["Torso"][2] + out[i]["joints"]["Head"][2]
            self.assertAlmostEqual(new_sum, old_sum, places=9)
            self.assertNotAlmostEqual(out[i]["joints"]["Torso"][2], src[i]["joints"]["Torso"][2])

    def test_head_counter_leaves_at_most_7deg_residual_on_r15(self):
        src = walk_frames("R15", n=6, amp=0.5, head=0.2, alternate=False)
        out = cr.apply(src, "R15")
        for i in range(len(src)):
            def face_yaw(fr):
                return (fr["r15_joints"]["LowerTorso"][2]
                        + fr["r15_joints"]["UpperTorso"][2]
                        + fr["r15_joints"]["Head"][2])
            residual = abs(math.degrees(face_yaw(out[i]) - face_yaw(src[i])))
            self.assertLessEqual(residual, 7.0, i)
            # semantic Head is kept in sync with the R15 Head override
            self.assertAlmostEqual(out[i]["joints"]["Head"][2] - src[i]["joints"]["Head"][2],
                                   out[i]["r15_joints"]["Head"][2] - src[i]["r15_joints"]["Head"][2],
                                   places=9)
        # with head_counter=0 the residual is the full shoulder world twist
        raw = cr.apply(src, "R15", {"head_counter": 0.0})
        lo, up = z_off(raw[0], src[0], "R15")
        self.assertGreater(abs(math.degrees(lo + up)), 7.0)

    def test_r15_uses_existing_bone_bases_and_keeps_root(self):
        src = walk_frames("R15", n=4, amp=0.5, torso=0.3, alternate=False)
        for i, fr in enumerate(src):
            fr["r15_joints"]["LowerTorso"] = [0.1, 0.02, 0.12]
            fr["r15_joints"]["UpperTorso"] = [0.2, -0.03, 0.18]
            fr["r15_joints"]["LeftUpperLeg"] = [0.4, 0.0, 0.0]
        snap = copy.deepcopy(src)
        out = cr.apply(src, "R15")
        self.assertEqual(src, snap)
        for i in range(len(src)):
            self.assertEqual(out[i]["root"], src[i]["root"])
            for k in ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg"):
                self.assertEqual(out[i]["joints"][k], src[i]["joints"][k])
            self.assertEqual(out[i]["r15_joints"]["LeftUpperLeg"],
                             src[i]["r15_joints"]["LeftUpperLeg"])
            lo = out[i]["r15_joints"]["LowerTorso"]
            up = out[i]["r15_joints"]["UpperTorso"]
            slo = src[i]["r15_joints"]["LowerTorso"]
            sup = src[i]["r15_joints"]["UpperTorso"]
            self.assertAlmostEqual(lo[0], slo[0])
            self.assertAlmostEqual(up[0], sup[0])
            # pelvis takes hip_share of relative twist, local chest takes the full counter-twist
            self.assertAlmostEqual(lo[2] - slo[2], -(up[2] - sup[2]) * cr.PARAMS["hip_share"],
                                   places=5)
            # head counter cancels the world shoulder delta (pelvis + local chest)
            head_dz = out[i]["joints"]["Head"][2] - src[i]["joints"]["Head"][2]
            self.assertAlmostEqual(head_dz, -(lo[2] - slo[2] + up[2] - sup[2]), places=9)
            self.assertAlmostEqual(out[i]["r15_joints"]["Head"][2]
                                   - src[i]["r15_joints"]["Head"][2], head_dz, places=9)

    def test_missing_r15_head_override_still_counters_semantic_head(self):
        src = walk_frames("R15", n=3, amp=0.5, alternate=False)
        for fr in src:
            del fr["r15_joints"]["Head"]
        out = cr.apply(src, "R15")
        self.assertNotAlmostEqual(out[0]["joints"]["Head"][2],
                                  src[0]["joints"]["Head"][2], places=6)
        self.assertNotIn("Head", out[0]["r15_joints"])

    def test_upper_body_lag_delays_chest(self):
        # a single-frame stride pulse: pelvis responds on frame 0, chest lags behind
        src = [frame(0.0, legs=(0.5, -0.5)), frame(DT, legs=(0.0, 0.0))]
        out = cr.apply(src, "R6", {"lag_frames": 1.0})
        torso0 = out[0]["joints"]["Torso"][2] - src[0]["joints"]["Torso"][2]
        torso1 = out[1]["joints"]["Torso"][2] - src[1]["joints"]["Torso"][2]
        self.assertNotAlmostEqual(torso0, 0.0, places=6)
        self.assertGreater(abs(torso1), 0.0)
        # at t=DT the upper body samples t=0, so it is still non-zero (lagged), unlike a 0-lag run
        out0 = cr.apply(src, "R6", {"lag_frames": 0.0})
        self.assertAlmostEqual(out0[1]["joints"]["Torso"][2], src[1]["joints"]["Torso"][2])
        self.assertNotAlmostEqual(torso1, 0.0, places=6)

    def test_determinism(self):
        for rig in ("R6", "R15"):
            src = walk_frames(rig, n=8, amp=0.5, torso=0.2)
            snap = copy.deepcopy(src)
            a = cr.apply(src, rig)
            b = cr.apply(src, rig)
            self.assertEqual(a, b, rig)
            self.assertEqual(src, snap, rig)


if __name__ == "__main__":
    unittest.main()

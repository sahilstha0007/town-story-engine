"""Unit tests for bounce.core.realism.landing_recovery (feature 09)."""
import copy
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from bounce.core.realism import landing_recovery as lr  # noqa: E402

R15_JOINTS = (
    "LowerTorso", "UpperTorso", "Head",
    "LeftUpperArm", "LeftLowerArm", "LeftHand",
    "RightUpperArm", "RightLowerArm", "RightHand",
    "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
    "RightUpperLeg", "RightLowerLeg", "RightFoot",
)


def _pose(t, root, joints=None, r15=None):
    fr = {"t": t, "root": list(root), "joints": copy.deepcopy(joints or {})}
    if r15 is not None:
        fr["r15_joints"] = copy.deepcopy(r15)
    return fr


def _jump_track(rig, fps=30.0, tail=30):
    """Stand -> rise -> fall to ground at frame 8 -> hold on ground."""
    zs = [0.0, 0.0, 0.15, 0.45, 0.70, 0.68, 0.50, 0.22]
    zs += [0.0] * (1 + tail)
    base_j = {
        "Torso": [0.05, 0.01, -0.02], "Head": [-0.03, 0.0, 0.0],
        "Left Arm": [0.10, 0.02, 0.0], "Right Arm": [-0.10, -0.02, 0.0],
        "Left Leg": [0.02, 0.0, 0.0], "Right Leg": [-0.02, 0.0, 0.0],
    }
    base_r15 = {name: [0.01, 0.0, 0.0] for name in R15_JOINTS}
    frames = []
    for i, z in enumerate(zs):
        frames.append(_pose(
            i / fps,
            (1.5 + 0.05 * i, -2.0 + 0.1 * i, z, 0.4),
            base_j,
            base_r15 if rig == "R15" else None,
        ))
    return frames, 8


class TestLandingRecovery(unittest.TestCase):
    def _check_landing(self, rig):
        frames, cidx = _jump_track(rig)
        before = copy.deepcopy(frames)
        out = lr.apply(frames, rig=rig)
        self.assertEqual(frames, before, "input frames mutated")

        # root z dips after contact, never below clamp, recovers to original
        orig_z = [f["root"][2] for f in frames]
        z = [f["root"][2] for f in out]
        self.assertEqual(z[:cidx + 1], orig_z[:cidx + 1], "contact frame should not be pre-displaced")
        dip = min(z[cidx:])
        self.assertLess(dip, orig_z[cidx] - 0.1, "root z must dip after contact")
        self.assertGreaterEqual(dip, lr.PARAMS["ground_z"] - lr.PARAMS["hip_drop"] - 1e-9, "below ground clamp")
        self.assertAlmostEqual(z[-1], orig_z[-1], places=6, msg="root z must recover")
        self.assertGreater(min(range(len(z)), key=lambda i: z[i]), cidx, "dip peak must be after contact")

        # contact frame horizontal + yaw unchanged; speed loss lags post-contact and persists after recovery
        self.assertEqual(out[cidx]["root"][:2], frames[cidx]["root"][:2])
        for a, b in zip(frames, out):
            self.assertEqual(b["root"][3], a["root"][3])
        for axis in (0, 1):
            self.assertLess(out[-1]["root"][axis], frames[-1]["root"][axis],
                            "speed loss must leave a lag behind the path")
        # after abs+rec (contact + 15.75 frames) the lag is constant (speed regained)
        tail = len(frames) - 4
        for axis in (0, 1):
            lags = [frames[i]["root"][axis] - out[i]["root"][axis] for i in range(tail, len(frames))]
            for lag in lags:
                self.assertGreater(lag, 0.0)
                self.assertAlmostEqual(lag, lags[0], places=9)

        # torso pitch peaks after contact and decays toward original
        base = frames[0]["joints"]["Torso"][0]
        tx = [f["joints"]["Torso"][0] for f in out]
        self.assertLess(min(tx), base - 0.1, "torso must pitch forward")
        peak_i = min(range(len(tx)), key=lambda i: tx[i])
        self.assertGreater(peak_i, cidx, "torso pitch peak must be after contact")
        self.assertAlmostEqual(tx[-1], base, places=6, msg="torso pitch must return to original")
        # head nod and arm trail follow the same envelope
        self.assertLess(min(f["joints"]["Head"][0] for f in out), frames[0]["joints"]["Head"][0] - 0.05)
        self.assertLess(min(f["joints"]["Left Arm"][0] for f in out), frames[0]["joints"]["Left Arm"][0] - 0.1)

        if rig == "R15":
            for side in ("Left", "Right"):
                lower = [f["r15_joints"][side + "LowerLeg"][0] for f in out]
                upper = [f["r15_joints"][side + "UpperLeg"][0] for f in out]
                foot = [f["r15_joints"][side + "Foot"][0] for f in out]
                b = frames[0]["r15_joints"][side + "LowerLeg"][0]
                self.assertLess(min(lower), b - 0.5, side + " knee must flex")
                self.assertGreater(max(upper), frames[0]["r15_joints"][side + "UpperLeg"][0] + 0.25)
                self.assertGreater(max(foot), frames[0]["r15_joints"][side + "Foot"][0] + 0.25)
                self.assertAlmostEqual(lower[-1], b, places=6, msg=side + " knee must recover")
                # untouched R15 bones stay identical
                self.assertEqual(out[-1]["r15_joints"][side + "Hand"], frames[-1]["r15_joints"][side + "Hand"])
            race = copy.deepcopy(out)
            self.assertEqual(lr.apply(frames, rig="R15"), race, "not deterministic")
        else:
            leg_delta = out[cidx + int(lr.PARAMS["absorb_frames"])]["joints"]["Left Leg"]
            self.assertNotEqual(leg_delta, frames[cidx + int(lr.PARAMS["absorb_frames"])]["joints"]["Left Leg"])
            self.assertEqual(out[-1]["joints"]["Left Leg"], frames[-1]["joints"]["Left Leg"])
            self.assertNotIn("r15_joints", out[-1])
            self.assertEqual(lr.apply(frames, rig="R6"), out, "not deterministic")
        return out, frames

    def test_r6_jump_landing(self):
        self._check_landing("R6")

    def test_r15_jump_landing(self):
        self._check_landing("R15")

    def test_source_defaults_and_clamps(self):
        # source ratio 0.25/0.85 of prashna_r15 hip 2.0609 studs; timings 0.15s and 0.525s at 30 fps
        self.assertAlmostEqual(lr.PARAMS["hip_drop"], 0.25 / 0.85 * 2.0609, places=2)
        self.assertAlmostEqual(lr.PARAMS["absorb_frames"], 0.15 * 30.0, places=6)
        self.assertAlmostEqual(lr.PARAMS["absorb_frames"] + lr.PARAMS["recovery_frames"], 0.525 * 30.0, places=6)
        # R15 knee amplitude clamps to renderer 1.60 rad; hip/ankle follow the clamped angle
        frames, cidx = _jump_track("R15")
        out = lr.apply(frames, rig="R15", params={"knee_bend_deg": 120.0, "leg_asymmetry": 0.0,
                                                   "absorb_frames": 3.0})
        fr = out[cidx + 3]
        for side in ("Left", "Right"):
            base = frames[cidx + 3]["r15_joints"][side + "LowerLeg"][0]
            delta = fr["r15_joints"][side + "LowerLeg"][0] - base
            self.assertGreaterEqual(delta, -1.60 - 1e-9)
            self.assertAlmostEqual(delta, -1.60, places=6)

    def test_leg_asymmetry_and_speed_loss_zero(self):
        frames, cidx = _jump_track("R15")
        out = lr.apply(frames, rig="R15")
        fr = out[cidx + 5]
        left = abs(fr["r15_joints"]["LeftLowerLeg"][0])
        right = abs(fr["r15_joints"]["RightLowerLeg"][0])
        self.assertGreater(right, left, "trail (right) knee must fold deeper than lead (left)")
        frames6, c6 = _jump_track("R6")
        out6 = lr.apply(frames6, rig="R6")
        self.assertGreater(abs(out6[c6 + 5]["joints"]["Right Leg"][0]),
                           abs(out6[c6 + 5]["joints"]["Left Leg"][0]))
        # speed_loss=0 keeps horizontal root path exactly
        zero = lr.apply(frames6, rig="R6", params={"speed_loss": 0.0})
        for a, b in zip(frames6, zero):
            self.assertEqual(a["root"][:2], b["root"][:2])
        # zero horizontal motion -> no lag regardless of speed_loss
        still = [_pose(i / 30.0, (0.0, 0.0, z, 0.0)) for i, z in enumerate([0.0, 0.5, 0.4, 0.1] + [0.0] * 16)]
        out_still = lr.apply(still, rig="R6")
        for a, b in zip(still, out_still):
            self.assertEqual(a["root"][0], b["root"][0])

    def test_explicit_contacts_drop(self):
        # Elevated constant height then drop straight to ground; explicit contact time overrides detection.
        frames = [_pose(i / 30.0, (0.0, 0.0, 2.0 if i < 3 else 0.0, 0.0)) for i in range(20)]
        out = lr.apply(frames, rig="R6", params={"contacts": [0.1], "ground_z": 0.0})
        cidx = 3
        self.assertLess(min(f["root"][2] for f in out[cidx:]), -0.05)
        self.assertAlmostEqual(out[-1]["root"][2], 0.0, places=6)
        # explicit contact at t=0 overrides auto-detection (frame 2 is still mid-air)
        override = lr.apply(frames, rig="R6", params={"contacts": [0.0]})
        self.assertEqual(out[2]["root"][2], 2.0, "auto detection should not trigger mid-air")
        self.assertLess(override[2]["root"][2], 2.0, "explicit contact must trigger on the fall")
        # explicit empty list disables detection
        same = lr.apply(frames, rig="R6", params={"contacts": []})
        self.assertEqual(same, frames)

    def test_walk_only_unchanged(self):
        import math
        for rig in ("R6", "R15"):
            frames = []
            for i in range(40):
                z = 0.14 * max(0.0, math.sin(i * 0.7))  # run bob stays under air tolerance
                frames.append(_pose(i / 30.0, (i * 0.1, 0.0, z, 0.0),
                                    {"Torso": [0.1, 0.0, 0.0]},
                                    {n: [0.0, 0.0, 0.0] for n in R15_JOINTS} if rig == "R15" else None))
            out = lr.apply(frames, rig=rig)
            self.assertEqual(out, frames, "walk-only track must be unchanged")

    def test_ground_clamp_and_low_z(self):
        # Already-sunk root stays untouched (never pushed further, never raised).
        frames = [_pose(0, (0.0, 0.0, 1.5, 0.0))]
        frames += [_pose(i / 30.0, (0.0, 0.0, -0.5, 0.0)) for i in range(1, 20)]
        out = lr.apply(frames, rig="R6", params={"contacts": [0.0], "ground_z": 0.0, "hip_drop": 0.2})
        self.assertEqual(out[0]["root"][2], 1.5)
        for f in out[1:]:
            self.assertEqual(f["root"][2], -0.5)

    def test_empty_short_missing_safe(self):
        self.assertEqual(lr.apply([], rig="R6"), [])
        one = [_pose(0.0, (0.0, 0.0, 0.0, 0.0))]
        self.assertEqual(lr.apply(one, rig="R6"), one)
        # frames with no joints / no r15_joints / missing root keys must not raise
        frames = [{"t": 0.0, "root": [0.0, 0.0, 1.0, 0.0]}, {"t": 0.1, "root": [0.0, 0.0, 0.0, 0.0]}]
        frames += [{"t": 0.1 + i / 30.0} for i in range(1, 25)]
        frames[1]["root"] = [0.0, 0.0, 0.0, 0.0]
        out = lr.apply(frames, rig="R6", params={"contacts": [0.1]})
        self.assertEqual(len(out), len(frames))
        out15 = lr.apply(frames, rig="R15", params={"contacts": [0.1], "contacts2": 0})
        self.assertEqual(len(out15), len(frames))
        # unsupported rig returns unmodified copy
        base = [_pose(i / 30.0, (0.0, 0.0, z, 0.0)) for i, z in enumerate([0.0, 0.5, 0.5, 0.0, 0.0, 0.0])]
        self.assertEqual(lr.apply(base, rig="R99"), base)

    def test_truncated_at_track_end(self):
        # Track ends mid-recovery: no crash, partial offsets, still monotone-ish back toward 0 at last frame.
        frames = [_pose(i / 30.0, (0.0, 0.0, z, 0.0)) for i, z in enumerate([0.0, 0.5, 0.4, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0])]
        out = lr.apply(frames, rig="R6", params={"absorb_frames": 2, "recovery_frames": 20})
        self.assertLess(out[4]["root"][2], 0.0)
        self.assertLess(abs(out[4]["root"][2]), lr.PARAMS["hip_drop"] + 1e-9)
        self.assertNotEqual(out[8]["joints"]["Torso"][0], 0.0)


if __name__ == "__main__":
    unittest.main()

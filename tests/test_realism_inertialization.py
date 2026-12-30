"""Unit tests for bounce.core.realism.inertialization (feature 13, R6 + R15)."""
import copy
import unittest

from bounce.core.realism import inertialization as iz

R6_JOINTS = ("Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg")
R15_JOINTS = (
    "LowerTorso", "UpperTorso", "Head",
    "LeftUpperArm", "LeftLowerArm", "LeftHand",
    "RightUpperArm", "RightLowerArm", "RightHand",
    "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
    "RightUpperLeg", "RightLowerLeg", "RightFoot",
)
FPS = 30.0


def make_frames(rig, n=30, base=0.0, slope=0.0, root_base=(0.0, 0.0, 0.0, 0.0),
                root_slope=(0.0, 0.0, 0.0, 0.0), fps=FPS):
    out = []
    for i in range(n):
        root = [root_base[k] + root_slope[k] * i for k in range(4)]
        joints = {name: [base + slope * i + 0.1 * k for k in range(3)] for name in R6_JOINTS}
        fr = {"t": i / fps, "root": root, "joints": joints}
        if rig == "R15":
            fr["r15_joints"] = {name: [0.5 * base + slope * i + 0.05 * k for k in range(3)]
                                for name in R15_JOINTS}
        out.append(fr)
    return out


def pose_of(fr):
    """Comparable numeric view of a frame (root + joints + r15_joints)."""
    return {k: fr[k] for k in ("root", "joints", "r15_joints") if k in fr}


def max_pose_diff(a, b):
    """Max abs component difference between two pose frames."""
    worst = 0.0
    fa, fb = iz._flat_frame(a), iz._flat_frame(b)
    for pth in set(fa) | set(fb):
        worst = max(worst, abs(fa.get(pth, 0.0) - fb.get(pth, 0.0)))
    return worst


class InertializationTest(unittest.TestCase):
    def test_no_transitions_unchanged(self):
        for rig in ("R6", "R15"):
            src = make_frames(rig, 20, base=0.2, slope=0.01)
            snap = copy.deepcopy(src)
            self.assertEqual(iz.apply(src, rig=rig), snap)
            self.assertEqual(iz.apply(src, rig=rig, params={"transitions": []}), snap)
            self.assertEqual(src, snap)

    def test_contract_metadata(self):
        self.assertEqual(iz.NAME, "inertialization")
        self.assertEqual(iz.RIGS, ("R6", "R15"))
        self.assertIn("transitions", iz.PARAMS)
        self.assertEqual(iz.PARAMS["bounce"], 0.0)
        self.assertIsNone(iz.PARAMS["durations"])
        self.assertFalse(iz.PARAMS["clear_fall_velocity"])
        self.assertEqual(iz.SOURCE_DURATIONS, {
            "legs": 0.4, "upper": 0.46, "staff": 0.5, "hips": 0.55, "velocity": 0.2})

    def test_pose_continuous_at_blend_start(self):
        for rig in ("R6", "R15"):
            src = make_frames(rig, 30, base=0.1, slope=0.02, root_slope=(0.05, 0.02, 0.0, 0.001))
            tgt = make_frames(rig, 30, base=0.8, slope=-0.01, root_slope=(0.0, 0.0, 0.0, -0.002))
            tr = {"t": 0.5, "duration": 0.4, "target": tgt}
            res = iz.apply(src, rig=rig, params={"transitions": [tr]})
            # frame 15 sits exactly at t=0.5: result equals the last pre-blend pose (frame 14), no pop
            self.assertAlmostEqual(max_pose_diff(res[15], src[14]), 0.0, places=12)
            # and the jump from frame 14 to frame 15 is zero on every channel
            self.assertAlmostEqual(max_pose_diff(res[15], res[14]), 0.0, places=12)
            # continuity into the next frame: slope is near the outgoing clip velocity, not the target's
            dt = 1.0 / FPS
            src_v = (iz._flat_frame(src[14])[("joints", "Torso", 0)]
                     - iz._flat_frame(src[13])[("joints", "Torso", 0)]) / dt
            res_v = (iz._flat_frame(res[16])[("joints", "Torso", 0)]
                     - iz._flat_frame(res[15])[("joints", "Torso", 0)]) / dt
            tgt_v = -0.01 / dt
            self.assertAlmostEqual(res_v, src_v, delta=abs(src_v - tgt_v) * 0.35)

    def test_offset_decays_to_zero_by_duration(self):
        for rig in ("R6", "R15"):
            src = make_frames(rig, 30, base=0.1, slope=0.02)
            tgt = make_frames(rig, 30, base=0.8, slope=-0.01)
            tr = {"t": 0.5, "duration": 0.4, "target": tgt}
            res = iz.apply(src, rig=rig, params={"transitions": [tr]})
            i0, dur_frames = 15, 12
            # still blending mid-window and (small residual) one frame before the end
            self.assertGreater(max_pose_diff(res[i0 + dur_frames // 2], tgt[dur_frames // 2]), 1e-2)
            self.assertGreater(max_pose_diff(res[i0 + dur_frames - 1], tgt[dur_frames - 1]), 1e-5)
            # exact target at and after t + duration
            for i in range(i0 + dur_frames, 30):
                k = i - i0
                self.assertLessEqual(max_pose_diff(res[i], tgt[k]), 1e-9)
            # offset magnitude strictly decays over the blend window
            offs = [max_pose_diff(res[i], tgt[i - i0]) for i in range(i0, i0 + dur_frames)]
            self.assertTrue(all(offs[j] >= offs[j + 1] - 1e-12 for j in range(len(offs) - 1)))

    def test_velocity_contribution_present(self):
        for rig in ("R6", "R15"):
            src = make_frames(rig, 30, base=0.1, slope=0.03)
            # target is static and equals the outgoing pose at t- -> pose offset d0 = 0, v0 != 0
            static = src[14]
            tgt = [copy.deepcopy(static) for _ in range(30)]
            for j, fr in enumerate(tgt):
                fr["t"] = j / FPS
            tr = {"t": 0.5, "duration": 0.5, "target": tgt}
            res = iz.apply(src, rig=rig, params={"transitions": [tr]})
            # pose offset at start is zero...
            self.assertAlmostEqual(max_pose_diff(res[15], static), 0.0, places=12)
            # ...but the first blended step carries outgoing velocity forward
            d = res[16]["joints"]["Torso"][0] - res[15]["joints"]["Torso"][0]
            self.assertGreater(d, 0.0)
            self.assertAlmostEqual(d, 0.03, delta=0.03 * 0.35)
            # R15 r15_joints carry it too
            if rig == "R15":
                d15 = res[16]["r15_joints"]["UpperTorso"][0] - res[15]["r15_joints"]["UpperTorso"][0]
                self.assertGreater(d15, 0.0)

    def test_duration_zero_switches_immediately(self):
        for rig in ("R6", "R15"):
            src = make_frames(rig, 30, base=0.1, slope=0.02)
            tgt = make_frames(rig, 30, base=0.8, slope=-0.01)
            tr = {"t": 0.5, "duration": 0.0, "target": tgt}
            res = iz.apply(src, rig=rig, params={"transitions": [tr]})
            for i in range(15, 30):
                self.assertLessEqual(max_pose_diff(res[i], tgt[i - 15]), 1e-12)
            self.assertEqual(res[:15], src[:15])

    def test_target_dict_pose_and_before_t_untouched(self):
        for rig in ("R6", "R15"):
            src = make_frames(rig, 30, base=0.1, slope=0.02)
            snap = copy.deepcopy(src)
            tpose = make_frames(rig, 1, base=0.9)[0]
            tpose.pop("t", None)
            tr = {"t": 0.5, "duration": 0.3, "target": tpose}
            res = iz.apply(src, rig=rig, params={"transitions": [tr]})
            self.assertEqual(src, snap)  # input not mutated
            self.assertEqual(res[:15], snap[:15])  # before t untouched
            self.assertLessEqual(max_pose_diff(res[15], src[14]), 1e-12)
            for i in range(15 + 9, 30):
                self.assertLessEqual(max_pose_diff(res[i], tpose), 1e-12)

    def test_determinism_and_input_not_mutated(self):
        for rig in ("R6", "R15"):
            src = make_frames(rig, 30, base=0.1, slope=0.02)
            tgt = make_frames(rig, 30, base=0.8, slope=-0.01)
            snap = copy.deepcopy(src)
            tsnap = copy.deepcopy(tgt)
            tr = {"t": 0.4, "duration": 0.5, "target": tgt}
            a = iz.apply(src, rig=rig, params={"transitions": [tr]})
            b = iz.apply(src, rig=rig, params={"transitions": [tr]})
            self.assertEqual(a, b)
            self.assertEqual(src, snap)
            self.assertEqual(tgt, tsnap)
            self.assertEqual([f["t"] for f in a], [f["t"] for f in src])

    def test_bounce_bounded_and_exact_endpoints(self):
        for rig in ("R6", "R15"):
            src = make_frames(rig, 30, base=0.1, slope=0.02)
            tgt = make_frames(rig, 30, base=0.8, slope=-0.01)
            base = iz.apply(src, rig=rig, params={"transitions": [{"t": 0.5, "duration": 0.4, "target": tgt}]})
            res = iz.apply(src, rig=rig, params={
                "bounce": 0.25, "transitions": [{"t": 0.5, "duration": 0.4, "target": tgt}]})
            self.assertLessEqual(max_pose_diff(res[15], src[14]), 1e-12)
            for i in range(27, 30):
                self.assertLessEqual(max_pose_diff(res[i], tgt[i - 15]), 1e-9)
            mid = max(max_pose_diff(res[i], base[i]) for i in range(15, 27))
            self.assertGreater(mid, 1e-4)
            # bounded: no channel wanders beyond ~1.5x the starting offset (small bounce)
            d0 = max_pose_diff(src[14], tgt[0])
            for i in range(15, 27):
                self.assertLessEqual(max_pose_diff(res[i], tgt[i - 15]), d0 * 1.5 + 1e-9)

    def test_multiple_transitions_chain(self):
        for rig in ("R6", "R15"):
            src = make_frames(rig, 45, base=0.0, slope=0.0)
            t1 = make_frames(rig, 30, base=0.5, slope=0.0)
            t2 = make_frames(rig, 30, base=1.5, slope=0.0)
            res = iz.apply(src, rig=rig, params={"transitions": [
                {"t": 0.2, "duration": 0.2, "target": t1},
                {"t": 0.6, "duration": 0.2, "target": t2},
            ]})
            self.assertLessEqual(max_pose_diff(res[12], t1[6]), 1e-9)  # after first blend (t=0.2+0.2)
            self.assertLessEqual(max_pose_diff(res[24], t2[6]), 1e-9)  # after second blend (t=0.6+0.2)
            self.assertAlmostEqual(max_pose_diff(res[18], res[17]), 0.0, places=12)  # second seam continuous

    def test_empty_short_missing_and_unsupported_rig(self):
        self.assertEqual(iz.apply([], rig="R6", params={"transitions": [{"t": 0, "duration": 0.2,
                                                                         "target": {"joints": {}}}]}), [])
        one = [{"t": 0.0, "root": [0.0, 0.0, 0.0, 0.0], "joints": {"Torso": [0.3, 0.0, 0.0]}}]
        res = iz.apply(one, rig="R6", params={"transitions": [{"t": 0.0, "duration": 0.2,
                                                               "target": {"joints": {"Torso": [0.0, 0.0, 0.0]}}}]})
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["joints"]["Torso"], [0.0, 0.0, 0.0])

        sparse = [{"t": i / FPS, "root": [0.0, 0.0, 0.0, 0.0], "joints": {"Torso": [0.1 * i, 0.0, 0.0]}}
                  for i in range(10)]
        tgt = [{"t": i / FPS, "joints": {"Torso": [0.0, 0.0, 0.0]}} for i in range(10)]
        res = iz.apply(sparse, rig="R15", params={"transitions": [{"t": 0.1, "duration": 0.2, "target": tgt}]})
        self.assertEqual(len(res), 10)
        self.assertLessEqual(abs(res[9]["joints"]["Torso"][0]), 1e-9)

        src = make_frames("R6", 10, base=0.1)
        snap = copy.deepcopy(src)
        res = iz.apply(src, rig="R99", params={"transitions": [{"t": 0.0, "duration": 0.2, "target": src}]})
        self.assertEqual(res, snap)
        self.assertEqual(src, snap)

    def test_bounce_zero_slope_at_both_seams(self):
        du = 1e-5
        for bounce in (0.0, 0.25, 1.0):
            start = (iz._pose_decay(du, bounce) - iz._pose_decay(0.0, bounce)) / du
            end = (iz._pose_decay(1.0, bounce) - iz._pose_decay(1.0 - du, bounce)) / du
            self.assertLess(abs(start), 1e-3)
            self.assertLess(abs(end), 1e-3)

    def test_source_group_durations_and_velocity_duration(self):
        for rig in ("R6", "R15"):
            src = make_frames(rig, 45, base=0.1, slope=0.01, root_slope=(0.05, 0.0, 0.0, 0.0))
            tgt = make_frames(rig, 45, base=1.0, slope=0.0, root_slope=(0.05, 0.0, 0.0, 0.0))
            for fr in src:
                fr["staff"] = [0.0, 0.0]
            for fr in tgt:
                fr["staff"] = [1.0, 1.0]
            tr = {"t": 0.5, "duration": 0.4, "target": tgt}
            res = iz.apply(src, rig=rig, params={"durations": iz.SOURCE_DURATIONS, "transitions": [tr]})
            if rig == "R6":
                leg_out = res[27]["joints"]["Left Leg"][0]
                leg_tgt = tgt[12]["joints"]["Left Leg"][0]
            else:
                leg_out = res[27]["r15_joints"]["LeftFoot"][0]
                leg_tgt = tgt[12]["r15_joints"]["LeftFoot"][0]
            self.assertAlmostEqual(leg_out, leg_tgt, places=9)  # legs done at 0.4 s
            self.assertGreater(abs(res[28]["joints"]["Torso"][0] - tgt[13]["joints"]["Torso"][0]), 1e-4)
            self.assertAlmostEqual(res[29]["joints"]["Torso"][0],
                                   tgt[14]["joints"]["Torso"][0], places=9)  # upper done at 0.46 s
            self.assertGreater(abs(res[29]["staff"][0] - 1.0), 1e-4)
            self.assertAlmostEqual(res[30]["staff"][0], 1.0, places=9)  # staff done at 0.5 s
            self.assertGreater(abs(res[30]["root"][0] - tgt[15]["root"][0]), 1e-4)
            self.assertAlmostEqual(res[32]["root"][0], tgt[17]["root"][0], places=9)  # hips at 0.55 s
            if rig == "R15":
                lt_tgt30 = tgt[15]["r15_joints"]["LowerTorso"][0]
                self.assertGreater(abs(res[30]["r15_joints"]["LowerTorso"][0] - lt_tgt30), 1e-4)
                self.assertAlmostEqual(res[32]["r15_joints"]["LowerTorso"][0],
                                       tgt[17]["r15_joints"]["LowerTorso"][0], places=9)

        # velocity dies in 0.2 s even when the pose offset is zero (target = outgoing pose)
        for rig in ("R6", "R15"):
            src = make_frames(rig, 30, base=0.1, slope=0.02, root_slope=(0.05, 0.0, 0.0, 0.0))
            static = copy.deepcopy(src[14])
            static.pop("t", None)
            tclip = []
            for j in range(30):
                frame = copy.deepcopy(static)
                frame["t"] = j / FPS
                tclip.append(frame)
            res_v = iz.apply(src, rig=rig, params={
                "durations": iz.SOURCE_DURATIONS,
                "transitions": [{"t": 0.5, "duration": 0.5, "target": tclip}]})
            self.assertGreater(max_pose_diff(res_v[20], res_v[21]), 1e-5)  # t=0.667 < 0.7
            for j in range(21, 30):
                self.assertLessEqual(max_pose_diff(res_v[j], tclip[j - 15]), 1e-12)

    def test_clear_fall_velocity_on_landing(self):
        for rig in ("R6", "R15"):
            src = make_frames(rig, 30, base=0.1, slope=0.01,
                              root_base=(0.0, 0.0, 5.0, 0.0), root_slope=(0.05, 0.0, -0.5, 0.0))
            static = copy.deepcopy(src[14])
            static.pop("t", None)
            tclip = [dict(copy.deepcopy(static), t=j / FPS) for j in range(30)]
            tr = {"t": 0.5, "duration": 0.5, "target": tclip}
            kept = iz.apply(src, rig=rig, params={"transitions": [tr]})
            cleared = iz.apply(src, rig=rig, params={"clear_fall_velocity": True, "transitions": [tr]})
            z0 = src[14]["root"][2]
            self.assertLess(kept[16]["root"][2], z0)
            self.assertAlmostEqual(cleared[16]["root"][2], z0, places=9)
            self.assertGreater(cleared[16]["root"][0], src[14]["root"][0])
            overridden = iz.apply(src, rig=rig, params={
                "clear_fall_velocity": True,
                "transitions": [dict(tr, clear_fall_velocity=False)]})
            self.assertLess(overridden[16]["root"][2], z0)

    def test_invalid_duration_and_missing_paths(self):
        src = make_frames("R6", 15, base=0.1, slope=0.02)
        snap = copy.deepcopy(src)
        self.assertEqual(iz.apply(src, params={"transitions": [
            {"t": 0.1, "duration": float("nan"), "target": src}]}), snap)
        tpose = {"root": [0.0, 0.0, 0.0, 0.0], "joints": {},
                 "r15_joints": {"Head": [1.0, 1.0, 1.0]}}
        res = iz.apply(src, params={"transitions": [{"t": 0.2, "duration": 0.2, "target": tpose}]})
        self.assertTrue(all("r15_joints" not in fr for fr in res))
        self.assertEqual(src, snap)
        nan_b = iz.apply(src, params={"bounce": float("nan"), "transitions": [
            {"t": 0.2, "duration": 0.2, "target": src[6]}]})
        zero_b = iz.apply(src, params={"transitions": [
            {"t": 0.2, "duration": 0.2, "target": src[6]}]})
        self.assertEqual(nan_b, zero_b)


if __name__ == "__main__":
    unittest.main()

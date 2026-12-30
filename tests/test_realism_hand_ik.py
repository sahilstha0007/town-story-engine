"""Unit tests for bounce.core.realism.hand_ik (R6 + R15 hand IK)."""
import copy
import math
import unittest

from bounce.core.realism import hand_ik

R15_JOINTS = (
    "LowerTorso", "UpperTorso", "Head",
    "LeftUpperArm", "LeftLowerArm", "LeftHand",
    "RightUpperArm", "RightLowerArm", "RightHand",
    "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
    "RightUpperLeg", "RightLowerLeg", "RightFoot",
)
R6_JOINTS = ("Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg")


def _frames(n=31, fps=30.0, root=(0.0, 0.0, 0.0, 0.0), r6=True, r15=True):
    out = []
    for i in range(n):
        fr = {"t": i / fps, "root": list(root)}
        if r6:
            fr["joints"] = {k: [0.0, 0.0, 0.0] for k in R6_JOINTS}
        if r15:
            fr["r15_joints"] = {k: [0.0, 0.0, 0.0] for k in R15_JOINTS}
        out.append(fr)
    return out


def _all_finite(frame, rig):
    if rig == "R6":
        return all(math.isfinite(x) for v in frame.get("joints", {}).values() for x in v)
    return all(math.isfinite(x) for v in frame.get("r15_joints", {}).values() for x in v)


def _assert_vec_close(tc, a, b, tol=1e-6, msg=""):
    for i in range(3):
        tc.assertAlmostEqual(a[i], b[i], delta=tol, msg="%s component %d: %r vs %r" % (msg, i, a, b))


class TestR15HandIK(unittest.TestCase):
    def setUp(self):
        self.frames = _frames(n=31, fps=30.0)
        self.params = {
            "blend": 0.1,
            "targets": [{
                "hand": "right", "t0": 0.1, "t1": 0.8,
                "target": [1.32, 0.6, 2.74],
            }, {
                "hand": "left", "t0": 0.1, "t1": 0.8,
                "target": [-1.35, 0.7, 2.8],
            }],
        }

    def test_reachable_targets_hit(self):
        out = hand_ik.apply(self.frames, "R15", self.params)
        fr = out[15]  # t = 0.5, hold phase
        _assert_vec_close(self, hand_ik.hand_position(fr, "right", "R15", self.params),
                          [1.32, 0.6, 2.74], msg="R15 right reach")
        _assert_vec_close(self, hand_ik.hand_position(fr, "left", "R15", self.params),
                          [-1.35, 0.7, 2.8], msg="R15 left reach")
        for i in (12, 15, 20):
            for b in ("RightUpperArm", "RightLowerArm"):
                self.assertNotEqual(fr["r15_joints"][b], [0.0, 0.0, 0.0])
            self.assertTrue(_all_finite(out[i], "R15"))

    def test_unreachable_clamps_along_ray(self):
        target = [10.0, 5.0, 5.0]
        params = {"targets": [{"hand": "right", "t0": 0.1, "t1": 0.8, "target": target, "blend": 0.05}]}
        out = hand_ik.apply(self.frames, "R15", params)
        fr = out[15]
        self.assertTrue(_all_finite(fr, "R15"))
        s = [0.82, 0.0, 3.44]
        v = [target[0] - s[0], target[1] - s[1], target[2] - s[2]]
        n = math.sqrt(sum(c * c for c in v))
        reach = hand_ik.PARAMS["r15_upper_arm"] + hand_ik.PARAMS["r15_lower_arm"] + hand_ik.PARAMS["r15_hand"]
        expected = [s[i] + v[i] / n * reach for i in range(3)]
        _assert_vec_close(self, hand_ik.hand_position(fr, "right", "R15", params), expected, msg="R15 clamp")

    def test_palm_down_tip_hits_target_and_orients_hand(self):
        params = {"blend": 0.05, "targets": [
            {"hand": "right", "t0": 0.1, "t1": 0.8, "target": [1.12, 0.4, 1.64], "palm_down": True},
            {"hand": "left", "t0": 0.1, "t1": 0.8, "target": [-1.12, 0.4, 1.64], "palm_down": True},
        ]}
        out = hand_ik.apply(self.frames, "R15", params)
        fr = out[15]
        _assert_vec_close(self, hand_ik.hand_position(fr, "right", "R15", params),
                          [1.12, 0.4, 1.64], msg="R15 palm down right")
        _assert_vec_close(self, hand_ik.hand_position(fr, "left", "R15", params),
                          [-1.12, 0.4, 1.64], msg="R15 palm down left")
        self.assertNotEqual(fr["r15_joints"]["RightHand"], [0.0, 0.0, 0.0])
        self.assertNotEqual(fr["r15_joints"]["LeftHand"], [0.0, 0.0, 0.0])
        self.assertTrue(_all_finite(fr, "R15"))

    def test_world_target_stays_planted_with_yaw_and_moving_root(self):
        yaw = math.pi / 2.0
        frames = _frames(n=31, fps=30.0, root=(0.0, 0.0, 0.0, yaw))
        for i, fr in enumerate(frames):
            fr["root"] = [0.02 * i, 0.01 * i, 0.0, yaw]
        # right shoulder at t=0.5 (frame 15): root (0.3, 0.15) + Rz(pi/2)*(0.82,0,0) + (0,0,3.44)
        target = [-0.3, 1.27, 2.64]  # shoulder + Rz(yaw)*(0.3, 0.6, -0.8)
        params = {"blend": 0.1, "targets": [{"hand": "right", "t0": 0.2, "t1": 0.8, "target": target}]}
        out = hand_ik.apply(frames, "R15", params)
        for i in range(11, 21):  # t in [0.367, 0.667], full hold
            _assert_vec_close(self, hand_ik.hand_position(out[i], "right", "R15", params),
                              target, msg="R15 world plant frame %d" % i)

    def test_before_after_and_blend_continuity(self):
        frames = _frames(n=61, fps=60.0)
        orig = copy.deepcopy(frames)
        params = {"blend": 0.1, "targets": [
            {"hand": "right", "t0": 0.2, "t1": 0.6, "target": [1.32, 0.6, 2.74]}]}
        out = hand_ik.apply(frames, "R15", params)
        for i, fr in enumerate(out):
            t = fr["t"]
            if t <= 0.2 or t >= 0.6:
                self.assertEqual(fr, orig[i], "frame %d (t=%.3f) should be unchanged" % (i, t))
            else:
                self.assertTrue(_all_finite(fr, "R15"))
        # no jump across the window
        names = ("RightUpperArm", "RightLowerArm", "RightHand")
        max_step = 0.0
        for a, b in zip(out, out[1:]):
            for nm in names:
                for k in range(3):
                    max_step = max(max_step, abs(a["r15_joints"][nm][k] - b["r15_joints"][nm][k]))
        self.assertLess(max_step, 0.6, "R15 blend jump %.3f rad/frame" % max_step)
        # small first step out of t0 (smooth ramp, not a snap)
        step0 = abs(out[13]["r15_joints"]["RightUpperArm"][0] - out[12]["r15_joints"]["RightUpperArm"][0])
        hold_delta = abs(out[30]["r15_joints"]["RightUpperArm"][0])
        self.assertLess(step0, 0.25 * hold_delta + 1e-6)

    def test_custom_tip_and_pole(self):
        target = [1.32, 0.6, 2.74]
        params = {"blend": 0.05, "targets": [{
            "hand": "right", "t0": 0.1, "t1": 0.8, "target": target,
            "pole": [1.6, -0.5, 1.5], "tip": [0.0, 0.05, -0.3],
        }]}
        out = hand_ik.apply(self.frames, "R15", params)
        _assert_vec_close(self, hand_ik.hand_position(out[15], "right", "R15", params), target,
                          tol=1e-5, msg="R15 custom tip")

    def _hand_fingers(self, fr, side="right"):
        r15 = fr["r15_joints"]
        pre = "Right" if side == "right" else "Left"
        u = hand_ik._euler_xyz(r15[pre + "UpperArm"])
        l = hand_ik._euler_xyz(r15[pre + "LowerArm"])
        h = hand_ik._euler_xyz(r15[pre + "Hand"])
        return hand_ik._mv(hand_ik._mm(hand_ik._mm(u, l), h), (0.0, 0.0, -1.0))

    def test_palm_down_pitch_points_fingers_below_flat(self):
        target = [1.12, 0.4, 1.2]
        params = {"blend": 0.05, "targets": [{
            "hand": "right", "t0": 0.1, "t1": 0.8, "target": target,
            "palm_down": True, "pitch": 30.0}]}
        out = hand_ik.apply(self.frames, "R15", params)
        fr = out[15]
        _assert_vec_close(self, hand_ik.hand_position(fr, "right", "R15", params), target,
                          tol=1e-5, msg="R15 pitched palm")
        fingers = self._hand_fingers(fr)
        self.assertAlmostEqual(fingers[2], -math.sin(math.radians(30.0)), delta=1e-5)
        self.assertAlmostEqual(fingers[0] ** 2 + fingers[1] ** 2,
                               math.cos(math.radians(30.0)) ** 2, delta=1e-5)
        r15 = fr["r15_joints"]
        u = hand_ik._euler_xyz(r15["RightUpperArm"])
        l = hand_ik._euler_xyz(r15["RightLowerArm"])
        a = hand_ik.PARAMS["r15_upper_arm"]
        b = hand_ik.PARAMS["r15_lower_arm"]
        hand = hand_ik.PARAMS["r15_hand"]
        s_l = [0.82, 0.0, 3.44]
        elbow = hand_ik._add(s_l, hand_ik._mv(u, (0.0, 0.0, -a)))
        wrist = hand_ik._add(elbow, hand_ik._mv(hand_ik._mm(u, l), (0.0, 0.0, -b)))
        self.assertAlmostEqual(wrist[2], target[2] + hand * math.sin(math.radians(30.0)), delta=1e-5)

        flat = hand_ik.apply(self.frames, "R15", {"blend": 0.05, "targets": [{
            "hand": "right", "t0": 0.1, "t1": 0.8, "target": target, "palm_down": True}]})
        self.assertAlmostEqual(self._hand_fingers(flat[15])[2], 0.0, delta=1e-5)

    def test_hip_sink_lowers_root_softly_and_restores(self):
        frames = _frames(n=61, fps=60.0)
        orig = copy.deepcopy(frames)
        sink = 0.12 / 0.28  # 12 cm in studs
        target = [0.82, 0.0, 0.6]  # reachable only after sinking (unsunk straight reach stops at z~0.97)
        params = {"blend": 0.05, "hip_sink": sink, "hip_sink_ramp": 0.27,
                  "targets": [{"hand": "right", "t0": 0.3, "t1": 0.5, "target": target}]}
        out = hand_ik.apply(frames, "R15", params)
        fr = out[24]  # t = 0.4, hold
        self.assertAlmostEqual(fr["root"][2], -sink, delta=1e-9)
        self.assertEqual(fr["root"][:2], orig[24]["root"][:2])
        self.assertEqual(fr["root"][3], orig[24]["root"][3])
        _assert_vec_close(self, hand_ik.hand_position(fr, "right", "R15", params), target,
                          tol=1e-5, msg="R15 sunk reach")
        self.assertTrue(_all_finite(fr, "R15"))
        # outside the ramp window frames stay untouched
        self.assertEqual(out[0], orig[0])
        self.assertEqual(out[-1], orig[-1])
        # mid-ramp is partial, and the whole curve is smooth (no per-frame jump)
        self.assertLess(out[10]["root"][2], 0.0)
        self.assertGreater(out[10]["root"][2], -sink)
        zs = [f["root"][2] for f in out]
        max_step = max(abs(a - b) for a, b in zip(zs, zs[1:]))
        self.assertLess(max_step, 0.05, "hip sink jump %.4f studs/frame" % max_step)
        # without sink the same target clamps short
        no_sink = hand_ik.apply(frames, "R15", {"blend": 0.05, "targets": [
            {"hand": "right", "t0": 0.3, "t1": 0.5, "target": target}]})
        pos = hand_ik.hand_position(no_sink[24], "right", "R15")
        self.assertGreater(pos[2], 0.9, "unsunk arm should clamp above the target")

    def test_hip_sink_nonpositive_or_bad_is_noop(self):
        for bad in (-0.5, float("nan"), float("inf")):
            params = {"targets": self.params["targets"], "hip_sink": bad}
            out = hand_ik.apply(self.frames, "R15", params)
            for i, fr in enumerate(out):
                self.assertEqual(fr["root"], self.frames[i]["root"])
        params = {"targets": self.params["targets"], "hip_sink": 0.2, "hip_sink_ramp": "bad"}
        out = hand_ik.apply(self.frames, "R15", params)
        for fr in out:
            self.assertTrue(all(math.isfinite(x) for x in fr["root"]))


class TestR6HandIK(unittest.TestCase):
    def setUp(self):
        self.frames = _frames(n=31, fps=30.0)
        self.target = [1.4, 0.8, 2.9]
        self.params = {"blend": 0.1, "targets": [
            {"hand": "right", "t0": 0.1, "t1": 0.8, "target": self.target}]}

    def test_reachable_target_aims_arm(self):
        out = hand_ik.apply(self.frames, "R6", self.params)
        fr = out[15]
        _assert_vec_close(self, hand_ik.hand_position(fr, "right", "R6", self.params),
                          self.target, msg="R6 reach")
        self.assertNotEqual(fr["joints"]["Right Arm"], [0.0, 0.0, 0.0])
        self.assertEqual(fr["joints"]["Left Arm"], [0.0, 0.0, 0.0])
        self.assertTrue(_all_finite(fr, "R6"))

    def test_unreachable_clamps_at_max_reach(self):
        params = {"targets": [{"hand": "right", "t0": 0.1, "t1": 0.8, "target": [10.0, 0.0, 3.5]}]}
        out = hand_ik.apply(self.frames, "R6", params)
        fr = out[15]
        self.assertTrue(_all_finite(fr, "R6"))
        _assert_vec_close(self, hand_ik.hand_position(fr, "right", "R6", params),
                          [1.0 + 1.9, 0.0, 3.5], msg="R6 clamp")

    def test_yawed_reach(self):
        yaw = 0.7
        frames = _frames(n=31, fps=30.0, root=(0.0, 0.0, 0.0, yaw))
        s = [math.cos(yaw), math.sin(yaw), 3.5]
        target = [s[0] + 0.2, s[1] + 0.5, s[2] - 0.6]
        params = {"blend": 0.05, "targets": [{"hand": "right", "t0": 0.1, "t1": 0.8, "target": target}]}
        out = hand_ik.apply(frames, "R6", params)
        _assert_vec_close(self, hand_ik.hand_position(out[15], "right", "R6", params), target, msg="R6 yaw")

    def test_before_after_and_blend_continuity(self):
        frames = _frames(n=61, fps=60.0)
        orig = copy.deepcopy(frames)
        params = {"blend": 0.1, "targets": [
            {"hand": "right", "t0": 0.2, "t1": 0.6, "target": self.target}]}
        out = hand_ik.apply(frames, "R6", params)
        for i, fr in enumerate(out):
            t = fr["t"]
            if t <= 0.2 or t >= 0.6:
                self.assertEqual(fr, orig[i], "R6 frame %d should be unchanged" % i)
            else:
                self.assertTrue(_all_finite(fr, "R6"))
        max_step = 0.0
        for a, b in zip(out, out[1:]):
            for k in range(3):
                max_step = max(max_step, abs(a["joints"]["Right Arm"][k] - b["joints"]["Right Arm"][k]))
        self.assertLess(max_step, 0.6, "R6 blend jump %.3f rad/frame" % max_step)
        step0 = abs(out[13]["joints"]["Right Arm"][0] - out[12]["joints"]["Right Arm"][0])
        hold_delta = abs(out[30]["joints"]["Right Arm"][0])
        self.assertLess(step0, 0.25 * hold_delta + 1e-6)

    def test_left_arm_target(self):
        target = [-1.3, 0.7, 2.8]
        params = {"blend": 0.05, "targets": [{"hand": "left", "t0": 0.1, "t1": 0.8, "target": target}]}
        out = hand_ik.apply(self.frames, "R6", params)
        fr = out[15]
        _assert_vec_close(self, hand_ik.hand_position(fr, "left", "R6", params), target, msg="R6 left")
        self.assertEqual(fr["joints"]["Right Arm"], [0.0, 0.0, 0.0])
        self.assertNotEqual(fr["joints"]["Left Arm"], [0.0, 0.0, 0.0])


class TestContract(unittest.TestCase):
    def setUp(self):
        self.frames = _frames(n=31, fps=30.0)
        self.params = {"targets": [
            {"hand": "right", "t0": 0.1, "t1": 0.8, "target": [1.32, 0.6, 2.74], "blend": 0.1}]}

    def test_no_targets_returns_unchanged_copy(self):
        for rig in ("R6", "R15"):
            for params in (None, {}, {"targets": []}):
                out = hand_ik.apply(self.frames, rig, params)
                self.assertEqual(out, self.frames)
                self.assertIsNot(out, self.frames)
                self.assertIsNot(out[0], self.frames[0])

    def test_input_unmutated_and_deterministic(self):
        orig = copy.deepcopy(self.frames)
        for rig in ("R6", "R15"):
            a = hand_ik.apply(self.frames, rig, self.params)
            b = hand_ik.apply(self.frames, rig, self.params)
            self.assertEqual(self.frames, orig)
            self.assertEqual(a, b)
            self.assertNotEqual(a, orig)

    def test_empty_short_and_missing_joints(self):
        self.assertEqual(hand_ik.apply([], "R15", self.params), [])
        self.assertEqual(hand_ik.apply(None, "R6", self.params), [])
        # single frame with no joints / r15_joints / t
        params = {"targets": [{"hand": "right", "t0": -1.0, "t1": 1.0, "target": [0.0, 0.0, 0.0]}]}
        for rig in ("R6", "R15"):
            out = hand_ik.apply([{"root": [0.0, 0.0, 0.0, 0.0]}], rig, params)
            self.assertEqual(len(out), 1)
            self.assertTrue(_all_finite(out[0], rig))
        out_r15 = hand_ik.apply([{"t": 0.5, "root": [0.0, 0.0, 0.0, 0.0]}], "R15", self.params)
        self.assertIn("r15_joints", out_r15[0])
        self.assertTrue(_all_finite(out_r15[0], "R15"))

    def test_unsupported_rig_and_malformed_targets_unchanged(self):
        out = hand_ik.apply(self.frames, "R99", self.params)
        self.assertEqual(out, self.frames)
        self.assertIsNot(out, self.frames)
        bad = {"blend": 0.1, "targets": [
            None,
            {"hand": "middle", "t0": 0.0, "t1": 0.5, "target": [1.0, 1.0, 1.0]},
            {"hand": "right", "t0": 0.0, "t1": 0.5, "target": [float("nan"), 0.0, 0.0]},
            {"hand": "right", "t0": 0.5, "t1": 0.2, "target": [1.0, 1.0, 1.0]},
            {"hand": "right", "t0": 0.0, "t1": 0.5},
        ]}
        for rig in ("R6", "R15"):
            self.assertEqual(hand_ik.apply(self.frames, rig, bad), self.frames)

    def test_rig_only_writes_its_own_joint_map(self):
        params = {"blend": 0.05, "targets": [
            {"hand": "right", "t0": 0.1, "t1": 0.8, "target": [1.32, 0.6, 2.74]}]}
        r6 = hand_ik.apply(self.frames, "R6", params)
        for i, fr in enumerate(r6):
            self.assertEqual(fr["r15_joints"], self.frames[i]["r15_joints"])
        r15 = hand_ik.apply(self.frames, "R15", params)
        for i, fr in enumerate(r15):
            self.assertEqual(fr["joints"], self.frames[i]["joints"])

    def test_hand_position_safe_on_missing_or_bad_input(self):
        _assert_vec_close(self, hand_ik.hand_position({}, "left", "R6"), [-1.0, 0.0, 3.5 - 1.9],
                          msg="R6 empty-frame rest reach")
        self.assertEqual(hand_ik.hand_position(None, "right", "R15"), [0.0, 0.0, 0.0])
        self.assertEqual(hand_ik.hand_position(self.frames[0], "up", "R15"), [0.0, 0.0, 0.0])
        pos = hand_ik.hand_position(self.frames[0], "right", "R6")
        self.assertTrue(all(math.isfinite(x) for x in pos))
        _assert_vec_close(self, pos, [1.0, 0.0, 3.5 - 1.9], msg="R6 hanging rest reach")
        pos15 = hand_ik.hand_position(self.frames[0], "left", "R15")
        _assert_vec_close(self, pos15, [-0.82, 0.0, 3.44 - 2.47], msg="R15 hanging rest reach")


if __name__ == "__main__":
    unittest.main()

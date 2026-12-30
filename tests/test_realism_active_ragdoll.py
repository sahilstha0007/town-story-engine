"""Unit tests for the active-ragdoll realism solver (R6 + R15). Run from repo root:
    python3 -m unittest tests.test_realism_active_ragdoll
"""
import copy
import math
import unittest

from bounce.core.realism import active_ragdoll as ar

R6_JOINTS = ["Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg"]
R15_JOINTS = [
    "LowerTorso", "UpperTorso", "Head",
    "LeftUpperArm", "LeftLowerArm", "LeftHand",
    "RightUpperArm", "RightLowerArm", "RightHand",
    "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
    "RightUpperLeg", "RightLowerLeg", "RightFoot",
]


def make_frames(n=48, t0=0.0, z=0.0, yaw=0.0, r15=False, base=None):
    frames = []
    for i in range(n):
        j = dict(base) if base else {}
        fr = {
            "t": round(t0 + i / 30.0, 5),
            "root": [0.0, 0.0, z, yaw],
            "joints": {k: list(j.get(k, [0.0, 0.0, 0.0])) for k in R6_JOINTS},
        }
        if r15:
            fr["r15_joints"] = {k: [0.0, 0.0, 0.0] for k in R15_JOINTS}
        frames.append(fr)
    return frames


def all_finite(frames):
    for fr in frames:
        vals = list(fr["root"])
        for v in fr.get("joints", {}).values():
            vals.extend(v)
        for v in fr.get("r15_joints", {}).values():
            vals.extend(v)
        if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in vals):
            return False
    return True


def frame_at(frames, t):
    return min(frames, key=lambda f: abs(f["t"] - t))


class ContractTests(unittest.TestCase):
    def test_module_constants(self):
        self.assertEqual(ar.NAME, "active-ragdoll")
        self.assertTrue(ar.TITLE)
        self.assertEqual(tuple(ar.RIGS), ("R6", "R15"))
        self.assertIn("impacts", ar.PARAMS)
        self.assertEqual(ar.PARAMS["impacts"], [])
        self.assertEqual(ar.PARAMS["ground_z"], 0.0)


class R6ImpulseTests(unittest.TestCase):
    def test_forward_impulse_displaces_then_recovers(self):
        frames = make_frames()
        snapshot = copy.deepcopy(frames)
        imp = {"t": 0.2, "impulse": [0, 10, 0], "duration": 0.8}
        out = ar.apply(frames, "R6", {"impacts": [imp]})
        self.assertEqual(frames, snapshot)
        self.assertTrue(all_finite(out))

        # early frame: root moves along +y (impulse direction) and torso pitches forward (euler x < 0)
        early = frame_at(out, 0.2667)
        self.assertGreater(early["root"][1], 0.1)
        self.assertLess(early["joints"]["Torso"][0], -0.03)
        self.assertAlmostEqual(early["root"][0], 0.0, places=9)
        # R6 gets only the 6 semantic joints, never r15_joints
        self.assertNotIn("r15_joints", early)

        # peak then decay: displacement later in the window is smaller than the peak
        mid = frame_at(out, 0.6)
        peak_y = max(abs(f["root"][1]) for f in out)
        self.assertGreater(peak_y, 0.3)
        self.assertLess(abs(mid["root"][1]), peak_y * 0.7)

        # last active frame is nearly back at the animated pose; the frame at t+duration is exactly original
        last_active = frame_at(out, 0.9667)
        self.assertLess(abs(last_active["root"][1]), 0.05)
        self.assertLess(abs(last_active["joints"]["Torso"][0]), 0.02)
        end = frame_at(out, 1.0)
        self.assertEqual(end["root"], frames[30]["root"])
        self.assertEqual(end["joints"], frames[30]["joints"])
        self.assertTrue(all(out[i] == frames[i] for i in range(len(frames))
                            if frames[i]["t"] < 0.2 or frames[i]["t"] >= 1.0))

        # every frame differs only by finite, bounded deviations
        for f, o in zip(out, frames):
            self.assertLessEqual(abs(f["root"][1] - o["root"][1]), ar.PARAMS["max_root_offset"] + 1e-9)
            for k in R6_JOINTS:
                for a, b in zip(f["joints"][k], o["joints"][k]):
                    self.assertLessEqual(abs(a - b), ar.PARAMS["max_joint_dev"] + 1e-9)

    def test_impulse_sideways_and_backward(self):
        frames = make_frames()
        right = ar.apply(frames, "R6", {"impacts": [{"t": 0.2, "impulse": [10, 0, 0], "duration": 0.8}]})
        e = frame_at(right, 0.2667)
        self.assertGreater(e["root"][0], 0.1)
        self.assertLess(e["root"][1], 1e-9)
        self.assertGreater(e["joints"]["Torso"][1], 0.0)  # roll toward own right (+)
        back = ar.apply(frames, "R6", {"impacts": [{"t": 0.2, "impulse": [0, -10, 0], "duration": 0.8}]})
        e = frame_at(back, 0.2667)
        self.assertLess(e["root"][1], -0.1)
        self.assertGreater(e["joints"]["Torso"][0], 0.0)  # pitched backward

    def test_impulse_coupling_uses_facing(self):
        # yaw +pi/2 faces -x: a world +y push is to the character's right -> roll, not pitch
        frames = make_frames(yaw=math.pi / 2.0)
        out = ar.apply(frames, "R6", {"impacts": [{"t": 0.2, "impulse": [0, 10, 0], "duration": 0.8}]})
        e = frame_at(out, 0.2667)
        self.assertGreater(e["root"][1], 0.1)
        self.assertGreater(e["joints"]["Torso"][1], 0.01)
        self.assertLess(abs(e["joints"]["Torso"][0]), 0.005)
        self.assertAlmostEqual(e["root"][3], math.pi / 2.0, places=9)

    def test_mass_and_strength_scale_response(self):
        frames = make_frames()
        base = ar.apply(frames, "R6", {"impacts": [{"t": 0.2, "impulse": [0, 10, 0], "duration": 0.8}]})
        heavier = ar.apply(frames, "R6", {"impacts": [{"t": 0.2, "impulse": [0, 10, 0], "duration": 0.8, "mass": 2.0}]})
        stronger = ar.apply(frames, "R6", {"impacts": [{"t": 0.2, "impulse": [0, 10, 0], "duration": 0.8, "strength": 2.0}]})
        pk = lambda o: max(f["root"][1] for f in o)
        self.assertLess(pk(heavier), pk(base))
        self.assertGreater(pk(stronger), pk(base))


class R15ImpulseTests(unittest.TestCase):
    def test_impulse_displaces_all_bones_and_recovers(self):
        frames = make_frames(r15=True)
        snapshot = copy.deepcopy(frames)
        out = ar.apply(frames, "R15", {"impacts": [{"t": 0.2, "impulse": [0, 12, 0], "duration": 0.8}]})
        self.assertEqual(frames, snapshot)
        self.assertTrue(all_finite(out))

        early = frame_at(out, 0.2667)
        self.assertGreater(early["root"][1], 0.1)
        self.assertLess(early["joints"]["Torso"][0], -0.03)
        self.assertLess(early["joints"]["Head"][0], -0.01)
        self.assertLess(early["joints"]["Left Arm"][0], -0.01)   # arms trail the forward pitch
        self.assertGreater(early["joints"]["Left Arm"][1], 0.0)  # arms flare outward
        self.assertLess(early["joints"]["Right Arm"][1], 0.0)
        self.assertLess(early["joints"]["Left Leg"][0], -0.01)   # legs trail

        # every R15 bone is driven somewhere inside the window
        moved = {k: False for k in R15_JOINTS}
        for f, o in zip(out, frames):
            for k in R15_JOINTS:
                if any(abs(a - b) > 1e-4 for a, b in zip(f["r15_joints"][k], o["r15_joints"][k])):
                    moved[k] = True
        self.assertTrue(all(moved.values()), [k for k, v in moved.items() if not v])

        # signs at mid-reaction: knees bend negative x, elbows positive x, feet counter-rotate negative, hands follow
        mid = frame_at(out, 0.3333)
        r15 = mid["r15_joints"]
        self.assertLess(r15["LeftLowerLeg"][0], -0.01)
        self.assertLess(r15["RightLowerLeg"][0], -0.01)
        self.assertGreater(r15["LeftLowerArm"][0], 0.0)
        self.assertGreater(r15["RightLowerArm"][0], 0.0)
        self.assertLess(r15["LeftFoot"][0], -0.001)
        self.assertLess(r15["LeftHand"][0], 0.0)

        # torso 40/60 split matches semantic torso
        self.assertAlmostEqual(r15["LowerTorso"][0], 0.4 * mid["joints"]["Torso"][0], places=9)
        self.assertAlmostEqual(r15["UpperTorso"][0], 0.6 * mid["joints"]["Torso"][0], places=9)
        self.assertEqual(sorted(r15.keys()), sorted(R15_JOINTS))
        self.assertEqual(sorted(mid["joints"].keys()), sorted(R6_JOINTS))

        # exact original at t + duration and outside the window
        self.assertEqual(frame_at(out, 1.0)["r15_joints"], frames[30]["r15_joints"])
        self.assertTrue(all(out[i] == frames[i] for i in range(len(frames))
                            if frames[i]["t"] < 0.2 or frames[i]["t"] > 1.0))
        last_active = frame_at(out, 0.9667)
        self.assertLess(abs(last_active["root"][1]), 0.05)
        self.assertLess(abs(last_active["r15_joints"]["UpperTorso"][0]), 0.02)


class TorqueTests(unittest.TestCase):
    def test_yaw_torque_rotates_root_and_decays(self):
        for rig, r15 in (("R6", False), ("R15", True)):
            frames = make_frames(r15=r15)
            out = ar.apply(frames, rig, {"impacts": [{"t": 0.2, "torque": [0, 0, 2.0], "duration": 0.8}]})
            self.assertTrue(all_finite(out))
            e = frame_at(out, 0.2667)
            self.assertGreater(e["root"][3], 0.03)  # +yaw = turn left
            self.assertAlmostEqual(e["root"][0], 0.0, places=9)
            self.assertAlmostEqual(e["root"][1], 0.0, places=9)
            peak_yaw = max(f["root"][3] for f in out)
            late = frame_at(out, 0.6667)
            self.assertGreater(late["root"][3], -1e-6)
            self.assertLess(late["root"][3], peak_yaw * 0.3)
            self.assertEqual(frame_at(out, 1.0)["root"], frames[30]["root"])
            # chest twists opposite to the yaw whip (lag)
            self.assertLess(e["joints"]["Torso"][2], 0.0)
            if r15:
                self.assertAlmostEqual(e["r15_joints"]["LowerTorso"][2],
                                       0.4 * e["joints"]["Torso"][2], places=9)
                self.assertAlmostEqual(e["r15_joints"]["UpperTorso"][2],
                                       0.6 * e["joints"]["Torso"][2], places=9)

    def test_pitch_roll_torque_signs_and_decay(self):
        for rig, r15 in (("R6", False), ("R15", True)):
            frames = make_frames(r15=r15)
            out = ar.apply(frames, rig, {"impacts": [{"t": 0.2, "torque": [1.5, 1.0, 0.0], "duration": 0.8}]})
            e = frame_at(out, 0.2333)
            self.assertLess(e["joints"]["Torso"][0], -0.01)  # +pitch -> forward -> euler x negative
            self.assertGreater(e["joints"]["Torso"][1], 0.01)  # +roll -> own right -> euler y positive
            self.assertLess(e["joints"]["Head"][0], 0.0)     # head follows with lag
            if r15:
                self.assertLess(e["r15_joints"]["LowerTorso"][0], -0.005)
                self.assertLess(e["r15_joints"]["UpperTorso"][0], -0.005)
            late = frame_at(out, 0.6)
            self.assertLess(abs(late["joints"]["Torso"][0]), abs(e["joints"]["Torso"][0]) * 0.5)
            self.assertEqual(frame_at(out, 1.0)["joints"], frames[30]["joints"])

    def test_damping_multiplier_speeds_decay(self):
        frames = make_frames()
        normal = ar.apply(frames, "R6", {"impacts": [{"t": 0.2, "torque": [0, 0, 2.0], "duration": 0.8}]})
        heavy = ar.apply(frames, "R6", {"impacts": [{"t": 0.2, "torque": [0, 0, 2.0], "duration": 0.8, "damping": 3.0}]})
        light = ar.apply(frames, "R6", {"impacts": [{"t": 0.2, "torque": [0, 0, 2.0], "duration": 0.8, "damping": 0.5}]})
        # heavier damping slows the initial yaw while overdamped; lighter damping leaves more residual later
        self.assertLess(abs(frame_at(heavy, 0.2333)["root"][3]), abs(frame_at(normal, 0.2333)["root"][3]))
        self.assertLess(abs(frame_at(heavy, 0.3)["root"][3]), abs(frame_at(normal, 0.3)["root"][3]))
        self.assertGreater(abs(frame_at(light, 0.6667)["root"][3]), abs(frame_at(normal, 0.6667)["root"][3]))


class GravityAndGroundTests(unittest.TestCase):
    def test_downward_impulse_never_sinks_below_ground(self):
        for rig, r15 in (("R6", False), ("R15", True)):
            frames = make_frames(r15=r15)
            out = ar.apply(frames, rig, {"impacts": [{"t": 0.2, "impulse": [0, 0, -25], "duration": 0.8}]})
            self.assertTrue(all_finite(out))
            self.assertTrue(all(f["root"][2] >= 0.0 for f in out))
            self.assertTrue(all(f["root"][2] == 0.0 for f in out))

    def test_upward_impulse_rises_and_lands(self):
        frames = make_frames()
        out = ar.apply(frames, "R6", {"impacts": [{"t": 0.2, "impulse": [0, 0, 10], "duration": 0.8}]})
        zs = [f["root"][2] for f in out]
        self.assertGreater(max(zs), 0.1)
        self.assertTrue(all(z >= 0.0 for z in zs))
        i_peak = zs.index(max(zs))
        self.assertTrue(all(zs[i] == 0.0 for i in range(i_peak + 2, len(zs))))  # grounded again
        self.assertEqual(out[30]["root"][2], 0.0)
        self.assertTrue(all(out[i] == frames[i] for i in range(len(frames))
                            if frames[i]["t"] >= 0.2 + 0.8))

    def test_midair_fall_and_custom_ground_z(self):
        frames = make_frames(z=3.0)
        snap = copy.deepcopy(frames)
        # start mid-air, strong downward impulse: falls, never below ground_z, returns to animation at the end
        out = ar.apply(frames, "R6", {"impacts": [{"t": 0.2, "impulse": [0, 0, -6], "duration": 0.8}]})
        zs = [f["root"][2] for f in out]
        self.assertLess(min(zs), 3.0)
        self.assertTrue(all(z >= 0.0 for z in zs))
        self.assertEqual(frames, snap)
        self.assertEqual(frame_at(out, 1.0)["root"], frames[30]["root"])

        frames2 = make_frames(z=1.0)
        out2 = ar.apply(frames2, "R6", {"ground_z": 0.5,
                                         "impacts": [{"t": 0.2, "impulse": [0, 0, -30], "duration": 0.8}]})
        self.assertTrue(all(f["root"][2] >= 0.5 - 1e-12 for f in out2))
        self.assertAlmostEqual(min(f["root"][2] for f in out2), 0.5, places=9)
        self.assertEqual(frame_at(out2, 1.0)["root"], frames2[30]["root"])


class EdgeCaseTests(unittest.TestCase):
    def test_no_impacts_and_zero_impulse_unchanged_copies(self):
        for rig, r15 in (("R6", False), ("R15", True)):
            frames = make_frames(r15=r15)
            for params in (None, {}, {"impacts": []}, {"impacts": [{"t": 0.2, "impulse": [0, 0, 0], "duration": 0.8}]},
                           {"impacts": [{"t": 0.2, "impulse": [0, 0, 0], "torque": [0, 0, 0], "duration": 0.8}]},
                           {"impacts": [{"t": 0.2, "impulse": [5, 5, 0], "duration": 0.8, "strength": 0.0}]}):
                out = ar.apply(frames, rig, params)
                self.assertEqual(out, frames)
                self.assertIsNot(out, frames)
                self.assertIsNot(out[0], frames[0])
                self.assertIsNot(out[0]["root"], frames[0]["root"])

    def test_short_and_empty_input(self):
        for rig in ("R6", "R15"):
            self.assertEqual(ar.apply([], rig, {"impacts": [{"t": 0.0, "impulse": [1, 2, 3]}]}), [])
            self.assertEqual(ar.apply(None, rig, {"impacts": [{"t": 0.0, "impulse": [1, 2, 3]}]}), [])
            one = make_frames(n=1, r15=(rig == "R15"))
            one[0]["t"] = 0.0
            # single frame: either unchanged (zero-time sample) or displaced, but always finite and uncorrupted
            out = ar.apply(one, rig, {"impacts": [{"t": 0.0, "impulse": [1, 2, 3]}]})
            self.assertEqual(len(out), 1)
            self.assertTrue(all_finite(out))

    def test_impact_at_last_frame_is_safe(self):
        for rig, r15 in (("R6", False), ("R15", True)):
            frames = make_frames(r15=r15)
            snap = copy.deepcopy(frames)
            out = ar.apply(frames, rig, {"impacts": [{"t": frames[-1]["t"], "impulse": [8, 0, 0], "duration": 0.8}]})
            self.assertEqual(out, frames)
            self.assertEqual(frames, snap)
            # just before the last frame: only the last frame is touched, earlier frames exact copies
            out = ar.apply(frames, rig, {"impacts": [{"t": frames[-1]["t"] - 0.001, "impulse": [8, 0, 0], "duration": 0.8}]})
            self.assertTrue(all_finite(out))
            self.assertEqual(out[:-1], frames[:-1])
            self.assertNotEqual(out[-1]["root"], frames[-1]["root"])
            # impact entirely after the clip end: no change
            out = ar.apply(frames, rig, {"impacts": [{"t": 10.0, "impulse": [8, 0, 0], "duration": 0.8}]})
            self.assertEqual(out, frames)

    def test_multiple_impacts_superpose_and_end_cleanly(self):
        frames = make_frames(n=60)
        snap = copy.deepcopy(frames)
        params = {"impacts": [
            {"t": 0.2, "impulse": [0, 10, 0], "torque": [0.5, 0, 0.4], "duration": 0.8},
            {"t": 0.4, "impulse": [6, 0, 0], "duration": 0.5, "strength": 0.8},
            {"t": 0.5, "impulse": [0, 0, 8], "duration": 0.6},
        ]}
        out = ar.apply(frames, "R6", params)
        self.assertTrue(all_finite(out))
        self.assertEqual(frames, snap)
        self.assertEqual(params["impacts"][0]["t"], 0.2)  # params untouched
        # x response comes only from the second impact
        self.assertGreater(frame_at(out, 0.4667)["root"][0], 0.05)
        # after the last impact ends (0.5 + 0.6 = 1.1 s) every frame is the original
        self.assertTrue(all(out[i] == frames[i] for i in range(len(frames)) if frames[i]["t"] >= 1.1))
        # overlapping impacts are bounded by the clamps
        for f in out:
            self.assertLessEqual(abs(f["root"][0]), ar.PARAMS["max_root_offset"] + 1e-9)
            self.assertLessEqual(abs(f["root"][1]), ar.PARAMS["max_root_offset"] + 1e-9)

        # R15 with overlapping opposite impacts also stays finite and recovers
        frames15 = make_frames(n=60, r15=True)
        out15 = ar.apply(frames15, "R15", {"impacts": [
            {"t": 0.2, "impulse": [0, 10, 0], "duration": 0.8},
            {"t": 0.3, "impulse": [0, -10, 0], "duration": 0.4},
        ]})
        self.assertTrue(all_finite(out15))
        self.assertTrue(all(out15[i] == frames15[i] for i in range(60) if frames15[i]["t"] >= 1.0))

    def test_missing_joints_and_minimal_frames(self):
        frames = [
            {"t": 0.0, "root": [1.0, 2.0, 0.0, 0.0]},
            {"t": 0.1, "root": [1.0, 2.0, 0.0, 0.0], "joints": {"Torso": [0.1, 0.0, 0.0]}},
            {"t": 0.2, "root": [1.0, 2.0, 0.0, 0.0], "joints": {}},
            {"t": 0.3},
        ]
        for rig in ("R6", "R15"):
            out = ar.apply(frames, rig, {"impacts": [{"t": 0.0, "impulse": [0, 6, 0], "duration": 0.4}]})
            self.assertEqual(len(out), 4)
            self.assertTrue(all_finite(out))
            # the impact-time frame (s = 0, zero displacement) and missing-root frame stay untouched
            self.assertEqual(out[0], frames[0])
            self.assertNotEqual(out[1]["joints"]["Torso"][0], 0.1)
            self.assertEqual(len(out[1]["joints"]), 6)
            if rig == "R15":
                self.assertEqual(len(out[1]["r15_joints"]), 15)
            else:
                self.assertNotIn("r15_joints", out[1])
            # existing base values are preserved additively: same deviation on a zero-based copy
            zero_base = copy.deepcopy(frames)
            zero_base[1]["joints"]["Torso"] = [0.0, 0.0, 0.0]
            out0 = ar.apply(zero_base, rig, {"impacts": [{"t": 0.0, "impulse": [0, 6, 0], "duration": 0.4}]})
            self.assertAlmostEqual(out[1]["joints"]["Torso"][0] - 0.1,
                                   out0[1]["joints"]["Torso"][0], places=12)
            self.assertAlmostEqual(out[1]["joints"]["Torso"][1],
                                   out0[1]["joints"]["Torso"][1], places=12)

    def test_unsupported_rig_and_bad_impacts(self):
        frames = make_frames()
        snap = copy.deepcopy(frames)
        out = ar.apply(frames, "R14", {"impacts": [{"t": 0.2, "impulse": [5, 0, 0]}]})
        self.assertEqual(out, frames)
        self.assertIsNot(out, frames)
        bad = [None, "x", 3, {}, {"t": "nan", "impulse": [1, 0, 0]}, {"t": 0.2},
               {"t": 0.2, "impulse": [1, 0, 0], "duration": 0.0},
               {"t": 0.2, "impulse": [1, 0, 0], "duration": -1},
               {"t": 0.2, "impulse": [float("nan"), 0, 0]},
               {"t": 0.2, "impulse": [1, 0, 0], "mass": 0.0, "duration": 0.2}]
        out = ar.apply(frames, "R6", {"impacts": bad})
        self.assertEqual(len(out), len(frames))
        self.assertTrue(all_finite(out))
        self.assertEqual(frames, snap)
        # only the valid last impact (mass 0 -> default) had any effect
        self.assertNotEqual(out[8]["root"], frames[8]["root"])
        out = ar.apply(frames, "R6", {"impacts": "not-a-list"})
        self.assertEqual(out, frames)

    def test_extreme_and_deterministic(self):
        frames = make_frames(n=40)
        params = {"impacts": [{"t": 0.1, "impulse": [500, -800, 300], "torque": [50, -40, 30], "duration": 0.6}]}
        a = ar.apply(frames, "R6", params)
        b = ar.apply(frames, "R6", params)
        self.assertEqual(a, b)
        self.assertTrue(all_finite(a))
        for f, o in zip(a, frames):
            self.assertLessEqual(abs(f["root"][0] - o["root"][0]), ar.PARAMS["max_root_offset"] + 1e-9)
            self.assertLessEqual(abs(f["root"][1] - o["root"][1]), ar.PARAMS["max_root_offset"] + 1e-9)
            self.assertGreaterEqual(f["root"][2], 0.0)
            for k in R6_JOINTS:
                for x, y in zip(f["joints"][k], o["joints"][k]):
                    self.assertLessEqual(abs(x - y), ar.PARAMS["max_joint_dev"] + 1e-9)

        frames15 = make_frames(n=40, r15=True)
        params15 = {"impacts": [{"t": 0.1, "impulse": [500, -800, -300], "torque": [50, -40, 30], "duration": 0.6}]}
        a15 = ar.apply(frames15, "R15", params15)
        b15 = ar.apply(frames15, "R15", params15)
        self.assertEqual(a15, b15)
        self.assertTrue(all_finite(a15))
        self.assertTrue(all(f["root"][2] >= 0.0 for f in a15))
        for k in R15_JOINTS:
            for f, o in zip(a15, frames15):
                for x, y in zip(f["r15_joints"][k], o["r15_joints"][k]):
                    self.assertLessEqual(abs(x - y), ar.PARAMS["max_joint_dev"] + 1e-9)

    def test_varying_frame_rate_and_time_offset(self):
        # 24 fps clip starting at t=2.0 s: impact time is absolute
        frames = make_frames(n=40, t0=2.0)
        out = ar.apply(frames, "R6", {"impacts": [{"t": 2.2, "impulse": [0, 8, 0], "duration": 0.5}]})
        self.assertTrue(all_finite(out))
        self.assertGreater(frame_at(out, 2.25)["root"][1], 0.05)
        self.assertTrue(all(out[i] == frames[i] for i in range(40)
                            if frames[i]["t"] < 2.2 or frames[i]["t"] >= 2.7))


RAGDOLL_IMPACT = {"t": 0.5, "mode": "ragdoll", "attacker_yaw": 0.0}


def rebuild_weights(fr, rig, ground=0.0):
    """Rebuild the 23 world weights from a mapped output pose frame.

    Output root z is pelvis height above ground; build_weights expects a base
    offset, so shift by -hip_height.
    """
    return ar.build_weights(fr, rig, ground - ar.RAGDOLL_HIP)


class RagdollWeightsTests(unittest.TestCase):
    def test_23_weights_links_and_rest(self):
        expected = (
            "hips", "spine", "chest", "neck", "head",
            "left_hip", "right_hip", "left_shoulder", "right_shoulder",
            "left_upper_arm", "right_upper_arm", "left_forearm", "right_forearm",
            "left_hand", "right_hand", "left_thigh", "right_thigh",
            "left_shin", "right_shin", "left_foot", "right_foot",
            "left_toe", "right_toe",
        )
        self.assertEqual(ar.WEIGHTS, expected)
        self.assertEqual(len(ar.WEIGHTS), 23)
        self.assertEqual(len(set(ar.WEIGHTS)), 23)
        self.assertEqual(sorted(ar.WI), sorted(expected))
        self.assertEqual(len(ar.WEIGHT_IMPACT_SCALE), 23)
        base_scale = {
            "hips": 1.55, "hip": 1.55, "spine": 1.75, "chest": 1.05, "neck": 0.6, "head": 0.5,
            "shoulder": 0.8, "upper_arm": 0.8, "forearm": 0.4, "hand": 0.0,
            "thigh": 0.95, "shin": 0.4, "foot": 0.0, "toe": 0.0,
        }
        for name, mult in zip(ar.WEIGHTS, ar.WEIGHT_IMPACT_SCALE):
            base = name.split("_", 1)[1] if "_" in name else name
            self.assertAlmostEqual(mult, base_scale[base], places=9, msg=name)

        self.assertEqual(len(ar.WEIGHT_LINKS), 24)
        seen = set()
        for a, b in ar.WEIGHT_LINKS:
            self.assertIn(a, ar.WI)
            self.assertIn(b, ar.WI)
            self.assertNotEqual(a, b)
            pair = tuple(sorted((a, b)))
            self.assertNotIn(pair, seen)
            seen.add(pair)
        self.assertTrue(all(name in {n for l in ar.WEIGHT_LINKS for n in l} for name in ar.WEIGHTS))

        self.assertEqual(len(ar.WEIGHT_REST), 23)
        for p in ar.WEIGHT_REST:
            self.assertTrue(all(math.isfinite(x) for x in p))
        self.assertAlmostEqual(ar.WEIGHT_REST[ar.WI["hips"]][2], ar.RAGDOLL_HIP, places=9)
        self.assertGreater(max(p[2] for p in ar.WEIGHT_REST), 3.9)
        self.assertGreaterEqual(min(p[2] for p in ar.WEIGHT_REST), 0.0)
        arms = {"left_shoulder", "right_shoulder", "left_upper_arm", "right_upper_arm",
                "left_forearm", "right_forearm", "left_hand", "right_hand"}
        self.assertEqual({ar.WEIGHTS[i] for i in ar.ARM_WEIGHT_IDS}, arms)

    def test_build_weights_places_rest_in_world(self):
        for rig, r15 in (("R6", False), ("R15", True)):
            fr = make_frames(n=1, r15=r15)[0]
            w = ar.build_weights(fr, rig, 0.0)
            self.assertEqual(len(w), 23)
            for p, q in zip(w, ar.WEIGHT_REST):
                for k in range(3):
                    self.assertAlmostEqual(p[k], q[k], places=6)
            # yaw rotates the right axis (+x) onto +y at yaw pi/2
            fr["root"] = [10.0, 20.0, 0.0, math.pi / 2.0]
            w = ar.build_weights(fr, rig, 0.0)
            hips = w[ar.WI["hips"]]
            lsh = w[ar.WI["left_shoulder"]]
            self.assertAlmostEqual(hips[0], 10.0, places=6)
            self.assertAlmostEqual(hips[1], 20.0, places=6)
            self.assertAlmostEqual(lsh[0], hips[0], places=6)
            self.assertLess(lsh[1], hips[1] - 0.3)  # left (-x local) rotates to -y


class RagdollImpactVelocityTests(unittest.TestCase):
    def test_initial_velocities_profile_and_22deg_turn(self):
        v = ar.initial_velocities()
        self.assertEqual(len(v), 23)
        up = 3.4 / 0.28
        ang = math.radians(22.0)
        hx, hy = math.sin(ang), math.cos(ang)
        for name, vel, mult in zip(ar.WEIGHTS, v, ar.WEIGHT_IMPACT_SCALE):
            x, y, z = vel
            self.assertAlmostEqual(z, up, places=9, msg=name)
            mag = 8.4 * mult / 0.28
            self.assertAlmostEqual(math.hypot(x, y), mag, places=9, msg=name)
            if mag > 0.0:
                self.assertAlmostEqual(x / mag, hx, places=9, msg=name)
                self.assertAlmostEqual(y / mag, hy, places=9, msg=name)
            else:
                self.assertEqual((x, y), (0.0, 0.0), name)

        # attacker yaw +pi/2 faces -x, right is +y -> rotated direction (-cos22, +sin22)
        vh = ar.initial_velocities(attacker_yaw=math.pi / 2.0)
        cx, cy = vh[0][0], vh[0][1]
        mag = math.hypot(cx, cy)
        self.assertAlmostEqual(cx / mag, -math.cos(ang), places=9)
        self.assertAlmostEqual(cy / mag, math.sin(ang), places=9)
        self.assertAlmostEqual(vh[0][2], up, places=9)

        # strength / mass scale the whole blow
        v0 = ar.initial_velocities(0.3)
        v2 = ar.initial_velocities(0.3, strength=2.0, mass=0.5)
        for a, b in zip(v0, v2):
            for k in range(3):
                self.assertAlmostEqual(b[k], a[k] * 4.0, places=9)


class RagdollGateTests(unittest.TestCase):
    def test_gate_off_returns_untouched_copy(self):
        for rig, r15 in (("R6", False), ("R15", True)):
            frames = make_frames(n=60, r15=r15)
            snap = copy.deepcopy(frames)
            for imp in (
                {"t": 0.2, "mode": "ragdoll", "gate": False, "attacker_yaw": 0.0},
                {"t": 0.2, "ragdoll": True, "gate": False, "staff": False},
            ):
                out = ar.apply(frames, rig, {"impacts": [imp]})
                self.assertEqual(out, frames)
                self.assertIsNot(out, frames)
                self.assertIsNot(out[0], frames[0])
                self.assertIsNot(out[0]["root"], frames[0]["root"])
                self.assertTrue(all("staff_released" not in f for f in out))
                self.assertEqual(frames, snap)
                out2 = ar.apply_ragdoll(frames, rig, {"impacts": [imp]})
                self.assertEqual(out2, frames)
                self.assertIsNot(out2[0]["root"], frames[0]["root"])
            # default gate is on
            out3 = ar.apply(frames, rig, {"impacts": [{"t": 0.2, "mode": "ragdoll", "attacker_yaw": 0.0}]})
            self.assertNotEqual(out3, frames)
            self.assertTrue(any("staff_released" in f for f in out3))

    def test_ragdoll_true_alias_matches_mode_ragdoll(self):
        frames = make_frames(n=45, r15=False)
        snap = copy.deepcopy(frames)
        imp_mode = {"t": 0.1, "mode": "ragdoll", "attacker_yaw": 0.0}
        imp_flag = {"t": 0.1, "ragdoll": True, "attacker_yaw": 0.0}
        a = ar.apply(frames, "R6", {"impacts": [imp_mode]})
        b = ar.apply(frames, "R6", {"impacts": [imp_flag]})
        self.assertEqual(a, b)
        self.assertTrue(all_finite(a))
        self.assertEqual(frames, snap)
        self.assertEqual(imp_mode, {"t": 0.1, "mode": "ragdoll", "attacker_yaw": 0.0})


class RagdollMuscleTests(unittest.TestCase):
    def test_cancel_internal_forces_removes_net_force_and_torque(self):
        rest = make_frames(n=1, r15=True)[0]
        pos = ar.build_weights(rest, "R15", 0.0)
        forces = [[math.sin(0.7 * i), math.cos(1.1 * i + 0.3), 0.5 * math.sin(0.3 * i) - 0.2]
                  for i in range(23)]
        pos_snap, f_snap = copy.deepcopy(pos), copy.deepcopy(forces)
        res = ar.cancel_internal_forces(pos, forces)
        self.assertEqual(pos, pos_snap)
        self.assertEqual(forces, f_snap)
        self.assertEqual(len(res), 23)
        nf = [sum(f[k] for f in res) for k in range(3)]
        for x in nf:
            self.assertAlmostEqual(x, 0.0, places=9)
        com = [sum(p[k] for p in pos) / 23.0 for k in range(3)]
        torque = [0.0, 0.0, 0.0]
        for p, f in zip(pos, res):
            r = [p[0] - com[0], p[1] - com[1], p[2] - com[2]]
            torque[0] += r[1] * f[2] - r[2] * f[1]
            torque[1] += r[2] * f[0] - r[0] * f[2]
            torque[2] += r[0] * f[1] - r[1] * f[0]
        for tq in torque:
            self.assertAlmostEqual(tq, 0.0, places=9)

        # muscle pulls (springs + cap) also cancel force and torque
        goal = [[p[0] + 0.2 * math.sin(i), p[1] + 0.15 * math.cos(0.5 * i), p[2] + 0.1 * math.sin(0.3 * i)]
                for i, p in enumerate(pos)]
        vel = [[0.3 * math.cos(i), -0.2 * math.sin(i), 0.1] for i in range(23)]
        mf = ar.muscle_forces(pos, vel, goal, 0.5)
        self.assertEqual(len(mf), 23)
        self.assertTrue(all(math.isfinite(x) for f in mf for x in f))
        for x in [sum(f[k] for f in mf) for k in range(3)]:
            self.assertAlmostEqual(x, 0.0, places=8)
        torque = [0.0, 0.0, 0.0]
        for p, f in zip(pos, mf):
            r = [p[0] - com[0], p[1] - com[1], p[2] - com[2]]
            torque[0] += r[1] * f[2] - r[2] * f[1]
            torque[1] += r[2] * f[0] - r[0] * f[2]
            torque[2] += r[0] * f[1] - r[1] * f[0]
        for tq in torque:
            self.assertAlmostEqual(tq, 0.0, places=8)

    def test_muscle_omega_ramp_arms_and_release(self):
        self.assertAlmostEqual(ar.muscle_omega(0.0), 4.0, places=9)
        self.assertAlmostEqual(ar.muscle_omega(0.15), 9.5, places=9)
        self.assertAlmostEqual(ar.muscle_omega(0.3), 15.0, places=9)
        self.assertAlmostEqual(ar.muscle_omega(0.6), 15.0, places=9)
        self.assertAlmostEqual(ar.muscle_omega(0.0, arm=True), 4.0 * 2.0 / 3.0, places=9)
        self.assertAlmostEqual(ar.muscle_omega(0.3, arm=True), 10.0, places=9)
        ws = [ar.muscle_omega(i / 100.0) for i in range(0, 31)]
        for a, b in zip(ws, ws[1:]):
            self.assertLessEqual(a, b + 1e-12)
        self.assertAlmostEqual(max(ws), 15.0, places=9)
        self.assertGreater(ar.muscle_omega(1.0), 0.0)
        self.assertAlmostEqual(ar.muscle_omega(1.12), 0.0, places=9)
        self.assertAlmostEqual(ar.muscle_omega(2.0), 0.0, places=9)
        mid = ar.muscle_omega(1.06)
        self.assertGreater(mid, 0.0)
        self.assertLess(mid, ar.muscle_omega(1.0))
        self.assertLess(ar.muscle_omega(1.06, arm=True), ar.muscle_omega(1.0, arm=True))
        self.assertAlmostEqual(ar.muscle_omega(0.3, params={"ragdoll_freq_active": 12.0}), 12.0, places=9)
        self.assertEqual(ar.muscle_omega(
            0.5, params={"ragdoll_muscle_release": 0.4, "ragdoll_release_blend": 0.05}), 0.0)


class RagdollMappingTests(unittest.TestCase):
    def test_rest_roundtrip_r6_and_r15(self):
        for rig, r15 in (("R6", False), ("R15", True)):
            rest = make_frames(n=1, r15=r15)[0]
            w = ar.build_weights(rest, rig, 0.0)
            self.assertEqual(len(w), 23)
            for p, q in zip(w, ar.WEIGHT_REST):
                for k in range(3):
                    self.assertAlmostEqual(p[k], q[k], places=6)
            root, joints, r15j = ar.map_weights(w, rig, 0.0)
            self.assertEqual(len(root), 4)
            for k, v in enumerate([0.0, 0.0, ar.RAGDOLL_HIP, 0.0]):
                self.assertAlmostEqual(root[k], v, places=6)
            self.assertEqual(sorted(joints), sorted(R6_JOINTS))
            self.assertTrue(all(abs(x) < 1e-6 for v in joints.values() for x in v))
            if rig == "R15":
                self.assertIsNotNone(r15j)
                self.assertEqual(sorted(r15j), sorted(R15_JOINTS))
                self.assertTrue(all(abs(x) < 1e-6 for v in r15j.values() for x in v))
            else:
                self.assertIsNone(r15j)

    def test_root_translation_yaw_and_euler_conventions(self):
        for rig, r15 in (("R6", False), ("R15", True)):
            pose = make_frames(n=1, r15=r15)[0]
            pose["root"] = [1.25, -2.5, 0.0, 0.7]
            w = ar.build_weights(pose, rig, 0.0)
            root, joints, r15j = ar.map_weights(w, rig, 0.0)
            self.assertAlmostEqual(root[0], 1.25, places=6)
            self.assertAlmostEqual(root[1], -2.5, places=6)
            self.assertAlmostEqual(root[2], ar.RAGDOLL_HIP, places=6)
            self.assertAlmostEqual(math.atan2(math.sin(root[3] - 0.7), math.cos(root[3] - 0.7)), 0.0, places=6)

        # forward pitch is Torso.x negative and moves the chest toward +y
        pose = make_frames(n=1)[0]
        pose["joints"]["Torso"] = [-0.4, 0.0, 0.0]
        w = ar.build_weights(pose, "R6", 0.0)
        self.assertGreater(w[ar.WI["chest"]][1], w[ar.WI["hips"]][1] + 0.1)
        self.assertLess(w[ar.WI["chest"]][2], ar.WEIGHT_REST[ar.WI["chest"]][2])
        _, joints, _ = ar.map_weights(w, "R6", 0.0)
        self.assertAlmostEqual(joints["Torso"][0], -0.4, places=5)
        self.assertAlmostEqual(joints["Torso"][1], 0.0, places=5)
        self.assertAlmostEqual(joints["Torso"][2], 0.0, places=5)

        # R15 lower/upper torso split 40/60 of the mapped torso pitch
        pose = make_frames(n=1, r15=True)[0]
        pose["joints"]["Torso"] = [-0.4, 0.0, 0.0]
        pose["r15_joints"]["LowerTorso"] = [-0.16, 0.0, 0.0]
        pose["r15_joints"]["UpperTorso"] = [-0.24, 0.0, 0.0]
        w = ar.build_weights(pose, "R15", 0.0)
        _, joints, r15j = ar.map_weights(w, "R15", 0.0)
        self.assertLess(joints["Torso"][0], -0.2)
        self.assertAlmostEqual(r15j["LowerTorso"][0], 0.4 * joints["Torso"][0], places=4)
        self.assertAlmostEqual(r15j["UpperTorso"][0], 0.6 * joints["Torso"][0], places=4)

        # limb swing (+x forward) and raise conventions (left +y outward, right -y outward)
        for rig, r15 in (("R6", False), ("R15", True)):
            pose = make_frames(n=1, r15=r15)[0]
            pose["joints"].update({
                "Left Arm": [0.3, 0.4, 0.0], "Right Arm": [0.3, -0.4, 0.0],
                "Left Leg": [0.2, 0.25, 0.0], "Right Leg": [0.2, -0.25, 0.0],
            })
            if r15:
                pose["r15_joints"].update({
                    "LeftUpperArm": [0.3, 0.4, 0.0], "RightUpperArm": [0.3, -0.4, 0.0],
                    "LeftUpperLeg": [0.2, 0.25, 0.0], "RightUpperLeg": [0.2, -0.25, 0.0],
                })
            w = ar.build_weights(pose, rig, 0.0)
            _, joints, r15j = ar.map_weights(w, rig, 0.0)
            self.assertAlmostEqual(joints["Left Arm"][0], 0.3, delta=0.02)
            self.assertAlmostEqual(joints["Left Arm"][1], 0.4, delta=0.02)
            self.assertAlmostEqual(joints["Right Arm"][0], 0.3, delta=0.02)
            self.assertAlmostEqual(joints["Right Arm"][1], -0.4, delta=0.02)
            self.assertAlmostEqual(joints["Left Leg"][1], 0.25, delta=0.02)
            self.assertAlmostEqual(joints["Right Leg"][1], -0.25, delta=0.02)
            if r15:
                self.assertAlmostEqual(r15j["LeftUpperArm"][0], 0.3, delta=0.02)
                self.assertAlmostEqual(r15j["LeftUpperArm"][1], 0.4, delta=0.02)
                self.assertAlmostEqual(r15j["RightUpperArm"][1], -0.4, delta=0.02)
                self.assertAlmostEqual(r15j["LeftUpperLeg"][1], 0.25, delta=0.02)

    def test_r15_hinge_joints_recovered(self):
        pose = make_frames(n=1, r15=True)[0]
        pose["joints"].update({"Left Arm": [0.2, 0.3, 0.0], "Left Leg": [0.1, 0.2, 0.0]})
        pose["r15_joints"].update({
            "LeftUpperArm": [0.2, 0.3, 0.0], "LeftLowerArm": [0.7, 0.0, 0.0],
            "LeftHand": [0.1, 0.0, 0.0], "LeftUpperLeg": [0.1, 0.2, 0.0],
            "LeftLowerLeg": [-0.5, 0.0, 0.0], "LeftFoot": [0.2, 0.0, 0.0],
        })
        w = ar.build_weights(pose, "R15", 0.0)
        _, _, r15j = ar.map_weights(w, "R15", 0.0)
        self.assertEqual(sorted(r15j), sorted(R15_JOINTS))
        self.assertTrue(all(math.isfinite(x) for v in r15j.values() for x in v))
        self.assertGreater(r15j["LeftLowerArm"][0], 0.05)  # elbow keeps its sign
        self.assertLess(r15j["LeftLowerLeg"][0], -0.05)    # knee keeps its sign


class RagdollFallTests(unittest.TestCase):
    def test_load_fall_clip_places_and_best_turn(self):
        clip, dur = ar.load_fall_clip()
        places = ar.load_fall_places()
        self.assertGreater(len(clip), 10)
        self.assertEqual(len(clip), len(places))
        self.assertGreater(dur, 0.2)
        self.assertLess(dur, 3.0)
        self.assertAlmostEqual(getattr(places, "duration", -1.0), dur, places=9)
        for frame in places:
            self.assertEqual(len(frame), 23)
            self.assertTrue(all(math.isfinite(x) for p in frame for x in p))
        self.assertGreaterEqual(min(p[2] for f in places for p in f), -1e-6)
        self.assertLess(max(p[2] for f in places for p in f), 10.0)

        goal = [list(p) for p in places[0]]
        turn_true = 0.8
        ca, sa = math.cos(turn_true), math.sin(turn_true)
        positions = [[ca * p[0] - sa * p[1] + 3.0, sa * p[0] + ca * p[1] - 2.0, p[2] + 0.5]
                     for p in goal]
        turn, aligned = ar.best_turn(positions, goal, samples=720)
        d = (turn - turn_true) % (2.0 * math.pi)
        d = min(d, 2.0 * math.pi - d)
        self.assertLess(d, 0.02)
        err = math.sqrt(sum((a[k] - b[k]) ** 2 for a, b in zip(aligned, positions) for k in range(3)) / 23.0)
        self.assertLess(err, 0.05)

    def test_params_fall_places_and_duration(self):
        frames = make_frames(n=45, r15=False)
        snap = copy.deepcopy(frames)
        places = ar.load_fall_places()
        params = {
            "fall_places": places,
            "fall_duration": 0.5,
            "impacts": [{"t": 0.1, "mode": "ragdoll", "attacker_yaw": 0.0, "build_delay": 0.0}],
        }
        out = ar.apply(frames, "R6", params)
        self.assertEqual(frames, snap)
        self.assertNotEqual(out, frames)
        self.assertTrue(all_finite(out))
        # plain list (no .duration) also accepted
        params2 = {
            "fall_places": [places[0]],
            "fall_duration": 0.2,
            "impacts": [{"t": 0.1, "mode": "ragdoll", "attacker_yaw": 0.0, "build_delay": 0.0}],
        }
        out2 = ar.apply(frames, "R6", params2)
        self.assertTrue(all_finite(out2))
        self.assertNotEqual(out2, frames)


class RagdollScenarioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frames = {}
        cls.out = {}
        for rig in ("R15", "R6"):
            frames = make_frames(n=120, r15=(rig == "R15"))
            cls.frames[rig] = copy.deepcopy(frames)
            cls.out[rig] = ar.apply(frames, rig, {"impacts": [dict(RAGDOLL_IMPACT)]})

    def test_acceptance_fold_flight_landing_slide_stop(self):
        for rig in ("R15", "R6"):
            frames, out = self.frames[rig], self.out[rig]
            self.assertEqual(len(out), 120)
            self.assertTrue(all_finite(out))
            t_hit = 0.5
            t_start = t_hit + ar.PARAMS["build_delay"]

            for i in range(120):
                t = frames[i]["t"]
                if t < t_hit - 1e-9:
                    self.assertEqual(out[i], frames[i])
                    self.assertNotIn("staff_released", out[i])
                elif t < t_start - 1e-9:
                    self.assertNotIn("staff_released", frames[i])
                    self.assertIs(out[i].get("staff_released"), True)
                    self.assertEqual(out[i]["root"], frames[i]["root"])
                    self.assertEqual(out[i]["joints"], frames[i]["joints"])
                    if rig == "R15":
                        self.assertEqual(out[i]["r15_joints"], frames[i]["r15_joints"])
                else:
                    self.assertIs(out[i].get("staff_released"), True)

            active = [out[i] for i in range(120) if frames[i]["t"] >= t_start - 1e-9]
            # folds up under the blow
            self.assertTrue(any(f["joints"]["Torso"][0] < -0.5 for f in active))
            # airborne phase
            zs = [f["root"][2] for f in out]
            self.assertGreater(max(zs), 2.5)
            # travels +y (away from attacker at -y) and 22 deg toward attacker's right (+x)
            final = out[-1]
            self.assertGreater(final["root"][1], 5.0)
            self.assertGreater(final["root"][0], 1.0)
            ang = math.atan2(final["root"][0], final["root"][1])
            self.assertAlmostEqual(ang, math.radians(22.0), delta=0.05)
            # lands low on torso/back
            self.assertLess(final["root"][2], 0.5)
            self.assertLess(rebuild_weights(final, rig)[ar.WI["chest"]][2], 1.0)
            self.assertGreater(final["joints"]["Torso"][0], 1.0)
            # slides after touchdown before stopping
            peak_i = zs.index(max(zs))
            landed_i = next(i for i in range(peak_i, 120) if zs[i] <= 0.5)
            self.assertGreater(final["root"][1] - out[landed_i]["root"][1], 0.25)

            # every active frame: finite, bounded, weights at/above floor, correct keys
            for f in active:
                ws = rebuild_weights(f, rig)
                for p in ws:
                    self.assertGreaterEqual(p[2], -1e-6)
                    self.assertTrue(all(math.isfinite(x) for x in p))
                    self.assertLess(abs(p[0] - final["root"][0]), 60.0)
                    self.assertLess(abs(p[1] - final["root"][1]), 60.0)
                self.assertEqual(sorted(f["joints"]), sorted(R6_JOINTS))
                for v in f["joints"].values():
                    self.assertTrue(all(abs(x) <= 3.2 for x in v))
                if rig == "R15":
                    self.assertEqual(sorted(f["r15_joints"]), sorted(R15_JOINTS))
                    for v in f["r15_joints"].values():
                        self.assertTrue(all(abs(x) <= 3.5 for x in v))
                else:
                    self.assertNotIn("r15_joints", f)

            # settle: final 20% stable, no twitch, settled pose held
            settle_start = int(len(out) * 0.8)
            for a, b in zip(out[settle_start:-1], out[settle_start + 1:]):
                for k in range(4):
                    self.assertAlmostEqual(a["root"][k], b["root"][k], delta=1e-9)
                for j in R6_JOINTS:
                    for x, y in zip(a["joints"][j], b["joints"][j]):
                        self.assertAlmostEqual(x, y, delta=1e-9)
                if rig == "R15":
                    for j in R15_JOINTS:
                        for x, y in zip(a["r15_joints"][j], b["r15_joints"][j]):
                            self.assertAlmostEqual(x, y, delta=1e-9)
            self.assertEqual(out[-1]["root"], out[-2]["root"])
            self.assertEqual(out[-1]["joints"], out[-2]["joints"])

    def test_ground_z_floor_and_determinism(self):
        frames = make_frames(n=70, r15=False)
        snap = copy.deepcopy(frames)
        params = {"ground_z": 0.5, "impacts": [
            {"t": 0.1, "mode": "ragdoll", "attacker_yaw": 0.0, "build_delay": 0.0}]}
        a = ar.apply(frames, "R6", params)
        b = ar.apply(frames, "R6", params)
        self.assertEqual(a, b)
        self.assertEqual(frames, snap)
        self.assertTrue(all_finite(a))
        for f in a[4:]:
            for p in rebuild_weights(f, "R6", ground=0.5):
                self.assertGreaterEqual(p[2], 0.5 - 1e-6)
        self.assertLess(a[-1]["root"][2], 1.0)

    def test_staff_flags(self):
        for key, val in (("staff", False), ("holds_staff", False)):
            frames = make_frames(n=18, r15=False)
            out = ar.apply(frames, "R6", {"impacts": [
                {"t": 0.1, "mode": "ragdoll", key: val, "build_delay": 0.0, "duration": 0.5}]})
            self.assertTrue(all_finite(out))
            self.assertTrue(all("staff_released" not in f for f in out))
        frames = make_frames(n=18, r15=False)
        out = ar.apply(frames, "R6", {"impacts": [
            {"t": 0.1, "mode": "ragdoll", "build_delay": 0.0, "duration": 0.5}]})
        self.assertIs(out[-1].get("staff_released"), True)
        self.assertNotIn("staff_released", out[2])  # t=0.0667 < blow at 0.1


if __name__ == "__main__":
    unittest.main()

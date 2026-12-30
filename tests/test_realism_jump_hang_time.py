import copy
import math
import unittest

from bounce.core.realism import jump_hang_time as jht

R15_JOINTS = (
    "LowerTorso", "UpperTorso", "Head",
    "LeftUpperArm", "LeftLowerArm", "LeftHand",
    "RightUpperArm", "RightLowerArm", "RightHand",
    "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
    "RightUpperLeg", "RightLowerLeg", "RightFoot",
)


def make_jump(rig="R6", n=61, fps=30.0, height=3.0):
    """Synthetic jump: ground frames 0..20 and 40..60, sin arc air 21..39, apex frame 30."""
    frames = []
    for i in range(n):
        t = round(i / fps, 6)
        if 20 <= i <= 40:
            u = (i - 20) / 20.0
            z = height * math.sin(math.pi * u)
        else:
            z = 0.0
        joints = {
            "Torso": [0.5 * math.sin(t * 4.0), 0.2 * t, 0.1],
            "Head": [0.1 * t, 0.05 * math.sin(t * 3.0), 0.0],
            "Left Arm": [math.sin(t * 2.5), 0.4 * t, -0.1],
            "Right Arm": [math.cos(t * 2.0), -0.3 * t, 0.1],
            "Left Leg": [0.3 * math.sin(t * 5.0), 0.0, -0.05],
            "Right Leg": [-0.3 * math.sin(t * 5.0), 0.0, 0.05],
        }
        frame = {
            "t": t,
            "root": [0.03 * i, 0.01 * i, z, 0.15 * t],
            "joints": joints,
        }
        if rig == "R15":
            frame["r15_joints"] = {
                name: [0.2 * math.sin(t * (2.0 + k * 0.1)), 0.1 * k * t, 0.01 * k]
                for k, name in enumerate(R15_JOINTS)
            }
        frames.append(frame)
    return frames


def near_apex_count(frames, frac=0.95):
    peak = max(f["root"][2] for f in frames)
    return sum(1 for f in frames if f["root"][2] >= frac * peak)


class TestJumpHangTime(unittest.TestCase):
    def test_r6_and_r15_apex_hang(self):
        for rig in ("R6", "R15"):
            with self.subTest(rig=rig):
                src = make_jump(rig)
                before = copy.deepcopy(src)
                out = jht.apply(src, rig=rig)
                self.assertEqual(src, before, "input mutated")
                self.assertEqual(len(out), len(src))
                self.assertEqual([f["t"] for f in out], [f["t"] for f in src])

                # more frames near the apex (floaty hold)
                self.assertGreater(near_apex_count(out), near_apex_count(src))

                # takeoff / landing frame times and heights preserved, apex height preserved
                for idx in (20, 40):
                    self.assertEqual(out[idx]["root"][2], src[idx]["root"][2])
                    self.assertEqual(out[idx]["t"], src[idx]["t"])
                self.assertAlmostEqual(out[30]["root"][2], 3.0, places=9)
                self.assertEqual(out[30], src[30])

                # same frame keys / joint sets
                for a, b in zip(out, src):
                    self.assertEqual(set(a.get("joints", {})), set(b.get("joints", {})))
                    if rig == "R15":
                        self.assertEqual(set(a["r15_joints"]), set(b["r15_joints"]))
                    else:
                        self.assertNotIn("r15_joints", a)

                # poses are actually resampled by the warp (not left static)
                self.assertNotEqual(out[24]["joints"], src[24]["joints"])
                if rig == "R15":
                    self.assertNotEqual(out[24]["r15_joints"], src[24]["r15_joints"])

                # continuity across window boundaries: boundary frames exact, adjacent step bounded
                self.assertEqual(out[20], src[20])
                self.assertEqual(out[40], src[40])
                max_step = max(abs(src[i + 1]["root"][2] - src[i]["root"][2]) for i in range(len(src) - 1))
                for idx, prev in ((21, 20), (40, 39)):
                    step = abs(out[idx]["root"][2] - out[prev]["root"][2])
                    self.assertLessEqual(step, 2.0 * max_step + 1e-9)
                # monotone airborne root z to apex then down
                zs = [f["root"][2] for f in out]
                self.assertTrue(all(zs[i] <= zs[i + 1] + 1e-9 for i in range(20, 30)))
                self.assertTrue(all(zs[i] >= zs[i + 1] - 1e-9 for i in range(30, 40)))

    def test_hang_strength_zero_unchanged(self):
        src = make_jump("R6")
        self.assertEqual(jht.apply(src, rig="R6", params={"hang_strength": 0.0}), src)

    def test_no_air_walk_unchanged(self):
        frames = []
        for i in range(30):
            t = round(i / 30.0, 6)
            frames.append({
                "t": t,
                "root": [0.1 * i, 0.0, 0.0, 0.0],
                "joints": {"Torso": [0.2 * math.sin(t * 6), 0.0, 0.0], "Head": [0.0, 0.0, 0.0]},
            })
        out = jht.apply(frames, rig="R6")
        self.assertEqual(out, frames)
        self.assertIsNot(out, frames)

    def test_edge_cases_and_unsupported(self):
        self.assertEqual(jht.apply([], rig="R6"), [])
        one = make_jump("R6")[:1]
        self.assertEqual(jht.apply(one, rig="R6"), one)
        short = make_jump("R6")[:3]
        self.assertEqual(jht.apply(short, rig="R6"), short)

        # missing joints and missing r15_joints never raise; root still warped
        bare = [{"t": f["t"], "root": list(f["root"])} for f in make_jump("R6")]
        out = jht.apply(bare, rig="R15")
        self.assertEqual(len(out), len(bare))
        self.assertNotIn("joints", out[24])
        self.assertGreater(near_apex_count(out), near_apex_count(bare))

        # unsupported rig returns unmodified copy
        src = make_jump("R6")
        self.assertEqual(jht.apply(src, rig="R99"), src)

        # deterministic
        a = jht.apply(make_jump("R15"), rig="R15")
        b = jht.apply(make_jump("R15"), rig="R15")
        self.assertEqual(a, b)

    def test_flatten_z_optional(self):
        src = make_jump("R6")
        out = jht.apply(src, rig="R6", params={"hang_strength": 0.6, "flatten_z": True})
        self.assertEqual(len(out), len(src))
        # apex and ground boundaries stay put; a shoulder frame rises slightly toward the peak
        self.assertAlmostEqual(out[30]["root"][2], src[30]["root"][2], places=9)
        self.assertEqual(out[20]["root"][2], src[20]["root"][2])
        self.assertEqual(out[40]["root"][2], src[40]["root"][2])
        self.assertGreaterEqual(out[27]["root"][2], jht.apply(src, rig="R6")[27]["root"][2] - 1e-12)
        self.assertLessEqual(out[30]["root"][2], 3.0 + 1e-9)
        # default is time warp only
        self.assertFalse(jht.PARAMS["flatten_z"])

    def test_word7_gate_disabled_returns_exact_copy(self):
        src = make_jump("R15")
        for off in (False, "false", "0", "off", 0):
            with self.subTest(off=off):
                out = jht.apply(src, rig="R15", params={"enabled": off})
                self.assertEqual(out, src)
                self.assertIsNot(out, src)
                self.assertIsNot(out[0], src[0])
        # enabled truthy values still warp
        out = jht.apply(src, rig="R15", params={"enabled": "true"})
        self.assertGreater(near_apex_count(out), near_apex_count(src))

    def test_template_keys_preserved_and_missing_neighbour_joints_zeroed(self):
        src = make_jump("R6")
        # Ghost exists only in the neighbours bracketing frame 24; Arm is missing in the earlier neighbour.
        src[23]["joints"]["Ghost"] = [0.4, 0.0, 0.0]
        src[25]["joints"]["Ghost"] = [0.8, 0.0, 0.0]
        src[24]["joints"]["Arm"] = [1.0, 0.0, 0.0]
        src[25]["joints"]["Arm"] = [0.5, 0.0, 0.0]
        out = jht.apply(src, rig="R6")
        self.assertEqual(set(out[24]["joints"]), set(src[24]["joints"]))
        self.assertNotIn("Ghost", out[24]["joints"])
        self.assertEqual(len(out[24]["joints"]["Arm"]), 3)
        for a, b in zip(out, src):
            self.assertEqual(set(a["joints"]), set(b["joints"]))

    def test_clip_ending_in_air(self):
        src = make_jump("R15")[:34]  # last frame still descending above ground (i1 == n)
        out = jht.apply(src, rig="R15")
        self.assertEqual(len(out), len(src))
        self.assertEqual([f["t"] for f in out], [f["t"] for f in src])
        for i in range(21):
            self.assertEqual(out[i], src[i])
        self.assertAlmostEqual(out[30]["root"][2], 3.0, places=9)
        self.assertEqual(out[30], src[30])
        self.assertGreater(near_apex_count(out), near_apex_count(src))

    def test_nonfinite_and_string_params_fall_back_to_defaults(self):
        src = make_jump("R6")
        default = jht.apply(src, rig="R6")
        out = jht.apply(src, rig="R6", params={
            "hang_strength": float("nan"),
            "apex_window_frac": float("inf"),
            "min_air_frames": "nan",
            "ground_eps": float("-inf"),
            "flatten_z": "false",
            "flatten_amount": float("nan"),
        })
        self.assertEqual(out, default)
        # numeric strings still parse
        out2 = jht.apply(src, rig="R6", params={"hang_strength": "0.6", "flatten_z": "0"})
        self.assertEqual(out2, default)

    def test_source_reference_constants(self):
        self.assertEqual(jht.SOURCE_GRAVITY_MPS2, 9.81)
        self.assertEqual(jht.SOURCE_HANG_GRAVITY_MPS2, 4.7)
        self.assertAlmostEqual(jht.SOURCE_HANG_TIME_SCALE, 4.7 / 9.81, places=12)
        # default_apex_scale is in the same ballpark as the source's 4.7/9.81 time scale
        default_apex_scale = 1.0 - 0.85 * jht.PARAMS["hang_strength"]
        self.assertAlmostEqual(default_apex_scale, jht.SOURCE_HANG_TIME_SCALE, delta=0.02)


if __name__ == "__main__":
    unittest.main()

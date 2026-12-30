"""Unit tests for realism feature 04: overlapping-action (per-bone spring lag)."""
import copy
import math
import unittest

from bounce.core.realism import overlapping_action as oa

DT = 1.0 / 30.0
R15_JOINTS = (
    "LowerTorso", "UpperTorso", "Head",
    "LeftUpperArm", "LeftLowerArm", "LeftHand",
    "RightUpperArm", "RightLowerArm", "RightHand",
    "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
    "RightUpperLeg", "RightLowerLeg", "RightFoot",
)


def make_frame(i, rig, x=0.0, y=0.0, z=0.0, yaw=0.0, head=(0.0, 0.0, 0.0)):
    frame = {
        "t": round(i * DT, 5),
        "root": [x, y, z, yaw],
        "joints": {
            "Torso": [0.0, 0.0, 0.0],
            "Head": list(head),
            "Left Arm": [0.12, 0.0, 0.0],
            "Right Arm": [-0.12, 0.0, 0.0],
            "Left Leg": [0.0, 0.0, 0.0],
            "Right Leg": [0.0, 0.0, 0.0],
        },
    }
    if rig == "R15":
        frame["r15_joints"] = {name: [0.0, 0.0, 0.0] for name in R15_JOINTS}
    return frame


def make_chains(gravity=50.0):
    return [
        {"name": "cape", "anchor": "UpperTorso", "segments": 4, "segment_len": 0.5,
         "stiffness": 1.0, "damping": 4.0, "gravity": gravity},
        {"name": "feather", "anchor": "Head", "segments": 2, "segment_len": 0.35,
         "stiffness": 1.0, "damping": 6.0, "gravity": gravity},
    ]


def acceleration_track(rig, n=160):
    """Rest, accelerate +X for 8 frames, brake for 8 frames, then hold still."""
    frames = []
    x = 0.0
    v = 0.0
    for i in range(n):
        if 5 <= i < 13:
            ax = 40.0
        elif 13 <= i < 21:
            ax = -40.0
        else:
            ax = 0.0
        v += ax * DT
        x += v * DT
        frames.append(make_frame(i, rig, x=x))
    return frames


def assert_finite(testcase, value):
    if isinstance(value, dict):
        for item in value.values():
            assert_finite(testcase, item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            assert_finite(testcase, item)
    elif isinstance(value, float):
        testcase.assertTrue(math.isfinite(value), "non-finite float %r" % (value,))


class OverlappingActionTest(unittest.TestCase):
    def test_no_chains_is_exact_passthrough(self):
        for rig in oa.RIGS:
            frames = [make_frame(i, rig) for i in range(4)]
            original = copy.deepcopy(frames)
            out = oa.apply(frames, rig=rig, params={"chains": []})
            self.assertEqual(out, original)
            self.assertEqual(frames, original)
            self.assertIsNot(out[0], frames[0])
            for frame in out:
                self.assertNotIn("secondary", frame)

    def test_unsupported_rig_returns_copy(self):
        frames = [make_frame(i, "R6") for i in range(3)]
        original = copy.deepcopy(frames)
        out = oa.apply(frames, rig="R99", params={"chains": make_chains()})
        self.assertEqual(out, original)
        self.assertEqual(frames, original)
        self.assertNotIn("secondary", out[0])

    def test_constant_pose_settles_hanging_rest(self):
        for rig in oa.RIGS:
            frames = [make_frame(i, rig, x=2.0, y=-1.5, z=0.25, yaw=0.6)
                      for i in range(60)]
            original = copy.deepcopy(frames)
            out = oa.apply(frames, rig=rig, params={"chains": make_chains()})
            self.assertEqual(frames, original)
            assert_finite(self, out)
            for frame in out:
                secondary = frame["secondary"]
                self.assertEqual(set(secondary), {"cape", "feather"})
                self.assertEqual(len(secondary["cape"]), 4)
                self.assertEqual(len(secondary["feather"]), 2)
                for name in ("cape", "feather"):
                    for segment in secondary[name]:
                        self.assertEqual(len(segment), 3)
                        for angle in segment:
                            self.assertLess(abs(angle), 1e-5)

    def test_acceleration_lags_then_oscillates_and_settles(self):
        for rig in oa.RIGS:
            frames = acceleration_track(rig)
            original = copy.deepcopy(frames)
            out = oa.apply(frames, rig=rig, params={"chains": make_chains()})
            self.assertEqual(frames, original)
            assert_finite(self, out)

            for chain_name in ("cape", "feather"):
                rows = [frame["secondary"][chain_name] for frame in out]
                # First visible swing after +X acceleration starts must trail -X (y < 0).
                first = next(i for i, row in enumerate(rows)
                             if any(abs(seg[1]) > 1e-4 for seg in row))
                self.assertGreater(first, 0)
                for seg in rows[first]:
                    self.assertLess(seg[1], 0.0)
                    self.assertLess(abs(seg[0]), 1e-6)
                # Strong lag, then a rebound in the opposite (+) direction, then settle.
                min_y = min(seg[1] for row in rows for seg in row)
                max_y = max(seg[1] for row in rows for seg in row)
                self.assertLess(min_y, -0.1)
                self.assertGreater(max_y, 0.02)
                for row in rows[-20:]:
                    for seg in row:
                        for angle in seg:
                            self.assertLess(abs(angle), 5e-3)

    def test_gravity_pulls_chain_down(self):
        for rig in oa.RIGS:
            frames = acceleration_track(rig)
            with_gravity = oa.apply(frames, rig=rig, params={"chains": make_chains(50.0)})
            without_gravity = oa.apply(frames, rig=rig, params={"chains": make_chains(0.0)})
            assert_finite(self, with_gravity)
            assert_finite(self, without_gravity)

            def late_max(result):
                return max(abs(angle)
                           for frame in result[-20:]
                           for row in frame["secondary"].values()
                           for seg in row
                           for angle in seg)

            # With gravity the deflected chain returns to hanging straight down; without it
            # the damped chain freezes away from vertical.
            self.assertLess(late_max(with_gravity), 5e-3)
            self.assertGreater(late_max(without_gravity), 0.5)

    def test_deterministic_and_input_unmutated(self):
        for rig in oa.RIGS:
            frames = acceleration_track(rig)
            original = copy.deepcopy(frames)
            params = {"chains": make_chains()}
            first = oa.apply(frames, rig=rig, params=params)
            second = oa.apply(frames, rig=rig, params=params)
            self.assertEqual(first, second)
            self.assertEqual(frames, original)
            assert_finite(self, first)

    def test_one_frame_empty_and_missing_fields_safe(self):
        for rig in oa.RIGS:
            one = [make_frame(0, rig, x=1.0, z=2.0, yaw=0.3)]
            original = copy.deepcopy(one)
            out = oa.apply(one, rig=rig, params={"chains": make_chains()})
            self.assertEqual(len(out), 1)
            self.assertEqual(one, original)
            assert_finite(self, out)
            for row in out[0]["secondary"].values():
                for seg in row:
                    self.assertEqual(seg, [0.0, 0.0, 0.0])

            self.assertEqual(oa.apply([], rig=rig, params={"chains": make_chains()}), [])

            missing = [{"t": 0.0}, {"t": DT}]
            missing_original = copy.deepcopy(missing)
            out_missing = oa.apply(missing, rig=rig, params={"chains": make_chains()})
            self.assertEqual(missing, missing_original)
            self.assertEqual(len(out_missing), 2)
            assert_finite(self, out_missing)
            self.assertEqual(len(out_missing[0]["secondary"]["cape"]), 4)

    def test_r6_head_follow_is_opt_in_and_small(self):
        frames = acceleration_track("R6")
        original = copy.deepcopy(frames)
        off = oa.apply(frames, rig="R6", params={"chains": [], "head_follow": False})
        self.assertEqual(off, original)
        self.assertEqual(frames, original)

        on = oa.apply(frames, rig="R6", params={"chains": [], "head_follow": True})
        self.assertEqual(frames, original)
        assert_finite(self, on)
        self.assertNotIn("secondary", on[0])
        changed = False
        for before, after in zip(frames, on):
            for axis in range(3):
                delta = after["joints"]["Head"][axis] - before["joints"]["Head"][axis]
                self.assertLessEqual(abs(delta), 0.2 + 1e-6)
                if abs(delta) > 1e-5:
                    changed = True
        self.assertTrue(changed)

        with_chains = oa.apply(frames, rig="R6",
                               params={"chains": make_chains(), "head_follow": True})
        self.assertEqual(frames, original)
        self.assertEqual(set(with_chains[0]["secondary"]), {"cape", "feather"})

        # R15 ignores head_follow entirely.
        r15_frames = acceleration_track("R15")
        r15_original = copy.deepcopy(r15_frames)
        r15_off = oa.apply(r15_frames, rig="R15", params={"chains": [], "head_follow": True})
        self.assertEqual(r15_off, r15_original)
        self.assertEqual(r15_frames, r15_original)

    def test_source_presets_and_clamps(self):
        feather = oa.resolve_chain({"kind": "feather"})
        self.assertEqual((feather["freq_root"], feather["freq_tip"]), (6.0, 2.0))
        self.assertEqual(feather["brake"], 0.2)
        self.assertAlmostEqual(feather["gravity"], 9.8 / 0.28, places=6)
        self.assertEqual(feather["wind"], 0.1)

        tail = oa.resolve_chain({"kind": "tail"})
        self.assertEqual((tail["freq_root"], tail["freq_tip"]), (4.0, 1.9))
        self.assertEqual(tail["brake"], 0.2)

        cape = oa.resolve_chain({"kind": "cape"})
        self.assertEqual((cape["freq_root"], cape["freq_tip"]), (1.8, 1.1))
        self.assertEqual(cape["brake"], 0.5)
        self.assertEqual(cape["wind"], 3.0)
        self.assertGreater(cape["ripple"], 0.0)

        # Legacy chain configs (no kind) keep gravity 50, damping-derived brake, no wind.
        legacy = oa.resolve_chain({})
        self.assertEqual(legacy["kind"], "accessory")
        self.assertEqual(legacy["gravity"], 50.0)
        self.assertEqual(legacy["damping"], 4.0)
        self.assertIsNone(legacy["brake"])
        self.assertEqual(legacy["wind"], 0.0)

        clamped = oa.resolve_chain({
            "kind": "bogus", "segments": 999, "stiffness": 5.0, "brake": 3.0,
            "freq_root": 0.0, "max_accel": -5.0,
        })
        self.assertEqual(clamped["kind"], "accessory")
        self.assertEqual(clamped["segments"], 64)
        self.assertEqual(clamped["stiffness"], 1.0)
        self.assertEqual(clamped["brake"], 1.0)
        self.assertEqual(clamped["freq_root"], 0.05)
        self.assertEqual(clamped["max_accel"], 0.0)

    @staticmethod
    def _swing_direction(swing):
        x, y, _ = swing
        return (math.sin(y), math.cos(y) * math.sin(x), -math.cos(y) * math.cos(x))

    def test_cape_flies_back_about_35_degrees_below_level(self):
        speed = 4.71 / oa.STUD_M
        for rig in oa.RIGS:
            frames = [make_frame(i, rig, y=speed * i * DT) for i in range(180)]
            params = {"chains": [{"name": "cape", "kind": "cape",
                                  "anchor": "UpperTorso", "segments": 5}]}
            original = copy.deepcopy(frames)
            out = oa.apply(frames, rig=rig, params=params)
            self.assertEqual(frames, original)
            assert_finite(self, out)
            for frame in out[-20:]:
                for swing in frame["secondary"]["cape"]:
                    dx, dy, dz = self._swing_direction(swing)
                    below = math.degrees(math.atan2(-dz, math.hypot(dx, dy)))
                    self.assertGreater(below, 31.0)
                    self.assertLess(below, 39.0)
            # Moving cape keeps varying (deterministic ripples) and stays smooth.
            distinct = {tuple(swing) for frame in out[-20:]
                        for swing in frame["secondary"]["cape"]}
            self.assertGreater(len(distinct), 10)
            max_step = 0.0
            for a, b in zip(out[-20:-1], out[-19:]):
                for sa, sb in zip(a["secondary"]["cape"], b["secondary"]["cape"]):
                    for va, vb in zip(sa, sb):
                        max_step = max(max_step, abs(vb - va))
            self.assertLess(max_step, 0.05)

    def test_feather_and_tail_wind_bends_tip_more_than_root(self):
        speed = 4.71 / oa.STUD_M
        frames = [make_frame(i, "R15", y=speed * i * DT) for i in range(180)]
        for kind in ("feather", "tail"):
            out = oa.apply(frames, rig="R15", params={"chains": [
                {"name": kind, "kind": kind, "anchor": "Head", "segments": 4}]})
            assert_finite(self, out)
            last = out[-1]["secondary"][kind]
            root_x = last[0][0]
            tip_x = last[-1][0]
            self.assertLess(tip_x, -0.35)            # trails backward
            self.assertGreater(abs(tip_x), abs(root_x) * 2.0)
            self.assertAlmostEqual(abs(tip_x), 0.1 * 4.71, delta=0.06)  # 1/10 speed at tip
            for seg in last:
                self.assertAlmostEqual(seg[1], 0.0, places=5)

    def test_segment_frequencies_are_independent(self):
        # Brief +X pulse, then ring out: the 6 Hz root crosses zero more often than the 2 Hz tip.
        frames = []
        x = 0.0
        v = 0.0
        for i in range(120):
            ax = 100.0 if 2 <= i < 5 else 0.0
            v += ax * DT
            x += v * DT
            frames.append(make_frame(i, "R15", x=x))
        for rig in oa.RIGS:
            out = oa.apply(frames, rig=rig, params={"chains": [
                {"name": "f", "kind": "feather", "anchor": "Head", "segments": 4}]})
            crossings = []
            for k in (0, 3):
                ys = [frame["secondary"]["f"][k][1] for frame in out]
                crossings.append(sum(1 for a, b in zip(ys, ys[1:]) if a * b < 0.0))
            self.assertGreater(crossings[0], crossings[1])
            self.assertGreater(crossings[1], 0)

    def test_acceleration_push_is_clamped(self):
        def accel_track(ax, n=60):
            frames = []
            x = 0.0
            v = 0.0
            for i in range(n):
                v += ax * DT
                x += v * DT
                frames.append(make_frame(i, "R15", x=x))
            return frames

        chain = {"name": "f", "kind": "feather", "anchor": "Head", "segments": 1,
                 "wind": 0.0, "brake": 1.0, "gravity": 50.0}
        clamped_500 = oa.apply(accel_track(500.0), rig="R15",
                               params={"chains": [chain]})
        clamped_5000 = oa.apply(accel_track(5000.0), rig="R15",
                                params={"chains": [chain]})
        # Both incoming pushes exceed 120 m/s^2 and clamp to the same effective push.
        for a, b in zip(clamped_500[-1]["secondary"]["f"],
                        clamped_5000[-1]["secondary"]["f"]):
            for va, vb in zip(a, b):
                self.assertAlmostEqual(va, vb, places=4)
        # 120 m/s^2 cap vs. uncapped: capped tilt ~83 deg from down, uncapped ~89 deg.
        capped = abs(clamped_5000[-1]["secondary"]["f"][0][1])
        uncapped_out = oa.apply(accel_track(5000.0), rig="R15", params={"chains": [
            dict(chain, max_accel=100000.0)]})
        uncapped = abs(uncapped_out[-1]["secondary"]["f"][0][1])
        self.assertLess(capped, math.radians(85.0))
        self.assertGreater(uncapped, math.radians(87.0))
        self.assertLess(uncapped, math.pi / 2.0)

    def test_helpers(self):
        self.assertEqual(oa.NAME, "overlapping-action")
        self.assertEqual(oa.RIGS, ("R6", "R15"))
        self.assertEqual(oa.STEP_HZ, 240.0)
        self.assertEqual(
            oa.rest_offset({"segments": 2, "segment_len": 0.5}),
            [[0.0, 0.0, 0.0], [0.0, 0.0, -0.5], [0.0, 0.0, -1.0]],
        )
        # Explicit local offset [1, 0, 0] rotated by yaw +90 degrees points along +Y.
        x, y, z = oa.anchor_world([1.0, 2.0, 3.0, math.pi / 2], [1.0, 0.0, 0.0])
        self.assertAlmostEqual(x, 1.0, places=6)
        self.assertAlmostEqual(y, 3.0, places=6)
        self.assertAlmostEqual(z, 3.0, places=6)
        head = oa.anchor_world([0.0, 0.0, 0.0, 0.0], "Head")
        self.assertEqual(head, (0.0, 0.0, oa.ANCHOR_OFFSETS["Head"][2]))


if __name__ == "__main__":
    unittest.main()

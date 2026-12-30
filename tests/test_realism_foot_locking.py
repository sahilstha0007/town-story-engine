"""Unit tests for bounce.core.realism.foot_locking (feature 02)."""
import copy
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from bounce.core.realism import foot_locking as fl  # noqa: E402

FPS = 30.0


def _dist(a, b):
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))


def _all_finite(obj):
    if isinstance(obj, dict):
        return all(_all_finite(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return all(_all_finite(v) for v in obj)
    if isinstance(obj, (int, float)):
        return math.isfinite(obj)
    return True


def _r6_track(n=20):
    frames = []
    for i in range(n):
        u = i / (n - 1.0)
        frames.append({
            "t": i / FPS,
            "root": [0.12 * u, 0.08 * u, 0.0, 0.10 * u],
            "joints": {"Torso": [0.06 * u, 0.04 * u, 0.0]},
        })
    return frames


def _r15_track(n=20):
    frames = []
    for i in range(n):
        u = i / (n - 1.0)
        frames.append({
            "t": i / FPS,
            "root": [0.25 * u, 0.12 * u, -0.03 * math.sin(math.pi * u), 0.15 * u],
            "joints": {"Torso": [0.16 * u, 0.10 * u, 0.12 * u]},
            "r15_joints": {},
        })
    return frames


class TestFootLocking(unittest.TestCase):
    def test_r6_root_motion_locked_foot_drift_below_tolerance(self):
        frames = _r6_track()
        before = copy.deepcopy(frames)
        params = {"targets": [{"foot": "left", "t0": 0.0, "t1": frames[-1]["t"]}]}
        out = fl.apply(frames, rig="R6", params=params)
        self.assertEqual(frames, before, "input frames mutated")
        self.assertEqual(len(out), len(frames))

        target = fl.foot_position(frames[0], "left", "R6")
        drift = max(_dist(fl.foot_position(f, "left", "R6"), target) for f in out)
        self.assertLess(drift, 0.03, "R6 locked sole drifted more than the rigid-leg tolerance")
        self.assertNotEqual(out[-1]["joints"]["Left Leg"], [0.0, 0.0, 0.0])
        self.assertNotIn("Right Leg", out[-1]["joints"])
        # Determinism.
        self.assertEqual(fl.apply(frames, rig="R6", params=params), out)

    def test_r15_root_motion_and_lean_locked_foot(self):
        frames = _r15_track()
        before = copy.deepcopy(frames)
        for side, pos, prefix in (
            ("left", [-0.3516, 0.0645, 0.25], "Left"),
            ("right", [0.3516, 0.0645, 0.25], "Right"),
        ):
            params = {"targets": [{"foot": side, "t0": 0.0, "t1": frames[-1]["t"], "pos": pos}]}
            out = fl.apply(frames, rig="R15", params=params)
            self.assertEqual(frames, before, "input frames mutated")
            drift = max(_dist(fl.foot_position(f, side, "R15"), pos) for f in out)
            self.assertLess(drift, 1e-5, "R15 reachable target must lock exactly (up to float noise)")
            # Semantic leg joints must be the same upper-leg rotation in the leg's XZY order.
            for f in out:
                u_xyz = fl._euler_xyz(f["r15_joints"][prefix + "UpperLeg"])
                u_xzy = fl._euler_xzy(f["joints"][prefix + " Leg"])
                err = max(abs(u_xyz[i][j] - u_xzy[i][j]) for i in range(3) for j in range(3))
                self.assertLess(err, 1e-6, "semantic leg euler is inconsistent with R15 upper leg")
            self.assertEqual(fl.apply(frames, rig="R15", params=params), out, "not deterministic")
        # No r15_joints side leaks into the other side.
        out = fl.apply(frames, rig="R15", params={"targets": [{"foot": "left", "t0": 0.0, "t1": 1.0, "pos": [-0.3516, 0.0645, 0.25]}]})
        self.assertNotIn("RightUpperLeg", out[-1]["r15_joints"])

    def test_no_lock_window_returns_unmodified_copy(self):
        for rig, frames in (("R6", _r6_track(5)), ("R15", _r15_track(5))):
            before = copy.deepcopy(frames)
            out = fl.apply(frames, rig=rig, params={"targets": [{"foot": "left", "t0": 10.0, "t1": 11.0}]})
            self.assertEqual(out, frames)
            self.assertIsNot(out, frames)
            self.assertIsNot(out[0], frames[0])
            self.assertEqual(frames, before)
            self.assertEqual(fl.apply(frames, rig=rig, params={"targets": []}), frames)

    def test_unreachable_targets_clamp_without_nan(self):
        # R6: fixed-length leg points along hip->target ray, sole on the radius-2 sphere.
        far = [100.0, -80.0, 60.0]
        f6 = {"t": 0.0, "root": [0.0, 0.0, 0.0, 0.0], "joints": {"Torso": [0.0, 0.0, 0.0]}}
        o6 = fl.apply([f6], rig="R6", params={"targets": [{"foot": "left", "t0": -1.0, "t1": 1.0, "pos": far}]})[0]
        self.assertTrue(_all_finite(o6["joints"]))
        p6 = fl.foot_position(o6, "left", "R6")
        self.assertTrue(all(math.isfinite(x) for x in p6))
        hip = [-0.5, 0.0, 2.0]
        self.assertAlmostEqual(_dist(p6, hip), 2.0, places=6)
        ray = [far[i] - hip[i] for i in range(3)]
        leg = [p6[i] - hip[i] for i in range(3)]
        cr = fl._cross(leg, ray)
        self.assertLess(fl._len(cr), 1e-6, "R6 clamped sole must lie on the hip->target ray")

        # R15: flat sole on hip->target ray, ankle at max extension (or max_reach_frac of it).
        a, b, c = fl._r15_lengths(fl.PARAMS)
        for frac in (1.0, 0.9):
            f15 = {"t": 0.0, "root": [0.0, 0.0, 0.0, 0.0], "joints": {}, "r15_joints": {}}
            o15 = fl.apply([f15], rig="R15", params={
                "targets": [{"foot": "left", "t0": -1.0, "t1": 1.0, "pos": far}],
                "max_reach_frac": frac,
            })[0]
            self.assertTrue(_all_finite(o15["r15_joints"]))
            self.assertTrue(_all_finite(o15["joints"]))
            p15 = fl.foot_position(o15, "left", "R15")
            self.assertTrue(all(math.isfinite(x) for x in p15))
            sock = [-0.3516, 0.0645, 1.995]
            ankle = [p15[0], p15[1], p15[2] + c]
            self.assertAlmostEqual(_dist(ankle, sock), (a + b) * frac, places=5)
            ray = [far[i] - sock[i] for i in range(3)]
            sole_vec = [p15[i] - sock[i] for i in range(3)]
            self.assertLess(fl._len(fl._cross(sole_vec, ray)), 1e-5,
                            "R15 clamped flat sole must stay on the hip->target ray")

    def test_blend_eases_in_and_out(self):
        base = {"t": 0.0, "root": [0.0, 0.0, 0.0, 0.0], "joints": {"Left Leg": [0.2, 0.0, 0.0]}}
        frames = []
        for i in range(5):
            fr = copy.deepcopy(base)
            fr["t"] = i * 0.1
            frames.append(fr)
        out = fl.apply(frames, rig="R6", params={
            "blend": 0.1,
            "targets": [{"foot": "left", "t0": 0.0, "t1": 0.4, "pos": [-0.5, 0.0, 0.0]}],
        })
        self.assertEqual(out[0], frames[0], "blend-in endpoint should equal the input pose")
        self.assertEqual(out[-1], frames[-1], "blend-out endpoint should equal the input pose")
        self.assertNotEqual(out[2]["joints"]["Left Leg"], frames[2]["joints"]["Left Leg"])
        self.assertAlmostEqual(out[2]["joints"]["Left Leg"][0], 0.0, places=5)

    def test_empty_short_and_missing_joints_safe(self):
        self.assertEqual(fl.apply([], rig="R6"), [])
        self.assertEqual(fl.apply([], rig="R15"), [])
        self.assertEqual(fl.foot_position(None, "left"), [0.0, 0.0, 0.0])
        self.assertEqual(fl.foot_position({}, "sideways", "R6"), [0.0, 0.0, 0.0])
        params = {"targets": [{"foot": "left", "t0": -100.0, "t1": 100.0, "pos": [0.0, 0.0, 1.0]}]}
        one = [{"t": 0.0, "root": [0.0, 0.0, 0.0, 0.0]}]
        for rig in ("R6", "R15"):
            out = fl.apply(one, rig=rig, params=params)
            self.assertEqual(len(out), 1)
            self.assertTrue(_all_finite(out))
            frames = [{"t": 0.0}, {"root": [1.0, 2.0, 3.0, 0.2]}, {"joints": {}},
                      {"t": 0.1, "root": [0.0, 0.0, 0.0, 0.0], "joints": {}}]
            out = fl.apply(frames, rig=rig, params=params)
            self.assertEqual(len(out), len(frames))
            self.assertTrue(_all_finite(out))
        base = _r6_track(4)
        out = fl.apply(base, rig="R99", params={"targets": [{"foot": "left", "t0": 0.0, "t1": 1.0}]})
        self.assertEqual(out, base)
        self.assertIsNot(out, base)
        bad = {"targets": [{"foot": "up", "t0": 0.0, "t1": 1.0},
                           {"foot": "left", "t0": 1.0, "t1": 1.0},
                           {"foot": "left", "t0": "x", "t1": 1.0},
                           {"foot": "left", "t0": 0.0, "t1": 1.0, "pos": [float("nan"), 0.0, 0.0]}]}
        self.assertEqual(fl.apply(base, rig="R6", params=bad), base)


if __name__ == "__main__":
    unittest.main()

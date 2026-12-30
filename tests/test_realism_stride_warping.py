"""Unit tests for bounce/core/realism/stride_warping.py (feature 06)."""
import copy
import math
import unittest

from bounce.core.realism import stride_warping as sw


FPS = 30.0
AMP = 0.5          # rad swing amplitude
FREQ = 1.6         # cycles/s
BASE = sw.PARAMS["base_speed"]


def make_track(speed, n=61, base=BASE, freq=FREQ, amp=AMP, rig="R6", moving=True, pose_only=False,
               with_r15=None, t0=0.0):
    """Synthetic straight-line gait track: root moves along +y at `speed`; legs swing anti-phase."""
    frames = []
    for i in range(n):
        t = t0 + i / FPS
        y = (speed * t) if moving else 0.0
        if pose_only:
            l = amp * math.sin(0.7)
            r = -l
        else:
            l = amp * math.sin(2.0 * math.pi * freq * t)
            r = -l
        fr = {
            "t": t,
            "root": [0.0, y, 0.0, 0.0],
            "joints": {
                "Torso": [0.05, 0.0, 0.0],
                "Head": [0.0, 0.0, 0.0],
                "Left Arm": [0.1, 0.0, 0.0],
                "Right Arm": [-0.1, 0.0, 0.0],
                "Left Leg": [l, 0.0, 0.0],
                "Right Leg": [r, 0.0, 0.0],
            },
        }
        use_r15 = (rig == "R15") if with_r15 is None else with_r15
        if use_r15:
            knee_l = -min(1.60, 0.14 + max(0.0, l) * 0.85 + max(0.0, -l) * 1.25)
            knee_r = -min(1.60, 0.14 + max(0.0, r) * 0.85 + max(0.0, -r) * 1.25)
            fr["r15_joints"] = {
                "LeftUpperLeg": [l, 0.0, 0.0],
                "LeftLowerLeg": [knee_l, 0.0, 0.0],
                "LeftFoot": [-0.32 * knee_l, 0.0, 0.0],
                "RightUpperLeg": [r, 0.0, 0.0],
                "RightLowerLeg": [knee_r, 0.0, 0.0],
                "RightFoot": [-0.32 * knee_r, 0.0, 0.0],
            }
        frames.append(fr)
    return frames


def leg_xs(frames, rig="R6"):
    ls = [f["joints"]["Left Leg"][0] for f in frames]
    rs = [f["joints"]["Right Leg"][0] for f in frames]
    return ls, rs


def rms(vals):
    return math.sqrt(sum(v * v for v in vals) / len(vals))


def zero_crossings(vals):
    c = 0
    for a, b in zip(vals, vals[1:]):
        if (a < 0.0 <= b) or (a > 0.0 >= b):
            c += 1
    return c


def uniform_fd(vals, dt=1.0 / FPS):
    out = [0.0] * len(vals)
    for i in range(len(vals)):
        if i == 0:
            out[i] = (vals[1] - vals[0]) / dt
        elif i == len(vals) - 1:
            out[i] = (vals[-1] - vals[-2]) / dt
        else:
            out[i] = (vals[i + 1] - vals[i - 1]) / (2.0 * dt)
    return out


def knee_pred(swing):
    return -min(1.60, 0.14 + max(0.0, swing) * 0.85 + max(0.0, -swing) * 1.25)


class TestStrideWarping(unittest.TestCase):
    def test_contract_metadata(self):
        self.assertEqual(sw.NAME, "stride-warping")
        self.assertTrue(sw.TITLE)
        self.assertEqual(sw.RIGS, ("R6", "R15"))
        for k in ("base_speed", "stride_gain_amp", "stride_gain_freq",
                  "max_amp_scale", "max_freq_scale", "fps"):
            self.assertIn(k, sw.PARAMS)
        self.assertAlmostEqual(sw.STUD_M, 0.28)
        self.assertAlmostEqual(sw.SOURCE_SPEED_SLOW, 4.71 / 0.28)
        self.assertAlmostEqual(sw.SOURCE_SPEED_FAST, 9.77 / 0.28)

    def test_r6_at_base_speed_unchanged(self):
        frames = make_track(BASE, rig="R6")
        out = sw.apply(frames, rig="R6")
        for a, b in zip(frames, out):
            for name in a["joints"]:
                for x, y in zip(a["joints"][name], b["joints"][name]):
                    self.assertAlmostEqual(x, y, places=12)
            self.assertEqual(a["root"], b["root"])

    def test_r6_above_base_amp_and_rate_increase(self):
        base = make_track(BASE)
        fast = make_track(BASE * 1.5)
        out = sw.apply(fast, rig="R6")
        lb, _ = leg_xs(base)
        lf, rf = leg_xs(out)
        # amplitude up
        self.assertGreater(rms(lf), rms(lb) * 1.05)
        # cycle rate up (more zero crossings in same window)
        self.assertGreater(zero_crossings(lf), zero_crossings(lb))
        # root untouched
        for a, b in zip(fast, out):
            self.assertEqual(a["root"], b["root"])

    def test_r6_below_base_shortens(self):
        base = make_track(BASE)
        slow = make_track(BASE * 0.5)
        out = sw.apply(slow, rig="R6")
        lb, _ = leg_xs(base)
        ls, rs = leg_xs(out)
        self.assertLess(rms(ls), rms(lb) * 0.95)
        self.assertLess(zero_crossings(ls), zero_crossings(lb))

    def test_r6_clamped(self):
        params = dict(sw.PARAMS, max_amp_scale=1.25, max_freq_scale=1.15)
        slow_params = dict(sw.PARAMS, base_speed=BASE)
        frames = make_track(BASE * 8.0)
        out = sw.apply(frames, rig="R6", params=params)
        l, r = leg_xs(out)
        peak_in = max(abs(f["joints"]["Left Leg"][0]) for f in frames)
        peak_out = max(abs(x) for x in l)
        # amplitude clamp: no sample exceeds max_amp_scale * input peak (+ small FD quadrature slack)
        self.assertLessEqual(peak_out, peak_in * 1.25 + 0.05)
        # frequency clamp: count sign changes per second is bounded by max_freq_scale * base freq
        duration = frames[-1]["t"] - frames[0]["t"]
        rate_out = (zero_crossings(l) / 2.0) / duration
        rate_in = (zero_crossings([f["joints"]["Left Leg"][0] for f in frames]) / 2.0) / duration
        self.assertLessEqual(rate_out, rate_in * 1.15 + 0.35)
        # and clearly changed vs unclamped expectation
        self.assertGreater(peak_out, peak_in * 1.05)
        self.assertGreater(rate_out, rate_in * 1.02)
        # slow-side gain overridden sanity
        out_slow = sw.apply(make_track(BASE * 0.5), rig="R6", params=slow_params)
        self.assertEqual(len(out_slow), len(frames))

    def test_anti_phase_preserved_r6(self):
        for speed in (BASE * 0.5, BASE, BASE * 1.6, BASE * 3.0):
            out = sw.apply(make_track(speed), rig="R6")
            l, r = leg_xs(out)
            for a, b in zip(l, r):
                self.assertAlmostEqual(a + b, 0.0, places=9)

    def test_zero_motion_and_rest_unchanged(self):
        frames = make_track(0.0, moving=False)
        for f in frames:
            f["joints"]["Left Leg"] = [0.0, 0.0, 0.0]
            f["joints"]["Right Leg"] = [0.0, 0.0, 0.0]
        out = sw.apply(frames, rig="R6")
        self.assertEqual(out, frames)
        # static pose with no root motion also unchanged
        pose = make_track(0.0, moving=False, pose_only=True)
        self.assertEqual(sw.apply(pose, rig="R6"), pose)

    def test_zero_speed_frames_rest_in_moving_track(self):
        # Track that walks then stops: once process is at ratio 0, swing should decay toward rest.
        frames = make_track(BASE, n=90)
        for i, f in enumerate(frames):
            t = i / FPS
            moving = t < 1.2
            f["root"] = [0.0, BASE * min(t, 1.2) if moving else BASE * 1.2, 0.0, 0.0]
            f["joints"]["Left Leg"][0] = AMP * math.sin(2.0 * math.pi * FREQ * t) if moving else 0.0
            f["joints"]["Right Leg"][0] = -f["joints"]["Left Leg"][0]
        out = sw.apply(frames, rig="R6")
        self.assertEqual(len(out), len(frames))

    def test_input_unmutated_and_copy(self):
        frames = make_track(BASE * 1.5)
        snapshot = copy.deepcopy(frames)
        out = sw.apply(frames, rig="R6")
        self.assertEqual(frames, snapshot)
        self.assertIsNot(out, frames)
        self.assertIsNot(out[0], frames[0])
        self.assertIsNot(out[0]["joints"], frames[0]["joints"])
        out[0]["joints"]["Left Leg"][0] = 99.0
        self.assertEqual(frames, snapshot)

    def test_deterministic(self):
        frames = make_track(BASE * 1.4)
        a = sw.apply(frames, rig="R6")
        b = sw.apply(frames, rig="R6")
        self.assertEqual(a, b)

    def test_edge_inputs(self):
        self.assertEqual(sw.apply([]), [])
        one = make_track(BASE, n=1)
        self.assertEqual(sw.apply(one), one)
        two = make_track(BASE, n=2)
        self.assertEqual(sw.apply(two), two)
        # missing joints -> unmodified copy
        no_j = [{"t": i / FPS, "root": [0.0, BASE * i / FPS, 0.0, 0.0]} for i in range(10)]
        self.assertEqual(sw.apply(no_j), no_j)
        # unsupported rig
        frames = make_track(BASE * 2.0)
        self.assertEqual(sw.apply(frames, rig="R99"), frames)
        # missing t falls back to fps
        for f in frames:
            f.pop("t")
        out = sw.apply(frames, rig="R6")
        self.assertEqual(len(out), len(frames))

    def test_r6_preserves_non_swing_channels_and_root(self):
        frames = make_track(BASE * 1.5)
        out = sw.apply(frames, rig="R6")
        for a, b in zip(frames, out):
            self.assertEqual(a["root"], b["root"])
            self.assertEqual(a["joints"]["Torso"], b["joints"]["Torso"])
            self.assertEqual(a["joints"]["Left Leg"][1:], b["joints"]["Left Leg"][1:])
            self.assertEqual(a["joints"]["Right Leg"][1:], b["joints"]["Right Leg"][1:])
            self.assertEqual(a["joints"]["Left Arm"], b["joints"]["Left Arm"])

    def test_r15_at_base_speed_unchanged(self):
        frames = make_track(BASE, rig="R15")
        out = sw.apply(frames, rig="R15")
        for a, b in zip(frames, out):
            self.assertEqual(a["root"], b["root"])
            for name in a["joints"]:
                for x, y in zip(a["joints"][name], b["joints"][name]):
                    self.assertAlmostEqual(x, y, places=9)
            for name in a["r15_joints"]:
                for x, y in zip(a["r15_joints"][name], b["r15_joints"][name]):
                    self.assertAlmostEqual(x, y, places=9)

    def test_r15_upper_leg_and_knees_consistent(self):
        frames = make_track(BASE * 1.5, rig="R15")
        out = sw.apply(frames, rig="R15")
        for a, b in zip(frames, out):
            for side in ("Left", "Right"):
                self.assertAlmostEqual(a["joints"][side + " Leg"][0], a["r15_joints"][side + "UpperLeg"][0])
            for side in ("Left", "Right"):
                old_sw = a["joints"][side + " Leg"][0]
                new_sw = b["joints"][side + " Leg"][0]
                dsw = new_sw - old_sw
                # upper leg follows the semantic leg delta exactly
                self.assertAlmostEqual(
                    b["r15_joints"][side + "UpperLeg"][0],
                    a["r15_joints"][side + "UpperLeg"][0] + dsw, places=9)
                self.assertAlmostEqual(b["r15_joints"][side + "UpperLeg"][0], new_sw, places=9)
                # knee follows the renderer's procedural bend delta (clamped to [-1.6, 0])
                kp = lambda s: -min(1.60, 0.14 + max(0.0, s) * 0.85 + max(0.0, -s) * 1.25)
                dk = kp(new_sw) - kp(old_sw)
                want_k = max(-1.60, min(0.0, a["r15_joints"][side + "LowerLeg"][0] + dk))
                self.assertAlmostEqual(b["r15_joints"][side + "LowerLeg"][0], want_k, places=9)
                self.assertLessEqual(b["r15_joints"][side + "LowerLeg"][0], 0.0)
                self.assertGreaterEqual(b["r15_joints"][side + "LowerLeg"][0], -1.60)
                self.assertAlmostEqual(
                    b["r15_joints"][side + "Foot"][0],
                    a["r15_joints"][side + "Foot"][0] - 0.32 * dk, places=9)
            self.assertEqual(a["root"], b["root"])
        l, r = leg_xs(out)
        for x, y in zip(l, r):
            self.assertAlmostEqual(x + y, 0.0, places=9)

    def test_r15_works_without_r15_joints(self):
        frames = make_track(BASE * 1.5, rig="R15", with_r15=False)
        out = sw.apply(frames, rig="R15")
        self.assertEqual(len(out), len(frames))
        l, r = leg_xs(out)
        self.assertGreater(rms(l), rms([f["joints"]["Left Leg"][0] for f in frames]))

    def test_params_override_gain_zero(self):
        frames = make_track(BASE * 1.5)
        base = make_track(BASE)
        out = sw.apply(frames, rig="R6", params={"stride_gain_amp": 0.0, "stride_gain_freq": 0.0})
        for a, b in zip(frames, out):
            self.assertAlmostEqual(a["joints"]["Left Leg"][0], b["joints"]["Left Leg"][0], places=12)
        self.assertEqual(len(base), len(frames))

    def test_nonuniform_times_and_xy_speed(self):
        # Root moving diagonally at BASE => speed BASE, same as base straight track
        frames = make_track(BASE)
        for f in frames:
            y = f["root"][1] / math.sqrt(2.0)
            f["root"] = [y, y, 0.0, 0.0]
        out = sw.apply(frames, rig="R6")
        for a, b in zip(frames, out):
            self.assertAlmostEqual(a["joints"]["Left Leg"][0], b["joints"]["Left Leg"][0], places=9)

    def test_source_prompt_speed_range(self):
        # Source: 4.71 -> 9.77 m/s (16.82 -> 34.89 studs/s); stride 2.89 -> 4.2 m, cadence 1.6 -> 2.3/s.
        frames = make_track(sw.SOURCE_SPEED_FAST, n=121)
        out = sw.apply(frames, rig="R6", params={"base_speed": sw.SOURCE_SPEED_SLOW})
        lin = [f["joints"]["Left Leg"][0] for f in frames]
        lout, _ = leg_xs(out)
        amp_ratio = rms(lout) / rms(lin)
        freq_in = rms(uniform_fd(lin)) / rms(lin)
        freq_out = rms(uniform_fd(lout)) / rms(lout)
        freq_ratio = freq_out / freq_in
        self.assertAlmostEqual(amp_ratio, 4.2 / 2.89, delta=0.025)
        self.assertAlmostEqual(freq_ratio, 2.3 / 1.6, delta=0.025)
        # Default gains 0.5/0.5 give sqrt(34.89/16.82) ~= 1.44 for both channels.
        self.assertAlmostEqual(amp_ratio, math.sqrt(sw.SOURCE_SPEED_FAST / sw.SOURCE_SPEED_SLOW), delta=0.03)
        self.assertAlmostEqual(freq_ratio, math.sqrt(sw.SOURCE_SPEED_FAST / sw.SOURCE_SPEED_SLOW), delta=0.03)

    def test_zero_speed_frames_rest_even_with_zero_gains(self):
        frames = make_track(BASE, n=90)
        for i, f in enumerate(frames):
            t = i / FPS
            f["root"][1] = BASE * min(t, 1.0)  # root stops at 1.0 s, legs keep swinging
        out = sw.apply(frames, rig="R6", params={"stride_gain_amp": 0.0, "stride_gain_freq": 0.0})
        for a, b in zip(frames[:20], out[:20]):  # moving at base speed: identity
            self.assertAlmostEqual(a["joints"]["Left Leg"][0], b["joints"]["Left Leg"][0], places=12)
        for b in out[-20:]:  # stopped (past 2-frame FD boundary): rest pose, no whirring legs
            self.assertEqual(b["joints"]["Left Leg"][0], 0.0)
            self.assertEqual(b["joints"]["Right Leg"][0], 0.0)

    def test_missing_single_leg_joint_or_root_returns_unmodified_copy(self):
        frames = make_track(BASE * 1.5)
        for f in frames:
            del f["joints"]["Right Leg"]
        snapshot = copy.deepcopy(frames)
        out = sw.apply(frames, rig="R6")
        self.assertEqual(out, snapshot)
        self.assertIsNot(out, frames)
        self.assertEqual(frames, snapshot)

        frames = make_track(BASE * 1.5)
        frames[10].pop("root")
        snapshot = copy.deepcopy(frames)
        out = sw.apply(frames, rig="R6")
        self.assertEqual(out, snapshot)
        self.assertEqual(frames, snapshot)

    def test_malformed_params_fall_back_safely(self):
        frames = make_track(BASE * 1.5)
        good = sw.apply(frames, rig="R6")
        weird = sw.apply(frames, rig="R6", params={
            "base_speed": float("nan"),
            "stride_gain_amp": "bad",
            "stride_gain_freq": None,
            "max_amp_scale": float("inf"),
            "max_freq_scale": float("-inf"),
            "fps": -5.0,
        })
        self.assertEqual(weird, good)
        for f in weird:
            for name in ("Left Leg", "Right Leg"):
                self.assertTrue(all(math.isfinite(v) for v in f["joints"][name]))

    def test_genuinely_nonuniform_times_at_base_speed(self):
        frames = []
        t = 0.0
        for i in range(40):
            if i:
                t += 0.02 if i % 2 else 0.05
            l = AMP * math.sin(2.0 * math.pi * FREQ * t)
            frames.append({
                "t": t,
                "root": [0.0, BASE * t, 0.0, 0.0],
                "joints": {"Left Leg": [l, 0.0, 0.0], "Right Leg": [-l, 0.0, 0.0]},
            })
        out = sw.apply(frames, rig="R6")
        for a, b in zip(frames, out):
            self.assertAlmostEqual(a["joints"]["Left Leg"][0], b["joints"]["Left Leg"][0], places=9)
            self.assertAlmostEqual(a["joints"]["Right Leg"][0], b["joints"]["Right Leg"][0], places=9)

    def test_r15_knee_clamp_foot_tracks_actual_knee_delta(self):
        frames = make_track(BASE * 1.5, rig="R15", n=61)
        for f in frames:
            f["r15_joints"]["LeftLowerLeg"] = [-1.55, 0.0, 0.0]  # explicit override near the -1.60 clamp
            f["r15_joints"]["LeftFoot"] = [-0.32 * -1.55, 0.0, 0.0]
        snapshot = copy.deepcopy(frames)
        out = sw.apply(frames, rig="R15")
        self.assertEqual(frames, snapshot)
        clamped = False
        for a, b in zip(frames, out):
            old_sw = a["joints"]["Left Leg"][0]
            new_sw = b["joints"]["Left Leg"][0]
            dk = knee_pred(new_sw) - knee_pred(old_sw)
            want_k = max(-1.60, min(0.0, -1.55 + dk))
            if want_k != -1.55 + dk:
                clamped = True
            self.assertAlmostEqual(b["r15_joints"]["LeftLowerLeg"][0], want_k, places=9)
            self.assertLessEqual(b["r15_joints"]["LeftLowerLeg"][0], 0.0)
            self.assertGreaterEqual(b["r15_joints"]["LeftLowerLeg"][0], -1.60)
            actual_dk = want_k - (-1.55)
            self.assertAlmostEqual(
                b["r15_joints"]["LeftFoot"][0],
                a["r15_joints"]["LeftFoot"][0] - 0.32 * actual_dk, places=9)
        self.assertTrue(clamped)

    def test_r15_missing_or_malformed_bones_skipped(self):
        frames = make_track(BASE * 1.5, rig="R15", n=31)
        for f in frames:
            del f["r15_joints"]["LeftUpperLeg"]
            del f["r15_joints"]["LeftLowerLeg"]
            f["r15_joints"]["RightFoot"] = ["bad", 0.0, 0.0]
        snapshot = copy.deepcopy(frames)
        out = sw.apply(frames, rig="R15")
        self.assertEqual(frames, snapshot)
        l, r = leg_xs(out)
        self.assertGreater(rms(l), rms([f["joints"]["Left Leg"][0] for f in frames]))
        self.assertGreater(rms(r), rms([f["joints"]["Right Leg"][0] for f in frames]))


if __name__ == "__main__":
    unittest.main()

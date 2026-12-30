import copy
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from bounce.core.realism import kinetic_chain as kc

R6_JOINTS = ["Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg"]
R15_JOINTS = ["LowerTorso", "UpperTorso", "Head", "LeftUpperArm", "LeftLowerArm", "LeftHand",
              "RightUpperArm", "RightLowerArm", "RightHand", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
              "RightUpperLeg", "RightLowerLeg", "RightFoot"]
EPS = 1e-9


def make_frames(rig="R6", n=80, fps=24.0, t0=0.0, offset=0.0, with_r15=True):
    frames = []
    for i in range(n):
        fr = {"t": t0 + i / fps, "root": [0.0, 0.0, 0.0, 0.0],
              "joints": {j: [offset, offset, offset] for j in R6_JOINTS}}
        if rig == "R15" and with_r15:
            fr["r15_joints"] = {j: [offset, offset, offset] for j in R15_JOINTS}
        frames.append(fr)
    return frames


def jmap(rig):
    return "r15_joints" if rig == "R15" else "joints"


def onset(frames, rig, bone, baseline=0.0):
    key = jmap(rig)
    for i, fr in enumerate(frames):
        if max(abs(fr[key][bone][c] - baseline) for c in range(3)) > EPS:
            return i
    return None


def deviations(frames, rig, bone, baseline=0.0):
    key = jmap(rig)
    return [max(abs(fr[key][bone][c] - baseline) for c in range(3)) for fr in frames]


def peak(frames, rig, bone, baseline=0.0):
    vals = deviations(frames, rig, bone, baseline)
    return vals.index(max(vals)), max(vals)


class TestMetadata(unittest.TestCase):
    def test_contract_fields(self):
        self.assertEqual(kc.NAME, "kinetic-chain")
        self.assertTrue(kc.TITLE)
        self.assertEqual(tuple(kc.RIGS), ("R6", "R15"))
        self.assertIn("chains", kc.PARAMS)
        self.assertTrue(callable(kc.apply))


class TestKineticChain(unittest.TestCase):
    def test_no_chains_unchanged_copy(self):
        for rig in ("R6", "R15"):
            frames = make_frames(rig, n=20)
            snap = copy.deepcopy(frames)
            for params in (None, {}, {"chains": []}, {"chains": ()}):
                out = kc.apply(frames, rig, params)
                self.assertEqual(out, frames)
                self.assertIsNot(out, frames)
                self.assertEqual(frames, snap)

    def test_empty_and_single_frame(self):
        self.assertEqual(kc.apply([], "R6"), [])
        self.assertEqual(kc.apply([], "R15", {"chains": [{"t": 0.0}]}), [])
        one = make_frames("R6", n=1)
        snap = copy.deepcopy(one)
        out = kc.apply(one, "R6", {"chains": [{"t": 0.0, "kind": "strike"}]})
        self.assertEqual(out, one)
        self.assertEqual(one, snap)

    def test_r6_strike_onset_order_and_shape(self):
        frames = make_frames("R6", n=72)
        res = kc.apply(frames, "R6", {"chains": [{"t": 0.25, "kind": "strike", "side": "right"}]})
        # R6 chain: Left Leg (opposite) -> Torso -> Left Arm (counter) -> Right Arm -> Head
        o_leg = onset(res, "R6", "Left Leg")
        o_tor = onset(res, "R6", "Torso")
        o_carm = onset(res, "R6", "Left Arm")
        o_arm = onset(res, "R6", "Right Arm")
        o_head = onset(res, "R6", "Head")
        self.assertIsNotNone(o_arm)
        self.assertTrue(o_leg < o_tor < o_arm <= o_head, (o_leg, o_tor, o_arm, o_head))
        self.assertTrue(o_tor < o_carm < o_arm, (o_tor, o_carm, o_arm))
        p_leg, _ = peak(res, "R6", "Left Leg")
        p_arm, _ = peak(res, "R6", "Right Arm")
        self.assertGreater(p_leg, o_leg)
        self.assertGreater(p_arm, o_arm)
        # last frame of the whole chain: 0.25 + 4/24 + 6/24 = 0.6667; frames after it are at baseline
        for fr in res:
            if fr["t"] >= 0.25 + 4 / 24.0 + 6 / 24.0:
                for bone in R6_JOINTS:
                    self.assertEqual(fr["joints"][bone], [0.0, 0.0, 0.0])
        self.assertGreater(max(deviations(res, "R6", "Right Arm")), 0.1)
        # untouched joint (Left Arm direction is counter: negative swing)
        p_carm = peak(res, "R6", "Left Arm")[0]
        self.assertLess(res[p_carm]["joints"]["Left Arm"][0], 0.0)

    def test_r15_strike_onset_order(self):
        frames = make_frames("R15", n=96, offset=0.3)
        res = kc.apply(frames, "R15", {"chains": [{"t": 0.25, "kind": "strike", "side": "left"}]})
        key = "r15_joints"
        # acting = left, opposite = right (ground reaction starts at RightFoot, ends at LeftHand)
        order = ["RightFoot", "RightLowerLeg", "RightUpperLeg", "LowerTorso", "UpperTorso",
                 "RightUpperArm", "Head", "LeftUpperArm", "LeftLowerArm", "LeftHand"]
        idx = [onset(res, "R15", b, 0.3) for b in order]
        self.assertTrue(all(i is not None for i in idx), idx)
        self.assertEqual(idx, sorted(idx))
        self.assertEqual(len(set(idx)), len(idx), idx)  # 1-frame delay at 24 fps -> strictly increasing
        self.assertLess(idx[2], idx[3])  # leg before hip/torso
        self.assertLess(idx[4], idx[7])  # torso before shoulder
        self.assertLess(idx[7], idx[8])
        self.assertLess(idx[8], idx[9])  # forearm before hand
        # acting-side leg and opposite hand never move
        for fr in res:
            self.assertEqual(fr[key]["LeftUpperLeg"], [0.3, 0.3, 0.3])
            self.assertEqual(fr[key]["RightHand"], [0.3, 0.3, 0.3])
        # peaks after onset and returns to baseline by the end (last start 0.25+9/24, + 6/24)
        end_t = 0.25 + 9 / 24.0 + 6 / 24.0
        for b in ("RightFoot", "LeftUpperArm", "LeftLowerArm", "LeftHand"):
            pb, pv = peak(res, "R15", b, 0.3)
            self.assertGreater(pb, onset(res, "R15", b, 0.3))
            self.assertGreater(pv, 0.0)
            for fr in res:
                if fr["t"] >= end_t:
                    for c in range(3):
                        self.assertAlmostEqual(fr[key][b][c], 0.3, places=12)
        # wrist snap direction on R15 LeftHand: +x
        ph, _ = peak(res, "R15", "LeftHand", 0.3)
        self.assertGreater(res[ph][key]["LeftHand"][0], 0.3)

    def test_r15_throw_and_reach(self):
        for kind in ("throw", "reach"):
            frames = make_frames("R15", n=110)
            res = kc.apply(frames, "R15", {"chains": [{"t": 0.25, "kind": kind, "side": "right"}]})
            key = "r15_joints"
            lead = "Right" if kind == "reach" else "Left"
            chain = [lead + "Foot", lead + "LowerLeg", lead + "UpperLeg", "LowerTorso", "UpperTorso",
                     "LeftUpperArm", "Head", "RightUpperArm", "RightLowerArm", "RightHand"]
            idx = [onset(res, "R15", b) for b in chain]
            self.assertTrue(all(i is not None for i in idx), (kind, idx))
            self.assertEqual(idx, sorted(idx))
            self.assertLess(idx[-2], idx[-1])  # forearm before hand
            self.assertEqual(onset(res, "R15", lead + "UpperLeg"), idx[2])
            other_foot = ("Left" if kind == "reach" else "Right") + "Foot"
            self.assertIsNone(onset(res, "R15", other_foot))
            self.assertIsNone(onset(res, "R15", "LeftHand"))
            end_t = 0.25 + 9 / 24.0 + 6 / 24.0
            for fr in res:
                if fr["t"] >= end_t:
                    for b in R15_JOINTS:
                        self.assertEqual(fr[key][b], [0.0, 0.0, 0.0])

    def test_step_schedules(self):
        # R15 step side left: LeftFoot -> ... -> Right arm swing (opposite) -> Head; acting arm untouched
        frames = make_frames("R15", n=96)
        res = kc.apply(frames, "R15", {"chains": [{"t": 0.25, "kind": "step", "side": "left"}]})
        order = ["LeftFoot", "LeftLowerLeg", "LeftUpperLeg", "LowerTorso", "UpperTorso",
                 "RightUpperArm", "RightLowerArm", "RightHand", "Head"]
        idx = [onset(res, "R15", b) for b in order]
        self.assertTrue(all(i is not None for i in idx), idx)
        self.assertEqual(idx, sorted(idx))
        for fr in res:
            self.assertEqual(fr["r15_joints"]["LeftUpperArm"], [0.0, 0.0, 0.0])
        pr, _ = peak(res, "R15", "RightUpperArm")
        self.assertGreater(res[pr]["r15_joints"]["RightUpperArm"][0], 0.0)  # opposite arm swings forward
        # R6 step side right: Right Leg -> Torso -> Left Arm (opposite, forward) -> Right Arm (counter, back) -> Head
        frames = make_frames("R6", n=72)
        res = kc.apply(frames, "R6", {"chains": [{"t": 0.25, "kind": "step", "side": "right"}]})
        o = [onset(res, "R6", b) for b in ("Right Leg", "Torso", "Left Arm", "Right Arm", "Head")]
        self.assertTrue(all(i is not None for i in o), o)
        self.assertTrue(o[0] < o[1] < o[2] < o[3] <= o[4], o)
        pl, _ = peak(res, "R6", "Left Arm")
        pr, _ = peak(res, "R6", "Right Arm")
        self.assertGreater(res[pl]["joints"]["Left Arm"][0], 0.0)
        self.assertLess(res[pr]["joints"]["Right Arm"][0], 0.0)
        self.assertIsNone(onset(res, "R6", "Left Leg"))

    def test_strength_and_amplitude_scale(self):
        frames = make_frames("R15", n=96)
        a = kc.apply(frames, "R15", {"chains": [{"t": 0.25, "kind": "strike", "side": "right", "strength": 0.5}]})
        b = kc.apply(frames, "R15", {"chains": [{"t": 0.25, "kind": "strike", "side": "right", "strength": 1.0}]})
        _, pa = peak(a, "R15", "RightHand")
        _, pb = peak(b, "R15", "RightHand")
        self.assertGreater(pa, 0.0)
        self.assertAlmostEqual(pb / pa, 2.0, places=9)
        c = kc.apply(frames, "R15", {"chains": [{"t": 0.25, "kind": "strike", "side": "right", "amplitude_scale": 2.0}]})
        _, pc = peak(c, "R15", "RightHand")
        self.assertAlmostEqual(pc / pb, 2.0, places=9)
        # R6 strength scaling (keep below the clamp)
        f6 = make_frames("R6", n=72)
        a6 = kc.apply(f6, "R6", {"chains": [{"t": 0.25, "kind": "strike", "side": "right", "strength": 0.4}]})
        b6 = kc.apply(f6, "R6", {"chains": [{"t": 0.25, "kind": "strike", "side": "right", "strength": 0.8}]})
        self.assertAlmostEqual(peak(b6, "R6", "Right Arm")[1] / peak(a6, "R6", "Right Arm")[1], 2.0, places=9)

    def test_clamp_applies_to_added_offset_only(self):
        frames = make_frames("R15", n=96, offset=0.4)
        res = kc.apply(frames, "R15", {"chains": [{"t": 0.25, "kind": "throw", "side": "right", "strength": 10.0}]})
        max_delta = 0.0
        for fr in res:
            for b in R15_JOINTS:
                for c in range(3):
                    d = abs(fr["r15_joints"][b][c] - 0.4)
                    max_delta = max(max_delta, d)
                    self.assertLessEqual(d, kc.PARAMS["max_rad"] + 1e-9)
        self.assertAlmostEqual(max_delta, kc.PARAMS["max_rad"], places=9)
        # authored baseline above max_rad is preserved when the chain is inactive
        big = make_frames("R15", n=96, t0=2.0, offset=3.0)
        res_big = kc.apply(big, "R15", {"chains": [{"t": 0.25, "kind": "strike"}]})
        self.assertEqual(res_big, big)
        # active frame keeps the authored 3.0 rad and adds at most max_rad
        res2 = kc.apply(make_frames("R15", n=96, offset=3.0), "R15",
                        {"chains": [{"t": 0.25, "kind": "throw", "side": "right", "strength": 10.0}]})
        for fr in res2:
            for b in R15_JOINTS:
                for c in range(3):
                    self.assertLessEqual(abs(fr["r15_joints"][b][c] - 3.0), kc.PARAMS["max_rad"] + 1e-9)

    def test_smooth_pulse_boundaries(self):
        frames = make_frames("R6", n=40)
        res = kc.apply(frames, "R6", {"chains": [{"t": 0.25, "kind": "strike", "side": "right"}]})
        # Left Leg: start frame 6 (0.25 s), duration 6 frames -> end frame 12; zero at both and outside
        for k in (0, 5, 6, 12, 13, 20, 39):
            self.assertEqual(res[k]["joints"]["Left Leg"], [0.0, 0.0, 0.0], k)
        self.assertGreater(deviations(res, "R6", "Left Leg")[7], 0.0)
        p_leg, _ = peak(res, "R6", "Left Leg")
        self.assertIn(p_leg, (8, 9))
        # Right Arm (idx 3): start frame 9, end frame 15
        for k in (8, 9, 15, 16):
            self.assertEqual(res[k]["joints"]["Right Arm"], [0.0, 0.0, 0.0], k)
        self.assertGreater(deviations(res, "R6", "Right Arm")[10], 0.0)
        # Head (idx 4): end frame 16
        self.assertGreater(deviations(res, "R6", "Head")[15], 0.0)
        self.assertLess(max(abs(v) for v in res[16]["joints"]["Head"]), 1e-12)  # float-tiny at the exact end
        self.assertEqual(res[17]["joints"]["Head"], [0.0, 0.0, 0.0])

    def test_chain_outside_or_short_track_safe(self):
        frames = make_frames("R6", n=24)
        snap = copy.deepcopy(frames)
        for t in (50.0, -50.0):
            out = kc.apply(frames, "R6", {"chains": [{"t": t, "kind": "strike", "side": "right"}]})
            self.assertEqual(out, frames)
        # 3-frame track, chain starts at 0.25 s (frame 6): no frame is active
        short = make_frames("R15", n=3)
        out = kc.apply(short, "R15", {"chains": [{"t": 0.25, "kind": "step", "side": "left"}]})
        self.assertEqual(out, short)
        self.assertEqual(frames, snap)

    def test_missing_joints_and_rig_safety(self):
        # unknown rig -> unchanged copy
        frames = make_frames("R6", n=24)
        self.assertEqual(kc.apply(frames, "R99", {"chains": [{"t": 0.25}]}), frames)
        # unknown kind / bad entries / zero duration -> unchanged
        for chains in (["bad", None, 5, {"t": 0.25, "kind": "nope"}, {"t": 0.25, "duration_frames": 0},
                        {"t": 0.25, "strength": 0.0}, "not-a-list"]):
            self.assertEqual(kc.apply(frames, "R6", {"chains": chains}), frames)
        # R15 frames without r15_joints are skipped, not invented
        no_r15 = make_frames("R15", n=48, with_r15=False)
        self.assertEqual(kc.apply(no_r15, "R15", {"chains": [{"t": 0.25, "kind": "strike"}]}), no_r15)
        # R6 frame with empty joints / None joints does not raise; active frames fill from [0,0,0]
        odd = make_frames("R6", n=24)
        odd[0]["joints"] = {}
        odd[1]["joints"] = None
        odd[10].pop("joints")
        res = kc.apply(odd, "R6", {"chains": [{"t": 0.25, "kind": "strike", "side": "right"}]})
        self.assertEqual(res[0]["joints"], {})
        self.assertIsNone(res[1]["joints"])
        self.assertNotIn("joints", res[10])
        self.assertEqual(res[6]["joints"]["Left Leg"], [0.0, 0.0, 0.0])  # before onset stays untouched
        self.assertGreater(res[7]["joints"]["Left Leg"][0], 0.0)
        # active frame with an empty joints dict fills missing joints from [0, 0, 0]
        odd2 = make_frames("R6", n=24)
        odd2[8]["joints"] = {}
        res2 = kc.apply(odd2, "R6", {"chains": [{"t": 0.25, "kind": "strike", "side": "right"}]})
        self.assertGreater(res2[8]["joints"]["Left Leg"][0], 0.0)
        self.assertNotIn("Head", res2[8]["joints"])  # Head starts later (idx 4), not yet active at frame 8
        # R15 partial r15_joints: only present keys are edited; missing ones default from zeros
        part = make_frames("R15", n=48)
        for fr in part:
            fr["r15_joints"] = {"LeftFoot": [0.1, 0.0, 0.0]}
        res = kc.apply(part, "R15", {"chains": [{"t": 0.25, "kind": "strike", "side": "right"}]})
        self.assertEqual(res[6]["r15_joints"], {"LeftFoot": [0.1, 0.0, 0.0]})
        self.assertNotAlmostEqual(res[7]["r15_joints"]["LeftFoot"][0], 0.1)
        active = [fr for fr in res
                  if "RightHand" in fr["r15_joints"] and max(abs(v) for v in fr["r15_joints"]["RightHand"]) > 0]
        self.assertTrue(active)
        # malformed chain dicts fall back to defaults without raising
        res = kc.apply(frames, "R6", {"chains": [{"t": "bad", "kind": "strike", "side": "up", "strength": "x",
                                                  "delay_frames": None, "duration_frames": "?", "amplitude_scale": None}]})
        self.assertEqual(len(res), len(frames))

    def test_input_unmutated_and_deterministic(self):
        for rig in ("R6", "R15"):
            frames = make_frames(rig, n=96)
            snap = copy.deepcopy(frames)
            params = {"chains": [
                {"t": 0.2, "kind": "strike", "side": "right", "strength": 0.8},
                {"t": 1.2, "kind": "step", "side": "left", "delay_frames": 0.5, "duration_frames": 8},
            ]}
            out1 = kc.apply(frames, rig, params)
            out2 = kc.apply(frames, rig, params)
            self.assertEqual(frames, snap)
            self.assertEqual(out1, out2)
            self.assertIsNot(out1, frames)
            self.assertIsNot(out1[0], frames[0])
            self.assertNotEqual(out1, frames)
            out1[0]["root"][0] = 99.0
            out1[30][jmap(rig)]["LeftFoot" if rig == "R15" else "Left Leg"][0] = 99.0
            self.assertEqual(frames, snap)
            # a fresh copy of the original input gives the same result (no state carried between calls)
            self.assertEqual(kc.apply(copy.deepcopy(frames), rig, params), out2)

    def test_fps_inference_and_override(self):
        # 12 fps track: 1-frame delay = 1/12 s, t=0.25 -> leg onset frame 4, torso 5, arm 7
        frames12 = make_frames("R6", n=48, fps=12.0)
        p = {"chains": [{"t": 0.25, "kind": "strike", "side": "right"}]}
        res = kc.apply(frames12, "R6", p)
        self.assertEqual(onset(res, "R6", "Left Leg"), 4)
        self.assertEqual(onset(res, "R6", "Torso"), 5)
        self.assertEqual(onset(res, "R6", "Right Arm"), 7)
        # same timestamps but explicit fps=24 halves the delay (1 frame = 1/24 s)
        res24 = kc.apply(frames12, "R6", dict(p, fps=24.0))
        self.assertEqual(onset(res24, "R6", "Left Leg"), 4)
        self.assertEqual(onset(res24, "R6", "Torso"), 4)
        self.assertEqual(onset(res24, "R6", "Right Arm"), 5)  # start 0.25 + 3/24 = 0.375 -> first > is frame 5
        # fallback 24 when frames have no usable spacing
        no_t = [{"joints": {"Torso": [0.0, 0.0, 0.0]}} for _ in range(2)]
        self.assertEqual(len(kc.apply(no_t, "R6", p)), 2)

    def test_chain_on_non_default_frame_times(self):
        frames = make_frames("R15", n=60, t0=1.0)
        res = kc.apply(frames, "R15", {"chains": [{"t": 1.25, "kind": "reach", "side": "left"}]})
        o_foot = onset(res, "R15", "LeftFoot")
        self.assertIsNotNone(o_foot)
        # frame 6 is t=1.25 (start, zero); first deviation at frame 7
        self.assertEqual(o_foot, 7)


class TestSpecTimingAndHitstop(unittest.TestCase):
    def test_r15_spec_strike_peaks_before_hit(self):
        frames = make_frames("R15", n=300, fps=100.0)
        hit = 1.5
        res = kc.apply(frames, "R15", {"chains": [
            {"hit_t": hit, "kind": "strike", "side": "right", "t": 0.0, "delay_frames": 4.0}]})
        expected = {
            "LeftFoot": -0.22, "LeftLowerLeg": -0.19, "LeftUpperLeg": -0.16,
            "LowerTorso": -0.148, "UpperTorso": -0.132, "LeftUpperArm": -0.122,
            "Head": -0.115, "RightUpperArm": -0.11, "RightLowerArm": -0.06, "RightHand": -0.04,
        }
        got = {}
        for bone, off in expected.items():
            idx, val = peak(res, "R15", bone)
            self.assertGreater(val, 0.0, bone)
            t_peak = res[idx]["t"]
            self.assertAlmostEqual(t_peak, hit + off, delta=0.0101, msg=bone)
            got[bone] = t_peak
        # timing order: foot -> hips -> upper arm -> forearm -> hand (delay_frames ignored in spec mode)
        order = ["LeftFoot", "LeftUpperLeg", "UpperTorso", "RightUpperArm",
                 "RightLowerArm", "RightHand"]
        self.assertEqual([got[b] for b in order], sorted(got[b] for b in order))
        self.assertLess(got["RightHand"], hit)  # last joint peaks before the hit; staff tip would follow

    def test_r6_spec_strike_peaks_and_clamp(self):
        frames = make_frames("R6", n=300, fps=100.0)
        hit = 1.5
        res = kc.apply(frames, "R6", {"chains": [{"hit_t": hit, "kind": "strike", "side": "left"}]})
        expected = {"Right Leg": -0.16, "Torso": -0.132, "Right Arm": -0.122,
                    "Left Arm": -0.11, "Head": -0.095}
        for bone, off in expected.items():
            idx, val = peak(res, "R6", bone)
            self.assertGreater(val, 0.0, bone)
            self.assertAlmostEqual(res[idx]["t"], hit + off, delta=0.0101, msg=bone)
        # R6 has no forearm/hand bones: only the 5 semantic joints are driven
        self.assertEqual(set(R6_JOINTS), set(res[100]["joints"].keys()))

    def test_non_strike_hit_t_keeps_uniform_delay(self):
        frames = make_frames("R15", n=150, fps=100.0)
        res = kc.apply(frames, "R15", {"chains": [
            {"hit_t": 1.0, "kind": "reach", "side": "right", "t": 0.5, "delay_frames": 2.0}]})
        idx, _ = peak(res, "R15", "RightFoot")
        self.assertAlmostEqual(res[idx]["t"], 0.5 + 0.02, delta=0.0101)

    def _ramp_frames(self, rig="R6", n=60, fps=24.0):
        frames = make_frames(rig, n=n, fps=fps)
        for i, fr in enumerate(frames):
            fr["root"] = [i * 0.1, i * 0.2, i * 0.05, i * 0.01]
            for k in fr["joints"]:
                fr["joints"][k] = [i * 0.01, 0.0, 0.0]
            if "r15_joints" in fr:
                for k in fr["r15_joints"]:
                    fr["r15_joints"][k] = [i * 0.01, 0.0, 0.0]
        return frames

    def test_hitstop_holds_hit_pose_and_shifts_follow_through(self):
        for rig in ("R6", "R15"):
            frames = self._ramp_frames(rig, n=60, fps=24.0)
            snap = copy.deepcopy(frames)
            params = {"max_rad": 0.0, "chains": [
                {"hit_t": 1.0, "hitstop": kc.HITSTOP_SEC, "kind": "strike", "side": "right"}]}
            res = kc.apply(frames, rig, params)
            self.assertEqual(frames, snap)
            self.assertEqual(len(res), len(frames))
            self.assertEqual([f["t"] for f in res], [f["t"] for f in frames])
            key = jmap(rig)
            hit_idx = 24  # t = 1.0
            hit_pose = frames[hit_idx]
            # frames inside [1.0, 1.085): 1.0, 25/24=1.0417, 26/24=1.0833 hold the hit pose
            for i in (hit_idx, 25, 26):
                self.assertEqual(res[i]["root"], hit_pose["root"], (rig, i))
                self.assertEqual(res[i]["joints"], hit_pose["joints"], (rig, i))
                if rig == "R15":
                    self.assertEqual(res[i]["r15_joints"], hit_pose["r15_joints"], (rig, i))
            # before the hit: untouched
            self.assertEqual(res[10], frames[10])
            # after the window: source time = t - 0.085, interpolated between frames
            t = res[30]["t"]
            s = t - kc.HITSTOP_SEC
            k0 = 24  # sample lies between frames 24 (1.0) and 25 (1.0417) for t=30/24
            for i in range(len(frames) - 1):
                if frames[i]["t"] <= s <= frames[i + 1]["t"]:
                    k0 = i
                    break
            w = (s - frames[k0]["t"]) / (frames[k0 + 1]["t"] - frames[k0]["t"])
            base0, base1 = frames[k0]["joints"]["Torso"], frames[k0 + 1]["joints"]["Torso"]
            exp = base0[0] + (base1[0] - base0[0]) * w
            self.assertAlmostEqual(res[30]["joints"]["Torso"][0], exp, places=9)
            self.assertNotAlmostEqual(res[30]["joints"]["Torso"][0],
                                      frames[30]["joints"]["Torso"][0], places=6)
            # deterministic
            self.assertEqual(kc.apply(copy.deepcopy(frames), rig, params), res)
        # input unmutated on R15 too
        f15 = self._ramp_frames("R15", n=60)
        snap = copy.deepcopy(f15)
        kc.apply(f15, "R15", {"max_rad": 0.0, "chains": [{"hit_t": 1.0, "hitstop": 0.085}]})
        self.assertEqual(f15, snap)

    def test_hitstop_requires_hit_t_and_merges_windows(self):
        frames = self._ramp_frames("R6", n=60)
        base = kc.apply(frames, "R6", {"max_rad": 0.0, "chains": [{"t": 0.2, "kind": "strike"}]})
        # hitstop without hit_t is ignored
        out = kc.apply(frames, "R6", {"max_rad": 0.0,
                                      "chains": [{"t": 0.2, "kind": "strike", "hitstop": 0.085}]})
        self.assertEqual(out, base)
        # invalid / non-positive hitstop is ignored
        for bad in (0.0, -0.5, "x"):
            out = kc.apply(frames, "R6", {"max_rad": 0.0, "chains": [
                {"hit_t": 1.0, "hitstop": bad, "kind": "strike"}]})
            self.assertEqual(out, kc.apply(frames, "R6", {"max_rad": 0.0, "chains": [{"kind": "strike"}]}))
        # overlapping windows [1.0, 1.085) and [1.04, 1.125) merge to a single hold at frame 24
        merged = kc.apply(frames, "R6", {"max_rad": 0.0, "chains": [
            {"hit_t": 1.0, "hitstop": 0.085, "kind": "strike"},
            {"hit_t": 1.04, "hitstop": 0.085, "kind": "strike"}]})
        self.assertEqual(merged[24]["root"], frames[24]["root"])
        self.assertEqual(merged[25]["root"], frames[24]["root"])
        self.assertEqual(merged[26]["root"], frames[24]["root"])
        t = merged[27]["t"]  # 1.125, right at merged window end -> source 1.0
        self.assertAlmostEqual(t, 1.125, places=9)
        self.assertEqual(merged[27]["root"], frames[24]["root"])
        # invalid hit_t falls back to uniform timing, no crash and no freeze
        out = kc.apply(frames, "R6", {"chains": [
            {"hit_t": "bad", "hitstop": 0.085, "kind": "strike", "t": 0.5}]})
        ref = kc.apply(frames, "R6", {"chains": [{"kind": "strike", "t": 0.5}]})
        self.assertEqual(out, ref)

    def test_hitstop_composes_with_pulses(self):
        frames = make_frames("R15", n=120, fps=24.0)
        res = kc.apply(frames, "R15", {"chains": [
            {"t": 0.25, "kind": "strike", "hit_t": 1.0, "hitstop": kc.HITSTOP_SEC, "strength": 0.8}]})
        # pulses peak before the hit window; frames inside the window are all equal
        key = "r15_joints"
        for bone in ("LeftFoot", "UpperTorso", "RightUpperArm", "RightHand"):
            vals = deviations(res, "R15", bone)
            self.assertGreater(max(vals), 0.0)
            peak_t = res[vals.index(max(vals))]["t"]
            self.assertLess(peak_t, 1.0)
        win = [fr for fr in res if 1.0 <= fr["t"] < 1.0 + kc.HITSTOP_SEC]
        self.assertGreaterEqual(len(win), 2)
        for fr in win[1:]:
            self.assertEqual(fr[key], win[0][key])


if __name__ == "__main__":
    unittest.main()

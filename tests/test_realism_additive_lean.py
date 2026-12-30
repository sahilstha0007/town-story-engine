"""Unit tests for bounce/core/realism/additive_lean.py (R6 + R15)."""
import copy
import math
import unittest

from bounce.core.realism import additive_lean as al

R6_NAMES = ("Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg")
R15_NAMES = (
    "LowerTorso", "UpperTorso", "Head",
    "LeftUpperArm", "LeftLowerArm", "LeftHand",
    "RightUpperArm", "RightLowerArm", "RightHand",
    "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
    "RightUpperLeg", "RightLowerLeg", "RightFoot",
)

# Raw (unsmoothed), instant physical lean; legacy forward pitch off.
FAST = {"response_frames": 0.0, "bend_ramp_m": 0.0, "max_pitch_deg": 0.0,
        "max_roll_deg": 25.0, "neck_counter": 0.30, "head_counter": 0.35}


def make_frame(t, x, y, yaw, rig="R6", with_r15=True):
    joints = {n: [0.0, 0.0, 0.0] for n in R6_NAMES}
    fr = {"t": t, "root": [x, y, 0.0, yaw], "joints": joints}
    if rig == "R15" and with_r15:
        fr["r15_joints"] = {n: [0.0, 0.0, 0.0] for n in R15_NAMES}
    return fr


def straight_frames(n=15, fps=30.0, speed=10.0, heading=0.0, rig="R6", with_r15=True):
    dt = 1.0 / fps
    hx, hy = -math.sin(heading), math.cos(heading)
    return [make_frame(i * dt, hx * speed * i * dt, hy * speed * i * dt, heading, rig, with_r15)
            for i in range(n)]


def turn_frames(n=21, fps=30.0, speed=10.0, yaw_rate=1.5, yaw0=0.0, rig="R6", with_r15=True):
    dt = 1.0 / fps
    x = y = 0.0
    yaw = yaw0
    frames = []
    for i in range(n):
        frames.append(make_frame(i * dt, x, y, yaw, rig, with_r15))
        mid = yaw + 0.5 * yaw_rate * dt
        x += -math.sin(mid) * speed * dt
        y += math.cos(mid) * speed * dt
        yaw += yaw_rate * dt
    return frames


def delta(out_frame, name, idx, rig="R6"):
    """Joint euler component minus the zero baseline used by make_frame."""
    if rig == "R15":
        return out_frame["r15_joints"][name][idx]
    return out_frame["joints"][name][idx]


def phys_deg(speed_studs, yaw_rate):
    """Source formula: atan(v_m * yaw_rate / g), in degrees (left turn yaw_rate > 0)."""
    return math.degrees(math.atan(speed_studs * al.STUD_M * yaw_rate / al.GRAVITY))


class TestAdditiveLean(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(al.NAME, "additive-lean")
        self.assertTrue(al.TITLE)
        self.assertEqual(tuple(al.RIGS), ("R6", "R15"))
        for k in ("max_pitch_deg", "speed_ref", "turn_gain", "max_roll_deg", "bend_ramp_m",
                  "response_frames", "neck_counter", "head_counter"):
            self.assertIn(k, al.PARAMS)
        self.assertAlmostEqual(al.STUD_M, 0.28)
        self.assertAlmostEqual(al.GRAVITY, 9.81)

    def test_static_and_straight_unchanged_both_rigs(self):
        # Source check: "On the straight part, at gait, not one thing may have changed."
        for rig in ("R6", "R15"):
            static = [make_frame(i / 30.0, 1.0, -2.0, 0.7, rig) for i in range(8)]
            before = copy.deepcopy(static)
            out = al.apply(static, rig=rig)
            self.assertEqual(out, before)
            self.assertIsNot(out, static)
            self.assertEqual(static, before)

            straight = straight_frames(n=15, speed=21.0, rig=rig)
            before = copy.deepcopy(straight)
            out = al.apply(straight, rig=rig)
            self.assertEqual(out, before)
            self.assertEqual(straight, before)

    def test_empty_single_and_missing_safe(self):
        self.assertEqual(al.apply([]), [])
        single = [make_frame(0.0, 0.0, 0.0, 0.0)]
        self.assertEqual(al.apply(single), single)

        # missing joints: a turning root still works and creates the needed joints
        turning = [{"t": i / 30.0, "root": fr["root"]} for i, fr in enumerate(turn_frames(n=8))]
        out = al.apply(turning, rig="R6", params=FAST)
        self.assertIn("Torso", out[4]["joints"])
        self.assertIn("Head", out[4]["joints"])
        self.assertLess(out[4]["joints"]["Torso"][1], 0.0)  # left turn -> lean left

        # missing root: treated as rest, untouched
        nochg = [{"t": 0.0, "joints": {"Torso": [0.1, 0.2, 0.3]}}]
        self.assertEqual(al.apply(nochg), nochg)

        # non-finite root values are treated as rest
        bad = [{"t": 0.0, "root": [float("nan"), 0.0, 0.0, float("inf")], "joints": {}}]
        self.assertEqual(al.apply(bad), bad)

        # unsupported rig: unmodified copy
        frames = straight_frames(n=6)
        before = copy.deepcopy(frames)
        out = al.apply(frames, rig="R99", params=FAST)
        self.assertEqual(out, before)
        self.assertIsNot(out, frames)

    def test_source_example_14_degrees(self):
        # Source: 4.71 m/s on a 9 m radius bend -> 14 degrees.
        v_m, radius = 4.71, 9.0
        speed_studs = v_m / al.STUD_M
        yaw_rate = v_m / radius
        frames = turn_frames(n=45, speed=speed_studs, yaw_rate=yaw_rate)
        out = al.apply(frames, rig="R6", params={"response_frames": 0.0})
        mid = out[30]
        exp_deg = math.degrees(math.atan(v_m * v_m / radius / al.GRAVITY))
        self.assertAlmostEqual(exp_deg, 14.1, delta=0.1)
        self.assertAlmostEqual(-mid["joints"]["Torso"][1], math.radians(exp_deg), delta=2e-4)
        # head counter-turn: neck 30% + head 35% = 65% (no neck bone -> merged on Head)
        self.assertAlmostEqual(mid["joints"]["Head"][1],
                               -0.65 * mid["joints"]["Torso"][1], delta=1e-12)
        self.assertGreater(mid["joints"]["Head"][1], 0.0)

    def test_physics_formula_sign_and_in_place_speed_zero(self):
        speed, yr = 10.0, 1.5
        exp = math.radians(phys_deg(speed, yr))
        left = al.apply(turn_frames(n=21, speed=speed, yaw_rate=yr), rig="R6", params=FAST)
        right = al.apply(turn_frames(n=21, speed=speed, yaw_rate=-yr), rig="R6", params=FAST)
        l_mid, r_mid = left[10], right[10]
        # yaw + = left turn; roll + euler = lean right -> left turn gives NEGATIVE roll
        self.assertAlmostEqual(l_mid["joints"]["Torso"][1], -exp, delta=1e-3)
        self.assertAlmostEqual(r_mid["joints"]["Torso"][1], exp, delta=1e-3)
        # left and right mirror each other exactly
        self.assertAlmostEqual(l_mid["joints"]["Torso"][1] + r_mid["joints"]["Torso"][1], 0.0, places=12)
        # no forward pitch by default (straight-line behaviour unchanged)
        self.assertEqual(l_mid["joints"]["Torso"][0], 0.0)
        # head counter-rotates the roll; no pitch axis
        self.assertAlmostEqual(l_mid["joints"]["Head"][1],
                               -0.65 * l_mid["joints"]["Torso"][1], places=12)
        self.assertEqual(l_mid["joints"]["Head"][0], 0.0)

        # zero speed in-place turn -> no additive roll/pitch at all
        spin = turn_frames(n=21, speed=0.0, yaw_rate=4.0)
        self.assertEqual(al.apply(spin, rig="R6", params=FAST), spin)

    def test_bend_ramp_grows_over_first_three_metres(self):
        v_m, radius, fps = 4.71, 9.0, 30.0
        speed_studs = v_m / al.STUD_M
        yaw_rate = v_m / radius
        frames = turn_frames(n=40, fps=fps, speed=speed_studs, yaw_rate=yaw_rate)
        out = al.apply(frames, rig="R6", params={"response_frames": 0.0})
        full = math.radians(phys_deg(speed_studs, yaw_rate))
        step_m = v_m / fps  # path length per frame in metres

        # first frame: bend has just started (0 m travelled) -> zero lean
        self.assertEqual(out[0]["joints"]["Torso"][1], 0.0)
        for i in (5, 10, 15, 19, 25):
            ramp = min(1.0, i * step_m / 3.0)
            exp = -math.atan(ramp * math.tan(full))
            self.assertAlmostEqual(out[i]["joints"]["Torso"][1], exp, delta=1e-4)
        # after 3 m the lean reaches the full steady angle
        self.assertAlmostEqual(out[25]["joints"]["Torso"][1], -full, delta=1e-4)

        # bend_ramp_m = 0 disables the ramp (instant steady lean from frame 0)
        instant = al.apply(frames, rig="R6", params=FAST)
        self.assertAlmostEqual(instant[0]["joints"]["Torso"][1], -full, delta=1e-4)
        # straight frames reset the ramp counter to zero
        straight = [make_frame(i / 30.0, 0.0, 10.0 * i / 30.0, 0.0) for i in range(6)]
        mixed = straight + [dict(fr) for fr in turn_frames(n=8, speed=speed_studs, yaw_rate=yaw_rate)]
        mixed_out = al.apply(mixed, rig="R6", params={"response_frames": 0.0})
        self.assertEqual(mixed_out[3]["joints"]["Torso"][1], 0.0)

    def test_clamps_at_max_roll(self):
        p = dict(FAST, max_roll_deg=6.0)
        out = al.apply(turn_frames(n=15, speed=10.0, yaw_rate=-8.0), rig="R6", params=p)
        mid = out[7]
        self.assertAlmostEqual(mid["joints"]["Torso"][1], math.radians(6.0), places=9)
        for fr in out:
            self.assertLessEqual(abs(fr["joints"]["Torso"][1]), math.radians(6.0) + 1e-12)

    def test_r15_whole_body_roll_on_hips_and_head_counter(self):
        frames = turn_frames(n=21, speed=10.0, yaw_rate=1.5, rig="R15")
        for fr in frames:
            fr["joints"]["Torso"] = [0.11, -0.22, 0.33]
            fr["joints"]["Head"] = [0.05, 0.02, -0.1]
            fr["r15_joints"]["Head"] = [0.05, 0.02, -0.1]
            # no explicit torso override: exercise the 40/60 split fallback from semantic Torso
            fr["r15_joints"].pop("LowerTorso")
            fr["r15_joints"].pop("UpperTorso")
        out = al.apply(frames, rig="R15", params=FAST)
        mid = out[10]
        dy = -math.radians(phys_deg(10.0, 1.5))
        # semantic Torso is not touched for R15
        self.assertEqual(mid["joints"]["Torso"], [0.11, -0.22, 0.33])
        lt = mid["r15_joints"]["LowerTorso"]
        ut = mid["r15_joints"]["UpperTorso"]
        # base semantic Torso is folded in as the renderer's 40/60 split, then the lean is added
        self.assertAlmostEqual(lt[0], 0.4 * 0.11, places=12)
        self.assertAlmostEqual(ut[0], 0.6 * 0.11, places=12)
        # whole-body sideways tilt carried by the hips bone (LowerTorso); UpperTorso adds no roll
        self.assertAlmostEqual(lt[1] - 0.4 * -0.22, dy, delta=1e-3)
        self.assertAlmostEqual(ut[1], 0.6 * -0.22, places=12)
        self.assertAlmostEqual(lt[2], 0.4 * 0.33, places=12)
        # head counter-rotation: on semantic Head and on explicit R15 Head override
        dy_actual = lt[1] - 0.4 * -0.22
        hy = -0.65 * dy_actual
        self.assertAlmostEqual(mid["joints"]["Head"][1], 0.02 + hy, places=12)
        self.assertAlmostEqual(mid["r15_joints"]["Head"][1], 0.02 + hy, places=12)
        self.assertAlmostEqual(mid["joints"]["Head"][0], 0.05, places=12)
        # other R15 bones untouched
        self.assertEqual(mid["r15_joints"]["LeftUpperArm"], [0.0, 0.0, 0.0])

        # explicit r15 LowerTorso/UpperTorso values are added on top, not replaced
        for fr in frames:
            fr["r15_joints"]["LowerTorso"] = [0.1, 0.2, 0.3]
            fr["r15_joints"]["UpperTorso"] = [0.4, 0.5, 0.6]
        out2 = al.apply(frames, rig="R15", params=FAST)
        m2 = out2[10]
        self.assertAlmostEqual(m2["r15_joints"]["LowerTorso"][1], 0.2 + dy, delta=1e-3)
        self.assertAlmostEqual(m2["r15_joints"]["UpperTorso"][1], 0.5, places=12)
        self.assertAlmostEqual(m2["r15_joints"]["UpperTorso"][0], 0.4, places=12)

    def test_r15_creates_r15_joints_when_missing(self):
        frames = straight_frames(n=10, speed=10.0, rig="R6")
        for fr in frames:
            fr.pop("r15_joints", None)
            fr["joints"].pop("Torso", None)
        # a straight track with R15 creates nothing (straight stays untouched)
        self.assertEqual(al.apply(frames, rig="R15", params=FAST), frames)

        turn = turn_frames(n=10, speed=10.0, yaw_rate=1.5, rig="R6")
        for fr in turn:
            fr.pop("r15_joints", None)
            fr["joints"].pop("Torso", None)
        out = al.apply(turn, rig="R15", params=FAST)
        mid = out[5]
        dy = -math.radians(phys_deg(10.0, 1.5))
        self.assertAlmostEqual(mid["r15_joints"]["LowerTorso"][1], dy, delta=1e-3)
        self.assertAlmostEqual(mid["r15_joints"]["UpperTorso"][1], 0.0, places=12)
        self.assertIn("Head", mid["joints"])
        self.assertAlmostEqual(mid["joints"]["Head"][1],
                               -0.65 * mid["r15_joints"]["LowerTorso"][1], places=12)
        self.assertNotIn("Torso", mid["joints"])

    def test_legacy_forward_pitch_and_linear_turn_gain(self):
        # legacy forward speed pitch is opt-in via max_pitch_deg > 0
        lp = {"response_frames": 0.0, "max_pitch_deg": 10.0, "speed_ref": 10.0, "head_counter": 0.5,
              "turn_gain": 0.04, "max_roll_deg": 8.0}
        frames = straight_frames(n=12, speed=5.0)
        out = al.apply(frames, rig="R6", params=lp)
        mid = out[6]
        self.assertAlmostEqual(mid["joints"]["Torso"][0], -math.radians(5.0), places=9)
        self.assertEqual(mid["joints"]["Torso"][1], 0.0)
        self.assertAlmostEqual(mid["joints"]["Head"][0], 0.5 * math.radians(5.0), places=9)

        out_fast = al.apply(straight_frames(n=12, speed=15.0), rig="R6", params=lp)
        self.assertAlmostEqual(out_fast[6]["joints"]["Torso"][0], -math.radians(10.0), places=9)
        self.assertAlmostEqual(out_fast[6]["joints"]["Head"][0], 0.5 * math.radians(10.0), places=9)

        # forward pitch is speed magnitude only: heading left/back gives the same pitch
        back = al.apply(straight_frames(n=12, speed=5.0, heading=math.pi / 2), rig="R6", params=lp)
        self.assertAlmostEqual(back[6]["joints"]["Torso"][0], -math.radians(5.0), places=9)

        # legacy linear turn_gain still works when explicitly passed
        lr = dict(lp, max_pitch_deg=0.0, max_roll_deg=8.0)
        left = al.apply(turn_frames(n=21, speed=10.0, yaw_rate=1.5), rig="R6", params=lr)
        right = al.apply(turn_frames(n=21, speed=10.0, yaw_rate=-1.5), rig="R6", params=lr)
        exp = math.radians(0.6)  # -0.04 * 1.5 * 10 deg
        self.assertAlmostEqual(left[10]["joints"]["Torso"][1], -exp, delta=1e-4)
        self.assertAlmostEqual(right[10]["joints"]["Torso"][1], exp, delta=1e-4)
        self.assertEqual(left[10]["joints"]["Torso"][0], 0.0)

    def test_legacy_r15_pitch_split_40_60(self):
        frames = straight_frames(n=10, speed=10.0, rig="R15")
        for fr in frames:
            fr["joints"]["Torso"] = [0.2, -0.1, 0.0]
            fr["r15_joints"].pop("LowerTorso")  # exercise fallback split from semantic Torso
            fr["r15_joints"].pop("UpperTorso")
        p = {"response_frames": 0.0, "max_pitch_deg": 10.0, "speed_ref": 5.0}
        mid = al.apply(frames, rig="R15", params=p)[5]
        dx = -math.radians(10.0)
        self.assertAlmostEqual(mid["r15_joints"]["LowerTorso"][0], 0.4 * 0.2 + 0.4 * dx, delta=1e-4)
        self.assertAlmostEqual(mid["r15_joints"]["UpperTorso"][0], 0.6 * 0.2 + 0.6 * dx, delta=1e-4)
        self.assertAlmostEqual(mid["r15_joints"]["LowerTorso"][1], 0.4 * -0.1, places=12)
        self.assertAlmostEqual(mid["r15_joints"]["UpperTorso"][1], 0.6 * -0.1, places=12)

    def test_response_frames_smooths_and_static_stays_exact(self):
        # 5 static frames then constant forward motion (legacy pitch channel gives a step target)
        frames = [make_frame(i / 30.0, 0.0, 0.0, 0.0) for i in range(5)]
        frames += [make_frame((5 + i) / 30.0, 0.0, 5.0 * i / 30.0, 0.0) for i in range(20)]
        lp = {"max_pitch_deg": 10.0, "speed_ref": 10.0, "head_counter": 0.5}
        raw = al.apply(frames, rig="R6", params=dict(lp, response_frames=0.0))
        smooth = al.apply(frames, rig="R6", params=dict(lp, response_frames=2.0))
        self.assertEqual(raw[:5], frames[:5])
        self.assertEqual(smooth[:5], frames[:5])
        r_raw = raw[5]["joints"]["Torso"][0]
        r_sm = smooth[5]["joints"]["Torso"][0]
        self.assertLess(r_raw, 0.0)
        self.assertLess(r_sm, 0.0)
        self.assertGreater(r_sm, r_raw)
        vals = [smooth[i]["joints"]["Torso"][0] for i in range(5, len(smooth))]
        self.assertTrue(all(abs(vals[i]) <= abs(vals[i + 1]) + 1e-12 for i in range(len(vals) - 1)))
        self.assertAlmostEqual(vals[-1], raw[-1]["joints"]["Torso"][0], delta=1e-3)

        # physical turn smoothing lags the raw target when a turn starts mid-clip
        dt = 1.0 / 30.0
        straight = [make_frame(i * dt, 0.0, 10.0 * i * dt, 0.0) for i in range(8)]
        turning = turn_frames(n=17, speed=10.0, yaw_rate=1.5)
        turn = list(straight)
        for j, fr in enumerate(turning):
            fr = copy.deepcopy(fr)
            fr["t"] = (8 + j) * dt
            fr["root"][0] += straight[-1]["root"][0]
            fr["root"][1] += straight[-1]["root"][1]
            turn.append(fr)
        raw_t = al.apply(turn, rig="R6", params=FAST)
        sm_t = al.apply(turn, rig="R6", params=dict(FAST, response_frames=2.0))
        # frame 16 is a full-speed turn: raw is steady, smoothed is still catching up
        self.assertLess(abs(sm_t[16]["joints"]["Torso"][1]), abs(raw_t[16]["joints"]["Torso"][1]))
        self.assertGreater(sm_t[16]["joints"]["Torso"][1], raw_t[16]["joints"]["Torso"][1])

        # all-static clip with default params stays bit-exact
        static = [make_frame(i / 30.0, 2.0, 3.0, 1.0, "R15") for i in range(6)]
        self.assertEqual(al.apply(static, rig="R15"), static)

    def test_input_unmutated_and_deterministic(self):
        for rig in ("R6", "R15"):
            frames = turn_frames(n=30, speed=10.0, yaw_rate=-2.0, rig=rig)
            before = copy.deepcopy(frames)
            out1 = al.apply(frames, rig=rig)
            out2 = al.apply(frames, rig=rig)
            self.assertEqual(frames, before)
            self.assertEqual(out1, out2)
            self.assertIsNot(out1, frames)
            # fast right turn with FAST params clamps at +max_roll_deg (25 deg)
            fout = al.apply(frames, rig=rig, params=FAST)
            key = "Torso" if rig == "R6" else "LowerTorso"
            cont = "joints" if rig == "R6" else "r15_joints"
            self.assertAlmostEqual(fout[15][cont][key][1], math.radians(25.0), delta=1e-4)


if __name__ == "__main__":
    unittest.main()

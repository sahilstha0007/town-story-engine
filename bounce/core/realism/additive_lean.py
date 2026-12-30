"""Additive lean: the body tilts sideways into turns (feature 05).

Pure-Python solver (stdlib only). Contract: see .claude/skills/character-realism/SKILL.md.
Pose frame root is [x, y, z, yaw] (studs, radians; x right, y forward, z up;
yaw 0 faces +y, forward = (-sin yaw, cos yaw), yaw + = turn left).
Joint eulers: Torso x = -pitch (forward +), y = roll (toward own right +).

Source spec (references/SOURCE_PROMPTS_THREEJS.md, "Additive Lean"):
  tan(lean) = speed_m^2 * bend / g,  bend = yaw_rate / speed_m  (signed, + = left turn)
  => lean = atan(speed_m * yaw_rate / g),  1 stud = 0.28 m (STUD_M), g = 9.81 m/s^2.
  The bend grows over the first 3 m of a turn, so the lean grows with it.
  Tilt the body on the hips (not the root); neck 30% + head 35% turn back so eyes
  stay nearly level. On a straight line nothing changes.

Missing DOF clamps (documented, not faked):
  - Neither R6 nor R15 has a neck bone: the 30% neck + 35% head counters are summed
    into Head (65% total counter, 35% of the body lean remains on the head).
  - Pose frames have no hips translation channel and the source forbids moving the
    root, so the tilt is a rotation about the hips (LowerTorso for R15, Torso for R6),
    not a true pivot around the ground point: no lateral hip shift or hip drop.
  - No foot IK here: feet are not re-planted and may lift/edge into the ground under
    the tilt. Run feature 02 (foot-locking) after this pass to hold standing feet.
  - On R15, writing r15_joints LowerTorso/UpperTorso overrides the renderer's torso
    split and its procedural breath/sprint-lean on those bones; the semantic Torso
    40/60 base is folded into the override so it is not lost.
"""
import copy
import math

NAME = "additive-lean"
TITLE = "Additive lean into turns"
RIGS = ("R6", "R15")

# Unit conversion from SOURCE_PROMPTS_THREEJS.md: 1 stud = 0.28 m, g = 9.81 m/s^2.
STUD_M = 0.28
GRAVITY = 9.81

PARAMS = {
    "max_pitch_deg": 0.0,      # legacy forward speed-pitch cap; 0 = off (source: straight line unchanged)
    "speed_ref": 20.0,         # horizontal speed (studs/s) where legacy forward pitch reaches max_pitch_deg
    "turn_gain": None,         # None = source physics; number = legacy linear deg per (yaw_rate rad/s * speed studs/s)
    "max_roll_deg": 25.0,      # clamp on |lean| into a turn (source example is 14 deg at 4.71 m/s, R=9 m)
    "bend_ramp_m": 3.0,        # physical bend grows over this many metres of turn (0 = instant lean)
    "response_frames": 3.0,    # exponential filter time constant in frames (0 = raw per-frame finite diff)
    "neck_counter": 0.30,      # source neck counter share (merged onto Head; rigs have no neck bone)
    "head_counter": 0.35,      # source head counter share on top of neck_counter (roll); legacy pitch counter
}

# R15 torso split (matches bounce/render/blender_render.py: LowerTorso 0.4, UpperTorso 0.6)
_LOWER = 0.4
_UPPER = 0.6
_EPS = 1e-9
_EPS_YAW = 1e-9


def _wrap(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def _num(v, default=0.0):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return float(default)
    return f if math.isfinite(f) else float(default)


def _vec3(joints, name):
    """Existing triple as a [x, y, z] list (missing/ragged defaults to zeros), without mutating input."""
    v = joints.get(name) if isinstance(joints, dict) else None
    if isinstance(v, (list, tuple)) and len(v) >= 3:
        return [_num(v[0]), _num(v[1]), _num(v[2])]
    return [0.0, 0.0, 0.0]


def _add(joints, name, dx, dy):
    v = _vec3(joints, name)
    v[0] += dx
    v[1] += dy
    joints[name] = v


def _root(fr):
    r = fr.get("root") if isinstance(fr, dict) else None
    if isinstance(r, (list, tuple)) and len(r) >= 4:
        return (_num(r[0]), _num(r[1]), _num(r[2]), _num(r[3]))
    return 0.0, 0.0, 0.0, 0.0


def _time(fr, fallback):
    t = fr.get("t") if isinstance(fr, dict) else None
    return _num(t, fallback) if t is not None else fallback


def apply(frames, rig="R6", params=None):
    """Return new pose frames with additive turn lean (and optional legacy forward pitch). Never mutates input."""
    out = copy.deepcopy(list(frames or []))
    n = len(out)
    if n == 0 or rig not in RIGS:
        return out

    p = dict(PARAMS)
    if isinstance(params, dict):
        for k in PARAMS:
            if k in params:
                p[k] = params[k]
    max_pitch = max(0.0, _num(p["max_pitch_deg"], 0.0))
    speed_ref = max(0.0, _num(p["speed_ref"], PARAMS["speed_ref"]))
    max_roll = max(0.0, _num(p["max_roll_deg"], PARAMS["max_roll_deg"]))
    bend_ramp_m = max(0.0, _num(p["bend_ramp_m"], PARAMS["bend_ramp_m"]))
    response = max(0.0, _num(p["response_frames"], PARAMS["response_frames"]))
    neck_counter = max(0.0, _num(p["neck_counter"], PARAMS["neck_counter"]))
    head_counter = max(0.0, _num(p["head_counter"], PARAMS["head_counter"]))
    turn_gain = None
    if p["turn_gain"] is not None:
        tg = _num(p["turn_gain"], float("nan"))
        turn_gain = tg if math.isfinite(tg) else None
    # Rigs have no neck bone: merge the neck and head shares onto Head (clamped to 1).
    counter_roll = _clamp(neck_counter + head_counter, 0.0, 1.0)
    counter_pitch = _clamp(head_counter, 0.0, 1.0)

    roots = [_root(fr) for fr in out]
    ts = [_time(fr, i / 30.0) for i, fr in enumerate(out)]

    # nominal dt (first positive step, fallback 1/30 s)
    dt_nom = 1.0 / 30.0
    for i in range(1, n):
        if ts[i] - ts[i - 1] > _EPS:
            dt_nom = ts[i] - ts[i - 1]
            break
    tau = response * dt_nom

    # per-frame horizontal speed and yaw rate (central finite differences, one-sided at clip ends)
    speeds = [0.0] * n
    yaw_rates = [0.0] * n
    for i in range(n):
        if n == 1:
            continue
        if i == 0:
            a, b = 0, 1
        elif i == n - 1:
            a, b = n - 2, n - 1
        else:
            a, b = i - 1, i + 1
        dt = ts[b] - ts[a]
        if dt <= _EPS:
            continue
        vx = (roots[b][0] - roots[a][0]) / dt
        vy = (roots[b][1] - roots[a][1]) / dt
        speeds[i] = math.hypot(vx, vy)
        yaw_rates[i] = _wrap(roots[b][3] - roots[a][3]) / dt

    # physical bend ramp: arc length travelled in the current continuous bend, in metres
    ramp = [1.0] * n
    if turn_gain is None:
        bend_sign = 0
        arc_m = 0.0
        for i in range(n):
            yr = yaw_rates[i]
            if abs(yr) <= _EPS_YAW:
                bend_sign = 0
                arc_m = 0.0
                ramp[i] = 0.0
                continue
            sg = 1 if yr > 0.0 else -1
            if sg != bend_sign:
                bend_sign = sg
                arc_m = 0.0
            if i > 0:
                dx = roots[i][0] - roots[i - 1][0]
                dy = roots[i][1] - roots[i - 1][1]
                arc_m += math.hypot(dx, dy) * STUD_M
            ramp[i] = 1.0 if bend_ramp_m <= 0.0 else min(1.0, arc_m / bend_ramp_m)

    # per-frame targets
    pitch_t = [0.0] * n
    roll_t = [0.0] * n
    for i in range(n):
        speed = speeds[i]
        yaw_rate = yaw_rates[i]
        if max_pitch > 0.0 and speed_ref > 0.0:
            pitch_t[i] = max_pitch * _clamp(speed / speed_ref, 0.0, 1.0)
        if max_roll > 0.0:
            if turn_gain is None:
                # tan(lean) = speed_m^2 * bend / g = speed_m * yaw_rate / g.
                # Left turn (yaw_rate > 0) leans left = negative euler roll.
                tan_roll = -ramp[i] * (speed * STUD_M) * yaw_rate / GRAVITY
                roll_deg = math.degrees(math.atan(tan_roll))
            else:
                # Legacy linear model: deg per (yaw_rate rad/s * speed studs/s).
                roll_deg = -turn_gain * yaw_rate * speed
            roll_t[i] = _clamp(roll_deg, -max_roll, max_roll)

    # exponential smoothing of the derived lean (init at first target so motion-start clips do not ramp from 0)
    pitch_s = [0.0] * n
    roll_s = [0.0] * n
    pitch_s[0] = pitch_t[0]
    roll_s[0] = roll_t[0]
    for i in range(1, n):
        if tau <= _EPS:
            alpha = 1.0
        else:
            dt = ts[i] - ts[i - 1]
            alpha = 1.0 if dt <= _EPS else 1.0 - math.exp(-dt / tau)
        pitch_s[i] = pitch_s[i - 1] + (pitch_t[i] - pitch_s[i - 1]) * alpha
        roll_s[i] = roll_s[i - 1] + (roll_t[i] - roll_s[i - 1]) * alpha

    for i, fr in enumerate(out):
        if not isinstance(fr, dict):
            continue
        pitch_deg = _clamp(pitch_s[i], 0.0, max_pitch)
        roll_deg = _clamp(roll_s[i], -max_roll, max_roll)
        if abs(pitch_deg) < _EPS and abs(roll_deg) < _EPS:
            continue
        dx = -math.radians(pitch_deg)   # Torso euler x = -pitch -> forward lean is -x
        dy = math.radians(roll_deg)     # Torso euler y = roll (+ own right)
        hx = -counter_pitch * dx
        hy = -counter_roll * dy

        joints = fr.get("joints")
        if not isinstance(joints, dict):
            joints = fr["joints"] = {}
        if rig == "R6":
            # Torso is the root of the R6 body: full sideways tilt carries legs/arms/head.
            _add(joints, "Torso", dx, dy)
            _add(joints, "Head", hx, hy)
        else:  # R15
            r15 = fr.get("r15_joints")
            if not isinstance(r15, dict):
                r15 = fr["r15_joints"] = {}
            base = _vec3(joints, "Torso")
            if "LowerTorso" in r15:
                lower = _vec3(r15, "LowerTorso")
            else:
                lower = [_LOWER * base[0], _LOWER * base[1], _LOWER * base[2]]
            if "UpperTorso" in r15:
                upper = _vec3(r15, "UpperTorso")
            else:
                upper = [_UPPER * base[0], _UPPER * base[1], _UPPER * base[2]]
            # Hips (LowerTorso) carries the whole-body sideways tilt; legacy forward pitch keeps 40/60.
            lower[0] += _LOWER * dx
            lower[1] += dy
            upper[0] += _UPPER * dx
            r15["LowerTorso"] = lower
            r15["UpperTorso"] = upper
            _add(joints, "Head", hx, hy)
            if "Head" in r15:
                # renderer applies r15_joints overrides last, so the counter must also land there
                _add(r15, "Head", hx, hy)

    return out

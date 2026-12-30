"""Gait heel-to-toe foot roll (gait-heel-to-toe).

Stride-phase driven foot roll: heel strike (toe up) -> foot flat -> ball -> toe-off (toe down) -> swing recovery.
Phase source priority: explicit ``step_period`` (clock) > root travel / ``stride_length`` (distance, the
three.js source rule: one stride per 2.89 m = 10.321 studs) > leg-swing signal (fallback when the root
does not move). A leg-swing activity gate zeroes all offsets on rest frames.

R15: adds x-axis (pitch) rotation to r15_joints["LeftFoot"] / ["RightFoot"] (positive x = toe up).
R6: no ankle joint, so the roll is approximated on the rigid leg (see _R6_* below and the reference sheet).
Missing DOF is clamped to that approximation, never claimed as an ankle.

Pure stdlib, deterministic, never mutates the input frames. Root is never changed (no hip bob / foot IK).
"""
import copy
import math

NAME = "gait-heel-to-toe"
TITLE = "Heel-to-toe foot roll through stance"
RIGS = ("R6", "R15")

# Source prompt: one stride per 2.89 m; 1 stud = 0.28 m (STUD_M) -> 2.89 / 0.28 studs.
_STRIDE_STUDS = 2.89 / 0.28
_MOVE_MIN = 1e-6       # studs; cumulative root travel below this means "not moving" -> swing-derived phase

PARAMS = {
    "step_period": None,   # seconds per STEP (stride cycle = 2 * step_period); None = distance, then leg swing
    "stride_length": _STRIDE_STUDS,  # studs per full stride (left+right) for distance-driven phase; <=0 disables
    "heel_deg": 18.0,      # toe-up angle at heel strike (deg, positive)
    "toe_deg": 25.0,       # toe-down angle magnitude at toe-off (deg, positive)
    "stance_frac": 0.60,   # fraction of the stride cycle a foot is in stance (<0.5 = running flight phase)
    "phase_offset": 0.0,   # stride-cycle fraction added to phase (1.0 = one full left+right cycle)
    "flat_frac": 0.20,     # fraction of stance spent easing heel strike -> flat
    "ball_frac": 0.62,     # fraction of stance where the heel starts lifting (ball roll begins)
}

# R6 rig has no ankle: approximate foot roll on the rigid leg.
#   z = leg twist (Left z = -twist, Right z = +twist): mirrored pivot cue
#   x = leg swing: toe-up pitches the leg slightly forward, toe-down slightly back
#   y = leg raise: slight outward roll cue proportional to |roll|
_R6_TWIST = 0.35
_R6_SWING = 0.10
_R6_RAISE = 0.12

_SWING_MIN = math.radians(0.5)   # below this peak leg-swing deviation the actor is treated as at rest


def _num(v, default):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    return f if math.isfinite(f) else default


def _as_vec(v):
    if not isinstance(v, (list, tuple)):
        return [0.0, 0.0, 0.0]
    out = [_num(x, 0.0) for x in v[:3]]
    while len(out) < 3:
        out.append(0.0)
    return out


def _smooth(u):
    u = 0.0 if u < 0.0 else (1.0 if u > 1.0 else u)
    return u * u * (3.0 - 2.0 * u)


def _roll(p, heel, toe, stance, flat, ball):
    """Roll angle (radians, + = toe up) at stride phase p in [0, 1)."""
    p = p % 1.0
    flat_end = stance * flat
    ball_start = stance * ball
    if p < flat_end and flat_end > 1e-9:
        return heel * (1.0 - _smooth(p / flat_end))
    if p < ball_start:
        return 0.0
    if p < stance:
        u = (p - ball_start) / max(1e-9, stance - ball_start)
        return -toe * _smooth(u)
    u = (p - stance) / max(1e-9, 1.0 - stance)
    return -toe + (heel + toe) * _smooth(u)


def _times(frames):
    out = []
    for i, fr in enumerate(frames):
        t = fr.get("t") if isinstance(fr, dict) else None
        out.append(_num(t, float(i)))
    return out


def _cum_distance(frames):
    """Cumulative horizontal root travel (studs) at each frame; missing/invalid root = no step."""
    out = []
    lx = ly = 0.0
    have = False
    acc = 0.0
    for fr in frames:
        r = fr.get("root") if isinstance(fr, dict) else None
        if isinstance(r, (list, tuple)) and len(r) >= 2:
            x, y = _num(r[0], 0.0), _num(r[1], 0.0)
            if have:
                acc += math.hypot(x - lx, y - ly)
            lx, ly, have = x, y, True
        out.append(acc)
    return out


def _leg_swings(frames):
    left, right = [], []
    for fr in frames:
        d = fr if isinstance(fr, dict) else {}
        j = d.get("joints") if isinstance(d.get("joints"), dict) else {}
        r = d.get("r15_joints") if isinstance(d.get("r15_joints"), dict) else {}
        ll = j.get("Left Leg")
        if ll is None:
            ll = r.get("LeftUpperLeg")
        rr = j.get("Right Leg")
        if rr is None:
            rr = r.get("RightUpperLeg")
        left.append(_as_vec(ll)[0])
        right.append(_as_vec(rr)[0])
    return left, right


def _phase_weights(ts, xs, step_period, phase_off, phases=None):
    """Per-frame (phase, weight). Phase from ``phases`` when given (distance drive), else from time when
    step_period > 0, else from the swing signal itself. Weight is a stride-activity gate so rest /
    zero-stride frames get zero offsets."""
    n = len(xs)
    if n == 0:
        return []
    mean = sum(xs) / n
    dev = [x - mean for x in xs]
    amp = max(abs(v) for v in dev)
    if amp < _SWING_MIN:
        return [(0.0, 0.0)] * n
    deriv = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        dt = ts[i1] - ts[i0]
        deriv.append((dev[i1] - dev[i0]) / dt if dt > 1e-9 else 0.0)
    rms_x = math.sqrt(sum(v * v for v in dev) / n)
    rms_d = math.sqrt(sum(v * v for v in deriv) / n)
    omega = rms_d / rms_x if rms_x > 1e-12 else 0.0
    if omega < 1e-9:
        omega = 1.0
    use_time = step_period > 0.0
    t0 = ts[0]
    out = []
    for i in range(n):
        activity = math.hypot(dev[i] / amp, deriv[i] / (amp * omega))
        w = _smooth((activity - 0.12) / 0.23)
        if phases is not None:
            phase = phases[i] % 1.0
        elif use_time:
            phase = ((ts[i] - t0) / (2.0 * step_period) + phase_off) % 1.0
        else:
            phase = (math.atan2(-deriv[i] / omega, dev[i]) / (2.0 * math.pi) + phase_off) % 1.0
        out.append((phase, w))
    return out


def apply(frames, rig="R6", params=None):
    """Return a new list of pose frames with heel-to-toe foot roll added. Input is never mutated."""
    src = list(frames) if frames is not None else []
    out = copy.deepcopy(src)
    if not out:
        return out
    rig_name = str(rig).upper()
    if rig_name not in RIGS:
        return out

    p = dict(PARAMS)
    if isinstance(params, dict):
        p.update(params)
    heel = math.radians(max(0.0, min(60.0, _num(p.get("heel_deg"), 18.0))))
    toe = math.radians(max(0.0, min(60.0, _num(p.get("toe_deg"), 25.0))))
    stance = max(0.1, min(0.9, _num(p.get("stance_frac"), 0.60)))
    flat = max(0.0, min(0.95, _num(p.get("flat_frac"), 0.20)))
    ball = max(flat, min(0.99, _num(p.get("ball_frac"), 0.62)))
    phase_off = _num(p.get("phase_offset"), 0.0) % 1.0
    sp = _num(p.get("step_period"), 0.0) if p.get("step_period") is not None else 0.0
    if sp < 0.0:
        sp = 0.0
    use_time = sp > 0.0
    stride_len = _num(p.get("stride_length"), _STRIDE_STUDS)

    ts = _times(out)
    lsw, rsw = _leg_swings(out)
    l_phases = r_phases = None
    if not use_time and stride_len > 1e-9:
        dist = _cum_distance(out)
        if dist[-1] > _MOVE_MIN:
            l_phases = [phase_off + d / stride_len for d in dist]
            r_phases = [phase_off + 0.5 + d / stride_len for d in dist]
    lpw = _phase_weights(ts, lsw, sp, phase_off, l_phases)
    rpw = _phase_weights(ts, rsw, sp, (phase_off + (0.5 if use_time else 0.0)) % 1.0, r_phases)

    for i, fr in enumerate(out):
        if not isinstance(fr, dict):
            continue
        for side, (phase, w) in (("Left", lpw[i]), ("Right", rpw[i])):
            r = _roll(phase, heel, toe, stance, flat, ball) * w
            if abs(r) <= 1e-12:
                continue
            if rig_name == "R15":
                bucket = fr.get("r15_joints")
                if not isinstance(bucket, dict):
                    bucket = fr["r15_joints"] = {}
                bone = "LeftFoot" if side == "Left" else "RightFoot"
                v = _as_vec(bucket.get(bone))
                v[0] += r
                bucket[bone] = v
            else:
                joints = fr.get("joints")
                if not isinstance(joints, dict):
                    joints = fr["joints"] = {}
                key = "Left Leg" if side == "Left" else "Right Leg"
                sgn = 1.0 if side == "Left" else -1.0
                v = _as_vec(joints.get(key))
                v[0] += _R6_SWING * r
                v[1] += sgn * _R6_RAISE * abs(r)
                v[2] += -sgn * _R6_TWIST * r
                joints[key] = v
    return out

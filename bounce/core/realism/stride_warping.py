"""Stride warping: retime / rescale an existing leg swing cycle to follow root ground speed.

Pure stdlib, deterministic, copies input frames. Not a full IK gait: it warps the leg swing signal
the clip already contains (phase rotation + amplitude scale); see references/06_stride-warping.md.
"""
import copy
import math

NAME = "stride-warping"
TITLE = "Stride warping under speed change"
RIGS = ("R6", "R15")

STUD_M = 0.28  # 1 stud = 0.28 m (SOURCE_PROMPTS_THREEJS.md unit header)

PARAMS = {
    "base_speed": 12.0,       # studs/s root speed the input gait was authored for (engine walk ~12)
    "stride_gain_amp": 0.5,   # swing amplitude scale = ratio ** gain (clamped)
    "stride_gain_freq": 0.5,  # gait cycle phase rate scale = ratio ** gain (clamped)
    "max_amp_scale": 1.6,     # upper clamp for amplitude scale (lower clamp is 0 -> rest)
    "max_freq_scale": 1.6,    # upper clamp for phase rate scale (lower clamp is 0)
    "fps": 30.0,              # fallback dt when frames carry no usable "t"
}

# Source prompt speeds converted to studs/s: 4.71 m/s (slow run) -> 9.77 m/s (sprint).
SOURCE_SPEED_SLOW = 4.71 / STUD_M   # ~16.82 studs/s
SOURCE_SPEED_FAST = 9.77 / STUD_M   # ~34.89 studs/s


def _fd(vals, ts):
    """Finite-difference derivative of vals over non-uniform times ts (one-sided at the ends)."""
    n = len(vals)
    out = [0.0] * n
    if n < 2:
        return out
    for i in range(n):
        if i == 0:
            out[i] = (vals[1] - vals[0]) / (ts[1] - ts[0])
        elif i == n - 1:
            out[i] = (vals[-1] - vals[-2]) / (ts[-1] - ts[-2])
        else:
            out[i] = (vals[i + 1] - vals[i - 1]) / (ts[i + 1] - ts[i - 1])
    return out


def _rms(vals):
    return math.sqrt(sum(v * v for v in vals) / len(vals)) if vals else 0.0


def _knee_pred(swing):
    """Mirror of blender_render.py R15 procedural knee bend from a leg swing angle (radians)."""
    return -min(1.60, 0.14 + max(0.0, swing) * 0.85 + max(0.0, -swing) * 1.25)


def _finite_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def _param(P, key):
    """Read a finite numeric param, falling back to PARAMS[key] on missing/bad values."""
    try:
        v = float(P.get(key, PARAMS[key]))
    except (TypeError, ValueError):
        return PARAMS[key]
    return v if math.isfinite(v) else PARAMS[key]


def _times(frames, fps):
    n = len(frames)
    ts = []
    ok = True
    for fr in frames:
        t = fr.get("t") if isinstance(fr, dict) else None
        if _finite_number(t):
            ts.append(float(t))
        else:
            ok = False
            break
    if not ok or n < 2 or any(ts[i + 1] <= ts[i] for i in range(n - 1)):
        ts = [i / fps for i in range(n)]
    return ts


def _vec_first(v):
    if isinstance(v, (list, tuple)) and v and _finite_number(v[0]):
        return float(v[0])
    return None


def _leg_xs(frames):
    """Return (left_x, right_x) per frame, or None if any frame lacks a usable semantic leg joint."""
    L = []
    R = []
    for fr in frames:
        j = fr.get("joints") if isinstance(fr, dict) else None
        if not isinstance(j, dict):
            return None
        l = _vec_first(j.get("Left Leg"))
        r = _vec_first(j.get("Right Leg"))
        if l is None or r is None:
            return None
        L.append(l)
        R.append(r)
    return L, R


def _root_xys(frames):
    """Return (root_x, root_y) per frame, or None if any frame lacks usable root x/y."""
    xs = []
    ys = []
    for fr in frames:
        r = fr.get("root") if isinstance(fr, dict) else None
        if not isinstance(r, (list, tuple)) or len(r) < 2:
            return None
        x, y = r[0], r[1]
        if not (_finite_number(x) and _finite_number(y)):
            return None
        xs.append(float(x))
        ys.append(float(y))
    return xs, ys


def apply(frames, rig="R6", params=None):
    """Return a new list of pose frames with leg swing warped to root ground speed.

    Root translation / yaw are never modified. Unsupported rigs, short tracks (<3 frames),
    missing leg joints or unusable root fields, tracks with no root motion, no leg cycle, or
    malformed params return an unmodified copy (malformed params fall back to PARAMS defaults).
    """
    if not isinstance(frames, (list, tuple)):
        return []
    out = copy.deepcopy(list(frames))
    if len(out) < 3 or rig not in RIGS:
        return out

    P = dict(PARAMS)
    if isinstance(params, dict):
        P.update(params)
    fps = _param(P, "fps")
    if fps <= 0.0:
        fps = PARAMS["fps"]
    base_speed = _param(P, "base_speed")
    if base_speed <= 0.0:
        base_speed = PARAMS["base_speed"]
    g_amp = _param(P, "stride_gain_amp")
    g_freq = _param(P, "stride_gain_freq")
    max_amp = max(0.0, _param(P, "max_amp_scale"))
    max_freq = max(0.0, _param(P, "max_freq_scale"))

    legs = _leg_xs(out)
    if legs is None:
        return out
    root = _root_xys(out)
    if root is None:
        return out
    L, R = legs
    xs, ys = root
    ts = _times(out, fps)
    n = len(out)

    # Gait phase signal: demeaned leg difference (anti-phase swing). No cycle -> nothing to warp.
    d = [l - r for l, r in zip(L, R)]
    mean_d = sum(d) / n
    d = [v - mean_d for v in d]
    rms_d = _rms(d)
    if rms_d < 1e-6:
        return out
    omega = _rms(_fd(d, ts)) / rms_d
    if not math.isfinite(omega) or omega < 1e-6:
        return out

    # Root ground speed from finite differences of (x, y).
    vx = _fd(xs, ts)
    vy = _fd(ys, ts)
    speeds = [math.hypot(vx[i], vy[i]) for i in range(n)]
    if max(speeds) < 1e-6:
        return out

    amp_scale = [0.0] * n
    rate_scale = [0.0] * n
    for i in range(n):
        ratio = speeds[i] / base_speed
        if ratio <= 0.0:
            # Stopped: rest pose takes over regardless of gains.
            amp_scale[i] = 0.0
            rate_scale[i] = 0.0
        else:
            amp_scale[i] = max(0.0, min(max_amp, ratio ** g_amp))
            rate_scale[i] = max(0.0, min(max_freq, ratio ** g_freq))

    # Cumulative phase advance: dphi/dt = omega * (phase_rate_scale - 1).
    # Continuous distance-equivalent stride integration: no discrete stride jump.
    delta = [0.0] * n
    for i in range(1, n):
        r0 = omega * (rate_scale[i - 1] - 1.0)
        r1 = omega * (rate_scale[i] - 1.0)
        delta[i] = delta[i - 1] + 0.5 * (r0 + r1) * (ts[i] - ts[i - 1])

    dL = _fd(L, ts)
    dR = _fd(R, ts)

    for i in range(n):
        c = math.cos(delta[i])
        s = math.sin(delta[i])
        a = amp_scale[i]
        # Same linear phase-rotation operator on both legs preserves exact anti-phase.
        nl = a * (L[i] * c + (dL[i] / omega) * s)
        nr = a * (R[i] * c + (dR[i] / omega) * s)
        fr = out[i]
        if not isinstance(fr, dict):
            continue
        joints = fr.get("joints")
        if isinstance(joints, dict):
            for name, nv, ov in (("Left Leg", nl, L[i]), ("Right Leg", nr, R[i])):
                if nv == ov:
                    continue
                v = joints.get(name)
                if isinstance(v, (list, tuple)) and v:
                    nv_list = list(v)
                    nv_list[0] = nv
                    joints[name] = nv_list
        if rig == "R15":
            r15 = fr.get("r15_joints")
            if isinstance(r15, dict):
                for side, ov, nv in (("Left", L[i], nl), ("Right", R[i], nr)):
                    dsw = nv - ov
                    if dsw == 0.0:
                        continue
                    up = r15.get(side + "UpperLeg")
                    if isinstance(up, (list, tuple)) and up and _finite_number(up[0]):
                        u = list(up)
                        u[0] = float(up[0]) + dsw
                        r15[side + "UpperLeg"] = u
                    dk_actual = _knee_pred(nv) - _knee_pred(ov)
                    lo = r15.get(side + "LowerLeg")
                    if isinstance(lo, (list, tuple)) and lo and _finite_number(lo[0]):
                        old_k = float(lo[0])
                        new_k = max(-1.60, min(0.0, old_k + dk_actual))
                        dk_actual = new_k - old_k
                        k = list(lo)
                        k[0] = new_k
                        r15[side + "LowerLeg"] = k
                    ft = r15.get(side + "Foot")
                    if isinstance(ft, (list, tuple)) and ft and _finite_number(ft[0]):
                        f = list(ft)
                        f[0] = float(ft[0]) - 0.32 * dk_actual
                        r15[side + "Foot"] = f
    return out

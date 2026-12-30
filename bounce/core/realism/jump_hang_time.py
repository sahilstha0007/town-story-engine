"""08 jump-hang-time: floaty hold at the apex of a jump by warping pose time in the air.

Contract: .claude/skills/character-realism/SKILL.md
Reference: .claude/skills/character-realism/references/08_jump-hang-time.md
Source spec: SOURCE_PROMPTS_THREEJS.md "Hang Time" (word 7; gated off with params["enabled"]=False).

Detects the airborne window from root z above the pre-jump ground level (root z of frame 0), builds a continuous
monotone time map s(t) that is identity at the window endpoints and apex, slows pose evolution inside
a window around the apex, and speeds it up outside that window so the airborne duration is preserved. Every
output frame keeps its original timestamp (same frame count/fps) and samples the input pose (root, joints,
r15_joints) at s(t). Pure stdlib, deterministic, never mutates input.

Source translation: the three.js spec (metres, gravity 9.81 m/s^2 dropping to 4.7 below 2.4 m/s) slows the
recording by g_eff / 9.81, i.e. to 0.479x at the top; our hang_strength 0.6 gives k = 0.49 near the apex, and
flatten_z=False keeps the source track's own trajectory instead of re-integrating gravity.
"""
import bisect
import copy
import math

NAME = "jump-hang-time"
TITLE = "Jump apex hang time"
RIGS = ("R6", "R15")

# Source "Hang Time" reference constants (metres, m/s^2); documented, not re-integrated here.
SOURCE_GRAVITY_MPS2 = 9.81
SOURCE_HANG_GRAVITY_MPS2 = 4.7
SOURCE_HANG_TIME_SCALE = SOURCE_HANG_GRAVITY_MPS2 / SOURCE_GRAVITY_MPS2  # ~0.479 at the top of the arc

PARAMS = {
    "enabled": True,          # word-7 gate: False returns an exact copy of the input frames
    "hang_strength": 0.6,     # 0..1; 0 = no warp. 1 slows the apex window to 15% of normal rate
    "apex_window_frac": 0.4,  # fraction of airborne duration in the slowed apex window (0..1)
    "min_air_frames": 3,      # fewer airborne frames than this -> unchanged copy
    "flatten_z": False,       # optional: lift shoulders of the z arc toward the apex height (time warp only by default)
    "flatten_amount": 0.15,   # 0..1 strength of flatten_z
    "ground_eps": 1e-4,       # studs; tolerance above pre-jump ground level
}

_MAX_SLOW = 0.85  # at hang_strength=1 the apex time scale is 0.15, never a dead stop


def _copy(frames):
    return [copy.deepcopy(f) for f in frames]


def _float(v, default):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    return f if math.isfinite(f) else default


def _bool(v, default):
    if isinstance(v, str):
        s = v.strip().lower()
        if s in ("1", "true", "yes", "on"):
            return True
        if s in ("0", "false", "no", "off"):
            return False
        return default
    if v is None:
        return default
    return bool(v)


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def _blend_list(a, b, w):
    n = max(len(a), len(b))
    return [
        (a[i] if i < len(a) else 0.0) + ((b[i] if i < len(b) else 0.0) - (a[i] if i < len(a) else 0.0)) * w
        for i in range(n)
    ]


def _blend_joints(d0, d1, w, template):
    # Output keys follow the destination frame's template; joints absent in a neighbour default to zeros.
    out = {}
    for k in set(template):
        v0 = d0.get(k, [0.0, 0.0, 0.0])
        v1 = d1.get(k, [0.0, 0.0, 0.0])
        out[k] = _blend_list(v0, v1, w)
    return out


def _sample(frames, times, j, s):
    """Frame at target index j whose pose is sampled from the source track at time s."""
    n = len(frames)
    if s <= times[0]:
        out = copy.deepcopy(frames[0])
        if "t" in frames[j]:
            out["t"] = frames[j]["t"]
        return out
    if s >= times[-1]:
        out = copy.deepcopy(frames[-1])
        if "t" in frames[j]:
            out["t"] = frames[j]["t"]
        return out
    i = bisect.bisect_right(times, s) - 1
    i = max(0, min(n - 2, i))
    t0, t1 = times[i], times[i + 1]
    w = 0.0 if t1 <= t0 else _clamp((s - t0) / (t1 - t0), 0.0, 1.0)
    f0, f1 = frames[i], frames[i + 1]
    out = copy.deepcopy(frames[j])
    if "root" in frames[j]:
        r0 = f0.get("root", [0.0, 0.0, 0.0, 0.0])
        r1 = f1.get("root", [0.0, 0.0, 0.0, 0.0])
        out["root"] = _blend_list(r0, r1, w)
    if "joints" in frames[j]:
        out["joints"] = _blend_joints(f0.get("joints", {}), f1.get("joints", {}), w, frames[j].get("joints", {}))
    if "r15_joints" in frames[j]:
        out["r15_joints"] = _blend_joints(
            f0.get("r15_joints", {}), f1.get("r15_joints", {}), w, frames[j].get("r15_joints", {})
        )
    return out


def _root_z(frame):
    root = frame.get("root")
    if isinstance(root, (list, tuple)) and len(root) >= 3:
        return _float(root[2], 0.0)
    return 0.0


def apply(frames, rig="R6", params=None):
    """Return a new list of pose frames with a floaty apex time warp. Never mutates input."""
    if not frames:
        return []
    if rig not in RIGS:
        return _copy(frames)
    if len(frames) < 4:
        return _copy(frames)

    p = dict(PARAMS)
    if params:
        p.update(params)
    if not _bool(p.get("enabled"), PARAMS["enabled"]):
        return _copy(frames)  # word 7 off
    hs = _clamp(_float(p.get("hang_strength"), PARAMS["hang_strength"]), 0.0, 1.0)
    frac = _clamp(_float(p.get("apex_window_frac"), PARAMS["apex_window_frac"]), 0.0, 1.0)
    min_air = max(1, int(_float(p.get("min_air_frames"), PARAMS["min_air_frames"])))
    eps = max(0.0, _float(p.get("ground_eps"), PARAMS["ground_eps"]))
    flatten = _bool(p.get("flatten_z"), PARAMS["flatten_z"])
    flatten_amt = _clamp(_float(p.get("flatten_amount"), PARAMS["flatten_amount"]), 0.0, 1.0)

    n = len(frames)
    times = [_float(f.get("t"), i / 30.0) for i, f in enumerate(frames)]
    for i in range(n - 1):
        if times[i + 1] <= times[i]:
            return _copy(frames)  # non-increasing timestamps: leave untouched

    zs = [_root_z(f) for f in frames]
    ground = zs[0]
    peak = max(zs)
    peak_idx = zs.index(peak)
    if peak - ground <= eps:
        return _copy(frames)

    # contiguous airborne run around the apex, where z > pre-jump ground + eps
    i0 = peak_idx
    while i0 > 0 and zs[i0 - 1] > ground + eps:
        i0 -= 1
    i1 = peak_idx + 1
    while i1 < n and zs[i1] > ground + eps:
        i1 += 1
    if i0 <= 0:
        return _copy(frames)  # no pre-jump ground frame to anchor the window
    air_frames = i1 - i0
    if air_frames < min_air:
        return _copy(frames)

    t0 = times[i0 - 1]                    # last ground frame before takeoff
    t1 = times[i1] if i1 < n else times[-1]  # first ground frame after landing (or clip end)
    ta = times[peak_idx]
    if t1 <= t0:
        return _copy(frames)

    if hs <= 0.0 and not flatten:
        return _copy(frames)

    total = t1 - t0
    hw = 0.5 * frac * total
    a = ta - min(hw, 0.5 * (ta - t0))
    b = ta + min(hw, 0.5 * (t1 - ta))
    k = 1.0 - hs * _MAX_SLOW
    sa = ta - k * (ta - a)
    sb = ta + k * (b - ta)

    def warp(t):
        if t <= t0 or t >= t1:
            return t
        if t < a:
            return t0 + (sa - t0) * (t - t0) / (a - t0)
        if t <= ta:
            return sa + k * (t - a)
        if t <= b:
            return sb + k * (t - b)
        return sb + (t1 - sb) * (t - b) / (t1 - b)

    out = []
    for j in range(n):
        t = times[j]
        if t <= t0 or t >= t1:
            out.append(copy.deepcopy(frames[j]))
            continue
        s = warp(t)
        if abs(s - t) <= 1e-12:
            out.append(copy.deepcopy(frames[j]))
        else:
            out.append(_sample(frames, times, j, s))

    if flatten and flatten_amt > 0.0 and b > a:
        for j, t in enumerate(times):
            if not (a < t < b):
                continue
            root = out[j].get("root")
            if not isinstance(root, list) or len(root) < 3:
                continue
            if t <= ta and ta > a:
                x = _clamp((t - a) / (ta - a), 0.0, 1.0)
                w = 0.5 - 0.5 * math.cos(math.pi * x)
            elif b > ta:
                x = _clamp((b - t) / (b - ta), 0.0, 1.0)
                w = 0.5 - 0.5 * math.cos(math.pi * x)
            else:
                w = 0.0
            z = _float(root[2], 0.0)
            lift = flatten_amt * w * max(0.0, peak - z)
            root[2] = z + lift
    return out

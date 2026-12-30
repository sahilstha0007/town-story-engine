"""Inertialization: blend from the current pose + velocity into a target clip/pose with decaying offsets.

Pure-Python solver (stdlib only). Contract: see .claude/skills/character-realism/SKILL.md.
Pose frames: {"t": sec, "root": [x, y, z, yaw], "joints": {...}, "r15_joints": {...}} (root studs/radians,
joints radians). Every numeric field except "t" is blended generically (root, joints, r15_joints, any extra
secondary lists such as staff/cape vectors); strings/bools/None are preserved untouched. A numeric path
missing from a pose reads as 0.0 (the framework's missing-joint default), and a single target pose dict never
injects new paths.

params["transitions"]: list of
    {"t": blend start sec, "duration": sec,
     "target": list of pose frames (incoming clip; frame index k after the blend start maps to target[k])
               OR a single target pose dict (constant target, target velocity 0),
     "bounce": optional per-transition override (default params["bounce"]),
     "durations": optional per-group override of params["durations"],
     "clear_fall_velocity": optional per-transition override of params["clear_fall_velocity"]}
params["durations"]: optional mapping group -> seconds ("legs", "upper", "staff", "hips", "velocity").
    Missing groups fall back to the transition "duration" (backward compatible).
params["clear_fall_velocity"]: if True, discard the outgoing root z velocity offset at the seam (use on
    landing so falling speed does not push the shoes into the roof).
Transitions are applied in ascending t order; overlapping transitions chain (each measures its offsets from
the already-blended frames). Frames before t are untouched.

Source spec (three.js course, "Inertialization"): pose and speed leftovers die on a soft curve, per-group
source durations legs=.4, upper=.46, staff=.5, hips=.55 and velocity=.2 s (see SOURCE_DURATIONS); on landing
the falling speed is forgotten. R6/R15 pose frames have no separate staff bone or physical hip-height DOF,
so those source channels only apply via caller-supplied generic numeric paths (e.g. an extra "staff" list);
no synthetic bones or height clamps are invented here. Foot plants/steps (4 cm clearance, 25 cm step) and the
20 cm guard-jump acceptance number are scene-level checks owned by foot locking / ground constraints, not
this pose-space solver.
"""
import copy
import math

NAME = "inertialization"
TITLE = "Inertialization pose blending"
RIGS = ("R6", "R15")

PARAMS = {
    "transitions": [],          # list of transition dicts, see module docstring
    "bounce": 0.0,              # >= 0; 0 = standard inertialization, small (e.g. 0.1-0.3) adds bounded overshoot
    "durations": None,          # optional {legs, upper, staff, hips, velocity} sec; None = use "duration"
    "clear_fall_velocity": False,  # True = drop outgoing root z velocity offset at the seam (landing)
}

# Per-group decay times from the reference spec, in seconds. Pass as params["durations"] to opt in.
SOURCE_DURATIONS = {
    "legs": 0.4,
    "upper": 0.46,
    "staff": 0.5,
    "hips": 0.55,
    "velocity": 0.2,
}

_EPS = 1e-9
_YAW_PATH = ("root", 3)
_FALL_PATH = ("root", 2)
_GROUP_KEYS = ("legs", "upper", "staff", "hips", "velocity")
_MAX_BOUNCE = 1.0


def _finite(val, default=None):
    """Return a finite float, or default for missing/bool/NaN/Inf/non-numeric values."""
    if isinstance(val, bool):
        return default
    try:
        v = float(val)
    except (TypeError, ValueError):
        return default
    return v if math.isfinite(v) else default


def _delta(path, a, b):
    d = a - b
    if path == _YAW_PATH:
        d = (d + math.pi) % (2.0 * math.pi) - math.pi
    return d


def _path_group(path):
    """Map a flattened path to a source-spec decay group (legs/upper/staff/hips)."""
    for key in path:
        if isinstance(key, str) and "staff" in key.lower():
            return "staff"
    if path and path[0] == "root":
        return "hips"
    names = [k for k in path if isinstance(k, str)]
    if len(names) >= 2:
        low = names[1].lower()
        if any(tok in low for tok in ("leg", "foot", "toe", "knee", "thigh", "shin")):
            return "legs"
        if "lowertorso" in low or "pelvis" in low or "hip" in low:
            return "hips"
    return "upper"


def _flatten(obj, prefix, out):
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        out[prefix] = float(obj)
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            _flatten(v, prefix + (i,), out)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if not prefix and k == "t":
                continue
            _flatten(v, prefix + (k,), out)


def _flat_frame(fr):
    out = {}
    if isinstance(fr, dict):
        _flatten(fr, (), out)
    return out


def _set_path(obj, path, val):
    cur = obj
    for idx, key in enumerate(path[:-1]):
        nxt = path[idx + 1]
        if isinstance(key, int):
            while len(cur) <= key:
                cur.append(None)
            if not isinstance(cur[key], (dict, list)):
                cur[key] = [] if isinstance(nxt, int) else {}
            cur = cur[key]
        else:
            if not isinstance(cur.get(key), (dict, list)):
                cur[key] = [] if isinstance(nxt, int) else {}
            cur = cur[key]
    last = path[-1]
    if isinstance(last, int):
        while len(cur) <= last:
            cur.append(0.0)
        cur[last] = float(val)
    else:
        cur[last] = float(val)


def _pose_decay(u, bounce):
    """Offset envelope: 1 at u=0 -> 0 at u=1 with zero slope at both ends (1 - smootherstep).
    Optional bounce adds a bounded wobble that also has zero value and zero slope at both ends."""
    if u <= 0.0:
        return 1.0
    if u >= 1.0:
        return 0.0
    val = 1.0 - u * u * u * (10.0 + u * (-15.0 + 6.0 * u))
    if bounce:
        # u^2 (1-u)^2 makes value and slope zero at both ends; 16 normalises peak wobble to <= bounce.
        val += bounce * 16.0 * u * u * (1.0 - u) * (1.0 - u) * math.sin(2.0 * math.pi * u)
    return val


def _vel_decay(u):
    """Integral of the velocity offset: 0 at u=0 with slope 1, 0 value+slope at u=1."""
    if u <= 0.0 or u >= 1.0:
        return 0.0
    return u * (1.0 - u) * (1.0 - u)


def _parse_durations(mapping):
    out = {}
    if isinstance(mapping, dict):
        for key in _GROUP_KEYS:
            v = _finite(mapping.get(key))
            if v is not None:
                out[key] = max(0.0, v)
    return out


def _apply_one(out, ts, tr, default_bounce, default_durations, default_clear_fall):
    if not isinstance(tr, dict):
        return
    t0 = _finite(tr.get("t", 0.0))
    if t0 is None:
        return
    dur = _finite(tr.get("duration", 0.0))
    if dur is None:
        return
    dur = max(0.0, dur)
    target = tr.get("target")
    if target is None:
        return
    n = len(out)
    i0 = None
    for i in range(n):
        if ts[i] >= t0 - _EPS:
            i0 = i
            break
    if i0 is None:
        return

    bounce = _finite(tr.get("bounce", default_bounce), 0.0)
    bounce = max(0.0, min(_MAX_BOUNCE, bounce))

    durations = dict(default_durations)
    if isinstance(tr.get("durations"), dict):
        durations.update(_parse_durations(tr["durations"]))
    clear_fall = tr.get("clear_fall_velocity", default_clear_fall)
    clear_fall = clear_fall if isinstance(clear_fall, bool) else bool(clear_fall)

    # target as a list of pose frames (clip) or a single pose dict (constant target)
    if isinstance(target, (list, tuple)):
        tlist = list(target)
        if not tlist:
            return
        is_clip = True
        tflats = [_flat_frame(f) for f in tlist]
        tt0 = _finite(tlist[0].get("t")) if isinstance(tlist[0], dict) else None
        tt1 = _finite(tlist[1].get("t")) if len(tlist) > 1 and isinstance(tlist[1], dict) else None
        dt_tgt = (tt1 - tt0) if (tt0 is not None and tt1 is not None) else 0.0
        if dt_tgt <= _EPS:
            dt_tgt = (ts[i0 + 1] - ts[i0]) if i0 + 1 < n and ts[i0 + 1] > ts[i0] else 1.0 / 30.0
    elif isinstance(target, dict):
        tflats = [_flat_frame(target)]
        is_clip = False
        dt_tgt = 0.0
    else:
        return

    def tgt_at(k):
        if is_clip:
            return tflats[min(k, len(tflats) - 1)]
        return tflats[0]

    # paths: frame keys (+ target keys for clips); a single pose dict never injects new rig bones
    f_flat_prev = _flat_frame(out[i0 - 1]) if i0 > 0 else {}
    tgt0 = tgt_at(0)
    if is_clip:
        paths = list(f_flat_prev.keys())
        seen = set(paths)
        for tf in tflats:
            for pth in tf:
                if pth not in seen:
                    seen.add(pth)
                    paths.append(pth)
        for i in range(i0, n):
            for pth in _flat_frame(out[i]):
                if pth not in seen:
                    seen.add(pth)
                    paths.append(pth)
    else:
        paths = list(f_flat_prev.keys())
        if i0 < n:
            seen = set(paths)
            for pth in _flat_frame(out[i0]):
                if pth not in seen:
                    seen.add(pth)
                    paths.append(pth)

    # pose offset d0 = pose(t-) - target(t) and velocity offset v0 = v_current - v_target
    if i0 > 0:
        cur0 = f_flat_prev
        if i0 > 1:
            prev2 = _flat_frame(out[i0 - 2])
            dt_pre = ts[i0 - 1] - ts[i0 - 2]
            if dt_pre <= _EPS:
                dt_pre = 0.0
        else:
            prev2 = None
            dt_pre = 0.0
    else:
        cur0 = {}
        prev2 = None
        dt_pre = 0.0

    d0 = {}
    v0 = {}
    for pth in paths:
        if pth not in cur0:
            # path only exists in the target: no outgoing pose/velocity to carry over
            d0[pth] = 0.0
            v0[pth] = 0.0
            continue
        c0 = cur0[pth]
        g0 = tgt0.get(pth, 0.0)
        d0[pth] = _delta(pth, c0, g0)
        if dt_pre > 0.0:
            c1 = prev2.get(pth, c0)
            v_cur = _delta(pth, c0, c1) / dt_pre
        else:
            v_cur = 0.0
        if is_clip and len(tflats) > 1:
            g1 = tflats[1].get(pth, g0)
            v_tgt = _delta(pth, g1, g0) / dt_tgt
        else:
            v_tgt = 0.0
        v0[pth] = v_cur - v_tgt
    if clear_fall and _FALL_PATH in v0:
        v0[_FALL_PATH] = 0.0

    # Resolve per-path decay lengths. With no explicit durations every channel uses "duration".
    timing = {}
    for pth in paths:
        group = _path_group(pth)
        d_pose = durations.get(group, dur)
        d_vel = durations["velocity"] if "velocity" in durations else d_pose
        timing[pth] = (d_pose, d_vel)

    for i in range(i0, n):
        k = i - i0
        tgt = tgt_at(k)
        fr = out[i]
        if not isinstance(fr, dict):
            fr = out[i] = {}
        elapsed = ts[i] - t0
        for pth in paths:
            g0 = tgt.get(pth, 0.0)
            d_pose, d_vel = timing[pth]
            if d_pose <= _EPS:
                val = g0
            else:
                val = g0 + d0[pth] * _pose_decay(elapsed / d_pose, bounce)
            if d_vel > _EPS and elapsed > 0.0:
                val += v0[pth] * d_vel * _vel_decay(elapsed / d_vel)
            _set_path(fr, pth, val)


def apply(frames, rig="R6", params=None):
    """Return new pose frames with inertialized transitions. Never mutates input; deterministic."""
    out = copy.deepcopy(list(frames or []))
    if not out or rig not in RIGS:
        return out
    p = dict(PARAMS)
    if params:
        p.update(params)
    transitions = p.get("transitions") or []
    if not transitions:
        return out
    default_bounce = _finite(p.get("bounce", 0.0), 0.0)
    default_durations = _parse_durations(p.get("durations"))
    default_clear_fall = bool(p.get("clear_fall_velocity", False))
    ts = []
    for i, fr in enumerate(out):
        t = _finite(fr.get("t")) if isinstance(fr, dict) else None
        ts.append(t if t is not None else i / 30.0)

    ordered = []
    for tr in transitions:
        if not isinstance(tr, dict):
            continue
        t0 = _finite(tr.get("t", 0.0))
        if t0 is None:
            continue
        ordered.append((t0, tr))
    ordered.sort(key=lambda item: item[0])
    for _, tr in ordered:
        _apply_one(out, ts, tr, default_bounce, default_durations, default_clear_fall)
    return out

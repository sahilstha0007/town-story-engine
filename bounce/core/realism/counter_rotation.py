"""Counter-rotation: shoulders (chest) vs hips (pelvis) twist/roll.

Driven by (a) stride = Left Leg swing - Right Leg swing, (b) root yaw rate (turns), and (c) existing
Torso twist (punches/gestures). Adds opposite-sign twist offsets to pelvis and chest, with a phase-lagged
upper body, a subtle opposite roll counter, and a head counter-turn so the face keeps pointing forward.

Source spec: .claude/skills/character-realism/references/SOURCE_PROMPTS_THREEJS.md (Counter-Rotation):
hips up to 14 deg to each side, shoulders up to 14 deg the other way (24-32 deg apart at full stride),
hips ~0.14 stride earlier than shoulders, turn shared hips/spine/chest, arms follow shoulders, head turned
back so <= 7 deg of face yaw remains.

R15 hierarchy (prashna_r15): LowerTorso (root, pelvis; carries legs) -> UpperTorso (spine/chest; carries
arms + head) -> Head. Local UpperTorso twist is relative to the pelvis, so world shoulder yaw is
LowerTorso.z + UpperTorso.z. We apply pelvis world twist L = hip_share * C and local chest twist
U = -C_lagged; world shoulder twist is therefore -(1 - hip_share) * C_lagged (at default hip_share 0.5
and C = 28 deg: hips +14 deg, shoulders -14 deg, 28 deg apart). R6 has one Torso bone (no pelvis): the
chest/shoulder share is applied to Torso and Head cancels it; the pelvis share is clamped away.

Arms are children of Torso (R6) / UpperTorso (R15), so they inherit the shoulder twist without local edits.
Turning the pelvis carries the legs; feet/knees are not re-solved here, so run foot_locking after this pass.

Pure stdlib, deterministic, never mutates the input. Missing bones default to [0, 0, 0] or the renderer's
40/60 Torso split; missing Head on R15 leaves the residual chest yaw uncorrected (documented clamp).
"""
import copy
import math

NAME = "counter-rotation"
TITLE = "Shoulder/hip counter-rotation"
RIGS = ("R6", "R15")

PARAMS = {
    "stride_twist_deg": 28.0,  # deg of pelvis-vs-chest relative twist per rad of (Left Leg swing - Right Leg swing)
    "turn_twist_deg": 10.0,    # deg per rad of root yaw step normalized to a 30 fps frame
    "punch_twist_deg": 20.0,   # deg per rad of existing Torso twist (opposes the chest lead)
    "hip_share": 0.50,         # fraction of relative twist carried by pelvis as world yaw; shoulders get 1 - hip_share
    "roll_ratio": 0.25,        # subtle roll counter relative to twist
    "lag_frames": 3.0,         # upper-body phase lag in 30 fps frames (~0.14 stride on a 21-frame run cycle)
    "max_twist_deg": 28.0,     # clamp on |pelvis-vs-chest relative twist|; 28 deg = 14 deg each side at 0.5 share
    "head_counter": 1.0,       # fraction of shoulder world yaw cancelled by the head (1.0 = 0 deg residual)
}

_FPS = 30.0
_LOWER_SPLIT = 0.4  # renderer R15 Torso split fallback (bounce/render/blender_render.py)
_UPPER_SPLIT = 0.6


def _f(v, default=0.0):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return default
    return v if math.isfinite(v) else default


def _params(params):
    p = dict(PARAMS)
    if isinstance(params, dict):
        for k in PARAMS:
            if k in params and params[k] is not None:
                p[k] = _f(params[k], PARAMS[k])
    p["hip_share"] = max(0.0, min(1.0, p["hip_share"]))
    p["roll_ratio"] = max(0.0, p["roll_ratio"])
    p["lag_frames"] = max(0.0, p["lag_frames"])
    p["max_twist_deg"] = max(0.0, p["max_twist_deg"])
    p["head_counter"] = max(0.0, min(1.0, p["head_counter"]))
    return p


def _vec3(container, name):
    v = container.get(name) if isinstance(container, dict) else None
    if isinstance(v, (list, tuple)):
        return [_f(v[i]) if i < len(v) else 0.0 for i in range(3)]
    return [0.0, 0.0, 0.0]


def _wrap_pi(a):
    return math.atan2(math.sin(a), math.cos(a))


def _frame_t(fr):
    return _f(fr.get("t"), 0.0) if isinstance(fr, dict) else 0.0


def _yaw_steps(frames):
    """Root yaw change per frame, normalized to a 30 fps step (radians). Centered differences."""
    n = len(frames)
    ts = [_frame_t(fr) for fr in frames]
    yaws = []
    for fr in frames:
        root = fr.get("root") if isinstance(fr, dict) else None
        yaws.append(_f(root[3]) if isinstance(root, (list, tuple)) and len(root) > 3 else 0.0)
    steps = [0.0] * n
    if n < 2:
        return steps
    for i in range(n):
        if i == 0:
            j0, j1 = 0, 1
        elif i == n - 1:
            j0, j1 = n - 2, n - 1
        else:
            j0, j1 = i - 1, i + 1
        dt = ts[j1] - ts[j0]
        if dt > 1e-9:
            steps[i] = _wrap_pi(yaws[j1] - yaws[j0]) / dt / _FPS
    return steps


def _drive(fr, yaw_step, p):
    joints = fr.get("joints") if isinstance(fr.get("joints"), dict) else {}
    lleg = _vec3(joints, "Left Leg")
    rleg = _vec3(joints, "Right Leg")
    torso = _vec3(joints, "Torso")
    stride = lleg[0] - rleg[0]
    twist = torso[2]
    return (math.radians(p["stride_twist_deg"]) * stride
            + math.radians(p["turn_twist_deg"]) * yaw_step
            - math.radians(p["punch_twist_deg"]) * twist)


def _lagged(ts, vals, lag_sec):
    """Sample vals at ts[i] - lag_sec (linear interpolation, clamped to the first/last frame)."""
    if not vals or lag_sec <= 0.0:
        return list(vals)
    out = []
    n = len(vals)
    for i in range(n):
        q = ts[i] - lag_sec
        if q <= ts[0]:
            out.append(vals[0])
            continue
        if q >= ts[-1]:
            out.append(vals[-1])
            continue
        k = 0
        while k < n - 2 and ts[k + 1] < q:
            k += 1
        dt = ts[k + 1] - ts[k]
        u = 0.0 if dt <= 1e-9 else (q - ts[k]) / dt
        out.append(vals[k] + (vals[k + 1] - vals[k]) * u)
    return out


def _add(mapping, name, dy, dz):
    v = _vec3(mapping, name)
    v[1] += dy
    v[2] += dz
    mapping[name] = v


def apply(frames, rig="R6", params=None):
    """Return a new list of pose frames with additive pelvis/chest counter-rotation; input is never mutated."""
    if not frames:
        return []
    out = copy.deepcopy(list(frames))
    if rig not in RIGS:
        return out
    p = _params(params)
    max_rad = math.radians(p["max_twist_deg"])

    ts = [_frame_t(fr) for fr in out]
    yaw_steps = _yaw_steps(out)
    drives = []
    for fr, ys in zip(out, yaw_steps):
        d = _drive(fr, ys, p) if isinstance(fr, dict) else 0.0
        drives.append(max(-max_rad, min(max_rad, d)))
    upper_drives = _lagged(ts, drives, p["lag_frames"] / _FPS)

    h = p["hip_share"]
    roll = p["roll_ratio"]
    head_k = p["head_counter"]
    for fr, c_lo, c_up in zip(out, drives, upper_drives):
        if not isinstance(fr, dict):
            continue
        if abs(c_lo) < 1e-12 and abs(c_up) < 1e-12:
            continue
        # World twists: pelvis L = h * C; shoulders S = L - C_lagged = -(1 - h) * C_lagged.
        lower_tw = h * c_lo
        shoulder_world_tw = lower_tw - c_up
        # R15 local chest delta relative to pelvis (hierarchy accumulates L + U = S).
        upper_tw = -c_up
        # Roll counter: opposite-sign roll at pelvis and shoulder world level.
        lower_ro = -roll * lower_tw
        shoulder_world_ro = -roll * shoulder_world_tw
        upper_ro = shoulder_world_ro - lower_ro

        if rig == "R6":
            joints = fr.get("joints")
            if not isinstance(joints, dict):
                joints = {}
                fr["joints"] = joints
            # R6 has no pelvis bone: Torso carries the shoulder world twist.
            _add(joints, "Torso", shoulder_world_ro, shoulder_world_tw)
            _add(joints, "Head", 0.0, -head_k * shoulder_world_tw)
        else:
            r15 = fr.get("r15_joints")
            if not isinstance(r15, dict):
                r15 = {}
                fr["r15_joints"] = r15
            joints = fr.get("joints") if isinstance(fr.get("joints"), dict) else {}
            base = _vec3(joints, "Torso")
            lower = (_vec3(r15, "LowerTorso") if "LowerTorso" in r15
                     else [_LOWER_SPLIT * base[0], _LOWER_SPLIT * base[1], _LOWER_SPLIT * base[2]])
            upper = (_vec3(r15, "UpperTorso") if "UpperTorso" in r15
                     else [_UPPER_SPLIT * base[0], _UPPER_SPLIT * base[1], _UPPER_SPLIT * base[2]])
            lower[1] += lower_ro
            lower[2] += lower_tw
            upper[1] += upper_ro
            upper[2] += upper_tw
            r15["LowerTorso"] = lower
            r15["UpperTorso"] = upper
            # Head counter-turn: cancel head_k of the shoulder world yaw delta.
            head_dz = -head_k * shoulder_world_tw
            if head_dz != 0.0:
                _add(joints, "Head", 0.0, head_dz)
                if "Head" in r15:
                    # renderer applies r15_joints overrides last, so land the counter there too
                    _add(r15, "Head", 0.0, head_dz)
    return out

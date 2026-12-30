"""Jump anticipation (feature 07): detect takeoff and add a crouch before it.

Pure stdlib, deterministic, copies input. Source spec:
.claude/skills/character-realism/references/SOURCE_PROMPTS_THREEJS.md (Anticipation).
Reference: .claude/skills/character-realism/references/07_jump-anticipation.md.
"""
import copy
import math

NAME = "jump-anticipation"
TITLE = "Jump anticipation crouch"
RIGS = ("R6", "R15")

PARAMS = {
    # Source timing at 30 fps: left foot down -> hips lowest at 0.30 s -> right toe-off at 0.47 s.
    "anticipation_frames": 14,  # 0.47 s before takeoff
    "crouch_depth": 0.35,       # studs, root.z sink at peak
    "torso_pitch_deg": 28.0,    # forward torso pitch at peak
    "knee_bend_deg": 55.0,      # R15 knee bend; R6 maps to leg swing/splay
    "arm_back_deg": 45.0,       # arms swing back at peak
    "release_frames": 5,        # 0.17 s drive/release from peak back to takeoff pose
    "ease": "smooth",           # smooth | linear | in | out | heavy
    "air_threshold": 0.12,      # studs above ground baseline to count as airborne
    "min_air_frames": 3,        # consecutive airborne frames needed for a takeoff
}

_EASES = ("smooth", "linear", "in", "out", "heavy")
_SEMANTIC = ("Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg")


def _ease(u, kind):
    u = max(0.0, min(1.0, u))
    if kind == "linear":
        return u
    if kind == "in":
        return u * u
    if kind == "out":
        return 1.0 - (1.0 - u) * (1.0 - u)
    if kind == "heavy":
        return u * u * u
    return u * u * (3.0 - 2.0 * u)


def _param(p, key, cast=float):
    try:
        return cast(p[key])
    except (TypeError, ValueError, OverflowError):
        return cast(PARAMS[key])


def _root_z(frame):
    root = frame.get("root") if isinstance(frame, dict) else None
    if isinstance(root, (list, tuple)) and len(root) >= 3:
        try:
            return float(root[2])
        except (TypeError, ValueError):
            return 0.0
    return 0.0


def _root_list(frame):
    """Return frame['root'] as a mutable 4-list, preserving existing valid values."""
    root = frame.get("root")
    vals = [0.0, 0.0, 0.0, 0.0]
    if isinstance(root, (list, tuple)):
        for i in range(min(4, len(root))):
            try:
                vals[i] = float(root[i])
            except (TypeError, ValueError):
                pass
    frame["root"] = vals
    return vals


def _vec3(mapping, key):
    """Return mapping[key] as a mutable 3-list, preserving valid components."""
    v = mapping.get(key)
    out = [0.0, 0.0, 0.0]
    if isinstance(v, (list, tuple)):
        for i in range(min(3, len(v))):
            try:
                out[i] = float(v[i])
            except (TypeError, ValueError):
                pass
    mapping[key] = out
    return out


def _find_takeoff(zs, threshold, min_air):
    """Index of the first frame of the first sustained airborne run, or None."""
    n = len(zs)
    if n < min_air + 1:
        return None
    base = zs[0]
    i = 1
    while i < n:
        if zs[i] - base > threshold:
            j = i
            while j < n and zs[j] - base > threshold:
                j += 1
            if j - i >= min_air:
                return i
            i = j
        else:
            i += 1
    return None


def _add(vec, idx, delta):
    vec[idx] += delta


def apply(frames, rig="R6", params=None):
    """Return a new list of pose frames with a crouch anticipation before takeoff."""
    if not frames:
        return []
    out = copy.deepcopy(list(frames))
    rig_name = str(rig).strip().upper() if rig is not None else ""
    if rig_name not in RIGS or len(out) < 3:
        return out

    p = dict(PARAMS)
    if isinstance(params, dict):
        for key in PARAMS:
            if key in params:
                p[key] = params[key]

    depth = max(0.0, _param(p, "crouch_depth"))
    n_ant = int(_param(p, "anticipation_frames", int))
    if depth <= 0.0 or n_ant <= 0:
        return out
    pitch = math.radians(_param(p, "torso_pitch_deg"))
    knee = math.radians(_param(p, "knee_bend_deg"))
    arm = math.radians(_param(p, "arm_back_deg"))
    n_rel = int(_param(p, "release_frames", int))
    ease = p.get("ease") if p.get("ease") in _EASES else "smooth"
    threshold = max(0.0, _param(p, "air_threshold"))
    min_air = max(1, int(_param(p, "min_air_frames", int)))

    zs = [_root_z(f) for f in out]
    takeoff = _find_takeoff(zs, threshold, min_air)
    if takeoff is None:
        return out

    baseline = zs[0]
    start = max(0, takeoff - n_ant)
    window = list(range(start, takeoff))
    if not window:
        return out

    # Blend rule: an existing root-z dip in the window already anticipates the jump;
    # only add the residual so the total dip never double-dips past crouch_depth.
    existing_dip = max(0.0, baseline - min(zs[i] for i in window))
    residual = max(0.0, 1.0 - existing_dip / depth)
    if residual <= 1e-3:
        return out

    span = len(window)
    n_rel = max(0, min(span - 1, n_rel))
    # release_frames=0 keeps the full crouch on the last pre-takeoff frame (peak=span-1).
    peak = max(0, span - max(1, n_rel))
    is_r15 = rig_name == "R15"

    for k, idx in enumerate(window):
        if k <= peak:
            w = _ease(k / peak, ease) if peak > 0 else 1.0
        else:
            v = (k - peak) / float(max(1, span - peak))
            w = 1.0 - _ease(v, ease)
        w *= residual
        if w <= 1e-9:
            continue
        fr = out[idx]
        if not isinstance(fr, dict):
            continue

        root = _root_list(fr)
        root[2] -= depth * w
        # x, y, yaw are never touched.

        joints = fr.get("joints")
        if not isinstance(joints, dict):
            joints = {}
            fr["joints"] = joints
        for name in _SEMANTIC:
            _vec3(joints, name)

        # Torso pitches forward: Torso euler x = -pitch (anim.joint_eulers).
        _add(joints["Torso"], 0, -pitch * w)
        # Head counter-rotates slightly to keep the gaze level.
        _add(joints["Head"], 0, 0.35 * pitch * w)
        # Arms swing back (negative swing), slightly out.
        _add(joints["Left Arm"], 0, -arm * w)
        _add(joints["Right Arm"], 0, -arm * w)
        _add(joints["Left Arm"], 1, 0.15 * arm * w)
        _add(joints["Right Arm"], 1, -0.15 * arm * w)

        if not is_r15:
            # R6 has no knees: knee_bend_deg clamps to staggered leg swing + outward splay.
            _add(joints["Left Leg"], 0, 0.5 * knee * w)
            _add(joints["Right Leg"], 0, -0.3 * knee * w)
            _add(joints["Left Leg"], 1, 0.25 * knee * w)
            _add(joints["Right Leg"], 1, -0.25 * knee * w)
            continue

        r15 = fr.get("r15_joints")
        if not isinstance(r15, dict):
            r15 = {}
            fr["r15_joints"] = r15

        # Explicit r15_joints override semantic/procedural values last in the renderer,
        # so add the same delta to any explicit bone that is already present.
        for bone, share in (("LowerTorso", 0.4), ("UpperTorso", 0.6)):
            if bone in r15:
                _add(_vec3(r15, bone), 0, -share * pitch * w)
        if "Head" in r15:
            _add(_vec3(r15, "Head"), 0, 0.35 * pitch * w)
        if "LeftUpperArm" in r15:
            v = _vec3(r15, "LeftUpperArm")
            _add(v, 0, -arm * w)
            _add(v, 1, 0.15 * arm * w)
        if "RightUpperArm" in r15:
            v = _vec3(r15, "RightUpperArm")
            _add(v, 0, -arm * w)
            _add(v, 1, -0.15 * arm * w)

        # Semantic legs stay in sync for stride/grounding; both flex forward in the crouch.
        _add(joints["Left Leg"], 0, 0.5 * knee * w)
        _add(joints["Right Leg"], 0, 0.5 * knee * w)

        # Only leg bones are created: elbows/wrists stay procedural when r15_joints is absent.
        for side, leg_name in (("Left", "Left Leg"), ("Right", "Right Leg")):
            uk, lk, fk = side + "UpperLeg", side + "LowerLeg", side + "Foot"
            had = (uk in r15, lk in r15, fk in r15)
            up = _vec3(r15, uk)
            lo = _vec3(r15, lk)
            ft = _vec3(r15, fk)
            if had[0]:
                _add(up, 0, 0.5 * knee * w)
            else:
                up[0] = joints[leg_name][0]
            if had[1]:
                _add(lo, 0, -knee * w)
            else:
                lo[0] = -knee * w
            if had[2]:
                _add(ft, 0, 0.5 * knee * w)
            else:
                # Flat sole: upper + lower + foot = 0.
                ft[0] = -(up[0] + lo[0])

    return out

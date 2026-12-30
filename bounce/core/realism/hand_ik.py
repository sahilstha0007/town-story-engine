"""Hand IK: place a hand on a world target (ground plant, wall touch, held object).

Pure-Python solver (stdlib only). Contract: see .claude/skills/character-realism/SKILL.md.
Pose frame: root [x, y, z, yaw] (studs, radians; yaw 0 faces +y, x right, z up), semantic joints and
optional r15_joints (radians, Blender XYZ euler = Rz*Ry*Rx in the parent frame, rest limb direction -z).

R15: analytic 2-bone arm IK (shoulder -> wrist via law of cosines + pole plane) writing
Left/RightUpperArm, Left/RightLowerArm, Left/RightHand into r15_joints. Torso is assumed upright; shoulder
anchor comes from root + yaw + fixed shoulder offset (see PARAMS). palm_down orients the hand and optional
per-target pitch (degrees, positive = fingers below flat) tilts it. Optional hip_sink lowers root.z smoothly
over the combined target span; it has no leg IK, so feet are not kept out of the ground by this module.
Missing DOF (fingers/knuckles, torso bend, R6 elbow/roll) is clamped, never faked.
R6: rigid single-joint arm, no elbow. Best-effort aim of Left Arm / Right Arm toward the target ray, hand
tip clamped at r6_arm_reach. No palm orientation.
"""
import copy
import math

NAME = "hand-ik"
TITLE = "Hand IK — analytic arm reach to world hand targets"
RIGS = ("R6", "R15")

PARAMS = {
    "targets": [],          # list of {"hand": "left"|"right", "t0", "t1", "target": [x,y,z],
                            #          "pole": [x,y,z]?, "palm_down": bool?, "blend": sec?,
                            #          "tip": [lx,ly,lz]? (R15 local hand-tip offset, studs),
                            #          "pitch": degrees? (palm_down only; + = fingers below flat)}
    "blend": 0.15,          # default ease in/out seconds (clamped to half the target window)
    "hip_sink": 0.0,        # optional root.z drop (studs; 12 cm = 0.4286) over the combined target span
    "hip_sink_ramp": 0.27,  # seconds of smoothstep before/after the combined target span
    # R6 rigid arm (PARTS: arm pivot (+-1.0, 0, 3.5) above feet, max reach ~1.9 studs)
    "r6_arm_reach": 1.9,
    "r6_shoulder_x": 1.0,
    "r6_shoulder_z": 3.5,
    # R15 arm chain for a 4.92-stud character (upper 1.05 + lower 1.0 + hand 0.42 = 2.47 studs reach)
    "r15_upper_arm": 1.05,
    "r15_lower_arm": 1.0,
    "r15_hand": 0.42,
    "r15_shoulder_x": 0.82,  # shoulder half width (estimate for slim R15, ~0.17 * height)
    "r15_shoulder_z": 3.44,  # shoulder height above feet (hip 2.0609 + ~1.38 torso; ~0.70 * height 4.9217)
}

_EPS = 1e-9
_DEFAULT_POLE = (0.55, -0.35, -0.75)   # local: outward * side_sign, back, down


# ------------------------------------------------------------------ small math helpers
def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def _finite(v):
    try:
        return math.isfinite(float(v))
    except (TypeError, ValueError):
        return False


def _vec3(d, name):
    v = d.get(name) if isinstance(d, dict) else None
    if isinstance(v, (list, tuple)) and len(v) >= 3:
        out = []
        for i in range(3):
            try:
                f = float(v[i])
            except (TypeError, ValueError):
                f = 0.0
            out.append(f if math.isfinite(f) else 0.0)
        return out
    return [0.0, 0.0, 0.0]


def _opt_vec3(v):
    if isinstance(v, (list, tuple)) and len(v) >= 3 and all(_finite(x) for x in v[:3]):
        return [float(v[0]), float(v[1]), float(v[2])]
    return None


def _add(a, b):
    return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]


def _sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def _mul(a, s):
    return [a[0] * s, a[1] * s, a[2] * s]


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _len(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def _norm(a, fallback=(0.0, 0.0, -1.0)):
    n = _len(a)
    if n < _EPS:
        return [fallback[0], fallback[1], fallback[2]]
    return [a[0] / n, a[1] / n, a[2] / n]


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0))


def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return ((1.0, 0.0, 0.0), (0.0, c, -s), (0.0, s, c))


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, 0.0, s), (0.0, 1.0, 0.0), (-s, 0.0, c))


def _mm(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _mv(a, v):
    return [sum(a[i][k] * v[k] for k in range(3)) for i in range(3)]


def _transpose(a):
    return tuple(tuple(a[k][i] for k in range(3)) for i in range(3))


def _cols(cx, cy, cz):
    return ((cx[0], cy[0], cz[0]), (cx[1], cy[1], cz[1]), (cx[2], cy[2], cz[2]))


def _euler_xyz(e):
    """Pose euler [x, y, z] -> Rz(z) * Ry(y) * Rx(x)."""
    return _mm(_rz(e[2]), _mm(_ry(e[1]), _rx(e[0])))


def _mat_to_euler_xyz(m):
    sy = _clamp(-m[2][0], -1.0, 1.0)
    y = math.asin(sy)
    cy = math.cos(y)
    if abs(cy) > 1e-7:
        x = math.atan2(m[2][1], m[2][2])
        z = math.atan2(m[1][0], m[0][0])
    else:
        z = 0.0
        if sy > 0.0:
            x = math.atan2(m[0][1], m[0][2])
        else:
            x = math.atan2(-m[0][1], -m[0][2])
    return [x, y, z]


def _yaw_rot(yaw, v):
    c, s = math.cos(yaw), math.sin(yaw)
    return [c * v[0] - s * v[1], s * v[0] + c * v[1], v[2]]


def _root(fr):
    r = fr.get("root") if isinstance(fr, dict) else None
    if isinstance(r, (list, tuple)) and len(r) >= 4:
        out = []
        for i in range(4):
            try:
                f = float(r[i])
            except (TypeError, ValueError):
                f = 0.0
            out.append(f if math.isfinite(f) else 0.0)
        return out[0], out[1], out[2], out[3]
    return 0.0, 0.0, 0.0, 0.0


def _time(fr, fallback):
    t = fr.get("t") if isinstance(fr, dict) else None
    if t is None:
        return fallback
    try:
        f = float(t)
        return f if math.isfinite(f) else fallback
    except (TypeError, ValueError):
        return fallback


def _side(s):
    if not isinstance(s, str):
        return None
    c = s.strip().lower()
    if c.startswith("l"):
        return "left"
    if c.startswith("r"):
        return "right"
    return None


def _side_sign(side):
    return -1.0 if side == "left" else 1.0


def _shoulder(root, side, rig, p):
    rx, ry, rz_, yaw = root
    sx = float(p["r6_shoulder_x"] if rig == "R6" else p["r15_shoulder_x"])
    sz = float(p["r6_shoulder_z"] if rig == "R6" else p["r15_shoulder_z"])
    lx = _side_sign(side) * sx
    w = _yaw_rot(yaw, (lx, 0.0, 0.0))
    return [rx + w[0], ry + w[1], rz_ + sz]


# ------------------------------------------------------------------ blend window
def _smooth(x):
    x = _clamp(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _weight(t, t0, t1, blend):
    if t <= t0 or t >= t1 or t1 <= t0:
        return 0.0
    span = t1 - t0
    b = min(max(float(blend), 0.0), span * 0.5)
    if b <= _EPS:
        return 1.0
    return min(_smooth((t - t0) / b), _smooth((t1 - t) / b))


def _parse_targets(p):
    raw = p.get("targets")
    if not isinstance(raw, (list, tuple)):
        return []
    out = []
    for tg in raw:
        if not isinstance(tg, dict):
            continue
        side = _side(tg.get("hand"))
        tv = _opt_vec3(tg.get("target"))
        if side is None or tv is None or not (_finite(tg.get("t0")) and _finite(tg.get("t1"))):
            continue
        t0, t1 = float(tg["t0"]), float(tg["t1"])
        if t1 <= t0:
            continue
        blend = tg.get("blend", p.get("blend", 0.15))
        if not _finite(blend):
            blend = p.get("blend", 0.15)
            if not _finite(blend):
                blend = 0.15
        pitch = tg.get("pitch", 0.0)
        if not _finite(pitch):
            pitch = 0.0
        out.append({
            "side": side,
            "t0": t0,
            "t1": t1,
            "target": tv,
            "pole": _opt_vec3(tg.get("pole")),
            "palm_down": bool(tg.get("palm_down", False)),
            "blend": max(0.0, float(blend)),
            "tip": _opt_vec3(tg.get("tip")),
            "pitch": math.radians(float(pitch)),
        })
    return out


# ------------------------------------------------------------------ R6 aim
def _solve_r6(root, tg, p):
    """Best-effort rigid arm aim. Returns (euler [swing, raise, signed twist], tip world)."""
    side = tg["side"]
    s_w = _shoulder(root, side, "R6", p)
    v = _sub(tg["target"], s_w)
    d = _len(v)
    reach = max(1e-6, float(p["r6_arm_reach"]))
    if d > _EPS:
        dir_w = _mul(v, 1.0 / d)
    else:
        dir_w = _yaw_rot(root[3], (0.0, 0.0, -1.0))
    tip = _add(s_w, _mul(dir_w, min(d, reach) if d > _EPS else 0.0))
    d_l = _yaw_rot(-root[3], dir_w)
    # M = Ry(ey) Rz(0) Rx(ex) applied to (0,0,-1) = (-sin(ey)cos(ex), sin(ex), -cos(ey)cos(ex))
    ex = math.asin(_clamp(d_l[1], -1.0, 1.0))
    ey = math.atan2(-d_l[0], -d_l[2])
    if abs(math.cos(ex)) < 1e-7:
        ey = 0.0
    return [ex, ey, 0.0], tip


def _r6_fk_dir(frame, side, root):
    joints = frame.get("joints") if isinstance(frame.get("joints"), dict) else {}
    e = _vec3(joints, "Left Arm" if side == "left" else "Right Arm")
    d_l = _mv(_euler_xyz(e), (0.0, 0.0, -1.0))
    return _yaw_rot(root[3], d_l)


# ------------------------------------------------------------------ R15 2-bone IK
def _solve_two(s_l, w_l, a, b, pole_dir):
    """2-bone analytical IK in body-local space. Returns (U, beta, wrist, d1, d2)."""
    a = max(a, 1e-6)
    b = max(b, 1e-6)
    v = _sub(w_l, s_l)
    d = _len(v)
    if d <= _EPS:
        d_hat = [0.0, 0.0, -1.0]
        dc = max(abs(a - b), 1e-4)
    else:
        d_hat = _mul(v, 1.0 / d)
        dc = _clamp(d, max(abs(a - b), 1e-6), a + b)
    wrist = _add(s_l, _mul(d_hat, dc))
    pd = pole_dir if _len(pole_dir) > _EPS else [0.0, -1.0, 0.0]
    perp = _sub(pd, _mul(d_hat, _dot(pd, d_hat)))
    if _len(perp) < 1e-7:
        alt = [0.0, 1.0, 0.0] if abs(d_hat[1]) < 0.9 else [1.0, 0.0, 0.0]
        perp = _sub(alt, _mul(d_hat, _dot(alt, d_hat)))
    perp = _norm(perp, (0.0, -1.0, 0.0))
    cos_a = _clamp((a * a + dc * dc - b * b) / (2.0 * a * dc), -1.0, 1.0)
    alpha = math.acos(cos_a)
    elbow = _add(_add(s_l, _mul(d_hat, a * math.cos(alpha))), _mul(perp, a * math.sin(alpha)))
    d1 = _norm(_sub(elbow, s_l), tuple(d_hat))
    d2 = _norm(_sub(wrist, elbow), tuple(d_hat))
    z = _mul(d1, -1.0)
    bend = _sub(d2, _mul(d1, _dot(d2, d1)))
    if _len(bend) < 1e-7:
        fb = [0.0, 1.0, 0.0]
        if abs(_dot(fb, z)) > 0.98:
            fb = [1.0, 0.0, 0.0]
        bend = _sub(fb, _mul(z, _dot(fb, z)))
    y = _norm(bend, (0.0, 1.0, 0.0))
    x = _norm(_cross(y, z), (1.0, 0.0, 0.0))
    u = _cols(x, y, z)
    beta = math.acos(_clamp(_dot(d1, d2), -1.0, 1.0))
    return u, beta, wrist, d1, d2


def _palm_down_mat(side_sign, h_dir, pitch=0.0):
    """Body-local hand rotation: fingers (-z local) along h_dir pitched down, palm normal toward world -z.

    pitch (radians) > 0 points the fingers below flat; the palm normal is projected perpendicular to the
    fingers so the frame stays orthonormal.
    """
    h = _norm(h_dir, (0.0, 1.0, 0.0))
    cp, sp = math.cos(pitch), math.sin(pitch)
    fingers = [h[0] * cp, h[1] * cp, -sp]
    z_col = _mul(fingers, -1.0)
    n_col = [0.0, 0.0, -1.0] if side_sign < 0.0 else [0.0, 0.0, 1.0]
    x_col = _sub(n_col, _mul(fingers, _dot(n_col, fingers)))
    if _len(x_col) < 1e-7:
        x_col = [0.0, 1.0, 0.0]
    x_col = _norm(x_col, (0.0, 0.0, -1.0))
    y_col = _norm(_cross(z_col, x_col), (0.0, 1.0, 0.0))
    return _cols(x_col, y_col, z_col)


def _solve_r15(root, tg, p):
    """Returns (upper_euler, lower_euler, hand_euler) for the R15 bone chain (body-local rotation)."""
    ss = _side_sign(tg["side"])
    a = max(1e-6, float(p["r15_upper_arm"]))
    b = max(1e-6, float(p["r15_lower_arm"]))
    hand = max(0.0, float(p["r15_hand"]))
    yaw = root[3]
    root_xyz = [root[0], root[1], root[2]]
    s_l = [ss * float(p["r15_shoulder_x"]), 0.0, float(p["r15_shoulder_z"])]
    t_l = _yaw_rot(-yaw, _sub(tg["target"], root_xyz))

    if tg["pole"] is not None:
        pole_l = _yaw_rot(-yaw, _sub(tg["pole"], root_xyz))
        pole_dir = _sub(pole_l, s_l)
        if _len(pole_dir) < 1e-7:
            pole_dir = [ss * _DEFAULT_POLE[0], _DEFAULT_POLE[1], _DEFAULT_POLE[2]]
    else:
        pole_dir = [ss * _DEFAULT_POLE[0], _DEFAULT_POLE[1], _DEFAULT_POLE[2]]

    tip_vec = tg["tip"] if tg["tip"] is not None else [0.0, 0.0, -hand]

    if not tg["palm_down"]:
        # Straight hand along the forearm (identity hand rotation); pure -z tip folds into lower length.
        if abs(tip_vec[0]) < _EPS and abs(tip_vec[1]) < _EPS and tip_vec[2] <= 0.0:
            b_eff = b + max(0.0, -tip_vec[2])
            u, beta, _, _, _ = _solve_two(s_l, t_l, a, b_eff, pole_dir)
            return _mat_to_euler_xyz(u), [beta, 0.0, 0.0], [0.0, 0.0, 0.0]
        # Custom lateral tip: assume hand aligned with forearm, iterate wrist = target - (U*L)*tip.
        ext = max(0.0, -tip_vec[2])
        u, beta, _, _, _ = _solve_two(s_l, t_l, a, b + ext, pole_dir)
        for _ in range(8):
            off = _mv(_mm(u, _rx(beta)), tip_vec)
            u, beta, _, _, _ = _solve_two(s_l, _sub(t_l, off), a, b, pole_dir)
        return _mat_to_euler_xyz(u), [beta, 0.0, 0.0], [0.0, 0.0, 0.0]

    # Palm down: fingers horizontal along the horizontal shoulder->target direction, palm normal world -z.
    hv = [t_l[0] - s_l[0], t_l[1] - s_l[1], 0.0]
    h_dir = _norm(hv, (0.0, 1.0, 0.0)) if _len(hv) > 1e-7 else [0.0, 1.0, 0.0]
    h_des = _palm_down_mat(ss, h_dir, tg.get("pitch", 0.0))
    off = _mv(h_des, tip_vec)
    w_target = _sub(t_l, off)
    u, beta, _, _, _ = _solve_two(s_l, w_target, a, b, pole_dir)
    ul = _mm(u, _rx(beta))
    h_local = _mm(_transpose(ul), h_des)
    return _mat_to_euler_xyz(u), [beta, 0.0, 0.0], _mat_to_euler_xyz(h_local)


# ------------------------------------------------------------------ FK hand position
def _active_target(tgts, side, t):
    hit = None
    for tg in tgts:
        if tg["side"] == side and tg["t0"] < t < tg["t1"]:
            hit = tg
    return hit


def hand_position(frame, side, rig="R6", params=None):
    """World [x, y, z] of the solved hand tip for one pose frame (FK of its joints + params bone lengths).

    For R6 (rigid arm) the tip lies on the FK arm ray at min(active target distance, r6_arm_reach) when a
    target is active, otherwise at r6_arm_reach along the ray.
    """
    if not isinstance(frame, dict) or rig not in RIGS:
        return [0.0, 0.0, 0.0]
    side_n = _side(side)
    if side_n is None:
        return [0.0, 0.0, 0.0]
    p = dict(PARAMS)
    if params:
        p.update(params)
    root = _root(frame)
    tgts = _parse_targets(p)
    t = _time(frame, 0.0)
    s_w = _shoulder(root, side_n, rig, p)

    if rig == "R6":
        reach = max(1e-6, float(p["r6_arm_reach"]))
        d_w = _r6_fk_dir(frame, side_n, root)
        dist = reach
        tg = _active_target(tgts, side_n, t)
        if tg is not None:
            dist = min(_len(_sub(tg["target"], s_w)), reach)
        return _add(s_w, _mul(d_w, dist))

    a = max(1e-6, float(p["r15_upper_arm"]))
    b = max(1e-6, float(p["r15_lower_arm"]))
    hand = max(0.0, float(p["r15_hand"]))
    r15 = frame.get("r15_joints") if isinstance(frame.get("r15_joints"), dict) else {}
    pre = "Left" if side_n == "left" else "Right"
    u = _euler_xyz(_vec3(r15, pre + "UpperArm"))
    l = _euler_xyz(_vec3(r15, pre + "LowerArm"))
    h = _euler_xyz(_vec3(r15, pre + "Hand"))
    ss = _side_sign(side_n)
    s_l = [ss * float(p["r15_shoulder_x"]), 0.0, float(p["r15_shoulder_z"])]
    elbow = _add(s_l, _mv(u, (0.0, 0.0, -a)))
    ul = _mm(u, l)
    wrist = _add(elbow, _mv(ul, (0.0, 0.0, -b)))
    tg = _active_target(tgts, side_n, t)
    tip_vec = (tg["tip"] if tg is not None and tg["tip"] is not None else [0.0, 0.0, -hand])
    tip_l = _add(wrist, _mv(_mm(ul, h), tip_vec))
    return _add([root[0], root[1], root[2]], _yaw_rot(root[3], tip_l))


def _sink_weight(t, tgts, ramp):
    """Smooth 0->1->0 weight over [min(t0)-ramp, max(t1)+ramp], full across the combined target span."""
    if not tgts:
        return 0.0
    a = min(tg["t0"] for tg in tgts)
    b = max(tg["t1"] for tg in tgts)
    r = max(0.0, float(ramp))
    if r <= _EPS:
        return 1.0 if a <= t <= b else 0.0
    if t <= a - r or t >= b + r:
        return 0.0
    if t < a:
        return _smooth((t - (a - r)) / r)
    if t > b:
        return _smooth(((b + r) - t) / r)
    return 1.0


# ------------------------------------------------------------------ apply
def apply(frames, rig="R6", params=None):
    """Return new pose frames with hand IK targets applied. Never mutates input; deterministic."""
    out = copy.deepcopy(list(frames)) if frames is not None else []
    if not out or rig not in RIGS:
        return out
    p = dict(PARAMS)
    if params:
        p.update(params)
    tgts = _parse_targets(p)
    if not tgts:
        return out
    sink = p.get("hip_sink", 0.0)
    if not _finite(sink):
        sink = 0.0
    sink = max(0.0, float(sink))
    sink_ramp = p.get("hip_sink_ramp", 0.27)
    if not _finite(sink_ramp):
        sink_ramp = 0.27

    for i, fr in enumerate(out):
        if not isinstance(fr, dict):
            continue
        t = _time(fr, i / 30.0)
        if sink > 0.0:
            sw = _sink_weight(t, tgts, sink_ramp)
            if sw > 0.0 and isinstance(fr.get("root"), (list, tuple)) and len(fr["root"]) >= 4:
                rx, ry, rz_, ryaw = _root(fr)
                fr["root"] = [rx, ry, rz_ - sink * sw, ryaw]
        root = _root(fr)
        for tg in tgts:
            w = _weight(t, tg["t0"], tg["t1"], tg["blend"])
            if w <= 0.0:
                continue
            if rig == "R6":
                solved, _ = _solve_r6(root, tg, p)
                joints = fr.get("joints")
                if not isinstance(joints, dict):
                    joints = fr["joints"] = {}
                name = "Left Arm" if tg["side"] == "left" else "Right Arm"
                orig = _vec3(joints, name)
                joints[name] = [orig[k] + (solved[k] - orig[k]) * w for k in range(3)]
            else:
                e_u, e_l, e_h = _solve_r15(root, tg, p)
                r15 = fr.get("r15_joints")
                if not isinstance(r15, dict):
                    r15 = fr["r15_joints"] = {}
                pre = "Left" if tg["side"] == "left" else "Right"
                for suffix, sol in (("UpperArm", e_u), ("LowerArm", e_l), ("Hand", e_h)):
                    nm = pre + suffix
                    orig = _vec3(r15, nm)
                    r15[nm] = [orig[k] + (sol[k] - orig[k]) * w for k in range(3)]
    return out

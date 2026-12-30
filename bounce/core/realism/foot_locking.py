"""Foot locking: plant a sole at a world position over a time window (R6 + R15).

Pure-Python, stdlib only, deterministic, never mutates input. Contract: see
.claude/skills/character-realism/SKILL.md.

A pose frame is ``{"t", "root": [x, y, z, yaw], "joints", "r15_joints"?}`` in studs/radians;
x right, y forward, z up, yaw 0 faces +y.

- R6: one rigid leg segment (hip -> sole, length ``leg_len``, default 2.0). The leg euler is solved
  to point the fixed-length leg at the target; an unreachable target is clamped to the fixed-length
  sphere along the ray from the hip. No knee exists, so the sole cannot move closer than ``leg_len``.
- R15: analytic 2-bone leg IK (upper + lower) with a flat foot. The hip socket follows torso lean,
  the ankle is placed ``r15_foot_height`` above the sole target, and UpperLeg/LowerLeg/Foot are
  written to ``r15_joints`` (XYZ euler, relative to the parent). Semantic ``joints`` Left/Right Leg
  are updated to the same upper-leg rotation expressed in the leg's XZY importer order.
  An unreachable target is clamped along the ray from the hip so the flat sole stays on the line
  toward the target at maximum extension. Never produces NaN.
"""
import copy
import math

NAME = "foot-locking"
TITLE = "Foot locking — planted-foot IK for R6 and R15"
RIGS = ("R6", "R15")

PARAMS = {
    "targets": [],          # [{"foot": "left"|"right", "t0": sec, "t1": sec, "pos": [x,y,z]?,
                            #   "blend": sec?}].  pos omitted -> sole position at t0 (nearest frame).
    "blend": 0.0,           # ease in/out seconds; 0 = lock every frame in [t0, t1]
    "hip_height": None,     # override neutral hip-socket height above root; None = rig default
    "leg_len": None,        # override total hip->sole leg length; None = rig default
    "max_reach_frac": 1.0,  # R15 reach cap as fraction of upper+lower extension (clamped 0.05..1.0)
    # R15 Prashna geometry (normalized avatar, studs; see tools/r15_build.py / rig_meta.json):
    "r15_hip_x": 0.3516,    # hip socket half-width
    "r15_hip_forward": 0.0645,
    "r15_hip_drop": 0.0662, # hip socket below the LowerTorso joint
    "r15_upper_leg": 1.042,
    "r15_lower_leg": 0.766,
    "r15_foot_height": 0.187,  # ankle height above the flat sole
}

_EPS = 1e-9
_ID = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


# ------------------------------------------------------------------ small math helpers
def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def _finite(v):
    try:
        return math.isfinite(float(v))
    except (TypeError, ValueError):
        return False


def _num(v, default):
    try:
        f = float(v)
        return f if math.isfinite(f) else float(default)
    except (TypeError, ValueError):
        return float(default)


def _pos(v, default):
    f = _num(v, default)
    return f if f > 1e-6 else float(default)


def _vec3(d, key):
    v = d.get(key) if isinstance(d, dict) else None
    if isinstance(v, (list, tuple)) and len(v) >= 3:
        return [_num(v[i], 0.0) for i in range(3)]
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
    return [a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def _len(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def _norm(a, fallback=(0.0, 0.0, -1.0)):
    n = _len(a)
    if n < 1e-7:
        return [fallback[0], fallback[1], fallback[2]]
    return [a[0] / n, a[1] / n, a[2] / n]


def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return ((1.0, 0.0, 0.0), (0.0, c, -s), (0.0, s, c))


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, 0.0, s), (0.0, 1.0, 0.0), (-s, 0.0, c))


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0))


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


def _euler_xzy(e):
    """Leg importer euler -> Ry(y) * Rz(z) * Rx(x) (anim._euler 'XZY')."""
    return _mm(_ry(e[1]), _mm(_rz(e[2]), _rx(e[0])))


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


def _mat_to_euler_xzy(m):
    """Inverse of _euler_xzy: M = Ry(y) * Rz(z) * Rx(x)."""
    sz = _clamp(m[1][0], -1.0, 1.0)
    cz = math.sqrt(max(0.0, 1.0 - sz * sz))
    if cz > 1e-6:
        z = math.asin(sz)
        x = math.atan2(-m[1][2], m[1][1])
        y = math.atan2(-m[2][0], m[0][0])
    elif sz > 0.0:  # z = +pi/2
        z = math.pi * 0.5
        x = 0.0
        y = math.atan2(m[2][1], -m[0][1])
    else:           # z = -pi/2
        z = -math.pi * 0.5
        x = 0.0
        y = math.atan2(-m[2][1], m[0][1])
    return [x, y, z]


def _yaw_rot(yaw, v):
    c, s = math.cos(yaw), math.sin(yaw)
    return [c * v[0] - s * v[1], s * v[0] + c * v[1], v[2]]


# ------------------------------------------------------------------ frame helpers
def _root(fr):
    r = fr.get("root") if isinstance(fr, dict) else None
    if isinstance(r, (list, tuple)) and len(r) >= 4:
        return [_num(r[i], 0.0) for i in range(4)]
    return [0.0, 0.0, 0.0, 0.0]


def _time(fr, fallback):
    t = fr.get("t") if isinstance(fr, dict) else None
    if t is None:
        return float(fallback)
    return _num(t, fallback)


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


def _semantic_leg(side):
    return "Left Leg" if side == "left" else "Right Leg"


def _r15_prefix(side):
    return "Left" if side == "left" else "Right"


# ------------------------------------------------------------------ params / targets
def _r15_lengths(p):
    a = _pos(p.get("r15_upper_leg"), 1.042)
    b = _pos(p.get("r15_lower_leg"), 0.766)
    c = max(0.0, _num(p.get("r15_foot_height"), 0.187))
    ll = p.get("leg_len")
    if ll is not None:
        total = _pos(ll, 0.0)
        base = a + b + c
        if total > 1e-6 and base > 1e-6:
            k = total / base
            a, b, c = a * k, b * k, c * k
    return a, b, c


def _r6_length(p):
    ll = p.get("leg_len")
    return _pos(ll, 2.0) if ll is not None else 2.0


def _hip_height(rig, p):
    hh = p.get("hip_height")
    if hh is not None:
        return _pos(hh, 2.0 if rig == "R6" else 1.995)
    if rig == "R6":
        return 2.0
    a, b, c = _r15_lengths(p)
    return a + b + c


def _lower_torso_euler(joints, r15):
    """R15 LowerTorso rotation: explicit r15 override if present, else the renderer's 40% split."""
    if isinstance(r15, dict) and "LowerTorso" in r15:
        return _vec3(r15, "LowerTorso")
    t = _vec3(joints, "Torso")
    return [0.4 * t[0], 0.4 * t[1], 0.4 * t[2]]


def _parse_targets(p):
    raw = p.get("targets")
    if not isinstance(raw, (list, tuple)):
        return []
    out = []
    for tg in raw:
        if not isinstance(tg, dict):
            continue
        side = _side(tg.get("foot"))
        if side is None:
            continue
        if not (_finite(tg.get("t0")) and _finite(tg.get("t1"))):
            continue
        t0, t1 = float(tg["t0"]), float(tg["t1"])
        if t1 <= t0:
            continue
        bl = tg.get("blend", p.get("blend", 0.0))
        bl = max(0.0, _num(bl, 0.0))
        pos = None
        if "pos" in tg and tg.get("pos") is not None:
            pos = _opt_vec3(tg.get("pos"))
            if pos is None:
                continue
        out.append({
            "side": side,
            "t0": t0,
            "t1": t1,
            "pos": pos,
            "blend": bl,
        })
    return out


def _smooth(x):
    x = _clamp(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _weight(t, tg):
    t0, t1 = tg["t0"], tg["t1"]
    if t < t0 - _EPS or t > t1 + _EPS:
        return 0.0
    b = tg["blend"]
    if b <= _EPS:
        return 1.0
    b = min(b, (t1 - t0) * 0.5)
    if b <= _EPS:
        return 1.0
    return min(_smooth((t - t0) / b), _smooth((t1 - t) / b))


# ------------------------------------------------------------------ R6 FK / solve
def _r6_hip(fr, side, p):
    """(root, joints, torso matrix, hip pivot in body-local coords)."""
    root = _root(fr)
    joints = fr.get("joints") if isinstance(fr.get("joints"), dict) else {}
    T = _euler_xyz(_vec3(joints, "Torso"))
    hh = _hip_height("R6", p)
    # R6 PARTS: torso centre z = 3.0, hip pivots at (+-0.5, 0, -1.0) in torso space.
    torso_centre = [0.0, 0.0, hh + 1.0]
    hip_local = _add(torso_centre, _mv(T, [_side_sign(side) * 0.5, 0.0, -1.0]))
    return root, joints, T, hip_local


def _foot_local_r6(fr, side, p):
    root, joints, T, hip_local = _r6_hip(fr, side, p)
    L = _euler_xzy(_vec3(joints, _semantic_leg(side)))
    return _add(hip_local, _mv(_mm(T, L), [0.0, 0.0, -_r6_length(p)]))


def _solve_r6(fr, side, target_world, p):
    """Return the leg euler triple (XZY) that aims the rigid leg at target_world."""
    root, joints, T, hip_local = _r6_hip(fr, side, p)
    tw = [target_world[0] - root[0], target_world[1] - root[1], target_world[2] - root[2]]
    target_local = _yaw_rot(-root[3], tw)
    v_torso = _mv(_transpose(T), _sub(target_local, hip_local))
    if _len(v_torso) > 1e-9:
        d = _norm(v_torso, (0.0, 0.0, -1.0))
    else:
        d = [0.0, 0.0, -1.0]
    # L = Ry(ey)*Rx(ex) maps (0,0,-1) to (-sin(ey)cos(ex), sin(ex), -cos(ey)cos(ex)).
    ex = math.asin(_clamp(d[1], -1.0, 1.0))
    ey = math.atan2(-d[0], -d[2])
    if abs(math.cos(ex)) < 1e-7:
        ey = 0.0
    return [ex, ey, 0.0]


# ------------------------------------------------------------------ R15 FK / solve
def _r15_anchor(fr, p):
    """(root, joints, r15, LowerTorso matrix, pivot, hx, hf, drop, a, b, c) for the R15 leg chain."""
    root = _root(fr)
    joints = fr.get("joints") if isinstance(fr.get("joints"), dict) else {}
    r15 = fr.get("r15_joints") if isinstance(fr.get("r15_joints"), dict) else {}
    a, b, c = _r15_lengths(p)
    hh = _hip_height("R15", p)
    drop = _num(p.get("r15_hip_drop"), 0.0662)
    hx = _num(p.get("r15_hip_x"), 0.3516)
    hf = _num(p.get("r15_hip_forward"), 0.0645)
    Rlt = _euler_xyz(_lower_torso_euler(joints, r15))
    pivot = [0.0, 0.0, hh + drop]
    return root, joints, r15, Rlt, pivot, hx, hf, drop, a, b, c


def _foot_local_r15(fr, side, p):
    root, joints, r15, Rlt, pivot, hx, hf, drop, a, b, c = _r15_anchor(fr, p)
    ss = _side_sign(side)
    sock = _add(pivot, _mv(Rlt, [ss * hx, hf, -drop]))
    pre = _r15_prefix(side)
    if (pre + "UpperLeg") in r15:
        U = _euler_xyz(_vec3(r15, pre + "UpperLeg"))
    else:
        U = _euler_xzy(_vec3(joints, _semantic_leg(side)))
    L = _euler_xyz(_vec3(r15, pre + "LowerLeg")) if (pre + "LowerLeg") in r15 else _ID
    F = _euler_xyz(_vec3(r15, pre + "Foot")) if (pre + "Foot") in r15 else _ID
    RU = _mm(Rlt, U)
    knee = _add(sock, _mv(RU, [0.0, 0.0, -a]))
    RUL = _mm(RU, L)
    ankle = _add(knee, _mv(RUL, [0.0, 0.0, -b]))
    return _add(ankle, _mv(_mm(RUL, F), [0.0, 0.0, -c]))


def _solve_r15(fr, side, target_world, p):
    """Return (upper_xyz, lower_xyz, foot_xyz, semantic_xzy) for the active leg."""
    root, joints, r15, Rlt, pivot, hx, hf, drop, a, b, c = _r15_anchor(fr, p)
    ss = _side_sign(side)
    sock = _add(pivot, _mv(Rlt, [ss * hx, hf, -drop]))
    tw = [target_world[0] - root[0], target_world[1] - root[1], target_world[2] - root[2]]
    tloc = _yaw_rot(-root[3], tw)

    frac = _clamp(_num(p.get("max_reach_frac"), 1.0), 0.05, 1.0)
    dmax = max((a + b) * frac, c + 1e-4)
    dmin = min(abs(a - b), dmax)

    # Flat foot: ankle target = sole target + (0, 0, c).  Clamp an unreachable sole target
    # along the ray from the hip so the flat sole stays on that line at max extension.
    D = _sub(tloc, sock)
    if _len(D) < 1e-9:
        D = [0.0, 0.0, -1.0]
    fvec = [0.0, 0.0, c]
    A = _dot(D, D)
    B = 2.0 * _dot(D, fvec)
    C = c * c - dmax * dmax
    disc = max(0.0, B * B - 4.0 * A * C)
    s_hi = (-B + math.sqrt(disc)) / (2.0 * A)
    s = _clamp(s_hi, 0.0, 1.0)
    sole_local = _add(sock, _mul(D, s))
    ankle_t = _add(sole_local, fvec)

    v = _sub(ankle_t, sock)
    dv = _len(v)
    dhat = _norm(v, (0.0, 0.0, -1.0)) if dv > 1e-9 else [0.0, 0.0, -1.0]
    dc = _clamp(dv, dmin, dmax)
    ankle = _add(sock, _mul(dhat, dc))

    # Knee forward (+y local), slight outward.  Triangle in the hip-ankle-pole plane.
    pole = [ss * 0.12, 1.0, 0.0]
    perp = _sub(pole, _mul(dhat, _dot(pole, dhat)))
    if _len(perp) < 1e-7:
        alt = [0.0, 1.0, 0.0] if abs(dhat[1]) < 0.9 else [1.0, 0.0, 0.0]
        perp = _sub(alt, _mul(dhat, _dot(alt, dhat)))
    perp = _norm(perp, (0.0, 1.0, 0.0))
    alpha = math.acos(_clamp((a * a + dc * dc - b * b) / (2.0 * a * max(dc, 1e-9)), -1.0, 1.0))
    knee = _add(_add(sock, _mul(dhat, a * math.cos(alpha))), _mul(perp, a * math.sin(alpha)))
    d1 = _norm(_sub(knee, sock), tuple(dhat))
    d2 = _norm(_sub(ankle, knee), tuple(dhat))

    # Orthonormal upper-leg frame: local -z points down the thigh, local +x is the knee hinge.
    cr = _cross(d1, d2)
    if _len(cr) > 1e-5:
        raw_x = cr
    else:
        # Straight leg: hinge about lateral +x (forward knee bend) with no arbitrary twist.
        raw_x = _cross(d1, [0.0, 1.0, 0.0])
        if _len(raw_x) < 1e-5:
            raw_x = [1.0, 0.0, 0.0]
    z_axis = _mul(d1, -1.0)
    x_axis = _sub(raw_x, _mul(z_axis, _dot(raw_x, z_axis)))
    if _len(x_axis) < 1e-7:
        x_axis = _sub([1.0, 0.0, 0.0], _mul(z_axis, _dot([1.0, 0.0, 0.0], z_axis)))
        if _len(x_axis) < 1e-7:
            x_axis = _sub([0.0, 1.0, 0.0], _mul(z_axis, _dot([0.0, 1.0, 0.0], z_axis)))
    x_axis = _norm(x_axis, (1.0, 0.0, 0.0))
    if x_axis[0] < 0.0:
        x_axis = _mul(x_axis, -1.0)
    y_axis = _norm(_cross(z_axis, x_axis), (0.0, 1.0, 0.0))
    Utot = _cols(x_axis, y_axis, z_axis)

    beta = math.acos(_clamp(_dot(d1, d2), -1.0, 1.0))
    if _dot(cr, x_axis) < 0.0:
        beta = -beta
    Rlow = _rx(beta)
    Rup_local = _mm(_transpose(Rlt), Utot)
    e_u = _mat_to_euler_xyz(Rup_local)
    e_l = [beta, 0.0, 0.0]
    # Keep the foot flat in the body frame: Rlt * Rup_local * Rlow * Rfoot = I.
    Rfoot = _transpose(_mm(Utot, Rlow))
    e_f = _mat_to_euler_xyz(Rfoot)
    sem = _mat_to_euler_xzy(Rup_local)
    return e_u, e_l, e_f, sem


# ------------------------------------------------------------------ public FK helper
def foot_position(frame, side, rig="R6", params=None):
    """World [x, y, z] of the sole contact point for one pose frame.

    R6: bottom-centre of the rigid leg box from the hip pivot (2.0 down at rest).  R15: the
    ankle's flat sole point from the r15_joints upper/lower/foot chain (missing bones default
    to identity; missing UpperLeg falls back to semantic Left/Right Leg in XZY order).
    Returns [0, 0, 0] for invalid frames/sides/rigs; never raises.
    """
    if not isinstance(frame, dict) or rig not in RIGS:
        return [0.0, 0.0, 0.0]
    sd = _side(side)
    if sd is None:
        return [0.0, 0.0, 0.0]
    p = dict(PARAMS)
    if params:
        p.update(params)
    root = _root(frame)
    if rig == "R6":
        sole = _foot_local_r6(frame, sd, p)
    else:
        sole = _foot_local_r15(frame, sd, p)
    w = _yaw_rot(root[3], sole)
    return [root[0] + w[0], root[1] + w[1], root[2] + w[2]]


# ------------------------------------------------------------------ apply
def apply(frames, rig="R6", params=None):
    """Return a new list of pose frames with foot-lock targets applied. Never mutates input."""
    raw = list(frames) if frames is not None else []
    out = copy.deepcopy(raw)
    if not out or rig not in RIGS:
        return out
    p = dict(PARAMS)
    if params:
        p.update(params)
    tgts = _parse_targets(p)
    if not tgts:
        return out

    # Resolve omitted positions once, from the ORIGINAL input frames (nearest to t0).
    resolved = []
    for tg in tgts:
        pos = tg["pos"]
        if pos is None:
            best_i, best_key = None, None
            for j, fr in enumerate(raw):
                if not isinstance(fr, dict):
                    continue
                tt = _time(fr, j / 30.0)
                key = (abs(tt - tg["t0"]), tt)
                if best_key is None or key < best_key:
                    best_i, best_key = j, key
            if best_i is None:
                continue
            pos = foot_position(raw[best_i], tg["side"], rig, p)
        tg2 = dict(tg)
        tg2["pos"] = pos
        resolved.append(tg2)
    if not resolved:
        return out

    for i, fr in enumerate(out):
        if not isinstance(fr, dict):
            continue
        t = _time(fr, i / 30.0)
        for tg in resolved:
            w = _weight(t, tg)
            if w <= 0.0:
                continue
            side = tg["side"]
            if rig == "R6":
                sol = _solve_r6(fr, side, tg["pos"], p)
                joints = fr.get("joints")
                if not isinstance(joints, dict):
                    joints = fr["joints"] = {}
                nm = _semantic_leg(side)
                orig = _vec3(joints, nm)
                joints[nm] = [orig[k] + (sol[k] - orig[k]) * w for k in range(3)]
            else:
                e_u, e_l, e_f, sem = _solve_r15(fr, side, tg["pos"], p)
                r15 = fr.get("r15_joints")
                if not isinstance(r15, dict):
                    r15 = fr["r15_joints"] = {}
                pre = _r15_prefix(side)
                for suffix, sol in (("UpperLeg", e_u), ("LowerLeg", e_l), ("Foot", e_f)):
                    nm = pre + suffix
                    orig = _vec3(r15, nm)
                    r15[nm] = [orig[k] + (sol[k] - orig[k]) * w for k in range(3)]
                joints = fr.get("joints")
                if not isinstance(joints, dict):
                    joints = fr["joints"] = {}
                nm = _semantic_leg(side)
                orig = _vec3(joints, nm)
                joints[nm] = [orig[k] + (sem[k] - orig[k]) * w for k in range(3)]
    return out

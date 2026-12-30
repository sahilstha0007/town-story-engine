"""Surface-normal alignment: tilt the body so its up vector matches a surface normal, and seat the feet
on the surface plane.

Pose frames follow .claude/skills/character-realism/SKILL.md. World axes: x right, y forward, z up; root yaw
in radians, yaw 0 faces +y, forward = (-sin yaw, cos yaw), right = (cos yaw, sin yaw).

Per window {"t0", "t1", "normal": [nx, ny, nz], "point": [x, y, z] optional, "blend": sec optional}:
  - normal is normalised (need not be unit; zero/non-finite normals skip the window).
  - expressed in the character's yaw frame: n = (right, forward, up) = (nr, nf, nu).
  - pitch p = atan2(nf, hypot(nr, nu)), roll r = atan2(nr, nu); torso euler delta = [-p, +r, 0]
    (torso euler is [-pitch, roll, twist], so x = -p, y = +r). Head gets the opposite [+p, -r, 0].
  - R6: added to joints["Torso"], counter on joints["Head"].
  - R15: added to r15_joints["LowerTorso"] (40%) and ["UpperTorso"] (60%) — same 40/60 split as the
    renderer's R15 torso split — counter on r15_joints["Head"]. joints["Torso"] is left alone.
  - root height: plane height at the character's (x, y): z = az - (nx*(x-ax) + ny*(y-ay)) / nz, where the
    anchor (ax, ay, az) is "point" if given else (0, 0, ground_z). Added to root z. Walls/ceilings
    (|nz| < min_nz): tilt only, root z is left unchanged.
  - optional max_tilt_deg caps the body tilt from world up toward the normal (gravity pull-down; source wall
    uses 52 deg instead of the full 90). Plane height still uses the true normal. Default None = full alignment.
  - weight ramps 0 -> 1 over blend seconds from t0 and 1 -> 0 over blend seconds before t1.
  - multiple windows accumulate additively (sorted by t0, t1); flat normal +z with ground_z=0 is identity.
  - R6/R15 clamps: root has no pitch/roll DOF so tilt goes through the torso; no foot-plant IK, so when
    max_tilt_deg leaves a gap the remaining foot counter-rotation (source: feet other 38 deg) is NOT applied.
"""
import copy
import math

NAME = "surface-normal"
TITLE = "Surface-normal alignment (slopes, walls)"
RIGS = ("R6", "R15")
PARAMS = {
    "surfaces": [],    # [{"t0": s, "t1": s, "normal": [x, y, z], "point": [x, y, z]?, "blend": s?}, ...]
    "blend": 0.25,     # default ease in/out per window edge, seconds
    "ground_z": 0.0,   # plane anchor height at the origin when a window has no "point"
    "min_nz": 0.25,    # |normal.z| below this = wall/ceiling: tilt only, do not solve root height
    "max_tilt_deg": None,  # optional cap on body tilt from world up (deg); None = full alignment
}

_R15_LOWER = 0.4
_R15_UPPER = 0.6


def _num(v, default=0.0):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return default
    return v if math.isfinite(v) else default


def _finite3(v):
    try:
        x, y, z = float(v[0]), float(v[1]), float(v[2])
    except (TypeError, ValueError, IndexError, KeyError):
        return None
    if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
        return None
    return (x, y, z)


def _cap_deg(v, default=None):
    """Optional tilt cap in radians: None/NaN/None -> default; clamped to [0, pi]."""
    if v is None:
        return default
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(f):
        return default
    return math.radians(min(180.0, max(0.0, f)))


def _prep(surfaces, defaults):
    """Validate + normalise windows once; returns sorted tuples (t0, t1, idx, nx, ny, nz, anchor, blend, cap)."""
    out = []
    if not isinstance(surfaces, (list, tuple)):
        return out
    default_blend = _num(defaults.get("blend"), PARAMS["blend"])
    default_blend = default_blend if default_blend > 0.0 else 0.0
    default_cap = _cap_deg(defaults.get("max_tilt_deg"), None)
    for i, s in enumerate(surfaces):
        if not isinstance(s, dict):
            continue
        t0 = _num(s.get("t0"), float("nan"))
        t1 = _num(s.get("t1"), float("nan"))
        if not (math.isfinite(t0) and math.isfinite(t1)) or t1 < t0:
            continue
        n = _finite3(s.get("normal"))
        if n is None:
            continue
        ln = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
        if ln < 1e-9:
            continue
        nx, ny, nz = n[0] / ln, n[1] / ln, n[2] / ln
        anchor = None
        if s.get("point") is not None:
            anchor = _finite3(s.get("point"))
            if anchor is None:
                continue
        b = _num(s.get("blend"), default_blend)
        b = b if b > 0.0 else 0.0
        if "max_tilt_deg" in s:
            cap = None if s.get("max_tilt_deg") is None else _cap_deg(s.get("max_tilt_deg"), default_cap)
        else:
            cap = default_cap
        out.append((t0, t1, i, nx, ny, nz, anchor, b, cap))
    out.sort(key=lambda r: (r[0], r[1], r[2]))
    return out


def _weight(t, t0, t1, b):
    if t < t0 or t > t1:
        return 0.0
    if b <= 0.0:
        return 1.0
    return max(0.0, min(1.0, (t - t0) / b, (t1 - t) / b))


def _tilt(nx, ny, nz, yaw, max_tilt=None):
    """Pitch (forward +) and roll (own right +) that point the character's up vector at world normal n,
    optionally capped at max_tilt radians from world up along the same azimuth (gravity pull-down)."""
    c, s = math.cos(yaw), math.sin(yaw)
    nr = nx * c + ny * s          # normal . right
    nf = -nx * s + ny * c         # normal . forward
    nu = nz
    if max_tilt is not None:
        theta = math.acos(max(-1.0, min(1.0, nu)))
        if theta > max_tilt + 1e-12:
            if max_tilt <= 1e-12:
                nr = nf = 0.0
                nu = 1.0
            else:
                sin_t = math.sin(theta)
                k = math.sin(max_tilt) / sin_t if sin_t > 1e-12 else 0.0
                nr *= k
                nf *= k
                nu = math.cos(max_tilt)
    return math.atan2(nf, math.hypot(nr, nu)), math.atan2(nr, nu)


def _plane_height(nx, ny, nz, anchor, ground_z, x, y, min_nz):
    if abs(nz) <= max(min_nz, 1e-6):
        return 0.0
    ax, ay, az = anchor if anchor is not None else (0.0, 0.0, ground_z)
    return az - (nx * (x - ax) + ny * (y - ay)) / nz


def _add(mapping, name, d):
    v = mapping.get(name)
    if isinstance(v, (list, tuple)) and len(v) >= 3:
        x, y, z = _num(v[0]), _num(v[1]), _num(v[2])
    else:
        x = y = z = 0.0
    mapping[name] = [x + d[0], y + d[1], z + d[2]]


def apply(frames, rig="R6", params=None):
    """Return a new list of pose frames with torso/root aligned to params["surfaces"]; inputs untouched."""
    out = copy.deepcopy(frames) if isinstance(frames, (list, tuple)) else []
    if not out or rig not in RIGS:
        return out
    opts = dict(PARAMS)
    if isinstance(params, dict):
        opts.update(params)
    windows = _prep(opts.get("surfaces"), opts)
    if not windows:
        return out

    ground_z = _num(opts.get("ground_z"), 0.0)
    min_nz = abs(_num(opts.get("min_nz"), PARAMS["min_nz"]))

    for fr in out:
        if not isinstance(fr, dict):
            continue
        root = fr.get("root")
        if not isinstance(root, (list, tuple)) or len(root) < 4:
            continue
        rx, ry, rz, yaw = _num(root[0], float("nan")), _num(root[1], float("nan")), \
            _num(root[2], float("nan")), _num(root[3], float("nan"))
        if not all(math.isfinite(v) for v in (rx, ry, rz, yaw)):
            continue
        t = _num(fr.get("t"), 0.0)

        dp = dr = dz = 0.0
        for (t0, t1, _i, nx, ny, nz, anchor, b, cap) in windows:
            w = _weight(t, t0, t1, b)
            if w <= 0.0:
                continue
            p, r = _tilt(nx, ny, nz, yaw, cap)
            dp += p * w
            dr += r * w
            dz += _plane_height(nx, ny, nz, anchor, ground_z, rx, ry, min_nz) * w
        if dp == 0.0 and dr == 0.0 and dz == 0.0:
            continue

        if dp != 0.0 or dr != 0.0:
            # torso euler delta = [-pitch, +roll, 0]; head counter = [+pitch, -roll, 0]
            if rig == "R6":
                joints = fr.get("joints")
                if not isinstance(joints, dict):
                    joints = {}
                    fr["joints"] = joints
                _add(joints, "Torso", (-dp, dr, 0.0))
                _add(joints, "Head", (dp, -dr, 0.0))
            else:
                r15 = fr.get("r15_joints")
                if not isinstance(r15, dict):
                    r15 = {}
                    fr["r15_joints"] = r15
                _add(r15, "LowerTorso", (-dp * _R15_LOWER, dr * _R15_LOWER, 0.0))
                _add(r15, "UpperTorso", (-dp * _R15_UPPER, dr * _R15_UPPER, 0.0))
                _add(r15, "Head", (dp, -dr, 0.0))

        if dz != 0.0:
            if not isinstance(root, list):
                root = list(root)
                fr["root"] = root
            root[2] = rz + dz

    return out

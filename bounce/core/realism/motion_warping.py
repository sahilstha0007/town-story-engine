"""Motion warping: fit a recorded move to a target by retiming its flight window and warping the root
trajectory/yaw so a body landmark (hand, foot, head, contact point) hits a world target at t_hit.

Pure stdlib, deterministic, never mutates inputs. Warps the ROOT only (position x/y/z + yaw); it does not solve
limbs, spine or hips — pair with hand-ik / foot-locking / additive-lean for the rest of the body.

Pose frame contract (see .claude/skills/character-realism/SKILL.md):
    {"t": seconds, "root": [x, y, z, yaw], "joints": {...}, "r15_joints": {...}}
World: x right, y forward, z up, yaw radians; yaw 0 faces +y, forward = (-sin yaw, cos yaw),
right = (cos yaw, sin yaw). A landmark is root + yaw-rotated local offset `landmark` = [lx, ly, lz].

Source mapping ("Motion Warping", SOURCE_PROMPTS_THREEJS.md): the source retimes only the flight window
(.442 -> .802 s stretched to .36 -> .56 s, evenly slower, everything after shifted by the same time) and moves
it further/higher so the body clears the rail. `params["retimes"]` does the window retime; `warps` with
`hold: true` carries the position/yaw offset forward for the rest of the clip. Gravity-arc reshaping is not done
here (constant offset only) — see references/10_motion-warping.md.
"""
import copy
import math

NAME = "motion-warping"
TITLE = "Motion warping to targets/obstacles"
RIGS = ("R6", "R15")

PARAMS = {
    # each warp: {"t0", "t1", "t_hit", "target": [x, y, z]?, "yaw": radians?,
    #             "landmark": [lx, ly, lz]? (default [0, 0, 0]), "hold": bool? (keep delta forever after t1)}
    "warps": [],
    "release": 0.25,  # seconds to ease the warp back out after t1 so the path rejoins the track; <=0 = hard stop
    # each retime: {"t0", "t1", "to0": new start, "to1": new end} — piecewise-linear time remap of frame t only
    # (poses untouched); frames before/after the window shift so timing outside stays evenly recorded
    "retimes": [],
}

_TWO_PI = 2.0 * math.pi


def _smootherstep(u):
    if u <= 0.0:
        return 0.0
    if u >= 1.0:
        return 1.0
    return u * u * u * (u * (6.0 * u - 15.0) + 10.0)


def _wrap_angle(a):
    """Shortest signed representation of an angle in [-pi, pi]."""
    return (a + math.pi) % _TWO_PI - math.pi


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError, KeyError):
        return None
    return f if math.isfinite(f) else None


def _vec3(v, default=(0.0, 0.0, 0.0)):
    out = []
    for i in range(3):
        val = None
        if v is not None:
            try:
                val = _num(v[i])
            except (TypeError, KeyError, IndexError):
                val = None
        out.append(val if val is not None else default[i])
    return out


def _opt_vec3(v):
    """List/tuple of >=3 finite numbers -> [x, y, z], else None."""
    if not isinstance(v, (list, tuple)) or len(v) < 3:
        return None
    out = [_num(v[i]) for i in range(3)]
    if any(x is None for x in out):
        return None
    return out


def _root(frame):
    """Root padded to [x, y, z, yaw] floats; non-finite/missing yaw -> 0."""
    r = frame.get("root") if isinstance(frame, dict) else None
    yaw = None
    if isinstance(r, (list, tuple)) and len(r) > 3:
        yaw = _num(r[3])
    return _vec3(r, (0.0, 0.0, 0.0)) + [yaw if yaw is not None else 0.0]


def _rot_xy(lx, ly, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return lx * c - ly * s, lx * s + ly * c


def _sample(frames, t):
    """Root [x, y, z, yaw] at time t: linear between bracketing frames, clamped to the ends. None if no frames.
    Yaw interpolation takes the shortest signed step. Frames with malformed/non-finite t are ignored."""
    pts = []
    for f in frames:
        if not isinstance(f, dict):
            continue
        ft = _num(f.get("t", 0.0))
        if ft is not None:
            pts.append((ft, _root(f)))
    if not pts:
        return None
    pts.sort(key=lambda p: p[0])
    if t <= pts[0][0]:
        return list(pts[0][1])
    if t >= pts[-1][0]:
        return list(pts[-1][1])
    for i in range(1, len(pts)):
        if t <= pts[i][0]:
            ta, ra = pts[i - 1]
            tb, rb = pts[i]
            span = tb - ta
            a = (t - ta) / span if span > 0 else 1.0
            out = [ra[k] + (rb[k] - ra[k]) * a for k in range(3)]
            out.append(ra[3] + _wrap_angle(rb[3] - ra[3]) * a)
            return out
    return list(pts[-1][1])


def _weight(t, t0, t_hit, t1, release, hold=False):
    if t < t0:
        return 0.0
    if t < t_hit:
        return _smootherstep((t - t0) / (t_hit - t0)) if t_hit > t0 else 1.0
    if t <= t1 or hold:
        return 1.0
    if release <= 0.0 or t >= t1 + release:
        return 0.0
    return 1.0 - _smootherstep((t - t1) / release)


def _apply_retimes(frames, retimes):
    """Piecewise-linear remap of each frame's t; poses are left untouched. Invalid windows are skipped."""
    for r in retimes:
        if not isinstance(r, dict):
            continue
        t0, t1 = _num(r.get("t0")), _num(r.get("t1"))
        to0 = _num(r.get("to0"))
        to1 = _num(r.get("to1"))
        to0 = t0 if to0 is None else to0
        to1 = t1 if to1 is None else to1
        if t0 is None or t1 is None or t1 <= t0 or to1 <= to0:
            continue
        for f in frames:
            if not isinstance(f, dict):
                continue
            t = _num(f.get("t"))
            if t is None:
                continue
            if t <= t0:
                nt = t + (to0 - t0)
            elif t >= t1:
                nt = t + (to1 - t1)
            else:
                nt = to0 + (t - t0) * (to1 - to0) / (t1 - t0)
            f["t"] = nt


def _apply_one(frames, w, release):
    if not isinstance(w, dict):
        return
    t_hit = _num(w.get("t_hit"))
    if t_hit is None:
        return
    t0 = _num(w.get("t0"))
    t0 = t_hit if t0 is None else min(t0, t_hit)
    t1 = _num(w.get("t1"))
    t1 = t_hit if t1 is None else max(t1, t_hit)

    target = _opt_vec3(w.get("target"))
    yaw_target = _num(w.get("yaw"))
    has_pos = target is not None
    has_yaw = yaw_target is not None
    if not has_pos and not has_yaw:
        return
    hold = bool(w.get("hold"))

    hit = _sample(frames, t_hit)
    if hit is None:
        return
    dyaw = _wrap_angle(yaw_target - hit[3]) if has_yaw else 0.0
    lx, ly, lz = _vec3(w.get("landmark"))
    # rotate the landmark by the heading the body has at the hit after this warp yaw delta
    rx, ry = _rot_xy(lx, ly, hit[3] + dyaw)

    dpos = None
    if has_pos:
        tx, ty, tz = target
        dpos = (tx - (hit[0] + rx), ty - (hit[1] + ry), tz - (hit[2] + lz))

    for f in frames:
        if not isinstance(f, dict):
            continue
        t = _num(f.get("t"))
        if t is None:
            continue
        s = _weight(t, t0, t_hit, t1, release, hold)
        if s == 0.0:
            continue
        r = _root(f)
        if dpos is not None:
            r[0] += dpos[0] * s
            r[1] += dpos[1] * s
            r[2] += dpos[2] * s
        if has_yaw:
            r[3] += dyaw * s
        f["root"] = r


def apply(frames, rig="R6", params=None):
    """Return a new list of pose frames with params["retimes"] remapping frame times and each warp in
    params["warps"] applied in order to root x/y/z/yaw. Never mutates inputs; no retimes/warps (or an
    unsupported rig) returns an unmodified deep copy."""
    work = copy.deepcopy(list(frames)) if frames else []
    if rig not in RIGS or not work:
        return work
    p = params if isinstance(params, dict) else {}
    retimes = p.get("retimes")
    if isinstance(retimes, (list, tuple)):
        _apply_retimes(work, retimes)
    warps = p.get("warps")
    if not warps or not isinstance(warps, (list, tuple)):
        return work
    release = _num(p.get("release"))
    if release is None:
        release = PARAMS["release"]
    for w in warps:
        _apply_one(work, w, release)
    return work

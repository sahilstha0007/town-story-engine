"""Overlapping action (feature 04): per-bone damped angular springs for secondary motion.

Every chain (feathers, tail, cape) is a set of independent segments.  Each segment has its
own unit world direction and is pulled toward its own goal direction by a 2nd-order
"spring with a brake" (natural frequency, damping ratio).  No segment is driven by the
segment before it — they simply share an anchor and goal family, so the chain cannot whip
or curl up through linked-bone feedback.

Source mapping (three.js reference; units: 1 stud = 0.28 m, gravity 9.8 m/s^2 = 35.0 studs/s^2):
    kind="feather"  goal = stiff-head direction + body push + wind; freq 6 -> 2 Hz, brake .2
    kind="tail"     goal = stiff-hip direction + body push + wind;  freq 4 -> 1.9 Hz, brake .2
    kind="cape"     goal = down gravity + 3 * speed backward;       freq 1.8 -> 1.1 Hz, brake .5
    kind="accessory" legacy generic chain: gravity + body push only, freq 3 -> 1.5 Hz,
                    brake derived from ``damping`` (keeps pre-rewrite chain configs working).
Body pushes are anchor acceleration clamped to ``max_accel`` (default 120 m/s^2).
Cape wind bends backward proportional to horizontal velocity (3 * v, gives ~35 degrees
below level at 4.71 m/s with source gravity); feather/tail wind tilts backward by
0.1 * speed_m_s * ramp, ramp rising from root (1/n) to tip (1.0).  Simulation advances at
240 Hz (``STEP_HZ``) with deterministically capped substeps.

Segment swing angles are written to ``frame["secondary"][chain_name]`` as one
``[x, y, z]`` triple in radians per segment (actor yaw-local, rest = hanging down):
    x = forward/back deflection, + tilts the segment tip forward (+Y local)
    y = lateral deflection,     + tilts the segment tip to the actor's right (+X local)
    z = reserved twist, currently 0.0
The local direction is reconstructed as ``(sin(y), cos(y)*sin(x), -cos(y)*cos(x))``.

Anchor model: a frame root is ``[x, y, z, yaw]`` (studs, radians; x right, y forward,
z up, yaw 0 faces +Y).  A named anchor is a fixed local offset on the body centre line
(see ``ANCHOR_OFFSETS``), rotated by yaw and added to root.  Torso/head joint rotations
are deliberately ignored here; this is a lightweight kinematic approximation, not a
bone-matrix evaluation.  A chain's ``anchor`` may also be an explicit local offset
``[x, y, z]``.

Missing DOF clamps: no rig has cape/hair/feather bones and this solver does not do cloth,
column spacing, collision or twist; output is per-segment swing angles only.  R6/R15 share
the same emitter; R6 has an optional ``head_follow`` additive Head lag, R15 ignores it.

Pure stdlib, deterministic, no Blender imports, never mutates the input frames.
"""
import copy
import math

NAME = "overlapping-action"
TITLE = "Overlapping action — cape/feathers lag behind"
RIGS = ("R6", "R15")

STUD_M = 0.28                               # metres per stud
GRAVITY_STUDS = 9.8 / STUD_M                # source 9.8 m/s^2 in studs/s^2 (35.0)
MAX_ACCEL_MS2 = 120.0                       # source push cap in m/s^2
MAX_ACCEL_STUDS = MAX_ACCEL_MS2 / STUD_M    # ~428.57 studs/s^2
STEP_HZ = 240.0                             # source integration rate

# Local body points (x right, y forward, z up from the root/feet) used by anchor_world().
# Heights follow the R15 rig proportions (hip ~2.06, head top ~4.92 studs); R6 shares the
# same approximate offsets because the solver only consumes root + yaw.
ANCHOR_OFFSETS = {
    "Root": (0.0, 0.0, 0.0),
    "Hips": (0.0, 0.0, 2.06),
    "LowerTorso": (0.0, 0.0, 2.06),
    "Chest": (0.0, 0.0, 3.15),
    "UpperTorso": (0.0, 0.0, 3.15),
    "Head": (0.0, 0.0, 4.35),
}

# Kind presets.  gravity/wind/ripple are None for "accessory" so legacy chain dicts keep
# the old defaults (gravity 50, no wind, damping key) unless they opt into a kind.
_KIND_PRESETS = {
    "accessory": {
        "freq_root": 3.0, "freq_tip": 1.5, "brake": None,
        "wind": 0.0, "gravity": None, "ripple": 0.0,
    },
    "feather": {
        "freq_root": 6.0, "freq_tip": 2.0, "brake": 0.2,
        "wind": 0.1, "gravity": GRAVITY_STUDS, "ripple": 0.0,
    },
    "tail": {
        "freq_root": 4.0, "freq_tip": 1.9, "brake": 0.2,
        "wind": 0.1, "gravity": GRAVITY_STUDS, "ripple": 0.0,
    },
    "cape": {
        "freq_root": 1.8, "freq_tip": 1.1, "brake": 0.5,
        "wind": 3.0, "gravity": GRAVITY_STUDS, "ripple": 0.04,
    },
}

CHAIN_DEFAULTS = {
    "anchor": "UpperTorso",
    "segments": 4,
    "segment_len": 0.5,
    "stiffness": 1.0,   # scales spring frequency by sqrt(stiffness), clamped to [0, 1]
    "damping": 4.0,     # legacy linear rate (1/s): brake = damping / (2*omega), clamped [0, 1]
    "gravity": 50.0,    # world downward acceleration, studs/s^2 (legacy default)
    "kind": "accessory",
    "wind": None,       # overrides kind wind (cape: velocity multiplier; feather/tail: rad per m/s)
    "brake": None,      # explicit damping ratio 0..1 (1 = critically damped, no overshoot)
    "ripple": None,     # cape ripple amplitude radians (0 disables)
    "freq_root": None,  # Hz at segment 0; overrides kind
    "freq_tip": None,   # Hz at last segment; overrides kind
    "max_accel": MAX_ACCEL_MS2,  # body-push acceleration clamp, m/s^2
}

PARAMS = {
    "chains": [],
    "head_follow": False,       # R6-only opt-in additive Head lag (ignored on R15)
    "head_follow_gain": 0.15,   # radians of Head lag per radian of virtual-chain swing
    "fps": 30.0,                # fallback dt when frame["t"] is missing/invalid
}

_MAX_SEGMENTS = 64
_MAX_DT = 0.5
_MAX_SUBSTEPS = int(STEP_HZ * _MAX_DT)
_MAX_FREQ = 20.0
_MIN_FREQ = 0.05
_MAX_WIND_ANGLE = 1.2          # radians (~69 deg) clamp on feather/tail wind bend
_HEAD_MAX_ADD = 0.2
_EPS = 1e-9
_HEAD_CHAIN_NAME = "__r6_head_follow__"


def _num(value, default=0.0):
    """Finite float or default (never NaN/inf)."""
    try:
        out = float(value)
    except (TypeError, ValueError):
        return float(default)
    return out if math.isfinite(out) else float(default)


def _clean(value, ndigits=6):
    """Round tiny/negative-zero values to clean deterministic floats."""
    value = _num(value, 0.0)
    if abs(value) < 1e-9:
        return 0.0
    return round(value, ndigits)


def _clamp(value, lo, hi):
    return max(lo, min(hi, value))


def _pair(src, key, fallback):
    """Read a scalar or 2-item list/tuple into (root, tip)."""
    val = src.get(key)
    if isinstance(val, (list, tuple)) and len(val) >= 2:
        return _num(val[0], fallback), _num(val[1], fallback)
    if isinstance(val, (int, float)) and math.isfinite(float(val)):
        return float(val), float(val)
    return fallback, fallback


def resolve_chain(chain, index=0):
    """Return a validated copy of one chain config with defaults filled and values clamped.

    ``segments`` is clamped to 1..64, ``stiffness`` to 0..1, ``damping`` >= 0,
    ``segment_len`` >= 1e-3, frequencies to 0.05..20 Hz, ``brake`` to 0..1
    (None = derived per segment from ``damping``), ``max_accel`` >= 0 m/s^2.
    Unknown anchors fall back to ``UpperTorso``; unknown kinds fall back to ``accessory``.
    """
    src = chain if isinstance(chain, dict) else {}
    name = src.get("name")
    if not isinstance(name, str) or not name:
        name = "chain_%d" % index

    anchor = src.get("anchor", CHAIN_DEFAULTS["anchor"])
    if isinstance(anchor, (list, tuple)) and len(anchor) >= 3:
        resolved_anchor = (_num(anchor[0]), _num(anchor[1]), _num(anchor[2]))
    elif isinstance(anchor, str) and anchor in ANCHOR_OFFSETS:
        resolved_anchor = anchor
    else:
        resolved_anchor = CHAIN_DEFAULTS["anchor"]

    kind = src.get("kind", CHAIN_DEFAULTS["kind"])
    if not isinstance(kind, str) or kind not in _KIND_PRESETS:
        kind = "accessory"
    preset = _KIND_PRESETS[kind]

    segments = int(round(_num(src.get("segments", CHAIN_DEFAULTS["segments"]),
                              CHAIN_DEFAULTS["segments"])))
    segments = max(1, min(_MAX_SEGMENTS, segments))
    segment_len = max(1e-3, _num(src.get("segment_len", CHAIN_DEFAULTS["segment_len"]),
                                 CHAIN_DEFAULTS["segment_len"]))
    stiffness = _clamp(_num(src.get("stiffness", CHAIN_DEFAULTS["stiffness"]),
                            CHAIN_DEFAULTS["stiffness"]), 0.0, 1.0)
    damping = max(0.0, _num(src.get("damping", CHAIN_DEFAULTS["damping"]),
                            CHAIN_DEFAULTS["damping"]))

    if "gravity" in src:
        gravity = _num(src["gravity"], CHAIN_DEFAULTS["gravity"])
    elif preset["gravity"] is not None:
        gravity = preset["gravity"]
    else:
        gravity = CHAIN_DEFAULTS["gravity"]

    # Frequency root/tip: explicit freq_root/freq_tip or swing_hz override the kind preset.
    f_root = preset["freq_root"]
    f_tip = preset["freq_tip"]
    if "swing_hz" in src:
        f_root, f_tip = _pair(src, "swing_hz", (f_root, f_tip))
    if "freq_root" in src:
        f_root = _num(src["freq_root"], f_root)
    if "freq_tip" in src:
        f_tip = _num(src["freq_tip"], f_tip)
    f_root = _clamp(f_root, _MIN_FREQ, _MAX_FREQ)
    f_tip = _clamp(f_tip, _MIN_FREQ, _MAX_FREQ)

    # Brake (damping ratio): explicit brake wins; a non-accessory kind uses its preset
    # unless the caller supplied the legacy damping key; otherwise derive from damping.
    if "brake" in src and src["brake"] is not None:
        brake = _clamp(_num(src["brake"], 0.0), 0.0, 1.0)
    elif kind != "accessory" and "damping" not in src:
        brake = preset["brake"]
    else:
        brake = None

    if "wind" in src and src["wind"] is not None:
        wind = max(0.0, _num(src["wind"], preset["wind"]))
    else:
        wind = preset["wind"]

    if "ripple" in src and src["ripple"] is not None:
        ripple = _clamp(_num(src["ripple"], preset["ripple"]), 0.0, 0.5)
    else:
        ripple = preset["ripple"]

    max_accel = max(0.0, _num(src.get("max_accel", CHAIN_DEFAULTS["max_accel"]),
                              CHAIN_DEFAULTS["max_accel"]))

    return {
        "name": name,
        "anchor": resolved_anchor,
        "segments": segments,
        "segment_len": segment_len,
        "stiffness": stiffness,
        "damping": damping,
        "gravity": gravity,
        "kind": kind,
        "wind": wind,
        "brake": brake,
        "ripple": ripple,
        "freq_root": f_root,
        "freq_tip": f_tip,
        "max_accel": max_accel,
    }


def _anchor_offset(anchor):
    if isinstance(anchor, (list, tuple)) and len(anchor) >= 3:
        return (_num(anchor[0]), _num(anchor[1]), _num(anchor[2]))
    if isinstance(anchor, str) and anchor in ANCHOR_OFFSETS:
        return ANCHOR_OFFSETS[anchor]
    return ANCHOR_OFFSETS[CHAIN_DEFAULTS["anchor"]]


def anchor_world(root, anchor="UpperTorso"):
    """Return the world-space anchor point for a frame root ``[x, y, z, yaw]``.

    The anchor offset is specified in actor-local coordinates (x right, y forward,
    z up), rotated around world Z by yaw and added to the root position.  Missing or
    malformed root components default to zero instead of raising.
    """
    r = root if isinstance(root, (list, tuple)) else ()
    x = _num(r[0]) if len(r) > 0 else 0.0
    y = _num(r[1]) if len(r) > 1 else 0.0
    z = _num(r[2]) if len(r) > 2 else 0.0
    yaw = _num(r[3]) if len(r) > 3 else 0.0
    ox, oy, oz = _anchor_offset(anchor)
    c = math.cos(yaw)
    s = math.sin(yaw)
    return (x + ox * c - oy * s, y + ox * s + oy * c, z + oz)


def rest_offset(chain):
    """Local-space rest points for a chain: anchor origin (0,0,0) then straight down -Z.

    Returns ``segments + 1`` points at ``[0, 0, -k * segment_len]`` for k = 0..segments.
    """
    cfg = resolve_chain(chain)
    length = cfg["segment_len"]
    return [[0.0, 0.0, _clean(-k * length)] for k in range(cfg["segments"] + 1)]


def rest_swing(chain):
    """Rest swing rows for a chain: one ``[0.0, 0.0, 0.0]`` per segment."""
    return [[0.0, 0.0, 0.0] for _ in range(resolve_chain(chain)["segments"])]


def _root_of(frame):
    if isinstance(frame, dict):
        return frame.get("root")
    return None


def _yaw_of(frame):
    root = _root_of(frame)
    if isinstance(root, (list, tuple)) and len(root) > 3:
        return _num(root[3])
    return 0.0


def _dt_between(prev_frame, frame, default_dt):
    """Frame delta in seconds, clamped to [1e-4, _MAX_DT] with fallback dt when invalid."""
    t0 = prev_frame.get("t") if isinstance(prev_frame, dict) else None
    t1 = frame.get("t") if isinstance(frame, dict) else None
    try:
        dt = float(t1) - float(t0)
    except (TypeError, ValueError):
        return default_dt
    if not (math.isfinite(dt) and dt > 0.0):
        return default_dt
    return max(1e-4, min(_MAX_DT, dt))


def _direction_to_swing(d, yaw):
    """Convert a world unit direction to actor yaw-local swing ``[x, y, z]`` radians."""
    dx, dy, dz = d[0], d[1], d[2]
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    if not math.isfinite(dist) or dist < _EPS:
        return [0.0, 0.0, 0.0]
    dx /= dist
    dy /= dist
    dz /= dist
    c = math.cos(yaw)
    s = math.sin(yaw)
    # inverse yaw rotation: world -> actor-local (x right, y forward, z up)
    lx = _clamp(dx * c + dy * s, -1.0, 1.0)
    ly = -dx * s + dy * c
    lz = dz
    y = math.asin(lx)
    cos_y = math.sqrt(max(0.0, 1.0 - lx * lx))
    if cos_y < 1e-9:
        x = 0.0
    else:
        x = math.atan2(ly, -lz)
    return [_clean(x), _clean(y), 0.0]


def _clamp_vec(vec, limit):
    mag = math.sqrt(vec[0] * vec[0] + vec[1] * vec[1] + vec[2] * vec[2])
    if mag <= limit or mag < _EPS:
        return [vec[0], vec[1], vec[2]]
    scale = limit / mag
    return [vec[0] * scale, vec[1] * scale, vec[2] * scale]


def _goal_for_segment(chain, k, gravity, accel, vel, speed_h, sim_time):
    """World goal direction for segment k (before normalisation)."""
    kind = chain["kind"]
    n = chain["segments"]
    gx, gy, gz = 0.0, 0.0, -gravity
    vx, vy = vel[0], vel[1]

    if kind == "cape":
        # Weight down plus wind = 3 * speed backward (source check: ~35 deg at 4.71 m/s).
        gx -= chain["wind"] * vx
        gy -= chain["wind"] * vy
    else:
        # Body push: apparent gravity opposite the (clamped) anchor acceleration.
        gx -= accel[0]
        gy -= accel[1]
        gz -= accel[2]
        if kind in ("feather", "tail") and speed_h > _EPS:
            ramp = (k + 1.0) / n
            theta = min(_MAX_WIND_ANGLE,
                        chain["wind"] * speed_h * STUD_M * ramp)
            if theta > 0.0:
                g_eff = max(gravity, 1.0)
                mag = g_eff * math.tan(theta)
                gx -= (vx / speed_h) * mag
                gy -= (vy / speed_h) * mag

    # Cape ripples: small deterministic lateral wave running down the columns.
    ripple = chain["ripple"]
    if ripple > 0.0 and speed_h > 0.05:
        base_mag = math.sqrt(gx * gx + gy * gy + gz * gz)
        if base_mag > _EPS:
            speed_factor = min(1.0, speed_h * STUD_M / 2.0)
            phase = (sim_time * 2.0 * math.pi * 1.3 + k * 1.1
                     + 0.5 * math.sin(sim_time * 2.0 * math.pi * 0.7 + k * 1.7))
            lat = ripple * speed_factor * base_mag * math.sin(phase)
            gx += -(vy / speed_h) * lat
            gy += (vx / speed_h) * lat
    return [gx, gy, gz]


def _simulate_chain(frames, chain, default_dt):
    """Simulate independent angular springs; return per-frame per-segment swing rows."""
    n = chain["segments"]
    stiffness = chain["stiffness"]
    gravity = chain["gravity"]
    kind = chain["kind"]
    max_accel_studs = chain["max_accel"] / STUD_M

    anchors = [anchor_world(_root_of(f), chain["anchor"]) for f in frames]
    yaws = [_yaw_of(f) for f in frames]

    # Precompute per-segment natural frequency and damping ratio.
    omegas = []
    zetas = []
    for k in range(n):
        frac = (k / (n - 1.0)) if n > 1 else 0.0
        freq = chain["freq_root"] + (chain["freq_tip"] - chain["freq_root"]) * frac
        omega = 2.0 * math.pi * freq * math.sqrt(stiffness)
        if chain["brake"] is not None:
            zeta = chain["brake"]
        elif omega > _EPS:
            zeta = _clamp(chain["damping"] / (2.0 * omega), 0.0, 1.0)
        else:
            zeta = 0.0
        omegas.append(omega)
        zetas.append(zeta)

    # Frame 0 starts settled: all segments hanging straight down in world space.
    dirs = [[0.0, 0.0, -1.0] for _ in range(n)]
    vels = [[0.0, 0.0, 0.0] for _ in range(n)]
    result = [rest_swing(chain)]
    if len(frames) == 1:
        return result

    prev_vel = (0.0, 0.0, 0.0)
    last_goals = [[0.0, 0.0, -1.0] for _ in range(n)]
    sim_time = 0.0

    for i in range(1, len(frames)):
        dt = _dt_between(frames[i - 1], frames[i], default_dt)
        nsub = max(1, min(_MAX_SUBSTEPS, int(math.ceil(dt * STEP_HZ))))
        h = dt / nsub

        ax0, ay0, az0 = anchors[i - 1]
        ax1, ay1, az1 = anchors[i]
        vel = ((ax1 - ax0) / dt, (ay1 - ay0) / dt, (az1 - az0) / dt)
        if i > 1:
            accel = ((vel[0] - prev_vel[0]) / dt,
                     (vel[1] - prev_vel[1]) / dt,
                     (vel[2] - prev_vel[2]) / dt)
        else:
            accel = (0.0, 0.0, 0.0)
        prev_vel = vel
        accel = _clamp_vec(accel, max_accel_studs)
        speed_h = math.sqrt(vel[0] * vel[0] + vel[1] * vel[1])

        goals = []
        for k in range(n):
            g = _goal_for_segment(chain, k, gravity, accel, vel, speed_h, sim_time)
            mag = math.sqrt(g[0] * g[0] + g[1] * g[1] + g[2] * g[2])
            if not math.isfinite(mag) or mag < _EPS:
                g = last_goals[k][:]
            else:
                g = [g[0] / mag, g[1] / mag, g[2] / mag]
                last_goals[k] = g
            goals.append(g)

        # Independent 2nd-order spherical springs, stepped at STEP_HZ.
        for _ in range(nsub):
            for k in range(n):
                d = dirs[k]
                v = vels[k]
                g = goals[k]
                omega = omegas[k]
                if omega > _EPS:
                    w2 = omega * omega
                    c = 2.0 * zetas[k] * omega
                    ax = w2 * (g[0] - d[0]) - c * v[0]
                    ay = w2 * (g[1] - d[1]) - c * v[1]
                    az = w2 * (g[2] - d[2]) - c * v[2]
                else:
                    ax = ay = az = 0.0
                v[0] += ax * h
                v[1] += ay * h
                v[2] += az * h
                dot = v[0] * d[0] + v[1] * d[1] + v[2] * d[2]
                v[0] -= dot * d[0]
                v[1] -= dot * d[1]
                v[2] -= dot * d[2]
                nx = d[0] + v[0] * h
                ny = d[1] + v[1] * h
                nz = d[2] + v[2] * h
                norm = math.sqrt(nx * nx + ny * ny + nz * nz)
                if not math.isfinite(norm) or norm < _EPS:
                    nx, ny, nz = 0.0, 0.0, -1.0
                    v[0] = v[1] = v[2] = 0.0
                else:
                    nx /= norm
                    ny /= norm
                    nz /= norm
                d[0], d[1], d[2] = nx, ny, nz
                dot = v[0] * nx + v[1] * ny + v[2] * nz
                v[0] -= dot * nx
                v[1] -= dot * ny
                v[2] -= dot * nz

        sim_time += dt
        yaw = yaws[i]
        result.append([_direction_to_swing(dirs[k], yaw) for k in range(n)])
    return result


def _head_follow_chain():
    return resolve_chain({
        "name": _HEAD_CHAIN_NAME,
        "anchor": "Head",
        "segments": 1,
        "segment_len": 0.5,
        "stiffness": 1.0,
        "damping": 8.0,
        "gravity": CHAIN_DEFAULTS["gravity"],
    })


def apply(frames, rig="R6", params=None):
    """Return a new list of frames with overlapping-action secondary motion attached.

    With no ``chains`` configured and ``head_follow`` off, the result is an exact
    unmodified copy (no ``secondary`` key is added).  For every configured chain the
    output adds ``frame["secondary"][chain["name"]] = [[x, y, z], ...]`` (radians per
    segment, actor yaw-local).  R6 with ``params["head_follow"] = True`` also adds a
    small clamped additive lag to ``joints["Head"]``; R15 ignores ``head_follow``.
    Unsupported rigs return an unmodified copy.  Input frames are never mutated.
    """
    if not frames:
        return []
    out = copy.deepcopy(list(frames))
    if rig not in RIGS:
        return out

    cfg = dict(PARAMS)
    if isinstance(params, dict):
        cfg.update(params)

    raw_chains = cfg.get("chains")
    if not isinstance(raw_chains, (list, tuple)):
        raw_chains = []
    chains = [resolve_chain(c, i) for i, c in enumerate(raw_chains)]
    head_follow = bool(cfg.get("head_follow")) and rig == "R6"
    if not chains and not head_follow:
        return out

    fps = _num(cfg.get("fps"), 30.0)
    if fps <= 0.0:
        fps = 30.0
    default_dt = 1.0 / fps

    sim_chains = list(chains)
    if head_follow:
        sim_chains.append(_head_follow_chain())
    results = {}
    for chain in sim_chains:
        results[chain["name"]] = _simulate_chain(out, chain, default_dt)

    for i, frame in enumerate(out):
        if not isinstance(frame, dict):
            continue
        if chains:
            secondary = frame.get("secondary")
            if not isinstance(secondary, dict):
                secondary = {}
                frame["secondary"] = secondary
            for chain in chains:
                secondary[chain["name"]] = copy.deepcopy(results[chain["name"]][i])
        if head_follow:
            swing = results[_HEAD_CHAIN_NAME][i][0]
            gain = max(0.0, _num(cfg.get("head_follow_gain"), 0.15))
            add_x = _clamp(gain * swing[0], -_HEAD_MAX_ADD, _HEAD_MAX_ADD)
            add_y = _clamp(gain * swing[1], -_HEAD_MAX_ADD, _HEAD_MAX_ADD)
            joints = frame.get("joints")
            if not isinstance(joints, dict):
                joints = {}
                frame["joints"] = joints
            head = joints.get("Head")
            if isinstance(head, (list, tuple)) and len(head) >= 3:
                head = [_num(head[0]), _num(head[1]), _num(head[2])]
            else:
                head = [0.0, 0.0, 0.0]
            head[0] = _clean(head[0] + add_x)
            head[1] = _clean(head[1] + add_y)
            joints["Head"] = head
    return out

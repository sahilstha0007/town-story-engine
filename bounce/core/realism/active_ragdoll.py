"""Active ragdoll: physical impact reaction (root impulse + compliant joints) that recovers to the animation.

Pure-Python solver (stdlib only). Contract: `.claude/skills/character-realism/SKILL.md`.
Reference: `.claude/skills/character-realism/references/15_active-ragdoll.md`.

Pose frame: {"t": sec, "root": [x, y, z, yaw], "joints": {...}, "r15_joints": {...}}
Root: studs / radians; world x right, y forward, z up; yaw + = turn left, yaw 0 faces +y.
Joints: importer eulers (Torso [x=-pitch, y=roll, z=twist], Left/Right Arm/Leg [swing, +-raise, -+twist]).

`params["impacts"]` is a list of dicts:
    {"t": sec,                      # absolute time on the frame timeline (seconds)
     "impulse": [ix, iy, iz],       # world-axis linear velocity change (studs/s) at mass 1
     "torque": [pitch, roll, yaw],  # optional angular velocity change (rad/s): +pitch = forward lean,
                                    #   +roll = roll toward own right, +yaw = turn left (around +z)
     "duration": sec,               # reaction window (default PARAMS["duration"]); frame at t+duration is original
     "strength": 1.0,               # scalar on impulse and torque
     "mass": 1.0,                   # optional: dv = impulse * strength / mass (same for torque)
     "damping": 1.0,                # optional: multiplier on all angular damping coefficients (2 = settles faster)}

Model: each impact is simulated independently (fixed-step semi-implicit Euler, dt <= params["substep"]) and
superposed. Root offset is a damped spring toward the animated trajectory + gravity on z + ground clamp at
params["ground_z"] + ground friction. Root yaw and torso pitch/roll/twist are damped angular springs; head, arms
and legs are follow-springs driven by the torso (lagging chain), knees/elbows/feet follow the limbs. A recovery
window fades every deviation to exactly 0 at t + duration, and frames outside every window are left untouched.

R6: 6 semantic joints only (reduced DOF: no elbows, knees, wrists or feet; Torso pitch/roll/twist, Head, arms
swing + flare, legs swing + spread). R15: same semantic joints plus `r15_joints` for all 15 bones (torso 40/60
split, elbows, wrists, knees, feet).
"""
import copy
import json
import math
import os

NAME = "active-ragdoll"
TITLE = "Active ragdoll impact response"
RIGS = ("R6", "R15")

PARAMS = {
    "impacts": [],              # list of impact dicts (see module docstring)

    "duration": 0.8,            # default reaction window (s)
    "ground_z": 0.0,            # root z is never pushed below this (studs)
    "gravity": 120.0,           # studs/s^2 on root z deviation while airborne
    "fps": 30.0,                # fallback frame step when a frame has no "t"
    "substep": 1.0 / 240.0,     # max integration step (s)
    "max_substeps": 20000,      # cap on steps per impact (larger durations get coarser steps)
    "mass": 1.0,                # default mass: impulse/torque are divided by it
    "height": 4.92,             # character height (prashna_r15 rig_meta); scales push->tilt coupling

    "linear_stiffness": 50.0,   # 1/s^2 root recovery spring toward the animation
    "linear_damping": 12.0,     # 1/s root damping
    "angular_stiffness": 80.0,  # 1/s^2 torso pitch/roll + root yaw recovery
    "angular_damping": 14.0,    # 1/s
    "ground_friction": 8.0,     # 1/s extra horizontal velocity decay while grounded
    "torso_push_gain": 0.25,    # rad/s of torso lean per stud/s of push at height 4.92 (scaled by 4.92/height)
    "twist_lag": 0.35,          # torso twist lagging opposite root yaw (fraction)
    "twist_stiffness": 90.0,
    "twist_damping": 10.0,

    "head_follow": 0.55,        # head nod/tilt follow torso pitch/roll; turn follows 0.6*this * yaw
    "head_stiffness": 110.0,
    "head_damping": 7.0,

    "arm_swing_gain": 0.7,      # arm swing follows -gain * torso pitch (arms trail behind the lean)
    "arm_raise_gain": 0.35,     # arm flare follows gain * hypot(roll, 0.5*pitch)
    "arm_stiffness": 130.0,
    "arm_damping": 6.0,

    "leg_swing_gain": 0.45,     # leg swing follows -gain * torso pitch
    "leg_spread_gain": 0.25,    # leg spread follows gain * hypot(roll, 0.35*pitch)
    "leg_stiffness": 150.0,
    "leg_damping": 9.0,

    "knee_gain": 0.8,           # R15 knee bend follows gain * (abs(pitch) + 0.5*abs(roll))
    "elbow_gain": 0.6,          # R15 elbow bend follows gain * (arm flare + 0.5*hypot(pitch, roll))
    "ankle_gain": 0.32,         # R15 foot counter-rotates gain * knee (same ratio as the renderer)
    "hand_gain": 0.25,          # R15 wrist follows gain * arm swing

    "max_root_offset": 3.0,     # clamp on root deviation per axis (studs)
    "max_joint_dev": 1.0,       # clamp on any joint deviation (rad)
    "recovery_blend": 0.25,     # last fraction of duration over which deviations fade to exact 0
}

_EPS = 1e-9

# Flat state layout: each DOF owns a position and a velocity slot.
_KEYS = (
    "px", "vx", "py", "vy", "pz", "vz",           # root offset + velocity (studs, studs/s)
    "yaw", "vyaw",                                # root yaw deviation + rate (rad, rad/s)
    "tp", "vtp", "tr", "vtr", "tw", "vtw",        # torso pitch/roll/twist + rates (rad, rad/s)
    "hn", "vhn", "ht", "vht", "hy", "vhy",        # head nod/tilt/turn follows
    "asw", "vasw", "ara", "vara",                 # arm swing / flare follows
    "lsw", "vlsw", "lsp", "vlsp",                 # leg swing / spread follows
    "kn", "vkn", "el", "vel",                     # knee bend / elbow bend follows
)
_I = {k: i for i, k in enumerate(_KEYS)}

_HEIGHT_REF = 4.92


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def _finite(v, default=0.0):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    return f if math.isfinite(f) else default


def _vec3(v):
    if isinstance(v, (list, tuple)) and len(v) >= 3:
        return [_finite(v[0]), _finite(v[1]), _finite(v[2])]
    return [0.0, 0.0, 0.0]


def _root(fr):
    r = fr.get("root") if isinstance(fr, dict) else None
    if isinstance(r, (list, tuple)) and len(r) >= 4:
        return [_finite(r[0]), _finite(r[1]), _finite(r[2]), _finite(r[3])]
    return [0.0, 0.0, 0.0, 0.0]


def _time(fr, fallback):
    t = fr.get("t") if isinstance(fr, dict) else None
    if t is None:
        return fallback
    try:
        f = float(t)
    except (TypeError, ValueError):
        return fallback
    return f if math.isfinite(f) else fallback


def _impact_dict(it, p):
    """Validate/complete one impact dict; None when it cannot do anything."""
    if not isinstance(it, dict):
        return None
    t = _finite(it.get("t"), float("nan"))
    if not math.isfinite(t):
        return None
    impulse = _vec3(it.get("impulse"))
    torque = _vec3(it.get("torque"))
    strength = _finite(it.get("strength", 1.0), 1.0)
    if strength == 0.0:
        return None
    if all(abs(x) <= _EPS for x in impulse) and all(abs(x) <= _EPS for x in torque):
        return None
    dur = _finite(it.get("duration", p["duration"]), p["duration"])
    if dur <= _EPS:
        return None
    mass = _finite(it.get("mass", p["mass"]), p["mass"])
    if mass <= _EPS:
        mass = p["mass"]
    damping = _finite(it.get("damping", 1.0), 1.0)
    if damping <= _EPS:
        damping = 1.0
    return {"t": t, "impulse": impulse, "torque": torque, "strength": strength,
            "duration": dur, "mass": mass, "damping": damping}


def _window(s, dur, rb):
    """Recovery window: 1 during the reaction, smoothstep to exactly 0 at s = dur, 0 outside."""
    if s < 0.0 or s >= dur:
        return 0.0
    if rb <= 0.0:
        return 1.0
    t0 = dur * (1.0 - rb)
    if s <= t0:
        return 1.0
    u = (s - t0) / (dur - t0)
    return 1.0 - u * u * (3.0 - 2.0 * u)


def _simulate(imp, orig_z, orig_yaw, p):
    """Integrate one impact state on a fixed grid h = duration / K. Returns (samples, h, K)."""
    dur = imp["duration"]
    h_req = max(1e-5, _finite(p["substep"], 1.0 / 240.0))
    max_steps = max(1, int(_finite(p["max_substeps"], 20000)))
    k_steps = min(max_steps, max(1, int(math.ceil(dur / h_req - 1e-9))))
    h = dur / k_steps

    s = [0.0] * len(_KEYS)
    scale = imp["strength"] / imp["mass"]
    dvx = imp["impulse"][0] * scale
    dvy = imp["impulse"][1] * scale
    dvz = imp["impulse"][2] * scale
    om_p, om_r, om_y = (imp["torque"][0] * scale, imp["torque"][1] * scale, imp["torque"][2] * scale)

    # push at chest height leans the torso in the push direction (body axes at the impact yaw)
    fx, fy = -math.sin(orig_yaw), math.cos(orig_yaw)
    rx, ry = math.cos(orig_yaw), math.sin(orig_yaw)
    push = _finite(p["torso_push_gain"], 0.0) * _HEIGHT_REF / max(0.5, _finite(p["height"], _HEIGHT_REF))
    dv_fwd = dvx * fx + dvy * fy
    dv_right = dvx * rx + dvy * ry

    s[_I["vx"]] = dvx
    s[_I["vy"]] = dvy
    s[_I["vz"]] = dvz
    s[_I["vyaw"]] = om_y
    s[_I["vtp"]] = om_p + push * dv_fwd
    s[_I["vtr"]] = om_r + push * dv_right

    g = max(0.0, _finite(p["gravity"], 120.0))
    ground = _finite(p["ground_z"], 0.0)
    lin_k = max(0.0, _finite(p["linear_stiffness"], 50.0))
    lin_c = max(0.0, _finite(p["linear_damping"], 12.0))
    dmul = imp["damping"]
    ang_k = max(0.0, _finite(p["angular_stiffness"], 80.0))
    ang_c = max(0.0, _finite(p["angular_damping"], 14.0)) * dmul
    tw_k, tw_c = max(0.0, _finite(p["twist_stiffness"], 90.0)), max(0.0, _finite(p["twist_damping"], 10.0)) * dmul
    hd_k, hd_c = max(0.0, _finite(p["head_stiffness"], 110.0)), max(0.0, _finite(p["head_damping"], 7.0)) * dmul
    ar_k, ar_c = max(0.0, _finite(p["arm_stiffness"], 130.0)), max(0.0, _finite(p["arm_damping"], 6.0)) * dmul
    lg_k, lg_c = max(0.0, _finite(p["leg_stiffness"], 150.0)), max(0.0, _finite(p["leg_damping"], 9.0)) * dmul
    fric = max(0.0, _finite(p["ground_friction"], 8.0))
    max_off = max(0.0, _finite(p["max_root_offset"], 3.0))
    max_j = max(0.0, _finite(p["max_joint_dev"], 1.0))
    twist_lag = _finite(p["twist_lag"], 0.35)
    hd_g = _finite(p["head_follow"], 0.55)
    arm_sw_g = _finite(p["arm_swing_gain"], 0.7)
    arm_ra_g = _finite(p["arm_raise_gain"], 0.35)
    leg_sw_g = _finite(p["leg_swing_gain"], 0.45)
    leg_sp_g = _finite(p["leg_spread_gain"], 0.25)
    knee_g = _finite(p["knee_gain"], 0.8)
    elbow_g = _finite(p["elbow_gain"], 0.6)

    samples = [s[:]]
    for _ in range(k_steps):
        # ---- root translation
        px, vx, py, vy, pz, vz = s[0], s[1], s[2], s[3], s[4], s[5]
        grounded = (orig_z + pz) <= ground + 1e-9 and vz <= 0.0
        vx += (-lin_k * px - lin_c * vx) * h
        vy += (-lin_k * py - lin_c * vy) * h
        if grounded:
            vz = 0.0
            fr = math.exp(-fric * h)
            vx *= fr
            vy *= fr
        else:
            vz += (-g - lin_k * pz - lin_c * vz) * h
        px += vx * h
        py += vy * h
        pz += vz * h
        if px > max_off:
            px = max_off
        elif px < -max_off:
            px = -max_off
        if py > max_off:
            py = max_off
        elif py < -max_off:
            py = -max_off
        if orig_z + pz < ground:          # ground clamp: root z never below ground_z
            pz = ground - orig_z
            if vz < 0.0:
                vz = 0.0
        if pz > max_off:
            pz = max_off
            if vz > 0.0:
                vz = 0.0
        s[0], s[1], s[2], s[3], s[4], s[5] = px, vx, py, vy, pz, vz

        # ---- root yaw (damped spring back to animated yaw)
        yaw, vyaw = s[6], s[7]
        vyaw += (-ang_k * yaw - ang_c * vyaw) * h
        yaw = _clamp(yaw + vyaw * h, -max_j, max_j)
        s[6], s[7] = yaw, vyaw

        # ---- torso pitch / roll (torque + push, damped spring)
        tp, vtp = s[8], s[9]
        vtp += (-ang_k * tp - ang_c * vtp) * h
        tp = _clamp(tp + vtp * h, -max_j, max_j)
        s[8], s[9] = tp, vtp
        tr, vtr = s[10], s[11]
        vtr += (-ang_k * tr - ang_c * vtr) * h
        tr = _clamp(tr + vtr * h, -max_j, max_j)
        s[10], s[11] = tr, vtr

        # ---- torso twist lags root yaw in the opposite direction
        tw, vtw = s[12], s[13]
        tgt, tgt_v = -twist_lag * yaw, -twist_lag * vyaw
        vtw += (-tw_k * (tw - tgt) - tw_c * (vtw - tgt_v)) * h
        tw = _clamp(tw + vtw * h, -max_j, max_j)
        s[12], s[13] = tw, vtw

        # ---- head follows torso (nod, tilt, turn) with lag
        hn, vhn = s[14], s[15]
        vhn += (-hd_k * (hn - hd_g * tp) - hd_c * (vhn - hd_g * vtp)) * h
        hn = _clamp(hn + vhn * h, -max_j, max_j)
        s[14], s[15] = hn, vhn
        ht, vht = s[16], s[17]
        vht += (-hd_k * (ht - hd_g * tr) - hd_c * (vht - hd_g * vtr)) * h
        ht = _clamp(ht + vht * h, -max_j, max_j)
        s[16], s[17] = ht, vht
        hy, vhy = s[18], s[19]
        hy_tgt, hy_tgt_v = hd_g * 0.6 * yaw, hd_g * 0.6 * vyaw
        vhy += (-hd_k * (hy - hy_tgt) - hd_c * (vhy - hy_tgt_v)) * h
        hy = _clamp(hy + vhy * h, -max_j, max_j)
        s[18], s[19] = hy, vhy

        # ---- arms: swing trails the torso pitch, flare from lean magnitude
        asw, vasw = s[20], s[21]
        vasw += (-ar_k * (asw + arm_sw_g * tp) - ar_c * (vasw + arm_sw_g * vtp)) * h
        asw = _clamp(asw + vasw * h, -max_j, max_j)
        s[20], s[21] = asw, vasw
        ara, vara = s[22], s[23]
        vara += (-ar_k * (ara - arm_ra_g * math.hypot(tr, 0.5 * tp)) - ar_c * vara) * h
        ara = _clamp(ara + vara * h, 0.0, max_j)
        s[22], s[23] = ara, vara

        # ---- legs: swing trails the torso pitch, stance spreads from lean magnitude
        lsw, vlsw = s[24], s[25]
        vlsw += (-lg_k * (lsw + leg_sw_g * tp) - lg_c * (vlsw + leg_sw_g * vtp)) * h
        lsw = _clamp(lsw + vlsw * h, -max_j, max_j)
        s[24], s[25] = lsw, vlsw
        lsp, vlsp = s[26], s[27]
        vlsp += (-lg_k * (lsp - leg_sp_g * math.hypot(tr, 0.35 * tp)) - lg_c * vlsp) * h
        lsp = _clamp(lsp + vlsp * h, 0.0, max_j)
        s[26], s[27] = lsp, vlsp

        # ---- R15 knees / elbows (positive bend), derived from the limbs
        kn, vkn = s[28], s[29]
        kn_tgt = knee_g * (abs(tp) + 0.5 * abs(tr))
        vkn += (-lg_k * (kn - kn_tgt) - lg_c * vkn) * h
        kn = _clamp(kn + vkn * h, 0.0, max_j)
        s[28], s[29] = kn, vkn
        el, vel = s[30], s[31]
        el_tgt = elbow_g * (ara + 0.5 * math.hypot(tp, tr))
        vel += (-ar_k * (el - el_tgt) - ar_c * vel) * h
        el = _clamp(el + vel * h, 0.0, max_j)
        s[30], s[31] = el, vel

        samples.append(s[:])
    return samples, h, k_steps


def _sample(samples, h, k_steps, s_time):
    """Linearly interpolated state at local time s_time (0 <= s_time < duration)."""
    u = s_time / h
    if u <= 0.0:
        return samples[0]
    if u >= k_steps:
        return samples[k_steps]
    k = int(u)
    f = u - k
    a, b = samples[k], samples[k + 1]
    return [a[j] + (b[j] - a[j]) * f for j in range(len(a))]


def _delta3(joints, name, dx, dy, dz, cap):
    v = _vec3(joints.get(name))
    v[0] += _clamp(dx, -cap, cap)
    v[1] += _clamp(dy, -cap, cap)
    v[2] += _clamp(dz, -cap, cap)
    joints[name] = v


def _apply_dev(fr, rig, dv, cap):
    """Write accumulated semantic deviations onto one frame (root + joints)."""
    dtp, dtr, dtw = dv["tp"], dv["tr"], dv["tw"]
    dhn, dht, dhy = dv["hn"], dv["ht"], dv["hy"]
    dasw, dara = dv["asw"], dv["ara"]
    dlsw, dlsp = dv["lsw"], dv["lsp"]
    dkn, delb = dv["kn"], dv["el"]

    root = fr.get("root")
    root = list(root) if isinstance(root, (list, tuple)) else [0.0, 0.0, 0.0, 0.0]
    while len(root) < 4:
        root.append(0.0)
    root[0] = _finite(root[0]) + _clamp(dv["px"], -cap["off"], cap["off"])
    root[1] = _finite(root[1]) + _clamp(dv["py"], -cap["off"], cap["off"])
    root[2] = max(cap["ground"], _finite(root[2]) + _clamp(dv["pz"], -cap["off"], cap["off"]))
    root[3] = _finite(root[3]) + _clamp(dv["yaw"], -cap["joint"], cap["joint"])
    fr["root"] = root

    joints = fr.get("joints")
    if not isinstance(joints, dict):
        joints = fr["joints"] = {}
    jc = cap["joint"]
    _delta3(joints, "Torso", -dtp, dtr, dtw, jc)
    _delta3(joints, "Head", -dhn, dht, dhy, jc)
    _delta3(joints, "Left Arm", dasw, dara, 0.0, jc)
    _delta3(joints, "Right Arm", dasw, -dara, 0.0, jc)
    _delta3(joints, "Left Leg", dlsw, dlsp, 0.0, jc)
    _delta3(joints, "Right Leg", dlsw, -dlsp, 0.0, jc)

    if rig == "R15":
        r15 = fr.get("r15_joints")
        if not isinstance(r15, dict):
            r15 = fr["r15_joints"] = {}
        # 40/60 torso split, matching bounce/render/blender_render.py
        _delta3(r15, "LowerTorso", -0.4 * dtp, 0.4 * dtr, 0.4 * dtw, jc)
        _delta3(r15, "UpperTorso", -0.6 * dtp, 0.6 * dtr, 0.6 * dtw, jc)
        _delta3(r15, "Head", -dhn, dht, dhy, jc)
        _delta3(r15, "LeftUpperArm", dasw, dara, 0.0, jc)
        _delta3(r15, "RightUpperArm", dasw, -dara, 0.0, jc)
        _delta3(r15, "LeftLowerArm", delb, 0.0, 0.0, jc)
        _delta3(r15, "RightLowerArm", delb, 0.0, 0.0, jc)
        dhand = _finite(cap["hand_gain"], 0.0) * dasw
        _delta3(r15, "LeftHand", dhand, 0.0, 0.0, jc)
        _delta3(r15, "RightHand", dhand, 0.0, 0.0, jc)
        _delta3(r15, "LeftUpperLeg", dlsw, dlsp, 0.0, jc)
        _delta3(r15, "RightUpperLeg", dlsw, -dlsp, 0.0, jc)
        _delta3(r15, "LeftLowerLeg", -dkn, 0.0, 0.0, jc)
        _delta3(r15, "RightLowerLeg", -dkn, 0.0, 0.0, jc)
        dankle = -_finite(cap["ankle_gain"], 0.0) * dkn
        _delta3(r15, "LeftFoot", dankle, 0.0, 0.0, jc)
        _delta3(r15, "RightFoot", dankle, 0.0, 0.0, jc)


def apply(frames, rig="R6", params=None):
    """Return new pose frames with active-ragdoll impact reaction added. Never mutates input."""
    out = copy.deepcopy(list(frames or []))
    n = len(out)
    if n == 0 or rig not in RIGS:
        return out

    p = dict(PARAMS)
    if params:
        p.update(params)

    raw = p.get("impacts") or []
    if not isinstance(raw, (list, tuple)):
        return out
    # Full 23-weight ragdoll impacts ("mode": "ragdoll" or "ragdoll": True).
    rag_raw = [it for it in raw if isinstance(it, dict)
               and (it.get("mode") == "ragdoll" or it.get("ragdoll") is True)]
    legacy_raw = [it for it in raw if not (isinstance(it, dict)
                 and (it.get("mode") == "ragdoll" or it.get("ragdoll") is True))] if rag_raw else raw
    if rag_raw:
        for it in rag_raw:
            if it.get("gate", True) is False:
                return out  # word 14 off: exact untouched copy
        out = apply_ragdoll(out, rig, p, rag_raw)
    raw = legacy_raw
    impacts = []
    for it in raw:
        imp = _impact_dict(it, p)
        if imp is not None:
            impacts.append(imp)
    if not impacts:
        return out

    ts = [_time(fr, i / max(1.0, _finite(p["fps"], 30.0))) for i, fr in enumerate(out)]
    roots = [_root(fr) for fr in out]
    rb = _clamp(_finite(p["recovery_blend"], 0.25), 0.0, 1.0)

    # Simulate each impact that overlaps at least one frame time.
    sims = []
    for imp in impacts:
        t0 = imp["t"]
        active = [i for i, t in enumerate(ts) if 0.0 <= t - t0 < imp["duration"]]
        if not active:
            continue
        ref = active[0]
        orig_z, orig_yaw = roots[ref][2], roots[ref][3]
        samples, h, k_steps = _simulate(imp, orig_z, orig_yaw, p)
        sims.append((imp, samples, h, k_steps, active))

    if not sims:
        return out

    max_off = max(0.0, _finite(p["max_root_offset"], 3.0))
    cap = {"off": max_off, "joint": max(0.0, _finite(p["max_joint_dev"], 1.0)),
           "ground": _finite(p["ground_z"], 0.0),
           "hand_gain": _finite(p["hand_gain"], 0.25), "ankle_gain": _finite(p["ankle_gain"], 0.32)}

    for i, fr in enumerate(out):
        if not isinstance(fr, dict):
            continue
        dv = {k: 0.0 for k in ("px", "py", "pz", "yaw", "tp", "tr", "tw", "hn", "ht", "hy",
                               "asw", "ara", "lsw", "lsp", "kn", "el")}
        any_active = False
        for imp, samples, h, k_steps, active in sims:
            if i not in active:
                continue
            s_time = ts[i] - imp["t"]
            w = _window(s_time, imp["duration"], rb)
            if w <= 0.0:
                continue
            any_active = True
            st = _sample(samples, h, k_steps, s_time)
            dv["px"] += st[_I["px"]] * w
            dv["py"] += st[_I["py"]] * w
            dv["pz"] += st[_I["pz"]] * w
            dv["yaw"] += st[_I["yaw"]] * w
            dv["tp"] += st[_I["tp"]] * w
            dv["tr"] += st[_I["tr"]] * w
            dv["tw"] += st[_I["tw"]] * w
            dv["hn"] += st[_I["hn"]] * w
            dv["ht"] += st[_I["ht"]] * w
            dv["hy"] += st[_I["hy"]] * w
            dv["asw"] += st[_I["asw"]] * w
            dv["ara"] += st[_I["ara"]] * w
            dv["lsw"] += st[_I["lsw"]] * w
            dv["lsp"] += st[_I["lsp"]] * w
            dv["kn"] += st[_I["kn"]] * w
            dv["el"] += st[_I["el"]] * w
        if not any_active:
            continue
        if not all(math.isfinite(x) for x in dv.values()):
            continue
        if all(abs(x) <= _EPS for x in dv.values()):
            continue
        _apply_dev(fr, rig, dv, cap)

    return out


# ============================================================================
# Full 23-weight active ragdoll mode ("mode": "ragdoll" or "ragdoll": True)
# ============================================================================
# Units: pose frames are studs/radians; 1 stud = 0.28 m (STUD_M). Source speeds
# in m/s are divided by STUD_M; gravity 9.81 m/s^2 = 35.0357 studs/s^2.
# Source muscle force cap 260 (m/s^2 equivalent at unit weight mass) becomes
# 260 / STUD_M = 928.57 studs/s^2. Every weight has mass 1.0 (unit mass).

STUD_M = 0.28
RAGDOLL_HEIGHT = 4.9217          # prashna_r15 total_height (studs)
RAGDOLL_HIP = 2.0609             # prashna_r15 hip_height (studs)
RAGDOLL_UP_MPS = 3.4             # upward speed at the blow (m/s)
RAGDOLL_FWD_MPS = 8.4            # along-attacker speed before per-weight scale (m/s)
RAGDOLL_RIGHT_DEG = 22.0         # direction rotated toward attacker's right

WEIGHTS = (
    "hips", "spine", "chest", "neck", "head",
    "left_hip", "right_hip",
    "left_shoulder", "right_shoulder",
    "left_upper_arm", "right_upper_arm",
    "left_forearm", "right_forearm",
    "left_hand", "right_hand",
    "left_thigh", "right_thigh",
    "left_shin", "right_shin",
    "left_foot", "right_foot",
    "left_toe", "right_toe",
)
WI = {name: i for i, name in enumerate(WEIGHTS)}

# Complete 23-weight multiplier table for the 8.4 m/s along-attacker component.
WEIGHT_IMPACT_SCALE = (
    1.55, 1.75, 1.05, 0.6, 0.5,            # hips, spine, chest, neck, head
    1.55, 1.55,                            # left_hip, right_hip
    0.8, 0.8,                              # shoulders (arms)
    0.8, 0.8,                              # upper arms (arms)
    0.4, 0.4,                              # forearms
    0.0, 0.0,                              # hands
    0.95, 0.95,                            # thighs
    0.4, 0.4,                              # shins
    0.0, 0.0, 0.0, 0.0,                    # feet, toes
)

_SHOULDER_Z = RAGDOLL_HIP + 1.36858     # prashna_r15 shoulder height (studs)
_HIP_Z = RAGDOLL_HIP - 0.06623          # leg socket height
_ARM_X = 0.46494                        # shoulder x offset
_LEG_X = 0.35156                        # hip socket x offset
_HAND_Z = _SHOULDER_Z - 1.10
_KNEE_Z = RAGDOLL_HIP - 1.10809
_ANKLE_Z = RAGDOLL_HIP - 1.8738

# Rest positions in the character's local frame: x right, y forward, z up,
# origin at the ground between the feet of a standing character. Limbs hang
# straight down so a zero pose maps to zero eulers.
WEIGHT_REST = (
    (0.0, 0.0, RAGDOLL_HIP),                      # hips
    (0.0, 0.0, RAGDOLL_HIP + 0.33),               # spine
    (0.0, 0.0, _SHOULDER_Z),                      # chest
    (0.0, 0.0, _SHOULDER_Z + 0.17),               # neck
    (0.0, 0.0, _SHOULDER_Z + 0.56),               # head
    (-_LEG_X, 0.0, _HIP_Z),                       # left_hip
    (_LEG_X, 0.0, _HIP_Z),                        # right_hip
    (-_ARM_X, 0.0, _SHOULDER_Z),                  # left_shoulder
    (_ARM_X, 0.0, _SHOULDER_Z),                   # right_shoulder
    (-_ARM_X, 0.0, _SHOULDER_Z - 0.38),           # left_upper_arm
    (_ARM_X, 0.0, _SHOULDER_Z - 0.38),            # right_upper_arm
    (-_ARM_X, 0.0, _SHOULDER_Z - 0.78),           # left_forearm
    (_ARM_X, 0.0, _SHOULDER_Z - 0.78),            # right_forearm
    (-_ARM_X, 0.0, _HAND_Z),                      # left_hand
    (_ARM_X, 0.0, _HAND_Z),                       # right_hand
    (-_LEG_X, 0.0, RAGDOLL_HIP - 0.56),           # left_thigh
    (_LEG_X, 0.0, RAGDOLL_HIP - 0.56),            # right_thigh
    (-_LEG_X, 0.0, _KNEE_Z - 0.38),               # left_shin
    (_LEG_X, 0.0, _KNEE_Z - 0.38),                # right_shin
    (-_LEG_X, 0.0, 0.12),                         # left_foot
    (_LEG_X, 0.0, 0.12),                          # right_foot
    (-_LEG_X, 0.26, 0.05),                        # left_toe
    (_LEG_X, 0.26, 0.05),                         # right_toe
)

WEIGHT_LINKS = (
    ("hips", "spine"), ("spine", "chest"), ("chest", "neck"), ("neck", "head"),
    ("hips", "left_hip"), ("hips", "right_hip"), ("left_hip", "right_hip"),
    ("chest", "left_shoulder"), ("chest", "right_shoulder"),
    ("left_shoulder", "right_shoulder"),
    ("left_shoulder", "left_upper_arm"), ("left_upper_arm", "left_forearm"),
    ("left_forearm", "left_hand"),
    ("right_shoulder", "right_upper_arm"), ("right_upper_arm", "right_forearm"),
    ("right_forearm", "right_hand"),
    ("left_hip", "left_thigh"), ("left_thigh", "left_shin"),
    ("left_shin", "left_foot"), ("left_foot", "left_toe"),
    ("right_hip", "right_thigh"), ("right_thigh", "right_shin"),
    ("right_shin", "right_foot"), ("right_foot", "right_toe"),
)

ARM_WEIGHT_IDS = frozenset(WI[n] for n in WEIGHTS if any(
    tag in n for tag in ("shoulder", "upper_arm", "forearm", "hand")))

# Ragdoll-only params (merged into PARAMS; all optional in params dict).
RAGDOLL_PARAMS = {
    "build_delay": 0.085,               # s after the blow before the body is built
    "ragdoll_duration": 2.5,            # max simulated window after build (s); settled pose held after
    "ragdoll_dt": 1.0 / 960.0,          # integration substep (s), 960 Hz
    "ragdoll_gravity": 9.81 / STUD_M,   # studs/s^2
    "ragdoll_damping": 0.25,            # 1/s velocity drag
    "ragdoll_friction": 6.0,            # 1/s horizontal velocity decay while touching ground
    "ragdoll_freq_stunned": 4.0,        # muscle spring frequency at the blow (rad/s)
    "ragdoll_freq_active": 15.0,        # muscle spring frequency after ramp (rad/s)
    "ragdoll_freq_ramp": 0.3,           # s smooth ramp 4 -> 15
    "ragdoll_arm_freq_scale": 2.0 / 3.0,
    "ragdoll_muscle_release": 1.0,      # s after build when muscles release
    "ragdoll_release_blend": 0.12,      # s smooth fade of muscle strength to 0
    "ragdoll_force_cap": 260.0,         # source units (m/s^2 at unit mass); converted by /STUD_M
    "ragdoll_zeta": 1.0,                # critically damped
    "ragdoll_link_iterations": 4,       # distance-constraint relaxation passes per substep
    "ragdoll_rest_speed": 0.06,         # studs/s max speed to count as at rest
    "ragdoll_rest_time": 0.2,           # s below rest speed before stopping integration
    "ragdoll_max_speed": 200.0,         # studs/s velocity safety clamp
    "ragdoll_fall_path": "assets/anims/r15.json",
    "ragdoll_fall_clip": "fall",
    "ragdoll_best_turn_samples": 36,    # candidate yaw turns for goal alignment
    "ragdoll_best_turn_interval": 0.05, # s between bestTurn re-searches
    "ragdoll_staff_release": True,
}

PARAMS.update(RAGDOLL_PARAMS)


def _mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _mat_vec(m, v):
    return [m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
            m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
            m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2]]


def _transpose(m):
    return [[m[0][0], m[1][0], m[2][0]],
            [m[0][1], m[1][1], m[2][1]],
            [m[0][2], m[1][2], m[2][2]]]


def _rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return [[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]]


def _rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]]


def _rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]


def _euler_mat(ex, ey, ez):
    """Importer-style euler: Rz(ez) * Ry(ey) * Rx(ex)."""
    return _mat_mul(_rot_z(ez), _mat_mul(_rot_y(ey), _rot_x(ex)))


def _wrap(a):
    while a > math.pi:
        a -= 2.0 * math.pi
    while a < -math.pi:
        a += 2.0 * math.pi
    return a


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def _sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def _add(a, b):
    return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _norm(v):
    return math.sqrt(_dot(v, v))


def _unit(v):
    d = math.sqrt(_dot(v, v))
    if d < 1e-12:
        return [0.0, 0.0, 0.0]
    return [v[0] / d, v[1] / d, v[2] / d]


# ---- fall clip loading -----------------------------------------------------

# prashna_r15 rest pivots (x right, y up, z forward-ish, studs) and R15 parents.
_R15_PIVOTS = {
    "LowerTorso": (0.0, 0.0, 0.0),
    "UpperTorso": (0.0, 0.28765, -0.04913),
    "Head": (0.0, 1.65409, -0.0127),
    "LeftUpperArm": (-0.46494, 1.36858, -0.00512),
    "LeftLowerArm": (-0.76831, 0.90657, 0.03917),
    "LeftHand": (-1.13274, 0.32628, -0.12208),
    "RightUpperArm": (0.46494, 1.36858, -0.00512),
    "RightLowerArm": (0.76831, 0.90657, 0.03917),
    "RightHand": (1.13274, 0.32628, -0.12208),
    "LeftUpperLeg": (-0.35156, -0.06623, -0.06452),
    "LeftLowerLeg": (-0.34748, -1.10809, -0.02024),
    "LeftFoot": (-0.33368, -1.8738, 0.12768),
    "RightUpperLeg": (0.35156, -0.06623, -0.06452),
    "RightLowerLeg": (0.34748, -1.10809, -0.02024),
    "RightFoot": (0.33368, -1.8738, 0.12768),
}
_R15_PARENT = {
    "LowerTorso": None, "UpperTorso": "LowerTorso", "Head": "UpperTorso",
    "LeftUpperArm": "UpperTorso", "LeftLowerArm": "LeftUpperArm", "LeftHand": "LeftLowerArm",
    "RightUpperArm": "UpperTorso", "RightLowerArm": "RightUpperArm", "RightHand": "RightLowerArm",
    "LeftUpperLeg": "LowerTorso", "LeftLowerLeg": "LeftUpperLeg", "LeftFoot": "LeftLowerLeg",
    "RightUpperLeg": "LowerTorso", "RightLowerLeg": "RightUpperLeg", "RightFoot": "RightLowerLeg",
}
_R15_BONE_ORDER = ("LowerTorso", "UpperTorso", "Head",
                   "LeftUpperArm", "LeftLowerArm", "LeftHand",
                   "RightUpperArm", "RightLowerArm", "RightHand",
                   "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
                   "RightUpperLeg", "RightLowerLeg", "RightFoot")
_WEIGHT_BONE = {
    "hips": "LowerTorso", "spine": "LowerTorso", "chest": "UpperTorso", "neck": "UpperTorso",
    "head": "Head",
    "left_hip": "LowerTorso", "right_hip": "LowerTorso",
    "left_shoulder": "UpperTorso", "right_shoulder": "UpperTorso",
    "left_upper_arm": "LeftUpperArm", "right_upper_arm": "RightUpperArm",
    "left_forearm": "LeftLowerArm", "right_forearm": "RightLowerArm",
    "left_hand": "LeftHand", "right_hand": "RightHand",
    "left_thigh": "LeftUpperLeg", "right_thigh": "RightUpperLeg",
    "left_shin": "LeftLowerLeg", "right_shin": "RightLowerLeg",
    "left_foot": "LeftFoot", "right_foot": "RightFoot",
    "left_toe": "LeftFoot", "right_toe": "RightFoot",
}


class _FallPlaces(list):
    """List of 23-position goal frames with the clip duration in seconds."""
    duration = 1.0


def _rb_to_ours(v):
    # Roblox clip space (x right, y up, z) -> ours (x right, y forward, z up)
    return [v[0], v[2], v[1]]


def _rb_mat_to_ours(m):
    p = [[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]]
    return _mat_mul(_mat_mul(p, m), p)


def _pivot_ours(name):
    v = _rb_to_ours(list(_R15_PIVOTS[name]))
    v[2] += RAGDOLL_HIP  # rest origin is the ground under the standing character
    return v


def load_fall_clip(path="assets/anims/r15.json", clip="fall"):
    """Load an R15 CFrame clip and convert it to 23-weight goal positions.

    Returns (goal_frames, duration_sec). Each frame is a list of 23 [x, y, z]
    positions in the character's local frame (x right, y forward, z up, studs,
    origin on the ground under the standing character). Positions are FK over
    the prashna_r15 rest offsets with the clip's pos(3)+rot(3x3) tracks (clip
    translations are studs, same unit as the rest pivots).
    """
    if not (os.path.isabs(path) or os.path.exists(path)):
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        cand = os.path.join(root, path)
        if os.path.exists(cand):
            path = cand
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    clips = data.get("clips", data) if isinstance(data, dict) else {}
    c = clips.get(clip) if isinstance(clips, dict) else None
    if not isinstance(c, dict):
        raise ValueError("clip not found: %s" % clip)
    tracks = c.get("tracks") or {}
    n = min(len(tracks.get(b, [])) for b in _R15_BONE_ORDER)
    if n <= 0:
        raise ValueError("empty clip: %s" % clip)
    duration = _finite(c.get("length"), n / 30.0)
    if duration <= _EPS:
        duration = n / 30.0
    # rest offset of each bone relative to parent in our frame (studs)
    offs = {}
    for b in _R15_BONE_ORDER:
        par = _R15_PARENT[b]
        if par is None:
            offs[b] = [0.0, 0.0, 0.0]
        else:
            offs[b] = _sub(_pivot_ours(b), _pivot_ours(par))
    frames = _FallPlaces()
    frames.duration = duration
    for fi in range(n):
        world = {}
        for b in _R15_BONE_ORDER:
            raw = tracks[b][fi]
            par = _R15_PARENT[b]
            m = [[raw[3], raw[4], raw[5]], [raw[6], raw[7], raw[8]], [raw[9], raw[10], raw[11]]]
            r_ours = _rb_mat_to_ours(m)
            if par is None:
                pos = [raw[0], raw[2], RAGDOLL_HIP + raw[1]]
                world[b] = (pos, r_ours)
            else:
                per, pr = world[par]
                pos = _add(per, _mat_vec(pr, offs[b]))
                world[b] = (pos, _mat_mul(pr, r_ours))
        frame = []
        for name in WEIGHTS:
            b = _WEIGHT_BONE[name]
            bpos, brot = world[b]
            local = _sub(WEIGHT_REST[WI[name]], _pivot_ours(b))
            frame.append(_add(bpos, _mat_vec(brot, local)))
        frames.append(frame)
    return frames, duration


def load_fall_places(path="assets/anims/r15.json", clip="fall"):
    """Return the Fall clip as a list of 23-vector goal frames (local studs)."""
    return load_fall_clip(path, clip)[0]


def _fallback_fall_places():
    """Synthetic on-the-back goal used only when the clip file cannot be read."""
    rot = _rot_x(1.35)  # top falls backward (-y)
    pivot = WEIGHT_REST[WI["hips"]]
    pts = []
    for p in WEIGHT_REST:
        v = _mat_vec(rot, _sub(list(p), list(pivot)))
        pts.append([pivot[0] + v[0], pivot[1] + v[1], pivot[2] + v[2]])
    minz = min(p[2] for p in pts)
    dz = 0.35 - minz
    pts = [[p[0], p[1], p[2] + dz] for p in pts]
    frames = _FallPlaces([pts])
    frames.duration = 1.0
    return frames


def best_turn(positions, goal, samples=36):
    """Yaw-rotate `goal` about the vertical axis about its COM, translated to the
    body COM, minimizing sum of squared distances over all weights.

    Returns (angle_rad, aligned_goal_positions).
    """
    n = len(positions)
    if n == 0 or len(goal) != n:
        return 0.0, [list(g) for g in goal]
    bc = [sum(p[k] for p in positions) / n for k in range(3)]
    gc = [sum(g[k] for g in goal) / n for k in range(3)]
    rel = [[g[0] - gc[0], g[1] - gc[1], g[2] - gc[2]] for g in goal]
    pairs = [(positions[i][0] - bc[0], positions[i][1] - bc[1], rel[i][0], rel[i][1])
             for i in range(n)]
    k = max(1, int(samples))
    angs = [2.0 * math.pi * j / k for j in range(k)]
    best_a, best_cost = 0.0, None
    for a in angs:
        ca, sa = math.cos(a), math.sin(a)
        cost = 0.0
        for px, py, gx, gy in pairs:
            dx = ca * gx - sa * gy - px
            dy = sa * gx + ca * gy - py
            cost += dx * dx + dy * dy
        if best_cost is None or cost < best_cost - 1e-12:
            best_cost, best_a = cost, a
    ca, sa = math.cos(best_a), math.sin(best_a)
    out = []
    for g in goal:
        gx, gy, gz = g[0] - gc[0], g[1] - gc[1], g[2] - gc[2]
        out.append([bc[0] + ca * gx - sa * gy, bc[1] + sa * gx + ca * gy, bc[2] + gz])
    return best_a, out


def _sample_goal_place(frames, duration, s):
    nf = len(frames)
    if nf == 0:
        return [[0.0, 0.0, 0.0] for _ in WEIGHTS]
    if nf == 1:
        return [list(p) for p in frames[0]]
    dur = duration if duration > _EPS else nf / 30.0
    phase = (s % dur) / dur if dur > _EPS else 0.0
    u = phase * (nf - 1)
    i0 = int(math.floor(u))
    if i0 >= nf - 1:
        return [list(p) for p in frames[nf - 1]]
    f = u - i0
    a, b = frames[i0], frames[i0 + 1]
    return [[a[i][k] + (b[i][k] - a[i][k]) * f for k in range(3)] for i in range(len(a))]


def _place_goal(goal, target_com, turn):
    n = len(goal)
    gc = [sum(g[k] for g in goal) / n for k in range(3)]
    ca, sa = math.cos(turn), math.sin(turn)
    out = []
    for g in goal:
        gx, gy, gz = g[0] - gc[0], g[1] - gc[1], g[2] - gc[2]
        out.append([target_com[0] + ca * gx - sa * gy,
                    target_com[1] + sa * gx + ca * gy,
                    target_com[2] + gz])
    return out


# ---- muscle timing ----------------------------------------------------------

def muscle_omega(s, arm=False, params=None):
    """Muscle spring frequency (rad/s) at time s after build. 4 at the blow,
    smoothstep to 15 by 0.3 s, 2/3 in the arms; 0 after release."""
    p = PARAMS if params is None else {**PARAMS, **params}
    f0 = max(0.0, _finite(p["ragdoll_freq_stunned"], 4.0))
    f1 = max(0.0, _finite(p["ragdoll_freq_active"], 15.0))
    ramp = max(1e-6, _finite(p["ragdoll_freq_ramp"], 0.3))
    u = _clamp(s / ramp, 0.0, 1.0)
    g = u * u * (3.0 - 2.0 * u)
    w = f0 + (f1 - f0) * g
    if arm:
        w *= max(0.0, _finite(p["ragdoll_arm_freq_scale"], 2.0 / 3.0))
    rel = _finite(p["ragdoll_muscle_release"], 1.0)
    blend = max(1e-6, _finite(p["ragdoll_release_blend"], 0.12))
    if s >= rel + blend:
        return 0.0
    if s > rel:
        v = (s - rel) / blend
        w *= 1.0 - v * v * (3.0 - 2.0 * v)
    return max(0.0, w)


def cancel_internal_forces(positions, forces):
    """Remove net force and net torque about the COM from per-weight muscle forces.

    Unit masses. With p_i positions and f_i forces, returns f'_i such that
    sum f'_i = 0 (only to floating precision if positions are degenerate) and
    sum (p_i - com) x f'_i = 0. Muscles can then only deform the body, never
    translate or spin it.
    """
    n = len(positions)
    if n == 0:
        return []
    inv_n = 1.0 / n
    mfx = sum(f[0] for f in forces) * inv_n
    mfy = sum(f[1] for f in forces) * inv_n
    mfz = sum(f[2] for f in forces) * inv_n
    out = [[f[0] - mfx, f[1] - mfy, f[2] - mfz] for f in forces]
    cx = sum(p[0] for p in positions) * inv_n
    cy = sum(p[1] for p in positions) * inv_n
    cz = sum(p[2] for p in positions) * inv_n
    rel = [[p[0] - cx, p[1] - cy, p[2] - cz] for p in positions]
    tx = ty = tz = 0.0
    ixx = ixy = ixz = iyy = iyz = izz = 0.0
    for r, f in zip(rel, out):
        rx, ry, rz = r
        fx, fy, fz = f
        tx += ry * fz - rz * fy
        ty += rz * fx - rx * fz
        tz += rx * fy - ry * fx
        ixx += ry * ry + rz * rz
        iyy += rx * rx + rz * rz
        izz += rx * rx + ry * ry
        ixy -= rx * ry
        ixz -= rx * rz
        iyz -= ry * rz
    det = (ixx * (iyy * izz - iyz * iyz)
           - ixy * (ixy * izz - iyz * ixz)
           + ixz * (ixy * iyz - iyy * ixz))
    if abs(det) < 1e-12:
        return out
    # omega = I^-1 * T (symmetric 3x3)
    wx = ((iyy * izz - iyz * iyz) * tx + (ixz * iyz - ixy * izz) * ty
          + (ixy * iyz - ixz * iyy) * tz) / det
    wy = ((ixz * iyz - ixy * izz) * tx + (ixx * izz - ixz * ixz) * ty
          + (ixy * ixz - ixx * iyz) * tz) / det
    wz = ((ixy * iyz - ixz * iyy) * tx + (ixy * ixz - ixx * iyz) * ty
          + (ixx * iyy - ixy * ixy) * tz) / det
    res = []
    for r, f in zip(rel, out):
        # subtract omega x r
        cx_ = wy * r[2] - wz * r[1]
        cy_ = wz * r[0] - wx * r[2]
        cz_ = wx * r[1] - wy * r[0]
        res.append([f[0] - cx_, f[1] - cy_, f[2] - cz_])
    return res


def _ragdoll_params(params=None):
    p = dict(PARAMS)
    if params:
        p.update(params)
    return p


def muscle_forces(positions, velocities, goal, s, params=None):
    """Net internal muscle pulls at time s after removing net force and torque.

    Per weight: critically damped spring F = w^2 (goal - p) - 2 zeta w v, with
    w = muscle_omega(s, arm, params) and F capped at ragdoll_force_cap / STUD_M
    (unit mass). Then cancel_internal_forces removes the mean force and the
    torque-producing component, so muscles only bend the body.
    """
    p = _ragdoll_params(params)
    n = len(positions)
    forces = [[0.0, 0.0, 0.0] for _ in range(n)]
    if n == 0 or len(goal) != n or len(velocities) != n:
        return forces
    w_base = muscle_omega(s, False, p)
    w_arm = muscle_omega(s, True, p)
    if w_base <= 0.0 and w_arm <= 0.0:
        return forces
    zeta = _finite(p["ragdoll_zeta"], 1.0)
    cap = max(0.0, _finite(p["ragdoll_force_cap"], 260.0)) / STUD_M
    for i in range(n):
        w = w_arm if i in ARM_WEIGHT_IDS else w_base
        if w <= 0.0:
            continue
        ax = w * w * (goal[i][0] - positions[i][0]) - 2.0 * zeta * w * velocities[i][0]
        ay = w * w * (goal[i][1] - positions[i][1]) - 2.0 * zeta * w * velocities[i][1]
        az = w * w * (goal[i][2] - positions[i][2]) - 2.0 * zeta * w * velocities[i][2]
        mag = math.sqrt(ax * ax + ay * ay + az * az)
        if cap > 0.0 and mag > cap:
            k = cap / mag
            ax, ay, az = ax * k, ay * k, az * k
        forces[i] = [ax, ay, az]
    return cancel_internal_forces(positions, forces)


# ---- build 23 weights from a pose -------------------------------------------

def _limb_mat(ex, ey, ez):
    """Limb joint euler matrix (Blender XZY: Ry(raise) * Rz(twist) * Rx(swing))."""
    return _mat_mul(_rot_y(ey), _mat_mul(_rot_z(ez), _rot_x(ex)))


def _euler_from_matrix_xyz(R):
    """Extract importer ABC eulers [x, y, z] from R = Rz(z) * Ry(y) * Rx(x)."""
    sy = _clamp(-R[2][0], -1.0, 1.0)
    ey = math.asin(sy)
    if abs(abs(sy) - 1.0) < 1e-7:
        if sy > 0.0:
            ex = math.atan2(R[0][1], R[0][2])
        else:
            ex = math.atan2(-R[0][1], -R[0][2])
        ez = 0.0
    else:
        ex = math.atan2(R[2][1], R[2][2])
        ez = math.atan2(R[1][0], R[0][0])
    return [ex, ey, ez]


def _semantic_rest_weights(joints, r15j):
    """23 local positions from the semantic 6-joint hierarchy (torso-relative limbs)."""
    t_e = _vec3(joints.get("Torso"))
    h_e = _vec3(joints.get("Head"))
    R_t = _euler_mat(t_e[0], t_e[1], t_e[2])
    hip = WEIGHT_REST[WI["hips"]]
    local = [list(p) for p in WEIGHT_REST]

    def torso_pt(p):
        return _add(hip, _mat_vec(R_t, _sub(p, hip)))

    for i in range(len(WEIGHTS)):
        if i != WI["head"]:
            local[i] = torso_pt(WEIGHT_REST[i])
    # head: neck-relative rotation on top of the torso
    R_head = _mat_mul(R_t, _euler_mat(h_e[0], h_e[1], h_e[2]))
    neck = torso_pt(WEIGHT_REST[WI["neck"]])
    local[WI["head"]] = _add(neck, _mat_vec(R_head, _sub(WEIGHT_REST[WI["head"]], WEIGHT_REST[WI["neck"]])))

    for side, cap in (("left", "Left"), ("right", "Right")):
        arm_e = _vec3(joints.get(cap + " Arm"))
        leg_e = _vec3(joints.get(cap + " Leg"))
        elbow = _vec3(r15j.get(cap + "LowerArm"))[0]
        wrist = _vec3(r15j.get(cap + "Hand"))[0]
        knee = _vec3(r15j.get(cap + "LowerLeg"))[0]
        ankle = _vec3(r15j.get(cap + "Foot"))[0]
        # arm chain: R_t * R_limb, then hinge about local x
        sh_r = WEIGHT_REST[WI[side + "_shoulder"]]
        ua_r = WEIGHT_REST[WI[side + "_upper_arm"]]
        fa_r = WEIGHT_REST[WI[side + "_forearm"]]
        hd_r = WEIGHT_REST[WI[side + "_hand"]]
        sh = torso_pt(sh_r)
        R_arm = _mat_mul(R_t, _limb_mat(arm_e[0], arm_e[1], arm_e[2]))
        ua = _add(sh, _mat_vec(R_arm, _sub(ua_r, sh_r)))
        R_fore = _mat_mul(R_arm, _rot_x(elbow))
        fa = _add(ua, _mat_vec(R_fore, _sub(fa_r, ua_r)))
        R_hand = _mat_mul(R_fore, _rot_x(wrist))
        hd = _add(fa, _mat_vec(R_hand, _sub(hd_r, fa_r)))
        local[WI[side + "_upper_arm"]] = ua
        local[WI[side + "_forearm"]] = fa
        local[WI[side + "_hand"]] = hd
        # leg chain
        hp_r = WEIGHT_REST[WI[side + "_hip"]]
        th_r = WEIGHT_REST[WI[side + "_thigh"]]
        sn_r = WEIGHT_REST[WI[side + "_shin"]]
        ft_r = WEIGHT_REST[WI[side + "_foot"]]
        toe_r = WEIGHT_REST[WI[side + "_toe"]]
        hp = torso_pt(hp_r)
        R_leg = _mat_mul(R_t, _limb_mat(leg_e[0], leg_e[1], leg_e[2]))
        th = _add(hp, _mat_vec(R_leg, _sub(th_r, hp_r)))
        R_shin = _mat_mul(R_leg, _rot_x(knee))
        sn = _add(th, _mat_vec(R_shin, _sub(sn_r, th_r)))
        R_foot = _mat_mul(R_shin, _rot_x(ankle))
        ft = _add(sn, _mat_vec(R_foot, _sub(ft_r, sn_r)))
        toe = _add(ft, _mat_vec(R_foot, _sub(toe_r, ft_r)))
        local[WI[side + "_thigh"]] = th
        local[WI[side + "_shin"]] = sn
        local[WI[side + "_foot"]] = ft
        local[WI[side + "_toe"]] = toe
    return local


def _r15_fallback_euler(b, torso_e, head_e, joints, r15j):
    """R15 bone euler from the semantic joints when r15_joints lacks a bone."""
    if b == "LowerTorso":
        return [0.4 * torso_e[0], 0.4 * torso_e[1], 0.4 * torso_e[2]]
    if b == "UpperTorso":
        # remainder so LowerTorso * UpperTorso equals the total torso rotation
        R_lower = _euler_mat(0.4 * torso_e[0], 0.4 * torso_e[1], 0.4 * torso_e[2])
        R_t = _euler_mat(torso_e[0], torso_e[1], torso_e[2])
        return _euler_from_matrix_xyz(_mat_mul(_transpose(R_lower), R_t))
    if b == "Head":
        return list(head_e)
    for side, cap in (("left", "Left"), ("right", "Right")):
        if b == cap + "UpperArm":
            return _vec3(joints.get(cap + " Arm"))
        if b == cap + "LowerArm":
            return [_vec3(r15j.get(cap + "LowerArm"))[0], 0.0, 0.0]
        if b == cap + "Hand":
            return [_vec3(r15j.get(cap + "Hand"))[0], 0.0, 0.0]
        if b == cap + "UpperLeg":
            return _vec3(joints.get(cap + " Leg"))
        if b == cap + "LowerLeg":
            return [_vec3(r15j.get(cap + "LowerLeg"))[0], 0.0, 0.0]
        if b == cap + "Foot":
            return [_vec3(r15j.get(cap + "Foot"))[0], 0.0, 0.0]
    return [0.0, 0.0, 0.0]


def build_weights(pose, rig="R6", ground_z=0.0):
    """FK the 23 rest weights with the pose frame's root + joints.

    R15 frames carrying `r15_joints` go through the full R15 bone hierarchy and
    prashna_r15 rest pivots; R6 (or R15 without r15_joints) uses the semantic
    6-joint torso-relative hierarchy with hinge angles from r15_joints when present.
    """
    root = _root(pose)
    joints = pose.get("joints") if isinstance(pose, dict) else None
    if not isinstance(joints, dict):
        joints = {}
    r15j = pose.get("r15_joints") if isinstance(pose, dict) else None
    if not isinstance(r15j, dict):
        r15j = {}
    if rig == "R15" and r15j:
        torso_e = _vec3(joints.get("Torso"))
        head_e = _vec3(joints.get("Head"))
        world_R = {}
        world_P = {}
        for b in _R15_BONE_ORDER:
            e = _vec3(r15j[b]) if b in r15j else _r15_fallback_euler(b, torso_e, head_e, joints, r15j)
            Rl = _euler_mat(e[0], e[1], e[2])
            piv = _pivot_ours(b)
            par = _R15_PARENT[b]
            if par is None:
                world_R[b] = Rl
                world_P[b] = list(piv)
            else:
                pR, pP = world_R[par], world_P[par]
                world_R[b] = _mat_mul(pR, Rl)
                world_P[b] = _add(pP, _mat_vec(pR, _sub(piv, _pivot_ours(par))))
        local = []
        for i, nm in enumerate(WEIGHTS):
            b = _WEIGHT_BONE[nm]
            off = _sub(WEIGHT_REST[i], _pivot_ours(b))
            local.append(_add(world_P[b], _mat_vec(world_R[b], off)))
    else:
        local = _semantic_rest_weights(joints, r15j)

    yaw = root[3]
    cy, sy = math.cos(yaw), math.sin(yaw)
    base_z = ground_z + root[2]
    out = []
    for p in local:
        out.append([root[0] + cy * p[0] - sy * p[1],
                    root[1] + sy * p[0] + cy * p[1],
                    base_z + p[2]])
    return out


# ---- 23 weights -> pose frame ------------------------------------------------

def _yaw_from_positions(pos):
    """Root yaw from the body's right axis projected to xy (fallback: forward)."""
    r = _sub(pos[WI["right_shoulder"]], pos[WI["left_shoulder"]])
    rh = _sub(pos[WI["right_hip"]], pos[WI["left_hip"]])
    if math.hypot(rh[0], rh[1]) > math.hypot(r[0], r[1]):
        r = rh
    rn = _norm(r)
    if rn > 1e-9 and math.hypot(r[0], r[1]) > 0.1 * rn:
        return _wrap(math.atan2(r[1], r[0]))
    # body on its side: right axis is vertical, forward = up x right
    u = _sub(pos[WI["chest"]], pos[WI["hips"]])
    f = _cross(u, r)
    if math.hypot(f[0], f[1]) > 1e-9:
        return _wrap(math.atan2(f[1], f[0]) - math.pi / 2.0)
    return 0.0


def _root_from_positions(pos, ground_z):
    hips = pos[WI["hips"]]
    yaw = _yaw_from_positions(pos)
    z = max(0.0, hips[2] - ground_z)
    return [hips[0], hips[1], z, yaw], yaw


def _down_angles(vec, side=None):
    """Swing (forward+) and raise (outward+) of a downward-hanging limb vector."""
    d = _norm(vec)
    if d < 1e-9:
        return 0.0, 0.0
    x, y, z = vec[0] / d, vec[1] / d, vec[2] / d
    swing = math.asin(_clamp(y, -1.0, 1.0))
    out_x = -x if side == "left" else x
    raise_ = math.atan2(out_x, -z)
    return swing, raise_


def _limb_from_vectors(v1, v2, v3, side):
    """Upper-limb euler (side-signed raise) + hinge angles from chain vectors.

    v1 = parent pivot -> joint, v2 = joint -> mid, v3 = mid -> end, all in the
    parent bone frame. Hinge angles are swing differences in the parent frame,
    which ignores raise-induced coupling (lightweight vector approximation).
    """
    sw1, ra1 = _down_angles(v1, side)
    sw2, _ = _down_angles(v2, side)
    sw3, _ = _down_angles(v3, side)
    e = [_clamp(sw1, -3.1, 3.1), _clamp(ra1 if side == "left" else -ra1, -3.1, 3.1), 0.0]
    return e, _wrap(sw2 - sw1), _wrap(sw3 - sw2)


def map_weights(pos, rig="R6", ground_z=0.0):
    """Map 23 weight world positions back to (root, joints, r15_joints|None)."""
    root, yaw = _root_from_positions(pos, ground_z)
    cy, sy = math.cos(yaw), math.sin(yaw)

    def to_body(v):
        # world -> character body frame (x right, y forward, z up)
        return [_dot(v, [cy, sy, 0.0]), _dot(v, [-sy, cy, 0.0]), v[2]]

    # torso frame columns [right, forward, up] in body coordinates
    u = _unit(to_body(_sub(pos[WI["chest"]], pos[WI["hips"]])))
    s = to_body(_sub(pos[WI["right_shoulder"]], pos[WI["left_shoulder"]]))
    r = _sub(s, [u[0] * _dot(s, u), u[1] * _dot(s, u), u[2] * _dot(s, u)])
    if _norm(r) < 1e-9:
        s = to_body(_sub(pos[WI["right_hip"]], pos[WI["left_hip"]]))
        r = _sub(s, [u[0] * _dot(s, u), u[1] * _dot(s, u), u[2] * _dot(s, u)])
    r = _unit(r)
    f = _cross(u, r)
    R_t = [[r[0], f[0], u[0]],
           [r[1], f[1], u[1]],
           [r[2], f[2], u[2]]]
    t_e = _euler_from_matrix_xyz(R_t)
    torso = [_clamp(t_e[0], -3.1, 3.1), _clamp(t_e[1], -3.1, 3.1), _clamp(t_e[2], -3.1, 3.1)]
    R_t = _euler_mat(torso[0], torso[1], torso[2])
    R_t_inv = _transpose(R_t)

    # head relative to torso via the head's up vector (neck -> head)
    uh = _mat_vec(R_t_inv, _unit(to_body(_sub(pos[WI["head"]], pos[WI["neck"]]))))
    hx = math.atan2(-uh[1], math.hypot(uh[0], uh[2]))
    hy = math.atan2(uh[0], uh[2])
    head = [_clamp(hx, -2.6, 2.6), _clamp(hy, -2.6, 2.6), 0.0]

    joints = {"Torso": list(torso), "Head": list(head)}
    r15 = {}

    # arms: semantic and R15 upper-arm joints are both relative to the torso
    arms = {}
    for side, cap in (("left", "Left"), ("right", "Right")):
        sh = pos[WI[side + "_shoulder"]]
        ua = pos[WI[side + "_upper_arm"]]
        fa = pos[WI[side + "_forearm"]]
        hd = pos[WI[side + "_hand"]]
        u_v = _mat_vec(R_t_inv, to_body(_sub(ua, sh)))
        f_v = _mat_vec(R_t_inv, to_body(_sub(fa, ua)))
        h_v = _mat_vec(R_t_inv, to_body(_sub(hd, fa)))
        arm_e, elbow, wrist = _limb_from_vectors(u_v, f_v, h_v, side)
        elbow = _clamp(elbow, -1.8, 2.8)
        wrist = _clamp(wrist, -1.2, 1.2)
        joints[cap + " Arm"] = list(arm_e)
        arms[side] = (arm_e, elbow, wrist)

    # R15 splits the torso 40/60; legs hang off LowerTorso, so their local
    # parent frame is the lower share. The semantic leg joints stay torso-relative.
    torso_lower = [0.4 * torso[0], 0.4 * torso[1], 0.4 * torso[2]]
    R_lower = _euler_mat(torso_lower[0], torso_lower[1], torso_lower[2])
    R_lower_inv = _transpose(R_lower)

    legs = {}
    for side, cap in (("left", "Left"), ("right", "Right")):
        hp = pos[WI[side + "_hip"]]
        th = pos[WI[side + "_thigh"]]
        sn = pos[WI[side + "_shin"]]
        ft = pos[WI[side + "_foot"]]
        tv_w = _sub(th, hp)
        sv_w = _sub(sn, th)
        fv_w = _sub(ft, sn)
        t_v = _mat_vec(R_t_inv, to_body(tv_w))
        s_v = _mat_vec(R_t_inv, to_body(sv_w))
        f_v = _mat_vec(R_t_inv, to_body(fv_w))
        leg_e, knee, ankle = _limb_from_vectors(t_v, s_v, f_v, side)
        knee = _clamp(knee, -2.6, 0.6)
        ankle = _clamp(ankle, -1.4, 1.4)
        joints[cap + " Leg"] = list(leg_e)
        if rig == "R15":
            t_vl = _mat_vec(R_lower_inv, to_body(tv_w))
            s_vl = _mat_vec(R_lower_inv, to_body(sv_w))
            f_vl = _mat_vec(R_lower_inv, to_body(fv_w))
            r15_leg_e, _, _ = _limb_from_vectors(t_vl, s_vl, f_vl, side)
        else:
            r15_leg_e = leg_e
        legs[side] = (r15_leg_e, knee, ankle)

    if rig != "R15":
        cand = {"root": list(root), "joints": joints}
        lows = min(q[2] for q in build_weights(cand, rig, ground_z - RAGDOLL_HIP))
        if lows < ground_z:
            root[2] += ground_z - lows
        return root, joints, None

    r15["LowerTorso"] = list(torso_lower)
    R_upper = _mat_mul(_transpose(R_lower), R_t)
    r15["UpperTorso"] = _euler_from_matrix_xyz(R_upper)
    r15["Head"] = list(head)
    for side, cap in (("left", "Left"), ("right", "Right")):
        arm_e, elbow, wrist = arms[side]
        leg_e, knee, ankle = legs[side]
        r15[cap + "UpperArm"] = list(arm_e)
        r15[cap + "LowerArm"] = [elbow, 0.0, 0.0]
        r15[cap + "Hand"] = [wrist, 0.0, 0.0]
        r15[cap + "UpperLeg"] = list(leg_e)
        r15[cap + "LowerLeg"] = [knee, 0.0, 0.0]
        r15[cap + "Foot"] = [ankle, 0.0, 0.0]

    # Pose mapping is an approximation (euler limits, dropped twist); if its FK
    # dips a weight under the floor, lift root z by the small deficit.
    cand = {"root": list(root), "joints": joints}
    if rig == "R15":
        cand["r15_joints"] = r15
    lows = min(q[2] for q in build_weights(cand, rig, ground_z - RAGDOLL_HIP))
    if lows < ground_z:
        root[2] += ground_z - lows
    return root, joints, (r15 if rig == "R15" else None)


# ---- dynamics ---------------------------------------------------------------

def _ragdoll_impact(it, p):
    if not isinstance(it, dict):
        return None
    t = _finite(it.get("t"), float("nan"))
    if not math.isfinite(t):
        return None
    gate = it.get("gate", True)
    if gate is False:
        return None
    strength = _finite(it.get("strength", 1.0), 1.0)
    if strength == 0.0:
        return None
    mass = _finite(it.get("mass", p["mass"]), p["mass"])
    if mass <= _EPS:
        mass = p["mass"]
    dur = _finite(it.get("duration", p["ragdoll_duration"]), p["ragdoll_duration"])
    if dur <= _EPS:
        return None
    delay = _finite(it.get("build_delay", p["build_delay"]), p["build_delay"])
    delay = max(0.0, delay)
    yaw = _finite(it.get("attacker_yaw", 0.0), 0.0)
    staff = it.get("staff", it.get("holds_staff", True))
    return {"t": t, "attacker_yaw": yaw, "strength": strength, "mass": mass,
            "duration": dur, "build_delay": delay, "staff": bool(staff) and bool(p["ragdoll_staff_release"])}


def _pose_at(frames, ts, target, rig):
    """Linear interpolation of root/joints/r15_joints at absolute time target."""
    n = len(frames)
    if target <= ts[0]:
        return copy.deepcopy(frames[0])
    if target >= ts[-1]:
        return copy.deepcopy(frames[-1])
    lo, hi = 0, n - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if ts[mid] <= target:
            lo = mid
        else:
            hi = mid
    f = (target - ts[lo]) / max(1e-12, ts[hi] - ts[lo])
    a, b = frames[lo], frames[hi]
    ra, rb = _root(a), _root(b)
    out = {"root": [ra[k] + (rb[k] - ra[k]) * f for k in range(4)]}
    for key in ("joints", "r15_joints"):
        da = a.get(key) if isinstance(a.get(key), dict) else {}
        db = b.get(key) if isinstance(b.get(key), dict) else {}
        names = set(da) | (set(db) if key == "joints" or rig == "R15" else set())
        if names:
            d = {}
            for nm in names:
                va, vb = _vec3(da.get(nm)), _vec3(db.get(nm))
                d[nm] = [va[k] + (vb[k] - va[k]) * f for k in range(3)]
            out[key] = d
    return out


def initial_velocities(attacker_yaw=0.0, strength=1.0, mass=1.0):
    """Per-weight blow velocities in studs/s (23 entries in WEIGHTS order).

    Every weight gets 3.4 m/s up; the 8.4 m/s along-attacker component is
    rotated 22 deg toward the attacker's right and scaled by
    WEIGHT_IMPACT_SCALE. attacker_yaw follows our yaw convention (0 faces +y,
    forward = (-sin yaw, cos yaw), right = (cos yaw, sin yaw)).
    """
    ay = _finite(attacker_yaw, 0.0)
    sc = _finite(strength, 1.0)
    m = _finite(mass, 1.0)
    if m <= _EPS:
        m = 1.0
    scale = sc / m
    fx, fy = -math.sin(ay), math.cos(ay)
    rx, ry = math.cos(ay), math.sin(ay)
    ang = math.radians(RAGDOLL_RIGHT_DEG)
    ca, sa = math.cos(ang), math.sin(ang)
    hx = ca * fx + sa * rx
    hy = ca * fy + sa * ry
    up = RAGDOLL_UP_MPS / STUD_M * scale
    out = []
    for mult in WEIGHT_IMPACT_SCALE:
        v = RAGDOLL_FWD_MPS * mult / STUD_M * scale
        out.append([hx * v, hy * v, up])
    return out


def _initial_velocities(imp):
    return initial_velocities(imp["attacker_yaw"], imp["strength"], imp["mass"])


def _apply_one_ragdoll(out, rig, p, imp):
    ts = [_time(fr, i / max(1.0, _finite(p["fps"], 30.0))) for i, fr in enumerate(out)]
    t_hit = imp["t"]
    t_start = t_hit + imp["build_delay"]
    active = [i for i, t in enumerate(ts) if t >= t_start - 1e-9]
    if not active:
        return out

    # staff release from the blow onward
    if imp["staff"]:
        for i, fr in enumerate(out):
            if isinstance(fr, dict) and ts[i] >= t_hit - 1e-9:
                fr["staff_released"] = True

    ground = _finite(p["ground_z"], 0.0)
    pose = _pose_at(out, ts, min(t_start, ts[-1]), rig)
    pos = build_weights(pose, rig, ground)
    vel = _initial_velocities(imp)
    n = len(pos)

    # link rest lengths from the built pose (preserves authored bends)
    links = [(WI[a], WI[b], math.sqrt(sum(
        (pos[WI[b]][k] - pos[WI[a]][k]) ** 2 for k in range(3))))
        for a, b in WEIGHT_LINKS]

    # fall goal clip
    fall_places = p.get("fall_places")
    if fall_places is not None and len(fall_places) > 0:
        goal_dur = getattr(fall_places, "duration", len(fall_places) / 30.0)
        fall_places = list(fall_places)
        goal_dur = _finite(p.get("fall_duration", goal_dur), goal_dur)
    else:
        try:
            fall_places, goal_dur = load_fall_clip(
                _finite_str(p.get("ragdoll_fall_path"), "assets/anims/r15.json"),
                _finite_str(p.get("ragdoll_fall_clip"), "fall"))
        except Exception:
            fall_places = _fallback_fall_places()
            goal_dur = fall_places.duration
        if len(fall_places) == 0:
            fall_places = _fallback_fall_places()
            goal_dur = fall_places.duration
    if goal_dur <= _EPS:
        goal_dur = max(1, len(fall_places)) / 30.0

    dt = max(1e-4, _finite(p["ragdoll_dt"], 1.0 / 960.0))
    grav = max(0.0, _finite(p["ragdoll_gravity"], 9.81 / STUD_M))
    damp = max(0.0, _finite(p["ragdoll_damping"], 0.25))
    fric = max(0.0, _finite(p["ragdoll_friction"], 6.0))
    zeta = _finite(p["ragdoll_zeta"], 1.0)
    cap = max(0.0, _finite(p["ragdoll_force_cap"], 260.0)) / STUD_M
    iters = max(1, int(_finite(p["ragdoll_link_iterations"], 4)))
    rest_speed = max(0.0, _finite(p["ragdoll_rest_speed"], 0.06))
    rest_time = max(0.0, _finite(p["ragdoll_rest_time"], 0.2))
    max_speed = max(1.0, _finite(p["ragdoll_max_speed"], 200.0))
    turn_samples = max(4, int(_finite(p["ragdoll_best_turn_samples"], 36)))
    turn_iv = max(dt, _finite(p["ragdoll_best_turn_interval"], 0.05))
    release = _finite(p["ragdoll_muscle_release"], 1.0)
    blend = max(1e-6, _finite(p["ragdoll_release_blend"], 0.12))

    def sample_goal_raw(s):
        return _sample_goal_place(fall_places, goal_dur, s)

    def com_of(ps):
        return [sum(q[k] for q in ps) / n for k in range(3)]

    turn = 0.0
    goal = _place_goal(sample_goal_raw(0.0), com_of(pos), turn)
    next_turn_s = 0.0

    target_indices = active
    max_target_s = max(ts[i] - t_start for i in target_indices)
    sim_limit = max(0.0, imp["duration"])
    sim_end = min(max_target_s, sim_limit)
    n_steps = max(0, int(math.ceil(sim_end / dt - 1e-9)))
    snapshots = {}
    ti = 0
    rest_acc = 0.0
    settled = False

    def do_step(s_prev, s_cur):
        nonlocal goal, turn, next_turn_s
        forces = muscle_forces(pos, vel, goal, s_prev, p)
        # semi-implicit Euler
        for i in range(n):
            v = vel[i]
            f = forces[i]
            v[0] += (f[0] - damp * v[0]) * dt
            v[1] += (f[1] - damp * v[1]) * dt
            v[2] += (f[2] - grav - damp * v[2]) * dt
            sp = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
            if sp > max_speed:
                k = max_speed / sp
                v[0] *= k
                v[1] *= k
                v[2] *= k
            p_ = pos[i]
            p_[0] += v[0] * dt
            p_[1] += v[1] * dt
            p_[2] += v[2] * dt
        # distance constraints + floor
        for _ in range(iters):
            for ia, ib, L in links:
                pa, pb = pos[ia], pos[ib]
                dx, dy, dz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
                d = math.sqrt(dx * dx + dy * dy + dz * dz)
                if d < 1e-9:
                    continue
                diff = (d - L) / d * 0.5
                pa[0] += dx * diff
                pa[1] += dy * diff
                pa[2] += dz * diff
                pb[0] -= dx * diff
                pb[1] -= dy * diff
                pb[2] -= dz * diff
            for i in range(n):
                if pos[i][2] < ground:
                    pos[i][2] = ground
        # floor response: no bounce, friction, kill downward speed
        for i in range(n):
            if pos[i][2] <= ground + 1e-9:
                pos[i][2] = ground
                v = vel[i]
                if v[2] < 0.0:
                    v[2] = 0.0
                fr = 1.0 - min(1.0, fric * dt)
                v[0] *= fr
                v[1] *= fr
                if abs(v[0]) < 1e-4:
                    v[0] = 0.0
                if abs(v[1]) < 1e-4:
                    v[1] = 0.0
        # snap wire constants: contract separating relative velocity on links
        for ia, ib, _L in links:
            va, vb = vel[ia], vel[ib]
            dx, dy, dz = pos[ib][0] - pos[ia][0], pos[ib][1] - pos[ia][1], pos[ib][2] - pos[ia][2]
            d = math.sqrt(dx * dx + dy * dy + dz * dz)
            if d < 1e-9:
                continue
            nx, ny, nz = dx / d, dy / d, dz / d
            rv = (vb[0] - va[0]) * nx + (vb[1] - va[1]) * ny + (vb[2] - va[2]) * nz
            if rv > 0.0:
                k = 0.5 * rv
                va[0] += k * nx
                va[1] += k * ny
                va[2] += k * nz
                vb[0] -= k * nx
                vb[1] -= k * ny
                vb[2] -= k * nz

    # targets exactly at s=0 use initial built pose
    while ti < len(target_indices) and ts[target_indices[ti]] - t_start <= 1e-12:
        snapshots[target_indices[ti]] = [q[:] for q in pos]
        ti += 1

    for k in range(1, n_steps + 1):
        s_prev = (k - 1) * dt
        s_cur = k * dt
        # muscle spring timing + goal alignment
        if s_prev >= next_turn_s - 1e-12:
            raw = sample_goal_raw(s_prev)
            turn, _ = best_turn(pos, raw, turn_samples)
            next_turn_s = s_prev + turn_iv
        goal = _place_goal(sample_goal_raw(s_prev), com_of(pos), turn)

        prev_pos = [q[:] for q in pos]
        do_step(s_prev, s_cur)
        if not all(math.isfinite(x) for q in pos for x in q):
            pos = prev_pos
            vel = [[0.0, 0.0, 0.0] for _ in range(n)]
            settled = True
            break
        while ti < len(target_indices):
            s_t = ts[target_indices[ti]] - t_start
            if s_t > s_cur + 1e-12:
                break
            f = _clamp((s_t - s_prev) / dt, 0.0, 1.0)
            snapshots[target_indices[ti]] = [
                [prev_pos[i][j] + (pos[i][j] - prev_pos[i][j]) * f for j in range(3)]
                for i in range(n)]
            ti += 1
        # rest detection only after muscles have released
        if s_cur > release + blend:
            vmax = max(math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) for v in vel)
            if vmax <= rest_speed:
                rest_acc += dt
                if rest_acc >= rest_time:
                    settled = True
                    break
            else:
                rest_acc = 0.0

    final_snap = [q[:] for q in pos]
    # fill targets not reached during stepping (after settle or after window end)
    for idx in target_indices:
        if idx not in snapshots:
            snapshots[idx] = [q[:] for q in final_snap]

    for idx in target_indices:
        fr = out[idx]
        if not isinstance(fr, dict):
            continue
        root, joints, r15 = map_weights(snapshots[idx], rig, ground)
        if not (all(math.isfinite(x) for x in root)
                and all(math.isfinite(x) for v in joints.values() for x in v)):
            continue
        fr["root"] = root
        fr["joints"] = joints
        if rig == "R15" and r15 is not None:
            fr["r15_joints"] = r15
    return out


def _finite_str(v, default):
    return v if isinstance(v, str) and v else default


def apply_ragdoll(frames, rig="R6", params=None, impacts=None):
    """Run the full 23-weight ragdoll on deep-copied frames; returns new frames."""
    out = copy.deepcopy(list(frames or []))
    if not out or rig not in RIGS:
        return out
    p = dict(PARAMS)
    if params:
        p.update(params)
    raw = impacts
    if raw is None:
        raw = p.get("impacts") or []
    for it in raw if isinstance(raw, (list, tuple)) else []:
        if not isinstance(it, dict):
            continue
        if not (it.get("mode") == "ragdoll" or it.get("ragdoll") is True):
            continue
        if it.get("gate", True) is False:
            return copy.deepcopy(list(frames or []))
        imp = _ragdoll_impact(it, p)
        if imp is not None:
            out = _apply_one_ragdoll(out, rig, p, imp)
    return out

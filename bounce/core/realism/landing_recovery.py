"""Landing recovery solver (R6 + R15): knees absorb the landing, then settle back to the pre-landing pose.

Pure stdlib, deterministic, additive. Detects landings from the root.z track (airborne, descending into the
ground band) or from an explicit params["contacts"] list of times in seconds. Each landing applies:
  fade-in absorb over absorb_frames (smoothstep 0 -> 1) then a critically damped decay with zero initial
  slope, normalised to hit exactly 0 at absorb_frames + recovery_frames (so the pose returns to the input pose).
Envelope offsets are additive on top of whatever pose the frames already carry. Horizontal root x/y lag from
speed_loss persists after recovery (the actor stays behind the game path, as in the source spec).

Source spec (SOURCE_PROMPTS_THREEJS.md, "Landing Recovery", metres -> studs 1 stud = 0.28 m):
  hips sink 85 -> 60 cm (0.25 m) in 0.15 s; foot stands .33 s / .2-.45 s / re-plant .525 s; speed is lost on
  impact and regained; feet hold their spots while planted, correction fades in 0.15 s on lift.
Defaults: absorb_frames = 0.15 s * 30 fps = 4.5; recovery_frames = (0.525 - 0.15) * 30 = 11.25.
hip_drop = 0.25/0.85 * 2.0609 (prashna_r15 hip) = 0.606 studs: the direct metre conversion (0.893 studs)
would put the hip below 60 cm absolute because prashna's rest hip (2.0609 studs = 58 cm) is shorter than the
source character's 85 cm. knee_bend_deg defaults to 85 (deep fold); R15 knee amplitude is clamped to the
renderer's procedural limit of 1.60 rad. Foot planting/IK is NOT faked here (no foot joint positions in the
contract); pair with foot_locking (feature 02). Word-7-off (hang time disabled) needs no special path: the
detector keys off the actual descending root.z or the caller's contacts after either jump.
"""
import copy
import math

NAME = "landing-recovery"
TITLE = "Knee-absorbed landing recovery"
RIGS = ("R6", "R15")

PARAMS = {
    "knee_bend_deg": 85.0,     # R15 knee flexion (LowerLeg); R6 derives leg swing/splay from it
    "hip_drop": 0.606,         # root.z sink in studs at peak absorb (ratio of prashna_r15 hip height)
    "torso_pitch_deg": 24.0,   # forward torso pitch at peak (also drives head nod = 0.55 * pitch)
    "arm_trail_deg": 25.0,     # arms swing back (negative swing) at peak
    "absorb_frames": 4.5,      # frames from contact to peak compression (0.15 s at 30 fps)
    "recovery_frames": 11.25,  # frames from peak back to the original pose (0.375 s at 30 fps)
    "settle_damping": 5.0,     # critically damped decay rate over the recovery window (higher = snappier)
    "ground_z": 0.0,           # nominal ground root.z used for landing detection
    "contacts": None,          # optional explicit list of landing times (s); overrides auto-detection
    "speed_loss": 0.35,        # fraction of horizontal root step lost at peak; regained over recovery, lag kept
    "lead_leg": "Left",        # source lands on the left foot first
    "leg_asymmetry": 0.15,     # lead knee scale 1-a, trail knee scale 1+a; gives the low one-knee fold
}

# Detection thresholds (studs): an airborne segment must rise above ground_z + AIR_TOL; contact is the first
# descending frame at or below ground_z + CONTACT_TOL. Walk/run bob (<= ~0.14) stays under AIR_TOL.
_AIR_TOL = 0.18
_CONTACT_TOL = 0.10
_FALL_EPS = 1e-5
_R15_KNEE_MAX = 1.60  # rad; renderer procedural knee clamp


def _envelope(k, na, nr, d):
    """Compression envelope at frame offset k >= 0: 0 at contact, smoothstep to 1 at na, critically damped
    decay with zero initial slope, exactly 0 for k >= na + nr."""
    if k < 0:
        return 0.0
    if na > 0.0:
        if k < na:
            u = k / na
            return u * u * (3.0 - 2.0 * u)
        m = k - na
    else:
        m = k
    if nr <= 0.0 or m >= nr:
        return 0.0
    v = m / nr
    d = max(0.1, d)
    c = (1.0 + d) * math.exp(-d)
    raw = (1.0 + d * v) * math.exp(-d * v)
    return max(0.0, (raw - c) / (1.0 - c))


def _auto_contacts(zs, ground_z):
    """Frame indices where a descending airborne root reaches the ground band (one per flight)."""
    out = []
    n = len(zs)
    if n < 2:
        return out
    airborne = zs[0] > ground_z + _AIR_TOL
    for i in range(1, n):
        z = zs[i]
        if z > ground_z + _AIR_TOL:
            airborne = True
        elif airborne and z <= ground_z + _CONTACT_TOL and z < zs[i - 1] - _FALL_EPS:
            out.append(i)
            airborne = False
    return out


def _explicit_contacts(ts, times):
    out = []
    n = len(ts)
    for tc in times:
        try:
            t = float(tc)
        except (TypeError, ValueError):
            continue
        out.append(min(range(n), key=lambda i: (abs(ts[i] - t), ts[i])))
    return sorted(set(out))


def _add3(d, key, dx, dy, dz):
    """Add (dx, dy, dz) to d[key] (3-vector); missing/short entries default to zeros."""
    v = d.get(key)
    if isinstance(v, (list, tuple)):
        x = float(v[0]) if len(v) > 0 else 0.0
        y = float(v[1]) if len(v) > 1 else 0.0
        z = float(v[2]) if len(v) > 2 else 0.0
    else:
        x = y = z = 0.0
    d[key] = [x + dx, y + dy, z + dz]


def _xy(fr):
    root = fr.get("root") if isinstance(fr, dict) else None
    if isinstance(root, (list, tuple)) and len(root) >= 2:
        try:
            return float(root[0]), float(root[1])
        except (TypeError, ValueError):
            return None
    return None


def apply(frames, rig="R6", params=None):
    """Return a new list of pose frames with landing absorption applied; inputs are never mutated."""
    out = copy.deepcopy(list(frames)) if isinstance(frames, (list, tuple)) else []
    if not out:
        return out
    rig_name = str(rig).upper()
    if rig_name not in RIGS:
        return out

    p = dict(PARAMS)
    if isinstance(params, dict):
        for k, v in params.items():
            if k in PARAMS:
                p[k] = v

    ground_z = float(p["ground_z"])
    hd = max(0.0, float(p["hip_drop"]))
    kb = math.radians(float(p["knee_bend_deg"]))
    tp = math.radians(float(p["torso_pitch_deg"]))
    at = math.radians(float(p["arm_trail_deg"]))
    nod = 0.55 * tp
    na = float(p["absorb_frames"])
    nr = float(p["recovery_frames"])
    damp = float(p["settle_damping"])
    loss = max(0.0, min(1.0, float(p["speed_loss"])))
    lead = str(p["lead_leg"]).strip().lower()
    lead = "Right" if lead == "right" else "Left"
    asym = max(0.0, min(0.6, float(p["leg_asymmetry"])))

    zs = []
    ts = []
    for i, fr in enumerate(out):
        root = fr.get("root") if isinstance(fr, dict) else None
        if isinstance(root, (list, tuple)) and len(root) >= 3:
            try:
                zs.append(float(root[2]))
            except (TypeError, ValueError):
                zs.append(ground_z)
        else:
            zs.append(ground_z)
        t = fr.get("t") if isinstance(fr, dict) else None
        ts.append(float(t) if isinstance(t, (int, float)) else i / 30.0)

    contacts = p.get("contacts")
    if contacts is not None:
        try:
            contact_idx = _explicit_contacts(ts, list(contacts))
        except TypeError:
            contact_idx = []
    else:
        contact_idx = _auto_contacts(zs, ground_z)
    if not contact_idx:
        return out

    es = []
    for i in range(len(out)):
        e = 0.0
        for ic in contact_idx:
            if i >= ic:
                e = max(e, _envelope(i - ic, na, nr, damp))
        es.append(e)

    is_r15 = rig_name == "R15"
    knee_scale = {"Left": 1.0, "Right": 1.0}
    knee_scale[lead] = 1.0 - asym
    knee_scale["Right" if lead == "Left" else "Left"] = 1.0 + asym

    for i, fr in enumerate(out):
        if not isinstance(fr, dict):
            continue
        e = es[i]
        if e <= 0.0:
            continue

        joints = fr.get("joints")
        if not isinstance(joints, dict):
            joints = {}
            fr["joints"] = joints
        _add3(joints, "Torso", -tp * e, 0.0, 0.0)
        _add3(joints, "Head", -nod * e, 0.0, 0.0)
        _add3(joints, "Left Arm", -at * e, 0.0, 0.0)
        _add3(joints, "Right Arm", -at * e, 0.0, 0.0)

        if is_r15:
            r15 = fr.get("r15_joints")
            if not isinstance(r15, dict):
                r15 = {}
                fr["r15_joints"] = r15
            for side in ("Left", "Right"):
                # Knee angle clamped to the renderer's 1.60 rad knee limit; hip/ankle follow the clamped angle.
                amp = min(kb * knee_scale[side], _R15_KNEE_MAX) * e
                _add3(r15, side + "UpperLeg", 0.5 * amp, 0.0, 0.0)   # hip flex
                _add3(r15, side + "LowerLeg", -amp, 0.0, 0.0)        # knee flex (matches renderer sign)
                _add3(r15, side + "Foot", 0.5 * amp, 0.0, 0.0)       # ankle keeps the sole flat
        else:
            swing = 0.5 * kb * e
            splay = 0.35 * kb * e
            _add3(joints, "Left Leg", swing * knee_scale["Left"], splay * knee_scale["Left"], 0.0)
            _add3(joints, "Right Leg", -swing * knee_scale["Right"], -splay * knee_scale["Right"], 0.0)

        root = fr.get("root")
        if isinstance(root, (list, tuple)) and len(root) >= 3:
            try:
                z0 = float(root[2])
            except (TypeError, ValueError):
                continue
            # Clamp floor is ground_z - hip_drop so the crouch can sink the root without going below ground clamp.
            floor = min(z0, ground_z - hd)
            root = list(root)
            root[2] = max(z0 - hd * e, floor)
            fr["root"] = root

    # Horizontal speed loss: scale down root x/y steps while the envelope is active, keep the lost distance as a
    # permanent offset (spec: runs on ~1.8 m behind the game position). Contact frame and yaw are unchanged.
    if loss > 0.0:
        lag_x = lag_y = 0.0
        for i in range(1, len(out)):
            e = es[i]
            cur = _xy(out[i])
            prev = _xy(frames[i - 1]) if isinstance(frames, (list, tuple)) else None
            if cur is None or prev is None:
                continue
            if e > 0.0:
                lag_x += (cur[0] - prev[0]) * loss * e
                lag_y += (cur[1] - prev[1]) * loss * e
            if lag_x != 0.0 or lag_y != 0.0:
                root = out[i].get("root")
                if isinstance(root, (list, tuple)) and len(root) >= 2:
                    root = list(root)
                    root[0] = cur[0] - lag_x
                    root[1] = cur[1] - lag_y
                    out[i]["root"] = root

    return out

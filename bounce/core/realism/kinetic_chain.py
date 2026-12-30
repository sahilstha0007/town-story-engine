"""Kinetic chain: a move starts at the ground and travels upward through the body.

Each entry in params["chains"] adds a bottom-up pulse wave to an existing pose track. Joints fire in a fixed
order, each delayed by delay_frames / fps (or, on a strike with a chain "hit_t", peaking at the source-spec
offsets before the hit) and each carrying its own smooth pulse (rise -> peak -> decay over duration_frames / fps)
times an explicit amplitude weight. Optional chain "hitstop" seconds freeze the whole pose (hit pose) starting at
"hit_t". Offsets are ADDED to existing joint euler rotations (radians) and each added component is clamped to
+/- max_rad (the authored pose is never clamped). Pure stdlib, deterministic, never mutates the input.
"""
import bisect
import copy
import math

NAME = "kinetic-chain"
TITLE = "Bottom-up kinetic chain (ground -> hip -> spine -> shoulder -> hand)"
RIGS = ("R6", "R15")

PARAMS = {
    "chains": [],       # list of chain dicts, see CHAIN_DEFAULTS
    "fps": None,        # None = infer from frame "t" spacing (fallback 24.0)
    "max_rad": 1.5,     # per-component clamp on the ADDED rotation (radians)
    "peak_pos": 0.35,   # pulse peak position inside duration_frames (fraction 0..1)
}

CHAIN_DEFAULTS = {
    "t": 0.0, "kind": "strike", "side": "right", "strength": 1.0,
    "delay_frames": 1.0, "duration_frames": 6.0, "amplitude_scale": 1.0,
    "hit_t": None,      # absolute time of impact (seconds); strike peaks switch to source-spec offsets
    "hitstop": 0.0,     # freeze seconds at hit_t (source spec 0.085); only active when hit_t is set
}

HITSTOP_SEC = 0.085  # source-spec hit freeze ("stop him for .085 seconds")

# Source strike timing: pulse peak of each chain entry relative to hit_t (seconds; negative = before the hit).
# Source: hips fastest ~.16 s before hit, upper arm .11, forearm .06, hand .04, staff tip last.
# Earlier roles are spread back to the foot; no staff bone exists on R6/R15 (hand is the last joint; the staff
# would peak after it), and R6 has no forearm/hand joints, so its schedule stops at the arm.
_SPEC_PEAKS_R15 = {
    "strike": [-0.22, -0.19, -0.16, -0.148, -0.132, -0.122, -0.115, -0.11, -0.06, -0.04],
}
_SPEC_PEAKS_R6 = {
    "strike": [-0.16, -0.132, -0.122, -0.11, -0.095],
}

# ------------------------------------------------------------------ joint schedules
# Role profiles are euler offsets (radians at weight 1) in the frame's joint coords:
#   limbs: [swing, raise, twist] with Right Arm/Leg y = -raise, z = +twist; Left Arm/Leg y = +raise, z = -twist
#   Torso: [-pitch, roll, twist];  Head: [-nod, tilt, turn]
# s = +1 for side="right", -1 for side="left" (the ACTING side); the opposite side is -s.
# R15 bones carry the side prefix; R6 collapses foot+knee+hip -> Leg, torso -> Torso, arm/forearm/hand -> Arm.
_PROFILES = {
    "strike": {   # opposite-side foot/leg drives, acting arm strikes
        "FOOT":        lambda s: (-0.25, 0.00, 0.00),
        "LOWERLEG":    lambda s: (0.45, 0.00, 0.00),    # knee extends (push-off)
        "UPPERLEG":    lambda s: (0.55, 0.00, 0.00),    # hip drives forward
        "LOWER_TORSO": lambda s: (-0.15, 0.05 * s, 0.30 * s),
        "UPPER_TORSO": lambda s: (-0.35, 0.10 * s, 0.50 * s),
        "COUNTER_ARM": lambda s: (-0.55, 0.20 * s, -0.15 * s),   # opposite arm pulls back
        "HEAD":        lambda s: (-0.15, 0.00, -0.20 * s),       # gaze stays on target
        "UPPER_ARM":   lambda s: (1.00, -0.15 * s, 0.30 * s),
        "LOWER_ARM":   lambda s: (-0.40, 0.00, 0.00),   # elbow extends / whips
        "HAND":        lambda s: (0.50, 0.00, 0.00),    # wrist snap
    },
    "throw": {    # same order as strike, bigger legs/torso, overhead arm and release snap
        "FOOT":        lambda s: (-0.30, 0.00, 0.00),
        "LOWERLEG":    lambda s: (0.55, 0.00, 0.00),
        "UPPERLEG":    lambda s: (0.65, 0.00, 0.00),
        "LOWER_TORSO": lambda s: (-0.20, 0.05 * s, 0.35 * s),
        "UPPER_TORSO": lambda s: (-0.45, 0.10 * s, 0.55 * s),
        "COUNTER_ARM": lambda s: (-0.45, 0.25 * s, -0.20 * s),
        "HEAD":        lambda s: (-0.10, 0.00, -0.15 * s),
        "UPPER_ARM":   lambda s: (1.15, -0.10 * s, 0.20 * s),
        "LOWER_ARM":   lambda s: (-0.30, 0.00, 0.00),
        "HAND":        lambda s: (0.60, 0.00, 0.00),
    },
    "reach": {    # same-side leg weight shift, acting arm reaches forward
        "FOOT":        lambda s: (-0.18, 0.00, 0.00),
        "LOWERLEG":    lambda s: (-0.30, 0.00, 0.00),   # knee softens
        "UPPERLEG":    lambda s: (0.28, 0.00, 0.00),
        "LOWER_TORSO": lambda s: (-0.08, 0.03 * s, 0.15 * s),
        "UPPER_TORSO": lambda s: (-0.22, 0.08 * s, 0.28 * s),
        "COUNTER_ARM": lambda s: (-0.30, 0.18 * s, -0.10 * s),
        "HEAD":        lambda s: (-0.08, 0.00, 0.18 * s),
        "UPPER_ARM":   lambda s: (0.85, -0.22 * s, 0.18 * s),
        "LOWER_ARM":   lambda s: (-0.35, 0.00, 0.00),
        "HAND":        lambda s: (0.25, 0.00, 0.00),
    },
    "step": {     # stepping leg (side) -> torso counter-rotation -> OPPOSITE arm swings forward
        "FOOT":        lambda s: (0.20, 0.00, 0.00),
        "LOWERLEG":    lambda s: (-0.45, 0.00, 0.00),   # knee flexes in swing
        "UPPERLEG":    lambda s: (0.55, 0.00, 0.00),    # hip swings leg forward
        "LOWER_TORSO": lambda s: (0.05, 0.00, 0.14 * s),          # pelvis leads with stepping hip
        "UPPER_TORSO": lambda s: (-0.12, -0.04 * s, -0.24 * s),   # shoulders counter-rotate
        "OPP_ARM":     lambda s: (0.55, 0.10 * s, -0.15 * s),     # arm on side -s swings forward
        "OPP_FOREARM": lambda s: (0.25, 0.00, 0.00),
        "OPP_HAND":    lambda s: (0.20, 0.00, 0.00),
        "COUNTER_ARM": lambda s: (-0.55, -0.20 * s, -0.15 * s),   # R6 only: same-side arm pulls back
        "HEAD":        lambda s: (-0.04, 0.00, 0.08 * s),
    },
}

# Amplitude schedule, aligned with the joint order of each chain (bottom -> top).
_WEIGHTS_R15 = {
    "strike": [0.55, 0.65, 0.85, 0.70, 1.00, 0.50, 0.35, 0.95, 0.80, 0.90],
    "throw":  [0.60, 0.75, 1.00, 0.80, 1.05, 0.45, 0.35, 1.00, 0.80, 0.95],
    "reach":  [0.45, 0.50, 0.65, 0.55, 0.85, 0.40, 0.35, 1.00, 0.85, 0.80],
    "step":   [0.60, 0.75, 0.95, 0.55, 0.85, 0.80, 0.70, 0.60, 0.35],
}
_WEIGHTS_R6 = {
    "strike": [0.70, 0.95, 0.50, 1.00, 0.35],
    "throw":  [0.80, 1.00, 0.45, 1.05, 0.35],
    "reach":  [0.55, 0.80, 0.40, 1.00, 0.35],
    "step":   [0.85, 0.70, 0.85, 0.55, 0.35],
}


def _chain_r15(kind, S, O):
    if kind == "step":
        return [
            ("FOOT", S + "Foot"), ("LOWERLEG", S + "LowerLeg"), ("UPPERLEG", S + "UpperLeg"),
            ("LOWER_TORSO", "LowerTorso"), ("UPPER_TORSO", "UpperTorso"),
            ("OPP_ARM", O + "UpperArm"), ("OPP_FOREARM", O + "LowerArm"), ("OPP_HAND", O + "Hand"),
            ("HEAD", "Head"),
        ]
    lead = S if kind == "reach" else O
    return [
        ("FOOT", lead + "Foot"), ("LOWERLEG", lead + "LowerLeg"), ("UPPERLEG", lead + "UpperLeg"),
        ("LOWER_TORSO", "LowerTorso"), ("UPPER_TORSO", "UpperTorso"),
        ("COUNTER_ARM", O + "UpperArm"), ("HEAD", "Head"),
        ("UPPER_ARM", S + "UpperArm"), ("LOWER_ARM", S + "LowerArm"), ("HAND", S + "Hand"),
    ]


def _chain_r6(kind, S, O):
    if kind == "step":
        return [
            ("UPPERLEG", S + " Leg"), ("UPPER_TORSO", "Torso"), ("OPP_ARM", O + " Arm"),
            ("COUNTER_ARM", S + " Arm"), ("HEAD", "Head"),
        ]
    lead = S if kind == "reach" else O
    return [
        ("UPPERLEG", lead + " Leg"), ("UPPER_TORSO", "Torso"), ("COUNTER_ARM", O + " Arm"),
        ("UPPER_ARM", S + " Arm"), ("HEAD", "Head"),
    ]


# ------------------------------------------------------------------ helpers

def _f(v, default):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    return x if math.isfinite(x) else default


def _as3(v):
    if isinstance(v, (list, tuple)):
        return [_f(v[i], 0.0) if i < len(v) else 0.0 for i in range(3)]
    return [0.0, 0.0, 0.0]


def _smooth(u):
    return u * u * (3.0 - 2.0 * u)


def _pulse(t, start, dur, peak_pos):
    """Smooth bump: 0 at start and end, 1 at start + peak_pos * dur (C1: zero slope at both ends and peak)."""
    u = (t - start) / dur
    if u <= 0.0 or u >= 1.0:
        return 0.0
    if u < peak_pos:
        return _smooth(u / peak_pos)
    return _smooth((1.0 - u) / (1.0 - peak_pos))


def _infer_fps(frames, params):
    fps = _f(params.get("fps") if isinstance(params, dict) else None, 0.0)
    if fps > 0.0:
        return fps
    ts = [_f(fr.get("t"), 0.0) for fr in frames if isinstance(fr, dict)]
    dts = [b - a for a, b in zip(ts, ts[1:]) if b - a > 1e-9]
    if dts:
        dt = sorted(dts)[len(dts) // 2]
        if 1e-4 <= dt <= 10.0:
            return 1.0 / dt
    return 24.0


def _side_names(side):
    if side == "left":
        return -1.0, "Left", "Right"
    return 1.0, "Right", "Left"


def _lerp_list(a, b, w):
    a = a if isinstance(a, (list, tuple)) else []
    b = b if isinstance(b, (list, tuple)) else []
    n = max(len(a), len(b))
    return [_f(a[i] if i < len(a) else 0.0, 0.0) * (1.0 - w)
            + _f(b[i] if i < len(b) else 0.0, 0.0) * w for i in range(n)]


def _sample_pose(frames, times, i, s):
    """Frame i (extra keys/t kept) with root/joints/r15_joints linearly sampled from the track at source time s."""
    out = copy.deepcopy(frames[i])
    if s <= times[0]:
        k0 = k1 = 0
    elif s >= times[-1]:
        k0 = k1 = len(frames) - 1
    else:
        k0 = bisect.bisect_right(times, s) - 1
        k0 = max(0, min(len(frames) - 2, k0))
        k1 = k0 + 1
    dt = times[k1] - times[k0]
    w = 0.0 if k0 == k1 or dt <= 0.0 else max(0.0, min(1.0, (s - times[k0]) / dt))
    f0, f1 = frames[k0], frames[k1]
    if isinstance(out, dict):
        if isinstance(out.get("root"), (list, tuple)):
            out["root"] = _lerp_list(f0.get("root"), f1.get("root"), w)
        for key in ("joints", "r15_joints"):
            d = out.get(key)
            if isinstance(d, dict):
                d0 = f0.get(key) if isinstance(f0.get(key), dict) else {}
                d1 = f1.get(key) if isinstance(f1.get(key), dict) else {}
                out[key] = {k: _lerp_list(d0.get(k), d1.get(k), w) for k in d}
    return out


def _hitstop_windows(jobs):
    """Merged [hit_t, hit_t + hitstop) freeze windows, sorted and non-overlapping."""
    wins = []
    for j in jobs:
        if j["hit_t"] is not None and j["hitstop"] > 0.0:
            wins.append((j["hit_t"], j["hit_t"] + j["hitstop"]))
    wins.sort()
    merged = []
    for a, b in wins:
        if merged and a <= merged[-1][1] + 1e-12:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def _source_time(t, windows):
    """Map output time to source clip time: time stops inside each freeze window."""
    shift = 0.0
    for a, b in windows:
        if t <= a:
            break
        if t < b:
            return a - shift
        shift += b - a
    return t - shift


# ------------------------------------------------------------------ API

def apply(frames, rig="R6", params=None):
    """Return a new list of pose frames with kinetic-chain pulses added; input is never mutated."""
    if not frames:
        return []
    out = copy.deepcopy(list(frames))
    rig_name = str(rig).upper() if rig is not None else ""
    if rig_name not in RIGS:
        return out
    p = dict(PARAMS)
    if isinstance(params, dict):
        for k in PARAMS:
            if k != "chains" and params.get(k) is not None:
                p[k] = _f(params[k], PARAMS[k])
    chains = params.get("chains") if isinstance(params, dict) else None
    if not isinstance(chains, (list, tuple)) or not chains:
        return out

    fps = _infer_fps(out, params)
    max_rad = max(0.0, p["max_rad"])
    peak_pos = max(0.05, min(0.95, p["peak_pos"]))
    is_r15 = (rig_name == "R15")
    store_key = "r15_joints" if is_r15 else "joints"
    chain_fn = _chain_r15 if is_r15 else _chain_r6
    weights_all = _WEIGHTS_R15 if is_r15 else _WEIGHTS_R6

    jobs = []
    for ch in chains:
        if not isinstance(ch, dict):
            continue
        kind = ch.get("kind", "strike")
        if kind not in _PROFILES:
            continue
        side = ch.get("side", "right")
        if side not in ("left", "right"):
            side = "right"
        strength = max(0.0, _f(ch.get("strength"), CHAIN_DEFAULTS["strength"]))
        dur = _f(ch.get("duration_frames"), CHAIN_DEFAULTS["duration_frames"]) / fps
        amp = max(0.0, _f(ch.get("amplitude_scale"), CHAIN_DEFAULTS["amplitude_scale"]))
        if dur <= 0.0 or strength == 0.0 or amp == 0.0:
            continue
        hit_t = _f(ch.get("hit_t"), None) if ch.get("hit_t") is not None else None
        jobs.append({
            "kind": kind, "side": side,
            "t": _f(ch.get("t"), CHAIN_DEFAULTS["t"]),
            "strength": strength,
            "delay": _f(ch.get("delay_frames"), CHAIN_DEFAULTS["delay_frames"]) / fps,
            "dur": dur, "amp": amp,
            "hit_t": hit_t,
            "hitstop": max(0.0, _f(ch.get("hitstop"), CHAIN_DEFAULTS["hitstop"])),
        })
    if not jobs:
        return out

    # Optional hitstop: freeze the source pose for hitstop seconds from hit_t (same frame count/timestamps).
    windows = _hitstop_windows(jobs)
    times = [_f(fr.get("t"), i / fps) if isinstance(fr, dict) else i / fps for i, fr in enumerate(out)]
    src_times = None
    if windows and all(times[k + 1] >= times[k] for k in range(len(times) - 1)):
        src_times = [_source_time(t, windows) for t in times]
        out = [_sample_pose(out, times, i, s) if isinstance(out[i], dict) else out[i]
               for i, s in enumerate(src_times)]

    for job in jobs:
        kind = job["kind"]
        s, S, O = _side_names(job["side"])
        entries = chain_fn(kind, S, O)
        profiles = _PROFILES[kind]
        weights = weights_all[kind]
        spec_peaks = None
        if job["hit_t"] is not None and kind == "strike":
            spec_peaks = (_SPEC_PEAKS_R15 if is_r15 else _SPEC_PEAKS_R6).get(kind)
        for i, fr in enumerate(out):
            if not isinstance(fr, dict):
                continue
            store = fr.get(store_key)
            if not isinstance(store, dict):
                continue
            t = src_times[i] if src_times is not None else _f(fr.get("t"), i / fps)
            for idx, ((role, bone), w) in enumerate(zip(entries, weights)):
                if spec_peaks is not None and idx < len(spec_peaks):
                    start = job["hit_t"] + spec_peaks[idx] - peak_pos * job["dur"]
                else:
                    start = job["t"] + idx * job["delay"]
                if t <= start or t >= start + job["dur"]:
                    continue
                gain = w * job["strength"] * job["amp"] * _pulse(t, start, job["dur"], peak_pos)
                if gain == 0.0:
                    continue
                v = profiles[role](s)
                base = _as3(store.get(bone))
                new = list(base)
                for c in range(3):
                    delta = max(-max_rad, min(max_rad, v[c] * gain))
                    if delta != 0.0:
                        new[c] = base[c] + delta
                store[bone] = new
    return out

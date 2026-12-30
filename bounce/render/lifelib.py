"""lifelib: deterministic pure-`t` motion for static set objects (flags, boats, birds, clouds, ...).

    import lifelib
    lifelib.register(obj, "sway", amp=12, freq=0.4, axis="y")
    lifelib.update(t)   # t = seconds, e.g. (frame - 1) / fps

Public API:
    clear()                        forget every registration and tick callback
    register(obj, kind, **params)  snapshot obj's rest transform, return obj
    register_tick(fn)              register fn(t) called after object updates each update(t)
    update(t)                      set every registered object's transform for time t (seconds)
    count()                        number of registered objects
    tick_count()                   number of registered tick callbacks

Determinism: update(t) is a pure function of t. There is no random, no clock and no state carried between
frames: register() snapshots the rest local transform (location, rotation_euler, scale) and light energy,
and every update recomputes absolutely from rest + delta(t). update() with an empty registry is a strict
no-op (zero object writes). Phases come from an explicit `phase` or a stable crc32(seed) hash.

All kinds share `seed=0` and `phase`:
  * oscillatory kinds (sway, bob, flap, pulse, spin): `phase` is radians; default derives from seed.
  * cyclic kinds (drift, steam): `phase` is a 0..1 cycle fraction; default derives from seed.
  * cruise: `phase` is a 0..1 route fraction (default 0.0).
Rotation params use obj.rotation_euler (XYZ euler) and `axis` is any subset string of "xyz", e.g. "y"
or "xy"; rest rotation on other axes is preserved.

Kinds and params (defaults):
  sway   amp=8.0 (deg) freq=0.35 (Hz) axis="y" gust=0.5
         Gust-enveloped sine rotation about the object pivot (flags, awnings, clotheslines, tree crowns,
         reeds). `gust` in 0..1 is the slow wind-envelope depth (0 = steady sine, 1 = full gusts).
  bob    amp_z=0.08 (m) amp_roll=4.0 amp_pitch=2.5 (deg) freq=0.45 (Hz)
         Gentle vertical wave (sin) + roll (about local Y) + pitch (about local X): moored boats.
         For moving boats/vehicles parent the visual mesh under an Empty and register the Empty.
  flap   amp=25.0 (deg) freq=2.2 (Hz) axis="y"
         Wing oscillation (asymmetric 2-harmonic flap): birds.
  drift  span=(4.0, 0.0, 0.0) period=60.0 (s)
         Wrapped slow translation: delta = span * (u - 0.5), u = (t/period + phase) % 1.
         `span` is a 3-vector (a scalar means X only). Clouds / mist cards wrap back over `span`.
  spin   speed=20.0 (deg/s) axis="z"
         Steady axial rotation: prayer wheels.
  steam  rise=0.7 (m) sway=0.06 (m) period=3.0 (s) grow=0.65
         Rising curl + fade scale: rises `rise` over a period while curling `sway` in x/y and scaling
         from ~0 up to (0.35 + grow) then fading to ~0 at the wrap. Tea-stall kettle steam cards.
  pulse  amp=0.04 freq=0.8 (Hz)
         Subtle warmth flicker <= +/-amp (default +/-4%). Light objects modulate obj.data.energy;
         everything else uniformly modulates obj.scale (lanterns).
  cruise points=[(x,y,z), ...] speed=6.0 (m/s) closed=False loop=True face=True yaw_offset=0.0
         relative=False offset=0.0 (m) phase=0.0
         Constant-speed pass along a polyline route. `points` are local/world coordinates (>= 2 points).
         `closed=True` adds last->first and wraps; open route with `loop=True` wraps end->start; `loop=False`
         clamps at the end. `relative=True` adds the route to the rest location. `face=True` sets
         rotation_euler.z so local +Y points along travel (props in this repo face +Y) plus `yaw_offset`
         degrees; heading is constant per segment. `offset` + `phase * length` + speed * t is the distance
         along the route. Moving vehicles/boats/paragliders.
"""
import math
import zlib

_TAU = 2.0 * math.pi
_AXIS = {"x": 0, "y": 1, "z": 2}
_AXIS_OFF = {"x": 0.0, "y": 1.1, "z": 2.2}

_DEFAULTS = {
    "sway": dict(amp=8.0, freq=0.35, axis="y", gust=0.5, phase=None, seed=0),
    "bob": dict(amp_z=0.08, amp_roll=4.0, amp_pitch=2.5, freq=0.45, phase=None, seed=0),
    "flap": dict(amp=25.0, freq=2.2, axis="y", phase=None, seed=0),
    "drift": dict(span=(4.0, 0.0, 0.0), period=60.0, phase=None, seed=0),
    "spin": dict(speed=20.0, axis="z", phase=0.0, seed=0),
    "steam": dict(rise=0.7, sway=0.06, period=3.0, grow=0.65, phase=None, seed=0),
    "pulse": dict(amp=0.04, freq=0.8, phase=None, seed=0),
    "cruise": dict(points=(), speed=6.0, closed=False, loop=True, face=True, yaw_offset=0.0,
                   relative=False, offset=0.0, phase=0.0, seed=0),
}

_REG = []
_TICKS = []


def _frac_seed(seed):
    return (zlib.crc32(str(seed).encode("utf-8")) & 0xFFFFFFFF) / 4294967296.0


def _resolve_phase(p):
    ph = p.get("phase")
    return _TAU * _frac_seed(p.get("seed", 0)) if ph is None else float(ph)


def _vec3(v, scalar_x=False):
    if scalar_x and isinstance(v, (int, float)):
        return (float(v), 0.0, 0.0)
    if len(v) != 3:
        raise ValueError("lifelib: expected a 3-vector, got %r" % (v,))
    return (float(v[0]), float(v[1]), float(v[2]))


def _check_axis(axis):
    if not isinstance(axis, str) or not axis or set(axis) - set(_AXIS):
        raise ValueError("lifelib: axis must be a non-empty subset of 'xyz', got %r" % (axis,))
    return axis


def _rest(obj):
    r = dict(loc=tuple(float(v) for v in obj.location),
             rot=tuple(float(v) for v in obj.rotation_euler),
             scale=tuple(float(v) for v in obj.scale),
             energy=None)
    if obj.type == "LIGHT" and getattr(obj, "data", None) is not None and hasattr(obj.data, "energy"):
        r["energy"] = float(obj.data.energy)
    return r


def clear():
    """Remove every registration and tick callback."""
    _REG.clear()
    _TICKS.clear()


def count():
    """Number of registered objects."""
    return len(_REG)


def tick_count():
    """Number of registered tick callbacks."""
    return len(_TICKS)


def register_tick(fn):
    """Register a callback fn(t) for meshes/shaders/nodes that animate without an object transform."""
    if not callable(fn):
        raise TypeError("lifelib.register_tick: fn must be callable")
    if fn not in _TICKS:
        _TICKS.append(fn)
    return fn


def register(obj, kind, **params):
    """Snapshot obj's rest transform and register it for `kind` motion; returns obj."""
    if kind not in _DEFAULTS:
        raise ValueError("lifelib: unknown kind %r (expected one of %s)" % (kind, ", ".join(sorted(_DEFAULTS))))
    if obj is None:
        raise TypeError("lifelib.register: obj is None")
    bad = set(params) - set(_DEFAULTS[kind])
    if bad:
        raise TypeError("lifelib.%s: unknown params %s" % (kind, sorted(bad)))
    p = dict(_DEFAULTS[kind])
    p.update(params)
    if "axis" in p:
        _check_axis(p["axis"])
    if kind in ("sway", "bob", "flap", "pulse", "spin"):
        p["_phase"] = _resolve_phase(p)
    elif kind in ("drift", "steam"):
        p["_frac"] = _frac_seed(p["seed"]) if p.get("phase") is None else float(p["phase"])
    if kind == "drift":
        p["_span"] = _vec3(p["span"], scalar_x=True)
    if kind == "cruise":
        pts = tuple(_vec3(pt) for pt in p["points"])
        if len(pts) < 2:
            raise ValueError("lifelib.cruise: points needs at least 2 waypoints")
        ring = pts + ((pts[0],) if p["closed"] else ())
        segs, total = [], 0.0
        for a, b in zip(ring, ring[1:]):
            d = math.dist(a, b)
            segs.append((a, b, total, d))
            total += d
        if total <= 1e-9:
            raise ValueError("lifelib.cruise: route has zero length")
        p["_segs"], p["_total"] = segs, total
    it = dict(obj=obj, kind=kind, p=p, rest=_rest(obj))
    for i, old in enumerate(_REG):
        if old["obj"] == obj:
            _REG[i] = it
            return obj
    _REG.append(it)
    return obj


def update(t):
    """Apply the motion at time t (seconds). Pure deterministic; no-op when empty."""
    if not _REG and not _TICKS:
        return
    t = float(t)
    for it in _REG:
        _UPDATE[it["kind"]](it["obj"], it["rest"], it["p"], t)
    for fn in _TICKS:
        fn(t)


def _sway(o, rest, p, t):
    w = _TAU * p["freq"]
    ph = p["_phase"]
    g = p["gust"]
    env = 1.0 - g + g * (0.5 + 0.5 * math.sin(_TAU * 0.07 * t + ph * 0.37))
    a = math.radians(p["amp"]) * env
    rot = list(rest["rot"])
    for ch in p["axis"]:
        rot[_AXIS[ch]] += a * math.sin(w * t + ph + _AXIS_OFF[ch])
    o.rotation_euler = tuple(rot)


def _bob(o, rest, p, t):
    w = _TAU * p["freq"]
    ph = p["_phase"]
    o.location = (rest["loc"][0], rest["loc"][1],
                  rest["loc"][2] + p["amp_z"] * math.sin(w * t + ph))
    o.rotation_euler = (rest["rot"][0] + math.radians(p["amp_pitch"]) * math.sin(w * 0.83 * t + ph + 1.9),
                        rest["rot"][1] + math.radians(p["amp_roll"]) * math.sin(w * t + ph + 0.7),
                        rest["rot"][2])


def _flap(o, rest, p, t):
    w = _TAU * p["freq"]
    ph = p["_phase"]
    ang = math.radians(p["amp"]) * (0.65 * math.sin(w * t + ph) + 0.35 * math.sin(2.0 * w * t + ph + 0.6))
    rot = list(rest["rot"])
    for ch in p["axis"]:
        rot[_AXIS[ch]] += ang
    o.rotation_euler = tuple(rot)


def _drift(o, rest, p, t):
    u = (t / max(1e-6, p["period"]) + p["_frac"]) % 1.0
    s = p["_span"]
    k = u - 0.5
    o.location = (rest["loc"][0] + s[0] * k, rest["loc"][1] + s[1] * k, rest["loc"][2] + s[2] * k)


def _spin(o, rest, p, t):
    ang = math.radians(p["speed"]) * t + p["_phase"]
    rot = list(rest["rot"])
    for ch in p["axis"]:
        rot[_AXIS[ch]] += ang
    o.rotation_euler = tuple(rot)


def _steam(o, rest, p, t):
    u = (t / max(1e-6, p["period"]) + p["_frac"]) % 1.0
    ang = _TAU * (1.5 * u + p["_frac"])
    o.location = (rest["loc"][0] + p["sway"] * math.sin(ang),
                  rest["loc"][1] + p["sway"] * 0.6 * math.cos(ang),
                  rest["loc"][2] + p["rise"] * u)
    s = (0.35 + p["grow"] * u) * min(1.0, u / 0.1) * max(0.0, 1.0 - u ** 3)
    o.scale = tuple(v * max(0.02, s) for v in rest["scale"])


def _pulse(o, rest, p, t):
    w = _TAU * p["freq"]
    ph = p["_phase"]
    k = 0.65 * math.sin(w * t + ph) + 0.35 * math.sin(2.13 * w * t + 1.7 * ph)
    fac = 1.0 + p["amp"] * max(-1.0, min(1.0, k))
    if rest["energy"] is not None:
        o.data.energy = rest["energy"] * fac
    else:
        o.scale = tuple(v * fac for v in rest["scale"])


def _cruise(o, rest, p, t):
    segs, total = p["_segs"], p["_total"]
    u = p["offset"] + p["phase"] * total + p["speed"] * t
    if p["closed"] or p["loop"]:
        u %= total
    else:
        u = max(0.0, min(total, u))
    a, b, s0, d = segs[-1]
    for seg in segs:
        if u <= seg[2] + seg[3]:
            a, b, s0, d = seg
            break
    f = (u - s0) / d if d > 1e-9 else 0.0
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    px, py, pz = a[0] + dx * f, a[1] + dy * f, a[2] + dz * f
    if p["relative"]:
        px += rest["loc"][0]
        py += rest["loc"][1]
        pz += rest["loc"][2]
    o.location = (px, py, pz)
    if p["face"] and math.hypot(dx, dy) > 1e-9:
        o.rotation_euler = (rest["rot"][0], rest["rot"][1],
                            math.atan2(-dx, dy) + math.radians(p["yaw_offset"]))
    else:
        o.rotation_euler = rest["rot"]


_UPDATE = dict(sway=_sway, bob=_bob, flap=_flap, drift=_drift,
               spin=_spin, steam=_steam, pulse=_pulse, cruise=_cruise)

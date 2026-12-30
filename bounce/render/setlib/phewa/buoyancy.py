"""phewa.buoyancy: real float buoyancy for boats, floating diyas and the cruising rowboat.

Pure-Python core (importable without bpy) samples the shared Gerstner field (`phewa.waves`) over a
float's footprint - 10 points (5 stations along the hull x 2 gunwales) for rowboats, 3 points at +-0.18 m
for diyas - fits mean height + starboard/forward slopes by least squares, smooths with a short lagged
FIR window, and turns slopes into Euler pitch (about local X) / roll (about local Y) with storm-aware
clamps (12 deg calm -> 22 deg storm). `build(rng, lk, boats=None, diyas=None, glider=None)` captures rest
poses and registers ONE lifelib tick that runs after lifelib's own object updates (bob/cruise) and
overwrites those transforms with the wave-driven pose. For the glider it reads the post-cruise x/y/yaw
and only applies heave + pitch/roll, never touching yaw.

Wiring (pokhara_town.build, after boats/diyas/glider are created, before the first lifelib.update):
    import phewa.buoyancy  # or: from phewa import buoyancy
    buoyancy.build(rng, lk, boats=[...], diyas=[...], glider=_glider)

Old lifelib.register(ob, "bob", ...) calls on these objects are harmless (this tick runs after them and
fully overwrites location/rotation); they can be deleted. The glider's "cruise" registration MUST stay.
"""
import math
import random

try:
    from . import waves as _waves
    from . import weather as _weather
except ImportError:  # direct sys.path import of the phewa folder
    import waves as _waves
    import weather as _weather

_TAU = 2.0 * math.pi

# rowboat footprint (metres, local frame: +Y bow, +X starboard, origin at waterline)
BOAT_HALF_LEN = 1.8
BOAT_HALF_BEAM = 0.55
BOAT_STATIONS = 5
# heavier, slower response: ~0.6 s causal FIR over lagged wave evaluations (pure function of t)
BOAT_LAGS = (0.0, 0.20, 0.40, 0.60)
BOAT_WEIGHTS = (0.40, 0.27, 0.20, 0.13)
BOAT_YAW_SWAY_DEG = 1.4        # slow yaw sway on the mooring
BOAT_DRIFT = 0.03              # lateral shift along local X (m), mooring constraint

# diya footprint
DIYA_HALF_LEN = 0.18
DIYA_LAGS = (0.0, 0.10)
DIYA_WEIGHTS = (0.65, 0.35)
DIYA_DRIFT_X = 0.055
DIYA_DRIFT_Y = 0.045           # hypot < 0.08 m, inside the +-0.1 m rest bound
DIYA_YAW_SWAY = 0.35           # rad

# wave-slope response gains (visual exaggeration so calm-water swells still read on a heavy hull)
PITCH_GAIN = 2.6
ROLL_GAIN = 3.0
CALM_TILT_DEG = 12.0
STORM_TILT_DEG = 22.0
DIYA_CALM_TILT_DEG = 10.0
DIYA_STORM_TILT_DEG = 18.0

WATERLINE = 0.02               # hull origin sits this far below the water surface (matches _boat z=-0.02)

_STATE = dict(builds=[], glider=None)


# ------------------------------------------------------------------ pure float-fit core (no bpy)

def probe_layout(half_len=BOAT_HALF_LEN, half_beam=BOAT_HALF_BEAM, stations=BOAT_STATIONS):
    """Float sample points in local (x starboard, y forward): `stations` along the keel x 2 gunwales."""
    pts = []
    for j in range(stations):
        ly = -half_len + 2.0 * half_len * j / float(stations - 1)
        for sx in (-half_beam, half_beam):
            pts.append((sx, ly))
    return pts


def to_world(x, y, yaw, lx, ly):
    """World xy of local float point (lx, ly) for a yaw about +Z (Blender rotation_euler.z)."""
    c, s = math.cos(yaw), math.sin(yaw)
    return (x + lx * c - ly * s, y + lx * s + ly * c)


def fit_float(samples):
    """Least-squares plane h = dz + slope_x * lx + slope_y * ly over (lx, ly, h) samples.

    Returns (dz, slope_x, slope_y): mean height, starboard (+local X) gradient and forward (+local Y)
    gradient. Exact for the symmetric 10-point boat layout; degenerate layouts return zero slopes.
    """
    n = 0
    mx = my = mh = 0.0
    for lx, ly, h in samples:
        n += 1
        mx += lx
        my += ly
        mh += h
    if n == 0:
        return (0.0, 0.0, 0.0)
    mx /= n
    my /= n
    mh /= n
    sxx = syy = sxy = sxh = syh = 0.0
    for lx, ly, h in samples:
        ux, uy, uh = lx - mx, ly - my, h - mh
        sxx += ux * ux
        syy += uy * uy
        sxy += ux * uy
        sxh += ux * uh
        syh += uy * uh
    det = sxx * syy - sxy * sxy
    if abs(det) <= 1e-9 * max(sxx * syy, 1e-12):
        # collinear footprint (e.g. the 3-point diya line along local X): 1-D slopes per axis
        return (mh, sxh / sxx if sxx > 1e-12 else 0.0, syh / syy if syy > 1e-12 else 0.0)
    slope_x = (sxh * syy - syh * sxy) / det
    slope_y = (syh * sxx - sxh * sxy) / det
    return (mh, slope_x, slope_y)


def max_tilt(storm, calm_deg=CALM_TILT_DEG, storm_deg=STORM_TILT_DEG):
    """Tilt clamp (radians) interpolated from calm to storm, storm clamped to 0..1."""
    s = min(1.0, max(0.0, float(storm)))
    return math.radians(calm_deg + (storm_deg - calm_deg) * s)


def tilt_from_slopes(slope_fwd, slope_stbd, storm, pitch_gain=PITCH_GAIN, roll_gain=ROLL_GAIN,
                     calm_deg=CALM_TILT_DEG, storm_deg=STORM_TILT_DEG):
    """(pitch_x, roll_y) radians for Blender Euler XYZ from water-plane slopes.

    Water higher at the bow (+Y) lifts the bow: positive pitch about +X. Water higher to starboard (+X)
    lifts starboard: negative roll about +Y (since +Y rotation lowers local +X).
    """
    lim = max_tilt(storm, calm_deg, storm_deg)
    pitch = max(-lim, min(lim, pitch_gain * math.atan(slope_fwd)))
    roll = max(-lim, min(lim, -roll_gain * math.atan(slope_stbd)))
    return (pitch, roll)


def wave_pose(x, y, yaw, t, storm, half_len=BOAT_HALF_LEN, half_beam=BOAT_HALF_BEAM,
              lags=BOAT_LAGS, weights=BOAT_WEIGHTS, stations=BOAT_STATIONS, height_fn=None):
    """FIR-smoothed (dz, slope_x starboard, slope_y forward) of the water surface under a float."""
    hfn = height_fn or _waves.height
    layout = probe_layout(half_len, half_beam, stations)
    dz = sx = sy = 0.0
    for lag, wt in zip(lags, weights):
        tl = t - lag
        samples = []
        for lx, ly in layout:
            wx, wy = to_world(x, y, yaw, lx, ly)
            samples.append((lx, ly, hfn(wx, wy, tl, storm)))
        mh, mxs, mys = fit_float(samples)
        dz += wt * mh
        sx += wt * mxs
        sy += wt * mys
    return (dz, sx, sy)


def boat_pose(x, y, yaw, t, storm, height_fn=None):
    """Complete float pose (dz, pitch_x, roll_y) for a rowboat at world (x, y) heading yaw."""
    dz, sx, sy = wave_pose(x, y, yaw, t, storm, BOAT_HALF_LEN, BOAT_HALF_BEAM,
                           BOAT_LAGS, BOAT_WEIGHTS, BOAT_STATIONS, height_fn)
    pitch, roll = tilt_from_slopes(sy, sx, storm)
    return (dz, pitch, roll)


def diya_pose(x, y, yaw, t, storm, half_len=DIYA_HALF_LEN, height_fn=None):
    """Lightweight diya pose: 3 samples at -half_len/0/+half_len along local X + centre gradient pitch."""
    hfn = height_fn or _waves.height
    grad_fn = _waves.height_grad
    layout = ((-half_len, 0.0), (0.0, 0.0), (half_len, 0.0))
    fx, fy = -math.sin(yaw), math.cos(yaw)          # local +Y forward in world
    dz = sx = sfy = 0.0
    for lag, wt in zip(DIYA_LAGS, DIYA_WEIGHTS):
        tl = t - lag
        samples = []
        for lx, ly in layout:
            wx, wy = to_world(x, y, yaw, lx, ly)
            samples.append((lx, ly, hfn(wx, wy, tl, storm)))
        mh, mxs, _ = fit_float(samples)
        if height_fn is None:
            gx, gy = grad_fn(x, y, tl, storm)
            sfy += wt * (gx * fx + gy * fy)
        dz += wt * mh
        sx += wt * mxs
    pitch, roll = tilt_from_slopes(sfy, sx, storm, PITCH_GAIN, ROLL_GAIN,
                                   DIYA_CALM_TILT_DEG, DIYA_STORM_TILT_DEG)
    return (dz, pitch, roll)


# ------------------------------------------------------------------ lifelib tick (module-level, registered once)

def _tick(t):
    storm = _weather.storm_at(t)
    t = float(t)
    for st in _STATE["builds"]:
        ob = st["obj"]
        if st["kind"] == "boat":
            rz = st["rest_loc"]
            rr = st["rest_rot"]
            ph = st["phase"]
            yaw = st["rest_yaw"] + math.radians(BOAT_YAW_SWAY_DEG) * math.sin(_TAU * 0.07 * t + ph)
            dz, sx, sy = wave_pose(rz[0], rz[1], yaw, t, storm)
            pitch, roll = tilt_from_slopes(sy, sx, storm)
            lat = BOAT_DRIFT * math.sin(_TAU * 0.05 * t + ph * 1.7)
            c, s = math.cos(st["rest_yaw"]), math.sin(st["rest_yaw"])
            ob.location = (rz[0] + lat * c, rz[1] + lat * s, rz[2] + dz)
            ob.rotation_euler = (rr[0] + pitch, rr[1] + roll, yaw)
        elif st["kind"] == "diya":
            rz = st["rest_loc"]
            rr = st["rest_rot"]
            ph = st["phase"]
            dx = DIYA_DRIFT_X * math.sin(_TAU * 0.045 * t + ph)
            dy = DIYA_DRIFT_Y * math.cos(_TAU * 0.037 * t + ph * 1.3)
            yaw = st["rest_yaw"] + DIYA_YAW_SWAY * math.sin(_TAU * 0.06 * t + ph * 0.7)
            dz, pitch, roll = diya_pose(rz[0], rz[1], yaw, t, storm)
            ob.location = (rz[0] + dx, rz[1] + dy, rz[2] + dz)
            ob.rotation_euler = (rr[0] + pitch, rr[1] + roll, yaw)
        elif st["kind"] == "glider":
            # lifelib's cruise ran first: x/y/z/yaw are the route pose for this t. Never touch x/y/yaw.
            cur = tuple(float(v) for v in ob.location)
            yaw = float(ob.rotation_euler[2])
            dz, sx, sy = wave_pose(cur[0], cur[1], yaw, t, storm)
            pitch, roll = tilt_from_slopes(sy, sx, storm)
            # guard against z accumulating if the object was not reset by an upstream update
            last_out = st.get("out_z")
            if last_out is not None and abs(cur[2] - last_out) < 1e-9:
                base_z = st.get("base_z", cur[2])
            else:
                base_z = cur[2]
                st["base_z"] = base_z
            out_z = base_z + dz - WATERLINE
            st["out_z"] = out_z
            ob.location = (cur[0], cur[1], out_z)
            ob.rotation_euler = (pitch, roll, yaw)


def build(rng, lk, boats=None, diyas=None, glider=None):
    """Capture rest poses of boats/diyas/glider and drive them from the shared wave field via lifelib.

    boats:  objects whose rest location/rotation_euler are already set (moored / lake rowboat roots).
    diyas:  small floating-diya objects (rest x/y/z captured; drift kept within +-0.1 m).
    glider: cruising rowboat; its "cruise" lifelib registration must remain. If None, an object whose
            name contains "rowboat_man_red" is used when present.
    Any of boats/diyas left as None are auto-discovered from bpy.context.scene.objects by name.
    Returns a small summary dict.
    """
    import bpy
    import lifelib

    scene = bpy.context.scene
    if glider is None:
        for ob in scene.objects:
            if ob.parent is None and "rowboat_man_red" in ob.name:
                glider = ob
                break
    if boats is None or diyas is None:
        d_boats, d_diyas = [], []
        for ob in scene.objects:
            if ob.parent is not None or ob is glider:
                continue
            if "rowboat" in ob.name:
                if "rowboat_man_red" in ob.name:
                    if glider is None:
                        glider = ob
                else:
                    d_boats.append(ob)
            elif ob.name.startswith("_diya_"):
                d_diyas.append(ob)
        if boats is None:
            boats = d_boats
        if diyas is None:
            diyas = d_diyas
    boats = [ob for ob in (boats or []) if ob is not None and ob is not glider]
    diyas = [ob for ob in (diyas or []) if ob is not None]
    rng = rng or random.Random(0)
    builds = []
    for ob in boats:
        rot = tuple(float(v) for v in ob.rotation_euler)
        builds.append(dict(kind="boat", obj=ob,
                           rest_loc=tuple(float(v) for v in ob.location),
                           rest_rot=rot, rest_yaw=rot[2],
                           phase=rng.uniform(0.0, _TAU)))
    # one Batch diya can be split into several material objects (`_diya_0`, `_diya_0.001`, ...);
    # share one phase per batch so all its parts drift and tilt together
    diya_phases = {}
    for ob in diyas:
        rot = tuple(float(v) for v in ob.rotation_euler)
        base = ob.name.split(".")[0]
        if base not in diya_phases:
            diya_phases[base] = rng.uniform(0.0, _TAU)
        builds.append(dict(kind="diya", obj=ob,
                           rest_loc=tuple(float(v) for v in ob.location),
                           rest_rot=rot, rest_yaw=rot[2],
                           phase=diya_phases[base]))
    if glider is not None:
        builds.append(dict(kind="glider", obj=glider))
    _STATE["builds"] = builds
    _STATE["glider"] = glider
    lifelib.register_tick(_tick)
    return dict(boats=len(boats), diyas=len(diya_phases), diya_objects=len(diyas),
                glider=glider is not None, total=len(builds))

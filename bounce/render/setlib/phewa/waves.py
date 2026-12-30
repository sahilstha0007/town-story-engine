"""Shared Gerstner wave field for Phewa Lake (pure Python + optional numpy vector form).

Six wave trains (wavelengths 130 -> 15 m) with varied directions. One function pair defines the
surface everywhere: the lake mesh, boat/diya buoyancy, Jacobian foam and shader wave params all use
`trains(storm)` / `height()` / `sample()` from here, so they agree at any (x, y, t).

World coords match the town set: x east, y north, z up; lake is y < SHORE_Y (-12), shore line y=-12.
`sample(x, y, t, storm)` evaluates the Gerstner displacement at REST point (x, y):
    X = x + sum(-Q A dx cos(theta))
    Y = y + sum(-Q A dy cos(theta))
    Z = sum(A sin(theta))
    theta = k (dx x + dy y) - omega t + phase
and returns displaced position, analytic normal, Jacobian determinant (surface squeeze -> 0),
and a 0..1 foam mask (Jacobian squeeze + storm crest whitecaps).
"""
import math

try:
    from . import weather as _weather
except ImportError:  # direct sys.path import of the phewa folder
    import weather as _weather

GRAVITY = 9.81

# wavelength m, direction deg (world xy, from +x), amplitude m (storm 0), Gerstner steepness Q*k*A,
# wave phase. Directions point roughly onshore / shore-parallel for a real lake breeze.
TRAINS = (
    dict(wavelength=130.0, direction=82.0, amp=0.090, steep=0.050, phase=0.0),
    dict(wavelength=88.0, direction=68.0, amp=0.062, steep=0.065, phase=1.7),
    dict(wavelength=61.0, direction=97.0, amp=0.042, steep=0.080, phase=4.1),
    dict(wavelength=40.0, direction=113.0, amp=0.030, steep=0.090, phase=2.6),
    dict(wavelength=27.0, direction=57.0, amp=0.019, steep=0.100, phase=5.3),
    dict(wavelength=15.0, direction=94.0, amp=0.011, steep=0.110, phase=0.9),
)

# storm scaling: storm 0 gentle lake; storm 1 wind sea with whitecaps
AMP_GAIN = 6.0
STEEP_MIN, STEEP_GAIN = 0.55, 1.35
FOAM_JACOBIAN = 0.55          # Jacobian below this starts to foam (scaled by storm)
FOAM_CREST_AMP = 0.055        # crest height (m) where whitecaps begin at full storm


def _storm(storm):
    if storm is None:
        storm = _weather.storm_at(0.0)
    return max(0.0, min(1.5, float(storm)))


def trains(storm=None):
    """Wave train parameters at weather state `storm` (0..1). Deterministic list of dicts."""
    s = _storm(storm)
    a_scale = 1.0 + AMP_GAIN * s
    q_scale = STEEP_MIN + STEEP_GAIN * s
    out = []
    for tr in TRAINS:
        k = 2.0 * math.pi / tr["wavelength"]
        ang = math.radians(tr["direction"])
        amp = tr["amp"] * a_scale
        steep = tr["steep"] * q_scale
        out.append(dict(
            wavelength=tr["wavelength"], k=k, dx=math.cos(ang), dy=math.sin(ang),
            omega=math.sqrt(GRAVITY * k), amp=amp, steep=steep, phase=tr["phase"],
            # horizontal displacement amplitude Q*A = steep/k
            horiz=steep / k,
        ))
    return out


def displace(x, y, t, storm=None):
    """Gerstner displacement (Dx, Dy, Z) at rest point (x, y), time t."""
    x = float(x)
    y = float(y)
    t = float(t)
    dx_sum = dy_sum = z_sum = 0.0
    for tr in trains(storm):
        th = tr["k"] * (tr["dx"] * x + tr["dy"] * y) - tr["omega"] * t + tr["phase"]
        c = math.cos(th)
        s = math.sin(th)
        h = tr["horiz"] * c
        dx_sum -= h * tr["dx"]
        dy_sum -= h * tr["dy"]
        z_sum += tr["amp"] * s
    return dx_sum, dy_sum, z_sum


def height(x, y, t, storm=None):
    """Vertical water displacement Z (m) at rest point (x, y), time t (relative to WATER_Z)."""
    return displace(x, y, t, storm)[2]


def height_grad(x, y, t, storm=None):
    """(dZ/dx, dZ/dy) of the vertical displacement at rest point (x, y)."""
    gx = gy = 0.0
    for tr in trains(storm):
        th = tr["k"] * (tr["dx"] * x + tr["dy"] * y) - tr["omega"] * t + tr["phase"]
        c = math.cos(th) * tr["amp"] * tr["k"]
        gx += c * tr["dx"]
        gy += c * tr["dy"]
    return gx, gy


def jacobian_at(x, y, t, storm=None):
    """Jacobian determinant of the horizontal Gerstner map at rest point (x, y)."""
    x = float(x)
    y = float(y)
    t = float(t)
    a = b = c = d = 0.0
    for tr in trains(storm):
        th = tr["k"] * (tr["dx"] * x + tr["dy"] * y) - tr["omega"] * t + tr["phase"]
        s = math.sin(th) * tr["steep"]
        a += s * tr["dx"] * tr["dx"]
        b += s * tr["dx"] * tr["dy"]
        c += s * tr["dx"] * tr["dy"]
        d += s * tr["dy"] * tr["dy"]
    return (1.0 + a) * (1.0 + d) - c * b


def foam_at(x, y, t, storm=None):
    """0..1 foam mask: Jacobian squeeze (lacy crest foam) + storm whitecaps. 0 on calm water."""
    if storm is None:
        storm = _weather.storm_at(t)
    s = max(0.0, min(1.5, float(storm)))
    if s <= 0.02:
        return 0.0
    j = jacobian_at(x, y, t, s)
    j_thresh = FOAM_JACOBIAN + 0.25 * (1.0 - min(1.0, s))   # calmer water needs more squeeze
    squeeze = max(0.0, min(1.0, (j_thresh - j) / 0.30))
    z = height(x, y, t, s)
    crest = max(0.0, min(1.0, (z / FOAM_CREST_AMP - 0.55) / 1.2))
    gate = max(0.0, min(1.0, (s - 0.30) / 0.45))
    return max(0.0, min(1.0, (0.75 * squeeze + 0.65 * crest) * gate))


def sample(x, y, t, storm=None):
    """Full surface sample at rest point (x, y), time t.

    Returns dict with keys: x, y, z (displaced position), nx, ny, nz (unit normal),
    jacobian, foam (0..1), slope_x, slope_y (dZ/dx, dZ/dy on rest coords).
    """
    x = float(x)
    y = float(y)
    t = float(t)
    if storm is None:
        storm = _weather.storm_at(t)
    trs = trains(storm)
    dx_sum = dy_sum = z = 0.0
    # jacobian terms: a=dDx/dx, b=dDx/dy, c=dDy/dx, d=dDy/dy ; slopes e=dZ/dx, f=dZ/dy
    a = b = c = d = e = f = 0.0
    for tr in trs:
        k, dx, dy = tr["k"], tr["dx"], tr["dy"]
        th = k * (dx * x + dy * y) - tr["omega"] * t + tr["phase"]
        cs = math.cos(th)
        sn = math.sin(th)
        h = tr["horiz"] * cs
        dx_sum -= h * dx
        dy_sum -= h * dy
        z += tr["amp"] * sn
        st = tr["steep"] * sn
        a += st * dx * dx
        b += st * dx * dy
        c += st * dx * dy
        d += st * dy * dy
        akc = tr["amp"] * k * cs
        e += akc * dx
        f += akc * dy
    one_a, one_d = 1.0 + a, 1.0 + d
    jac = one_a * one_d - c * b
    nx = c * f - e * one_d
    ny = e * b - f * one_a
    nz = jac
    ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    s = max(0.0, min(1.5, float(storm)))
    if s <= 0.02:
        foam = 0.0
    else:
        j_thresh = FOAM_JACOBIAN + 0.25 * (1.0 - min(1.0, s))
        squeeze = max(0.0, min(1.0, (j_thresh - jac) / 0.30))
        crest = max(0.0, min(1.0, (z / FOAM_CREST_AMP - 0.55) / 1.2))
        gate = max(0.0, min(1.0, (s - 0.30) / 0.45))
        foam = max(0.0, min(1.0, (0.75 * squeeze + 0.65 * crest) * gate))
    return dict(x=x + dx_sum, y=y + dy_sum, z=z, nx=nx / ln, ny=ny / ln, nz=nz / ln,
                jacobian=jac, foam=foam, slope_x=e, slope_y=f)

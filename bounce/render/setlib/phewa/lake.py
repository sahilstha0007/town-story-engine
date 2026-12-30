"""Phewa Lake water for pokhara_town: Gerstner mesh, depth absorption, Jacobian foam, lakebed + caustics.

    lake.build(rng, lk, t=0.0)     create/replace the lake meshes+materials and register the lifelib tick

Single source of truth for waves/weather is phewa.waves / phewa.weather; the mesh displacement, vertex
foam and shader storm/time uniforms all read the same functions at the same t. No bpy at import time.

Pure helpers (unit-tested in tests/test_phewa_lake.py):
    shore_y, shore_dist, far_offsets, grid_axes, grid_coords, lod_weight, shore_atten, island_de,
    shallow_t, depth_m, absorption_alpha, foam_union, wave_field, foam_field
"""
import math
import os
import random
import sys

import numpy as np

try:
    from . import waves, weather
except ImportError:      # direct sys.path import of the phewa folder
    import waves
    import weather

_HERE = os.path.dirname(os.path.abspath(__file__))
_RENDER = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))
if _RENDER not in sys.path:
    sys.path.insert(0, _RENDER)
import lifelib  # noqa: E402

SHORE_Y = -12.0
WATER_Z = 0.02
TEMPLE = (-40.0, -95.0)
LAKE = (-9000.0, -2800.0, 9000.0, -12.0)       # x0, y0, x1, y1 (same as townplan.LAKE)
NEAR_BOX = (-340.0, -150.0, 340.0, 12.0)
SHORE_OVERHANG = 0.6                            # grid tucks 0.6 m under the wet-sand strip
NEAR_NX, NEAR_NY = 251, 78                      # dense grid: ~2.7 m x, <=2.05 m y across the widest bay
FAR_FIRST, FAR_RATIO = 30.0, 1.55               # first far cell / growth from the near box
LOD_FALLOFF = 75.0                              # displacement fades to 0 over this distance outside NEAR_BOX

# Shaped lake sides: straight beach in front of town for |x| <= SHORE_TOWN_HALF, then smooth
# cosine-blended bays (+y, water recedes inland) and rocky points (-y, land juts into the lake)
# on both sides out to SHORE_BANK_END where the forested headlands take over.
SHORE_TOWN_HALF = 180.0
SHORE_BANK_END = 680.0
SHORE_PROFILES = {
    -1: ((0.0, -12.0), (45.0, -8.0), (86.0, 7.0), (124.0, -4.0), (168.0, -46.0),
         (206.0, -22.0), (250.0, 6.0), (304.0, -16.0), (372.0, -40.0), (480.0, -34.0),
         (680.0, -24.0)),
    1: ((0.0, -12.0), (40.0, -7.0), (78.0, 5.0), (118.0, -6.0), (158.0, -42.0),
        (198.0, -20.0), (244.0, 8.0), (300.0, -12.0), (366.0, -38.0), (474.0, -32.0),
        (680.0, -22.0)),
}
LAKEBED_HALF = 600.0

SHORE_ATTEN_MIN = 0.10                          # wave amplitude factor right at the shore
SHORE_ATTEN_SPAN = 34.0                         # metres offshore to reach full amplitude
SHORE_SPAN = 48.0                               # metres offshore from full shallows to full depth
BASE_DEPTH = 0.4                                # lakebed depth at the shoreline (m)
DEEP_DROP = 2.6                                 # extra depth at the end of the shallow band (m)
ISLAND_RX, ISLAND_RY = 16.0, 14.8               # Tal Barahi waterline ellipse (drum 13.1x12.1 * 1.22)
ISLAND_SPAN = 13.0                              # metres outside the ellipse to full depth
ALPHA_MIN = 0.26                                # surface opacity at zero extra depth (calm)
ABS_K = 3.90                                    # absorption exponent per metre of extra depth (calm)
BOATS = ((-77.2, -17.5), (-72.7, -22.0), (-77.3, -27.0), (-72.8, -32.5),
         (25.5, -13.8), (-27.0, -13.6), (-16.5, -62.0), (-49.0, -76.0), (-15.0, -86.0))


# ------------------------------------------------------------------ pure helpers (no bpy)


def _hex(h, a=1.0):
    """sRGB hex -> linear RGBA (same conversion as sets.hexcol, kept import-free)."""
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
    return (c[0], c[1], c[2], a)


def _smoothstep(edge0, edge1, x):
    x = np.asarray(x, dtype=np.float64)
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def far_offsets(span, first=FAR_FIRST, ratio=FAR_RATIO):
    """Cumulative far-grid distances from the near-box edge out to `span` (strictly increasing, last == span)."""
    span = float(span)
    if span <= 0.0:
        return []
    out = []
    acc = 0.0
    inc = float(first)
    while acc < span:
        acc = min(span, acc + inc)
        out.append(acc)
        inc *= ratio
    return out


def shore_y(x):
    """Shaped shoreline y(x): SHORE_Y along town, then cosine-blended bays/points out to SHORE_BANK_END."""
    xa = np.asarray(x, dtype=np.float64)
    flat = np.atleast_1d(xa).ravel()
    out = np.full(flat.shape, SHORE_Y, dtype=np.float64)
    side = np.where(flat < 0.0, -1, 1)
    u = np.maximum(np.abs(flat) - SHORE_TOWN_HALF, 0.0)
    for s, prof in SHORE_PROFILES.items():
        mask = (side == s) & (u > 0.0)
        if not np.any(mask):
            continue
        us = np.array([p[0] for p in prof], dtype=np.float64)
        ys = np.array([p[1] for p in prof], dtype=np.float64)
        um = np.minimum(u[mask], us[-1])
        k = np.clip(np.searchsorted(us, um, side="right") - 1, 0, len(us) - 2)
        frac = (um - us[k]) / (us[k + 1] - us[k])
        w = 0.5 - 0.5 * np.cos(np.pi * frac)
        out[mask] = ys[k] + (ys[k + 1] - ys[k]) * w
    res = out.reshape(xa.shape)
    return float(res) if xa.ndim == 0 else res


def shore_dist(x, y):
    """Signed offshore distance (m) from the shaped shoreline: 0 at the waterline, >0 in the lake."""
    return shore_y(x) - np.asarray(y, dtype=np.float64)


def grid_axes():
    """(xs, far_y, near_s): dense x axis, fixed far-row y south of NEAR_BOX, near-row fractions 0..1."""
    x0, y0, x1, _y1 = NEAR_BOX
    near_x = np.linspace(x0, x1, NEAR_NX)
    right = far_offsets(LAKE[2] - x1, FAR_FIRST, FAR_RATIO)
    left = far_offsets(x0 - LAKE[0], FAR_FIRST, FAR_RATIO)
    down = far_offsets(y0 - LAKE[1], FAR_FIRST, FAR_RATIO)
    xs = np.concatenate([x0 - np.asarray(left[::-1]), near_x, x1 + np.asarray(right)])
    far_y = y0 - np.asarray(down[::-1])
    near_s = np.linspace(0.0, 1.0, NEAR_NY)
    return xs, far_y, near_s


def grid_coords():
    """(X, Y) 2-D rest coords: near rows run from NEAR_BOX y0 to shore_y(x)+SHORE_OVERHANG."""
    xs, far_y, near_s = grid_axes()
    top = shore_y(xs) + SHORE_OVERHANG
    y_rows = np.vstack([np.repeat(far_y[:, None], len(xs), axis=1),
                        NEAR_BOX[1] + (top[None, :] - NEAR_BOX[1]) * near_s[1:, None]])
    X = np.repeat(xs[None, :], y_rows.shape[0], axis=0)
    return X, y_rows


def lod_weight(x, y):
    """1 inside NEAR_BOX, smoothly 0 at/after LOD_FALLOFF metres outside it (displacement amplitude weight)."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    x0, y0, x1, y1 = NEAR_BOX
    dx = np.maximum(np.maximum(x0 - x, x - x1), 0.0)
    dy = np.maximum(np.maximum(y0 - y, y - y1), 0.0)
    d = np.hypot(dx, dy)
    return 1.0 - _smoothstep(0.0, LOD_FALLOFF, d)


def shore_atten(sn):
    """Wave damping by offshore distance sn (m): SHORE_ATTEN_MIN at the waterline, 1 at SHORE_ATTEN_SPAN."""
    sn = np.asarray(sn, dtype=np.float64)
    t = _smoothstep(0.0, SHORE_ATTEN_SPAN, sn)
    return SHORE_ATTEN_MIN + (1.0 - SHORE_ATTEN_MIN) * t


def island_de(x, y):
    """Approximate signed distance (m) outside the Tal Barahi waterline ellipse; <= 0 inside."""
    dx = (np.asarray(x, dtype=np.float64) - TEMPLE[0]) / ISLAND_RX
    dy = (np.asarray(y, dtype=np.float64) - TEMPLE[1]) / ISLAND_RY
    r = np.hypot(dx, dy)
    return (r - 1.0) * 0.5 * (ISLAND_RX + ISLAND_RY)


def shallow_t(x, y):
    """Shallows weight 0..1: 1 at the shore and island edge, falling to 0 over the shallow bands."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    ts = 1.0 - _smoothstep(0.0, SHORE_SPAN, shore_dist(x, y))
    ti = 1.0 - _smoothstep(0.0, ISLAND_SPAN, island_de(x, y))
    return np.maximum(ts, ti)


def depth_m(x, y):
    """Lakebed depth below the water surface (m): BASE_DEPTH at shore/island -> BASE_DEPTH+DEEP_DROP deep."""
    return BASE_DEPTH + DEEP_DROP * (1.0 - shallow_t(x, y))


def absorption_alpha(depth, storm=0.0):
    """Surface opacity 0..1 from Beer-Lambert absorption over the depth BEYOND BASE_DEPTH.

    alpha = 1 - (1 - a0) * exp(-K * dt), a0 = ALPHA_MIN + 0.22*storm, K = ABS_K - 1.4*storm, dt >= 0.
    """
    s = max(0.0, min(1.0, float(storm)))
    a0 = ALPHA_MIN + 0.22 * s
    k = ABS_K - 1.4 * s
    dt = np.maximum(np.asarray(depth, dtype=np.float64) - BASE_DEPTH, 0.0)
    return 1.0 - (1.0 - a0) * np.exp(-k * dt)


def foam_union(*masks):
    """Union of 0..1 foam masks: 1 - prod(1 - m)."""
    out = np.zeros_like(np.asarray(masks[0], dtype=np.float64))
    for m in masks:
        out = 1.0 - (1.0 - out) * (1.0 - np.clip(np.asarray(m, dtype=np.float64), 0.0, 1.0))
    return out


def wave_field(x, y, t, storm=None):
    """Vectorised `waves.sample` over arrays of rest points (x, y) at time t and weather storm.

    Returns dict of arrays: x, y, z (displaced position), nx, ny, nz (unit normal), jacobian, foam,
    slope_x, slope_y - identical maths to phewa.waves.sample.
    """
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    t = float(t)
    s = weather.storm_at(t) if storm is None else storm
    s = max(0.0, min(1.5, float(s)))
    trs = waves.trains(s)
    dx_sum = np.zeros(np.broadcast(x, y).shape, dtype=np.float64)
    dy_sum = np.zeros_like(dx_sum)
    z = np.zeros_like(dx_sum)
    a = np.zeros_like(dx_sum)
    b = np.zeros_like(dx_sum)
    c = np.zeros_like(dx_sum)
    d = np.zeros_like(dx_sum)
    e = np.zeros_like(dx_sum)
    f = np.zeros_like(dx_sum)
    for tr in trs:
        k, dx, dy = tr["k"], tr["dx"], tr["dy"]
        th = k * (dx * x + dy * y) - tr["omega"] * t + tr["phase"]
        cs = np.cos(th)
        sn = np.sin(th)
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
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    ln = np.where(ln > 0.0, ln, 1.0)
    j_thresh = waves.FOAM_JACOBIAN + 0.25 * (1.0 - min(1.0, s))
    squeeze = np.clip((j_thresh - jac) / 0.30, 0.0, 1.0)
    crest = np.clip((z / waves.FOAM_CREST_AMP - 0.55) / 1.2, 0.0, 1.0)
    gate = np.clip((s - 0.30) / 0.45, 0.0, 1.0)
    foam = np.clip((0.75 * squeeze + 0.65 * crest) * gate, 0.0, 1.0)
    if s <= 0.02:
        foam = np.zeros_like(foam)
    return dict(x=x + dx_sum, y=y + dy_sum, z=z, nx=nx / ln, ny=ny / ln, nz=nz / ln,
                jacobian=jac, foam=foam, slope_x=e, slope_y=f)


def foam_field(x, y, t, storm=None):
    """Vectorised `waves.foam_at` over arrays of rest points (same Jacobian + crest + storm gate maths)."""
    return wave_field(x, y, t, storm=storm)["foam"]


# ------------------------------------------------------------------ Blender side (bpy imported lazily)

_STATE = {}
_OUR_OBJECTS = ("phewa_water", "phewa_lakebed", "phewa_lake_rocks")
_OUR_MATERIALS = ("phewa_water", "phewa_lakebed", "phewa_lake_rock")
_LEGACY_PREFIXES = ("town_glint",)
_LEGACY_NAMES = ("town_lake", "town_shore_foam")
_LEGACY_MATERIALS = ("town_lake", "town_shore_foam", "town_glint")


def _clear_ours():
    import bpy
    for name in _OUR_OBJECTS:
        ob = bpy.data.objects.get(name)
        if ob is None:
            continue
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if isinstance(data, bpy.types.Mesh) and data.users == 0:
            bpy.data.meshes.remove(data)
    for name in _OUR_MATERIALS:
        mat = bpy.data.materials.get(name)
        if mat is not None and mat.users == 0:
            bpy.data.materials.remove(mat)


def _sweep_legacy():
    """Remove the flat legacy lake, its shore-foam card and the sun-glitter cards (and their materials)."""
    import bpy
    names = [ob.name for ob in bpy.data.objects
             if ob.name in _LEGACY_NAMES or ob.name.startswith(_LEGACY_PREFIXES)]
    for name in names:
        ob = bpy.data.objects.get(name)
        if ob is None:
            continue
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if isinstance(data, bpy.types.Mesh) and data.users == 0:
            bpy.data.meshes.remove(data)
    for name in _LEGACY_MATERIALS:
        mat = bpy.data.materials.get(name)
        if mat is not None and mat.users == 0:
            bpy.data.materials.remove(mat)


class _Graph:
    """Tiny helper over a Blender node tree so the material graphs below stay readable."""

    def __init__(self, nt):
        self.nt = nt
        self.L = nt.links.new

    def feed(self, sock, v):
        if isinstance(v, str):
            sock.default_value = _hex(v)
        elif isinstance(v, (tuple, list)):
            sock.default_value = tuple(v) if len(v) == 4 else (v[0], v[1], v[2], 1.0)
        elif isinstance(v, (int, float)):
            sock.default_value = float(v)
        else:
            self.L(v, sock)

    def feed_vec(self, sock, v, z=0.0):
        if isinstance(v, str):
            sock.default_value = _hex(v)[:3]
        elif isinstance(v, (tuple, list)):
            sock.default_value = (v[0], v[1], v[2]) if len(v) >= 3 else (v[0], v[1], z)
        elif isinstance(v, (int, float)):
            sock.default_value = (float(v), float(v), float(v))
        else:
            self.L(v, sock)

    def math(self, op, a, b=None, clamp=False):
        n = self.nt.nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        self.feed(n.inputs[0], a)
        if b is not None:
            self.feed(n.inputs[1], b)
        return n.outputs[0]

    def vmath(self, op, a, b=None, scale=None):
        n = self.nt.nodes.new("ShaderNodeVectorMath")
        n.operation = op
        self.feed_vec(n.inputs[0], a)
        if b is not None:
            self.feed_vec(n.inputs[1], b)
        if scale is not None:
            self.feed(n.inputs["Scale"], scale)
        if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE"):
            return n.outputs["Value"]
        return n.outputs["Vector"]

    def vscale(self, a, s):
        return self.vmath("SCALE", a, scale=s)

    def vadd(self, a, b):
        return self.vmath("ADD", a, b)

    def mixc(self, fac, a, b, blend="MIX"):
        n = self.nt.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = blend
        n.clamp_factor = True
        self.feed(n.inputs[0], fac)
        self.feed(n.inputs[6], a)
        self.feed(n.inputs[7], b)
        return n.outputs[2]

    def mixf(self, fac, a, b):
        n = self.nt.nodes.new("ShaderNodeMix")
        n.data_type = "FLOAT"
        n.clamp_factor = True
        self.feed(n.inputs[0], fac)
        self.feed(n.inputs[2], a)
        self.feed(n.inputs[3], b)
        return n.outputs[0]

    def maprange(self, v, fmin, fmax, tmin, tmax, interp="SMOOTHSTEP"):
        n = self.nt.nodes.new("ShaderNodeMapRange")
        n.interpolation_type = interp
        n.clamp = True
        self.feed(n.inputs["Value"], v)
        n.inputs["From Min"].default_value = float(fmin)
        n.inputs["From Max"].default_value = float(fmax)
        n.inputs["To Min"].default_value = float(tmin)
        n.inputs["To Max"].default_value = float(tmax)
        return n.outputs["Result"]

    def vec3(self, x, y=0.0, z=0.0):
        if all(isinstance(v, (int, float)) for v in (x, y, z)):
            return (float(x), float(y), float(z))
        n = self.nt.nodes.new("ShaderNodeCombineXYZ")
        self.feed(n.inputs["X"], x)
        self.feed(n.inputs["Y"], y)
        self.feed(n.inputs["Z"], z)
        return n.outputs["Vector"]

    def mapping(self, vec, loc=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), rot=(0.0, 0.0, 0.0)):
        n = self.nt.nodes.new("ShaderNodeMapping")
        self.L(vec, n.inputs["Vector"])
        self.feed_vec(n.inputs["Location"], self.vec3(*loc))
        self.feed_vec(n.inputs["Scale"], self.vec3(*scale))
        self.feed_vec(n.inputs["Rotation"], self.vec3(*rot))
        return n.outputs["Vector"]

    def noise(self, vec, scale=1.0, detail=2.0, rough=0.5, distortion=0.0, lacunarity=2.0):
        n = self.nt.nodes.new("ShaderNodeTexNoise")
        n.noise_dimensions = "3D"
        self.L(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = float(scale)
        n.inputs["Detail"].default_value = float(detail)
        n.inputs["Roughness"].default_value = float(rough)
        n.inputs["Lacunarity"].default_value = float(lacunarity)
        n.inputs["Distortion"].default_value = float(distortion)
        return n.outputs["Fac"]

    def noise_color(self, vec, scale=1.0, detail=2.0, rough=0.5):
        n = self.nt.nodes.new("ShaderNodeTexNoise")
        n.noise_dimensions = "3D"
        self.L(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = float(scale)
        n.inputs["Detail"].default_value = float(detail)
        n.inputs["Roughness"].default_value = float(rough)
        return n.outputs["Color"]

    def voronoi_edge(self, vec, scale=1.0, randomness=1.0):
        n = self.nt.nodes.new("ShaderNodeTexVoronoi")
        n.voronoi_dimensions = "3D"
        n.feature = "DISTANCE_TO_EDGE"
        n.distance = "EUCLIDEAN"
        self.L(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = float(scale)
        n.inputs["Randomness"].default_value = float(randomness)
        return n.outputs["Distance"]

    def value(self, name, initial):
        n = self.nt.nodes.new("ShaderNodeValue")
        n.name = name
        n.label = name
        n.outputs[0].default_value = float(initial)
        return n


def _set_input(node, name, value):
    if name in node.inputs:
        node.inputs[name].default_value = value


def _build_water_material(t):
    """Blended Principled water: Fresnel sky/far-shore/temple glow, sun glitter, lacy foam, absorption alpha."""
    import bpy
    m = bpy.data.materials.new("phewa_water")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    G = _Graph(nt)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    G.L(bsdf.outputs[0], out.inputs["Surface"])
    tval = G.value("Time", t)
    sval = G.value("Storm", weather.storm_at(t))
    time, storm = tval.outputs[0], sval.outputs[0]

    geo = nt.nodes.new("ShaderNodeNewGeometry")
    pos = geo.outputs["Position"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    G.L(pos, sep.inputs[0])
    px, py = sep.outputs["X"], sep.outputs["Y"]
    sepn = nt.nodes.new("ShaderNodeSeparateXYZ")
    G.L(geo.outputs["Normal"], sepn.inputs[0])

    def tm(k):
        return G.math("MULTIPLY", time, k)

    # ---- shallow weight from shaped shore (vertex attr = offshore metres) + island ----
    asn = nt.nodes.new("ShaderNodeAttribute")
    asn.attribute_name = "shore"
    sn = asn.outputs["Fac"]
    deep_sh = G.maprange(sn, 0.0, SHORE_SPAN, 0.0, 1.0)
    sh_shore = G.math("SUBTRACT", 1.0, deep_sh)
    qx = G.math("MULTIPLY", G.math("SUBTRACT", px, TEMPLE[0]), 1.0 / ISLAND_RX)
    qy = G.math("MULTIPLY", G.math("SUBTRACT", py, TEMPLE[1]), 1.0 / ISLAND_RY)
    r_iso = G.math("SQRT", G.math("ADD", G.math("MULTIPLY", qx, qx), G.math("MULTIPLY", qy, qy)))
    r_deep = 1.0 + ISLAND_SPAN / (0.5 * (ISLAND_RX + ISLAND_RY))
    sh_isl = G.math("SUBTRACT", 1.0, G.maprange(r_iso, 1.0, r_deep, 0.0, 1.0))
    sh = G.math("MAXIMUM", sh_shore, sh_isl)
    deep_f = G.math("SUBTRACT", 1.0, sh)

    # ---- shared noise masks ----
    ncol = G.noise(pos, scale=0.035, detail=3.0, rough=0.55)
    nfine = G.noise(G.mapping(pos, loc=(tm(0.06), tm(-0.05), 0.0), scale=(0.9, 0.9, 1.0)),
                    scale=1.0, detail=3.0, rough=0.55)
    ve = G.voronoi_edge(G.mapping(pos, loc=(tm(0.04), tm(-0.03), 0.0)), scale=0.75)
    lace = G.maprange(ve, 0.015, 0.12, 1.0, 0.0)
    fine_break = G.maprange(nfine, 0.30, 0.62, 0.22, 1.0)

    # ---- base colour: shallow turquoise -> deep blue; cold dark storm water ----
    c = G.mixc(G.maprange(sh, 0.08, 0.34, 0.0, 1.0), "#062b44", "#0d566f")
    c = G.mixc(G.maprange(sh, 0.34, 0.72, 0.0, 1.0), c, "#1f9aa0")
    c = G.mixc(G.maprange(sh, 0.72, 1.0, 0.0, 1.0), c, "#5fc9b6")
    c = G.mixc(G.maprange(ncol, 0.40, 0.65, 0.0, 0.30), c, "#2a8f8f")
    c_storm = G.mixc(sh, "#16262f", "#334e5a")
    c_final = G.mixc(storm, c, c_storm)
    G.L(c_final, bsdf.inputs["Base Color"])

    # ---- Principled: water IOR, low storm-roughened roughness, scrolled ripple bump ----
    _set_input(bsdf, "IOR", 1.333)
    _set_input(bsdf, "Metallic", 0.0)
    _set_input(bsdf, "Specular IOR Level", 0.62)

    def scroll_noise(sx, sy, scale, detail, rough, vx, vy):
        mp = G.mapping(pos, loc=(tm(vx), tm(vy), 0.0), scale=(sx, sy, 1.0))
        return G.noise(mp, scale=scale, detail=detail, rough=rough)

    h1 = scroll_noise(0.40, 1.0, 0.55, 3.0, 0.55, 0.05, -0.10)
    h2 = scroll_noise(1.0, 0.45, 1.70, 2.0, 0.52, 0.14, -0.08)
    h3 = scroll_noise(1.0, 1.0, 5.50, 2.0, 0.60, -0.24, 0.15)
    hsum = G.math("ADD", G.math("ADD", h1, h2), h3)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.22
    G.feed(bump.inputs["Strength"], G.mixf(storm, 0.20, 0.40))
    G.L(hsum, bump.inputs["Height"])
    G.L(bump.outputs["Normal"], bsdf.inputs["Normal"])
    r_base = G.maprange(storm, 0.0, 1.0, 0.055, 0.135)
    r_var = G.maprange(ncol, 0.30, 0.70, -0.018, 0.018)
    G.L(G.math("MAXIMUM", G.math("ADD", r_base, r_var), 0.02), bsdf.inputs["Roughness"])

    # ---- sky / far-shore / temple reflection glow with vertical streaks + Fresnel ----
    w_far = G.math("POWER", G.maprange(py, -70.0, -700.0, 0.0, 1.0), 1.15)
    w_shore = G.maprange(py, -340.0, -700.0, 0.0, 1.0)

    def streak(sx, sy, scale, detail, loc):
        mp = G.mapping(pos, loc=loc, scale=(sx, sy, 1.0))
        fac = G.noise(mp, scale=scale, detail=detail, rough=0.56)
        return G.maprange(fac, 0.32, 0.70, 0.55, 1.30)

    sv = streak(0.24, 0.013, 1.0, 3.0, (tm(0.015), tm(0.010), 0.0))
    sv2 = streak(0.09, 0.045, 1.6, 2.0, (tm(-0.018), 0.0, 0.0))
    sh_band = nt.nodes.new("ShaderNodeTexNoise")
    sh_band.noise_dimensions = "3D"
    G.L(G.mapping(pos, loc=(0.0, tm(0.020), 0.0), scale=(0.020, 0.55, 1.0)), sh_band.inputs["Vector"])
    sh_band.inputs["Scale"].default_value = 1.0
    sh_band.inputs["Detail"].default_value = 2.0
    sh_band.inputs["Roughness"].default_value = 0.56
    shf = G.maprange(sh_band.outputs["Fac"], 0.32, 0.70, 0.72, 1.16)
    tex = G.math("MULTIPLY", G.math("MULTIPLY", sv, sv2), shf)
    tex_soft = G.maprange(tex, 0.55, 1.45, 0.62, 1.22)

    sky = G.mixc(w_far, "#27466b", "#8fa9c6")
    sky = G.mixc(G.math("MULTIPLY", w_shore, 0.78), sky, "#e2b0a8")
    dx_t = G.math("ABSOLUTE", G.math("SUBTRACT", px, TEMPLE[0]))
    w_ty = G.math("MULTIPLY", G.maprange(py, -12.0, -78.0, 0.0, 1.0),
                  G.maprange(py, -230.0, -120.0, 0.0, 1.0))
    w_t = G.math("MULTIPLY", G.maprange(dx_t, 46.0, 4.0, 0.0, 1.0), w_ty)
    sky = G.mixc(G.math("MULTIPLY", w_t, 0.62), sky, "#e0a08e")
    sky = G.mixc(storm, sky, "#7b8794")
    ndotv = G.vmath("DOT_PRODUCT", geo.outputs["Normal"], geo.outputs["Incoming"])
    fres = G.math("SUBTRACT", 1.0, G.math("POWER", G.math("MAXIMUM", ndotv, 0.0), 3.0))
    fres_mix = G.maprange(fres, 0.0, 1.0, 0.40, 1.0, interp="LINEAR")
    str_sky = G.math("MULTIPLY", w_far, G.math("MULTIPLY", tex_soft, 0.14))
    str_shore = G.math("MULTIPLY", G.maprange(py, -390.0, -700.0, 0.0, 1.0),
                       G.math("MULTIPLY", tex, 0.26))
    str_t = G.math("MULTIPLY", w_t, G.math("MULTIPLY", G.maprange(sv, 0.55, 1.30, 0.40, 1.25), 0.40))
    s_tot = G.math("ADD", 0.045, G.math("ADD", G.math("ADD", str_sky, str_shore), str_t))
    s_tot = G.math("MULTIPLY", G.math("MULTIPLY", s_tot, fres_mix), G.mixf(storm, 1.0, 0.50))
    sky_emit = G.vscale(sky, s_tot)

    # ---- sun glitter path (west corridor + weaker east patch), sparkle noise scrolling in time ----
    gx1 = G.maprange(G.math("ABSOLUTE", G.math("ADD", px, 380.0)), 380.0, 30.0, 0.0, 1.0)
    gx2 = G.math("MULTIPLY", 0.45, G.maprange(G.math("ABSOLUTE", G.math("SUBTRACT", px, 120.0)),
                                              260.0, 20.0, 0.0, 1.0))
    gx = G.math("MAXIMUM", gx1, gx2)
    gy = G.math("MULTIPLY", G.maprange(py, -90.0, -140.0, 0.0, 1.0),
                G.maprange(py, -430.0, -240.0, 0.0, 1.0))
    sp1 = G.noise(G.mapping(pos, loc=(tm(0.22), tm(-0.05), 0.0), scale=(0.50, 0.045, 1.0)),
                  scale=1.0, detail=2.0, rough=0.60)
    sp1 = G.math("POWER", G.maprange(sp1, 0.52, 0.72, 0.0, 1.0), 1.6)
    sp2 = G.noise(G.mapping(pos, loc=(tm(-0.31), tm(0.08), 0.0), scale=(0.95, 0.16, 1.0)),
                  scale=1.0, detail=1.5, rough=0.55)
    sp2 = G.maprange(sp2, 0.58, 0.74, 0.0, 0.65)
    glint = G.math("MULTIPLY", G.math("MULTIPLY", gx, gy), G.math("ADD", sp1, sp2), clamp=True)
    g_str = G.math("MULTIPLY", G.math("MULTIPLY", glint, 1.20), G.mixf(storm, 1.0, 0.12))
    glit_emit = G.vscale("#ffd08a", g_str)

    # ---- foam: exact wave Jacobian/crest attr + subtle swell hint, lacy breakup, shore/island/boat rings ----
    af = nt.nodes.new("ShaderNodeAttribute")
    af.attribute_name = "foam"
    asw = nt.nodes.new("ShaderNodeAttribute")
    asw.attribute_name = "swell"
    attr_foam = af.outputs["Fac"]
    attr_swell = asw.outputs["Fac"]
    swell_hint = G.math("MULTIPLY", G.maprange(attr_swell, 0.08, 0.32, 0.0, 1.0),
                        G.maprange(storm, 0.16, 0.42, 0.0, 1.0))
    wc_raw = G.math("MINIMUM", 1.0, G.math("ADD", attr_foam, G.math("MULTIPLY", swell_hint, 0.42)))
    lacy = G.math("ADD", 0.35, G.math("MULTIPLY", lace, 0.65))
    wc = G.math("MULTIPLY", G.math("MULTIPLY", wc_raw, lacy), fine_break, clamp=True)

    # shore wash bands (in offshore-distance sn so they follow the curved bays/points)
    nw = G.noise(G.mapping(pos, scale=(0.07, 0.35, 1.0)), scale=1.0, detail=2.0, rough=0.50)
    sy1 = G.math("ADD", 0.95, G.math("MULTIPLY", G.math("SUBTRACT", nw, 0.5), 0.70))
    dy1 = G.math("SUBTRACT", sn, sy1)
    band1 = G.math("EXPONENT", G.math("MULTIPLY", G.math("MULTIPLY", dy1, dy1), -1.0 / (2.0 * 0.11 * 0.11)))
    nw2 = G.noise(G.mapping(pos, scale=(0.11, 0.50, 1.0)), scale=1.0, detail=2.0, rough=0.50)
    sy2 = G.math("ADD", 1.75, G.math("MULTIPLY", G.math("SUBTRACT", nw2, 0.5), 0.90))
    dy2 = G.math("SUBTRACT", sn, sy2)
    band2 = G.math("EXPONENT", G.math("MULTIPLY", G.math("MULTIPLY", dy2, dy2), -1.0 / (2.0 * 0.05 * 0.05)))
    shore_b = G.math("ADD", G.math("MULTIPLY", band1, 0.90), G.math("MULTIPLY", band2, 0.55))
    shore_foam = G.math("MULTIPLY", shore_b, G.maprange(nfine, 0.30, 0.62, 0.20, 1.0), clamp=True)

    # island waterline ring
    nf_isl = G.noise(G.mapping(pos, scale=(0.18, 0.18, 1.0)), scale=1.0, detail=2.0, rough=0.50)
    r_wob = G.math("ADD", 1.012, G.math("MULTIPLY", G.math("SUBTRACT", nf_isl, 0.5), 0.022))
    dr = G.math("SUBTRACT", r_iso, r_wob)
    isl_band = G.math("EXPONENT", G.math("MULTIPLY", G.math("MULTIPLY", dr, dr), -1.0 / (2.0 * 0.008 * 0.008)))
    isl_foam = G.math("MULTIPLY", G.math("MULTIPLY", isl_band, fine_break), 0.95, clamp=True)

    # boat waterline ellipses (9 boats; long axis along world y matches the moored yaws)
    boat_keep = 1.0
    for bx, by in BOATS:
        bqx = G.math("MULTIPLY", G.math("SUBTRACT", px, bx), 1.0 / 0.95)
        bqy = G.math("MULTIPLY", G.math("SUBTRACT", py, by), 1.0 / 1.90)
        br = G.math("SQRT", G.math("ADD", G.math("MULTIPLY", bqx, bqx), G.math("MULTIPLY", bqy, bqy)))
        dbr = G.math("ABSOLUTE", G.math("SUBTRACT", br, 1.0))
        ring = G.maprange(dbr, 0.32, 0.02, 0.0, 0.85)
        boat_keep = G.math("MULTIPLY", boat_keep, G.math("SUBTRACT", 1.0, ring))
    boat_foam = G.math("SUBTRACT", 1.0, boat_keep)

    st_keep = G.math("MULTIPLY", G.math("SUBTRACT", 1.0, shore_foam),
                     G.math("MULTIPLY", G.math("SUBTRACT", 1.0, isl_foam),
                            G.math("SUBTRACT", 1.0, boat_foam)))
    static_foam = G.math("SUBTRACT", 1.0, st_keep)
    static_foam = G.math("MULTIPLY", G.math("MULTIPLY", static_foam, lacy), fine_break, clamp=True)
    foam_mask = G.math("SUBTRACT", 1.0, G.math("MULTIPLY", G.math("SUBTRACT", 1.0, wc),
                                               G.math("SUBTRACT", 1.0, static_foam)), clamp=True)
    foam_col = G.mixc(storm, "#dcebe9", "#f2f7f7")
    foam_str = G.math("MULTIPLY", foam_mask, G.mixf(storm, 0.42, 0.85))
    foam_emit = G.vscale(foam_col, foam_str)

    # ---- shallow caustic shimmer seen on/through the surface ----
    cve = G.voronoi_edge(G.mapping(pos, loc=(tm(0.09), tm(0.06), 0.0)), scale=0.62)
    caus = G.maprange(cve, 0.0, 0.11, 1.0, 0.0)
    c_str = G.math("MULTIPLY", G.math("MULTIPLY", caus, sh), G.mixf(storm, 0.14, 0.03))
    caus_emit = G.vscale("#9fe8d8", c_str)

    # ---- depth absorption alpha, opaque on foam ----
    alpha0 = G.math("ADD", ALPHA_MIN, G.math("MULTIPLY", 0.22, storm))
    k_abs = G.math("SUBTRACT", ABS_K, G.math("MULTIPLY", 1.4, storm))
    dt = G.math("MULTIPLY", DEEP_DROP, deep_f)
    eg = G.math("EXPONENT", G.math("MULTIPLY", G.math("MULTIPLY", k_abs, dt), -1.0))
    ab = G.math("SUBTRACT", 1.0, G.math("MULTIPLY", G.math("SUBTRACT", 1.0, alpha0), eg))
    alpha = G.math("MAXIMUM", G.math("MAXIMUM", ab, G.math("MULTIPLY", foam_mask, 1.15)), 0.0, clamp=True)
    G.L(alpha, bsdf.inputs["Alpha"])

    em = G.vadd(G.vadd(G.vadd(sky_emit, glit_emit), foam_emit), caus_emit)
    G.L(em, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.0
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    m.use_backface_culling = False
    m["no_haze"] = True
    m.diffuse_color = _hex("#1f6f7e")
    return m, [("time", tval), ("storm", sval)]


def _build_lakebed_material(t):
    """Opaque sand + weed patches with animated Voronoi-edge caustics in the shallows."""
    import bpy
    m = bpy.data.materials.new("phewa_lakebed")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    G = _Graph(nt)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    G.L(bsdf.outputs[0], out.inputs["Surface"])
    tval = G.value("Time", t)
    sval = G.value("Storm", weather.storm_at(t))
    time, storm = tval.outputs[0], sval.outputs[0]

    geo = nt.nodes.new("ShaderNodeNewGeometry")
    pos = geo.outputs["Position"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    G.L(pos, sep.inputs[0])
    px, py = sep.outputs["X"], sep.outputs["Y"]

    asn = nt.nodes.new("ShaderNodeAttribute")
    asn.attribute_name = "shore"
    deep_sh = G.maprange(asn.outputs["Fac"], 6.0, 48.0, 0.0, 1.0)
    qx = G.math("MULTIPLY", G.math("SUBTRACT", px, TEMPLE[0]), 1.0 / ISLAND_RX)
    qy = G.math("MULTIPLY", G.math("SUBTRACT", py, TEMPLE[1]), 1.0 / ISLAND_RY)
    r_iso = G.math("SQRT", G.math("ADD", G.math("MULTIPLY", qx, qx), G.math("MULTIPLY", qy, qy)))
    r_deep = 1.0 + ISLAND_SPAN / (0.5 * (ISLAND_RX + ISLAND_RY))
    deep_isl = G.maprange(r_iso, 1.0, r_deep, 0.0, 1.0)
    deep_f = G.math("MAXIMUM", deep_sh, deep_isl)
    sh = G.math("SUBTRACT", 1.0, deep_f)

    n1 = G.noise(pos, scale=0.22, detail=4.0, rough=0.60)
    sand = G.mixc(G.maprange(n1, 0.35, 0.65, 0.0, 1.0), "#b7a37c", "#d6c59c")
    n2 = G.noise(pos, scale=0.085, detail=3.0, rough=0.55)
    weed = G.math("MULTIPLY", G.maprange(n2, 0.56, 0.68, 0.0, 0.78),
                  G.maprange(deep_f, 0.25, 0.80, 0.0, 1.0))
    col = G.mixc(weed, sand, "#22382a")
    col = G.mixc(G.math("MULTIPLY", storm, 0.45), col, "#596968")
    G.L(col, bsdf.inputs["Base Color"])
    _set_input(bsdf, "Metallic", 0.0)
    _set_input(bsdf, "Roughness", 0.86)
    _set_input(bsdf, "Specular IOR Level", 0.30)

    # warped Voronoi edges: two scales drifting at different speeds read as living caustics
    wn = G.noise_color(pos, scale=0.33, detail=2.0, rough=0.55)
    warp = G.vscale(G.vmath("SUBTRACT", wn, (0.5, 0.5, 0.5)), 1.6)
    wpos = G.vadd(pos, warp)

    def tm(k):
        return G.math("MULTIPLY", time, k)

    c1 = G.voronoi_edge(G.mapping(wpos, loc=(tm(0.085), tm(0.055), 0.0)), scale=0.52)
    line1 = G.maprange(c1, 0.0, 0.095, 1.0, 0.0)
    c2 = G.voronoi_edge(G.mapping(wpos, loc=(tm(-0.12), tm(0.09), 0.0)), scale=1.15)
    line2 = G.maprange(c2, 0.0, 0.070, 1.0, 0.0)
    caus = G.math("MINIMUM", 1.0, G.math("ADD", line1, G.math("MULTIPLY", line2, 0.55)))
    caus = G.math("POWER", caus, 1.35)
    caus = G.math("MULTIPLY", G.math("MULTIPLY", caus, G.math("ADD", 0.20, G.math("MULTIPLY", sh, 0.80))),
                  G.mixf(storm, 1.0, 0.35))
    ccol = G.mixc(storm, "#b6efe0", "#9fb9bf")
    cstr = G.math("MULTIPLY", caus, G.mixf(storm, 0.85, 0.25))
    G.L(G.vscale(ccol, cstr), bsdf.inputs["Emission Color"])
    _set_input(bsdf, "Emission Strength", 1.0)
    m["no_haze"] = True
    return m, [("time", tval), ("storm", sval)]


def _build_rock_material():
    import bpy
    m = bpy.data.materials.new("phewa_lake_rock")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    G = _Graph(nt)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    G.L(bsdf.outputs[0], out.inputs["Surface"])
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    n1 = G.noise(pos, scale=1.6, detail=4.0, rough=0.60)
    col = G.mixc(G.maprange(n1, 0.32, 0.68, 0.0, 1.0), "#2b2924", "#4d4538")
    G.L(col, bsdf.inputs["Base Color"])
    _set_input(bsdf, "Metallic", 0.0)
    G.L(G.maprange(n1, 0.30, 0.70, 0.32, 0.62), bsdf.inputs["Roughness"])
    _set_input(bsdf, "Specular IOR Level", 0.50)
    nb = G.noise(pos, scale=4.5, detail=3.0, rough=0.60)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.30
    bump.inputs["Distance"].default_value = 0.12
    G.L(nb, bump.inputs["Height"])
    G.L(bump.outputs["Normal"], bsdf.inputs["Normal"])
    m["no_haze"] = True
    m.diffuse_color = _hex("#3a352d")
    return m


def _make_water_object(mat):
    import bpy
    X, Y = grid_coords()
    ny, nx = X.shape
    Z = np.full_like(X, WATER_Z)
    verts = np.stack([X, Y, Z], axis=-1).reshape(-1, 3)
    idx = np.arange(ny * nx).reshape(ny, nx)
    faces = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], axis=-1).reshape(-1, 4)
    me = bpy.data.meshes.new("phewa_water")
    me.from_pydata(verts.tolist(), [], faces.tolist())
    me.update()
    me.attributes.new("foam", "FLOAT", "POINT")
    me.attributes.new("swell", "FLOAT", "POINT")
    me.attributes.new("shore", "FLOAT", "POINT").data.foreach_set(
        "value", shore_dist(X, Y).ravel().astype(np.float32))
    me.materials.append(mat)
    ob = bpy.data.objects.new("phewa_water", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.visible_shadow = False
    return ob, me, X.ravel(), Y.ravel()


def _make_lakebed_object(mat):
    import bpy
    n_bed = int(round(2.0 * LAKEBED_HALF / 3.0)) + 1
    xs = np.linspace(-LAKEBED_HALF, LAKEBED_HALF, n_bed)
    ys = np.linspace(-64.0, float(np.max(shore_y(xs))) + 1.0, 23)
    X, Y = np.meshgrid(xs, ys)
    Z = WATER_Z - depth_m(X, Y) - 0.04
    q = np.hypot((X - TEMPLE[0]) / ISLAND_RX, (Y - TEMPLE[1]) / ISLAND_RY)
    verts = np.stack([X, Y, Z], axis=-1).reshape(-1, 3).tolist()
    nxc = len(xs)
    faces = []
    for j in range(len(ys) - 1):
        for i in range(nxc - 1):
            if min(q[j, i], q[j, i + 1], q[j + 1, i + 1], q[j + 1, i]) < 1.25:
                continue
            faces.append((j * nxc + i, j * nxc + i + 1, (j + 1) * nxc + i + 1, (j + 1) * nxc + i))
    # radial island bowl fills the grid hole with the same depth_m profile (slightly lower under overlap)
    rings = (0.04, 0.32, 0.60, 0.86, 1.06, 1.24, 1.42)
    segs = 48
    base = len(verts)
    for qv in rings:
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            x = TEMPLE[0] + qv * ISLAND_RX * math.cos(a)
            y = TEMPLE[1] + qv * ISLAND_RY * math.sin(a)
            z = WATER_Z - float(depth_m(x, y)) - 0.04 - (0.02 if qv >= 1.2 else 0.0)
            verts.append((x, y, z))
    for k in range(len(rings) - 1):
        for s in range(segs):
            s2 = (s + 1) % segs
            a0 = base + k * segs + s
            a1 = base + k * segs + s2
            b0 = base + (k + 1) * segs + s
            b1 = base + (k + 1) * segs + s2
            faces.append((a0, b0, b1, a1))
    me = bpy.data.meshes.new("phewa_lakebed")
    me.from_pydata(verts, [], faces)
    me.update()
    sn_grid = shore_dist(X, Y).ravel().astype(np.float32)
    sn_all = np.concatenate([sn_grid, np.full(len(verts) - sn_grid.size, 48.0, dtype=np.float32)])
    me.attributes.new("shore", "FLOAT", "POINT").data.foreach_set("value", sn_all)
    me.materials.append(mat)
    ob = bpy.data.objects.new("phewa_lakebed", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _make_rocks_object(mat, rng):
    import bpy
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    bm.verts.ensure_lookup_table()
    unit = np.array([tuple(v.co) for v in bm.verts], dtype=np.float64)
    ufaces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()

    specs = []
    shore_x = (-166.0, -134.0, -106.0, -58.0, -44.0, -13.0, 9.0, 41.0, 63.0, 93.0, 127.0, 159.0)
    for x0 in shore_x:
        s = 0.45 + rng.random() * 0.45
        specs.append((x0 + rng.uniform(-2.5, 2.5), -13.05 - rng.uniform(0.0, 0.55),
                      rng.uniform(0.0, 2.0 * math.pi), s * 1.25, s * 0.95, s * 0.62))
    # curved side banks: waterline rocks along the shaped shore beyond the straight beach
    for sx_ in (-640.0, -585.0, -530.0, -470.0, -420.0, -382.0, -312.0, -280.0, -246.0, -214.0,
                214.0, 248.0, 282.0, 316.0, 350.0, 386.0, 424.0, 472.0, 530.0, 586.0, 642.0):
        sy_ = float(shore_y(sx_))
        s = 0.45 + rng.random() * 0.5
        specs.append((sx_ + rng.uniform(-2.5, 2.5), sy_ - 0.20 - rng.uniform(0.0, 0.65),
                      rng.uniform(0.0, 2.0 * math.pi), s * 1.25, s * 0.95, s * 0.62))
    # boulder clusters on the rocky points (where the shore juts furthest into the lake)
    for px_ in (-348.0, -552.0, 352.0, 558.0):
        py_ = float(shore_y(px_)) - 2.0
        for _ in range(4):
            s = 1.0 + rng.random() * 1.2
            specs.append((px_ + rng.uniform(-6.0, 6.0), py_ + rng.uniform(-3.0, 3.0),
                          rng.uniform(0.0, 2.0 * math.pi), s * 1.3, s * 1.0, s * 0.72))
    for deg in (128.0, 158.0, 192.0, 222.0, 250.0, 284.0, 318.0, 348.0, 18.0):
        a = math.radians(deg + rng.uniform(-7.0, 7.0))
        rf = 1.03 + rng.random() * 0.05
        s = 0.50 + rng.random() * 0.45
        specs.append((TEMPLE[0] + ISLAND_RX * rf * math.cos(a), TEMPLE[1] + ISLAND_RY * rf * math.sin(a),
                      rng.uniform(0.0, 2.0 * math.pi), s * 1.15, s * 0.95, s * 0.62))
    verts = []
    faces = []
    for cx, cy, yaw, sx, sy, sz in specs:
        rr = random.Random(rng.randrange(1 << 30))
        jit = np.array([0.84 + 0.32 * rr.random() for _ in range(len(unit))])[:, None]
        p = unit * jit * np.array([sx, sy, sz])
        ca, sa = math.cos(yaw), math.sin(yaw)
        base = len(verts)
        for vx, vy, vz in p:
            verts.append((cx + vx * ca - vy * sa, cy + vx * sa + vy * ca, WATER_Z - 0.16 * sz + vz))
        for f in ufaces:
            faces.append(tuple(base + i for i in f))
    me = bpy.data.meshes.new("phewa_lake_rocks")
    me.from_pydata(verts, [], faces)
    me.update()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    me.materials.append(mat)
    ob = bpy.data.objects.new("phewa_lake_rocks", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _apply_state(t, storm):
    st = _STATE
    x, y = st["rest_x"], st["rest_y"]
    w = st["weight"]
    wf = wave_field(x, y, t, storm=storm)
    co = np.empty((x.size, 3), dtype=np.float32)
    co[:, 0] = x + (wf["x"] - x) * w
    co[:, 1] = y + (wf["y"] - y) * w
    co[:, 2] = WATER_Z + wf["z"] * w
    me = st["water_me"]
    me.vertices.foreach_set("co", co.ravel())
    me.attributes["foam"].data.foreach_set("value", (wf["foam"] * w).astype(np.float32))
    me.attributes["swell"].data.foreach_set("value", (wf["z"] * w).astype(np.float32))
    me.update()
    for kind, node in st["uniforms"]:
        node.outputs[0].default_value = float(t) if kind == "time" else float(storm)


def _tick(t):
    st = _STATE
    if not st.get("water_me"):
        return
    t = float(t)
    if st.get("pending_sweep"):
        # glint cards are created after _lake_reflection() in pokhara_town; drop them on the first update
        _sweep_legacy()
        st["pending_sweep"] = False
    _apply_state(t, float(weather.storm_at(t)))


def build(rng, lk, t=0.0):
    """Create/replace `phewa_water`, `phewa_lakebed`, `phewa_lake_rocks` and register the lifelib tick.

    Idempotent-safe: previous objects/materials of the same names are removed first and the stable
    module-level `_tick` is deduped by lifelib.register_tick. `lk` is accepted for the setlib contract.
    Call after pokhara_town's `_lake_reflection()` so the legacy lake material sweep catches `town_lake`.
    """
    import bpy
    t = float(t)
    if rng is None:
        rng = random.Random(7)
    _clear_ours()
    _sweep_legacy()
    water_mat, wun = _build_water_material(t)
    bed_mat, bun = _build_lakebed_material(t)
    rock_mat = _build_rock_material()
    water_ob, water_me, rx, ry = _make_water_object(water_mat)
    _make_lakebed_object(bed_mat)
    _make_rocks_object(rock_mat, rng)
    weight = lod_weight(rx, ry) * shore_atten(shore_dist(rx, ry))
    _STATE.clear()
    _STATE.update(dict(water_ob=water_ob, water_me=water_me, rest_x=rx, rest_y=ry,
                       weight=weight, uniforms=wun + bun, pending_sweep=True))
    _apply_state(t, float(weather.storm_at(t)))
    lifelib.register_tick(_tick)
    return water_ob


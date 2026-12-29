"""himalaya_hills: realistic layered foothills + misty mid-ridges in front of the 3D Himalaya.

Opt-in layer for the POKHARA_HIMALAYA=1 path (pokhara_town.py).  Three ridge bands of
displaced heightfield meshes fill the horizon between the far shore and the mountain foot:

    near  y -430..-720   dark forested foothills rising out of the lake
    mid   y -620..-900   blue-violet forested ridges (more haze)
    far   y -800..-1080  hazy mauve ridges that tuck under / in front of the peak base

Materials follow the photo/terrain principles from the pokhara-layers reference:
elevation ramp (darker at the waterline -> lighter at the crest), world-space forest-patch
noise + fine crown speckle, slope-driven rock on steep faces (normal.z), strong
high-frequency bump, and aerial haze mixed toward #8e7f95 with distance.  No external
assets; ~30k verts total.

    import himalaya_hills
    objs = himalaya_hills.build()    # adds meshes to the current scene, returns objects
"""
import math
import os
import sys

import bpy

_HERE = os.path.dirname(os.path.abspath(__file__))
_RENDER = os.path.abspath(os.path.join(_HERE, ".."))
if _RENDER not in sys.path:
    sys.path.insert(0, _RENDER)

from sets import hexcol  # noqa: E402

HAZE = "#8e7f95"          # photo/backdrop horizon haze
HAZE_FAR = "#c2a4ae"      # warm dusty-rose horizon air (aerial perspective)
X0, X1 = -1700.0, 1700.0


# ------------------------------------------------------------------ deterministic noise

def _hash(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return n / 4294967295.0


def _vnoise(x, y, seed):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    fx = fx * fx * (3.0 - 2.0 * fx)
    fy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash(ix, iy, seed)
    b = _hash(ix + 1, iy, seed)
    c = _hash(ix, iy + 1, seed)
    d = _hash(ix + 1, iy + 1, seed)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def _ridged(x, y, seed, octaves=3):
    s, amp, f, tot = 0.0, 0.5, 1.0, 0.0
    for i in range(octaves):
        n = _vnoise(x * f, y * f, seed + i * 31)
        r = 1.0 - abs(2.0 * n - 1.0)
        s += amp * r * r
        tot += amp
        amp *= 0.5
        f *= 2.1
    return s / tot


# ------------------------------------------------------------------ band definitions
# crest_h(x) = base + sum(amp * exp(-((x - c) / w)^2)) + ridged noise.
# Screen-left is +x in the lake views; the peak sits above near-band x ~ -170,
# so the near band is kept lower there and rises on the screen-left flank.

_BANDS = [
    dict(name="him_hills_near", mat="near", seed=13, front_y=-430.0, crest_y=-575.0, back_y=-720.0,
         base=20.0, bumps=[(-460.0, 44.0, 100.0), (-360.0, 14.0, 100.0), (-265.0, 12.0, 100.0),
                           (-195.0, 20.0, 90.0), (-125.0, 28.0, 100.0), (-600.0, 26.0, 90.0),
                           (-700.0, 62.0, 120.0), (-850.0, 30.0, 130.0), (-1080.0, 26.0, 150.0),
                           (-1280.0, 52.0, 170.0), (-1520.0, 40.0, 160.0), (40.0, 28.0, 170.0),
                           (150.0, 16.0, 130.0), (300.0, 18.0, 170.0), (430.0, 28.0, 170.0),
                           (640.0, 42.0, 250.0), (900.0, 28.0, 180.0), (1120.0, 34.0, 200.0), (1450.0, 28.0, 240.0)],
         noise=7.0, wiggle=4.0, spur=0.50, gully=0.30, depth_wiggle=0.75, roll=7.0),
    dict(name="him_hills_mid", mat="mid", seed=47, front_y=-620.0, crest_y=-760.0, back_y=-900.0,
         base=40.0, bumps=[(-610.0, 52.0, 95.0), (-480.0, 44.0, 95.0), (-350.0, 58.0, 90.0),
                           (-205.0, 46.0, 90.0), (-90.0, 50.0, 95.0), (280.0, 60.0, 170.0),
                           (560.0, 44.0, 130.0), (900.0, 70.0, 300.0), (-1050.0, 64.0, 300.0),
                           (-1500.0, 66.0, 320.0), (1400.0, 70.0, 320.0)],
         noise=10.0, wiggle=5.0, spur=0.50, gully=0.36, depth_wiggle=0.55, roll=8.0),
    dict(name="him_hills_far", mat="far", seed=83, front_y=-800.0, crest_y=-950.0, back_y=-1080.0,
         base=84.0, bumps=[(-780.0, 66.0, 340.0), (-560.0, 80.0, 320.0), (-350.0, 74.0, 340.0),
                           (-160.0, 82.0, 340.0), (40.0, 74.0, 340.0), (260.0, 84.0, 360.0),
                           (560.0, 86.0, 420.0), (1020.0, 80.0, 420.0), (-1150.0, 78.0, 440.0),
                           (-1500.0, 66.0, 420.0), (1420.0, 80.0, 440.0)],
         noise=4.5, wiggle=2.0, spur=0.46, gully=0.40, depth_wiggle=0.22, roll=3.0),
]

# crest-to-foot row sampling: front face t in 0..1, then back q in 0..1
_FRONT_T = (0.0, 0.035, 0.075, 0.12, 0.17, 0.225, 0.285, 0.35, 0.42, 0.49, 0.56, 0.63,
            0.70, 0.765, 0.825, 0.875, 0.915, 0.95, 0.975, 1.0)
_BACK_Q = (0.18, 0.45, 0.78, 1.0)
_NX = 760


def _crest_h(x, band):
    h = band["base"]
    for c, amp, w in band["bumps"]:
        d = (x - c) / w
        h += amp * math.exp(-d * d)
    s = band["seed"]
    # broad rolling summits; keep the high-frequency terms small so silhouettes stay smooth
    n = _ridged(x * 0.0036, 3.1, s, 2)
    h += band["noise"] * (1.6 * n - 0.35)
    n2 = _ridged(x * 0.010, 7.3, s + 12, 2)
    h += band["noise"] * 0.22 * (n2 - 0.5)
    w = 1.0 * _vnoise(x * 0.007, 5.0, s + 2) + 0.5 * _vnoise(x * 0.017, 9.0, s + 4)
    h += band["wiggle"] * (w - 0.74)
    h += band["roll"] * (2.0 * _vnoise(x * 0.028, 2.3, s + 21) - 1.0)
    return max(8.0, h)


def _crest_y(x, band):
    s, dw = band["seed"], band["depth_wiggle"]
    return band["crest_y"] + dw * (48.0 * math.sin(x * 0.0021 + s)
                                   + 20.0 * math.sin(x * 0.0053 + s * 1.9))


def _edge_taper(x, z, w=320.0):
    """Drop the band ends below the lake plane so the open grid edges never show as side walls."""
    e = max(0.0, min(1.0, min(x - X0, X1 - x) / w))
    e = e * e * (3.0 - 2.0 * e)
    return z * e - 3.0 * (1.0 - e)


def _band_z(x, y, band):
    front_y, back_y, s = band["front_y"], band["back_y"], band["seed"]
    cy = _crest_y(x, band)
    ch = _crest_h(x, band)
    if y >= cy:                       # front face: front_y (near camera) -> crest
        t = max(0.0, min(1.0, (y - front_y) / (cy - front_y)))
        prof = 0.34 * t + 0.66 * (t * t * (3.0 - 2.0 * t))
        # broad spurs + finer ribs + long downslope gullies (stretched along y in world)
        xx, sy = x * 0.88 + s * 0.37, y * 0.42
        sp = _ridged(xx * 0.0075, sy * 0.0042, s + 5, 3)
        sp2 = _ridged(xx * 0.017 + s * 0.19, sy * 0.0085, s + 15, 2)
        gl = _ridged((x * 1.15 + s * 13.0) * 0.026, y * 0.0075, s + 27, 3)
        fine = _vnoise(x * 0.024 + s, y * 0.016, s + 9)
        # taper the relief to 1.0 at the crest so the silhouette follows the smooth crest line
        env = (0.30 + 0.70 * t) * (1.0 - 0.95 * t ** 6)
        mod = 1.0 + (band["spur"] * (sp - 0.48) + band["spur"] * 0.6 * (sp2 - 0.48)
                     + band["gully"] * (gl - 0.46) + 0.22 * (fine - 0.5)) * env
        return _edge_taper(x, ch * prof * mod)
    q = max(0.0, min(1.0, (y - cy) / (back_y - cy)))
    prof = (1.0 - q) ** 1.7
    return _edge_taper(x, ch * prof * (0.9 + 0.2 * _vnoise(x * 0.008, y * 0.006, s + 3)))


def _band_mesh(name, band, nx=_NX):
    verts, faces = [], []
    xs = [X0 + (X1 - X0) * i / (nx - 1) for i in range(nx)]
    rows = [("t", t) for t in _FRONT_T] + [("q", q) for q in _BACK_Q]
    for kind, v in rows:                      # row-major: vertex index = j * nx + i
        for x in xs:
            cy = _crest_y(x, band)
            if kind == "t":
                y = band["front_y"] + v * (cy - band["front_y"])
            else:
                y = cy + v * (band["back_y"] - cy)
            verts.append((x, y, _band_z(x, y, band) - 2.0))
    ny = len(rows)
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            faces.append((a, a + 1, a + nx + 1, a + nx))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    me.update()
    return me


# ------------------------------------------------------------------ material nodes

class _NT:
    def __init__(self, tree):
        self.t = tree
        self.L = tree.links.new

    def node(self, typ, **kw):
        n = self.t.nodes.new(typ)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def val(self, sock, x):
        if hasattr(x, "is_linked"):
            self.L(x, sock)
        elif isinstance(x, (int, float)):
            sock.default_value = x
        elif isinstance(x, tuple) and len(x) == 4 and len(sock.default_value) == 3:
            sock.default_value = x[:3]
        else:
            sock.default_value = x

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.val(n.inputs[0], a)
        if b is not None:
            self.val(n.inputs[1], b)
        if c is not None:
            self.val(n.inputs[2], c)
        return n.outputs[0]

    def maprange(self, v, fmin, fmax, tmin, tmax):
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        self.val(n.inputs["Value"], v)
        self.val(n.inputs["From Min"], fmin)
        self.val(n.inputs["From Max"], fmax)
        self.val(n.inputs["To Min"], tmin)
        self.val(n.inputs["To Max"], tmax)
        return n.outputs["Result"]

    def mixc(self, fac, a, b, blend="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.val(n.inputs[0], fac)
        self.val(n.inputs[6], a)
        self.val(n.inputs[7], b)
        return n.outputs[2]

    def noise(self, vec, scale=1.0, detail=4.0, rough=0.6, dist=0.0):
        n = self.node("ShaderNodeTexNoise", noise_dimensions="3D")
        self.val(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = dist
        return n.outputs["Fac"]

    def offset(self, vec, dx, dy, dz):
        n = self.node("ShaderNodeVectorMath", operation="ADD")
        self.val(n.inputs[0], vec)
        n.inputs[1].default_value = (dx, dy, dz)
        return n.outputs[0]

    def vmul(self, vec, x, y, z):
        n = self.node("ShaderNodeVectorMath", operation="MULTIPLY")
        self.val(n.inputs[0], vec)
        n.inputs[1].default_value = (x, y, z)
        return n.outputs[0]

    def brightness(self, col, fac):
        """Multiply a colour by a scalar socket (via RGB grey)."""
        g = self.node("ShaderNodeCombineXYZ")
        for s in ("X", "Y", "Z"):
            self.val(g.inputs[s], fac)
        return self.mixc(1.0, col, g.outputs[0], "MULTIPLY")


# palette per band: waterline/top colour, meadow/light-forest, rock, haze strength & y range
_PALETTE = {
    # near: dark blue-violet forested foothills at the far shore (photo lower band)
    "near": dict(low="#0a1a16", high="#2a4c34", meadow="#6a7c40", rock="#3d4c46", dark="#06110f",
                 shadow="#1f2c3e", strata="#4e5c50", warm="#8c7a48", haze=0.10, y_near=-480.0, y_far=-760.0,
                 haze_span=(0.24, 0.02), haze_col="#93849a", mist=0.34, mist_span=(4.0, 62.0),
                 rock_lo=0.72, rock_hi=0.94, emis=0.82,
                 contrast=1.35, strata_amt=0.0, gully_amt=0.34, shade=1.25,
                 tex=(0.075, 1.05, 0.024, 0.40)),
    # mid: blue-violet forested ridges, hazier and lighter than near
    "mid": dict(low="#141e3a", high="#39496a", meadow="#646878", rock="#4a5474", dark="#0c1324",
                shadow="#32346c", strata="#6e6e94", warm="#7d6a5a", haze=0.30, y_near=-650.0, y_far=-950.0,
                haze_span=(0.56, 0.30), haze_col="#b49cab", mist=0.46, mist_span=(34.0, 150.0),
                rock_lo=0.70, rock_hi=0.93, emis=0.82,
                contrast=1.30, strata_amt=0.0, gully_amt=0.34, shade=1.1,
                tex=(0.075, 1.05, 0.022, 0.40)),
    # far: sunlit warm orange-brown rocky ridge with strata + violet gullies (photo mid ridge)
    "far": dict(low="#4c3d56", high="#ad7655", meadow="#8a6353", rock="#c08a61", dark="#4b3a52",
                shadow="#4d4b7a", strata="#d8a578", warm="#c08a61", haze=0.20, y_near=-830.0, y_far=-1120.0,
                haze_span=(0.34, 0.16), haze_col="#c2a4ae", mist=0.22, mist_span=(0.0, 85.0),
                rock_lo=0.58, rock_hi=0.92, emis=0.80,
                contrast=1.0, strata_amt=0.75, gully_amt=0.50, shade=1.15,
                tex=(0.045, 0.95, 0.020, 0.65)),
}


def _hill_mat(key, pal):
    name = "town_hills_" + key
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    h = _NT(nt)
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 0.97
    for k in ("Specular IOR Level", "Specular"):
        try:
            b.inputs[k].default_value = 0.0
        except KeyError:
            pass

    geo = h.node("ShaderNodeNewGeometry")
    pos = geo.outputs["Position"]
    sep = h.node("ShaderNodeSeparateXYZ")
    h.L(pos, sep.inputs[0])
    px, py, pz = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]
    nsep = h.node("ShaderNodeSeparateXYZ")
    h.L(geo.outputs["Normal"], nsep.inputs[0])
    nz = nsep.outputs["Z"]

    # elevation ramp, jittered by large noise so the treeline/crest colour breaks out of even bands
    enoise = h.noise(h.offset(pos, 11.0, 3.0, 7.0), 0.007, 4.0, 0.6, 0.3)
    elev = h.maprange(pz, 0.0, 95.0 if key == "near" else (170.0 if key == "mid" else 240.0), 0.0, 1.0)
    elev_j = h.math("ADD", elev, h.math("MULTIPLY", h.math("SUBTRACT", enoise, 0.5), 0.42), clamp=True)
    col = h.mixc(elev_j, hexcol(pal["low"]), hexcol(pal["high"]))

    # forest cover patches: large noise breaks the face into dark stands vs lighter meadow/scrub
    patch = h.noise(h.offset(pos, -7.0, 19.0, 0.0), 0.0085, 5.0, 0.66, 0.35)
    light_f = h.maprange(patch, 0.47, 0.68, 0.0, 1.0)
    col = h.mixc(h.math("MULTIPLY", light_f, 0.80), col, hexcol(pal["meadow"]))
    dark_f = h.maprange(patch, 0.46, 0.28, 0.0, 1.0)
    col = h.mixc(h.math("MULTIPLY", dark_f, 0.65), col, hexcol(pal["dark"]))

    # slope rock: steep faces (low normal.z) show rock, masked by noise
    slope = h.maprange(nz, pal["rock_lo"], pal["rock_hi"], 1.0, 0.0)
    rmask = h.noise(h.offset(pos, 23.0, -9.0, 4.0), 0.024, 4.0, 0.65)
    rock_f = h.math("MULTIPLY", slope, h.maprange(rmask, 0.30, 0.64, 0.25, 0.95), clamp=True)
    rock_col = h.mixc(h.noise(pos, 0.06, 3.0, 0.7), hexcol(pal["rock"]), hexcol(pal["dark"]))
    col = h.mixc(h.math("MULTIPLY", rock_f, 0.80), col, rock_col)

    # tilted rock strata (far ridge): elevation + x phase warped by noise, two bed scales
    if pal["strata_amt"] > 0.0:
        warp = h.noise(h.offset(pos, 17.0, 0.0, 3.0), 0.011, 3.0, 0.55, 0.5)
        ph = h.math("ADD", h.math("MULTIPLY", pz, 0.20), h.math("MULTIPLY", px, 0.050))
        ph = h.math("ADD", ph, h.math("MULTIPLY", warp, 7.5))
        bed = h.math("ADD", h.math("SINE", ph), 1.0)
        fine_ph = h.math("ADD", h.math("MULTIPLY", pz, 0.68), h.math("MULTIPLY", px, 0.19))
        fine = h.math("ADD", h.math("SINE", h.math("ADD", fine_ph, h.math("MULTIPLY", warp, 14.0))), 1.0)
        bedn = h.math("MULTIPLY", h.math("ADD", h.math("MULTIPLY", bed, 0.30),
                                         h.math("MULTIPLY", fine, 0.20)), pal["strata_amt"])
        col = h.mixc(h.math("MULTIPLY", bedn, 0.55), col, hexcol(pal["strata"]))
        # dark ferrous/cool beds between the light tan strata
        bed_dark = h.math("MULTIPLY", h.maprange(bed, 1.35, 0.45, 0.0, 1.0), pal["strata_amt"])
        col = h.mixc(h.math("MULTIPLY", bed_dark, 0.34), col, hexcol(pal["dark"]))

    # downslope gully streaks (stretched along world y) darken + cool shaded flutes
    gn = h.noise(h.vmul(pos, 0.060, 0.0045, 0.011), 1.0, 3.0, 0.62, 0.2)
    gf = h.maprange(gn, 0.46, 0.68, 0.0, 1.0)
    col = h.mixc(h.math("MULTIPLY", gf, pal["gully_amt"]), col, hexcol(pal["dark"]))

    # old-growth canopy: large stands, tall conifer clumps (stretched toward +z), fine spire spear
    # crowns, and dark gaps between crowns so the forest reads as deep layered canopy not smooth slope
    c = pal["contrast"]
    if key != "far":
        med = h.maprange(h.noise(h.offset(pos, 31.0, 2.0, 6.0), 0.024, 3.0, 0.6), 0.36, 0.66,
                         1.0 - 0.34 * c, 1.0 + 0.30 * c)
        col = h.brightness(col, med)
        clump = h.noise(h.vmul(h.offset(pos, 5.0, -17.0, 1.0), 1.0, 0.0, 1.0), 0.100, 3.5, 0.74, 0.25)
        crown = h.maprange(clump, 0.38, 0.66, 1.0 - 0.42 * c, 1.0 + 0.30 * c)
        col = h.brightness(col, crown)
        gap = h.maprange(clump, 0.40, 0.30, 0.0, 1.0)
        col = h.mixc(h.math("MULTIPLY", gap, 0.50), col, hexcol(pal["dark"]))
        # second finer crown layer (individual trees ~6 m) adds crisp forest grain
        spire = h.maprange(h.noise(h.offset(pos, -11.0, 4.0, 8.0), 0.185, 2.5, 0.72), 0.34, 0.66,
                           1.0 - 0.22 * c, 1.0 + 0.22 * c)
        col = h.brightness(col, spire)
        # warm low-sun grazing specks on the sunward side of the forest
        sunf = h.maprange(h.noise(h.offset(pos, 7.0, 13.0, 3.0), 0.060, 3.0, 0.65), 0.50, 0.72, 0.0, 1.0)
        sunf = h.math("MULTIPLY", sunf, h.maprange(clump, 0.46, 0.66, 0.0, 1.0))
        col = h.mixc(h.math("MULTIPLY", sunf, 0.22 if key == "near" else 0.14), col, hexcol(pal["warm"]))
        tint = h.maprange(h.noise(h.offset(pos, -13.0, 7.0, 2.0), 0.055, 3.0, 0.65), 0.38, 0.64, 0.0, 0.26)
        col = h.mixc(tint, col, hexcol(pal["meadow"]))
    else:
        med = h.maprange(h.noise(h.offset(pos, 31.0, 2.0, 6.0), 0.028, 3.0, 0.6), 0.36, 0.66,
                         1.0 - 0.26 * c, 1.0 + 0.24 * c)
        col = h.brightness(col, med)
        crown = h.maprange(h.noise(h.offset(pos, 5.0, -17.0, 1.0), 0.105, 3.0, 0.72), 0.34, 0.68,
                           1.0 - 0.26 * c, 1.0 + 0.22 * c)
        col = h.brightness(col, crown)
        tint = h.maprange(h.noise(h.offset(pos, -13.0, 7.0, 2.0), 0.055, 3.0, 0.65), 0.38, 0.64, 0.0, 0.30)
        col = h.mixc(tint, col, hexcol(pal["meadow"]))

    # directional form shading: sun low from screen-left/behind, valleys fall into blue-violet shade
    ldot = h.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    h.L(geo.outputs["Normal"], ldot.inputs[0])
    ldot.inputs[1].default_value = (0.55, 0.62, 0.56)
    form = h.maprange(ldot.outputs["Value"], -0.15, 0.85, 0.0, 1.0)
    sh = pal["shade"]
    shade = h.mixc(form, (1.0 - 0.46 * sh, 1.0 - 0.44 * sh, 1.0 - 0.14 * sh, 1.0),
                   (1.0 + 0.18 * sh, 1.0 + 0.04 * sh, 1.0 - 0.12 * sh, 1.0))
    col = h.mixc(1.0, col, shade, "MULTIPLY")
    # extra cool violet tint on shaded slopes for the far rock ridge
    if key == "far":
        shf = h.maprange(ldot.outputs["Value"], 0.25, -0.20, 0.0, 1.0)
        col = h.mixc(h.math("MULTIPLY", shf, 0.34), col, hexcol(pal["shadow"]))

    # aerial haze: stronger with world-y distance and toward the band's base (valley mist)
    y_f = h.maprange(py, pal["y_far"], pal["y_near"], 1.0, 0.0)
    hf = h.math("ADD", pal["haze"],
                h.math("MULTIPLY", y_f, pal["haze_span"][0] - pal["haze_span"][1]))
    mlo, mhi = pal["mist_span"]
    mist = h.maprange(pz, mlo, mhi, pal["mist"], 0.0)
    drift = h.noise(h.vmul(h.offset(pos, 3.0, -8.0, 5.0), 1.0, 1.0, 2.4), 0.011, 3.5, 0.62, 0.3)
    mist = h.math("MULTIPLY", mist, h.maprange(drift, 0.30, 0.72, 0.25, 1.45), clamp=True)
    hf = h.math("ADD", hf, mist, clamp=True)
    hf = h.math("ADD", hf, h.math("MULTIPLY", h.math("SUBTRACT", enoise, 0.5), 0.18), clamp=True)
    col = h.mixc(hf, col, hexcol(pal["haze_col"]))

    # bump: canopy crown / gully roughness
    bn = h.noise(h.offset(pos, 2.0, 8.0, 0.0), 0.07, 3.0, 0.7)
    bf = h.noise(h.offset(pos, -5.0, 1.0, 9.0), 0.22, 2.0, 0.6)
    bh = h.math("ADD", bn, h.math("MULTIPLY", bf, 0.55))
    bump = h.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.80 if key == "far" else 0.65
    bump.inputs["Distance"].default_value = 6.0 if key == "far" else 5.0
    h.L(bh, bump.inputs["Height"])
    h.L(bump.outputs["Normal"], b.inputs["Normal"])

    # Terrain3D-style ground texture layer (CC0 ambientCG ground037/rock023): world-space X,Z box
    # projection adds fine terrain grain over the procedural forest/rock colours.
    tex_dir = os.path.abspath(os.path.join(_HERE, "..", "..", "..", "assets", "textures", "himalaya"))
    tg, wg, tr, wr = pal["tex"]
    for tname, tscale, tweight in (("ground037_alb_ht", tg, wg), ("rock023_alb_ht", tr, wr)):
        tp = os.path.join(tex_dir, tname + ".png")
        if not os.path.exists(tp):
            continue
        timg = bpy.data.images.get("hm_tex_" + tname)
        if timg is None:
            timg = bpy.data.images.load(tp)
            timg.name = "hm_tex_" + tname
            timg.colorspace_settings.name = "Non-Color"
        psep = h.node("ShaderNodeSeparateXYZ")
        h.L(pos, psep.inputs[0])
        pcomb = h.node("ShaderNodeCombineXYZ")
        h.L(h.math("MULTIPLY", psep.outputs["X"], tscale), pcomb.inputs["X"])
        h.L(h.math("MULTIPLY", psep.outputs["Z"], tscale * 0.7), pcomb.inputs["Y"])
        ttex = h.node("ShaderNodeTexImage")
        ttex.image = timg
        ttex.extension = "REPEAT"
        h.L(pcomb.outputs[0], ttex.inputs["Vector"])
        tbw = h.node("ShaderNodeRGBToBW")
        h.L(ttex.outputs["Color"], tbw.inputs["Color"])
        tdiff = h.math("ADD", h.math("MULTIPLY", h.math("SUBTRACT", tbw.outputs["Val"], 0.52), 2.4),
                       h.math("MULTIPLY", h.math("SUBTRACT", ttex.outputs["Alpha"], 0.56), 1.6))
        tfac = h.math("ADD", 1.0, h.math("MULTIPLY", tdiff, tweight), clamp=True)
        col = h.brightness(col, tfac)

    # photo-like finish: mostly self-coloured emission + a little lit base (matches himalaya.py layers)
    mul = h.mixc(1.0, col, (0.30, 0.30, 0.30, 1.0), "MULTIPLY")
    h.L(mul, b.inputs["Base Color"])
    if key != "far":
        col = h.brightness(col, 1.28)
    h.L(col, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = pal["emis"]
    m["no_haze"] = True
    return m


def build():
    """Add the layered foothill / ridge meshes. Returns the created objects."""
    objs = []
    for band in _BANDS:
        key = band["mat"]
        me = _band_mesh(band["name"], band)
        me.materials.append(_hill_mat(key, _PALETTE[key]))
        ob = bpy.data.objects.new(band["name"], me)
        try:
            ob.visible_shadow = False
        except Exception:
            pass
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    return objs

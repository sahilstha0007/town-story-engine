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
         base=20.0, bumps=[(-480.0, 15.0, 75.0), (-365.0, 24.0, 80.0), (-265.0, 21.0, 85.0),
                           (-195.0, 32.0, 62.0), (-125.0, 38.0, 78.0), (60.0, 54.0, 180.0),
                           (640.0, 68.0, 320.0), (-900.0, 46.0, 300.0), (-1400.0, 48.0, 380.0),
                           (1450.0, 50.0, 380.0)], noise=11.0, wiggle=7.0, spur=0.46),
    dict(name="him_hills_mid", mat="mid", seed=47, front_y=-620.0, crest_y=-760.0, back_y=-900.0,
         base=46.0, bumps=[(-610.0, 64.0, 105.0), (-480.0, 54.0, 100.0), (-350.0, 72.0, 95.0),
                           (-205.0, 56.0, 100.0), (-90.0, 62.0, 110.0), (280.0, 82.0, 220.0),
                           (900.0, 96.0, 380.0), (-1050.0, 78.0, 380.0), (-1500.0, 80.0, 380.0),
                           (1400.0, 86.0, 400.0)], noise=15.0, wiggle=11.0, spur=0.42),
    dict(name="him_hills_far", mat="far", seed=83, front_y=-800.0, crest_y=-950.0, back_y=-1080.0,
         base=74.0, bumps=[(-750.0, 74.0, 120.0), (-600.0, 86.0, 110.0), (-450.0, 72.0, 110.0),
                           (-310.0, 94.0, 105.0), (-170.0, 74.0, 110.0), (-30.0, 94.0, 150.0),
                           (360.0, 108.0, 260.0), (900.0, 102.0, 400.0), (-1150.0, 96.0, 400.0),
                           (-1520.0, 90.0, 360.0), (1420.0, 96.0, 420.0)], noise=20.0, wiggle=13.0, spur=0.38),
]

# crest-to-foot row sampling: front face t in 0..1, then back q in 0..1
_FRONT_T = (0.0, 0.05, 0.11, 0.18, 0.26, 0.34, 0.43, 0.52, 0.61, 0.70, 0.78, 0.85, 0.91, 0.95, 0.98, 1.0)
_BACK_Q = (0.18, 0.45, 0.78, 1.0)
_NX = 640


def _crest_h(x, band):
    h = band["base"]
    for c, amp, w in band["bumps"]:
        d = (x - c) / w
        h += amp * math.exp(-d * d)
    s = band["seed"]
    n = _ridged(x * 0.0042, 3.1, s, 3)
    h += band["noise"] * (2.0 * n - 0.45)
    n2 = _ridged(x * 0.019, 7.3, s + 12, 2)
    h += band["noise"] * 0.35 * (n2 - 0.5)
    w = 1.0 * _vnoise(x * 0.010, 5.0, s + 2) + 0.55 * _vnoise(x * 0.026, 9.0, s + 4)
    h += band["wiggle"] * (w - 0.78)
    return max(8.0, h)


def _crest_y(x, band):
    s = band["seed"]
    return band["crest_y"] + 48.0 * math.sin(x * 0.0021 + s) + 20.0 * math.sin(x * 0.0053 + s * 1.9)


def _band_z(x, y, band):
    front_y, back_y, s = band["front_y"], band["back_y"], band["seed"]
    cy = _crest_y(x, band)
    ch = _crest_h(x, band)
    if y >= cy:                       # front face: front_y (near camera) -> crest
        t = max(0.0, min(1.0, (y - front_y) / (cy - front_y)))
        prof = 0.34 * t + 0.66 * (t * t * (3.0 - 2.0 * t))
        sp = _ridged(x * 0.0075 + s * 0.37, y * 0.0042, s + 5, 3)
        sp2 = _ridged(x * 0.017 + s * 0.19, y * 0.0085, s + 15, 2)
        fine = _vnoise(x * 0.024 + s, y * 0.016, s + 9)
        mod = (1.0 + (band["spur"] * (sp - 0.48) + band["spur"] * 0.6 * (sp2 - 0.48)
                      + 0.22 * (fine - 0.5)) * (0.30 + 0.70 * t))
        return ch * prof * mod
    q = max(0.0, min(1.0, (y - cy) / (back_y - cy)))
    prof = (1.0 - q) ** 1.7
    return ch * prof * (0.9 + 0.2 * _vnoise(x * 0.008, y * 0.006, s + 3))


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

    def brightness(self, col, fac):
        """Multiply a colour by a scalar socket (via RGB grey)."""
        g = self.node("ShaderNodeCombineXYZ")
        for s in ("X", "Y", "Z"):
            self.val(g.inputs[s], fac)
        return self.mixc(1.0, col, g.outputs[0], "MULTIPLY")


# palette per band: waterline/top colour, meadow/light-forest, rock, haze strength & y range
_PALETTE = {
    "near": dict(low="#0c1719", high="#21332c", meadow="#3f4b33", rock="#2e2e36", dark="#091214",
                 haze=0.04, y_near=-480.0, y_far=-760.0, haze_span=(0.14, 0.0), mist=0.05,
                 rock_lo=0.74, rock_hi=0.95, emis=0.70, contrast=1.0),
    "mid": dict(low="#1d2436", high="#474562", meadow="#625b69", rock="#4a435c", dark="#141927",
                haze=0.20, y_near=-650.0, y_far=-950.0, haze_span=(0.26, 0.08), mist=0.08,
                rock_lo=0.70, rock_hi=0.93, emis=0.70, contrast=0.85),
    "far": dict(low="#3b3656", high="#6c6288", meadow="#827592", rock="#5c5474", dark="#2a2542",
                haze=0.46, y_near=-830.0, y_far=-1120.0, haze_span=(0.30, 0.12), mist=0.12,
                rock_lo=0.68, rock_hi=0.92, emis=0.70, contrast=0.62),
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
    py, pz = sep.outputs["Y"], sep.outputs["Z"]
    nsep = h.node("ShaderNodeSeparateXYZ")
    h.L(geo.outputs["Normal"], nsep.inputs[0])
    nz = nsep.outputs["Z"]

    # elevation ramp, jittered by large noise so the treeline/crest colour breaks out of even bands
    enoise = h.noise(h.offset(pos, 11.0, 3.0, 7.0), 0.007, 4.0, 0.6, 0.3)
    elev = h.maprange(pz, 0.0, 170.0 if key == "near" else 240.0, 0.0, 1.0)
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

    # medium forest-stand mottle (wavelength ~40 m) + fine crown speckle (wavelength ~8 m)
    c = pal["contrast"]
    med = h.maprange(h.noise(h.offset(pos, 31.0, 2.0, 6.0), 0.028, 3.0, 0.6), 0.36, 0.66,
                     1.0 - 0.26 * c, 1.0 + 0.24 * c)
    col = h.brightness(col, med)
    crown = h.maprange(h.noise(h.offset(pos, 5.0, -17.0, 1.0), 0.13, 3.0, 0.72), 0.34, 0.68,
                       1.0 - 0.24 * c, 1.0 + 0.20 * c)
    col = h.brightness(col, crown)
    # a little tint variation so the speckle isn't pure grey
    tint = h.maprange(h.noise(h.offset(pos, -13.0, 7.0, 2.0), 0.055, 3.0, 0.65), 0.38, 0.64, 0.0, 0.30)
    col = h.mixc(tint, col, hexcol(pal["meadow"]))

    # aerial haze: stronger with world-y distance and toward the band's base (valley mist)
    y_f = h.maprange(py, pal["y_far"], pal["y_near"], 1.0, 0.0)
    hf = h.math("ADD", pal["haze"],
                h.math("MULTIPLY", y_f, pal["haze_span"][0] - pal["haze_span"][1]))
    mist = h.maprange(pz, 0.0, 70.0, pal["mist"], 0.0)
    hf = h.math("ADD", hf, mist, clamp=True)
    hf = h.math("ADD", hf, h.math("MULTIPLY", h.math("SUBTRACT", enoise, 0.5), 0.18), clamp=True)
    col = h.mixc(hf, col, hexcol(HAZE))

    # bump: canopy crown / gully roughness
    bn = h.noise(h.offset(pos, 2.0, 8.0, 0.0), 0.07, 3.0, 0.7)
    bf = h.noise(h.offset(pos, -5.0, 1.0, 9.0), 0.22, 2.0, 0.6)
    bh = h.math("ADD", bn, h.math("MULTIPLY", bf, 0.55))
    bump = h.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 5.0
    h.L(bh, bump.inputs["Height"])
    h.L(bump.outputs["Normal"], b.inputs["Normal"])

    # photo-like finish: mostly self-coloured emission + a little lit base (matches himalaya.py layers)
    mul = h.mixc(1.0, col, (0.30, 0.30, 0.30, 1.0), "MULTIPLY")
    h.L(mul, b.inputs["Base Color"])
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

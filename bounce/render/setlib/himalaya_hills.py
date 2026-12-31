"""himalaya_hills: realistic layered foothills + misty mid-ridges in front of the 3D Himalaya.

All-3D layer used by pokhara_town.py and the sibling sets.  Four ridge bands of
displaced heightfield meshes fill the horizon between the far shore and the mountain foot:

    near  y -720..-1250   dark blue-green old-growth foothills rising out of the lake, terracotta/ochre field
                          patches, warm sunlit crown stands
    mid   y -950..-1580   dark indigo/plum forested ridges tucked in front of the mountain apron (more haze)
    far   y -1350..-1950  sunlit warm rose-brown strata ridge behind mid, toe softened by valley mist
    haze  y -1700..-2300  farthest dusty-rose / lavender silhouette ridge dissolving into the horizon air
    fog   y -540..-665   4 soft alpha mist banks in front of the hills (cool blue-lavender shore mist, faint rose top)

Materials follow the photo/terrain principles from the pokhara-layers reference:
elevation ramp (darker at the waterline -> lighter at the crest), world-space multi-scale canopy
noise (stands, clumps, crowns, speckle, thresholded crown dots), terraced field patches on gentle
slopes, slope-driven exposed earth/rock on steep faces (normal.z), top-light rim on sun-facing
crests, strong bump, pooled low valley mist and aerial haze tinted from cool blue-lavender at the
foothill foot toward warm dusty rose in the distance.  No external assets; ~64k verts + 4 fog quads.

    import himalaya_hills
    objs = himalaya_hills.build()    # adds meshes to the current scene, returns objects
"""
import math
import os
import sys

try:
    import bpy
except ImportError:           # pure-Python import for tests / layout helpers
    bpy = None

_HERE = os.path.dirname(os.path.abspath(__file__))
_RENDER = os.path.abspath(os.path.join(_HERE, ".."))
if _RENDER not in sys.path:
    sys.path.insert(0, _RENDER)

try:
    from sets import hexcol  # noqa: E402
except ImportError:           # sets imports bpy; keep pure helpers importable without Blender
    def hexcol(h, a=1.0):
        if not isinstance(h, str):
            return tuple(h) if len(h) == 4 else (h[0], h[1], h[2], a)
        h = h.lstrip("#")
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
        return (c[0], c[1], c[2], a)

HAZE = "#8e7f95"          # photo/backdrop horizon haze
HAZE_FAR = "#c2a4ae"      # warm dusty-rose horizon air (aerial perspective)
X0, X1 = -1700.0, 1700.0
_HEIGHT_SCALE = 0.56      # foothills stay low in the 30 deg telephoto frame so the far snow peaks dominate
_TOTAL_VERTEX_CAP = 65000
_ADDED_NODE_BUDGET = 10   # max extra material nodes allowed over the pre-upgrade node counts
_NODE_BASELINE = {"near": 149, "mid": 149, "far": 137, "haze": 137, "fog": 41}


# ------------------------------------------------------------------ pure layout / palette helpers

BAND_ORDER = ("near", "mid", "far", "haze")

_AERIAL_T0 = "#7f93ac"    # cool blue-lavender air at the foothill foot
_AERIAL_T1 = "#c9a3ab"    # warm dusty-rose horizon air


def aerial_tint(distance):
    """Linear RGB (r, g, b) of hazy air at `distance` in 0..1 (clamped, smoothstep).

    0.0 = cool blue-lavender shore air, 1.0 = warm dusty-rose far horizon air.
    """
    t = max(0.0, min(1.0, float(distance)))
    t = t * t * (3.0 - 2.0 * t)
    c0, c1 = hexcol(_AERIAL_T0), hexcol(_AERIAL_T1)
    return tuple(c0[i] + (c1[i] - c0[i]) * t for i in range(3))


def band_palette_t(index):
    """Aerial depth 0..1 for band `index` (int) or band name: near=0, mid=1/3, far=2/3, haze=1."""
    if isinstance(index, str):
        index = BAND_ORDER.index(index)
    if not isinstance(index, int) or not (0 <= index < len(BAND_ORDER)):
        raise IndexError("band index out of range: %r" % (index,))
    return index / (len(BAND_ORDER) - 1)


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
    dict(name="him_hills_near", mat="near", seed=13, nx=760, front_y=-720.0, crest_y=-1000.0, back_y=-1250.0,
         hscale=1.20, base=20.0, bumps=[(-460.0, 58.0, 105.0), (-360.0, 18.0, 100.0), (-265.0, 12.0, 100.0),
                           (-195.0, 44.0, 90.0), (-125.0, 52.0, 100.0), (-600.0, 30.0, 90.0),
                           (-700.0, 62.0, 120.0), (-850.0, 30.0, 130.0), (-1080.0, 26.0, 150.0),
                           (-1280.0, 52.0, 170.0), (-1520.0, 40.0, 160.0), (40.0, 28.0, 170.0),
                           (150.0, 16.0, 130.0), (300.0, 18.0, 170.0), (430.0, 28.0, 170.0),
                           (640.0, 42.0, 250.0), (900.0, 28.0, 180.0), (1120.0, 34.0, 200.0), (1450.0, 28.0, 240.0)],
         noise=7.0, wiggle=4.0, spur=0.54, gully=0.38, depth_wiggle=0.75, roll=7.0, crest_spur=0.90),
    dict(name="him_hills_mid", mat="mid", seed=47, nx=760, front_y=-950.0, crest_y=-1330.0, back_y=-1580.0,
         hscale=1.35, base=70.0, bumps=[(-610.0, 40.0, 80.0), (-480.0, 46.0, 80.0), (-350.0, 38.0, 75.0),
                           (-205.0, 62.0, 75.0), (-90.0, 58.0, 80.0), (280.0, 60.0, 170.0),
                           (560.0, 44.0, 130.0), (900.0, 70.0, 300.0), (-1050.0, 64.0, 300.0),
                           (-1500.0, 66.0, 320.0), (1400.0, 70.0, 320.0)],
         noise=14.0, wiggle=6.0, spur=0.55, gully=0.44, depth_wiggle=0.45, roll=10.0, crest_spur=1.15),
    dict(name="him_hills_far", mat="far", seed=83, nx=760, front_y=-1350.0, crest_y=-1680.0, back_y=-1950.0,
         hscale=1.55, base=85.0, bumps=[(-720.0, 60.0, 90.0), (-600.0, 75.0, 85.0), (-450.0, 105.0, 85.0),
                           (-300.0, 60.0, 90.0), (-160.0, 95.0, 85.0), (-40.0, 80.0, 90.0),
                           (260.0, 84.0, 160.0), (560.0, 86.0, 200.0), (1020.0, 80.0, 300.0),
                           (-1150.0, 78.0, 300.0), (-1500.0, 66.0, 300.0), (1420.0, 80.0, 320.0)],
         noise=4.5, wiggle=2.0, spur=0.46, gully=0.40, depth_wiggle=0.20, roll=3.0, crest_spur=0.55),
    # farthest haze silhouette: soft dusty-rose/ lavender ridge dissolving into the horizon air
    dict(name="him_hills_haze", mat="haze", seed=131, nx=380, front_y=-1700.0, crest_y=-2030.0, back_y=-2300.0,
         hscale=1.70, base=105.0, bumps=[(-980.0, 70.0, 260.0), (-540.0, 58.0, 170.0), (-120.0, 82.0, 150.0),
                           (210.0, 52.0, 130.0), (620.0, 74.0, 240.0), (1120.0, 88.0, 300.0),
                           (-1420.0, 80.0, 320.0)],
         noise=6.5, wiggle=3.0, spur=0.30, gully=0.22, depth_wiggle=0.12, roll=4.0, crest_spur=0.45),
]

# crest-to-foot row sampling: front face t in 0..1, then back q in 0..1
_FRONT_T = (0.0, 0.035, 0.075, 0.12, 0.17, 0.225, 0.285, 0.35, 0.42, 0.49, 0.56, 0.63,
            0.70, 0.765, 0.825, 0.875, 0.915, 0.95, 0.975, 1.0)
_BACK_Q = (0.18, 0.45, 0.78, 1.0)
_NX = 760


def band_crest_offset(x, band):
    """Deterministic crest silhouette modulation (pre-height-scale metres) at world x.

    Rolling summits + medium spurs/saddles + broad wiggle/roll + ragged treetop line.
    """
    s = band["seed"]
    n = _ridged(x * 0.0036, 3.1, s, 2)
    off = band["noise"] * (1.6 * n - 0.35)
    n2 = _ridged(x * 0.010, 7.3, s + 12, 2)
    off += band["noise"] * 0.22 * (n2 - 0.5)
    # medium spur-and-saddle modulation: ridged folds give pointed shoulders and V notches
    cs = band.get("crest_spur", 0.0)
    if cs:
        sp = _ridged(x * 0.0062 + s * 0.13, 4.7, s + 41, 3)
        sd = _ridged(x * 0.0044 + s * 0.29, 8.3, s + 53, 2)
        off += cs * band["noise"] * (sp - 0.42) * (0.65 + 0.35 * sd)
    w = 1.0 * _vnoise(x * 0.007, 5.0, s + 2) + 0.5 * _vnoise(x * 0.017, 9.0, s + 4)
    off += band["wiggle"] * (w - 0.74)
    off += band["roll"] * (2.0 * _vnoise(x * 0.028, 2.3, s + 21) - 1.0)
    # ragged treetop line: small 10-25 m undulation along the crest (reads as forest silhouette)
    off += 2.2 * (0.6 * _vnoise(x * 0.045, 1.7, s + 33) + 0.4 * _vnoise(x * 0.12, 3.1, s + 37) - 0.5)
    return off


def band_crest_h(x, band):
    """Final crest height (world z) at world x for a band dict (pure, deterministic)."""
    h = band["base"]
    for c, amp, w in band["bumps"]:
        d = (x - c) / w
        h += amp * math.exp(-d * d)
    h += band_crest_offset(x, band)
    h = max(8.0, h)
    return 8.0 + (h - 8.0) * _HEIGHT_SCALE * band["hscale"]


def _crest_h(x, band):
    return band_crest_h(x, band)


def band_vertex_count(bands=None):
    """Total vertex count of the band heightfields (`nx` * rows per band)."""
    bands = _BANDS if bands is None else bands
    rows = len(_FRONT_T) + len(_BACK_Q)
    return sum(int(b.get("nx", _NX)) * rows for b in bands)


def _crest_y(x, band):
    s, dw = band["seed"], band["depth_wiggle"]
    return band["crest_y"] + dw * (72.0 * math.sin(x * 0.0021 + s)
                                   + 30.0 * math.sin(x * 0.0053 + s * 1.9))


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


def _band_mesh(name, band, nx=None):
    nx = int(band.get("nx", _NX) if nx is None else nx)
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


# palette per band: waterline/top colour, meadow/light-forest, terraced field, exposed rock/earth,
# crest rim light, haze strength & y range.  haze_col follows aerial_tint(band_palette_t(band)).
_PALETTE = {
    # near: dark blue-green old-growth forest at the far shore, greener fields/terraces, warm sunlit crowns
    "near": dict(low="#051318", high="#123228", meadow="#1f4a33", field="#43602f", rock="#4a4436",
                 dark="#030c0c", shadow="#0e2436", strata="#2a4440", warm="#6b543a", rim="#8a7648",
                 haze=0.08, y_near=-780.0, y_far=-1350.0,
                 haze_span=(0.34, 0.12), haze_col=aerial_tint(band_palette_t("near")), mist=0.25,
                 mist_span=(0.0, 52.0), rock_lo=0.70, rock_hi=0.94, emis=0.74,
                 contrast=1.30, strata_amt=0.0, gully_amt=0.50, shade=1.32,
                 tex=(0.060, 0.28, 0.022, 0.18)),
    # mid: dark indigo/blue-green forested ridges tucked behind, hazier than near with violet-grey rock
    "mid": dict(low="#08121f", high="#14283c", meadow="#1e3646", field="#384e3c", rock="#4f485a",
                dark="#050d18", shadow="#1a2752", strata="#5a6488", warm="#6e5158", rim="#91828e",
                haze=0.20, y_near=-1000.0, y_far=-1620.0,
                haze_span=(0.40, 0.14), haze_col=aerial_tint(band_palette_t("mid")), mist=0.21,
                mist_span=(36.0, 150.0), rock_lo=0.72, rock_hi=0.94, emis=0.78,
                contrast=1.50, strata_amt=0.0, gully_amt=0.50, shade=1.30,
                tex=(0.060, 0.12, 0.020, 0.08)),
    # far: sunlit warm dusty-rose ridge with strata + violet gullies, bowls of valley fog at its foot
    "far": dict(low="#3d3550", high="#9a6f5c", meadow="#8a675a", field="#9c7a5c", rock="#ad7f5f",
                dark="#3a2f4c", shadow="#655878", strata="#d0a482", warm="#b38567", rim="#f0c49c",
                haze=0.30, y_near=-1400.0, y_far=-1980.0,
                haze_span=(0.42, 0.15), haze_col=aerial_tint(band_palette_t("far")), mist=0.30,
                mist_span=(70.0, 180.0), rock_lo=0.58, rock_hi=0.92, emis=0.82,
                contrast=1.15, strata_amt=0.60, gully_amt=0.46, shade=1.15,
                tex=(0.045, 0.15, 0.020, 0.12)),
    # haze: farthest dusty-rose / lavender silhouette ridge, mostly dissolved in horizon air
    "haze": dict(low="#6e5d76", high="#b98d8c", meadow="#a3807e", field="#b08a7c", rock="#c39a8a",
                 dark="#63536e", shadow="#7d6a86", strata="#d9b09a", warm="#c79a84", rim="#f2cdb4",
                 haze=0.50, y_near=-1750.0, y_far=-2320.0,
                 haze_span=(0.42, 0.20), haze_col=aerial_tint(band_palette_t("haze")), mist=0.34,
                 mist_span=(80.0, 220.0), rock_lo=0.62, rock_hi=0.93, emis=0.86,
                 contrast=1.00, strata_amt=0.35, gully_amt=0.36, shade=1.05,
                 tex=(0.035, 0.10, 0.015, 0.06)),
}

_ELEV_TOP = {"near": 64.0, "mid": 128.0, "far": 208.0, "haze": 268.0}
_BUMP = {"near": (0.66, 5.0), "mid": (0.66, 5.0), "far": (0.80, 6.0), "haze": (0.55, 5.0)}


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
    rock_ridge = key in ("far", "haze")
    elev = h.maprange(pz, 0.0, _ELEV_TOP[key], 0.0, 1.0)
    elev_j = h.math("ADD", elev, h.math("MULTIPLY", h.math("SUBTRACT", enoise, 0.5), 0.42), clamp=True)
    col = h.mixc(elev_j, hexcol(pal["low"]), hexcol(pal["high"]))

    # forest cover patches: large noise breaks the face into dark stands vs lighter meadow/scrub
    patch = h.noise(h.offset(pos, -7.0, 19.0, 0.0), 0.0085, 5.0, 0.66, 0.35)
    light_f = h.maprange(patch, 0.47, 0.68, 0.0, 1.0)
    col = h.mixc(h.math("MULTIPLY", light_f, 0.62), col, hexcol(pal["meadow"]))
    dark_f = h.maprange(patch, 0.46, 0.28, 0.0, 1.0)
    col = h.mixc(h.math("MULTIPLY", dark_f, 0.65), col, hexcol(pal["dark"]))

    # terraced fields / grassy clearings: second patch scale, lighter green-ochre on gentler slopes only
    fpat = h.noise(h.offset(pos, 43.0, -7.0, 12.0), 0.016, 4.0, 0.62, 0.3)
    field_f = h.maprange(fpat, 0.54, 0.72, 0.0, 0.58 if key == "near" else (0.44 if key == "mid" else 0.30))
    field_f = h.math("MULTIPLY", field_f, h.maprange(nz, 0.60, 0.86, 0.25, 1.0))
    col = h.mixc(field_f, col, hexcol(pal["field"]))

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
    if not rock_ridge:
        med = h.maprange(h.noise(h.offset(pos, 31.0, 2.0, 6.0), 0.024, 3.0, 0.6), 0.36, 0.66,
                         1.0 - 0.36 * c, 1.0 + 0.30 * c)
        col = h.brightness(col, med)
        clump = h.noise(h.vmul(h.offset(pos, 5.0, -17.0, 1.0), 1.0, 0.0, 1.0), 0.100, 3.5, 0.74, 0.25)
        crown = h.maprange(clump, 0.38, 0.66, 1.0 - 0.48 * c, 1.0 + 0.34 * c)
        col = h.brightness(col, crown)
        gap = h.maprange(clump, 0.42, 0.30, 0.0, 1.0)
        col = h.mixc(h.math("MULTIPLY", gap, 0.60), col, hexcol(pal["dark"]))
        # second finer crown layer (individual trees ~6 m) adds crisp forest grain
        spire = h.maprange(h.noise(h.offset(pos, -11.0, 4.0, 8.0), 0.185, 2.5, 0.72), 0.34, 0.66,
                           1.0 - 0.22 * c, 1.0 + 0.22 * c)
        col = h.brightness(col, spire)
        # fine crown speckle (~3 m) so distant canopy reads as stippled treetops, world-space X/Z
        speck = h.noise(h.vmul(h.offset(pos, 9.0, 21.0, 5.0), 1.0, 0.0, 1.0), 0.36, 2.5, 0.70, 0.15)
        col = h.brightness(col, h.maprange(speck, 0.34, 0.68, 1.0 - 0.15 * c, 1.0 + 0.15 * c))
        # sharp individual crown dots (~2 m): thresholded noise gives crisp dark/bright treetop stipple
        dots = h.noise(h.vmul(h.offset(pos, -6.0, 15.0, 9.0), 1.0, 0.0, 1.0), 0.52, 2.0, 0.65, 0.10)
        col = h.brightness(col, h.maprange(dots, 0.44, 0.60, 1.0 - 0.24 * c, 1.0 + 0.16 * c))
        # warm low-sun grazing specks on the sunward side of the forest
        sunf = h.maprange(h.noise(h.offset(pos, 7.0, 13.0, 3.0), 0.060, 3.0, 0.65), 0.48, 0.70, 0.0, 1.0)
        sunf = h.math("MULTIPLY", sunf, h.maprange(clump, 0.44, 0.66, 0.0, 1.0))
        col = h.mixc(h.math("MULTIPLY", sunf, 0.32 if key == "near" else 0.22), col, hexcol(pal["warm"]))
        tint = h.maprange(h.noise(h.offset(pos, -13.0, 7.0, 2.0), 0.055, 3.0, 0.65), 0.40, 0.66, 0.0, 0.24)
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
    # top-light rim on sun-facing crests: upward-facing faces near the crown pick up warm crest light
    rim = h.maprange(nz, 0.80, 0.985, 0.0, 0.30)
    rim = h.math("MULTIPLY", rim, form)
    col = h.mixc(rim, col, hexcol(pal["rim"]))
    # extra cool violet tint on shaded slopes for the far rock ridges
    if rock_ridge:
        shf = h.maprange(ldot.outputs["Value"], 0.25, -0.20, 0.0, 1.0)
        col = h.mixc(h.math("MULTIPLY", shf, 0.26 if key == "far" else 0.16), col, hexcol(pal["shadow"]))
    else:
        # warm low-sun patches only on the sun-facing upper forest ridges (not camo blotches mid-slope)
        wp = h.noise(h.offset(pos, 4.0, -11.0, 6.0), 0.013, 3.0, 0.65, 0.4)
        wm = h.math("MULTIPLY", h.maprange(ldot.outputs["Value"], 0.15, 0.78, 0.0, 1.0),
                    h.maprange(wp, 0.52, 0.72, 0.0, 1.0))
        wm = h.math("MULTIPLY", wm, h.maprange(pz, 12.0 if key == "near" else 17.0, 48.0, 0.15, 1.0))
        wm = h.math("MULTIPLY", wm, h.maprange(speck, 0.36, 0.68, 0.35, 1.0))
        col = h.mixc(h.math("MULTIPLY", wm, 0.55 if key == "near" else 0.34), col, hexcol(pal["warm"]))

    # aerial haze: stronger with world-y distance and toward the band's base (valley mist)
    y_f = h.maprange(py, pal["y_far"], pal["y_near"], 1.0, 0.0)
    hf = h.math("ADD", pal["haze"],
                h.math("MULTIPLY", y_f, pal["haze_span"][0] - pal["haze_span"][1]))
    # low valley mist pooled in patches along x (not an even stripe across the whole band)
    mlo, mhi = pal["mist_span"]
    mist = h.maprange(pz, mlo, mhi, pal["mist"], 0.0)
    po = h.vmul(h.offset(pos, 3.0, -8.0, 5.0), 0.55, 1.0, 2.4)
    pool = h.noise(po, 0.0085, 3.0, 0.62, 0.35)
    mist = h.math("MULTIPLY", mist, h.maprange(pool, 0.44, 0.66, 0.0, 1.35), clamp=True)
    drift = h.noise(h.vmul(po, 1.0, 1.0, 2.4), 0.011, 3.5, 0.62, 0.3)
    mist = h.math("MULTIPLY", mist, h.maprange(drift, 0.34, 0.70, 0.25, 1.25), clamp=True)
    hf = h.math("ADD", hf, mist, clamp=True)
    hf = h.math("ADD", hf, h.math("MULTIPLY", h.math("SUBTRACT", enoise, 0.5), 0.14), clamp=True)
    col = h.mixc(hf, col, hexcol(pal["haze_col"]))

    # bump: canopy crown / gully roughness
    bn = h.noise(h.offset(pos, 2.0, 8.0, 0.0), 0.07, 3.0, 0.7)
    bf = h.noise(h.offset(pos, -5.0, 1.0, 9.0), 0.22, 2.0, 0.6)
    bh = h.math("ADD", bn, h.math("MULTIPLY", bf, 0.55))
    bump = h.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = _BUMP[key][0]
    bump.inputs["Distance"].default_value = _BUMP[key][1]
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
    if not rock_ridge:
        col = h.brightness(col, 1.28)
    h.L(col, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = pal["emis"]
    m["no_haze"] = True
    return m


# ------------------------------------------------------------------ valley fog cards

# Soft mist banks in free air IN FRONT of the hills (y -720) so no card ever cuts through terrain;
# one extra bank floats just above the near crest in the saddle between the near and mid ridges.
# (x, y, z, width, height, seed, opacity, c_low, c_high)
_FOG_CARDS = [
    (-180.0, -540.0, 22.0, 1150.0, 96.0, 3, 0.20, "#96a0b8", "#b6b0c4"),   # cool far-shore mist veil
    (-345.0, -590.0, 40.0, 720.0, 108.0, 7, 0.15, "#8e99b4", "#a9a6be"),   # gully bank on screen-right
    (-95.0, -625.0, 48.0, 680.0, 102.0, 11, 0.14, "#8e99b4", "#aeacbe"),   # gully bank on screen-left
    (-250.0, -665.0, 24.0, 1000.0, 80.0, 17, 0.24, "#9aa4bc", "#cdb4b4"),  # low calm band: cool -> rose top
]


def _fog_card_mat(k):
    name = "town_hills_fog_%d" % k
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    h = _NT(nt)
    out = h.node("ShaderNodeOutputMaterial")
    tc = h.node("ShaderNodeTexCoord")
    sep = h.node("ShaderNodeSeparateXYZ")
    h.L(tc.outputs["UV"], sep.inputs[0])
    u, v = sep.outputs["X"], sep.outputs["Y"]
    # edge fade left/right (1 in the middle, 0 at the ends)
    ex = h.math("SUBTRACT", 1.0, h.math("ABSOLUTE", h.math("MULTIPLY", h.math("SUBTRACT", u, 0.5), 2.0)))
    env_x = h.maprange(ex, 0.0, 0.62, 0.0, 1.0)
    # soft bottom edge, wispy top: rises gently, long tail off toward the top (no hard stripe)
    env_v = h.math("MULTIPLY", h.maprange(v, 0.0, 0.38, 0.0, 1.0), h.maprange(v, 0.30, 1.0, 1.0, 0.0))
    # anisotropic billow noise in uv space (broken wisps, not wide flat ribbons)
    seed = _FOG_CARDS[k][5]
    vec = h.node("ShaderNodeCombineXYZ")
    h.L(h.math("ADD", h.math("MULTIPLY", u, 2.6), seed * 0.37), vec.inputs["X"])
    h.L(h.math("MULTIPLY", v, 6.5), vec.inputs["Y"])
    vec.inputs["Z"].default_value = seed * 0.61
    n = h.node("ShaderNodeTexNoise", noise_dimensions="3D")
    h.L(vec.outputs[0], n.inputs["Vector"])
    n.inputs["Scale"].default_value = 1.0
    n.inputs["Detail"].default_value = 3.0
    n.inputs["Roughness"].default_value = 0.58
    n.inputs["Distortion"].default_value = 0.45
    n2 = h.node("ShaderNodeTexNoise", noise_dimensions="3D")
    vec2 = h.node("ShaderNodeCombineXYZ")
    h.L(h.math("ADD", h.math("MULTIPLY", u, 6.5), seed * 1.13), vec2.inputs["X"])
    h.L(h.math("MULTIPLY", v, 9.0), vec2.inputs["Y"])
    vec2.inputs["Z"].default_value = seed * 0.29
    h.L(vec2.outputs[0], n2.inputs["Vector"])
    n2.inputs["Scale"].default_value = 1.0
    n2.inputs["Detail"].default_value = 2.0
    n2.inputs["Roughness"].default_value = 0.55
    wisp = h.maprange(h.math("ADD", h.math("MULTIPLY", n.outputs["Fac"], 0.68),
                             h.math("MULTIPLY", n2.outputs["Fac"], 0.32)),
                      0.36, 0.68, 0.0, 1.0)
    # large low-frequency patch mask breaks each card into uneven drifting banks (no flat stripe)
    pv = h.node("ShaderNodeCombineXYZ")
    h.L(h.math("ADD", h.math("MULTIPLY", u, 1.4), seed * 0.53), pv.inputs["X"])
    h.L(h.math("ADD", h.math("MULTIPLY", v, 1.6), seed * 0.21), pv.inputs["Y"])
    pv.inputs["Z"].default_value = seed * 0.77
    pn = h.node("ShaderNodeTexNoise", noise_dimensions="3D")
    h.L(pv.outputs[0], pn.inputs["Vector"])
    pn.inputs["Scale"].default_value = 1.0
    pn.inputs["Detail"].default_value = 2.0
    pn.inputs["Roughness"].default_value = 0.55
    wisp = h.math("MULTIPLY", wisp, h.maprange(pn.outputs["Fac"], 0.34, 0.62, 0.15, 1.0), clamp=True)
    alpha = h.math("MULTIPLY", h.math("MULTIPLY", env_x, env_v), wisp)
    op = _FOG_CARDS[k][6]
    alpha = h.math("MULTIPLY", alpha, op)
    # colour: warmer/peach low, mauve high
    cmix = h.node("ShaderNodeMix", data_type="RGBA")
    h.L(h.maprange(v, 0.0, 0.8, 0.0, 1.0), cmix.inputs[0])
    cmix.inputs[6].default_value = hexcol(_FOG_CARDS[k][7])
    cmix.inputs[7].default_value = hexcol(_FOG_CARDS[k][8])
    em = h.node("ShaderNodeEmission")
    h.L(cmix.outputs[2], em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.0
    tr = h.node("ShaderNodeBsdfTransparent")
    mix = h.node("ShaderNodeMixShader")
    h.L(alpha, mix.inputs[0])
    h.L(tr.outputs[0], mix.inputs[1])
    h.L(em.outputs[0], mix.inputs[2])
    h.L(mix.outputs[0], out.inputs["Surface"])
    for attr, val in (("surface_render_method", "BLENDED"), ("use_backface_culling", False),
                      ("use_transparency_overlap", True), ("blend_method", "BLEND")):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
    m["no_haze"] = True
    return m


def _fog_cards():
    objs = []
    for k, (x, y, z, w, hgt, seed, op, c0, c1) in enumerate(_FOG_CARDS):
        hw, hh = w / 2.0, hgt / 2.0
        me = bpy.data.meshes.new("him_fog_card_%d" % k)
        me.from_pydata([(-hw, 0.0, -hh), (hw, 0.0, -hh), (hw, 0.0, hh), (-hw, 0.0, hh)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name="UVMap")
        for li, co in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[li].uv = co
        me.materials.append(_fog_card_mat(k))
        me.update()
        ob = bpy.data.objects.new("him_fog_card_%d" % k, me)
        ob.location = (x, y, z)
        for a in ("visible_shadow", "visible_diffuse", "visible_glossy"):
            try:
                setattr(ob, a, False)
            except Exception:
                pass
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    return objs


def build(origin=(0.0, 0.0, 0.0), scale=1.0, yaw=0.0):
    """Add the layered foothill / ridge meshes and pooled valley fog cards. Returns the created objects.

    origin/scale/yaw transform the whole band set (yaw in degrees about +Z); defaults leave the
    pokhara_town placement untouched.
    """
    if scale <= 0.0:
        raise ValueError("himalaya_hills: scale must be > 0")
    if bpy is None:
        raise RuntimeError("himalaya_hills.build() requires Blender (bpy)")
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
    objs.extend(_fog_cards())
    if tuple(origin) != (0.0, 0.0, 0.0) or scale != 1.0 or yaw != 0.0:
        from mathutils import Matrix
        xf = (Matrix.Translation(origin) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
              @ Matrix.Scale(scale, 4))
        bpy.context.view_layer.update()
        for ob in objs:
            ob.matrix_world = xf @ ob.matrix_world.copy()
        bpy.context.view_layer.update()
    return objs

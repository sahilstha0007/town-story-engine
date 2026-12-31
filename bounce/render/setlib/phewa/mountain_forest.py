"""mountain_forest: cheap conifer belt along the mid/far foothill ridges (Pokhara backdrop).

The hill bands in ``himalaya_hills`` are smooth shaded heightfields; at 1080x1920 portrait
distance their ridges read as bare gradients. This module adds one merged low-poly mesh of
conifer silhouettes (treeline rows near the crest + clustered groves on the upper front flanks
of ``him_hills_mid`` and ``him_hills_far``) to break those ridges.

Pure-Python ``tree_layout(seed=0)`` returns ~600-680 deterministic tuples
``(x, y, z, height, radius, variant, seed)``.  ``build(rng=None, lk=None)`` builds one merged
mesh ``him_forest_belt`` (2 stacked 5-sided cones per tree, closed bases: 12 verts / 16 tris
each, <= ~8.2k verts for the layout) with two flat-shaded Principled pine materials (no
emission, no ``no_haze`` so the scene grade/aerial haze lifts them).  No shadow casting.

Geometry sampling: ``_geometry()`` lazily imports ``himalaya_hills`` inside functions (its bpy
import is guarded as of the current tree, so this works in pure Python too) and falls back to a
copy of the current mid/far ``_BANDS`` / crest / ``_band_z`` math below if that import ever
fails (e.g. bpy missing), so the layout follows the rendered hill surfaces either way.

Note on world-y extents: trees sit on the actual band surfaces.  ``him_hills_mid`` spans
front_y -950 -> crest_y -1330 and ``him_hills_far`` front_y -1350 -> crest_y -1680, so tree
y values lie roughly in [-1700, -1000], NOT in the [-1300, -450] range sketched in the task.
(The near band is the one in [-1250, -720].)

Blender entry (wire in pokhara_town after himalaya_hills.build(), before parenting backdrop):

    from phewa import mountain_forest
    _him_objs += list(mountain_forest.build() or ())   # then parent to town_backdrop
"""
import math
import random

try:
    import bpy
except ImportError:
    bpy = None

PREFIX = "him_forest_"
OBJECT_NAME = "him_forest_belt"

X0, X1 = -1700.0, 1700.0
X_LO, X_HI = -1300.0, 1300.0          # inside the 320-unit edge taper so trees stay above the lake
Z_MIN = 5.0                           # skip tapered band ends / low toes

TREE_SIDES = 5
TREE_TIERS = 2
# each cone tier: ring of TREE_SIDES verts + 1 apex; base cap is an n-gon (no extra verts)
VERTS_PER_TREE = TREE_TIERS * (TREE_SIDES + 1)              # 12
TRIS_PER_TREE = TREE_TIERS * (TREE_SIDES + (TREE_SIDES - 2))  # 16 (5 side tris + 3 for the 5-gon cap)
MAX_VERTS = 12000

MAT_NAMES = ("him_forest_pine_dark", "him_forest_pine_teal")
# (ramp low, ramp high); centre ~ #20362f for dark, slightly lighter/teal for the second
MAT_COLORS = (("#14241f", "#2a443a"), ("#1b3330", "#345853"))


def _hexcol(h, a=1.0):
    """sRGB hex -> linear RGBA (same transform as sets.hexcol)."""
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
    return (c[0], c[1], c[2], a)


# ------------------------------------------------------------------ fallback hill geometry
# Exact copy of himalaya_hills constants/math (mid + far bands) for when himalaya_hills cannot
# be imported because bpy is absent.  Keep in sync if the hill bands are reshaped.

_HEIGHT_SCALE = 0.56

_FB_BANDS = [
    dict(name="him_hills_mid", seed=47, nx=760, front_y=-950.0, crest_y=-1330.0, back_y=-1580.0,
         hscale=1.35, base=70.0, bumps=[(-610.0, 40.0, 80.0), (-480.0, 46.0, 80.0), (-350.0, 38.0, 75.0),
                       (-205.0, 62.0, 75.0), (-90.0, 58.0, 80.0), (280.0, 60.0, 170.0),
                       (560.0, 44.0, 130.0), (900.0, 70.0, 300.0), (-1050.0, 64.0, 300.0),
                       (-1500.0, 66.0, 320.0), (1400.0, 70.0, 320.0)],
         noise=14.0, wiggle=6.0, spur=0.55, gully=0.44, depth_wiggle=0.45, roll=10.0, crest_spur=1.15),
    dict(name="him_hills_far", seed=83, nx=760, front_y=-1350.0, crest_y=-1680.0, back_y=-1950.0,
         hscale=1.55, base=85.0, bumps=[(-720.0, 60.0, 90.0), (-600.0, 75.0, 85.0), (-450.0, 105.0, 85.0),
                       (-300.0, 60.0, 90.0), (-160.0, 95.0, 85.0), (-40.0, 80.0, 90.0),
                       (260.0, 84.0, 160.0), (560.0, 86.0, 200.0), (1020.0, 80.0, 300.0),
                       (-1150.0, 78.0, 300.0), (-1500.0, 66.0, 300.0), (1420.0, 80.0, 320.0)],
         noise=4.5, wiggle=2.0, spur=0.46, gully=0.40, depth_wiggle=0.20, roll=3.0, crest_spur=0.55),
]


def _fb_hash(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return n / 4294967295.0


def _fb_vnoise(x, y, seed):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    fx = fx * fx * (3.0 - 2.0 * fx)
    fy = fy * fy * (3.0 - 2.0 * fy)
    a = _fb_hash(ix, iy, seed)
    b = _fb_hash(ix + 1, iy, seed)
    c = _fb_hash(ix, iy + 1, seed)
    d = _fb_hash(ix + 1, iy + 1, seed)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def _fb_ridged(x, y, seed, octaves=3):
    s, amp, f, tot = 0.0, 0.5, 1.0, 0.0
    for i in range(octaves):
        n = _fb_vnoise(x * f, y * f, seed + i * 31)
        r = 1.0 - abs(2.0 * n - 1.0)
        s += amp * r * r
        tot += amp
        amp *= 0.5
        f *= 2.1
    return s / tot


def _fb_crest_h(x, band):
    h = band["base"]
    for c, amp, w in band["bumps"]:
        d = (x - c) / w
        h += amp * math.exp(-d * d)
    s = band["seed"]
    n = _fb_ridged(x * 0.0036, 3.1, s, 2)
    h += band["noise"] * (1.6 * n - 0.35)
    n2 = _fb_ridged(x * 0.010, 7.3, s + 12, 2)
    h += band["noise"] * 0.22 * (n2 - 0.5)
    cs = band.get("crest_spur", 0.0)
    if cs:
        sp = _fb_ridged(x * 0.0062 + s * 0.13, 4.7, s + 41, 3)
        sd = _fb_ridged(x * 0.0044 + s * 0.29, 8.3, s + 53, 2)
        h += cs * band["noise"] * (sp - 0.42) * (0.65 + 0.35 * sd)
    w = 1.0 * _fb_vnoise(x * 0.007, 5.0, s + 2) + 0.5 * _fb_vnoise(x * 0.017, 9.0, s + 4)
    h += band["wiggle"] * (w - 0.74)
    h += band["roll"] * (2.0 * _fb_vnoise(x * 0.028, 2.3, s + 21) - 1.0)
    h += 2.2 * (0.6 * _fb_vnoise(x * 0.045, 1.7, s + 33) + 0.4 * _fb_vnoise(x * 0.12, 3.1, s + 37) - 0.5)
    h = max(8.0, h)
    return 8.0 + (h - 8.0) * _HEIGHT_SCALE * band["hscale"]


def _fb_crest_y(x, band):
    s, dw = band["seed"], band["depth_wiggle"]
    return band["crest_y"] + dw * (72.0 * math.sin(x * 0.0021 + s)
                                   + 30.0 * math.sin(x * 0.0053 + s * 1.9))


def _fb_edge_taper(x, z, w=320.0):
    e = max(0.0, min(1.0, min(x - X0, X1 - x) / w))
    e = e * e * (3.0 - 2.0 * e)
    return z * e - 3.0 * (1.0 - e)


def _fb_band_z(x, y, band):
    front_y, back_y, s = band["front_y"], band["back_y"], band["seed"]
    cy = _fb_crest_y(x, band)
    ch = _fb_crest_h(x, band)
    if y >= cy:
        t = max(0.0, min(1.0, (y - front_y) / (cy - front_y)))
        prof = 0.34 * t + 0.66 * (t * t * (3.0 - 2.0 * t))
        xx, sy = x * 0.88 + s * 0.37, y * 0.42
        sp = _fb_ridged(xx * 0.0075, sy * 0.0042, s + 5, 3)
        sp2 = _fb_ridged(xx * 0.017 + s * 0.19, sy * 0.0085, s + 15, 2)
        gl = _fb_ridged((x * 1.15 + s * 13.0) * 0.026, y * 0.0075, s + 27, 3)
        fine = _fb_vnoise(x * 0.024 + s, y * 0.016, s + 9)
        env = (0.30 + 0.70 * t) * (1.0 - 0.95 * t ** 6)
        mod = 1.0 + (band["spur"] * (sp - 0.48) + band["spur"] * 0.6 * (sp2 - 0.48)
                     + band["gully"] * (gl - 0.46) + 0.22 * (fine - 0.5)) * env
        return _fb_edge_taper(x, ch * prof * mod)
    q = max(0.0, min(1.0, (y - cy) / (back_y - cy)))
    prof = (1.0 - q) ** 1.7
    return _fb_edge_taper(x, ch * prof * (0.9 + 0.2 * _fb_vnoise(x * 0.008, y * 0.006, s + 3)))


def _geometry():
    """(bands, crest_h, crest_y, band_z, x0, x1) from himalaya_hills if importable, else fallback."""
    try:
        import himalaya_hills as hh
        return hh._BANDS, hh._crest_h, hh._crest_y, hh._band_z, hh.X0, hh.X1
    except Exception:
        return _FB_BANDS, _fb_crest_h, _fb_crest_y, _fb_band_z, X0, X1


# ------------------------------------------------------------------ pure layout

def _clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def _pick_band(bands, key):
    for b in bands:
        name = b.get("name", "")
        if name == "him_hills_" + key or name == key:
            return b
    return None


def tree_layout(seed=0):
    """Deterministic forest layout on the mid/far hill bands.

    Returns a list of ``(x, y, z, height, radius, variant, seed)`` tuples:
    x in the band span, y on the band's upper front flank or crest row, z = band surface height,
    height 7..18, radius 2.5..5.5, variant 0 (dark pine) / 1 (teal), seed per-tree int.
    Roughly 55% of trees form treeline clusters hugging the crest, the rest groves on the
    upper front slope (t 0.45..0.985 of front_y -> crest_y).
    """
    bands, crest_h, crest_y, band_z, x0, x1 = _geometry()
    x_lo, x_hi = max(X_LO, x0), min(X_HI, x1)
    if x_hi <= x_lo:
        x_lo, x_hi = x0, x1
    rng = random.Random(int(seed))
    mid = _pick_band(bands, "mid")
    far = _pick_band(bands, "far")
    targets = []
    if mid is not None:
        targets.append((mid, rng.randint(280, 320)))
    if far is not None:
        targets.append((far, rng.randint(320, 360)))
    if not targets:
        raise RuntimeError("mountain_forest: no mid/far hill bands found")
    if len(targets) == 1:
        targets = [(targets[0][0], rng.randint(600, 660))]

    out = []
    for band, target in targets:
        front_y = float(band["front_y"])
        made = 0
        guard = 0
        limit = target * 30
        while made < target and guard < limit:
            guard += 1
            ridge = rng.random() < 0.55
            xc = rng.uniform(x_lo, x_hi)
            if ridge:
                n = rng.randint(3, 9)
                spread = rng.uniform(8.0, 34.0)
                h_c = rng.uniform(8.0, 15.5)
                t_c = None
            else:
                n = rng.randint(4, 11)
                spread = rng.uniform(16.0, 48.0)
                h_c = rng.uniform(9.5, 17.0)
                t_c = rng.uniform(0.56, 0.93)
            teal_bias = rng.random() < 0.28
            for _ in range(n):
                if made >= target:
                    break
                x = _clamp(rng.gauss(xc, spread), x_lo, x_hi)
                cy = crest_y(x, band)
                if ridge:
                    # treeline row: slightly behind (-8) to in front (+20) of the crest
                    y = cy + rng.uniform(-8.0, 20.0)
                else:
                    t = _clamp(t_c + rng.gauss(0.0, 0.06), 0.45, 0.985)
                    y = front_y + t * (cy - front_y)
                z = band_z(x, y, band)
                if z < Z_MIN or z > crest_h(x, band) + 4.0:
                    continue
                height = _clamp(rng.gauss(h_c, 2.0), 7.0, 18.0)
                radius = _clamp(height * rng.uniform(0.28, 0.36), 2.5, 5.5)
                variant = 1 if rng.random() < (0.46 if teal_bias else 0.30) else 0
                tseed = rng.randrange(1 << 30)
                out.append((round(x, 3), round(y, 3), round(z, 3), round(height, 3),
                            round(radius, 3), variant, tseed))
                made += 1
    out.sort(key=lambda t: (t[0], t[1], t[5], t[6]))
    return out


def geometry_counts(layout):
    """(verts, tris) of the merged mesh produced from ``layout`` (2 closed 5-sided cone tiers/tree)."""
    n = len(layout)
    return (n * VERTS_PER_TREE, n * TRIS_PER_TREE)


# ------------------------------------------------------------------ Blender build

def _cleanup():
    for ob in list(bpy.data.objects):
        if ob.name.startswith(PREFIX):
            bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        if getattr(me, "users", 0) == 0 and me.name.startswith(PREFIX):
            bpy.data.meshes.remove(me)
    for mat in list(bpy.data.materials):
        if getattr(mat, "users", 0) == 0 and mat.name.startswith(PREFIX):
            bpy.data.materials.remove(mat)


def _pine_mat(name, c0, c1):
    m = bpy.data.materials.get(name)
    if m is not None:
        try:
            if "no_haze" in m:
                del m["no_haze"]
        except Exception:
            pass
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None:
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if out is None:
            out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(b.outputs[0], out.inputs["Surface"])

    # world-space 3D noise variation (stands -> needle clumps); no emission; haze left to scene
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    try:
        noise.noise_dimensions = "3D"
    except Exception:
        pass
    for key, val in (("Scale", 0.13), ("Detail", 2.0), ("Roughness", 0.55), ("Distortion", 0.25)):
        try:
            noise.inputs[key].default_value = val
        except Exception:
            pass
    nt.links.new(geo.outputs["Position"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position = 0.34
    el[0].color = _hexcol(c0)
    el[1].position = 0.66
    el[1].color = _hexcol(c1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    try:
        b.inputs["Roughness"].default_value = 0.95
    except Exception:
        pass
    for key in ("Specular IOR Level", "Specular"):
        try:
            b.inputs[key].default_value = 0.10
            break
        except Exception:
            pass
    for key, val in (("Emission Strength", 0.0), ("Emission Color", (0.0, 0.0, 0.0, 1.0))):
        try:
            b.inputs[key].default_value = val
        except Exception:
            pass
    return m


def _mesh_from_layout(layout):
    verts = []
    faces = []
    fmat = []
    for x, y, z, height, radius, variant, tseed in layout:
        ang0 = (int(tseed) % 360) * math.pi / 180.0
        mi = 1 if int(variant) & 1 else 0
        # lower skirt cone (sunk 0.5 into the slope) + narrower upper cone overlapping it
        for bz, r, az in ((z - 0.5, radius, z + height * 0.72),
                          (z + height * 0.34, radius * 0.58, z + height)):
            ring = len(verts)
            for k in range(TREE_SIDES):
                a = ang0 + 2.0 * math.pi * k / TREE_SIDES
                verts.append((x + r * math.cos(a), y + r * math.sin(a), bz))
            apex = len(verts)
            verts.append((x, y, az))
            for k in range(TREE_SIDES):
                k2 = (k + 1) % TREE_SIDES
                faces.append((ring + k, ring + k2, apex))
                fmat.append(mi)
            # closed base cap (reversed ring) so the tier is not see-through from below
            faces.append(tuple(ring + k for k in range(TREE_SIDES - 1, -1, -1)))
            fmat.append(mi)
    me = bpy.data.meshes.new(OBJECT_NAME)
    me.from_pydata(verts, [], faces)
    for p, mi in zip(me.polygons, fmat):
        p.material_index = mi
        p.use_smooth = False
    me.update()
    return me


def build(rng=None, lk=None):
    """Add/replace the merged conifer belt mesh. Returns [object]. Requires Blender (bpy)."""
    if bpy is None:
        raise RuntimeError("mountain_forest.build requires Blender (bpy is unavailable)")
    _cleanup()
    layout = tree_layout(0)
    max_trees = MAX_VERTS // VERTS_PER_TREE
    if len(layout) > max_trees:
        step = len(layout) / float(max_trees)
        layout = [layout[int(i * step)] for i in range(max_trees)]
    me = _mesh_from_layout(layout)
    for name, (c0, c1) in zip(MAT_NAMES, MAT_COLORS):
        me.materials.append(_pine_mat(name, c0, c1))
    ob = bpy.data.objects.new(OBJECT_NAME, me)
    try:
        ob.visible_shadow = False
    except Exception:
        pass
    bpy.context.scene.collection.objects.link(ob)
    return [ob]

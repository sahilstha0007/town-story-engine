"""town_atmosphere: subtle static aerial-depth mist sheets for the Phewa town set (EEVEE, no volumes).

Pure helpers (no bpy, unittest-able):
    haze_factor(distance, start=45.0, scale=150.0, max=0.40) -> float
    mist_alpha(height, layer_alpha=0.12, falloff=1.0) -> float
    layer_layout(lk=None) -> list[dict]

Blender:
    build(rng=None, lk=None, PM=None) -> {"layers", "materials", "objects"}
        Idempotent: replaces every `town_atm_*` object/material (and orphan meshes). Shared blended
        Emission+Transparent materials with UV edge fade + noise breakup; never hazed, no shadows.
    apply(lk=None) -> {"haze": ...}   (read-only stub)
"""
import math

try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

try:
    from . import lake as _lake
except ImportError:
    try:
        import lake as _lake
    except Exception:  # pragma: no cover - lake is optional
        _lake = None

PREFIX = "town_atm_"
DEFAULT_COLOR = "#dba98c"
WATER_Z = 0.02
SHORE_Y = -12.0
HERO_GHAT_HALF = 30.0
EMISSION_STRENGTH = 0.55
ALPHA_TIERS = ((0.075, 0.065), (0.10, 0.09), (1.0, 0.13))


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def haze_factor(distance, start=45.0, scale=150.0, max=0.40):
    """Aerial haze mix factor: 0 at/before `start`, exponential approach to `max` (sets.apply_haze)."""
    d = float(distance)
    s = float(start)
    if d <= s or max <= 0.0:
        return 0.0
    sc = float(scale)
    if sc <= 0.0:
        return float(max)
    return float(max) * (1.0 - math.exp(-(d - s) / sc))


def mist_alpha(height, layer_alpha=0.12, falloff=1.0):
    """Low-fog opacity: layer_alpha at height 0, exponential decay upward, 0 below 0."""
    h = float(height)
    if h < 0.0:
        return 0.0
    a = max(0.0, float(layer_alpha))
    f = max(0.0, float(falloff))
    if f == 0.0:
        return a
    val = a * math.exp(-f * h)
    return clamp(val, 0.0, a)


def _shore_y(x):
    if _lake is not None:
        try:
            return float(_lake.shore_y(x))
        except Exception:
            pass
    return SHORE_Y


def _haze_color(lk):
    try:
        hz = lk.get("haze") if lk else None
        c = hz.get("color") if hz else None
        if isinstance(c, str) and c.startswith("#") and len(c) in (7,):
            return c
    except Exception:
        pass
    return DEFAULT_COLOR


def layer_layout(lk=None):
    """Deterministic 6-sheet mist layout: far-lake bands, shore wisps, north back-town band, side bank."""
    color = _haze_color(lk)
    sx_w = -165.0
    sx_e = 165.0
    side_x = -390.0
    raw = [
        dict(name="town_atm_far_lake_a", kind="far_lake",
             center=(-140.0, -300.0, 0.16), size=(760.0, 170.0), height=1.2,
             alpha=0.09, yaw=0.0, color=color),
        dict(name="town_atm_far_lake_b", kind="far_lake",
             center=(160.0, -590.0, 0.22), size=(860.0, 200.0), height=1.8,
             alpha=0.13, yaw=0.0, color=color),
        dict(name="town_atm_shore_west", kind="shore",
             center=(sx_w, _shore_y(sx_w) - 6.0, 0.35), size=(180.0, 22.0), height=0.8,
             alpha=0.07, yaw=0.0, color=color),
        dict(name="town_atm_shore_east", kind="shore",
             center=(sx_e, _shore_y(sx_e) - 6.0, 0.32), size=(150.0, 20.0), height=0.7,
             alpha=0.06, yaw=0.0, color=color),
        dict(name="town_atm_town_back", kind="town_back",
             center=(10.0, 182.0, 4.8), size=(560.0, 70.0), height=4.0,
             alpha=0.085, yaw=0.0, color=color),
        dict(name="town_atm_valley_west", kind="valley",
             center=(side_x, _shore_y(side_x) + 12.0, 2.4), size=(210.0, 80.0), height=2.6,
             alpha=0.08, yaw=0.0, color=color),
    ]
    return raw


def _hex_lin(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
    return (c[0], c[1], c[2], a)


def _alpha_tier(alpha):
    for hi, val in ALPHA_TIERS:
        if alpha <= hi:
            return val
    return ALPHA_TIERS[-1][1]


def _math(nt, op, a=None, b=None, c=None, clamp_=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp_
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = float(v)
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _mrange(nt, val, fmin, fmax, tmin, tmax):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.clamp = True
    n.inputs["From Min"].default_value = fmin
    n.inputs["From Max"].default_value = fmax
    n.inputs["To Min"].default_value = tmin
    n.inputs["To Max"].default_value = tmax
    nt.links.new(val, n.inputs["Value"])
    return n.outputs["Result"]


def _make_material(name, color, alpha):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links.new
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    rgb = _hex_lin(color)
    em.inputs["Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    em.inputs["Strength"].default_value = EMISSION_STRENGTH
    L(tr.outputs[0], mix.inputs[1])
    L(em.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.2
    nz.inputs["Detail"].default_value = 2.5
    nz.inputs["Roughness"].default_value = 0.55
    L(tc.outputs["UV"], nz.inputs["Vector"])
    nfac = _mrange(nt, nz.outputs["Fac"], 0.28, 0.72, 0.25, 1.0)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["UV"], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]
    # radial-ish edge fade: fade in from each border over 22% of the sheet
    du_in = _mrange(nt, u, 0.0, 0.22, 0.0, 1.0)
    du_out = _mrange(nt, u, 0.78, 1.0, 1.0, 0.0)
    dv_in = _mrange(nt, v, 0.0, 0.22, 0.0, 1.0)
    dv_out = _mrange(nt, v, 0.78, 1.0, 1.0, 0.0)
    edge = _math(nt, "MULTIPLY", du_in, du_out, clamp_=True)
    edge = _math(nt, "MULTIPLY", edge, dv_in, clamp_=True)
    edge = _math(nt, "MULTIPLY", edge, dv_out, clamp_=True)
    # elliptical shaping (keeps corners dark so cards never read as rectangles)
    dx = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", u, 0.5), 2.0)
    dy = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v, 0.5), 2.0)
    cb = nt.nodes.new("ShaderNodeCombineXYZ")
    L(dx, cb.inputs[0])
    L(dy, cb.inputs[1])
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    L(cb.outputs[0], ln.inputs[0])
    rad = _mrange(nt, ln.outputs["Value"], 0.25, 1.0, 1.0, 0.0)
    edge = _math(nt, "MULTIPLY", edge, rad, clamp_=True)
    fac = _math(nt, "MULTIPLY", edge, nfac, clamp_=True)
    fac = _math(nt, "MULTIPLY", fac, float(alpha), clamp_=True)
    L(fac, mix.inputs[0])

    for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
    m.use_backface_culling = False
    try:
        m.diffuse_color = (rgb[0], rgb[1], rgb[2], float(alpha))
    except Exception:
        pass
    m["no_haze"] = True
    m["craft_atmosphere"] = True
    return m


def _clear_ours():
    for ob in list(bpy.data.objects):
        if ob.name.startswith(PREFIX):
            try:
                bpy.data.objects.remove(ob, do_unlink=True)
            except Exception:
                pass
    for me in list(bpy.data.meshes):
        if me.name.startswith(PREFIX) and getattr(me, "users", 0) == 0:
            try:
                bpy.data.meshes.remove(me)
            except Exception:
                pass
    for m in list(bpy.data.materials):
        if m.name.startswith(PREFIX):
            try:
                bpy.data.materials.remove(m)
            except Exception:
                try:
                    bpy.data.materials.remove(m, do_unlink=True)
                except Exception:
                    pass


def _make_sheet(spec, mat, idx):
    sx, sy = spec["size"]
    hx, hy = sx * 0.5, sy * 0.5
    verts = ((-hx, -hy, 0.0), (hx, -hy, 0.0), (hx, hy, 0.0), (-hx, hy, 0.0))
    me = bpy.data.meshes.new("%s%02d" % (PREFIX, idx))
    me.from_pydata(verts, [], ((0, 1, 2, 3),))
    me.update()
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", (0.0, 0.0, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0))
    me.materials.append(mat)
    ob = bpy.data.objects.new("%s%02d" % (PREFIX, idx), me)
    bpy.context.scene.collection.objects.link(ob)
    cx, cy, cz = spec["center"]
    ob.location = (cx, cy, cz)
    ob.rotation_euler = (0.0, 0.0, float(spec.get("yaw", 0.0) or 0.0))
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy"):
        try:
            setattr(ob, attr, False)
        except Exception:
            pass
    return ob


def build(rng=None, lk=None, PM=None):
    """Create the static atmospheric mist sheets; idempotent. Returns counts."""
    if bpy is None:
        raise RuntimeError("town_atmosphere.build requires bpy")
    _clear_ours()
    layout = layer_layout(lk)
    mats = {}
    nobj = 0
    for i, spec in enumerate(layout):
        color = spec.get("color") or DEFAULT_COLOR
        alpha = _alpha_tier(float(spec.get("alpha", 0.09)))
        key = (color, alpha)
        mat = mats.get(key)
        if mat is None:
            mat = _make_material("%s%d_%02d" % (PREFIX, len(mats), i), color, alpha)
            mats[key] = mat
        _make_sheet(spec, mat, i)
        nobj += 1
    return {"layers": len(layout), "materials": len(mats), "objects": nobj}


def apply(lk=None):
    """Read-only stub: atmosphere layers are baked by build(); haze params stay owned by sets."""
    return {"haze": lk.get("haze") if lk else None}

"""phewa.mountain_clouds: static soft cloud/mist veil cards around the Himalaya (EEVEE, no volumes).

Pure helpers (no bpy at import, unittest-able):
    layout(seed=0) -> list[dict]
    angular_sep_deg(point, target=SUMMIT, eye=EYE) -> float

Blender:
    build(rng=None, lk=None) -> list[objects]
        Idempotent: replaces every `him_cloud_*` object/material (and orphan meshes). Vertical
        billboards (4x2 quad grid, gentle bow/tilt) with UVs, shared blended Emission+Transparent
        materials (elliptical edge fade x horizontally stretched noise x kind alpha), never hazed,
        no shadows/diffuse/glossy. Static, deterministic; rng/lk accepted for call-site symmetry.
"""
import math
import random

try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

PREFIX = "him_cloud_"
# Hero-eye frame used by himalaya._range_ref / town_atmosphere; kept local so this module stays bpy-free.
EYE = (-14.0, -9.0, 3.6)
SUMMIT = (-1350.0, -3985.0, 1320.0)   # himalaya._DEM_PEAK (Machhapuchhre summit)
X_BOUNDS = (-3400.0, 1400.0)
Y_BOUNDS = (-4300.0, -900.0)
Z_BOUNDS = (60.0, 1700.0)

COLORS = {
    "summit_wisp": "#f3d2c0",
    "slope_veil": "#b9b8d8",
    "valley_mist": "#dba98c",
}
ALPHAS = {
    "summit_wisp": 0.16,
    "slope_veil": 0.12,
    "valley_mist": 0.26,
}
EMISSION_STRENGTH = 0.55
SUMMIT_KEEPOUT_DEG = 7.5
YAW_LIMIT_DEG = 14.0

# (name, kind, center, width, height)
_CARDS = (
    ("him_cloud_summit_wisp_a", "summit_wisp", (-2450.0, -3950.0, 1290.0), 1050.0, 190.0),
    ("him_cloud_summit_wisp_b", "summit_wisp", (-200.0, -3850.0, 1400.0), 900.0, 170.0),
    ("him_cloud_summit_wisp_c", "summit_wisp", (-2250.0, -3920.0, 1520.0), 1100.0, 150.0),
    ("him_cloud_slope_veil_a", "slope_veil", (-2550.0, -2500.0, 560.0), 1540.0, 260.0),
    ("him_cloud_slope_veil_b", "slope_veil", (-2480.0, -1750.0, 380.0), 1600.0, 220.0),
    ("him_cloud_slope_veil_c", "slope_veil", (590.0, -2600.0, 520.0), 1500.0, 240.0),
    ("him_cloud_valley_mist_a", "valley_mist", (-1900.0, -1400.0, 190.0), 2300.0, 170.0),
    ("him_cloud_valley_mist_b", "valley_mist", (250.0, -1250.0, 170.0), 2000.0, 150.0),
)
_JITTER = {   # (x, y, z) placement jitter per kind
    "summit_wisp": (55.0, 40.0, 22.0),
    "slope_veil": (55.0, 60.0, 30.0),
    "valley_mist": (70.0, 45.0, 18.0),
}


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def _unit(a, b):
    d = [b[i] - a[i] for i in range(3)]
    n = math.sqrt(sum(v * v for v in d))
    return [v / n for v in d] if n > 0.0 else [0.0, 0.0, 0.0]


def angular_sep_deg(point, target=SUMMIT, eye=EYE):
    """Angle (deg) between the eye->point and eye->target directions."""
    a, b = _unit(eye, point), _unit(eye, target)
    return math.degrees(math.acos(clamp(sum(x * y for x, y in zip(a, b)), -1.0, 1.0)))


def _face_yaw(center):
    # Z-rotation that turns the +Y card normal toward the hero eye, limited to a slight yaw.
    ang = math.degrees(math.atan2(center[0] - EYE[0], EYE[1] - center[1]))
    return clamp(ang, -YAW_LIMIT_DEG, YAW_LIMIT_DEG)


def layout(seed=0):
    """Deterministic 8-card veil layout; seed only nudges placement/yaw within safe bounds."""
    rng = random.Random(int(seed))
    out = []
    for name, kind, (bx, by, bz), width, height in _CARDS:
        jx, jy, jz = _JITTER[kind]
        x = clamp(bx + rng.uniform(-jx, jx), X_BOUNDS[0], X_BOUNDS[1])
        y = clamp(by + rng.uniform(-jy, jy), Y_BOUNDS[0], Y_BOUNDS[1])
        z = clamp(bz + rng.uniform(-jz, jz), Z_BOUNDS[0], Z_BOUNDS[1])
        if kind == "valley_mist":
            y = clamp(y, -1700.0, -1100.0)
            z = clamp(z, 120.0, 260.0)
        if kind == "summit_wisp":
            # keep the summit triangle clear even under extreme jitter
            side = 1.0 if x >= SUMMIT[0] else -1.0
            for _ in range(4):
                if angular_sep_deg((x, y, z)) >= SUMMIT_KEEPOUT_DEG:
                    break
                x = clamp(x + side * 120.0, X_BOUNDS[0], X_BOUNDS[1])
        yaw = _face_yaw((x, y, z)) + rng.uniform(-2.5, 2.5)
        out.append(dict(
            name=name, kind=kind,
            center=(x, y, z), width=float(width), height=float(height),
            yaw=float(yaw), alpha=ALPHAS[kind], color=COLORS[kind], seed=int(seed),
        ))
    return out


# ------------------------------------------------------------------ Blender


def _hex_lin(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
    return (c[0], c[1], c[2], a)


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


def _make_material(name, color, alpha, shift=0.0):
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
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.45, 1.7, 1.0)   # horizontally stretched streaks
    mp.inputs["Location"].default_value = (shift, shift * 0.37, 0.0)
    L(tc.outputs["UV"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.4
    nz.inputs["Detail"].default_value = 3.5
    nz.inputs["Roughness"].default_value = 0.55
    L(mp.outputs["Vector"], nz.inputs["Vector"])
    nfac = _mrange(nt, nz.outputs["Fac"], 0.30, 0.72, 0.22, 1.0)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["UV"], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]
    du_in = _mrange(nt, u, 0.0, 0.24, 0.0, 1.0)
    du_out = _mrange(nt, u, 0.76, 1.0, 1.0, 0.0)
    dv_in = _mrange(nt, v, 0.0, 0.28, 0.0, 1.0)
    dv_out = _mrange(nt, v, 0.72, 1.0, 1.0, 0.0)
    edge = _math(nt, "MULTIPLY", du_in, du_out, clamp_=True)
    edge = _math(nt, "MULTIPLY", edge, dv_in, clamp_=True)
    edge = _math(nt, "MULTIPLY", edge, dv_out, clamp_=True)
    # elliptical shaping keeps card corners fully transparent
    dx = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", u, 0.5), 2.0)
    dy = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v, 0.5), 2.0)
    cb = nt.nodes.new("ShaderNodeCombineXYZ")
    L(dx, cb.inputs[0])
    L(dy, cb.inputs[1])
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    L(cb.outputs[0], ln.inputs[0])
    rad = _mrange(nt, ln.outputs["Value"], 0.30, 1.0, 1.0, 0.0)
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
    m["craft_clouds"] = True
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


def _make_card(spec, mat, idx):
    w, h = spec["width"], spec["height"]
    nx, nv = 4, 2                       # 4x2 quads -> 15 verts, 8 faces
    bow = min(w, h) * 0.07
    tilt = h * 0.04 * (1.0 if idx % 2 else -1.0)
    verts, uvs, faces = [], [], []
    for j in range(nv + 1):
        v = j / float(nv)
        for i in range(nx + 1):
            u = i / float(nx)
            y = bow * math.sin(math.pi * u) * math.sin(math.pi * v) + tilt * (v - 0.5)
            verts.append(((u - 0.5) * w, y, (v - 0.5) * h))
    for j in range(nv):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
            u0, u1 = i / float(nx), (i + 1) / float(nx)
            v0, v1 = j / float(nv), (j + 1) / float(nv)
            uvs.extend((u0, v0, u1, v0, u1, v1, u0, v1))
    me = bpy.data.meshes.new(spec["name"])
    me.from_pydata(verts, [], faces)
    me.update()
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", uvs)
    me.materials.append(mat)
    ob = bpy.data.objects.new(spec["name"], me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = spec["center"]
    ob.rotation_euler = (0.0, 0.0, math.radians(float(spec.get("yaw", 0.0))))
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy"):
        try:
            setattr(ob, attr, False)
        except Exception:
            pass
    return ob


def build(rng=None, lk=None):
    """Create the static mountain veil cards; idempotent. Returns the created objects."""
    if bpy is None:
        raise RuntimeError("mountain_clouds.build requires bpy")
    del rng, lk  # static layout; args kept for call-site symmetry with other phewa builders
    _clear_ours()
    cards = layout(0)
    mats, objs = {}, []
    for i, spec in enumerate(cards):
        kind = spec["kind"]
        mat = mats.get(kind)
        if mat is None:
            mat = _make_material("%smat_%s" % (PREFIX, kind), spec["color"],
                                 spec["alpha"], shift=0.17 * len(mats))
            mats[kind] = mat
        objs.append(_make_card(spec, mat, i))
    return objs

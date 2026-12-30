"""phewa.particles: GPU-style atmosphere for the Phewa town set (rain, lake mist, crest spray,
ghat splash wisps, fireflies/embers). Deterministic in t (seconds); animated from one lifelib tick
that only writes shader Value nodes and a few object transforms / particle vertex buffers.

Public API:
    build(rng, lk) -> info dict      create phewa_* objects, materials and register the tick

Pure helpers (no bpy) are importable for tests: storm_gate, rain_count, wrap, hash01,
rain_velocity, streak_spec, mist_density, firefly_state, spray_alpha, ghat_wisp_alpha.

Design contract (see phewa/__init__.py):
  * rain     : 4,000-12,000 slanted streaks, 0 when storm <= 0.55 (default dusk has no rain),
               wrapped by 8 tiled groups moved on a shared fall cycle; longer/brighter near camera.
  * mist     : 20 soft blended low cards over y -125..-860 (far lake), slow storm-scaled drift.
  * spray    : 80 crest puffs following waves.sample() + 10 ghat splash wisps (one mesh, blends).
  * fireflies: 240 tiny warm points along reeds/willows (y -16..-7.5, x -150..150), wander+flicker.
No particle blocks the lens; no shadows; all effect materials carry no_haze=True.
"""
import math
import random

try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

try:
    from . import weather, waves
except ImportError:  # direct sys.path import of the phewa folder
    import weather
    import waves

# ------------------------------------------------------------------ constants
RAIN_ON = 0.55              # storm gate: no rain at or below this
RAIN_MIN, RAIN_MAX = 4000, 12000
RAIN_GROUPS = 8
RAIN_FALL = 17.0            # shared fall speed (m/s) for tiled wrap groups
RAIN_BOX_X = (-100.0, 100.0)
RAIN_BOX_Y = (-95.0, 35.0)
RAIN_BOX_Z = 20.0
MIST_COUNT = 20
CREST_PUFFS = 80
GHAT_WISPS = 10
FIREFLY_COUNT = 240

# reed / willow / pipal x positions from pokhara_town (fireflies gather near these)
_FF_GATHER_X = (-140.0, -128.0, -118.0, -110.0, -96.0, -86.0, -82.0, -67.0, -61.0, -53.0, -46.0,
                -39.0, -33.0, -30.5, 29.0, 31.0, 34.0, 36.0, 44.0, 48.0, 52.0, 61.0, 63.0,
                70.0, 79.0, 82.0, 96.0, 112.0, 128.0, 144.0)


# ------------------------------------------------------------------ pure helpers (tested)
def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def hash01(i, salt=0):
    """Deterministic 32-bit integer hash mapped to [0, 1); platform independent."""
    x = (int(i) * 0x9E3779B1 + int(salt) * 0x85EBCA77 + 0x165667B1) & 0xFFFFFFFF
    x ^= x >> 15
    x = (x * 0x2C1B3C6D) & 0xFFFFFFFF
    x ^= x >> 12
    x = (x * 0x297A2D39) & 0xFFFFFFFF
    x ^= x >> 15
    return x / 4294967296.0


def storm_gate(storm):
    """0 below 0.55, smoothstep up to 1 at full storm."""
    s = clamp(float(storm))
    if s <= RAIN_ON:
        return 0.0
    u = (s - RAIN_ON) / (1.0 - RAIN_ON)
    return u * u * (3.0 - 2.0 * u)


def rain_count(storm):
    """Number of rain streaks to build for weather state `storm` (0 when storm <= 0.55)."""
    s = clamp(float(storm))
    if s <= RAIN_ON:
        return 0
    u = (s - RAIN_ON) / (1.0 - RAIN_ON)
    return int(round(min(float(RAIN_MAX), RAIN_MIN + (RAIN_MAX - RAIN_MIN) * u)))


def wrap(v, lo, hi):
    """Wrap scalar v into [lo, hi) (period hi - lo)."""
    span = float(hi) - float(lo)
    if span <= 0.0:
        return float(lo)
    return float(lo) + (float(v) - float(lo)) % span


def rain_velocity(storm):
    """Wind-slanted fall velocity (vx, vy, vz) in m/s. Slant grows with storm."""
    s = clamp(float(storm))
    return 2.0 + 4.0 * s, 1.0 + 1.2 * s, -RAIN_FALL


def streak_spec(i, storm=1.0):
    """Rest placement + look of rain streak `i` (deterministic). Longer/brighter near camera (+y)."""
    s = clamp(float(storm))
    x = RAIN_BOX_X[0] + (RAIN_BOX_X[1] - RAIN_BOX_X[0]) * hash01(i, 1)
    y = RAIN_BOX_Y[0] + (RAIN_BOX_Y[1] - RAIN_BOX_Y[0]) * hash01(i, 2)
    z = RAIN_BOX_Z * hash01(i, 3)
    near = clamp((y - (-60.0)) / 45.0)          # 0 far over the lake .. 1 near the promenade
    length = (0.55 + 0.85 * near) * (0.80 + 0.45 * hash01(i, 4))
    width = (0.012 + 0.016 * near) * (0.80 + 0.40 * hash01(i, 5))
    alpha = (0.17 + 0.32 * near) * (0.70 + 0.30 * hash01(i, 6))
    vx, vy, vz = rain_velocity(s)
    speed = math.sqrt(vx * vx + vy * vy + vz * vz)
    return dict(x=x, y=y, z=z, length=length, width=width, alpha=alpha,
                vx=vx, vy=vy, vz=vz, speed=speed, near=near)


def streak_direction(storm):
    """Unit streak direction (pointing along fall velocity) plus fall speed."""
    vx, vy, vz = rain_velocity(storm)
    sp = math.sqrt(vx * vx + vy * vy + vz * vz)
    return (vx / sp, vy / sp, vz / sp), sp


def mist_density(storm):
    """Blended card opacity multiplier: subtle in default dusk (0.09..0.13), thicker in storm (<=0.36)."""
    return 0.09 + 0.27 * clamp(float(storm))


def mist_drift(storm, t, phase, amp=16.0, rate=0.05):
    """Slow horizontal drift offset for a mist card (storm scales speed and widens drift)."""
    s = clamp(float(storm))
    return amp * (0.6 + 0.8 * s) * math.sin(rate * (0.45 + 0.9 * s) * float(t) + phase)


def firefly_base(i):
    """Deterministic rest position for firefly `i`, gathered near reeds/willows/promenade trees."""
    gather = hash01(i, 11) < 0.62
    if gather:
        k = int(hash01(i, 12) * len(_FF_GATHER_X)) % len(_FF_GATHER_X)
        x = _FF_GATHER_X[k] + (hash01(i, 13) - 0.5) * 9.0
    else:
        x = -150.0 + 300.0 * hash01(i, 14)
    x = clamp(x, -150.0, 150.0)
    y = -16.0 + 8.5 * hash01(i, 15)                # -16 .. -7.5 (shore reeds -> promenade trees)
    z = 0.30 + 2.0 * hash01(i, 16)
    return x, y, z


def firefly_state(i, t, night=False):
    """Deterministic slow wander + flicker for firefly `i` at time t. Returns dict x,y,z,alpha,flicker."""
    t = float(t)
    x0, y0, z0 = firefly_base(i)
    p1, p2, p3 = hash01(i, 21) * 6.283, hash01(i, 22) * 6.283, hash01(i, 23) * 6.283
    w1 = 0.22 + 0.28 * hash01(i, 24)
    w2 = 0.31 + 0.37 * hash01(i, 25)
    x = x0 + 1.7 * math.sin(w1 * t + p1) + 0.55 * math.sin(w2 * 1.7 * t + p2)
    y = y0 + 0.75 * math.sin(w2 * t + p2) + 0.30 * math.sin(w1 * 1.3 * t + p1)
    z = z0 + 0.38 * math.sin(w1 * 1.25 * t + p3) + 0.14 * math.sin(w2 * 2.1 * t + p2)
    f = 0.5 + 0.5 * math.sin((0.8 + 1.4 * hash01(i, 26)) * t + p3)
    flicker = 0.18 + 0.82 * (f ** 2.2)
    base_alpha = 0.86 if night else 0.36
    return dict(x=x, y=y, z=max(0.12, z), alpha=clamp(base_alpha * flicker), flicker=flicker)


def spray_alpha(foam, storm, wisp=False):
    """Opacity of a crest spray puff: grows with foam and storm, small base wisp in calm weather."""
    s = clamp(float(storm))
    f = clamp(float(foam))
    a = 0.62 * f * (0.55 + 0.45 * s)
    if wisp:
        a += 0.055 * clamp(s * 3.0)
    return clamp(a, 0.0, 0.82)


def ghat_wisp_alpha(t, storm, phase=0.0):
    """Gentle splash wisp opacity at the ghat steps (subtle pulse, slightly stronger in storm)."""
    s = clamp(float(storm))
    pulse = 0.5 + 0.5 * math.sin(0.85 * float(t) + float(phase) * 6.283)
    return clamp((0.08 + 0.07 * s) + (0.05 + 0.12 * s) * pulse, 0.0, 0.5)


# ------------------------------------------------------------------ Blender node helpers
def _link(nt, a, b):
    nt.links.new(a, b)


def _math(nt, op, a=None, b=None, c=None, clamp_=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp_
    for idx, val in ((0, a), (1, b), (2, c)):
        if val is None:
            continue
        if isinstance(val, (int, float)):
            n.inputs[idx].default_value = float(val)
        else:
            nt.links.new(val, n.inputs[idx])
    return n.outputs[0]


def _mrange(nt, val, fmin, fmax, tmin, tmax):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.clamp = True
    if isinstance(val, (int, float)):
        n.inputs["Value"].default_value = float(val)
    else:
        nt.links.new(val, n.inputs["Value"])
    n.inputs["From Min"].default_value = fmin
    n.inputs["From Max"].default_value = fmax
    n.inputs["To Min"].default_value = tmin
    n.inputs["To Max"].default_value = tmax
    return n.outputs["Result"]


def _value(nt, name, val):
    n = nt.nodes.new("ShaderNodeValue")
    n.name = name
    n.label = name
    n.outputs[0].default_value = float(val)
    return n


def _dot_mask(nt, uv_out, inner=0.10, outer=0.5, power=1.0):
    """Soft radial mask from a UV socket (0..1)."""
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv_out, sep.inputs[0])
    dx = _math(nt, "SUBTRACT", sep.outputs[0], 0.5)
    dy = _math(nt, "SUBTRACT", sep.outputs[1], 0.5)
    cb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(dx, cb.inputs[0])
    nt.links.new(dy, cb.inputs[1])
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(cb.outputs[0], ln.inputs[0])
    m = _mrange(nt, ln.outputs["Value"], inner, outer, 1.0, 0.0)
    if abs(power - 1.0) > 1e-4:
        m = _math(nt, "POWER", m, power, clamp_=True)
    return m


def _fx_material(name, color, strength, use_vcol_rgb=False, vcol_alpha=False, alpha_val_name=None,
                 alpha_default=1.0, use_uv_dot=False, dot_inner=0.10, dot_outer=0.5, dot_power=1.0,
                 vcol_layer="Col"):
    """Emission/Transparent blended effect material (no haze, no shadows)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
    em.inputs["Strength"].default_value = strength
    _link(nt, tr.outputs[0], mix.inputs[1])
    _link(nt, em.outputs[0], mix.inputs[2])
    _link(nt, mix.outputs[0], out.inputs["Surface"])
    alpha = None
    if vcol_alpha:
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = vcol_layer
        alpha = vc.outputs["Alpha"]
        if use_vcol_rgb:
            _link(nt, vc.outputs["Color"], em.inputs["Color"])
    if use_uv_dot:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        dot = _dot_mask(nt, tc.outputs["UV"], dot_inner, dot_outer, dot_power)
        alpha = dot if alpha is None else _math(nt, "MULTIPLY", alpha, dot, clamp_=True)
    val = None
    if alpha_val_name is not None:
        val = _value(nt, alpha_val_name, alpha_default)
        alpha = val.outputs[0] if alpha is None else _math(nt, "MULTIPLY", alpha, val.outputs[0], clamp_=True)
    if alpha is None:
        alpha = alpha_default
    _link(nt, alpha if not isinstance(alpha, (int, float)) else _value(nt, "Alpha", alpha).outputs[0],
          mix.inputs[0])
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    try:
        m.blend_method = "BLEND"
    except Exception:
        pass
    m.use_backface_culling = False
    m["no_haze"] = True
    m["phewa_fx"] = True
    return m


def _mesh_obj(name, verts, faces, mat, uvs=None, shadows=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if uvs is not None:
        uv = me.uv_layers.new(name="UVMap")
        flat = []
        for u, v in uvs:
            flat.extend((u, v))
        uv.data.foreach_set("uv", flat)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if not shadows:
        for attr, val in (("visible_shadow", False), ("visible_diffuse", False), ("visible_glossy", False)):
            try:
                setattr(ob, attr, val)
            except Exception:
                pass
    return ob


def _write_colors(me, rgba):
    col = me.color_attributes.get("Col")
    if col is None:
        col = me.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    flat = []
    for c in rgba:
        flat.extend((c[0], c[1], c[2], c[3]))
    try:
        col.data.foreach_set("color", flat)
    except Exception:
        for d, c in zip(col.data, rgba):
            d.color = (c[0], c[1], c[2], c[3])


# ------------------------------------------------------------------ builders
def _build_rain(rng, storm0):
    n = rain_count(storm0)
    if n <= 0:
        return dict(streaks=0, groups=0, gate=0.0, root=None, children=[])
    mat = _fx_material("phewa_rain", (0.72, 0.80, 0.90), 1.55, use_vcol_rgb=True, vcol_alpha=True,
                       alpha_val_name="StormGate", alpha_default=storm_gate(storm0))
    gate_val = mat.node_tree.nodes["StormGate"]
    d, _sp = streak_direction(max(storm0, RAIN_ON + 0.12))
    # side vector perpendicular to streak direction (in the slanted vertical plane)
    sx, sy, sz = -d[1], d[0], 0.0
    sl = math.sqrt(sx * sx + sy * sy) or 1.0
    sx, sy = sx / sl, sy / sl
    per_group = (n + RAIN_GROUPS - 1) // RAIN_GROUPS
    children = []
    for g in range(RAIN_GROUPS):
        i0, i1 = g * per_group, min(n, (g + 1) * per_group)
        if i0 >= i1:
            continue
        verts, faces, cols = [], [], []
        for i in range(i0, i1):
            sp = streak_spec(i, max(storm0, RAIN_ON + 0.12))
            L, W = sp["length"], sp["width"]
            cx, cy, cz = sp["x"], sp["y"], sp["z"]
            hx, hy, hz = d[0] * L * 0.5, d[1] * L * 0.5, d[2] * L * 0.5
            wx, wy = sx * W * 0.5, sy * W * 0.5
            b = len(verts)
            verts.extend(((cx - hx - wx, cy - hy - wy, cz - hz),
                          (cx + hx - wx, cy + hy - wy, cz + hz),
                          (cx + hx + wx, cy + hy + wy, cz + hz),
                          (cx - hx + wx, cy - hy + wy, cz - hz)))
            faces.append((b, b + 1, b + 2, b + 3))
            tone = 0.88 + 0.24 * hash01(i, 31)
            c = (0.72 * tone, 0.80 * tone, 0.90 * tone, sp["alpha"])
            cols.extend((c, c, c, c))
        me = bpy.data.meshes.new("phewa_rain_g%d" % g)
        me.from_pydata(verts, [], faces)
        me.update()
        me.materials.append(mat)
        _write_colors(me, cols)
        par = bpy.data.objects.new("phewa_rain_g%d" % g, None)
        bpy.context.scene.collection.objects.link(par)
        par.location = (0.0, 0.0, 0.0)
        for suffix, zoff in (("a", 0.0), ("b", RAIN_BOX_Z)):
            ob = bpy.data.objects.new("phewa_rain_g%d_%s" % (g, suffix), me)
            bpy.context.scene.collection.objects.link(ob)
            ob.parent = par
            ob.location = (0.0, 0.0, zoff)
            for attr in ("visible_shadow", "visible_diffuse", "visible_glossy"):
                try:
                    setattr(ob, attr, False)
                except Exception:
                    pass
            children.append(ob)
    return dict(streaks=n, groups=len(children) // 2, gate_node=gate_val, root=None, children=children)


def _build_mist(rng, storm0):
    color = (0.64, 0.65, 0.69)
    # custom soft card material (radial UV falloff + noise breakup so cards never read as rectangles)
    m = bpy.data.materials.new("phewa_mist")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links.new
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
    em.inputs["Strength"].default_value = 0.66
    L(tr.outputs[0], mix.inputs[1])
    L(em.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["UV"], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]
    dx = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", u, 0.5), 2.0)
    dy = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v, 0.42), 1.7)
    cb = nt.nodes.new("ShaderNodeCombineXYZ")
    L(dx, cb.inputs[0])
    L(dy, cb.inputs[1])
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    L(cb.outputs[0], ln.inputs[0])
    rad = _mrange(nt, ln.outputs["Value"], 0.10, 1.0, 1.0, 0.0)
    fall = _math(nt, "POWER", rad, 1.6, clamp_=True)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.055
    nz.inputs["Detail"].default_value = 3.0
    nz.inputs["Roughness"].default_value = 0.55
    L(tc.outputs["Object"], nz.inputs["Vector"])
    nfac = _mrange(nt, nz.outputs["Fac"], 0.30, 0.70, 0.40, 1.0)
    dens = _value(nt, "MistDensity", mist_density(storm0))
    a1 = _math(nt, "MULTIPLY", fall, nfac, clamp_=True)
    a2 = _math(nt, "MULTIPLY", a1, dens.outputs[0], clamp_=True)
    L(a2, mix.inputs[0])
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    try:
        m.blend_method = "BLEND"
    except Exception:
        pass
    m.use_backface_culling = False
    m["no_haze"] = True
    m["phewa_fx"] = True
    cards = []
    for i in range(MIST_COUNT):
        u_i = i / float(MIST_COUNT - 1)
        w = rng.uniform(95.0, 200.0)
        h = rng.uniform(3.0, 7.0)
        x = rng.uniform(-460.0, 460.0)
        y = -125.0 - (u_i ** 1.25) * 735.0 + rng.uniform(-18.0, 18.0)
        z0 = 0.18 + rng.uniform(0.0, 0.42)
        verts = ((-w * 0.5, 0.0, 0.0), (w * 0.5, 0.0, 0.0),
                 (w * 0.5, 0.0, h), (-w * 0.5, 0.0, h))
        me = bpy.data.meshes.new("phewa_mist_%02d" % i)
        me.from_pydata(verts, [], ((0, 1, 2, 3),))
        me.update()
        uv = me.uv_layers.new(name="UVMap")
        uvs = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
        flat = []
        for c in uvs:
            flat.extend(c)
        uv.data.foreach_set("uv", flat)
        me.materials.append(m)
        ob = bpy.data.objects.new("phewa_mist_%02d" % i, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = (x, y, z0)
        for attr in ("visible_shadow", "visible_diffuse", "visible_glossy"):
            try:
                setattr(ob, attr, False)
            except Exception:
                pass
        cards.append(dict(ob=ob, x0=x, z0=z0, ph=rng.uniform(0.0, 6.2832),
                          amp=rng.uniform(10.0, 22.0)))
    return dict(cards=cards, density_node=dens, mat=m)


def _build_spray(rng, storm0):
    mat = _fx_material("phewa_spray", (0.86, 0.90, 0.92), 0.95, use_vcol_rgb=False, vcol_alpha=True,
                       use_uv_dot=True, dot_inner=0.05, dot_outer=0.5, dot_power=1.15)
    n = CREST_PUFFS + GHAT_WISPS
    verts = [(0.0, 0.0, 0.0)] * (n * 4)
    faces = []
    uvs = []
    for q in range(n):
        b = q * 4
        faces.append((b, b + 1, b + 2, b + 3))
        uvs.extend(((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)))
    ob = _mesh_obj("phewa_spray", verts, faces, mat, uvs=uvs)
    me = ob.data
    base_rgb = (0.86, 0.90, 0.92)
    _write_colors(me, [base_rgb + (0.0,)] * (n * 4))
    crest = [(rng.uniform(-80.0, 80.0), rng.uniform(-130.0, -30.0)) for _ in range(CREST_PUFFS)]
    ghat = []
    for k in range(GHAT_WISPS):
        sx = -1.0 if k % 2 else 1.0
        gx = sx * (6.0 + 11.0 * hash01(k, 51))
        gy = -11.1 - 1.6 * hash01(k, 52)
        ghat.append((gx, gy, 0.14 + 0.16 * hash01(k, 53), hash01(k, 54)))
    return dict(ob=ob, me=me, mat=mat, crest=crest, ghat=ghat, n=n)


def _build_fireflies(rng, lk):
    night = lk.get("name") == "night" or bool(lk.get("night"))
    mat = _fx_material("phewa_firefly", (1.0, 0.76, 0.40), 3.4 if night else 1.35,
                       use_vcol_rgb=True, vcol_alpha=True, alpha_val_name="FFGain",
                       alpha_default=1.0 if night else 0.85, use_uv_dot=True,
                       dot_inner=0.08, dot_outer=0.5, dot_power=1.6)
    n = FIREFLY_COUNT
    verts = [(0.0, 0.0, 0.0)] * (n * 12)
    faces = []
    uvs = []
    for i in range(n):
        b = i * 12
        for q in range(3):
            o = b + q * 4
            faces.append((o, o + 1, o + 2, o + 3))
            uvs.extend(((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)))
    ob = _mesh_obj("phewa_fireflies", verts, faces, mat, uvs=uvs)
    me = ob.data
    cols = []
    for i in range(n):
        warm = hash01(i, 41)
        rgb = (1.0, 0.66 + 0.28 * warm, 0.34 + 0.30 * warm)
        alpha = firefly_state(i, 0.0, night)["alpha"]
        for _ in range(12):
            cols.append(rgb + (alpha,))
    _write_colors(me, cols)
    return dict(ob=ob, me=me, mat=mat, n=n, night=night,
                gain_node=mat.node_tree.nodes["FFGain"])


# ------------------------------------------------------------------ tick (shader values + transforms)
_STATE = {}


def _tick(t):
    if not _STATE:
        return
    t = float(t)
    storm = weather.storm_at(t)
    gate = storm_gate(storm)

    rain = _STATE.get("rain")
    if rain and rain.get("children"):
        rain["gate_node"].outputs[0].default_value = gate
        vis = gate > 0.0
        off = (t * RAIN_FALL) % RAIN_BOX_Z
        for g, par in enumerate(rain.get("parents", [])):
            par.location.z = -off
        if vis != rain.get("_vis", None):
            for ob in rain["children"]:
                ob.hide_render = not vis
                ob.hide_viewport = not vis
            rain["_vis"] = vis

    mist = _STATE.get("mist")
    if mist:
        mist["density_node"].outputs[0].default_value = mist_density(storm)
        for c in mist["cards"]:
            x = c["x0"] + mist_drift(storm, t, c["ph"], amp=c["amp"])
            c["ob"].location = (x, c["ob"].location.y, c["z0"] + 0.12 * math.sin(0.21 * t + c["ph"]))

    spray = _STATE.get("spray")
    if spray:
        me = spray["me"]
        n = spray["n"]
        verts = [0.0] * (n * 12)
        alphas = [0.0] * (n * 4)
        nc = CREST_PUFFS
        for i, (rx, ry) in enumerate(spray["crest"]):
            w = waves.sample(rx, ry, t, storm)
            foam = w["foam"]
            wisp = i < 8
            a = spray_alpha(foam, storm, wisp=wisp)
            size = (0.75 + 4.4 * foam + 0.55 * (1.0 if wisp else 0.0)) * (0.85 + 0.3 * hash01(i, 61))
            cx, cy = w["x"], w["y"]
            cz = 0.02 + w["z"] + 0.18 + size * 0.22
            hx = size * 0.5
            hz = size * 0.5
            o = i * 12
            verts[o:o + 12] = (cx - hx, cy, cz - hz, cx + hx, cy, cz - hz,
                               cx + hx, cy, cz + hz, cx - hx, cy, cz + hz)
            q = i * 4
            alphas[q:q + 4] = (a, a, a, a)
        for j, (gx, gy, gz, ph) in enumerate(spray["ghat"]):
            i = nc + j
            a = ghat_wisp_alpha(t, storm, ph)
            size = 0.75 + 0.5 * (0.5 + 0.5 * math.sin(0.9 * t + ph * 6.283))
            cx = gx + 0.35 * math.sin(0.55 * t + ph * 6.283)
            hx = size * 0.5
            hz = size * 0.38
            cz = gz + 0.12 + 0.10 * math.sin(0.8 * t + ph * 6.283)
            o = i * 12
            verts[o:o + 12] = (cx - hx, gy, cz - hz, cx + hx, gy, cz - hz,
                               cx + hx, gy, cz + hz, cx - hx, gy, cz + hz)
            q = i * 4
            alphas[q:q + 4] = (a, a, a, a)
        me.vertices.foreach_set("co", verts)
        me.update()
        col = me.color_attributes.get("Col")
        if col is not None:
            base = _STATE["spray_rgb"]
            flat = []
            for a in alphas:
                flat.extend((base[0], base[1], base[2], a))
            try:
                col.data.foreach_set("color", flat)
            except Exception:
                for d, a in zip(col.data, alphas):
                    d.color = (base[0], base[1], base[2], a)

    ff = _STATE.get("firefly")
    if ff:
        me = ff["me"]
        n = ff["n"]
        night = ff["night"]
        base_rgb = ff["rgb"]
        states = [firefly_state(i, t, night) for i in range(n)]
        verts = [0.0] * (n * 36)             # 3 crossed quads = 12 verts = 36 floats per point
        for i, st in enumerate(states):
            x, y, z = st["x"], st["y"], st["z"]
            r = 0.032 + 0.030 * hash01(i, 42)
            o = i * 36
            # quad 1 (facing +/-y) in XZ, quad 2 (facing +/-x) in YZ, quad 3 (horizontal) in XY
            verts[o:o + 12] = (x - r, y, z - r, x + r, y, z - r, x + r, y, z + r, x - r, y, z + r)
            verts[o + 12:o + 24] = (x, y - r, z - r, x, y + r, z - r, x, y + r, z + r, x, y - r, z + r)
            verts[o + 24:o + 36] = (x - r, y - r, z, x + r, y - r, z, x + r, y + r, z, x - r, y + r, z)
        me.vertices.foreach_set("co", verts)
        me.update()
        col = me.color_attributes.get("Col")
        if col is not None:
            flat = []
            for i, st in enumerate(states):
                a = st["alpha"]
                rgb = base_rgb[i]
                for _ in range(12):
                    flat.extend((rgb[0], rgb[1], rgb[2], a))
            try:
                col.data.foreach_set("color", flat)
            except Exception:
                k = 0
                for i, st in enumerate(states):
                    a = st["alpha"]
                    rgb = base_rgb[i]
                    for _ in range(12):
                        col.data[k].color = (rgb[0], rgb[1], rgb[2], a)
                        k += 1


def build(rng, lk):
    """Create all Phewa atmosphere particles and register their single lifelib tick."""
    if bpy is None:
        raise RuntimeError("phewa.particles.build needs Blender's bpy")
    import lifelib
    rng = rng or random.Random(0)
    lk = lk or {}
    try:
        storm0 = weather.storm_at(0.0)
    except Exception:
        storm0 = 0.0
    _STATE.clear()
    _STATE["rain"] = _build_rain(rng, storm0)
    _STATE["mist"] = _build_mist(rng, storm0)
    _STATE["spray"] = _build_spray(rng, storm0)
    _STATE["spray_rgb"] = (0.86, 0.90, 0.92)
    _STATE["firefly"] = _build_fireflies(rng, lk)
    # firefly base RGB per point (static) used by tick
    ff = _STATE["firefly"]
    ff["rgb"] = [(1.0, 0.66 + 0.28 * hash01(i, 41), 0.34 + 0.30 * hash01(i, 41)) for i in range(ff["n"])]
    # rain parent empties (collected from children's parents, stable order)
    seen, parents = set(), []
    for ob in _STATE["rain"].get("children", []):
        par = ob.parent
        if par is not None and par.name not in seen:
            seen.add(par.name)
            parents.append(par)
    _STATE["rain"]["parents"] = parents
    lifelib.register_tick(_tick)
    _tick(0.0)
    rain_i = _STATE["rain"]
    return dict(rain_streaks=rain_i["streaks"], rain_groups=rain_i["groups"],
                mist_cards=len(_STATE["mist"]["cards"]), crest_puffs=CREST_PUFFS,
                ghat_wisps=GHAT_WISPS, fireflies=ff["n"], night=ff["night"],
                storm_at_0=storm0, tick=_tick)

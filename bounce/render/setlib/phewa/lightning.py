"""phewa.lightning: procedural fractal lightning over Phewa Lake (pure-Python geometry + bpy build).

Pure helpers (no bpy): fractal_bolt(seed, p0, p1) builds a midpoint-displaced main channel (2**splits
segments, shrinking offsets) with thinner forked branches and sub-branches; bolt_geometry() turns a bolt
into crossed ribbon quads (visible from any yaw); strike_state(t) gates strikes on weather.flash_at(t) > 0.05
and weather.storm_at(t) > 0.55 and maps each scheduled strike to a bolt + light intensities.

build(rng, lk) creates hidden bolt objects over the lake, shared white-core + violet-glow emission materials,
a violet-white shadow-casting sun + point light, and registers one lifelib tick that shows the active bolt,
sets emission strengths (30-80 * flash) and light energies. Default weather never shows lightning.
"""
import math
import random

try:
    from . import weather as _weather
except ImportError:  # direct sys.path import of the phewa folder
    import weather as _weather

# bolt placements: (root at cloud base, tip at lake surface). 0-2 are ahead of the hero/jetty camera
# (south-south-west over the lake), 3 is ahead of the hill overlook, 4-6 sit over the eastern lake band.
BOLT_SPECS = (
    ((-165.0, -760.0, 250.0), (-150.0, -760.0, 6.0)),
    ((-215.0, -900.0, 310.0), (-205.0, -900.0, 8.0)),
    ((-110.0, -640.0, 235.0), (-98.0, -640.0, 5.0)),
    ((-300.0, -320.0, 230.0), (-292.0, -320.0, 6.0)),
    ((60.0, -620.0, 260.0), (55.0, -620.0, 6.0)),
    ((140.0, -820.0, 320.0), (150.0, -820.0, 8.0)),
    ((390.0, -1300.0, 340.0), (380.0, -1300.0, 12.0)),
)
# which bolt each entry of weather.FLASH_TIMES shows (3.6 -> bolt 0, 12.2 -> bolt 2, 82.6 -> hill bolt 3)
STRIKE_BOLTS = (0, 1, 2, 0, 2, 1, 4, 5, 6, 0, 3)

SPLITS = 7            # main channel: 2**7 = 128 segments
BRANCH_SPLITS = 4     # forks: 16 segments
MAIN_W0, MAIN_W1 = 1.05, 0.22
GLOW_SCALE = 2.4
GLOW_OFFSET = (0.0, 1.5, 0.0)          # push glow toward the lake-side cameras so it never z-fights the core
CORE_GAIN, GLOW_GAIN = 70.0, 7.0       # emission strength = gain * flash * intensity
SUN_GAIN, POINT_GAIN = 3.0, 0.5e6      # light energies = gain * flash * intensity
FLASH_MIN, STORM_MIN = 0.05, 0.55


# ---------------------------------------------------------------- pure geometry (no bpy)
def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _len(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def _norm(a):
    n = _len(a)
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-12 else (0.0, 0.0, 1.0)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _perp_basis(a, b):
    """Two unit vectors perpendicular to segment a->b: u in the screen-ish x-z plane, v in depth."""
    d = _norm(_sub(b, a))
    ref = (0.0, 1.0, 0.0) if abs(d[1]) < 0.9 else (1.0, 0.0, 0.0)
    u = _norm(_cross(d, ref))
    v = _norm(_cross(d, u))
    return u, v


def _displace(a, b, depth, amp, rng, out, decay, lateral):
    if depth <= 0:
        return
    u, v = _perp_basis(a, b)
    mid = ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, (a[2] + b[2]) * 0.5)
    m = _add(_add(mid, _mul(u, rng.uniform(-1.0, 1.0) * amp)),
             _mul(v, rng.uniform(-1.0, 1.0) * amp * lateral))
    _displace(a, m, depth - 1, amp * decay, rng, out, decay, lateral)
    out.append(m)
    _displace(m, b, depth - 1, amp * decay, rng, out, decay, lateral)


def midpoint_polyline(p0, p1, rng, splits=SPLITS, roughness=0.075, decay=0.62, lateral=0.15):
    """Midpoint-displacement polyline from p0 to p1 (exactly 2**splits + 1 points, endpoints preserved)."""
    pts = [tuple(p0)]
    amp = _len(_sub(p1, p0)) * roughness
    _displace(tuple(p0), tuple(p1), int(splits), amp, rng, pts, decay, lateral)
    pts.append(tuple(p1))
    return pts


def fractal_bolt(seed, p0, p1, splits=SPLITS, roughness=0.075, decay=0.62, n_branches=4,
                 branch_depth=BRANCH_SPLITS):
    """Deterministic fractal bolt: main channel + forked branches + sub-branches.

    Returns dict(seed, p0, p1, strokes=[{points, w0, w1, level, parent, root_index}, ...]).
    Stroke 0 is the main channel (root p0 -> tip p1); every other stroke starts exactly on a vertex of
    its parent stroke (root_index) and is thinner than it.
    """
    rng = random.Random(int(seed))
    main = midpoint_polyline(p0, p1, rng, splits, roughness, decay)
    total = _len(_sub(p1, p0))
    strokes = [dict(points=main, w0=MAIN_W0, w1=MAIN_W1, level=0, parent=None, root_index=None)]
    n = len(main)
    for k in range(int(n_branches)):
        frac = 0.14 + 0.68 * (k + 0.5) / n_branches + rng.uniform(-0.03, 0.03)
        idx = max(1, min(n - 2, int(round(frac * (n - 1)))))
        root = main[idx]
        tang = _norm(_sub(main[idx + 1], main[idx - 1]))
        u, _v = _perp_basis(main[idx - 1], main[idx + 1])
        sign = 1.0 if rng.random() < 0.5 else -1.0
        ang = math.radians(rng.uniform(18.0, 38.0))
        side = _mul(u, sign * math.sin(ang))
        bdir = _norm(_add(_mul(tang, math.cos(ang)), side))
        blen = total * rng.uniform(0.10, 0.21) * (1.0 - 0.35 * frac)
        bpts = midpoint_polyline(root, _add(root, _mul(bdir, blen)), rng, branch_depth,
                                 roughness * 1.3, decay)
        w0 = MAIN_W0 * 0.48 * rng.uniform(0.88, 1.06)
        strokes.append(dict(points=bpts, w0=w0, w1=w0 * 0.26, level=1, parent=0, root_index=idx))
    # sub-branches off the first two forks
    for bi in (1, 2):
        if bi >= len(strokes):
            break
        parent = strokes[bi]
        pp = parent["points"]
        k = max(2, min(len(pp) - 3, len(pp) // 2 + rng.randint(-4, 4)))
        root = pp[k]
        tang = _norm(_sub(pp[k + 1], pp[k - 1]))
        u, _v = _perp_basis(pp[k - 1], pp[k + 1])
        sign = 1.0 if rng.random() < 0.5 else -1.0
        ang = math.radians(rng.uniform(22.0, 44.0))
        bdir = _norm(_add(_mul(tang, math.cos(ang)), _mul(u, sign * math.sin(ang))))
        blen = _len(_sub(pp[-1], pp[0])) * rng.uniform(0.28, 0.42)
        spts = midpoint_polyline(root, _add(root, _mul(bdir, blen)), rng, max(2, branch_depth - 1),
                                 roughness * 1.4, decay)
        w0 = parent["w0"] * 0.45
        strokes.append(dict(points=spts, w0=w0, w1=w0 * 0.28, level=2, parent=bi, root_index=k))
    return dict(seed=int(seed), p0=tuple(p0), p1=tuple(p1), strokes=strokes)


def stroke_width(stroke, u):
    """Tapered stroke width at fraction u in 0..1 along the stroke."""
    return stroke["w0"] + (stroke["w1"] - stroke["w0"]) * max(0.0, min(1.0, u))


def bolt_geometry(bolt, width_scale=1.0, offset=(0.0, 0.0, 0.0)):
    """Crossed-ribbon mesh for a bolt: returns (verts, faces), 4 verts per point, 2 quads per segment."""
    verts, faces = [], []
    for st in bolt["strokes"]:
        pts = st["points"]
        n = len(pts)
        base = len(verts)
        for i, p in enumerate(pts):
            if i == 0:
                t = _sub(pts[1], pts[0])
            elif i == n - 1:
                t = _sub(pts[-1], pts[-2])
            else:
                t = _sub(pts[i + 1], pts[i - 1])
            t = _norm(t)
            a = _cross(t, (0.0, 1.0, 0.0))
            if _len(a) < 1e-4:
                a = _cross(t, (1.0, 0.0, 0.0))
            a = _norm(a)
            b = _norm(_cross(t, a))
            w = stroke_width(st, i / max(1, n - 1)) * width_scale
            p = _add(p, offset)
            verts.extend((_add(p, _mul(a, w)), _sub(p, _mul(a, w)),
                          _add(p, _mul(b, w)), _sub(p, _mul(b, w))))
        for i in range(n - 1):
            k0 = base + 4 * i
            k1 = base + 4 * (i + 1)
            faces.append((k0, k0 + 1, k1 + 1, k1))
            faces.append((k0 + 2, k0 + 3, k1 + 3, k1 + 2))
    return verts, faces


# ---------------------------------------------------------------- pure strike gating (no bpy)
def strike_state(t, storm=None):
    """Lightning state at time t. Active only when storm > 0.55 and flash_at(t) > 0.05."""
    t = float(t)
    storm = _weather.storm_at(t) if storm is None else max(0.0, min(1.0, float(storm)))
    flash = _weather.flash_at(t, storm)
    active = storm > STORM_MIN and flash > FLASH_MIN
    idx, inten = -1, 0.0
    if active:
        for i, (t0, it) in enumerate(_weather.FLASH_TIMES):
            u = t - t0
            if -0.05 <= u <= _weather.FLASH_SPAN + 0.05:
                idx, inten = i, float(it)
                break
        if idx < 0:
            active = False
    bolt = STRIKE_BOLTS[idx % len(STRIKE_BOLTS)] if active else -1
    fl = flash if active else 0.0
    return dict(storm=storm, flash=fl, active=active, strike=idx, intensity=inten, bolt=bolt,
                core=CORE_GAIN * fl * inten if active else 0.0,
                glow=GLOW_GAIN * fl * inten if active else 0.0,
                sun=SUN_GAIN * fl * inten if active else 0.0,
                point=POINT_GAIN * fl * inten if active else 0.0)


# ---------------------------------------------------------------- bpy build
def _hex(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
    return (c[0], c[1], c[2], a)


def _bolt_materials(bpy, core_hex="#f6f2ff", glow_hex="#8f6dff"):
    core = bpy.data.materials.new("phewa_bolt_core")
    core.use_nodes = True
    nt = core.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = _hex(core_hex)
    em.inputs["Strength"].default_value = 0.0
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    core["no_haze"] = True

    glow = bpy.data.materials.new("phewa_bolt_glow")
    glow.use_nodes = True
    nt = glow.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = _hex(glow_hex)
    em.inputs["Strength"].default_value = 0.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = 0.55
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    try:
        glow.surface_render_method = "BLENDED"
    except Exception:
        pass
    glow["no_haze"] = True
    return core, em, glow, em


def build(rng, lk):
    """Create the Phewa lightning bolts + strike lights and register the lifelib tick."""
    import bpy
    from mathutils import Vector
    try:
        import lifelib
    except ImportError:
        from ... import lifelib  # type: ignore

    scene = bpy.context.scene
    # idempotent: remove a previous build's objects / meshes / materials
    for ob in list(bpy.data.objects):
        if ob.name.startswith("phewa_bolt_") or ob.name in ("phewa_lightning_sun", "phewa_lightning_point"):
            bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.name.startswith("phewa_bolt_"):
            bpy.data.meshes.remove(me)
    for m in list(bpy.data.materials):
        if m.name in ("phewa_bolt_core", "phewa_bolt_glow"):
            bpy.data.materials.remove(m)

    core_mat, core_em, glow_mat, glow_em = _bolt_materials(bpy)

    bolts = []
    for i, (p0, p1) in enumerate(BOLT_SPECS):
        bolt = fractal_bolt(1000 + i * 37, p0, p1)
        vc, fc = bolt_geometry(bolt, 1.0)
        vg, fg = bolt_geometry(bolt, GLOW_SCALE, GLOW_OFFSET)
        nv = len(vc)
        verts = vc + vg
        faces = fc + [(a + nv, b + nv, c + nv, d + nv) for (a, b, c, d) in fg]
        me = bpy.data.meshes.new("phewa_bolt_%d" % i)
        me.from_pydata(verts, [], faces)
        me.update()
        me.materials.append(core_mat)
        me.materials.append(glow_mat)
        for pi, poly in enumerate(me.polygons):
            poly.material_index = 0 if pi < len(fc) else 1
        ob = bpy.data.objects.new("phewa_bolt_%d" % i, me)
        scene.collection.objects.link(ob)
        for attr in ("visible_shadow", "visible_diffuse", "visible_glossy"):
            try:
                setattr(ob, attr, False)
            except Exception:
                pass
        ob.hide_render = True
        bolts.append(ob)

    # violet-white shadow-casting strike lights (hidden until an active flash)
    lcol = _hex("#d9ccff")[:3]
    sld = bpy.data.lights.new("phewa_lightning_sun", "SUN")
    sld.energy = 0.0
    sld.color = lcol
    sld.angle = math.radians(7.0)
    sld.use_shadow = True
    sun_ob = bpy.data.objects.new("phewa_lightning_sun", sld)
    scene.collection.objects.link(sun_ob)
    sun_ob.rotation_mode = "QUATERNION"
    sun_ob.rotation_quaternion = Vector((0.12, -0.82, 0.55)).normalized().to_track_quat("Z", "Y")
    sun_ob.hide_render = True

    pld = bpy.data.lights.new("phewa_lightning_point", "POINT")
    pld.energy = 0.0
    pld.color = lcol
    pld.shadow_soft_size = 18.0
    pld.use_shadow = True
    pt_ob = bpy.data.objects.new("phewa_lightning_point", pld)
    scene.collection.objects.link(pt_ob)
    pt_ob.location = (BOLT_SPECS[0][0][0], BOLT_SPECS[0][0][1], BOLT_SPECS[0][0][2] - 30.0)
    pt_ob.hide_render = True

    def tick(ts):
        st = strike_state(ts)
        core_em.inputs["Strength"].default_value = st["core"]
        glow_em.inputs["Strength"].default_value = st["glow"]
        for i, ob in enumerate(bolts):
            ob.hide_render = not (st["active"] and st["bolt"] == i)
        if st["active"] and 0 <= st["bolt"] < len(BOLT_SPECS):
            root = BOLT_SPECS[st["bolt"]][0]
            pt_ob.location = (root[0], root[1], root[2] - 30.0)
            sun_ob.hide_render = False
            pt_ob.hide_render = False
        else:
            sun_ob.hide_render = True
            pt_ob.hide_render = True
        sld.energy = st["sun"]
        pld.energy = st["point"]

    lifelib.register_tick(tick)
    tick(0.0)
    return dict(bolts=bolts, sun=sun_ob, point=pt_ob, core_mat=core_mat, glow_mat=glow_mat)

"""pokhara_setti: all-3D recipe set — Seti River gorge viewpoint + suspension bridge.
Stone terrace with a low parapet on the gorge rim (actors near origin); beyond
the parapet the gorge drops away with the milky Seti winding between rocky
banks, a steel suspension footbridge with prayer flags spanning it at y~-33,
knoll houses left/right and hamlets on the far banks; 3D Machhapuchhre + foothills
far north (-y). Day default; dusk/night swap sky and lights."""
import math
import os
import sys

import bpy
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
from sets import (Batch, mat, emit_mat, plane, point, grass_mat, tex_mat, box_tex_mat,
                  lake_mat, hexcol)
from nepalikit import materials as nep_mats, ghar, hamlet
import lifelib
import proplib
import pokhara_props
import himalaya
import himalaya_hills

FLAG = ["#3a6fd8", "#e8e2d4", "#c93a32", "#2f9e44", "#e8b93a"]

_SKY3D = {
    "morning": ("#ffd6b0", "#ffc0a4", "#e2a8b2", "#a99ac9", "#6279ae", 1.05),
    "dusk": ("#e6aa90", "#dfa092", "#a68598", "#636283", "#2f3557", 1.15),
    "day": ("#d6ecfa", "#b6dcf6", "#83baec", "#4a8edc", "#255fae", 1.00),
    "night": ("#1a2c4c", "#12223e", "#0b1830", "#081324", "#040b18", 0.70),
}


def _sky3d(lk):
    """Per-look procedural sky gradient + wisp clouds on camera rays only (no photo plate)."""
    name = str(lk.get("name", "day"))
    c0, c1, c2, c3, c4, st = _SKY3D.get(name, _SKY3D["day"])
    w = bpy.context.scene.world
    if not w or not w.use_nodes:
        return
    nt = w.node_tree
    L = nt.links.new
    for n in nt.nodes:
        if n.type != "MIX_SHADER" or not n.inputs[2].links:
            continue
        bg = n.inputs[2].links[0].from_node
        if bg.type != "BACKGROUND":
            continue
        for ln in list(bg.inputs["Color"].links):
            nt.links.remove(ln)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        L(tc.outputs["Generated"], sep.inputs[0])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        els = ramp.color_ramp.elements
        els[0].position, els[0].color = 0.0, hexcol(c0)
        els[1].position, els[1].color = 0.52, hexcol(c4)
        for pos, col in ((0.055, c1), (0.14, c2), (0.28, c3)):
            e = els.new(pos)
            e.color = hexcol(col)
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = -0.02
        mr.inputs["From Max"].default_value = 0.58
        mr.inputs["To Min"].default_value = 0.0
        mr.inputs["To Max"].default_value = 0.55
        L(sep.outputs["Z"], mr.inputs["Value"])
        L(mr.outputs["Result"], ramp.inputs[0])
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.6, 1.6, 9.5)
        L(tc.outputs["Generated"], mp.inputs["Vector"])
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 3.2
        nz.inputs["Detail"].default_value = 3.0
        nz.inputs["Roughness"].default_value = 0.58
        L(mp.outputs["Vector"], nz.inputs["Vector"])
        cm = nt.nodes.new("ShaderNodeMapRange")
        cm.interpolation_type = "SMOOTHSTEP"
        cm.clamp = True
        cm.inputs["From Min"].default_value = 0.50
        cm.inputs["From Max"].default_value = 0.74
        cm.inputs["To Min"].default_value = 0.0
        cm.inputs["To Max"].default_value = 0.22 if name == "day" else 0.30
        L(nz.outputs["Fac"], cm.inputs["Value"])
        band_lo = nt.nodes.new("ShaderNodeMapRange")
        band_lo.clamp = True
        band_lo.inputs["From Min"].default_value = 0.03
        band_lo.inputs["From Max"].default_value = 0.11
        L(sep.outputs["Z"], band_lo.inputs["Value"])
        band_hi = nt.nodes.new("ShaderNodeMapRange")
        band_hi.clamp = True
        band_hi.inputs["From Min"].default_value = 0.36
        band_hi.inputs["From Max"].default_value = 0.16
        L(sep.outputs["Z"], band_hi.inputs["Value"])
        m1 = nt.nodes.new("ShaderNodeMath")
        m1.operation = "MULTIPLY"
        L(band_lo.outputs["Result"], m1.inputs[0])
        L(band_hi.outputs["Result"], m1.inputs[1])
        m2 = nt.nodes.new("ShaderNodeMath")
        m2.operation = "MULTIPLY"
        L(cm.outputs["Result"], m2.inputs[0])
        L(m1.outputs[0], m2.inputs[1])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MIX"
        L(m2.outputs[0], mx.inputs[0])
        L(ramp.outputs["Color"], mx.inputs[6])
        cloud = {"day": "#ffffff", "morning": "#ffe0cc", "dusk": "#f0b8a2", "night": "#2b3f61"}.get(name, "#ffffff")
        mx.inputs[7].default_value = hexcol(cloud)
        L(mx.outputs[2], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = st
        break


def _moon(name, loc, r=24.0):
    """3D moon sphere + soft halo (no photo card), exempt from distance haze."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=24, ring_count=12, location=loc)
    ob = bpy.context.object
    ob.name = name
    m = bpy.data.materials.new(name + "_mat")
    m.use_nodes = True
    m["no_haze"] = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.93, 0.96, 1.0, 1.0)
    em.inputs["Strength"].default_value = 2.4
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    ob.data.materials.append(m)
    try:
        ob.visible_shadow = False
    except Exception:
        pass
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 2.6, segments=24, ring_count=12, location=loc)
    h = bpy.context.object
    h.name = name + "_halo"
    hm = bpy.data.materials.new(name + "_halo_mat")
    hm.use_nodes = True
    hm["no_haze"] = True
    hnt = hm.node_tree
    hnt.nodes.clear()
    ho = hnt.nodes.new("ShaderNodeOutputMaterial")
    lw = hnt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    inv = hnt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    hnt.links.new(lw.outputs["Facing"], inv.inputs[1])
    pw = hnt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    hnt.links.new(inv.outputs[0], pw.inputs[0])
    pw.inputs[1].default_value = 2.2
    mul = hnt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    hnt.links.new(pw.outputs[0], mul.inputs[0])
    mul.inputs[1].default_value = 0.32
    hem = hnt.nodes.new("ShaderNodeEmission")
    hem.inputs["Color"].default_value = (0.78, 0.86, 1.0, 1.0)
    hem.inputs["Strength"].default_value = 1.4
    tr = hnt.nodes.new("ShaderNodeBsdfTransparent")
    mix = hnt.nodes.new("ShaderNodeMixShader")
    hnt.links.new(mul.outputs[0], mix.inputs[0])
    hnt.links.new(tr.outputs[0], mix.inputs[1])
    hnt.links.new(hem.outputs[0], mix.inputs[2])
    hnt.links.new(mix.outputs[0], ho.inputs["Surface"])
    for a, v in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND"), ("use_backface_culling", False)):
        try:
            setattr(hm, a, v)
        except Exception:
            pass
    h.data.materials.append(hm)
    try:
        h.visible_shadow = False
    except Exception:
        pass
    return ob, h


def _far3d(peak=(25.0, -1050.0, 200.0), scale=0.46):
    """3D Himalaya + foothills, reframed around the summit for the hero portrait camera."""
    objs = himalaya.build()
    for ob in list(objs):
        if ob.name in ("him_mid", "him_foothills"):
            bpy.data.objects.remove(ob, do_unlink=True)
            objs.remove(ob)
    main = next((o for o in objs if o.name in ("him_main", "him_machhapuchhre")), None)
    top = None
    if main is not None and main.type == "MESH":
        for v in main.data.vertices:
            if top is None or v.co.z > top.z:
                top = v.co.copy()
    root = bpy.data.objects.new("far_himalaya_root", None)
    bpy.context.scene.collection.objects.link(root)
    root.scale = (scale, scale, scale)
    if top is not None:
        root.location = (peak[0] - top.x * scale, peak[1] - top.y * scale, peak[2] - top.z * scale)
    for ob in objs:
        if ob.parent is None:
            ob.parent = root
    hills = himalaya_hills.build()
    hroot = bpy.data.objects.new("far_hills_root", None)
    bpy.context.scene.collection.objects.link(hroot)
    hroot.scale = (1.0, 1.0, 0.38)
    for ob in hills:
        if ob.name.startswith("him_hills_") and ob.parent is None:
            ob.parent = hroot
    return root, hroot


def _flag_string(name, p0, p1, mats, cord, n=12, sag=-0.7, fw=0.44, fh=0.36, seed=0, amp=1.8):
    """Sagging prayer-flag string (cord + cloth quads) as one object pivoted at p0, swaying via lifelib."""
    (x0, y0, z0), (x1, y1, z1) = p0, p1
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0

    def cat(t):
        return dx * t, dy * t, dz * t + sag * (1 - (2 * t - 1) ** 2)
    vs, fs, mi = [], [], []
    segs = max(10, n)
    for i in range(segs):
        ax, ay, za = cat(i / segs)
        bx, by, zb = cat((i + 1) / segs)
        o = len(vs)
        t = 0.022
        vs += [(ax, ay, za + t), (bx, by, zb + t), (bx, by, zb - t), (ax, ay, za - t)]
        fs.append((o, o + 1, o + 2, o + 3))
        mi.append(len(mats))
    for i in range(n):
        ax, ay, za = cat((i + 0.14) / n)
        bx, by, zb = cat((i + 0.86) / n)
        o = len(vs)
        vs += [(ax, ay, za - 0.02), (bx, by, zb - 0.02), (bx, by, zb - 0.02 - fh), (ax, ay, za - 0.02 - fh)]
        fs.append((o, o + 1, o + 2, o + 3))
        mi.append(i % len(mats))
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    for m in list(mats) + [cord]:
        me.materials.append(m)
    for poly, k in zip(me.polygons, mi):
        poly.material_index = k
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = (x0, y0, z0)
    lifelib.register(ob, "sway", amp=amp, freq=0.42, axis="y", gust=0.7, seed=seed)
    return ob


def build(rng, lk):
    lifelib.clear()
    look = lk.get("name")
    night = look == "night"
    lit = look in ("dusk", "night")
    NM = nep_mats("pst", real=True, detail=True)
    PM = pokhara_props.props_materials("pst_pkp")
    grass = grass_mat("pst_grass")
    stone = box_tex_mat("pst_stone", "stone", tile=2.4, tint="#9a958c", tint_mix=0.45, rough=0.9,
                        normal=0.55, grime=0.22, grime_height=0.45)
    stone_tex = tex_mat("pst_terrace", "stone", tile=4.5, tint="#9a958c", tint_mix=0.3, rough=0.9, normal=0.7)
    rock = tex_mat("pst_rock", "stone", tile=6.0, tint="#7c8377", tint_mix=0.55, rough=0.95, normal=0.9)
    grass_tex = tex_mat("pst_hillgreen", "grass", tile=6.5, tint="#4d7a44", tint_mix=0.58, bright=0.9, rough=0.95)
    ridge = tex_mat("pst_ridge", "grass", tile=10.0, tint="#33553c", tint_mix=0.65, bright=0.82, rough=0.95)
    # milky-turquoise glacial river: near (y=-24) milky pale, far (y=-78) deeper turquoise
    river_m = lake_mat("pst_river", deep="#3f9a98", shallow="#c4ebe4", rough_far=0.10, rough_near=0.24,
                       shore_y=-24.0, falloff=54.0, bump=0.13, wind=0.85, breeze="#e8f8f4",
                       breeze_rough=(0.08, 0.22), fine=0.34, animate=True)
    foam = emit_mat("pst_foam", "#f4fbf8", 0.45, alpha=0.75)
    steel = mat("pst_steel", "#8f949c", 0.45, spec=0.5)
    orange = mat("pst_orange", "#e07a2a", 0.6)
    wood = box_tex_mat("pst_wood", "woodplank", tile=2.0, tint="#8a5a30", tint_mix=0.5, rough=0.76, normal=0.5)
    wood2 = box_tex_mat("pst_wood2", "woodplank", tile=2.2, tint="#6b4423", tint_mix=0.6, bright=0.88,
                        rough=0.8, normal=0.5)
    darkwood = NM["dark"]
    lampglow = emit_mat("pst_lamp", "#ffc27a", 3.0)
    flower = mat("pst_flower", "#f28c1e", 0.7)
    flagmats = [mat("pst_flag%d" % i, c, 0.9) for i, c in enumerate(FLAG)]

    # sightline over the parapet top (z=1.04 at y=-5.2) from the az0 camera (z=2.5 at y=25.28)
    def cut(y):
        return 2.5 - (1.46 / 30.48) * (25.28 - y)

    def bankz(y):
        return cut(y) + 0.92

    plane("pst_ground", -70, -5.6, 70, 40, 0.0, grass)
    # hidden valley-head apron (orbit angles only; canon camera sees the gorge beyond)
    plane("pst_apron", -40, -24, 40, -5.6, -0.02, grass_tex)

    # valley floor extends to the 3D foothill front so no gap shows under the horizon
    plane("pst_far_valley", -440, -445, 440, -84, -1.8, ridge)
    Bx = Batch("pst_ridge")
    # horizon closure behind the far-bank hamlets
    Bx.box((0, -79.0, -1.4), (168, 6.0, 4.2), ridge)
    Bx.box((-48, -78.5, -0.6), (60, 6.0, 5.2), ridge)
    Bx.box((48, -78.5, -0.8), (56, 6.0, 5.0), ridge)
    Bx.build()

    B = Batch("pst_seti_set")
    # terrace slab (top just above the lawn plane so no z-fighting) + parapet piers, caps, timber top rail
    B.box((0, 2.6, -0.22), (28.0, 16.4, 0.5), stone_tex)
    B.box((0, 2.6, -0.55), (28.6, 17.0, 0.14), stone)
    for px in [x * 2.2 for x in range(-6, 7)]:
        B.box((px, -5.2, 0.48), (0.28, 0.28, 0.96), stone)
        B.box((px, -5.2, 0.99), (0.38, 0.38, 0.1), stone)
    B.box((0, -5.2, 0.93), (26.8, 0.16, 0.16), wood)
    B.box((0, -5.2, 0.42), (26.8, 0.12, 0.12), stone)

    # ---- gorge: milky-turquoise river ribbon + rocky banks stepping down with the sightline ----
    ys = [-24, -30, -36, -42, -48, -54, -60, -66, -72, -78]
    xs = [-1.0, -2.2, -2.6, -1.0, 1.4, 2.4, 1.6, -0.6, -2.2, -1.4]

    def halfw(y):
        return 3.0 + (abs(y) - 24.0) * 0.085

    def xc_at(y):
        for i in range(len(ys) - 1):
            if ys[i] >= y >= ys[i + 1]:
                t = (ys[i] - y) / (ys[i] - ys[i + 1])
                return xs[i] + (xs[i + 1] - xs[i]) * t
        return xs[-1]

    for i in range(len(ys) - 1):
        y0, y1, x0, x1 = ys[i], ys[i + 1], xs[i], xs[i + 1]
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        w = halfw(my)
        # near the bank-top sightline so the whole winding river ribbon stays visible, not hidden behind nearer banks
        zr = cut(my) + 0.88
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy) + 0.3
        yaw = math.degrees(math.atan2(-dx, dy))
        B.box((mx, my, zr - 0.3), (2 * w, ln, 0.6), river_m, yaw)
        for fo in ((0.3, 0.4), (-0.5, -0.9)):
            B.box((mx + fo[0], my + fo[1], zr + 0.03), (0.42, 2.2, 0.05), foam, yaw)
            B.box((mx - fo[0] * 1.4, my + fo[1] * 0.6, zr + 0.03), (0.3, 1.5, 0.05), foam, yaw)
    for i, yy in enumerate(ys):
        xc, w = xs[i], halfw(ys[i])
        top = cut(yy) + 0.92
        for side in (-1, 1):
            inner = xc + side * w
            outer = side * 38.0
            cx = (inner + outer) / 2
            width = abs(outer - inner)
            B.box((cx, yy, top - 2.0), (width, 6.3, 4.0), rock)
            B.box((cx, yy, top + 0.02), (width, 6.0, 0.1), grass_tex if i % 2 else rock)
    # river boulders along the edges
    for k in range(22):
        yi = rng.uniform(-74, -27)
        side = -1 if k % 2 else 1
        xi = xc_at(yi) + side * (halfw(yi) + rng.uniform(-0.5, 0.5))
        s = rng.uniform(0.45, 0.95)
        B.box((xi, yi, cut(yi) + 0.9 + s * 0.15), (s, s * 1.1, s * 0.8), stone)

    # ---- framing knolls beside the terrace (rock + grass cap) ----
    for side in (-1, 1):
        B.box((side * 14.2, -16.5, 0.25 - 2.0), (10.2, 16.0, 4.0), rock)
        B.box((side * 14.2, -16.5, 0.28), (10.2, 15.6, 0.12), grass_tex)

    # ---- suspension footbridge across the gorge at y = -33 ----
    yb, dz = -33.0, 0.9
    for k in range(46):
        bx = -12.1 + k * 0.55
        B.box((bx, yb, dz - 0.09), (0.49, 1.2, 0.14), wood if k % 3 else wood2)
    B.box((0, yb - 0.52, dz - 0.28), (26.4, 0.12, 0.34), steel)
    B.box((0, yb + 0.52, dz - 0.28), (26.4, 0.12, 0.34), steel)
    for tx in (-8.8, 8.8):
        for lx in (-0.52, 0.52):
            B.box((tx + lx, yb, dz + 3.2), (0.24, 0.24, 6.4), steel)
        for cz in (2.3, 3.7, 5.1, 6.3):
            B.box((tx, yb, dz + cz - 0.75), (1.3, 0.2, 0.2), steel)
        B.box((tx, yb, dz + 6.52), (1.7, 0.7, 0.3), orange)
        B.box((tx, yb, 0.2), (1.9, 1.7, 0.5), stone)
    ztop = dz + 6.7

    def cable_z(x):
        return ztop - 2.3 * (1 - (x / 8.8) ** 2)

    n = 48
    for k in range(n):
        xa = -8.8 + 17.6 * k / n
        xb = -8.8 + 17.6 * (k + 1) / n
        xm = (xa + xb) / 2
        B.box((xm, yb, (cable_z(xa) + cable_z(xb)) / 2), (abs(xb - xa) + 0.06, 0.12, 0.16), steel)
    for sgn in (-1, 1):
        for k in range(14):
            t0, t1 = k / 14.0, (k + 1) / 14.0
            xa, za = sgn * (8.8 + 4.4 * t0), ztop + (dz + 0.25 - ztop) * t0
            xb, zb = sgn * (8.8 + 4.4 * t1), ztop + (dz + 0.25 - ztop) * t1
            B.box(((xa + xb) / 2, yb, (za + zb) / 2), (abs(xb - xa) + 0.05, 0.12, 0.14), steel)
    for k in range(-8, 9):
        hx = k * 1.0
        B.box((hx, yb, (cable_z(hx) + dz) / 2), (0.05, 0.05, cable_z(hx) - dz), steel)

    # ---- houses: knolls flanking the terrace + far-bank hamlets ----
    ghar(B, NM, -12.8, -16.0, w=4.6, d=3.6, floors=2, kind="newari", z=0.3, face=1, lit=lit, seed=1,
         detail=True, side_windows=True)
    ghar(B, NM, 13.0, -16.6, w=4.8, d=3.6, floors=2, kind="ghar", wall=NM["white"], z=0.3, face=1, lit=lit,
         seed=2, chimney=True, detail=True, side_windows=True)
    hwalls = [NM["white"], NM["ochre"], NM["rose"], NM["sand"]]
    hroofs = [NM["slate"], NM["tile"]]
    hlit = NM["winlit"] if lit else None
    hamlet(B, hwalls, hroofs, hlit, rng, -38, -15, -50, cut(-50) + 0.86, 8, w=(1.9, 3.1), gap=1.2,
           lit_prob=0.55, face=1, detail=True)
    hamlet(B, hwalls, hroofs, hlit, rng, 15, 38, -51, cut(-51) + 0.86, 8, w=(1.9, 3.1), gap=1.2,
           lit_prob=0.55, face=1, detail=True)
    hamlet(B, hwalls, hroofs, hlit, rng, -31, -9, -70, cut(-70) + 0.86, 7, w=(2.0, 3.2), gap=1.2,
           lit_prob=0.6, face=1, detail=True)
    hamlet(B, hwalls, hroofs, hlit, rng, 9, 31, -70, cut(-70) + 0.86, 7, w=(2.0, 3.2), gap=1.2,
           lit_prob=0.6, face=1, detail=True)
    # terrace dressing: two lamp posts by the parapet, marigold pots, stone bench west
    for lx in (-6.8, 7.2):
        B.box((lx, -4.35, 1.28), (0.12, 0.12, 2.56), darkwood)
        B.box((lx, -4.35, 2.62), (0.34, 0.34, 0.34), lampglow if lit else stone)
        B.box((lx, -4.35, 0.14), (0.36, 0.36, 0.28), stone)
    for fx in (-4.4, -3.4, -2.4, 3.3, 4.3):
        B.box((fx, -4.85, 0.26), (0.42, 0.42, 0.44), stone)
        B.box((fx, -4.85, 0.62), (0.36, 0.36, 0.3), grass_tex)
        B.box((fx, -4.85, 0.82), (0.24, 0.24, 0.2), flower)
    B.box((-9.6, 2.2, 0.3), (3.2, 0.8, 0.6), stone)
    # shared props: lantern bollards, signpost, waste bin, chautari on the flanking ground, parked bike
    for sx, yw in ((-11.6, 0), (11.6, 180)):
        pokhara_props.lantern_bollard(B, PM, sx, -4.4, 0.0, yaw=yw, seed=int(sx))
    pokhara_props.signpost(B, PM, 10.8, 2.0, 0.0, yaw=-22, seed=3)
    pokhara_props.trash_bin(B, PM, 11.4, 0.2, 0.0, yaw=18, seed=4)
    pokhara_props.chautari_platform(B, PM, -17.8, 3.2, 0.0, size=3.8, seed=9)
    B.build()

    # prayer flags along the bridge cable (cord + cloth, lifelib sway)
    _flag_string("pst_flags", (-8.8, yb + 0.08, ztop), (8.8, yb + 0.08, ztop), flagmats, darkwood,
                 n=26, sag=-2.3, fw=0.42, fh=0.36, seed=31, amp=1.2)

    Bt = Batch("pst_trees")
    pokhara_props.broadleaf_tree(Bt, PM, -13.6, 3.6, 0.0, scale=0.95, seed=81)
    pokhara_props.pine_tree(Bt, PM, 13.4, 2.4, 0.0, scale=1.15, seed=82)
    pokhara_props.pine_tree(Bt, PM, -16.6, -11.0, 0.34, scale=1.25, seed=83)
    pokhara_props.broadleaf_tree(Bt, PM, 17.4, -11.6, 0.34, scale=1.0, seed=84)
    pokhara_props.pine_tree(Bt, PM, -18.8, -24.0, bankz(-24), scale=1.3, seed=85)
    pokhara_props.broadleaf_tree(Bt, PM, 18.4, -25.0, bankz(-25), scale=1.1, seed=86)
    pokhara_props.pine_tree(Bt, PM, -12.5, -47.0, bankz(-47), scale=1.25, seed=87)
    pokhara_props.pine_tree(Bt, PM, 11.6, -48.0, bankz(-48), scale=1.2, seed=88)
    pokhara_props.broadleaf_tree(Bt, PM, -20.5, -67.5, bankz(-67.5), scale=1.15, seed=89)
    pokhara_props.pine_tree(Bt, PM, 21.0, -68.0, bankz(-68), scale=1.3, seed=90)
    pokhara_props.pine_tree(Bt, PM, -26.5, -33.0, bankz(-33), scale=1.3, seed=91)
    pokhara_props.broadleaf_tree(Bt, PM, 26.0, -34.0, bankz(-34), scale=1.05, seed=92)
    pokhara_props.pine_tree(Bt, PM, -30.0, -58.0, bankz(-58), scale=1.35, seed=93)
    pokhara_props.broadleaf_tree(Bt, PM, 30.5, -59.0, bankz(-59), scale=1.1, seed=94)
    for i, (sx, sy, sz, sc) in enumerate((
            (-12.9, -8.2, 0.34, 0.85), (12.9, -8.6, 0.34, 0.85),
            (-19.2, -12.0, 0.34, 0.95), (19.0, -13.0, 0.34, 0.9),
            (-15.0, -22.0, 0.30, 0.8), (15.2, -22.5, 0.30, 0.8))):
        pokhara_props.shrub(Bt, PM, sx, sy, sz, scale=sc, seed=100 + i)
    for i, (fx, fy, fz) in enumerate(((-12.0, -3.4, 0.0), (12.0, -2.6, 0.0),
                                      (-15.6, 5.6, 0.0), (15.8, 5.2, 0.0))):
        pokhara_props.wildflower_patch(Bt, PM, fx, fy, fz, radius=0.9, count=9, seed=110 + i)
    # reeds at the river's edge on the near banks
    for i, ry in enumerate((-29.0, -35.5, -41.0, -47.5, -53.0)):
        side = -1 if i % 2 else 1
        rx = xc_at(ry) + side * (halfw(ry) - 0.25)
        pokhara_props.reeds(Bt, PM, rx, ry, cut(ry) + 0.9, count=10, height=1.05, seed=120 + i)

    def clear(x, y):
        if abs(x) < 14.3 and -5.8 < y < 11.0:
            return True
        if 16.0 < abs(x) < 19.6 and 1.0 < y < 5.6:
            return True
        return False
    for i, (rx0, ry0, rx1, ry1) in enumerate(((-36.0, 11.2, 36.0, 24.0),
                                              (-36.0, -5.4, -14.4, 11.2),
                                              (14.4, -5.4, 36.0, 11.2))):
        pokhara_props.grass_field(Bt, PM, (rx0, ry0, rx1, ry1), z_fn=lambda x, y: 0.0,
                                  density=0.10, min_dist=1.6, keep_clear_fn=clear, seed=130 + i)
    Bt.build()

    if lit:
        for lx in (-6.8, 7.2):
            point((lx, -4.35, 2.4), "#ffc27a", 24, 0.4)
        for sx in (-11.6, 11.6):
            point((sx, -4.4, 1.25), "#ffc27a", 22, 0.4)
    if night:
        lk["haze"] = dict(color="#26365c", start=24.0, scale=55.0, max=0.26)
    if look == "dusk":
        lk["haze"] = dict(color="#e8b592", start=45.0, scale=130.0, max=0.45)
        mote = emit_mat("pst_mote", "#ffe0a8", 1.5)
        Bm = Batch("pst_motes")
        for i in range(28):
            s = rng.uniform(0.02, 0.04)
            Bm.box((rng.uniform(-10, 10), rng.uniform(-6, 10), rng.uniform(0.8, 4.2)), (s, s, s), mote)
        Bm.build()

    # all-3D far layer: 3D Himalaya + foothills, procedural sky, 3D moon for dusk/night looks
    _far3d()
    _sky3d(lk)
    if look in ("dusk", "night"):
        _moon("pst_moon", (-145, -1200, 450))

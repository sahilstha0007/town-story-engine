"""pokhara_sarangkot: all-3D recipe set — Sarangkot sunrise deck.
Wooden viewing deck with rail at the far edge (-y), small tea shelter east,
bench west, prayer flags; 3D Himalaya + foothills far north (-y).
Actors near origin on the deck; default camera (+y) looks to the peaks."""
import math
import os
import sys

import bpy
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
from sets import (Batch, mat, plane, point, grass_mat, tex_mat, box_tex_mat, hexcol)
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
    lit = lk.get("name") in ("dusk", "night")
    NM = nep_mats("psk", real=True, detail=True)
    PM = pokhara_props.props_materials("psk_pkp")
    grass = grass_mat("psk_grass")
    wood = box_tex_mat("psk_wood_tex", "woodplank", tile=2.4, tint="#a97e56", tint_mix=0.45, rough=0.82,
                       normal=0.55)
    wood2 = box_tex_mat("psk_wood2", "woodplank", tile=2.6, tint="#8f6743", tint_mix=0.55, bright=0.92,
                        rough=0.86, normal=0.55)
    timber = NM["timber"]
    darkwood = NM["dark"]
    white = NM["white"]
    slate = NM["slate"]
    stone = box_tex_mat("psk_stone", "stone", tile=2.6, tint="#8c867f", tint_mix=0.5, rough=0.86,
                        normal=0.55, grime=0.2, grime_height=0.5)
    dirt = tex_mat("psk_path", "dirt", tile=3.0, tint="#8a6844", tint_mix=0.45, rough=0.95)
    ridge = tex_mat("psk_ridge", "grass", tile=10.0, tint="#33553c", tint_mix=0.65, bright=0.82, rough=0.95)
    flagmats = [mat("psk_flag%d" % i, c, 0.9) for i, c in enumerate(FLAG)]

    plane("psk_hill", -80, -60, 80, 40, -0.8, grass)
    plane("psk_path", -1.3, 2, 1.3, 26, -0.5, dirt)

    # valley floor extends to the 3D foothill front so no gap shows under the horizon
    plane("psk_valley", -440, -445, 440, -59.5, -0.82, ridge)
    # horizon closure: mid-distance forested ridges closing the hill plane edge before the 3D foothills
    Bx = Batch("psk_ridge")
    Bx.box((0, -62.5, -0.4), (168, 6.0, 5.6), ridge)
    Bx.box((-46, -62.0, 0.4), (58, 6.0, 6.4), ridge)
    Bx.box((44, -62.0, 0.2), (54, 6.0, 6.0), ridge)
    Bx.box((0, -36.0, -2.6), (120, 7.0, 4.2), ridge)
    Bx.build()

    B = Batch("psk_sarangkot_set")
    # wooden deck (top at z=0): individual planks + frame + fascia
    B.box((0, 0, -0.34), (21.8, 10.8, 0.26), darkwood)
    for k in range(22):
        px = -10.5 + k
        B.box((px, 0, -0.11), (0.94, 11.0, 0.22), wood if k % 3 else wood2)
    B.box((0, 5.5, -0.18), (22.2, 0.26, 0.44), timber)
    B.box((-11.0, 0, -0.18), (0.26, 11.0, 0.44), timber)
    B.box((11.0, 0, -0.18), (0.26, 11.0, 0.44), timber)
    # far rail: timber posts with caps, top + mid rails
    for rx in range(-10, 11, 2):
        B.box((rx, -5.0, 0.55), (0.18, 0.18, 1.1), timber)
        B.box((rx, -5.0, 1.12), (0.26, 0.26, 0.07), darkwood)
    B.box((0, -5.0, 1.06), (20.6, 0.16, 0.12), timber)
    B.box((0, -5.0, 0.60), (20.6, 0.11, 0.10), timber)
    # tea shelter east (7,-1): back wall, posts, slate roof, counter
    B.box((7, -3.4, 1.5), (4.6, 0.35, 3.0), white)
    for px in (5.0, 9.0):
        B.box((px, -0.8, 1.3), (0.20, 0.20, 2.6), timber)
        B.box((px, -3.4, 1.3), (0.20, 0.20, 2.6), timber)
    B.box((7, -2.0, 3.1), (5.4, 3.4, 0.18), slate)
    B.box((7, -2.05, 3.24), (5.8, 3.7, 0.08), darkwood)
    B.box((7, -1.6, 0.55), (4.2, 1.0, 1.1), wood)
    B.box((7, -1.6, 1.14), (4.4, 1.2, 0.1), timber)
    # bench west + telescope post (sunrise viewpoint dressing)
    B.box((-7, -2.5, 0.55), (4.2, 0.55, 0.18), wood)
    for bz in (-3.7, -2.3):
        B.box((bz, -2.5, 0.27), (0.22, 0.5, 0.54), timber)
    for zz in (1.0, 1.35):
        B.box((-7, -2.9, zz), (4.2, 0.12, 0.35), wood)
    B.box((-3.5, -3.8, 0.8), (0.5, 0.5, 1.6), stone)
    B.box((-3.5, -4.3, 1.75), (0.35, 1.1, 0.4), darkwood)
    # prayer-flag pole at the deck corner + short corner pole on the east
    B.cone((-10.5, -4.8, 0.0), 0.14, 0.09, 4.4, timber, 8, 0)
    B.box((10.4, -4.85, 1.45), (0.14, 0.14, 2.9), timber)
    # shared props: lantern bollards, umbrella table, signpost, waste bin
    for sx in (-10.2, 10.2):
        pokhara_props.lantern_bollard(B, PM, sx, -4.25, 0.0, yaw=180 if sx > 0 else 0, seed=int(sx))
    pokhara_props.cafe_umbrella(B, PM, -8.7, 3.4, 0.0, yaw=18, color="teal", table=True, chairs=2, seed=5)
    pokhara_props.signpost(B, PM, 10.2, 4.0, 0.0, yaw=-18, seed=6)
    pokhara_props.trash_bin(B, PM, 10.2, 2.6, 0.0, yaw=22, seed=7)
    # Sarangkot hill houses flanking the deck (z=-0.8 on the hill plane) + hamlets further along the ridge
    ghar(B, NM, -15.8, 1.0, w=5.2, d=3.8, floors=2, kind="ghar", wall=NM["white"], z=-0.8, face=1, lit=lit,
         seed=1, chimney=True, detail=True, side_windows=True)
    ghar(B, NM, 15.8, 1.5, w=5.2, d=3.8, floors=2, kind="newari", z=-0.8, face=1, lit=lit, seed=2,
         detail=True, side_windows=True)
    ghar(B, NM, -19.5, -7.0, w=4.8, d=3.6, floors=2, kind="newari", z=-0.8, face=1, lit=lit, seed=3,
         detail=True, side_windows=True)
    ghar(B, NM, 19.5, -6.5, w=4.8, d=3.6, floors=2, kind="ghar", wall=NM["rose"], z=-0.8, face=1, lit=lit,
         seed=4, chimney=True, detail=True, side_windows=True)
    # hillside village below the deck rail (in the az0 sight cone, roofs peek over the rail under the peaks)
    ghar(B, NM, -6.4, -9.4, w=4.6, d=3.4, floors=2, fh=2.25, kind="ghar", wall=NM["white"], z=-0.8, face=1,
         lit=lit, seed=5, chimney=True, detail=True, side_windows=True)
    ghar(B, NM, 5.2, -9.8, w=4.4, d=3.4, floors=2, fh=2.2, kind="newari", z=-0.8, face=1, lit=lit, seed=6,
         detail=True, side_windows=True)
    ghar(B, NM, -9.6, -16.2, w=4.4, d=3.4, floors=2, fh=2.2, kind="newari", z=-0.8, face=1, lit=lit, seed=7,
         detail=True, side_windows=True)
    ghar(B, NM, 8.4, -16.6, w=4.4, d=3.4, floors=2, fh=2.3, kind="ghar", wall=NM["ochre"], z=-0.8, face=1,
         lit=lit, seed=8, chimney=True, detail=True, side_windows=True)
    hwalls = [NM["white"], NM["ochre"], NM["rose"]]
    hroofs = [NM["slate"], NM["tile"]]
    hlit = NM["winlit"] if lit else None
    hamlet(B, hwalls, hroofs, hlit, rng, -46, -24, -5.5, -0.8, 9, w=(1.8, 3.0), gap=1.3, lit_prob=0.6, face=1,
           detail=True)
    hamlet(B, hwalls, hroofs, hlit, rng, 24, 46, -4.5, -0.8, 9, w=(1.8, 3.0), gap=1.3, lit_prob=0.6, face=1,
           detail=True)
    B.build()

    # prayer flags: pole top -> shelter roof corner, and pole -> east corner pole (cords + cloth, lifelib sway)
    _flag_string("psk_flags", (-10.5, -4.8, 4.3), (5.2, -3.2, 3.4), flagmats, darkwood, n=14, sag=-0.8,
                 seed=13, amp=1.7)
    _flag_string("psk_flags2", (-10.5, -4.8, 4.3), (10.4, -4.85, 2.85), flagmats, darkwood, n=16, sag=-0.55,
                 seed=14, amp=1.5)

    Bt = Batch("psk_trees")
    pokhara_props.pine_tree(Bt, PM, -21.8, 1.8, -0.8, scale=1.25, seed=41)
    pokhara_props.broadleaf_tree(Bt, PM, 21.8, 1.2, -0.8, scale=1.0, seed=42)
    pokhara_props.pine_tree(Bt, PM, -24.5, -4.5, -0.8, scale=1.4, seed=43)
    pokhara_props.broadleaf_tree(Bt, PM, 24.5, -3.8, -0.8, scale=1.1, seed=44)
    pokhara_props.pine_tree(Bt, PM, -27.0, -11.0, -0.8, scale=1.35, seed=45)
    pokhara_props.broadleaf_tree(Bt, PM, 27.5, -10.5, -0.8, scale=1.1, seed=46)
    pokhara_props.broadleaf_tree(Bt, PM, -22.5, -21.0, -0.8, scale=1.2, seed=47)
    pokhara_props.pine_tree(Bt, PM, 22.0, -20.0, -0.8, scale=1.35, seed=48)
    pokhara_props.shrub(Bt, PM, -12.4, 4.6, -0.8, scale=0.9, seed=51)
    pokhara_props.shrub(Bt, PM, 12.4, 4.2, -0.8, scale=0.9, seed=52)
    pokhara_props.shrub(Bt, PM, -12.2, -6.0, -0.8, scale=0.85, seed=53)
    pokhara_props.shrub(Bt, PM, 12.5, -6.1, -0.8, scale=0.85, seed=54)
    for i, (fx, fy) in enumerate(((-13.0, 3.4), (13.1, 3.1), (-12.9, -7.4), (13.0, -7.2))):
        pokhara_props.wildflower_patch(Bt, PM, fx, fy, -0.8, radius=0.9, count=9, seed=60 + i)

    def clear(x, y):
        if abs(x) < 11.6 and -5.8 < y < 6.0:
            return True
        if abs(x) < 1.6 and y > 1.8:
            return True
        if 12.9 < abs(x) < 18.6 and -1.5 < y < 3.9:
            return True
        if 16.8 < abs(x) < 22.2 and -9.2 < y < -4.8:
            return True
        if -9.0 < x < -3.7 and -11.5 < y < -7.5:
            return True
        if 2.7 < x < 7.7 and -11.8 < y < -7.8:
            return True
        if -12.2 < x < -6.8 and -18.2 < y < -14.2:
            return True
        if 6.0 < x < 11.0 and -18.6 < y < -14.6:
            return True
        return False
    pokhara_props.grass_field(Bt, PM, (-34.0, -24.0, 34.0, 20.0), z_fn=lambda x, y: -0.8,
                              density=0.10, min_dist=1.55, keep_clear_fn=clear, seed=71)
    Bt.build()

    # paraglider + birds over the valley (morning thermals)
    Bp = Batch("psk_sky")
    pokhara_props.paraglider_v2(Bp, PM, 8.0, -28.0, 7.5, yaw=-18, colors=("red", "gold"), seed=3)
    pokhara_props.bird_flock(Bp, PM, -9.0, -34.0, 9.0, yaw=14, count=7, spread=5.0, seed=4)
    Bp.build()

    for sx in (-10.2, 10.2):
        point((sx, -4.25, 1.25), "#ffc27a", 26, 0.4)
    point((7, -1, 2.2), "#ffc27a", 30, 0.4)

    # all-3D far layer: 3D Himalaya + foothills, procedural sky, 3D moon for dawn/dusk/night looks
    _far3d()
    _sky3d(lk)
    if lk.get("name") in ("morning", "dusk", "night"):
        _moon("psk_moon", (-145, -1200, 450))

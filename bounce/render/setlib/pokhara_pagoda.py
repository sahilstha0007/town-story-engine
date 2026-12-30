"""pokhara_pagoda: all-3D recipe set — World Peace Pagoda terrace.
White stupa on a stone terrace above the lake; terrace rail far edge (-y),
prayer flags, pines; lake, 3D Himalaya + foothills far north (-y). Actors near
origin on the terrace; default camera (+y) looks across to lake + peaks."""
import math
import os
import sys

import bpy
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
from sets import (Batch, mat, plane, grass_mat, tex_mat, box_tex_mat, lake_mat,
                  point, hexcol)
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


def _far3d(peak=(-150.0, -1050.0, 205.0), scale=0.46):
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
    NM = nep_mats("ppg", real=True, detail=True)
    PM = pokhara_props.props_materials("ppg_pkp")
    grass = grass_mat("ppg_grass")
    stone = box_tex_mat("ppg_stone", "stone", tile=2.6, tint="#9a958c", tint_mix=0.45, rough=0.9,
                        normal=0.55, grime=0.22, grime_height=0.45)
    white = box_tex_mat("ppg_white", "plaster", tile=2.6, tint="#f8f3e8", tint_mix=0.92, rough=0.72,
                        normal=0.22, bright=1.32)
    gold = mat("ppg_gold", "#dfb040", 0.28, spec=0.8)
    dark = mat("ppg_dark", "#2e2a26", 0.8)
    slate = box_tex_mat("ppg_slate", "slate", tile=2.2, tint="#4a5560", tint_mix=0.45, rough=0.65,
                        normal=0.65)
    water = lake_mat("ppg_lake", deep="#0b4f5c", shallow="#2fa7a0", rough_far=0.035, rough_near=0.16,
                     shore_y=-25.0, falloff=14.0, bump=0.10, wind=0.9, breeze="#49bdb2",
                     breeze_rough=(0.08, 0.20), fine=0.26, animate=True)
    sand = tex_mat("ppg_sand", "pebbles", tile=4.0, tint="#c9b18a", tint_mix=0.55, rough=0.9)
    bank = tex_mat("ppg_bank", "grass", tile=5.0, tint="#3f6b3c", tint_mix=0.55, bright=0.9)
    ridge = tex_mat("ppg_ridge", "grass", tile=9.0, tint="#33553c", tint_mix=0.65, bright=0.8, rough=0.95)
    flagmats = [mat("ppg_flag%d" % i, c, 0.9) for i, c in enumerate(FLAG)]

    plane("ppg_hill", -80, -70, 80, 40, -0.6, grass)
    plane("ppg_sand", -80, -26, 80, -16, -0.3, sand)
    # lake extends to the 3D foothill front so no gap shows under the horizon
    plane("ppg_lake", -440, -445, 440, -25, -0.25, water)
    # near lake-shore ridge strip in front of the 3D Himalaya
    Bx = Batch("ppg_ridge")
    Bx.box((0, -80, 0.9), (166, 5.0, 3.8), ridge)
    Bx.box((-58, -80, 2.6), (70, 5.0, 5.2), ridge)
    Bx.box((62, -80, 2.3), (62, 5.0, 4.4), ridge)
    Bx.build()

    B = Batch("ppg_pagoda_set")
    # terrace slab (top at z=0 so actors stand on it) + plinth course
    B.box((0, 0, -0.4), (24.0, 17.0, 0.8), stone)
    B.box((0, -8.2, 0.25), (24.4, 0.7, 0.5), slate)
    # stupa centre-back (0,-4): square base, dome, drum, gold spire, 4 niches
    B.box((0, -4, 0.6), (6.4, 6.4, 1.2), white)
    B.cone((0, -4, 1.2), 3.1, 2.0, 2.8, white, 14, 0)
    B.cone((0, -4, 4.0), 1.7, 1.05, 1.3, white, 14, 0)
    B.cone((0, -4, 5.3), 0.55, 0.05, 1.7, gold, 8, 0)
    for nx, ny in [(0, -0.75), (0, -7.25), (-3.25, -4), (3.25, -4)]:
        B.box((nx, ny, 1.1), (1.1, 0.18, 1.5) if ny != -4 else (0.18, 1.1, 1.5), dark)
    # terrace rail at the far (-y) edge: stone piers with caps + timber top/mid rails
    for rx in range(-11, 12, 2):
        B.box((rx, -7.6, 0.55), (0.24, 0.24, 1.06), stone)
        B.box((rx, -7.6, 1.12), (0.32, 0.32, 0.12), slate)
    B.box((0, -7.6, 1.04), (23.0, 0.16, 0.12), NM["timber"])
    B.box((0, -7.6, 0.66), (23.0, 0.10, 0.09), NM["timber"])
    # offering bowls + incense sticks near the stupa front
    for bx in (-1.6, 0, 1.6):
        B.cone((bx, -0.4, 0.0), 0.42, 0.3, 0.35, slate, 10, 0)
    # low stone benches on the terrace sides
    B.box((-8, 2, 0.3), (3.4, 0.8, 0.6), stone)
    B.box((8, 2, 0.3), (3.4, 0.8, 0.6), stone)
    # shared props: lantern bollards flanking the rail, signpost, waste bin
    for sx in (-10.6, 10.6):
        pokhara_props.lantern_bollard(B, PM, sx, -6.5, 0.0, yaw=180 if sx > 0 else 0, seed=int(sx))
    pokhara_props.signpost(B, PM, -10.2, 5.2, 0.0, yaw=18, seed=3)
    pokhara_props.trash_bin(B, PM, 10.3, 4.9, 0.0, yaw=-25, seed=4)
    # monastery houses flanking the terrace (on the hill, z=-0.6) + a village strip on the lake bank below
    ghar(B, NM, -16.0, 4.5, w=5.4, d=4.0, floors=2, kind="ghar", wall=NM["white"], z=-0.6, face=1, lit=lit,
         seed=1, detail=True, side_windows=True)
    ghar(B, NM, 16.2, 4.8, w=5.2, d=3.8, floors=2, kind="newari", z=-0.6, face=1, lit=lit, seed=2,
         detail=True, side_windows=True)
    B.box((0, -20.5, -0.47), (78, 6.0, 0.5), bank)
    # lakeside bank village inside the az0 sight cone: 2-storey roofs must clear the terrace rail line (z~4.3 at this depth)
    ghar(B, NM, -9.5, -19.3, w=4.0, d=3.2, floors=2, fh=2.2, kind="ghar", wall=NM["ochre"], z=-0.24, face=1,
         lit=lit, seed=3, chimney=True, detail=True, side_windows=True)
    ghar(B, NM, -4.0, -20.4, w=3.8, d=3.2, floors=2, fh=2.0, kind="newari", z=-0.24, face=1, lit=lit, seed=4,
         detail=True, side_windows=True)
    ghar(B, NM, 3.6, -20.8, w=3.8, d=3.2, floors=2, fh=2.2, kind="newari", z=-0.24, face=1, lit=lit, seed=5,
         detail=True, side_windows=True)
    ghar(B, NM, 9.4, -20.2, w=4.0, d=3.2, floors=2, fh=2.0, kind="ghar", wall=NM["rose"], z=-0.24, face=1,
         lit=lit, seed=6, chimney=True, detail=True, side_windows=True)
    ghar(B, NM, 15.4, -19.5, w=3.8, d=3.2, floors=2, fh=2.2, kind="ghar", wall=NM["white"], z=-0.24, face=1,
         lit=lit, seed=7, detail=True, side_windows=True)
    hwalls = [NM["white"], NM["ochre"], NM["rose"]]
    hroofs = [NM["slate"], NM["tile"]]
    hlit = NM["winlit"] if lit else None
    hamlet(B, hwalls, hroofs, hlit, rng, -42, -22, -2.0, -0.6, 9, w=(1.8, 3.0), gap=1.3, lit_prob=0.6, face=1,
           detail=True)
    hamlet(B, hwalls, hroofs, hlit, rng, 22, 42, -1.5, -0.6, 9, w=(1.8, 3.0), gap=1.3, lit_prob=0.6, face=1,
           detail=True)
    B.build()

    # prayer flags: stupa top -> terrace corners (cords + cloth, lifelib sway)
    _flag_string("ppg_flags_R", (2.4, -4.0, 5.6), (11.0, -7.4, 1.85), flagmats, NM["dark"], n=11, sag=-0.75,
                 seed=11, amp=1.8)
    _flag_string("ppg_flags_L", (-2.4, -4.0, 5.6), (-11.0, -7.4, 1.85), flagmats, NM["dark"], n=11, sag=-0.75,
                 seed=12, amp=1.8)

    Bt = Batch("ppg_trees")
    pokhara_props.broadleaf_tree(Bt, PM, -14.6, -1.5, -0.6, scale=1.05, seed=21)
    pokhara_props.pine_tree(Bt, PM, 14.4, -2.2, -0.6, scale=1.25, seed=22)
    pokhara_props.pine_tree(Bt, PM, -21.5, 5.0, -0.6, scale=1.35, seed=23)
    pokhara_props.broadleaf_tree(Bt, PM, 21.5, 5.5, -0.6, scale=1.0, seed=24)
    pokhara_props.broadleaf_tree(Bt, PM, -27.0, -7.5, -0.6, scale=1.15, seed=25)
    pokhara_props.pine_tree(Bt, PM, 27.5, -9.0, -0.6, scale=1.3, seed=26)
    pokhara_props.pine_tree(Bt, PM, -23.0, 11.0, -0.6, scale=1.2, seed=27)
    pokhara_props.broadleaf_tree(Bt, PM, 24.5, 12.0, -0.6, scale=1.1, seed=28)
    pokhara_props.shrub(Bt, PM, -12.6, -6.9, -0.3, scale=0.85, seed=31)
    pokhara_props.shrub(Bt, PM, 12.6, -6.9, -0.3, scale=0.8, seed=32)
    pokhara_props.shrub(Bt, PM, -13.2, 1.2, -0.6, scale=0.9, seed=33)
    pokhara_props.shrub(Bt, PM, 13.2, 1.4, -0.6, scale=0.9, seed=34)
    # wildflowers tucked along the terrace footing
    for i, (fx, fy) in enumerate(((-12.8, 5.4), (12.9, 5.8), (-13.1, -3.2), (13.0, -2.6))):
        pokhara_props.wildflower_patch(Bt, PM, fx, fy, -0.6, radius=0.9, count=9, seed=50 + i)
    # hillside + foreground lawn grass (outside terrace slab)
    def clear(x, y):
        if abs(x) < 12.4 and -8.8 < y < 9.0:
            return True
        if 13.0 < abs(x) < 19.4 and 1.8 < y < 7.4:
            return True
        return False
    pokhara_props.grass_field(Bt, PM, (-34.0, -16.0, -12.5, 20.0), z_fn=lambda x, y: -0.6,
                              density=0.11, min_dist=1.6, keep_clear_fn=clear, seed=61)
    pokhara_props.grass_field(Bt, PM, (12.5, -16.0, 34.0, 20.0), z_fn=lambda x, y: -0.6,
                              density=0.11, min_dist=1.6, keep_clear_fn=clear, seed=62)
    pokhara_props.grass_field(Bt, PM, (-14.0, 9.0, 14.0, 22.0), z_fn=lambda x, y: -0.6,
                              density=0.20, min_dist=1.05, keep_clear_fn=clear, seed=63)
    Bt.build()

    # moored rowboats on the lake below the village (bob via lifelib)
    for k, (nm, bx, by, yaw) in enumerate((
            ("rowboat_red", -6.6, -27.2, 74), ("rowboat_yellow", 0.4, -28.0, 104),
            ("rowboat_blue", 6.8, -29.2, 58))):
        r = proplib.build(nm)
        r.location = (bx, by, -0.24)
        r.rotation_euler = (0, 0, math.radians(yaw))
        lifelib.register(r, "bob", amp_z=0.035, amp_roll=2.0, amp_pitch=1.0, freq=0.4, seed=20 + k)

    if lit:
        for sx in (-10.6, 10.6):
            point((sx, -6.5, 1.25), "#ffc27a", 26, 0.4)

    # all-3D far layer: 3D Himalaya + foothills, procedural sky, 3D moon for dusk/night looks
    _far3d()
    _sky3d(lk)
    if lk.get("name") in ("dusk", "night"):
        _moon("ppg_moon", (-145, -1200, 450))

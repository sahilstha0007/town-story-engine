"""pokhara_stall: all-3D set — roadside tea stall + chautari pipal.
Stall behind the actors (-y): counter, real plaster back wall, posts,
corrugated roof, swaying striped awning, jars/kettle, Flow signs; real
chautari stone platform + pipal tree west; prayer flags; terracotta hills
with hamlets; nepalikit v2 houses; utility wires; props
and pokhara_props vegetation; 3D Himalaya + foothills + procedural sky.
Actors near origin, camera side (+y) clear."""
import math
import os
import sys

import bpy
from sets import (Batch, mat, emit_mat, plane, point, grass_mat, concrete_mat, stepped_wall,
                  tex_mat, pic_mat, pic_plane, box_tex_mat, hexcol)
from nepalikit import materials as nep_mats, ghar, hamlet

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import lifelib
import pokhara_props

_ROOT = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))
FLAG = ["#3a6fd8", "#e8e2d4", "#c93a32", "#2f9e44", "#e8b93a"]


def _rod(B, matl, p0, p1, w, h=None):
    h = w if h is None else h
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    ln = math.sqrt(dx * dx + dy * dy + dz * dz)
    if ln < 1e-6:
        return
    dx, dy, dz = dx / ln, dy / ln, dz / ln
    pad = min(0.03, ln * 0.1)
    a0 = (p0[0] - dx * pad, p0[1] - dy * pad, p0[2] - dz * pad)
    a1 = (p1[0] + dx * pad, p1[1] + dy * pad, p1[2] + dz * pad)
    sl = math.hypot(dy, dx)
    if sl < 1e-5:
        sx, sy, sz = 1.0, 0.0, 0.0
    else:
        sx, sy, sz = dy / sl, -dx / sl, 0.0
    ux = dy * sz - dz * sy
    uy = dz * sx - dx * sz
    uz = dx * sy - dy * sx
    sw, hw = w / 2.0, h / 2.0
    vs, fs = B.parts.setdefault(matl, ([], []))
    o = len(vs)
    for (px, py, pz) in (a0, a1):
        for (a, c) in ((-sw, -hw), (sw, -hw), (sw, hw), (-sw, hw)):
            vs.append((px + sx * a + ux * c, py + sy * a + uy * c, pz + sz * a + uz * c))
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        fs.append(tuple(o + i for i in f))


def _pic_safe(name, rel, strength=1.0):
    if not os.path.exists(os.path.join(_ROOT, "assets", "textures", rel)):
        rel = "flow/23_sign_tea.jpg"
        if not os.path.exists(os.path.join(_ROOT, "assets", "textures", rel)):
            return mat(name + "_flat", "#e8b93a", 0.5)
    return pic_mat(name, rel, strength)


def _flag_cord(name, p0, p1, n, sag, flagm, wirem, seed=0):
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    yaw = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2)
    B = Batch(name)
    pts = []
    for i in range(n + 1):
        u = i / n
        lz = (p0[2] + (p1[2] - p0[2]) * u) - mid[2] - sag * (1 - (2 * u - 1) ** 2)
        pts.append((-L / 2 + L * u, 0.0, lz))
    for a, b in zip(pts, pts[1:]):
        _rod(B, wirem, a, b, 0.03, 0.03)
    for i in range(n):
        u = (i + 0.5) / n
        lx = -L / 2 + L * u
        lz = (p0[2] + (p1[2] - p0[2]) * u) - mid[2] - sag * (1 - (2 * u - 1) ** 2)
        B.box((lx, 0.0, lz - 0.17), (0.34, 0.05, 0.30), flagm[i % 5])
    for ob in B.build():
        ob.location = mid
        ob.rotation_euler = (0, 0, yaw)
        lifelib.register(ob, "sway", amp=2.3, freq=0.38, axis="z", seed=seed, gust=0.6)


# ------------------------------------------------------------------ shared all-3D backdrop helpers
# Used by the four Pokhara Track-G sets (city/stall/village/rooftop): real 3D Himalaya + skyline +
# layered foothills from the shared modules, with a per-look procedural world sky gradient.

_SKY_PALETTES = {
    # horizon, lower-mid, mid, upper, zenith, cloud tint, cloud hi, strength
    "dusk": ("#e6aa90", "#dfa092", "#a68598", "#636283", "#2f3557", "#f0b8a2", 1.15, 1.15),
    "morning": ("#ffd6b0", "#ffc0a4", "#e2a8b2", "#a99ac9", "#6279ae", "#ffe0cc", 1.05, 1.05),
    "day": ("#d6ecfa", "#b6dcf6", "#83baec", "#4a8edc", "#255fae", "#ffffff", 0.95, 1.00),
    "night": ("#1a2c4c", "#12223e", "#0b1830", "#081324", "#040b18", "#2b3f61", 0.55, 0.70),
}


def _sky_world(lk, strength=None):
    """360-degree per-look procedural sky on camera rays only (lighting background untouched)."""
    name = str(lk.get("name", "day")) if isinstance(lk, dict) else "day"
    pal = _SKY_PALETTES.get(name, _SKY_PALETTES["day"])
    c0, c1, c2, c3, c4, cloud_col, cl_hi, st = pal
    strength = st if strength is None else strength
    w = bpy.context.scene.world
    if w is None:
        w = bpy.data.worlds.new("pkp_sky")
        bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    L = nt.links.new
    bg = None
    for n in nt.nodes:
        if n.type != "MIX_SHADER" or not n.inputs[2].links:
            continue
        lk_ = n.inputs[2].links[0]
        if lk_.from_node.type == "BACKGROUND":
            bg = lk_.from_node
            break
    if bg is None:
        bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
        if bg is None:
            nt.nodes.clear()
            outw = nt.nodes.new("ShaderNodeOutputWorld")
            bg = nt.nodes.new("ShaderNodeBackground")
            L(bg.outputs[0], outw.inputs["Surface"])
    for ln in list(bg.inputs["Color"].links):
        nt.links.remove(ln)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.00, hexcol(c0)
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
    cm.inputs["To Max"].default_value = cl_hi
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
    mx.inputs[7].default_value = hexcol(cloud_col)
    col_out = mx.outputs[2]
    if name == "night":
        # moon glow baked into the sky shader (no photo card): tight disc + soft halo
        nrm = nt.nodes.new("ShaderNodeVectorMath")
        nrm.operation = "NORMALIZE"
        L(tc.outputs["Generated"], nrm.inputs[0])
        mdir = nt.nodes.new("ShaderNodeCombineXYZ")
        vx, vy, vz = -0.38, -0.80, 0.46
        ln = (vx * vx + vy * vy + vz * vz) ** 0.5
        mdir.inputs["X"].default_value = vx / ln
        mdir.inputs["Y"].default_value = vy / ln
        mdir.inputs["Z"].default_value = vz / ln
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        L(nrm.outputs[0], dot.inputs[0])
        L(mdir.outputs[0], dot.inputs[1])
        halo = nt.nodes.new("ShaderNodeMapRange")
        halo.interpolation_type = "SMOOTHSTEP"
        halo.clamp = True
        halo.inputs["From Min"].default_value = 0.985
        halo.inputs["From Max"].default_value = 1.0
        halo.inputs["To Min"].default_value = 0.0
        halo.inputs["To Max"].default_value = 1.0
        L(dot.outputs["Value"], halo.inputs["Value"])
        mm = nt.nodes.new("ShaderNodeMix")
        mm.data_type, mm.blend_type = "RGBA", "MIX"
        L(halo.outputs["Result"], mm.inputs[0])
        L(col_out, mm.inputs[6])
        mm.inputs[7].default_value = hexcol("#dfe9ff")
        col_out = mm.outputs[2]
    L(col_out, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength


def _all3d_backdrop(lk, loc=(0.0, -280.0, -15.0), scale=0.80, yaw=0.0, strength=None):
    """Build the shared 3D Himalaya + foothills (parented under a framing Empty) + per-look sky."""
    import himalaya
    import himalaya_hills
    objs = list(himalaya.build() or []) + list(himalaya_hills.build() or [])
    root = bpy.data.objects.new("pkp_mtn_root", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = loc
    root.rotation_euler = (0.0, 0.0, math.radians(yaw))
    root.scale = (scale, scale, scale)
    for ob in objs:
        if ob is not None and ob.parent is None:
            ob.parent = root
    _sky_world(lk, strength)
    return root


def build(rng, lk):
    lifelib.clear()
    lit = lk.get("name") in ("dusk", "night")
    NM = nep_mats("pst", real=True, detail=True)
    PM = pokhara_props.props_materials("pst_pkp")
    grass = grass_mat("pst_grass")
    dirt = box_tex_mat("pst_dirt", "dirt", tile=4.0, tint="#8a6844", tint_mix=0.35, rough=0.95, normal=0.5)
    floor = concrete_mat("pst_floor", tint="#b8ac9c")
    wood = tex_mat("pst_wood_tex", "wood", tile=5.0, tint="#a97e56", tint_mix=0.25, rough=0.85, normal=0.6)
    darkwood = mat("pst_darkwood", "#3a2415", 0.7)
    stone = mat("pst_stone", "#8c867f", 0.85)
    white = box_tex_mat("pst_white", "plaster", tile=3.0, tint="#e8e2d4", tint_mix=0.4, rough=0.86, normal=0.25)
    slate = tex_mat("pst_slate_tex", "slate", tile=5.0, tint="#93a5bb", tint_mix=0.3, rough=0.8, normal=0.7)
    tin = box_tex_mat("pst_tin", "tin", tile=2.2, tint="#8d97a4", tint_mix=0.35, rough=0.55, normal=0.5, spec=0.5)
    gold = mat("pst_gold", "#dfb040", 0.28, spec=0.8)
    red = mat("pst_red", "#b03a30", 0.6)
    terra = box_tex_mat("pst_terra", "dirt", tile=5.0, tint="#6e7d48", tint_mix=0.55, rough=0.95, normal=0.5)
    terra2 = box_tex_mat("pst_terra2", "grass", tile=6.0, tint="#4f7a3a", tint_mix=0.45, rough=0.95, normal=0.4)
    lampglow = emit_mat("pst_lamp", "#ffc27a", 3.0)
    wirem = mat("pst_wire", "#1c1c22", 0.7)
    flagmats = [mat("pst_flag%d" % i, c, 0.9) for i, c in enumerate(FLAG)]

    plane("pst_ground", -60, -45, 60, 30, 0.0, grass)
    plane("pst_ground_far", -500, -1200, 500, -40, -0.06,
          tex_mat("pst_far_grass", "grass", tile=16.0, tint="#5f7d4f", tint_mix=0.5, rough=0.95, normal=0.3))
    plane("pst_floor", -9, -11, 9, -2, 0.03, floor)
    plane("pst_path", -1.4, -2, 1.4, 24, 0.04, dirt)
    _all3d_backdrop(lk, loc=(40.0, -680.0, -15.0), scale=0.80)

    B = Batch("pst_stall_set")
    # stall: counter, plaster back wall, corner posts, corrugated roof, sign beam
    B.box((2.5, -5.4, 0.55), (6.4, 1.2, 1.1), wood)
    B.box((2.5, -5.4, 1.13), (6.6, 1.35, 0.08), darkwood)
    B.box((2.5, -8.8, 2.9), (7.0, 0.4, 5.8), white)
    for px, py in [(-0.6, -4.4), (5.6, -4.4)]:
        B.box((px, py, 2.6), (0.18, 0.18, 5.2), darkwood)
    B.box((2.5, -6.7, 5.22), (7.8, 3.8, 0.16), tin)
    B.box((2.5, -8.75, 5.0), (7.9, 0.10, 0.34), darkwood)
    B.box((2.5, -4.75, 5.10), (7.9, 0.10, 0.30), darkwood)
    # back-wall shelf with thermos + steel glasses
    B.box((2.5, -8.45, 2.35), (4.6, 0.34, 0.08), darkwood)
    for i, tm in enumerate((red, gold, white, darkwood)):
        B.box((0.9 + i * 0.55, -8.42, 2.62), (0.18, 0.18, 0.46), tm)
    # jars + kettle on the counter
    for i, jm in enumerate((gold, stone, white, red)):
        B.box((0.4 + i * 1.35, -5.4, 1.36), (0.38, 0.38, 0.36), jm)
    B.box((5.1, -5.6, 1.38), (0.55, 0.5, 0.4), darkwood)
    # stools + side tables in front of the counter
    for sx in (0.2, 2.0, 3.8):
        B.box((sx, -3.4, 0.25), (0.55, 0.55, 0.5), darkwood)
    B.box((6.4, -3.8, 0.4), (1.4, 1.0, 0.8), wood)
    B.box((-1.6, -4.2, 0.4), (1.4, 1.0, 0.8), wood)
    # hay stack + crates east dressing (textured straw via weathered wood/canvas)
    B.box((8.5, -6, 1.0), (2.2, 1.6, 2.0), PM["sign_cream"])
    B.box((8.2, -3.2, 0.45), (1.1, 1.1, 0.9), wood)
    B.box((8.2, -3.2, 1.35), (0.9, 0.9, 0.8), darkwood)
    B.build()

    # real chautari platform + broadleaf pipal tree west (-8.5, -4.2), clear of the (-8.5,-0.5) spot
    pokhara_props.chautari_platform(B, PM, -8.5, -4.2, z=0.0, size=4.2, seed=11)

    # swaying striped cloth awning over the stall front (pivot at the roof front line)
    BAw = Batch("pst_awning")
    for pi in range(7):
        cx = -3.3 + pi * 1.1 + 0.55
        BAw.box((cx, 0.85, -0.14), (1.06, 1.7, 0.07),
                PM["canvas_red"] if pi % 2 == 0 else PM["canvas_cream"])
    BAw.box((0.0, 1.68, -0.27), (7.7, 0.05, 0.24), PM["canvas_red"])
    for ob in BAw.build():
        ob.location = (2.5, -4.35, 3.62)
        lifelib.register(ob, "sway", amp=2.0, freq=0.42, axis="x", seed=41, gust=0.5)

    # village houses around the tea stall (nepalikit v2, fronts face +y camera)
    ghar(B, NM, 12.0, -11.5, w=4.8, d=3.6, floors=2, kind="shop", wall=NM["ochre"], sign=NM["red"],
         face=1, lit=lit, seed=1, chimney=True, detail=True, side_windows=True)
    ghar(B, NM, -15.5, -10.5, w=5.2, d=3.8, floors=2, kind="newari", face=1, lit=lit, seed=2,
         detail=True, side_windows=True)
    ghar(B, NM, -5.5, -17.0, w=5.0, d=3.8, floors=3, fh=2.15, kind="newari", face=1, lit=lit, seed=3,
         detail=True, side_windows=True)
    ghar(B, NM, 7.5, -17.0, w=4.8, d=3.6, floors=2, fh=2.45, kind="shop", wall=NM["teal"], sign=NM["gold"],
         face=1, lit=lit, seed=4, detail=True, side_windows=True)
    ghar(B, NM, -9.5, 12.5, w=5.2, d=3.8, floors=2, kind="ghar", wall=NM["white"], face=-1, lit=lit,
         seed=5, chimney=True, detail=True, side_windows=True)
    ghar(B, NM, 8.5, 13.5, w=5.4, d=4.0, floors=2, kind="newari", face=-1, lit=lit, seed=6,
         detail=True, side_windows=True)

    # Flow Devanagari sign cards over the stall front and shop houses
    pic_plane("pst_board", (2.5, -8.55, 3.75), 2.6, 1.9,
              _pic_safe("pst_boardm", "flow/28_stall_board.jpg", 1.0), flip=True)
    pic_plane("pst_menu", (1.2, -4.79, 1.05), 0.85, 0.85,
              _pic_safe("pst_menum", "flow/29_stall_menu.jpg", 1.0), flip=True)
    pic_plane("pst_sign_tea", (2.5, -4.26, 4.62), 3.4, 0.82,
              _pic_safe("pst_sign_team", "flow/23_sign_tea.jpg", 1.1), flip=True)
    pic_plane("pst_sign_shop", (12.0 - 4.8 * 0.08, -11.5 + 1.8 + 0.24, 0.32 + 2.2 - 0.28 + 0.02), 1.65, 0.42,
              _pic_safe("pst_sign_foodm", "flow/24_sign_food.jpg", 1.1), flip=True)
    pic_plane("pst_sign_momo", (7.5 - 4.8 * 0.08, -17.0 + 1.8 + 0.24, 0.32 + 2.45 - 0.28 + 0.02), 1.6, 0.42,
              _pic_safe("pst_sign_momom", "flow/25_sign_momo.jpg", 1.1), flip=True)

    # festoon bulbs under the awning front (emissive spheres, dusk/night glow)
    festmat = emit_mat("pst_festoonm", "#ffd9a0", 2.5)
    for i in range(9):
        t = i / 8.0
        fx = -0.2 + 5.4 * t
        fz = 4.35 - 0.5 * (1 - (2 * t - 1) ** 2)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.1, location=(fx, -4.05, fz))
        ob = bpy.context.object
        ob.name = "pst_festoonbulb"
        ob.data.materials.append(festmat)

    # prayer flags: stall roof corner -> chautari pipal (sway via lifelib)
    _flag_cord("pst_flags", (5.4, -4.6, 5.05), (-8.5, -4.2, 5.7), 16, 0.9, flagmats, wirem, seed=71)
    # marigold garland (sayapatri) across the awning front
    mari1 = mat("pst_mari1", "#f28c1e", 0.7)
    mari2 = mat("pst_mari2", "#f7c948", 0.7)
    Bm = Batch("pst_garland")
    for i in range(15):
        t = i / 14.0
        gx = -0.4 + 5.8 * t
        gz = 4.55 - 0.5 * (1 - (2 * t - 1) ** 2)
        Bm.box((gx, -4.28, gz), (0.30, 0.30, 0.30), mari1 if i % 2 else mari2)
    Bm.build()

    # stepped terrace hills backdrop + framing trees (textured terraces, detailed hamlets)
    Bh = Batch("pst_hills")
    stepped_wall(Bh, -55, -34, 110, 7.0, terra, depth=5.0, rng=rng)
    stepped_wall(Bh, -60, -46, 120, 12.0, terra2, depth=6.0, rng=rng)
    Bh.box((0, -38.5, 4.5), (104, 3.0, 9.0), terra)
    Bh.box((0, -51.5, 7.9), (124, 1.8, 15.8), terra2)
    hwalls = [NM["white"], NM["ochre"], NM["rose"]]
    hroofs = [NM["slate"], NM["tile"]]
    hlit = NM["winlit"] if lit else None
    hamlet(Bh, hwalls, hroofs, hlit, rng, -46, 46, -38.5, 9.0, 26, w=(1.9, 3.1), gap=1.2,
           lit_prob=0.4, face=1, detail=True)
    hamlet(Bh, hwalls, hroofs, hlit, rng, -56, 56, -51.5, 15.8, 30, w=(2.0, 3.4), gap=1.2,
           lit_prob=0.4, face=1, detail=True)
    Bh.build()

    # prop kit: trees, props, cart, utility poles/wires
    Bt = Batch("pst_trees")
    for k, (tx, ty, sc, br) in enumerate([(-16.0, 4.0, 0.95, False), (16.0, 3.0, 0.85, False),
                                          (-21.5, -6.5, 1.1, True), (17.5, -8.0, 1.0, False),
                                          (-14.0, 14.5, 0.9, True)]):
        if br:
            pokhara_props.broadleaf_tree(Bt, PM, tx, ty, 0.0, scale=sc, seed=800 + k)
        else:
            pokhara_props.pine_tree(Bt, PM, tx, ty, 0.0, scale=sc, seed=820 + k)
    pokhara_props.trash_bin(Bt, PM, 6.6, -3.0, 0.03, yaw=15, seed=3)
    pokhara_props.signpost(Bt, PM, 2.7, 5.4, 0.03, yaw=180, seed=4)
    pokhara_props.lantern_bollard(Bt, PM, -2.3, 4.2, 0.03, yaw=0, seed=5)
    pokhara_props.lantern_bollard(Bt, PM, 2.3, 4.2, 0.03, yaw=0, seed=6)
    pokhara_props.cafe_umbrella(Bt, PM, -5.4, 3.0, 0.03, yaw=20, color="red", table=True, chairs=2, seed=7)
    pokhara_props.rooftop_kit(Bt, PM, 13.4, -5.2, 0.0, yaw=180, seed=9)
    Bt.build()

    # continuous sagging utility wires between two kerbside poles + service drop
    Bw = Batch("pst_wires")
    for px, py, hh in ((-13.6, 8.8, 6.6), (12.8, 8.4, 6.5)):
        Bw.box((px, py, hh / 2), (0.18, 0.18, hh), darkwood)
        Bw.box((px, py, hh - 0.38), (0.12, 1.3, 0.10), darkwood)
        Bw.box((px, py, hh - 0.85), (0.10, 0.9, 0.09), darkwood)
    for wy, wz in ((8.8 - 0.55, 6.2), (8.8 + 0.55, 6.2), (8.8 - 0.35, 5.72), (8.8 + 0.35, 5.72)):
        wpts = [(-13.6 + (12.8 + 13.6) * (s / 14.0), wy + (8.4 - 8.8) * (s / 14.0),
                 wz - 0.95 * math.sin(math.pi * (s / 14.0))) for s in range(15)]
        for a, b in zip(wpts, wpts[1:]):
            _rod(Bw, wirem, a, b, 0.04, 0.04)
    _rod(Bw, wirem, (12.8, 8.4, 6.1), (12.0, -8.7, 5.3), 0.03, 0.03)
    _rod(Bw, wirem, (-13.6, 8.8, 6.1), (-9.5, 10.6, 4.6), 0.03, 0.03)
    Bw.build()

    # grass field (pokhara_props) around the yard, avoiding floor/path/platform/houses
    Bv = Batch("pst_veg")
    def _clear(x, y):
        if y < -1.8 and abs(x - 2.5) < 7.2:
            return True
        if abs(x) < 1.75:
            return True
        if (x + 8.5) ** 2 + (y + 4.2) ** 2 < 4.1 ** 2:
            return True
        if y > 9.6 and (abs(x + 9.5) < 3.4 or abs(x - 8.5) < 3.5):
            return True
        if abs(x - 12.0) < 3.1 and abs(y + 11.5) < 2.5:
            return True
        if abs(x - 13.4) < 2.3 and abs(y + 5.2) < 1.4:
            return True
        return False
    pokhara_props.grass_field(Bv, PM, (-15.0, -9.5, 15.0, 16.0), density=0.20, min_dist=0.65,
                              keep_clear_fn=_clear, seed=33)
    for k, (sx_, sy_, sc) in enumerate([(-12.8, -1.8, 0.9), (-11.5, 1.2, 0.75), (9.0, 9.0, 0.8),
                                        (-4.0, 8.0, 0.85), (14.2, 0.5, 0.8), (-14.0, -4.0, 0.85)]):
        pokhara_props.shrub(Bv, PM, sx_, sy_, 0.0, scale=sc, seed=860 + k)
    for k, (wx_, wy_) in enumerate([(-4.5, 7.2), (3.8, 8.6), (9.6, 2.2), (-11.0, 5.5),
                                    (5.0, 10.8), (-14.4, 1.2)]):
        pokhara_props.wildflower_patch(Bv, PM, wx_, wy_, 0.0, radius=1.0, count=8, seed=880 + k)
    Bv.build()

    # stall lamp bulbs + warm points (motivated sources only)
    for lx, ly in [(2.5, -4.6), (-8.5, -1.2)]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=(lx, ly, 4.2))
        bulb = bpy.context.object
        bulb.name = "pst_lampbulb"
        bulb.data.materials.append(lampglow)
        point((lx, ly, 4.2), "#ffc27a", 35, 0.4)

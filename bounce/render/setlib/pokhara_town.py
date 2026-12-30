"""pokhara_town: full Phewa lakeside town (opt-in saved set, dusk look).

Instanced Newari/ghar/shop houses along the street rows, 220 instanced hill
houses on terraced slabs, lake + promenade + road + lanes + bazaar, ghat,
jetty, Tal Barahi pagoda island, grassy headlands, and the Machhapuchhre
photo plate as the far Himalaya layer. Set POKHARA_HIMALAYA=1 to swap the
photo plate for the procedural 3D Himalaya + dusk sky (himalaya.py).

Coords: x east, y north, z up; the lake is on the -y side.
"""
import math
import os
import random
import sys

import bpy

_HERE = os.path.dirname(os.path.abspath(__file__))
_RENDER = os.path.abspath(os.path.join(_HERE, ".."))
if _RENDER not in sys.path:
    sys.path.insert(0, _RENDER)

from sets import (Batch, mat, emit_mat, plane, point, concrete_mat, asphalt_mat,
                  lowpoly_pine, tex_mat, backdrop_mat, box_tex_mat, lake_mat, tex_pick, hexcol)
from nepalikit import materials as nep_mats, ghar, far_house
from townkit import Template
import townplan
import proplib
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import tal_barahi
import himalaya
import himalaya_hills

SHORE_Y = townplan.SHORE_Y
BACKDROP_Y = -860.0
TEMPLE = (-40.0, -95.0)
JETTY_X = -75.0


def _boat(name, x, y, yaw, z=-0.02):
    r = proplib.build(name)
    r.location = (x, y, z)
    r.rotation_euler = (0, 0, math.radians(yaw))
    return r


def _pine_at(B, x, y, z, s, leaf, trunk, rot=0.0):
    """lowpoly_pine shape at a z height (sets.lowpoly_pine only builds on z=0)."""
    B.cone((x, y, z), 0.45 * s, 0.38 * s, 2.0 * s, trunk, 6, rot)
    for i, (r, z0, h) in enumerate(((2.9, 1.6, 4.2), (2.3, 3.8, 3.8), (1.6, 5.9, 3.6))):
        B.cone((x, y, z + z0 * s), r * s, 0.0, h * s, leaf, 7, rot + i * 0.4)


def _ridge_mat(name, low, high, mottle, mottle_mix=0.45):
    """Smooth forested-hill shader: dark at the waterline, lighter/bluer at the crest, soft mottling."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links.new
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 1.0
    try:
        b.inputs["Specular IOR Level"].default_value = 0.0
    except KeyError:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, hexcol(low)
    els[1].position, els[1].color = 1.0, hexcol(high)
    L(sep.outputs["Z"], ramp.inputs[0])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.045
    noise.inputs["Detail"].default_value = 3.0
    L(tc.outputs["Object"], noise.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.36
    mr.inputs["From Max"].default_value = 0.68
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = mottle_mix
    L(noise.outputs["Fac"], mr.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MIX"
    L(mr.outputs["Result"], mx.inputs[0])
    L(ramp.outputs["Color"], mx.inputs[6])
    mx.inputs[7].default_value = hexcol(mottle)
    L(mx.outputs[2], b.inputs["Base Color"])
    m["no_haze"] = True
    return m


def _slope_mat(name):
    """Meadow/scrub hillside shader (3D path): grass + forest patches, contour terrace bands, mottle."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links.new
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 0.96
    try:
        b.inputs["Specular IOR Level"].default_value = 0.15
    except KeyError:
        pass
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    sy = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(pos, sy.inputs[0])

    def noise(scale, detail=3.0):
        n = nt.nodes.new("ShaderNodeTexNoise")
        L(pos, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        return n.outputs["Fac"]

    def ramp(fac, stops):
        r = nt.nodes.new("ShaderNodeValToRGB")
        els = r.color_ramp.elements
        els[0].position, els[0].color = stops[0][0], hexcol(stops[0][1])
        els[1].position, els[1].color = stops[-1][0], hexcol(stops[-1][1])
        for p, c in stops[1:-1]:
            e = els.new(p)
            e.color = hexcol(c)
        L(fac, r.inputs[0])
        return r.outputs["Color"]

    def mix(fac, a, c):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        if isinstance(fac, float):
            n.inputs[0].default_value = fac
        else:
            L(fac, n.inputs[0])
        n.inputs[6].default_value = hexcol(a) if isinstance(a, str) else (0, 0, 0, 1)
        n.inputs[7].default_value = hexcol(c) if isinstance(c, str) else (0, 0, 0, 1)
        if not isinstance(a, str):
            L(a, n.inputs[6])
        if not isinstance(c, str):
            L(c, n.inputs[7])
        return n.outputs[2]

    big = noise(0.0105, 4.0)
    col = ramp(big, [(0.36, "#465c38"), (0.50, "#6a7f4e"), (0.64, "#8a8c5a")])
    scrub = nt.nodes.new("ShaderNodeMapRange")
    L(noise(0.028, 3.0), scrub.inputs["Value"])
    scrub.inputs["From Min"].default_value = 0.42
    scrub.inputs["From Max"].default_value = 0.64
    scrub.inputs["To Min"].default_value = 0.0
    scrub.inputs["To Max"].default_value = 0.55
    col = mix(scrub.outputs["Result"], col, "#2f4630")
    # contour terrace bands every ~11 m in y
    terr = nt.nodes.new("ShaderNodeMath")
    terr.operation = "MULTIPLY"
    L(sy.outputs["Y"], terr.inputs[0])
    terr.inputs[1].default_value = 0.55
    sn = nt.nodes.new("ShaderNodeMath")
    sn.operation = "SINE"
    L(terr.outputs[0], sn.inputs[0])
    tr = nt.nodes.new("ShaderNodeMapRange")
    L(sn.outputs[0], tr.inputs["Value"])
    tr.inputs["From Min"].default_value = -0.6
    tr.inputs["From Max"].default_value = 1.0
    tr.inputs["To Min"].default_value = 0.0
    tr.inputs["To Max"].default_value = 0.22
    col = mix(tr.outputs["Result"], col, "#3d5236")
    fine = nt.nodes.new("ShaderNodeMapRange")
    L(noise(0.16, 3.0), fine.inputs["Value"])
    fine.inputs["From Min"].default_value = 0.35
    fine.inputs["From Max"].default_value = 0.65
    fine.inputs["To Min"].default_value = 0.0
    fine.inputs["To Max"].default_value = 0.40
    col = mix(fine.outputs["Result"], col, "#a3a26a")
    L(col, b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 1.2
    L(noise(0.55, 3.0), bump.inputs["Height"])
    L(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def _hill_pt(cx, cy, rx, ry, h, seed, t, a):
    wob = 1.0 + (0.10 * math.sin(3 * a + seed) + 0.06 * math.sin(5 * a + 2 * seed)) * t
    return (cx + math.cos(a) * rx * t * wob, cy + math.sin(a) * ry * t * wob,
            h * (1.0 - t ** 1.6) - (2.0 if t >= 0.999 else 0.0))


def _hill(name, cx, cy, rx, ry, h, seed, matl, rings=5, seg=20):
    """Low-poly dome headland (base at z=-2 sits in the lake)."""
    verts = [(cx, cy, h)]
    for ring in range(1, rings + 1):
        for s in range(seg):
            verts.append(_hill_pt(cx, cy, rx, ry, h, seed, ring / rings, 2 * math.pi * s / seg))
    faces = [(0, 1 + s, 1 + (s + 1) % seg) for s in range(seg)]
    for ring in range(rings - 1):
        a0, b0 = 1 + ring * seg, 1 + (ring + 1) * seg
        for s in range(seg):
            s2 = (s + 1) % seg
            faces.append((a0 + s, b0 + s, b0 + s2, a0 + s2))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    me.update()
    me.materials.append(matl)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me))


def _flat_cam_world(color, strength=1.0):
    """Flat camera-ray world colour matching the photo top sky (lighting background stays untouched)."""
    w = bpy.context.scene.world
    if not w or not w.use_nodes:
        return
    nt = w.node_tree
    for n in nt.nodes:
        if n.type != "MIX_SHADER" or not n.inputs[2].links:
            continue
        lk = n.inputs[2].links[0]
        if lk.from_node.type == "BACKGROUND":
            bg = lk.from_node
            for l in list(bg.inputs["Color"].links):
                nt.links.remove(l)
            bg.inputs["Color"].default_value = hexcol(color)
            bg.inputs["Strength"].default_value = strength


def build(rng, lk):
    lit = lk.get("name") in ("dusk", "night")
    NM = nep_mats("town", real=True)

    # ---- materials
    w = lk.get("water", {})
    water = lake_mat("town_lake", deep=w.get("deep", "#07161f"), shallow=w.get("shallow", "#0f2c36"),
                     rough_far=w.get("rough_far", 0.04), rough_near=w.get("rough_near", 0.22),
                     shore_y=SHORE_Y, bump=w.get("bump", 0.11), wind=w.get("wind", 1.0),
                     breeze=w.get("breeze", "#1d3d47"), breeze_rough=w.get("breeze_rough", (0.18, 0.32)),
                     fine=w.get("fine", 0.30), animate=w.get("animate", True))
    grass = tex_mat("town_grass", "grass", tile=8.0, tint="#7c8f5e", tint_mix=0.38, bright=1.0, rough=0.95,
                    normal=0.5)
    sand = box_tex_mat("town_sand", "pebbles", tile=4.5, tint="#d6bf96", tint_mix=0.38, bright=1.08, rough=0.9,
                       normal=0.35, rough_tex=True)
    wetsand = box_tex_mat("town_wetsand", "pebbles", tile=4.5, tint="#7b6a55", tint_mix=0.50, bright=0.82,
                          rough=0.32, normal=0.22, rough_tex=True)
    st_k, st_m = tex_pick("flow/65_stonepave", "stone", 0.12, 0.22)
    stone = box_tex_mat("town_stone", st_k, tile=3.6, tint="#a39c90", tint_mix=st_m, rough=0.88, normal=0.6,
                        grime=0.35, grime_height=1.2, rough_tex=True)
    ls_k, ls_m = tex_pick("flow/65_stonepave", "stone", 0.42, 0.42)
    lightstone = box_tex_mat("town_lightstone", ls_k, tile=2.8, tint="#c7bda9", tint_mix=ls_m, bright=1.08,
                             rough=0.86, normal=0.5, rough_tex=True)
    wood = box_tex_mat("town_wood", "wood", tile=2.4, tint="#77502e", tint_mix=0.45, rough=0.72, normal=0.45,
                       grime=0.18, grime_height=0.8)
    darkwood = box_tex_mat("town_darkwood", "wood", tile=2.2, tint="#3c2716", tint_mix=0.68, rough=0.68,
                           normal=0.45)
    tn_k, tn_m = tex_pick("flow/62_tin_rust", "tin", 0.08, 0.50)
    tin = box_tex_mat("town_tin", tn_k, tile=2.0, tint="#7c8896", tint_mix=tn_m, bright=0.82, rough=0.5,
                      normal=0.5, metal=0.3, spec=0.55, rough_tex=True)
    gold = mat("town_gold", "#dfb040", 0.24, spec=0.85)
    leaf = mat("town_leaf", "#16301f", 0.92, spec=0.2)
    leaf2 = mat("town_leaf2", "#23402a", 0.92, spec=0.2)
    hillm = _ridge_mat("town_hill", "#1a2328", "#2c3a3a", "#223033", 0.55)
    trunkm = box_tex_mat("town_trunk", "wood", tile=1.2, tint="#3c2a1c", tint_mix=0.75, rough=0.9, normal=0.45)
    road = asphalt_mat("town_road")
    pave = concrete_mat("town_pave", tint="#cfc6b4")
    kerb = concrete_mat("town_kerb", tint="#d8d2c6")
    tactile = mat("town_tactile", "#d8b24a", 0.75)
    lampglow = emit_mat("town_lamp", "#ffc27a", 3.0)
    wallmap = {"brick": NM["brick"], "slate": NM["slate"], "ochre": NM["ochre"],
               "tile": NM["tile"], "white": NM["white"], "tin": tin}

    # ---- ground + water
    plane("town_lake", *townplan.LAKE, 0.02, water)
    plane("town_ground", -240, SHORE_Y, 240, 260, 0.0, grass)
    plane("town_sand", -240, SHORE_Y - 0.2, 240, SHORE_Y + 1.8, 0.024, sand)
    plane("town_wetsand", -240, SHORE_Y - 0.6, 240, SHORE_Y + 0.5, 0.028, wetsand)
    plane("town_prom", *townplan.PROMENADE, 0.040, pave)
    plane("town_road", *townplan.ROAD, 0.045, road)
    plane("town_foot", *townplan.FOOTPATH, 0.042, pave)
    plane("town_bazaar", *townplan.BAZAAR, 0.043, stone)
    plane("town_ghat_apron", -22.0, -7.0, 22.0, -5.5, 0.055, lightstone)
    for cx in townplan.LANES:
        h = townplan.LANE_WIDTH / 2.0
        plane("town_lane", cx - h, townplan.LANE_Y0, cx + h, townplan.LANE_Y1, 0.038, pave)

    # ---- far Himalaya: full-height 16:9 panels of the dusk photo (sky + peak + foothills + waterline).
    # The photo IS the sky; world background is only a purple-grey fallback for edges.
    # POKHARA_HIMALAYA=1 swaps this block for the procedural 3D Himalaya + dusk sky (experiment).
    root = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))
    img_path = os.path.join(root, "assets", "textures", "flow", "01_peak_dusk.jpg")
    if not os.path.exists(img_path):
        img_path = os.path.join(root, "assets", "textures", "pokhara-backdrop.jpg")
    himalaya_on = os.environ.get("POKHARA_HIMALAYA", "").strip().lower() in ("1", "true", "yes", "on")
    if himalaya_on:
        himalaya.build()
        himalaya.build_sky()
        # the old flat procedural foothill/mid bands (if the peak module still emits them) are
        # superseded by the textured himalaya_hills bands below
        for _old in ("him_foothills", "him_mid"):
            _ob = bpy.data.objects.get(_old)
            if _ob is not None:
                bpy.data.objects.remove(_ob, do_unlink=True)
        himalaya_hills.build()
        _lake_reflection()
    elif os.path.exists(img_path):
        WL_V = 0.775                  # photo far-shore waterline (v from top)
        H = 1000.0
        Wp = H * 16.0 / 9.0           # one aspect-true full 16:9 photo; wider than every lake-view frame
        Z0 = 0.02 - (1.0 - WL_V) * H  # photo waterline lands on the 3D lake plane (z=0.02) at BACKDROP_Y
        Z1 = Z0 + H
        PEAK_U, PEAK_X = 0.652, -250.0  # photo peak centre anchored at hero's 24%-from-left spot
        CX = PEAK_X - (PEAK_U - 0.5) * Wp
        bm = backdrop_mat("town_backdrop", img_path, strength=1.15)
        _flat_cam_world("#6a6885", 1.15)
        sky_m = bpy.data.materials.new("town_backdrop_sky")   # strip above the photo = world fallback colour
        sky_m["no_haze"] = True                               # else baked haze turns it pink against the sky
        sky_m.use_nodes = True
        _snt = sky_m.node_tree
        _snt.nodes.clear()
        _so = _snt.nodes.new("ShaderNodeOutputMaterial")
        _se = _snt.nodes.new("ShaderNodeEmission")
        _se.inputs["Color"].default_value = hexcol("#6a6885")
        _se.inputs["Strength"].default_value = 1.15
        _snt.links.new(_se.outputs[0], _so.inputs["Surface"])

        def _panel(name, k, mirror):
            # Full 16:9 photo per panel; central panel k=0 has no seam inside any lake-view frame.
            # A 140 m photo-sky strip continues past the plate top (lake-view frames crop into it), then a
            # tall flat sky-colour strip above it matches the world fallback when grazing turns look up.
            hw = Wp / 2.0
            verts = [(-hw, Z0, 0.0), (hw, Z0, 0.0), (-hw, Z1, 0.0), (hw, Z1, 0.0),
                     (-hw, Z1 + 140.0, 0.0), (hw, Z1 + 140.0, 0.0),
                     (-hw, Z1 + 4000.0, 0.0), (hw, Z1 + 4000.0, 0.0)]
            vs = (0.0, 0.0, 0.9995, 0.9995, 0.995, 0.995, 0.995, 0.995)  # <1: never wraps
            me = bpy.data.meshes.new(name)
            me.from_pydata(verts, [], [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)])
            uvl = me.uv_layers.new(name="UVMap")
            for poly in me.polygons:
                for li in poly.loop_indices:
                    vi = me.loops[li].vertex_index
                    uvl.data[li].uv = (1.0 if ((vi & 1) ^ mirror) else 0.0, vs[vi])
            me.materials.append(bm)
            me.materials.append(sky_m)
            me.polygons[2].material_index = 1
            me.update()
            ob = bpy.data.objects.new(name, me)
            ob.location = (CX + k * Wp, BACKDROP_Y, 0.0)
            ob.rotation_euler = (math.radians(90), 0, 0)
            for a in ("visible_shadow", "visible_diffuse", "visible_glossy"):
                try:
                    setattr(ob, a, False)
                except Exception:
                    pass
            bpy.context.scene.collection.objects.link(ob)
            return ob

        # mirrored neighbours only for the side/grazing turns at the lakefront, outside lake-view frames;
        # the long chain keeps the wall's far end near the horizon when the promenade camera turns west
        for k in range(-12, 8):
            _panel("town_backdrop", k, k % 2 != 0)

    # ---- near layer: grassy headlands closing both ends of the lake, with dark pines
    # (the photo's own foothills replace the old 3D ridge strips; headlands only give side parallax)
    hills = [(-298.0, -72.0, 118.0, 96.0, 34.0, 5, 22), (-252.0, -188.0, 74.0, 66.0, 27.0, 9, 16),
             (-336.0, -222.0, 84.0, 74.0, 32.0, 4, 16), (304.0, -84.0, 104.0, 92.0, 30.0, 7, 16),
             (256.0, -194.0, 68.0, 62.0, 24.0, 3, 14)]
    if himalaya_on:   # 3D path: richer forest-green headland shader + denser pines, smoother dome
        hillm = _ridge_mat("town_hill_3d", "#0e181c", "#2b3c36", "#38452f", 0.50)
    for cx, cy, rx, ry, h, seed, _ in hills:
        _hill("town_hill", cx, cy, rx, ry, h, seed, hillm,
              rings=7 if himalaya_on else 5, seg=26 if himalaya_on else 20)
    Bhp = Batch("town_headland_pines")
    hr = random.Random(41)
    for cx, cy, rx, ry, h, seed, npines in hills:
        for k in range(npines * 2 if himalaya_on else npines):
            t, a = hr.uniform(0.22, 0.78 if himalaya_on else 0.72), hr.uniform(0.0, 2 * math.pi)
            x, y, z = _hill_pt(cx, cy, rx, ry, h, seed, t, a)
            sc = hr.uniform(1.3, 2.2)
            _pine_at(Bhp, x, y, z - 0.5, sc, leaf if k % 3 else leaf2, trunkm, hr.uniform(0, 3.0))
    Bhp.build()

    # ---- ghat steps (x -22..22, promenade down to the water) + jetty + temple island
    Bg = Batch("town_ghat")
    for i in range(8):
        top = 0.32 - i * 0.075
        Bg.box((0.0, -7.1 - (i + 0.5) * 0.68, (top - 0.6) / 2.0), (44.0, 0.68, top + 0.6),
               stone if i % 2 else lightstone)
    Bg.build()

    Bj = Batch("town_jetty")
    for i in range(19):
        Bj.box((JETTY_X, -12.9 - i * 1.7, 0.46), (2.6, 1.62, 0.18), wood)
    for py in (-13.0, -18.0, -23.0, -28.0, -33.0, -38.0, -43.0):
        for px in (JETTY_X - 1.15, JETTY_X + 1.15):
            Bj.box((px, py, 0.25), (0.28, 0.28, 1.4), darkwood)
    Bj.box((JETTY_X + 1.05, -43.4, 2.05), (0.14, 0.14, 4.1), darkwood)
    Bj.box((JETTY_X + 0.75, -43.4, 3.95), (0.7, 0.08, 0.08), darkwood)
    Bj.box((JETTY_X + 0.42, -43.4, 3.82), (0.3, 0.26, 0.22), lampglow)
    Bj.build()
    point((JETTY_X + 0.42, -43.4, 3.7), "#ffc27a", 40, 0.5)

    # ---- Tal Barahi temple island: hand-built three-tier pagoda, terrace, shrines, flags, boats
    IX, IY = TEMPLE
    tal_pal = {
        "stone": stone, "lightstone": lightstone, "darkstone": mat("town_darkstone", "#4a463f", 0.92, spec=0.2),
        "gold": gold, "timber": NM["timber"], "white": NM["white"], "red": NM["red"], "win": NM["win"],
        "winlit": NM["winlit"], "slate": NM["slate"], "leaf": leaf, "leaf2": leaf2, "trunk": trunkm,
        "moss": mat("town_moss", "#3d5228", 0.95, spec=0.15), "lampglow": lampglow,
        "flags": [NM["blue"], NM["white"], NM["red"], NM["green"], NM["mari1"], NM["mari2"]],
    }
    tal_barahi.build(IX, IY, tal_pal, add_point=lambda x, y, z, c, e, r: point((x, y, z), c, e, r))

    # ---- boats: moored by jetty/ghat + a few out on the lake (foreground life)
    kinds = ("rowboat", "rowboat_red", "rowboat_yellow", "rowboat_blue")
    for k, (bx, by, yaw) in enumerate((
            (JETTY_X - 2.2, -17.5, 8), (JETTY_X + 2.3, -22.0, 188),
            (JETTY_X - 2.3, -27.0, 174), (JETTY_X + 2.2, -32.5, 8),
            (25.5, -13.8, 82), (-27.0, -13.6, 96))):
        _boat(kinds[k % 4], bx, by, yaw)
    _boat("rowboat_red", -16.5, -62.0, 38)
    _boat("rowboat_man", -49.0, -76.0, -24)
    _boat("rowboat_blue", -15.0, -86.0, 62)

    # ---- town house templates + instances
    plots = townplan.house_plots()
    for index, (name, spec) in enumerate(townplan.TEMPLATES.items()):
        tpl = Template("town_" + name)
        ghar(tpl, NM, 0, 0, w=spec["w"], d=spec["d"], floors=spec["floors"], kind=spec["kind"],
             face=-1, lit=lit, wall=wallmap[spec["wall"]], roof=wallmap[spec["roof"]], seed=index)
        for p in plots:
            if p["template"] == name:
                tpl.place(p["x"], p["y"], p["yaw"], z=0.03, name=p["id"])

    # ---- hill houses on a grassy slope that rises north behind the town rows
    # (was 26 m grass pedestals per house: from the lanes they read as brown plank walls, looked wrong)
    HY0, HY1, RISE = 128.0, 256.0, 0.22

    def hill_z(y):
        return max(0.0, (y - HY0) * RISE)

    hxs = [-245.0 + i * 35.0 for i in range(15)]
    hys = [HY0 + i * 12.8 for i in range(11)]
    hverts = [(x, y, hill_z(y)) for y in hys for x in hxs]
    hfaces = [(j * len(hxs) + i, j * len(hxs) + i + 1, (j + 1) * len(hxs) + i + 1, (j + 1) * len(hxs) + i)
              for j in range(len(hys) - 1) for i in range(len(hxs) - 1)]
    hme = bpy.data.meshes.new("town_hill_terrain")
    hme.from_pydata(hverts, [], hfaces)
    for hp in hme.polygons:
        hp.use_smooth = True
    if himalaya_on:
        hme.materials.append(_slope_mat("town_hill_meadow"))
    else:
        hme.materials.append(grass)
    hme.update()
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("town_hill_terrain", hme))

    ha = Template("town_hill_a")
    far_house(ha, NM["white"], NM["slate"], 0, 0, lit=NM["winlit"] if lit else None)
    hb = Template("town_hill_b")
    far_house(hb, NM["ochre"], NM["tile"], 0, 0, lit=NM["winlit"] if lit else None)
    hill_plots = townplan.hill_plots()
    for p in hill_plots:
        z = hill_z(p["y"]) - 0.3   # sink the 2 m boxes slightly into the slope so no edge floats
        (ha if p["template"] == "hill_a" else hb).place(p["x"], p["y"], p["yaw"], z=z, scale=p["scale"], name=p["id"])

    if himalaya_on:   # 3D path: scatter low-poly pines over the hillside (kept clear of the hill houses)
        Bhi = Batch("town_hill_pines")
        hpr = random.Random(59)
        placed = 0
        for _ in range(900):
            if placed >= 130:
                break
            x, y = hpr.uniform(-236.0, 236.0), hpr.uniform(131.0, 254.0)
            if any(abs(x - p["x"]) < 5.5 and abs(y - p["y"]) < 5.0 for p in hill_plots):
                continue
            _pine_at(Bhi, x, y, hill_z(y) - 0.15, hpr.uniform(1.2, 2.3),
                     leaf if placed % 4 else leaf2, trunkm, hpr.uniform(0, 3.0))
            placed += 1
        Bhi.build()

    # ---- town dressing: kerbs, tactile strip, lamps, stalls, benches, pines, bikes
    B = Batch("town_dressing")
    for x0, x1 in ((-150.0, -23.0), (23.0, 150.0)):
        cx, ln = (x0 + x1) / 2.0, x1 - x0
        B.box((cx, -11.35, 0.10), (ln, 0.28, 0.14), kerb)
        B.box((cx, -6.1, 0.11), (ln, 0.3, 0.16), kerb)
        B.box((cx, -10.0, 0.052), (ln, 0.4, 0.024), tactile)
    B.box((0.0, 0.86, 0.11), (360.0, 0.3, 0.16), kerb)

    lamp_pos = [((x, -7.3), 1) for x in (-135, -100, -40, 40, 100, 135)]
    lamp_pos += [((x, 4.4), -1) for x in (-130, 30, 130)]
    lamp_pos += [((x, 69.6), -1) for x in (-140, -70, 0, 70, 140)]
    for (lx, ly), arm in lamp_pos:
        B.box((lx, ly, 1.95), (0.14, 0.14, 3.9), darkwood)
        B.box((lx + arm * 0.35, ly, 3.82), (0.7, 0.08, 0.08), darkwood)
        B.box((lx + arm * 0.62, ly, 3.70), (0.34, 0.24, 0.18), lampglow)
    point((0.0, -7.0, 3.3), "#ffc27a", 40, 0.55)
    point((0.0, 65.0, 3.4), "#ffc27a", 40, 0.55)

    for k, (sx, sy) in enumerate(((-150, 63.6), (-100, 66.4), (-70, 64.0), (95, 66.4), (145, 63.6))):
        B.box((sx, sy, 0.55), (3.2, 1.3, 1.1), wood)
        B.box((sx, sy, 1.14), (3.5, 1.55, 0.1), darkwood)
        for px in (-1.55, 1.55):
            for py in (-0.6, 0.6):
                B.box((sx + px, sy + py, 1.9), (0.1, 0.1, 3.8), darkwood)
        B.box((sx, sy, 3.75), (3.8, 2.0, 0.12), (tin, NM["red"], NM["blue"], NM["green"], tin)[k % 5])
        B.box((sx - 0.6, sy, 1.3), (0.55, 0.45, 0.22), leaf)
        B.box((sx + 0.5, sy, 1.3), (0.55, 0.45, 0.22), NM["mari1"])

    for bx in (-125.0, -60.0, 60.0, 125.0):
        B.box((bx, -6.9, 0.54), (3.8, 0.55, 0.16), wood)
        for zz in (0.96, 1.26):
            B.box((bx, -6.6, zz), (3.8, 0.11, 0.32), wood)
        for sx in (-1.55, 1.55):
            B.box((bx + sx, -6.9, 0.26), (0.18, 0.5, 0.56), darkwood)
    B.build()

    Bt = Batch("town_trees")
    for sx in (-1, 1):
        for k, py in enumerate((-6.0, 25.0, 55.0, 85.0, 115.0)):
            lowpoly_pine(Bt, sx * 200.0, py, 1.5 + 0.12 * k, leaf if (k + sx) % 2 else leaf2, trunkm,
                         (k * 0.7 + sx) % 3.0)
    for k, px in enumerate(range(-225, 226, 30)):
        lowpoly_pine(Bt, float(px), 256.5, 1.8 + 0.1 * (k % 4), leaf if k % 2 else leaf2, trunkm,
                     (k * 0.5) % 3.0)
    Bt.build()

    for nm, bx, by, byaw in (("bullet", 18.0, 4.7, -84), ("bullet_red", 24.0, 4.75, -80),
                             ("bullet_olive", -72.0, 4.7, -88)):
        r = proplib.build(nm)
        r.location = (bx, by, 0.06)
        r.rotation_euler = (0, 0, math.radians(byaw))


def _lake_reflection():
    """3D-path only: fake sky/mist reflection on the calm far water so the lake reads as a reflecting pond.
    Fresnel-ish emission gradient: deep blue in the foreground fading to hazy sky blue mid-lake and a rose/
    peach reflection band hugging the far shore, plus a soft warm temple/lit-shore glow under the pagoda,
    broken by depth-stretched (vertical) streak noise + calm bands."""
    m = bpy.data.materials.get("town_lake")
    if m is None or not m.use_nodes:
        return
    nt = m.node_tree
    L = nt.links.new
    b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None or "Emission Color" not in b.inputs:
        return
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(geo.outputs["Position"], sep.inputs[0])
    px, py = sep.outputs["X"], sep.outputs["Y"]

    def math(op, a, c=None, clamp=False):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    def maprange(v, fmin, fmax, tmin, tmax, interp="SMOOTHSTEP"):
        n = nt.nodes.new("ShaderNodeMapRange")
        n.interpolation_type = interp
        n.clamp = True
        L(v, n.inputs["Value"])
        n.inputs["From Min"].default_value = fmin
        n.inputs["From Max"].default_value = fmax
        n.inputs["To Min"].default_value = tmin
        n.inputs["To Max"].default_value = tmax
        return n.outputs["Result"]

    def streak(sx, sy, scale, detail, lo, hi):
        mp = nt.nodes.new("ShaderNodeMapping")
        L(geo.outputs["Position"], mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = (sx, sy, 1.0)
        nn = nt.nodes.new("ShaderNodeTexNoise")
        nn.inputs["Scale"].default_value = scale
        nn.inputs["Detail"].default_value = detail
        nn.inputs["Roughness"].default_value = 0.56
        L(mp.outputs["Vector"], nn.inputs["Vector"])
        return maprange(nn.outputs["Fac"], 0.32, 0.70, lo, hi)

    # far-shore weights: 0 at camera -> 1 at the far shore; extra warm band right at the shore
    w_far = math("POWER", maprange(py, -55.0, -425.0, 0.0, 1.0), 1.15)
    w_shore = maprange(py, -210.0, -425.0, 0.0, 1.0)
    # tall vertical smears (noise stretched along world y = depth) + long calm horizontal bands
    sv = streak(0.24, 0.013, 1.0, 3.0, 0.55, 1.30)
    sv2 = streak(0.09, 0.045, 1.6, 2.0, 0.70, 1.20)
    sh = streak(0.020, 0.55, 1.0, 2.0, 0.72, 1.16)
    tex = math("MULTIPLY", math("MULTIPLY", sv, sv2), sh)
    tex_soft = maprange(tex, 0.55, 1.45, 0.62, 1.22)

    # reflection colour: deep blue foreground -> hazy sky blue -> warm rose/peach band at the far shore
    def mixc(fac, a, c):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        if isinstance(fac, (int, float)):
            n.inputs[0].default_value = fac
        else:
            L(fac, n.inputs[0])
        for idx, v in ((6, a), (7, c)):
            if isinstance(v, str):
                n.inputs[idx].default_value = hexcol(v)
            elif isinstance(v, tuple):
                n.inputs[idx].default_value = v
            elif isinstance(v, (int, float)):
                n.inputs[idx].default_value = (v, v, v, 1.0)
            else:
                L(v, n.inputs[idx])
        return n.outputs[2]

    col = mixc(w_far, hexcol("#27466b"), hexcol("#8fa9c6"))
    col = mixc(math("MULTIPLY", w_shore, 0.78), col, hexcol("#e2b4ae"))
    # pagoda + lit shore glow: soft warm vertical column on the water below the temple island
    dx = math("ABSOLUTE", math("SUBTRACT", px, TEMPLE[0]))
    w_ty = math("MULTIPLY", maprange(py, -12.0, -78.0, 0.0, 1.0),
                maprange(py, -230.0, -120.0, 0.0, 1.0))
    w_t = math("MULTIPLY", maprange(dx, 46.0, 4.0, 0.0, 1.0), w_ty)
    col = mixc(math("MULTIPLY", w_t, 0.62), col, hexcol("#d99c94"))
    # strength: subtle dark foreground, sky lift mid-far, strongest warm sheen at the far shore;
    # the temple glow is broken by the vertical streaks so it shimmers instead of reading as a blob
    str_sky = math("MULTIPLY", math("MULTIPLY", w_far, tex_soft), 0.12)
    str_shore = math("MULTIPLY", math("MULTIPLY", maprange(py, -250.0, -425.0, 0.0, 1.0), tex), 0.23)
    str_t = math("MULTIPLY", math("MULTIPLY", w_t, maprange(sv, 0.55, 1.30, 0.40, 1.25)), 0.36)
    strength = math("ADD", math("ADD", str_sky, str_shore), math("ADD", str_t, 0.035))
    L(col, b.inputs["Emission Color"])
    L(strength, b.inputs["Emission Strength"])

"""pokhara_town: full Phewa lakeside town (opt-in saved set, dusk look).

Instanced Newari/ghar/shop houses along the street rows, 220 instanced hill
houses on terraced slabs, lake + promenade + road + lanes + bazaar, ghat,
jetty, pagoda temple island, 3D ridge layers + headlands, and the
Machhapuchhre photo plate as the far Himalaya layer.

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

    # ---- far Himalaya: full-height 9:16 slice of the dusk photo (sky + peak + foothills + waterline).
    # The photo IS the sky; world background is only a purple-grey fallback for edges.
    root = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))
    img_path = os.path.join(root, "assets", "textures", "flow", "01_peak_dusk.jpg")
    if not os.path.exists(img_path):
        img_path = os.path.join(root, "assets", "textures", "pokhara-backdrop.jpg")
    if os.path.exists(img_path):
        WL_V = 0.775                  # photo far-shore waterline (v from top)
        H = 1000.0
        Wp = H * 16.0 / 9.0           # one aspect-true full 16:9 photo; wider than every lake-view frame
        Z0 = 0.02 - (1.0 - WL_V) * H  # photo waterline lands on the 3D lake plane (z=0.02) at BACKDROP_Y
        Z1 = Z0 + H
        PEAK_U, PEAK_X = 0.652, -250.0  # photo peak centre anchored at hero's 24%-from-left spot
        CX = PEAK_X - (PEAK_U - 0.5) * Wp
        bm = backdrop_mat("town_backdrop", img_path, strength=1.15)
        _flat_cam_world("#6a6885", 1.15)

        def _panel(name, k, mirror):
            # Full 16:9 photo per panel; central panel k=0 has no seam inside any lake-view frame.
            # Extra top strip clamps v=1 so the photo's top sky continues past the frame (no plate edge).
            hw = Wp / 2.0
            verts = [(-hw, Z0, 0.0), (hw, Z0, 0.0), (-hw, Z1, 0.0), (hw, Z1, 0.0),
                     (-hw, Z1 + 140.0, 0.0), (hw, Z1 + 140.0, 0.0)]
            vs = (0.0, 0.0, 0.9995, 0.9995, 0.995, 0.995)  # <1: top-strip samples photo sky, never wraps
            me = bpy.data.meshes.new(name)
            me.from_pydata(verts, [], [(0, 1, 3, 2), (2, 3, 5, 4)])
            uvl = me.uv_layers.new(name="UVMap")
            for poly in me.polygons:
                for li in poly.loop_indices:
                    vi = me.loops[li].vertex_index
                    uvl.data[li].uv = (1.0 if ((vi & 1) ^ mirror) else 0.0, vs[vi])
            me.materials.append(bm)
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

        for k in (-2, -1, 0, 1):       # mirrored neighbours only for the west turn, outside lake-view frames
            _panel("town_backdrop", k, k % 2 != 0)

    # ---- near layer: grassy headlands closing both ends of the lake, with dark pines
    # (the photo's own foothills replace the old 3D ridge strips; headlands only give side parallax)
    hills = [(-298.0, -72.0, 118.0, 96.0, 34.0, 5, 22), (-252.0, -188.0, 74.0, 66.0, 27.0, 9, 16),
             (-336.0, -222.0, 84.0, 74.0, 32.0, 4, 16), (304.0, -84.0, 104.0, 92.0, 30.0, 7, 16),
             (256.0, -194.0, 68.0, 62.0, 24.0, 3, 14)]
    for cx, cy, rx, ry, h, seed, _ in hills:
        _hill("town_hill", cx, cy, rx, ry, h, seed, hillm)
    Bhp = Batch("town_headland_pines")
    hr = random.Random(41)
    for cx, cy, rx, ry, h, seed, npines in hills:
        for k in range(npines):
            t, a = hr.uniform(0.22, 0.72), hr.uniform(0.0, 2 * math.pi)
            x, y, z = _hill_pt(cx, cy, rx, ry, h, seed, t, a)
            _pine_at(Bhp, x, y, z - 0.5, hr.uniform(1.3, 2.2), leaf if k % 3 else leaf2, trunkm, hr.uniform(0, 3.0))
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

    # ---- hill houses on terraced grass slabs
    ha = Template("town_hill_a")
    far_house(ha, NM["white"], NM["slate"], 0, 0, lit=NM["winlit"] if lit else None)
    hb = Template("town_hill_b")
    far_house(hb, NM["ochre"], NM["tile"], 0, 0, lit=NM["winlit"] if lit else None)
    Bslab = Batch("town_hill_slabs")
    for p in townplan.hill_plots():
        z = max(0.0, (p["y"] - 130.0) * 0.22)
        s = p["scale"]
        h = max(z, 0.2)
        Bslab.box((p["x"], p["y"], z - h / 2.0), (6.0 * s, 5.2 * s, h), grass)
        (ha if p["template"] == "hill_a" else hb).place(p["x"], p["y"], p["yaw"], z=z, scale=s, name=p["id"])
    Bslab.build()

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

"""pokhara_maidan: 2.5D recipe set — paraglider landing field on the Phewa shore.
Open grass maidan with painted landing target, windsock, folded gliders, tea
shack on the left, lakeside path from the camera side, lake + 3D
Machhapuchhre Himalaya beyond (-y). Actors near origin; default camera (+y)
looks across the field to the lake and peaks. Day default; dusk/night switch
the procedural sky, lit windows, junkiri, shore lights and dusk motes."""
import math
import os
import sys

import bpy
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from sets import (Batch, mat, emit_mat, plane, point, grass_mat, tex_mat, box_tex_mat, tex_pick,
                  lake_mat)
from nepalikit import materials as nep_mats, ghar, hamlet
import pokhara_props
import proplib
import lifelib
from pokhara_ambience import _glint_material, _foam_material, _water_card

FLAG = ["#3a6fd8", "#e8e2d4", "#c93a32", "#2f9e44", "#e8b93a"]
SHORE_Y = -32.0


def _world_3d(lk, spin=0.0, yoff=0.0):
    """True-3D far scenery: DEM Himalaya + layered foothills + 360-degree procedural sky."""
    import himalaya
    import himalaya_hills
    objs = list(himalaya.build()) + list(himalaya_hills.build())
    for old in ("him_foothills", "him_mid"):
        ob = bpy.data.objects.get(old)
        if ob is not None:
            if ob in objs:
                objs.remove(ob)
            bpy.data.objects.remove(ob, do_unlink=True)
    pivot = bpy.data.objects.new("pok_world3d", None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.location = (0.0, yoff, 0.0)
    pivot.rotation_euler = (0.0, 0.0, math.radians(spin))
    pivot.scale = (1.25, 1.0, 0.86)
    for ob in objs:
        ob.parent = pivot
    if str(lk.get("name", "dusk")) != "night":
        try:
            from pokhara_town import _sky_world
            _sky_world(lk)
        except Exception:
            pass


def _boat(name, x, y, yaw, z=-0.02, scale=0.8, seed=0):
    r = proplib.build(name)
    r.location = (x, y, z)
    r.rotation_euler = (0, 0, math.radians(yaw))
    r.scale = (scale, scale, scale)
    lifelib.register(r, "bob", amp_z=0.05, amp_roll=2.0, amp_pitch=1.6, freq=0.42, seed=seed)
    return r


def build(rng, lk):
    look = lk.get("name")
    night = look == "night"
    lit = look in ("dusk", "night")
    NM = nep_mats("pmd", real=True, detail=True)
    PM = pokhara_props.props_materials("pmd_pkp")
    grass = grass_mat("pmd_grass")
    sand = box_tex_mat("pmd_sand", "pebbles", tile=4.5, tint="#d6bf96", tint_mix=0.38, bright=1.08, rough=0.9,
                       normal=0.35, rough_tex=True)
    wetsand = box_tex_mat("pmd_wetsand", "pebbles", tile=4.5, tint="#7b6a55", tint_mix=0.50, bright=0.82,
                          rough=0.32, normal=0.22, rough_tex=True)
    w = lk.get("water", {})
    water = lake_mat("pmd_lake", deep=w.get("deep", "#0c2f3c"), shallow=w.get("shallow", "#1f5c66"),
                     rough_far=w.get("rough_far", 0.05), rough_near=w.get("rough_near", 0.24),
                     shore_y=SHORE_Y, bump=w.get("bump", 0.10), wind=w.get("wind", 1.0),
                     breeze=w.get("breeze", "#3f838a"), breeze_rough=w.get("breeze_rough", (0.16, 0.30)),
                     fine=w.get("fine", 0.30), animate=w.get("animate", True))
    dirt = box_tex_mat("pmd_dirt", "dirt", tile=3.0, tint="#8a6844", tint_mix=0.4, rough=0.95, normal=0.45)
    leaf = mat("pmd_leaf", "#2f6b32", 0.9)
    leaf2 = mat("pmd_leaf2", "#3d7a2e", 0.9)
    trunkm = mat("pmd_trunk", "#4a3220", 0.85)
    st_k, st_m = tex_pick("flow/65_stonepave", "stone", 0.12, 0.22)
    stone = box_tex_mat("pmd_stone", st_k, tile=3.6, tint="#a39c90", tint_mix=st_m, rough=0.88, normal=0.6,
                        grime=0.35, grime_height=1.2, rough_tex=True)
    white = box_tex_mat("pmd_white", "plaster", tile=3.0, tint="#e8dfcc", tint_mix=0.46, bright=1.02, rough=0.86,
                        normal=0.22, grime=0.28, grime_height=1.6, rough_tex=True)
    orange = mat("pmd_orange", "#f07a2a", 0.8)
    red = mat("pmd_red", "#c93a32", 0.8)
    yellow = mat("pmd_yellow", "#f2c531", 0.8)
    blue = mat("pmd_blue", "#2f6fc4", 0.8)
    teal = mat("pmd_teal", "#2e9a8a", 0.8)
    purple = mat("pmd_purple", "#7d5be4", 0.8)
    dark = mat("pmd_dark", "#2b2b2b", 0.7)
    wood = box_tex_mat("pmd_wood", "wood", tile=2.4, tint="#77502e", tint_mix=0.45, rough=0.72, normal=0.45,
                       grime=0.18, grime_height=0.8)
    flagmats = [mat("pmd_flag%d" % i, c, 0.9) for i, c in enumerate(FLAG)]
    lampglow = emit_mat("pmd_lamp", "#ffc27a", 3.0)

    # ground: maidan grass, sand shore, lake far (-y); path from the camera side + tea-shack pad
    plane("pmd_ground", -70, -27, 70, 40, 0.0, grass)
    plane("pmd_sand", -70, -33, 70, -27, 0.02, sand)
    plane("pmd_wetsand", -70, -33.2, 70, -31.8, 0.032, wetsand)
    plane("pmd_lake", -2600, -2600, 2600, -32, 0.03, water)
    plane("pmd_path", -0.4, -12, 2.2, 26, 0.04, dirt)
    plane("pmd_shackpad", -14.5, -12.5, -5.2, -5.2, 0.035, dirt)
    _water_card("pmd_shore_foam", 0, SHORE_Y + 0.12, 88, 0.45, 0, _foam_material("pmd_shore_foam"), z=0.05)
    glint = _glint_material("pmd_glint", strength=1.15, alpha=0.34)
    for gi, (gx, gy, hw, hl, gyaw) in enumerate(((10.5, -40.0, 5.0, 4.5, 4.0),
                                                 (12.0, -52.0, 4.0, 5.5, 3.0),
                                                 (-11.0, -48.0, 3.6, 5.0, 3.5))):
        _water_card("pmd_glint_%d" % gi, gx, gy, hw, hl, gyaw, glint, z=0.045 + 0.002 * gi)

    # true-3D far scenery: 3D Himalaya + foothills + 360 sky (no photo backdrop cards)
    _world_3d(lk, spin=12.0, yoff=-950.0)

    B = Batch("pmd_maidan_set")
    # painted landing bullseye west-centre (flat tiles on the grass)
    tx, ty = -3.2, -10.4
    B.box((tx, ty, 0.055), (4.8, 4.8, 0.04), white)
    B.box((tx, ty, 0.07), (3.2, 3.2, 0.04), red)
    B.box((tx, ty, 0.085), (1.6, 1.6, 0.04), white)
    B.box((tx - 0.12, ty, 0.09), (5.4, 0.22, 0.03), yellow)
    B.box((tx, ty - 0.12, 0.09), (0.22, 5.4, 0.03), yellow)
    # windsock pole + orange/white sock pointing east
    wx, wy = 5.8, -12.8
    B.box((wx, wy, 3.7), (0.16, 0.16, 7.4), stone)
    B.box((wx, wy, 0.25), (0.7, 0.7, 0.5), stone)
    for k in range(5):
        hh = 0.62 - k * 0.08
        B.box((wx + 0.55 + k * 0.78, wy, 7.05 - k * 0.16), (0.78, hh, hh), orange if k % 2 == 0 else white)
    # folded paraglider wing bundles + packs lying on the grass
    def folded(gx, gy, yaw, c1, c2):
        B.box((gx, gy, 0.18), (2.7, 0.82, 0.28), c1, yaw)
        B.box((gx, gy, 0.44), (2.4, 0.64, 0.22), c2, yaw)
        B.box((gx, gy, 0.64), (1.9, 0.46, 0.18), c1, yaw)
        B.box((gx + 0.2, gy + 1.0, 0.3), (0.62, 0.52, 0.6), dark, yaw + 12)      # harness pack
        B.box((gx - 0.9, gy + 0.9, 0.2), (0.42, 0.42, 0.4), white, yaw - 8)      # helmet

    folded(6.6, -7.4, 24, red, white)
    folded(-1.6, -17.6, -18, blue, yellow)
    folded(9.0, -15.2, 58, teal, orange)
    # two moored proplib rowboats on the lake behind the maidan
    _boat("rowboat_red", 7.6, -35.2, 78, seed=21)
    _boat("rowboat_blue", -9.2, -36.6, 104, seed=22)
    # tea shack on the left edge + two neighbour houses
    ghar(B, NM, -9.4, -8.8, w=4.9, d=3.8, floors=2, fh=2.3, kind="shop", wall=NM["teal"], sign=NM["red"], face=1, lit=lit, seed=1, detail=True, side_windows=True)
    ghar(B, NM, -15.2, -19.0, w=5.0, d=3.6, floors=2, kind="newari", face=1, lit=lit, seed=2, detail=True, side_windows=True)
    ghar(B, NM, 13.6, -19.6, w=5.0, d=3.6, floors=2, kind="ghar", wall=NM["ochre"], face=1, lit=lit, seed=3, chimney=True, detail=True, side_windows=True)
    # far-shore hamlets along the lakeside (flanks)
    hwalls = [NM["white"], NM["ochre"], NM["rose"], NM["sand"]]
    hroofs = [NM["slate"], NM["tile"]]
    hlit = NM["winlit"] if lit else None
    hamlet(B, hwalls, hroofs, hlit, rng, -40, -19, -25.6, 0.12, 8, w=(1.9, 3.1), gap=1.3, lit_prob=0.55, face=1, detail=True)
    hamlet(B, hwalls, hroofs, hlit, rng, 19, 40, -25.6, 0.12, 8, w=(1.9, 3.1), gap=1.3, lit_prob=0.55, face=1, detail=True)
    # low bench + signboard frame by the path fork (right of the path, out of the actor line)
    B.box((4.3, -5.2, 0.44), (2.4, 0.5, 0.14), wood)
    B.box((4.3, -5.2, 0.82), (2.4, 0.12, 0.32), wood)
    for sx in (3.25, 5.35):
        B.box((sx, -5.2, 0.22), (0.14, 0.5, 0.44), wood)
    # lamp post at the shack pad corner
    B.box((-5.6, -5.9, 1.25), (0.12, 0.12, 2.5), dark)
    B.box((-5.6, -5.9, 2.55), (0.34, 0.34, 0.34), lampglow if lit else stone)
    B.build()

    # prayer flags: windsock pole top -> tea shack roof corner
    Bf = Batch("pmd_flags")
    x0, y0, z0, x1, y1, z1 = wx, wy, 7.35, -6.6, -9.6, 5.6
    for i in range(15):
        t = i / 14.0
        sag = -1.05 * (1 - (2 * t - 1) ** 2)
        Bf.box((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + sag),
               (0.55, 0.06, 0.4), flagmats[i % 5])
    Bf.build()

    Bt = Batch("pmd_trees")
    pokhara_props.pine_tree(Bt, PM, -13.6, 1.2, 0.0, scale=1.08, seed=41)
    pokhara_props.pine_tree(Bt, PM, 14.4, 0.8, 0.0, scale=1.05, seed=42)
    pokhara_props.pine_tree(Bt, PM, -20.5, -23.0, 0.0, scale=1.30, seed=43)
    pokhara_props.pine_tree(Bt, PM, 20.0, -22.6, 0.0, scale=1.25, seed=44)
    pokhara_props.pine_tree(Bt, PM, -28.0, -23.4, 0.0, scale=1.35, seed=45)
    pokhara_props.pine_tree(Bt, PM, 28.5, -23.2, 0.0, scale=1.30, seed=46)
    pokhara_props.broadleaf_tree(Bt, PM, 24.8, -6.0, 0.0, scale=0.88, seed=47)
    for sx, sy, sc, sd in ((-16.2, -14.6, 0.72, 51), (-4.8, -14.2, 0.6, 52),
                           (-7.4, -24.0, 0.75, 53), (7.2, -24.2, 0.7, 54), (0.4, -24.4, 0.6, 55)):
        pokhara_props.shrub(Bt, PM, sx, sy, 0.0, scale=sc, seed=sd)
    Bt.build()

    # day: a few tiny paragliders riding the thermals over the lake (only the day look)
    if look == "day":
        Bg = Batch("pmd_gliders")
        gcols = [mat("pmd_gl%d" % i, c, 0.7) for i, c in enumerate(("#e4572e", "#2e86e4", "#f2c531", "#3fae5a", "#e2487a"))]
        for gi, (gx, gy, gz) in enumerate([(-14, -64, 35), (3, -68, 39), (15, -62, 33), (-3, -66, 42)]):
            Bg.box((gx, gy, gz), (3.4, 1.0, 0.22), gcols[gi % 5], 14)
            Bg.box((gx, gy, gz - 0.1), (1.2, 1.2, 0.28), white, 14)
            Bg.box((gx, gy, gz - 1.1), (0.07, 0.07, 2.0), dark)
        Bg.build()

    Bg = Batch("pmd_groundcover")
    def _clear(x, y):
        if abs(x - 0.9) < 1.9 and y > -12.5:
            return True
        if -14.5 < x < -5.0 and -12.5 < y < -5.0:
            return True
        if (x - tx) ** 2 + (y - ty) ** 2 < 10.5:
            return True
        return abs(x - 4.3) < 1.5 and abs(y + 5.2) < 0.8

    pokhara_props.grass_field(Bg, PM, (-20, -26, 20, 12), density=0.28, min_dist=0.9,
                              keep_clear_fn=_clear, seed=401)
    for fi, (fx, fy) in enumerate(((-17.0, 2.4), (7.4, 3.0), (-11.2, -15.6), (11.4, -8.2), (17.0, -13.5))):
        pokhara_props.wildflower_patch(Bg, PM, fx, fy, 0.0, radius=0.9, count=8, seed=411 + fi)
    for ri, (rx, ry) in enumerate(((-24.0, -31.3), (-18.0, -31.2), (-12.0, -31.3), (11.5, -31.2),
                                   (17.0, -31.3), (24.0, -31.2))):
        pokhara_props.reeds(Bg, PM, rx, ry, z=-0.06, count=16, height=1.15, seed=421 + ri)
    Bg.build()

    if lit:
        point((-5.6, -5.9, 2.3), "#ffc27a", 26, 0.4)
    # night layer: dark-blue haze + tiny junkiri + shore lights on the lake
    if night:
        lk["haze"] = dict(color="#26365c", start=24.0, scale=55.0, max=0.26)
        junk = emit_mat("pmd_junkiri", "#e6ffa0", 3.2)
        for i in range(90):
            x, y = rng.uniform(-12, 12), rng.uniform(-20, 10)
            if abs(x - 0.9) < 1.6 and y > -12:
                continue
            bpy.ops.mesh.primitive_uv_sphere_add(radius=rng.uniform(0.02, 0.036), location=(x, y, rng.uniform(0.2, 0.8)))
            ob = bpy.context.object
            ob.name = "pmd_junkiri"
            ob.data.materials.append(junk)
        Bn = Batch("pmd_night_lights")
        shore = emit_mat("pmd_shorelight", "#ffb45a", 2.4)
        refl = emit_mat("pmd_shorerefl", "#ff9a48", 0.75)
        for lx, ly, lz in [(-16.0, -31.6, 0.9), (-11.5, -31.2, 1.0), (-7.0, -31.8, 0.85), (6.5, -31.4, 0.95),
                           (11.0, -31.9, 0.9), (15.5, -31.3, 1.0), (-21.0, -31.5, 0.9), (21.0, -31.6, 0.95)]:
            Bn.box((lx, ly, lz), (0.24, 0.24, 0.24), shore)
            Bn.box((lx, ly - 1.7, 0.08), (0.2, 2.6, 0.03), refl)
        Bn.build()
    if look == "dusk":
        lk["haze"] = dict(color="#e8b592", start=45.0, scale=130.0, max=0.45)
        mote = emit_mat("pmd_mote", "#ffe0a8", 1.5)
        Bm = Batch("pmd_motes")
        for i in range(32):
            s = rng.uniform(0.02, 0.04)
            Bm.box((rng.uniform(-11, 11), rng.uniform(-16, 10), rng.uniform(0.8, 4.2)), (s, s, s), mote)
        Bm.build()

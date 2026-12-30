"""pokhara_lakeside: 2.5D recipe set — Phewa shore looking across the lake:
grass shore (camera side, +y), sand strip, lake plane, jetty, boats, island
temple, 3D Machhapuchhre Himalaya far north (-y). Actors near origin."""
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
import tal_barahi
from pokhara_ambience import _glint_material, _foam_material, _water_card

SHORE_Y = -13.0
ISLAND = (0.0, -34.0)
ISLAND_SCALE = 0.5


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


def _rope(B, matl, a, b, w=0.055):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy)
    if ln < 1e-3:
        return
    B.box(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2), (ln, w, w), matl,
          math.degrees(math.atan2(dy, dx)))


def _island(IX, IY, scale, pal):
    """Build the Tal Barahi island and scale it about (IX, IY) via one parent empty (ghat faces +y)."""
    objs = tal_barahi.build(IX, IY, pal, add_point=lambda x, y, z, c, e, r: point((x, y, z), c, e, r))
    pivot = bpy.data.objects.new("pkl_island_pivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.location = ((1.0 - scale) * IX, (1.0 - scale) * IY, 0.0)
    pivot.scale = (scale, scale, scale)
    for ob in objs:
        ob.parent = pivot
    return objs


def build(rng, lk):
    night = lk.get("name") == "night"
    lit = lk.get("name") in ("dusk", "night")
    NM = nep_mats("pkl", real=True, detail=True)
    PM = pokhara_props.props_materials("pkl_pkp")
    grass = grass_mat("pkl_grass")
    sand = box_tex_mat("pkl_sand", "pebbles", tile=4.5, tint="#d6bf96", tint_mix=0.38, bright=1.08, rough=0.9,
                       normal=0.35, rough_tex=True)
    wetsand = box_tex_mat("pkl_wetsand", "pebbles", tile=4.5, tint="#7b6a55", tint_mix=0.50, bright=0.82,
                          rough=0.32, normal=0.22, rough_tex=True)
    w = lk.get("water", {})
    water = lake_mat("pkl_lake", deep=w.get("deep", "#0c2f3c"), shallow=w.get("shallow", "#1f5c66"),
                     rough_far=w.get("rough_far", 0.05), rough_near=w.get("rough_near", 0.24),
                     shore_y=SHORE_Y, bump=w.get("bump", 0.10), wind=w.get("wind", 1.0),
                     breeze=w.get("breeze", "#3f838a"), breeze_rough=w.get("breeze_rough", (0.16, 0.30)),
                     fine=w.get("fine", 0.30), animate=w.get("animate", True))
    wood = box_tex_mat("pkl_wood", "wood", tile=2.4, tint="#77502e", tint_mix=0.45, rough=0.72, normal=0.45,
                       grime=0.18, grime_height=0.8)
    darkwood = box_tex_mat("pkl_darkwood", "wood", tile=2.2, tint="#3c2716", tint_mix=0.68, rough=0.68, normal=0.45)
    st_k, st_m = tex_pick("flow/65_stonepave", "stone", 0.12, 0.22)
    stone = box_tex_mat("pkl_stone", st_k, tile=3.6, tint="#a39c90", tint_mix=st_m, rough=0.88, normal=0.6,
                        grime=0.35, grime_height=1.2, rough_tex=True)
    ls_k, ls_m = tex_pick("flow/65_stonepave", "stone", 0.42, 0.42)
    lightstone = box_tex_mat("pkl_lightstone", ls_k, tile=2.8, tint="#c7bda9", tint_mix=ls_m, bright=1.08,
                             rough=0.86, normal=0.5, rough_tex=True)
    white = box_tex_mat("pkl_white", "plaster", tile=3.0, tint="#e8dfcc", tint_mix=0.46, bright=1.02, rough=0.86,
                        normal=0.22, grime=0.28, grime_height=1.6, rough_tex=True)
    slate = tex_mat("pkl_slate_tex", "slate", tile=5.0, tint="#93a5bb", tint_mix=0.3, rough=0.8, normal=0.7)
    gold = mat("pkl_gold", "#dfb040", 0.28, spec=0.8)
    leaf = mat("pkl_leaf", "#2f6b32", 0.9)
    leaf2 = mat("pkl_leaf2", "#182e1f", 0.9)
    trunkm = mat("pkl_trunk", "#4a3220", 0.85)
    dirt = box_tex_mat("pkl_dirt", "dirt", tile=3.0, tint="#8a6844", tint_mix=0.4, rough=0.95, normal=0.45)
    lampglow = emit_mat("pkl_lamp", "#ffc27a", 3.0)

    plane("pkl_ground", -70, 2, 70, 40, 0.0, grass)
    plane("pkl_sand", -70, -14, 70, 2, 0.02, sand)
    plane("pkl_wetsand", -70, -14.2, 70, -12.8, 0.032, wetsand)
    plane("pkl_lake", -2600, -2600, 2600, -13, 0.03, water)
    plane("pkl_path", -1.2, -2, 1.2, 26, 0.04, dirt)
    _water_card("pkl_shore_foam", 0, SHORE_Y + 0.12, 88, 0.45, 0, _foam_material("pkl_shore_foam"), z=0.05)
    glint = _glint_material("pkl_glint", strength=1.15, alpha=0.34)
    for gi, (gx, gy, hw, hl, gyaw) in enumerate(((10.5, -19.0, 5.0, 4.5, 4.0),
                                                 (11.5, -33.0, 4.0, 5.5, 3.0),
                                                 (9.5, -47.0, 3.2, 6.5, 2.0))):
        _water_card("pkl_glint_%d" % gi, gx, gy, hw, hl, gyaw, glint, z=0.045 + 0.002 * gi)

    # true-3D far scenery: 3D Himalaya + foothills + 360 sky (no photo backdrop cards)
    _world_3d(lk, spin=0.0, yoff=-950.0)

    B = Batch("pkl_lakeside_set")
    # jetty west: planks out onto the lake (leading line into the frame)
    for i in range(8):
        B.box((-6.5, -8 - i * 2.2, 0.35), (2.2, 2.0, 0.18), wood)
    for px, py in [(-7.4, -9), (-5.6, -9), (-7.4, -17), (-5.6, -17), (-7.4, -23), (-5.6, -23)]:
        B.box((px, py, 0.1), (0.3, 0.3, 0.9), darkwood)
    # moored proplib rowboat fleet along the shore + bollards and mooring ropes
    kinds = ("rowboat", "rowboat_red", "rowboat_yellow", "rowboat_blue")
    for bi, bx in enumerate(range(-18, 19, 4)):
        by = -13.9 - (bi % 2) * 0.3
        yaw = (84, 98, 88, 104)[bi % 4]
        _boat(kinds[bi % 4], bx, by, yaw, seed=10 + bi)
        if bi % 2 == 0:
            B.box((bx - 2.0, -12.5, 0.3), (0.24, 0.24, 0.6), stone)
            _rope(B, PM["rope"], (bx - 2.0, -12.5, 0.56), (bx - 1.5, -13.6, 0.36))
    # paraglider flock far over the lake — daytime sky clutter only; dusk/night skies stay clean
    paracols = [mat("pkl_para%d" % i, c, 0.7) for i, c in enumerate(("#e4572e", "#2e86e4", "#f2c531", "#3fae5a", "#e2487a", "#7d5be4"))]
    if lk.get("name") == "day":
        for pi, (px, py, pz) in enumerate([(-16, -70, 34), (-8, -74, 38), (2, -71, 35), (9, -75, 39), (17, -69, 33), (-21, -73, 37)]):
            B.cone((px, py, pz), 1.55, 0.25, 0.55, paracols[pi % 6], 10, 0)
            B.box((px, py, pz - 0.55), (0.05, 0.05, 1.1), darkwood)
            B.box((px, py, pz - 1.25), (0.3, 0.3, 0.6), darkwood)
    # extra rowboats at the jetty + mid-lake (clear of the island front)
    _boat("rowboat_red", -9.4, -15.6, 88, seed=21)
    _boat("rowboat", -3.6, -11.6, 96, seed=22)
    _boat("rowboat_yellow", 4.0, -21.5, 32, seed=23)
    _boat("rowboat_man", -11.2, -19.6, 120, seed=24)
    _boat("rowboat_blue", 8.6, -24.2, 64, seed=25)
    # Tal Barahi island temple far on the lake (0, -34), real three-tier pagoda scaled to the frame
    IX, IY = ISLAND
    tal_pal = {
        "stone": stone, "lightstone": lightstone, "darkstone": mat("pkl_darkstone", "#4a463f", 0.92, spec=0.2),
        "gold": gold, "timber": NM["timber"], "white": NM["white"], "red": NM["red"], "win": NM["win"],
        "winlit": NM["winlit"], "slate": NM["slate"], "leaf": leaf, "leaf2": leaf2, "trunk": trunkm,
        "moss": mat("pkl_moss", "#3d5228", 0.95, spec=0.15), "lampglow": lampglow,
        "flags": [NM["blue"], NM["white"], NM["red"], NM["green"], NM["mari1"], NM["mari2"]],
    }
    _island(IX, IY, ISLAND_SCALE, tal_pal)
    # Nepali guesthouse row on the inland side (path leads to the centre door) + shore flankers
    ghar(B, NM, -9.5, 17.5, w=5.8, d=4.2, floors=3, fh=2.45, kind="shop", wall=NM["teal"], sign=NM["red"], face=-1, lit=lit, seed=1, detail=True, side_windows=True)
    ghar(B, NM, 8.6, 16.5, w=5.2, d=3.8, floors=2, kind="newari", face=-1, lit=lit, seed=2, detail=True, side_windows=True)
    ghar(B, NM, -18.5, 18.5, w=5.4, d=4.0, floors=2, kind="ghar", wall=NM["ochre"], face=-1, lit=lit, seed=3, chimney=True, detail=True, side_windows=True)
    ghar(B, NM, 18.0, 19.5, w=5.0, d=3.6, floors=2, kind="newari", face=-1, lit=lit, seed=4, detail=True, side_windows=True)
    ghar(B, NM, -27.0, 20.5, w=5.0, d=3.8, floors=2, kind="ghar", wall=NM["rose"], face=-1, lit=lit, seed=5, chimney=True, detail=True, side_windows=True)
    ghar(B, NM, -12.5, 27.0, w=4.8, d=3.6, floors=2, kind="shop", wall=NM["sand"], sign=NM["green"], fh=2.45, face=-1, lit=lit, seed=6, detail=True, side_windows=True)
    ghar(B, NM, 13.0, 26.5, w=4.8, d=3.6, floors=2, kind="newari", face=-1, lit=lit, seed=7, detail=True, side_windows=True)
    ghar(B, NM, -22.5, 5.0, w=5.0, d=3.8, floors=2, kind="newari", face=1, lit=lit, seed=8, detail=True, side_windows=True)
    ghar(B, NM, 23.0, 4.5, w=5.2, d=3.8, floors=2, kind="ghar", wall=NM["white"], face=1, lit=lit, seed=9, chimney=True, detail=True, side_windows=True)
    # far-shore village strip across the lake (tiny houses, lit windows at dusk/night)
    Bfar = Batch("pkl_farshore")
    Bfar.box((0, -58.5, 0.14), (92, 7.0, 0.3), grass)
    hamlet(Bfar, [NM["ochre"], NM["white"], NM["rose"], NM["sand"]], [NM["slate"], NM["tile"]],
           NM["winlit"] if lit else None, rng, -38, 40, -60.0, 0.3, 18, w=(2.2, 3.4), gap=1.6, lit_prob=0.7,
           face=1, detail=True)
    Bfar.build()
    # shore lamps + bench east
    for lx in (-8, 8):
        B.box((lx, -1, 1.2), (0.12, 0.12, 2.4), darkwood)
    B.box((5.5, 3, 0.55), (4.2, 0.55, 0.18), wood)
    for zz in (1.0, 1.35):
        B.box((5.5, 3.62, zz), (4.2, 0.12, 0.35), wood)
    for sx in (3.7, 7.3):
        B.box((sx, 3, 0.28), (0.18, 0.5, 0.56), darkwood)
    B.build()

    Bt = Batch("pkl_trees")
    pokhara_props.pine_tree(Bt, PM, -16.0, 6.0, 0.0, scale=1.12, seed=41)
    pokhara_props.pine_tree(Bt, PM, 16.5, 5.0, 0.0, scale=1.05, seed=42)
    pokhara_props.broadleaf_tree(Bt, PM, -17.2, 2.6, 0.0, scale=0.85, seed=43)
    pokhara_props.broadleaf_tree(Bt, PM, 17.2, 2.4, 0.0, scale=0.85, seed=44)
    for sx, sy, sc, sd in ((-6.8, 5.8, 0.66, 51), (2.7, 7.0, 0.55, 52), (12.8, 7.4, 0.72, 53),
                           (-14.2, 11.6, 0.78, 54)):
        pokhara_props.shrub(Bt, PM, sx, sy, 0.0, scale=sc, seed=sd)
    Bt.build()

    Bg = Batch("pkl_groundcover")
    def _clear(x, y):
        return abs(x) < 1.9 or (3.0 < x < 8.0 and 2.2 < y < 4.2)

    pokhara_props.grass_field(Bg, PM, (-20, 2.3, 20, 12.5), density=0.3, min_dist=0.85,
                              keep_clear_fn=_clear, seed=301)
    for fi, (fx, fy) in enumerate(((-12.5, 4.8), (-10.0, 9.0), (11.8, 5.2), (8.5, 9.5))):
        pokhara_props.wildflower_patch(Bg, PM, fx, fy, 0.0, radius=0.9, count=8, seed=311 + fi)
    for ri, (rx, ry) in enumerate(((-15.2, -12.55), (-11.8, -12.6), (12.2, -12.6), (15.4, -12.55),
                                   (19.5, -12.5))):
        pokhara_props.reeds(Bg, PM, rx, ry, z=-0.06, count=16, height=1.15, seed=321 + ri)
    Bg.build()

    for lx in (-8, 8):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=(lx, -1, 2.5))
        bulb = bpy.context.object
        bulb.name = "pkl_lampbulb"
        bulb.data.materials.append(lampglow)
        point((lx, -1, 2.5), "#ffc27a", 25, 0.4)

    # night layer: dark-blue haze + tiny junkiri + far-shore lights (cards excluded from haze)
    if night:
        lk["haze"] = dict(color="#26365c", start=24.0, scale=55.0, max=0.26)
        junk = emit_mat("pkl_junkiri", "#e6ffa0", 3.2)
        for i in range(100):
            x, y = rng.uniform(-12, 12), rng.uniform(-3, 14)
            if abs(x) < 1.6 and y > -2:
                continue
            bpy.ops.mesh.primitive_uv_sphere_add(radius=rng.uniform(0.02, 0.036),
                                                 location=(x, y, rng.uniform(0.2, 0.8)))
            ob = bpy.context.object
            ob.name = "pkl_junkiri"
            ob.data.materials.append(junk)
        Bn = Batch("pkl_night_lights")
        shore = emit_mat("pkl_shorelight", "#ffb45a", 2.4)
        refl = emit_mat("pkl_shorerefl", "#ff9a48", 0.75)
        for lx, ly, lz in [(-15.5, -56.2, 1.0), (-12.8, -55.7, 1.2), (-10.2, -56.3, 0.9), (-7.6, -55.6, 1.1),
                           (-5.2, -56.2, 1.0), (-2.6, -55.8, 1.2)]:
            Bn.box((lx, ly, lz), (0.24, 0.24, 0.24), shore)
            Bn.box((lx, ly + 1.7, 0.08), (0.2, 2.6, 0.03), refl)
        Bn.build()

    # dusk layer: 360-degree dusk sky on camera rays + tiny warm dust motes
    if lk.get("name") == "dusk":
        mote = emit_mat("pkl_mote", "#ffe0a8", 1.5)
        Bm = Batch("pkl_motes")
        for i in range(36):
            s = rng.uniform(0.02, 0.04)
            Bm.box((rng.uniform(-11, 11), rng.uniform(-4, 12), rng.uniform(0.8, 4.2)), (s, s, s), mote)
        Bm.build()

"""pokhara_bench: 2.5D recipe set — grass knoll + bench facing the lake,
tea stall, bus shelter, island temple, 3D Machhapuchhre Himalaya far
north. Stage coords in studs: x east, y north (lake/Himalaya at +y)."""
import math
import os
import sys

import bpy
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from sets import (Batch, mat, emit_mat, plane, point, grass_mat, tex_mat, box_tex_mat, tex_pick,
                  lake_mat)
from meadowkit import build_meadow
from nepalikit import materials as nep_mats, ghar, hamlet
import pokhara_props
import proplib
import lifelib
import tal_barahi
from pokhara_ambience import _glint_material, _foam_material, _water_card

SHORE_Y = 15.0
ISLAND = (0.0, 35.0)
ISLAND_SCALE = 0.38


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
    """Build the Tal Barahi island and scale/rotate it about (IX, IY) via one parent empty."""
    objs = tal_barahi.build(IX, IY, pal, add_point=lambda x, y, z, c, e, r: point((x, y, z), c, e, r))
    pivot = bpy.data.objects.new("pok_island_pivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.location = ((1.0 + scale) * IX, (1.0 + scale) * IY, 0.0)
    pivot.scale = (scale, scale, scale)
    pivot.rotation_euler = (0, 0, math.pi)      # ghat + moored boats face the -y camera side
    for ob in objs:
        ob.parent = pivot
    return objs


def build(rng, lk):
    night = lk.get("name") == "night"
    lit = lk.get("name") in ("dusk", "night")
    NM = nep_mats("pok", real=True, detail=True)
    PM = pokhara_props.props_materials("pok_pkp")
    grass = grass_mat("pok_grass")
    sand = box_tex_mat("pok_sand", "pebbles", tile=4.5, tint="#d6bf96", tint_mix=0.38, bright=1.08, rough=0.9,
                       normal=0.35, rough_tex=True)
    wetsand = box_tex_mat("pok_wetsand", "pebbles", tile=4.5, tint="#7b6a55", tint_mix=0.50, bright=0.82,
                          rough=0.32, normal=0.22, rough_tex=True)
    w = lk.get("water", {})
    water = lake_mat("pok_lake", deep=w.get("deep", "#0c2f3c"), shallow=w.get("shallow", "#1f5c66"),
                     rough_far=w.get("rough_far", 0.05), rough_near=w.get("rough_near", 0.24),
                     shore_y=SHORE_Y, bump=w.get("bump", 0.10), wind=w.get("wind", 1.0),
                     breeze=w.get("breeze", "#3f838a"), breeze_rough=w.get("breeze_rough", (0.16, 0.30)),
                     fine=w.get("fine", 0.30), animate=w.get("animate", True))
    wood = box_tex_mat("pok_wood", "wood", tile=2.4, tint="#77502e", tint_mix=0.45, rough=0.72, normal=0.45,
                       grime=0.18, grime_height=0.8)
    darkwood = box_tex_mat("pok_darkwood", "wood", tile=2.2, tint="#3c2716", tint_mix=0.68, rough=0.68, normal=0.45)
    st_k, st_m = tex_pick("flow/65_stonepave", "stone", 0.12, 0.22)
    stone = box_tex_mat("pok_stone", st_k, tile=3.6, tint="#a39c90", tint_mix=st_m, rough=0.88, normal=0.6,
                        grime=0.35, grime_height=1.2, rough_tex=True)
    ls_k, ls_m = tex_pick("flow/65_stonepave", "stone", 0.42, 0.42)
    lightstone = box_tex_mat("pok_lightstone", ls_k, tile=2.8, tint="#c7bda9", tint_mix=ls_m, bright=1.08,
                             rough=0.86, normal=0.5, rough_tex=True)
    white = box_tex_mat("pok_white", "plaster", tile=3.0, tint="#e8dfcc", tint_mix=0.46, bright=1.02, rough=0.86,
                        normal=0.22, grime=0.28, grime_height=1.6, rough_tex=True)
    slate = tex_mat("pok_slate_tex", "slate", tile=5.0, tint="#93a5bb", tint_mix=0.3, rough=0.8, normal=0.7)
    gold = mat("pok_gold", "#dfb040", 0.28, spec=0.8)
    leaf = mat("pok_leaf", "#2f6b32", 0.9)
    leaf2 = mat("pok_leaf2", "#182e1f", 0.9)
    trunkm = mat("pok_trunk", "#4a3220", 0.85)
    dirt = box_tex_mat("pok_dirt", "dirt", tile=3.0, tint="#8a6844", tint_mix=0.4, rough=0.95, normal=0.45)
    lampglow = emit_mat("pok_lamp", "#ffc27a", 3.0)
    brick = tex_mat("pok_brick_tex", "brick", tile=6.0, tint="#c09a86", tint_mix=0.22, rough=0.9, normal=0.7)
    winlit = emit_mat("pok_winlit", "#ffca7a", 1.6)
    moonm = emit_mat("pok_moon", "#dfe8ff", 2.0)

    plane("pok_ground", -70, -35, 70, 13, 0.0, grass)
    plane("pok_sand", -70, 11, 70, 15, 0.02, sand)
    plane("pok_wetsand", -70, 14.2, 70, 15.4, 0.032, wetsand)
    plane("pok_lake", -2600, 15, 2600, 2600, 0.03, water)
    _water_card("pok_shore_foam", 0, SHORE_Y + 0.12, 88, 0.45, 0, _foam_material("pok_shore_foam"), z=0.05)
    glint = _glint_material("pok_glint", strength=1.15, alpha=0.34)
    for gi, (gx, gy, hw, hl, gyaw) in enumerate(((8.0, 21.0, 4.6, 4.0, 4.0),
                                                 (9.5, 34.0, 3.8, 5.5, 3.0),
                                                 (9.0, 50.0, 2.8, 8.0, 2.0))):
        _water_card("pok_glint_%d" % gi, gx, gy, hw, hl, gyaw, glint, z=0.045 + 0.002 * gi)

    # true-3D far scenery: 3D Himalaya + foothills + 360 sky (no photo backdrop cards)
    _world_3d(lk, spin=180.0, yoff=950.0)

    B = Batch("pok_bench_set")
    # bench at (-2.5, 2) facing +y (lake): seat, back slats on south side, legs
    B.box((-2.5, 2, 0.62), (4.6, 0.55, 0.18), wood)
    for zz in (1.0, 1.35):
        B.box((-2.5, 1.62, zz), (4.6, 0.12, 0.35), wood)
    for sx in (-4.3, -0.7):
        B.box((sx, 2, 0.28), (0.18, 0.5, 0.56), darkwood)
    # dirt path south from the bench
    B.box((-2.5, -6, 0.03), (1.6, 16, 0.06), dirt)
    # tea stall east (4.5, 3): counter, back wall, posts, roof, jars
    B.box((4.5, 3, 0.55), (3.2, 1.0, 1.1), wood)
    B.box((4.5, 4.3, 1.1), (3.2, 0.3, 2.2), white)
    for px in (3.0, 6.0):
        B.box((px, 2.2, 1.25), (0.15, 0.15, 2.5), darkwood)
    B.box((4.5, 3.2, 2.55), (3.8, 2.4, 0.15), slate)
    for i, jm in enumerate((gold, stone, white)):
        B.box((3.6 + i * 0.9, 3.0, 1.25), (0.35, 0.35, 0.3), jm)
    # bus shelter west (-7, 3): posts, roof, bench seat
    for px, py in [(-8.4, 2.2), (-5.6, 2.2), (-8.4, 3.8), (-5.6, 3.8)]:
        B.box((px, py, 1.1), (0.15, 0.15, 2.2), darkwood)
    B.box((-7, 3, 2.3), (3.4, 2.0, 0.15), slate)
    B.box((-7, 3.7, 0.55), (3.0, 0.5, 0.15), wood)
    # lamp post near bench
    B.box((-4.2, 3.2, 1.2), (0.12, 0.12, 2.4), darkwood)
    # red-brick Nepali house east (14, 7): 3 storeys, dark windows, balcony, lit windows
    B.box((14, 7, 4.5), (7.0, 5.0, 9.0), brick)
    B.box((14, 7, 9.3), (7.6, 5.6, 0.6), slate)
    B.cone((14, 7, 9.6), 4.4, 0.35, 2.3, slate, 4, 0.785)
    B.box((14, 4.42, 8.9), (7.2, 0.16, 0.5), white)
    for wz in (2.5, 5.5, 8.0):
        for wx in (11.8, 14.0, 16.2):
            B.box((wx, 4.44, wz), (1.3, 0.14, 1.7), darkwood)
    B.box((11.8, 4.42, 5.5), (1.2, 0.16, 1.6), winlit)
    B.box((16.2, 4.42, 2.5), (1.2, 0.16, 1.6), winlit)
    B.box((14, 3.9, 4.55), (7.2, 1.1, 0.22), darkwood)
    for bx in (10.7 + i * 0.85 for i in range(9)):
        B.box((bx, 3.45, 5.05), (0.09, 0.09, 0.9), darkwood)
    B.box((14, 3.45, 5.5), (7.2, 0.1, 0.12), darkwood)
    B.box((14, 4.44, 1.25), (1.6, 0.14, 2.5), darkwood)
    # carved lattice bars over the front windows (Newari aan-khi jhyal suggestion)
    for wz in (2.5, 5.5, 8.0):
        for wx in (11.8, 14.0, 16.2):
            for boff in (-0.4, 0.0, 0.4):
                B.box((wx + boff, 4.38, wz), (0.09, 0.08, 1.7), darkwood)
            for bzoff in (-0.45, 0.45):
                B.box((wx, 4.38, wz + bzoff), (1.3, 0.08, 0.09), darkwood)
    # carved door lintel + marigold dots
    B.box((14, 4.4, 2.68), (2.1, 0.2, 0.32), darkwood)
    mari1 = mat("pok_mari1", "#f28c1e", 0.7)
    mari2 = mat("pok_mari2", "#f7c948", 0.7)
    for mi in range(6):
        B.box((13.15 + mi * 0.34, 4.32, 2.48), (0.2, 0.12, 0.24), mari1 if mi % 2 else mari2)
    # Nepali houses flanking the bench and lining the path (old brick house above stays the hero)
    # shoreside guesthouses face the lake (+y); the town-side row behind the stage faces the audience (+y)
    ghar(B, NM, -16.8, 10.8, w=5.6, d=4.0, floors=2, kind="newari", face=1, lit=lit, seed=1, detail=True, side_windows=True)
    ghar(B, NM, -23.2, 10.4, w=5.0, d=3.6, floors=2, kind="ghar", wall=NM["rose"], face=1, lit=lit, seed=2, chimney=True, detail=True, side_windows=True)
    ghar(B, NM, 21.8, 9.2, w=5.4, d=3.8, floors=3, fh=2.5, kind="shop", wall=NM["teal"], sign=NM["blue"], face=1, lit=lit, seed=3, detail=True, side_windows=True)
    ghar(B, NM, 27.8, 9.8, w=4.8, d=3.6, floors=2, kind="ghar", wall=NM["sand"], face=1, lit=lit, seed=4, detail=True, side_windows=True)
    ghar(B, NM, -19.5, -16.0, w=5.2, d=3.8, floors=2, kind="newari", face=1, lit=lit, seed=5, detail=True, side_windows=True)
    ghar(B, NM, -9.5, -15.5, w=5.2, d=3.8, floors=2, kind="ghar", wall=NM["white"], face=1, lit=lit, seed=6, chimney=True, detail=True, side_windows=True)
    ghar(B, NM, 8.5, -16.5, w=5.4, d=3.8, floors=2, kind="newari", face=1, lit=lit, seed=7, detail=True, side_windows=True)
    ghar(B, NM, 18.5, -15.5, w=5.0, d=3.8, floors=2, kind="shop", wall=NM["teal"], sign=NM["red"], fh=2.45, face=1, lit=lit, seed=8, detail=True, side_windows=True)
    # far-shore village strip across the lake (tiny houses, lit windows at dusk/night)
    Bfar = Batch("pok_farshore")
    Bfar.box((0, 48.8, 0.14), (92, 7.0, 0.3), grass)
    hamlet(Bfar, [NM["ochre"], NM["white"], NM["rose"], NM["sand"]], [NM["slate"], NM["tile"]],
           NM["winlit"] if lit else None, rng, -38, 40, 50.2, 0.3, 18, w=(2.2, 3.4), gap=1.6, lit_prob=0.7,
           face=1, detail=True)
    Bfar.build()
    # Tal Barahi island temple far on the lake (0, 35), real three-tier pagoda
    IX, IY = ISLAND
    tal_pal = {
        "stone": stone, "lightstone": lightstone, "darkstone": mat("pok_darkstone", "#4a463f", 0.92, spec=0.2),
        "gold": gold, "timber": NM["timber"], "white": NM["white"], "red": NM["red"], "win": NM["win"],
        "winlit": NM["winlit"], "slate": NM["slate"], "leaf": leaf, "leaf2": leaf2, "trunk": trunkm,
        "moss": mat("pok_moss", "#3d5228", 0.95, spec=0.15), "lampglow": lampglow,
        "flags": [NM["blue"], NM["white"], NM["red"], NM["green"], NM["mari1"], NM["mari2"]],
    }
    _island(IX, IY, ISLAND_SCALE, tal_pal)
    # moored proplib rowboat fleet along the shore + two free boats on the lake
    kinds = ("rowboat", "rowboat_red", "rowboat_yellow", "rowboat_blue")
    for bi, bx in enumerate(range(-16, 17, 5)):
        _boat(kinds[bi % 4], bx, 16.6 + (bi % 2) * 0.35, 88 + (bi % 3) * 7, seed=10 + bi)
        B.box((bx - 2.0, 14.55, 0.3), (0.24, 0.24, 0.6), stone)
        _rope(B, PM["rope"], (bx - 2.0, 14.55, 0.56), (bx - 1.55, 16.35, 0.36))
    _boat("rowboat_man", 5.2, 24.0, 28, seed=31)
    _boat("rowboat_blue", -8.5, 27.5, 142, seed=32)
    # stepping stones along the dirt path (vertical leading line)
    for si, sy in enumerate(range(-12, 9, 2)):
        B.box((-2.5 + (0.35 if si % 2 else -0.35), sy, 0.09), (1.25, 0.95, 0.12), stone)
    # paraglider flock far over the lake — daytime sky clutter only; dusk/night skies stay clean
    paracols = [mat("pok_para%d" % i, c, 0.7) for i, c in enumerate(("#e4572e", "#2e86e4", "#f2c531", "#3fae5a", "#e2487a", "#7d5be4"))]
    if lk.get("name") == "day":
        for pi, (px, py, pz) in enumerate([(-18, 71, 36), (-7, 75, 41), (3, 70, 33), (11, 74, 40), (19, 70, 35)]):
            B.cone((px, py, pz), 1.45, 0.22, 0.5, paracols[pi % 6], 10, 0)
            B.box((px, py, pz - 0.55), (0.05, 0.05, 1.1), darkwood)
            B.box((px, py, pz - 1.25), (0.3, 0.3, 0.6), darkwood)
    B.build()

    # framing trees (pokhara_props): kept clear of house walls/eaves and off the sand strip
    Bt = Batch("pok_trees")
    pokhara_props.pine_tree(Bt, PM, -29.5, 4.5, 0.0, scale=1.12, seed=41)
    pokhara_props.pine_tree(Bt, PM, -11.8, 3.6, 0.0, scale=0.98, seed=42)
    pokhara_props.broadleaf_tree(Bt, PM, 19.6, 0.9, 0.0, scale=0.82, seed=43)
    pokhara_props.pine_tree(Bt, PM, 34.6, 4.6, 0.0, scale=1.08, seed=44)
    for sx, sy, sc, sd in ((-13.6, 6.6, 0.72, 51), (8.2, 5.0, 0.62, 52), (-26.5, 1.6, 0.8, 53)):
        pokhara_props.shrub(Bt, PM, sx, sy, 0.0, scale=sc, seed=sd)
    Bt.build()

    Bg = Batch("pok_shorelife")
    for ri, (rx, ry) in enumerate(((-19.5, 14.5), (18.5, 14.6), (-24.5, 14.4), (24.0, 14.5))):
        pokhara_props.reeds(Bg, PM, rx, ry, z=-0.06, count=18, height=1.15, seed=61 + ri)
    for fi, (fx, fy) in enumerate(((-6.0, 12.0), (7.5, 12.4), (-15.5, 10.6))):
        pokhara_props.wildflower_patch(Bg, PM, fx, fy, 0.0, radius=0.9, count=7, seed=71 + fi)
    Bg.build()

    # NOTE: picture grass cards removed 23 Dec (user: looks fake vs bloxy world).
    # Ribbon-blade meadow per MD tutorial 24 Dec (meadowkit): curved blades in
    # depth bands + stemmed wildflowers, batched meshes; subtle grass_mat
    # ground texture stays underneath (user stylized limit).
    build_meadow(
        "pok_",
        bands=[
            (0.26, -13, 13, 3.5, 11, 0.28, 0.52, "far"),
            (0.30, -13, 13, -3, 3.5, 0.40, 0.75, "mid"),
            (0.30, -13, 13, -11, -3, 0.45, 0.85, "meadow"),
            (0.14, -13, 13, -11, -4, 0.80, 1.25, "tall"),
        ],
        cull_rects=[(-5.7, 0.7, 0.4, 3.6), (-3.6, -1.4, -12, 0.5),
                    (2.8, 6.2, 1.8, 4.6), (-8.8, -5.2, 1.8, 4.2),
                    (10.3, 17.7, 4.2, 9.8)],
        thin_rects=[((-5.5, 0.5, -1.5, 1.2), 0.7)],
        n_grass=26000, n_flowers=220, flower_far_y=8.0, ring_center=(-2.5, 2.0),
    )
    # bench lamp bulb + warm points (motivated sources only)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=(-4.2, 3.2, 2.5))
    bulb = bpy.context.object
    bulb.name = "pok_lampbulb"
    bulb.data.materials.append(lampglow)
    point((4.5, 3, 2.2), "#ffc27a", 60, 0.4)
    point((-4.2, 3.2, 2.5), "#ffc27a", 25, 0.4)

    # night layer: dark-blue distance haze (not pale fog) + tiny junkiri + far-shore lights.
    # Transparent fog planes denoise into visible cards in this renderer (23 Dec proof) — haze only,
    # and the backdrop plate/moon cards are excluded from it (no_haze).
    if night:
        lk["haze"] = dict(color="#26365c", start=24.0, scale=55.0, max=0.26)
        junk = emit_mat("pok_junkiri", "#e6ffa0", 3.2)
        for i in range(120):
            x, y = rng.uniform(-13, 13), rng.uniform(-6, 11)
            if abs(x + 2.5) < 3 and abs(y - 2) < 1.5:
                continue
            bpy.ops.mesh.primitive_uv_sphere_add(radius=rng.uniform(0.02, 0.036),
                                                 location=(x, y, rng.uniform(0.2, 0.8)))
            ob = bpy.context.object
            ob.name = "pok_junkiri"
            ob.data.materials.append(junk)
        # far-shore settlement lights across the lake + vertical reflections on the water
        Bn = Batch("pok_night_lights")
        shore = emit_mat("pok_shorelight", "#ffb45a", 2.4)
        refl = emit_mat("pok_shorerefl", "#ff9a48", 0.75)
        for lx, ly, lz in [(-17.5, 47.6, 1.0), (-15, 47.2, 1.1), (-12.6, 47.8, 1.3), (-10.4, 47.1, 0.9),
                           (-8.2, 47.6, 1.1), (-6.0, 47.2, 1.0), (-4.1, 47.7, 1.2)]:
            Bn.box((lx, ly, lz), (0.24, 0.24, 0.24), shore)
            Bn.box((lx, ly - 3.6, 0.08), (0.2, 2.6, 0.03), refl)   # on open water in front of the far-shore strip (front edge y=45.3)
        Bn.build()

    # dusk layer: 360-degree dusk sky on camera rays + tiny warm dust motes in the low sun
    if lk.get("name") == "dusk":
        mote = emit_mat("pok_mote", "#ffe0a8", 1.5)
        Bm = Batch("pok_motes")
        for i in range(42):
            s = rng.uniform(0.02, 0.04)
            Bm.box((rng.uniform(-11, 11), rng.uniform(-7, 9), rng.uniform(0.8, 4.2)), (s, s, s), mote)
        Bm.build()

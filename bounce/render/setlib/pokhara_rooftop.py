"""pokhara_rooftop: all-3D set — Lakeside guesthouse rooftop at dusk.
Flat tiled rooftop with brick parapet (actors near origin), stair-head room,
black water tank, clotheslines with drying washing, potted marigolds, festoon
bulbs, plastic table + chairs; beyond the parapet a hillside of Nepali roofs
stepping down to Phewa lake, far-shore lights and the photo Machhapuchhre
and 3D Himalaya + foothills + per-look procedural sky (-y). Dusk default; day/night swap sky / lit windows / bulbs / moon halo."""
import math
import os
import sys

import bpy
from sets import (Batch, mat, emit_mat, plane, point, grass_mat, tex_mat, pic_mat,
                  lake_mat, pic_plane)
from nepalikit import materials as nep_mats, ghar, hamlet

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import lifelib
import pokhara_props
from pokhara_stall import _flag_cord, _all3d_backdrop

FLAG = ["#3a6fd8", "#e8e2d4", "#c93a32", "#2f9e44", "#e8b93a"]


def build(rng, lk):
    lifelib.clear()
    look = lk.get("name")
    night = look == "night"
    lit = look in ("dusk", "night")
    NM = nep_mats("prt", real=True, detail=True)
    PM = pokhara_props.props_materials("prt_pkp")
    flagm = [mat("prt_flag%d" % i, c, 0.9) for i, c in enumerate(FLAG)]
    wirem = mat("prt_wire", "#1c1c22", 0.7)
    tile_floor = tex_mat("prt_floor", "brick", tile=3.0, tint="#b8654a", tint_mix=0.4, rough=0.9, normal=0.6)
    plaster = mat("prt_plaster", "#ddd3c2", 0.88)
    brick = tex_mat("prt_brick", "brick", tile=3.6, tint="#b06a52", tint_mix=0.45, rough=0.9, normal=0.7)
    stone = mat("prt_stone", "#8c867f", 0.85)
    concrete = mat("prt_concrete", "#b9b3a8", 0.9)
    water = lake_mat("prt_lake", deep="#123a47", shallow="#2b6268", shore_y=-62.0,
                     wind=0.25, fine=0.4, animate=True)
    timber = mat("prt_timber", "#4a3220", 0.78)
    wood = mat("prt_wood", "#6b4423", 0.72)
    dark = mat("prt_dark", "#2b2b2b", 0.7)
    black = mat("prt_black", "#1f2328", 0.5, spec=0.4)
    terracotta = mat("prt_terracotta", "#b5613a", 0.85)
    leaf = mat("prt_leaf", "#2f6b32", 0.9)
    leaf2 = mat("prt_leaf2", "#5da244", 0.85)
    red = mat("prt_red", "#c93a32", 0.75)
    blue = mat("prt_blue", "#2f6fc4", 0.75)
    yellow = mat("prt_yellow", "#f2c531", 0.75)
    teal = mat("prt_teal", "#2e9a8a", 0.75)
    pink = mat("prt_pink", "#e88aa8", 0.8)
    purple = mat("prt_purple", "#7d5be4", 0.75)
    orange = mat("prt_orange", "#f07a2a", 0.8)
    marigold = mat("prt_marigold", "#f28c1e", 0.7)
    bulb = emit_mat("prt_bulb", "#ffd58a", 2.6) if lit else mat("prt_bulb_off", "#efe6d2", 0.6)
    greenlower = tex_mat("prt_hill", "grass", tile=11.0, tint="#4c6f45", tint_mix=0.55,
                         rough=0.95, normal=0.5)

    # sightline over the far parapet coping (top z=0.86 at y=-5.0) from the az0 camera (z=2.5 at y=25.28)
    def cut(y):
        return 2.5 - (2.5 - 0.86) / 30.28 * (25.28 - y)

    # lake far below (-y) + hidden hill mass under the roof rows
    plane("prt_lake", -450, -1000, 450, -62, -2.2, water)
    plane("prt_hillmass", -260, -64, 260, -6.0, -2.3, greenlower)
    # real 3D Himalaya + foothills + per-look procedural sky (dusk palette default)
    _all3d_backdrop(lk, loc=(40.0, -620.0, -15.0), scale=0.62)

    B = Batch("prt_rooftop_set")
    # rooftop slab (top z=0) + brick parapets with stone coping (far edge + both sides)
    B.box((0, 2.6, -0.3), (18.0, 15.2, 0.6), tile_floor)
    B.box((0, 2.6, -0.68), (18.4, 15.6, 0.16), concrete)
    B.box((0, -5.0, 0.35), (18.0, 0.3, 0.7), brick)
    B.box((0, -5.0, 0.78), (18.36, 0.42, 0.16), concrete)
    for sidex in (-8.85, 8.85):
        B.box((sidex, 2.6, 0.35), (0.3, 15.2, 0.7), brick)
        B.box((sidex, 2.6, 0.78), (0.42, 15.2, 0.16), concrete)
    # stair-head room (left-back) with timber door, slate cap and TV aerial
    B.box((-6.9, -3.5, 1.05), (2.8, 2.6, 2.1), brick)
    B.box((-6.9, -2.15, 0.95), (0.98, 0.1, 1.9), timber)
    B.box((-6.9, -2.10, 1.72), (1.24, 0.12, 0.2), timber)
    B.box((-7.44, -2.08, 0.95), (0.12, 0.12, 1.9), timber)
    B.box((-6.36, -2.08, 0.95), (0.12, 0.12, 1.9), timber)
    B.box((-6.9, -3.4, 2.2), (3.3, 3.1, 0.16), NM["slate"])
    B.box((-7.7, -3.6, 3.0), (0.08, 0.08, 1.5), dark)
    for cz in (3.35, 3.62):
        B.box((-7.7, -3.6, cz), (0.9, 0.06, 0.06), dark)
    # water tank + terracotta pots + crates + small clothesline from pokhara_props.rooftop_kit
    # (origin at (5.7,-3.55), yaw 180 puts the tank at x~7.05,-3.67, matching the old tank bay)
    pokhara_props.rooftop_kit(B, PM, 5.7, -3.55, 0.0, yaw=180, seed=7)
    # clotheslines with washing (poles + lines + hanging clothes), kept left and right of the cast
    def line(A, Bp, sag, nseg, mat_, th=0.05):
        for k in range(nseg):
            t0, t1 = k / nseg, (k + 1) / nseg
            p0 = [A[i] + (Bp[i] - A[i]) * t0 for i in range(3)]
            p1 = [A[i] + (Bp[i] - A[i]) * t1 for i in range(3)]
            p0[2] -= sag * (1 - (2 * t0 - 1) ** 2)
            p1[2] -= sag * (1 - (2 * t1 - 1) ** 2)
            B.box(((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2),
                  (math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + 0.06, th, th), mat_)

    def zline(A, Bp, sag, t):
        return A[2] + (Bp[2] - A[2]) * t - sag * (1 - (2 * t - 1) ** 2)

    # left line: pole A (-8.5,-1.5) -> pole B (-3.5,-4.2)
    A1, B1 = (-8.5, -1.5, 4.5), (-3.5, -4.2, 4.1)
    B.box((-8.5, -1.5, 2.25), (0.13, 0.13, 4.5), timber)
    B.box((-3.5, -4.2, 2.05), (0.13, 0.13, 4.1), timber)
    line(A1, B1, 0.35, 8, dark)
    for t, w, h, cm in ((0.16, 0.6, 0.95, red), (0.30, 0.72, 1.15, NM["white"]), (0.45, 0.55, 0.85, blue),
                        (0.60, 0.7, 1.05, yellow), (0.75, 0.58, 0.9, teal), (0.88, 0.5, 0.8, pink)):
        cx = A1[0] + (B1[0] - A1[0]) * t
        cy = A1[1] + (B1[1] - A1[1]) * t
        cz = zline(A1, B1, 0.35, t) - h * 0.5 - 0.04
        B.box((cx, cy, cz), (w, 0.06, h), cm)
    # right line: pole C (3.7,-4.3) -> pole D (8.6,-1.8)
    A2, B2 = (3.7, -4.3, 4.2), (8.6, -1.8, 4.5)
    B.box((3.7, -4.3, 2.1), (0.13, 0.13, 4.2), timber)
    B.box((8.6, -1.8, 2.25), (0.13, 0.13, 4.5), timber)
    line(A2, B2, 0.32, 8, dark)
    for t, w, h, cm in ((0.18, 0.62, 1.0, orange), (0.36, 0.7, 1.1, NM["white"]), (0.54, 0.56, 0.9, purple),
                        (0.72, 0.62, 0.95, leaf2), (0.86, 0.5, 0.8, NM["sand"])):
        cx = A2[0] + (B2[0] - A2[0]) * t
        cy = A2[1] + (B2[1] - A2[1]) * t
        cz = zline(A2, B2, 0.32, t) - h * 0.5 - 0.04
        B.box((cx, cy, cz), (w, 0.06, h), cm)
    # festoon bulbs across the roof behind the cast (string + 17 bulbs)
    F1, F2 = (-8.6, -2.2, 4.95), (8.6, -2.2, 4.75)
    line(F1, F2, 0.55, 16, dark, 0.04)
    for k in range(17):
        t = k / 16.0
        bx = F1[0] + (F2[0] - F1[0]) * t
        B.box((bx, F1[1] + 0.08, zline(F1, F2, 0.55, t) - 0.13), (0.19, 0.19, 0.22), bulb)
        B.box((bx, F1[1] + 0.08, zline(F1, F2, 0.55, t) - 0.03), (0.09, 0.09, 0.1), dark)
    # potted marigolds along the left parapet + two at right
    for k, px in enumerate((-8.3, -7.5, -4.5, -3.7, -2.9)):
        B.box((px, -4.45, 0.22), (0.44, 0.44, 0.44), terracotta)
        B.cone((px, -4.45, 0.44), 0.34, 0.06, 0.62, leaf2 if k % 2 else leaf, 7, 0.3)
        B.box((px, -4.45, 1.0), (0.26, 0.26, 0.22), marigold)
    for px in (7.5, 8.2):
        B.box((px, -4.45, 0.22), (0.44, 0.44, 0.44), terracotta)
        B.cone((px, -4.45, 0.44), 0.36, 0.06, 0.74, leaf, 7, 0.2)
        B.box((px, -4.45, 1.14), (0.26, 0.26, 0.22), marigold)
    # big potted plant front-left (frame edge at other angles) + plastic table & two chairs front-right
    B.cone((-6.6, 3.4, 0.0), 0.5, 0.42, 0.62, terracotta, 10, 0)
    B.cone((-6.6, 3.4, 0.6), 0.62, 0.1, 1.35, leaf, 8, 0.2)
    B.cone((-6.6, 3.4, 1.3), 0.4, 0.05, 0.7, leaf2, 8, 0.6)
    B.box((5.7, 3.3, 0.72), (1.15, 0.75, 0.08), NM["white"])
    for lx in (5.25, 6.15):
        for ly in (3.0, 3.6):
            B.box((lx, ly, 0.36), (0.07, 0.07, 0.72), dark)
    for cx, cy, cm in ((4.65, 3.75, red), (6.75, 3.05, blue)):
        B.box((cx, cy, 0.45), (0.52, 0.52, 0.07), cm)
        B.box((cx, cy + 0.24 * (1 if cy < 3.3 else 1), 0.75), (0.52, 0.07, 0.56), cm)
        for lx in (-0.2, 0.2):
            for ly in (-0.2, 0.2):
                B.box((cx + lx, cy + ly, 0.22), (0.06, 0.06, 0.44), cm)
    B.box((5.55, 3.25, 0.82), (0.16, 0.16, 0.18), terracotta)      # cup on the table
    B.box((5.9, 3.45, 0.8), (0.3, 0.22, 0.06), yellow)             # plate

    # Flow Devanagari guesthouse sign on the stair-head roof edge (faces the camera)
    B.box((-6.9, -2.12, 2.56), (2.3, 0.12, 0.52), timber)
    pic_plane("prt_sign_guest", (-6.9, -2.03, 2.56), 2.1, 0.44,
              pic_mat("prt_sign_guestm", "flow/27_sign_guest.jpg", 1.1), flip=True)

    # ---- hillside of Nepali roofs stepping down to the lake (only roof tops clear the parapet) ----
    seed = [10]

    def add_house(x, y, w=5.0, d=3.8, floors=2, fh=2.2, kind="newari", wall=None, sign=None, peek=0.85, chimney=False):
        side = max(w, d) + 1.44
        H = 0.32 + floors * fh + 0.38 + 0.34 * side
        zoff = cut(y) + peek - H
        seed[0] += 1
        ghar(B, NM, x, y, w=w, d=d, floors=floors, fh=fh, kind=kind, wall=wall, sign=sign, face=1,
             lit=lit, seed=seed[0], z=zoff, chimney=chimney, detail=(y > -28.0),
             side_windows=(y > -17.0))

    # row A (closest roofs, just beyond the parapet)
    add_house(-6.6, -9.4, 5.0, 3.8, 2, 2.2, "newari", peek=1.3)
    add_house(-0.8, -10.2, 4.8, 3.6, 2, 2.25, "ghar", NM["ochre"], peek=1.35, chimney=True)
    add_house(5.2, -9.4, 5.2, 3.8, 2, 2.2, "newari", peek=1.25)
    # row B
    add_house(-9.8, -15.2, 5.2, 3.8, 2, 2.2, "ghar", NM["white"], peek=1.0, chimney=True)
    add_house(-3.2, -14.6, 5.0, 3.6, 3, 2.05, "newari", peek=1.0)
    add_house(3.4, -15.6, 5.2, 3.8, 2, 2.2, "shop", NM["teal"], sign=NM["red"], peek=1.0)
    add_house(9.8, -14.8, 4.8, 3.6, 2, 2.25, "newari", peek=0.95)
    # row C
    add_house(-11.2, -23.0, 5.4, 4.0, 2, 2.25, "newari", peek=0.85)
    add_house(-4.8, -21.8, 5.2, 3.8, 2, 2.2, "ghar", NM["rose"], peek=0.85, chimney=True)
    add_house(1.6, -22.8, 5.0, 3.8, 3, 2.1, "ghar", NM["ochre"], peek=0.85)
    add_house(8.0, -21.4, 5.2, 3.8, 2, 2.2, "shop", NM["sand"], sign=NM["green"], peek=0.8)
    add_house(13.8, -22.4, 5.0, 3.8, 2, 2.2, "newari", peek=0.8)
    # row D
    add_house(-14.8, -32.0, 5.6, 4.0, 2, 2.25, "ghar", NM["white"], peek=0.65, chimney=True)
    add_house(-7.8, -30.4, 5.4, 4.0, 2, 2.2, "newari", peek=0.65)
    add_house(-1.0, -31.6, 5.4, 4.0, 3, 2.15, "newari", peek=0.65)
    add_house(6.0, -30.6, 5.6, 4.0, 2, 2.25, "ghar", NM["rose"], peek=0.65)
    add_house(12.8, -32.2, 5.4, 4.0, 2, 2.2, "newari", peek=0.6)
    add_house(18.8, -30.8, 5.0, 3.8, 2, 2.2, "ghar", NM["ochre"], peek=0.6)
    # row E
    add_house(-17.0, -44.0, 5.8, 4.0, 2, 2.2, "newari", peek=0.55)
    add_house(-10.0, -41.5, 5.6, 4.0, 2, 2.25, "ghar", NM["sand"], peek=0.55, chimney=True)
    add_house(-3.0, -43.5, 5.6, 4.0, 2, 2.2, "newari", peek=0.55)
    add_house(4.0, -41.8, 5.8, 4.0, 2, 2.25, "ghar", NM["white"], peek=0.55)
    add_house(11.0, -43.8, 5.6, 4.0, 2, 2.2, "newari", peek=0.5)
    add_house(18.0, -41.4, 5.6, 4.0, 2, 2.2, "ghar", NM["rose"], peek=0.5, chimney=True)
    # row F (lowest roofs by the lake)
    add_house(-13.0, -57.0, 6.0, 4.2, 2, 2.25, "newari", peek=0.5)
    add_house(-5.0, -55.5, 6.0, 4.2, 2, 2.2, "ghar", NM["ochre"], peek=0.5)
    add_house(3.0, -57.2, 6.0, 4.2, 2, 2.25, "newari", peek=0.5)
    add_house(11.0, -55.8, 6.0, 4.2, 2, 2.2, "ghar", NM["white"], peek=0.5, chimney=True)
    # far-shore village strip across the lake (tiny, lit at dusk/night)
    hlit = NM["winlit"] if lit else None
    hamlet(B, [NM["white"], NM["ochre"], NM["rose"], NM["sand"]], [NM["slate"], NM["tile"]], hlit, rng,
           -23, 23, -71.5, -2.16, 16, w=(1.7, 2.5), gap=1.0, lit_prob=0.6, face=1)
    B.build()

    # swaying prayer-flag cord between the two back clothesline poles (lifelib sway)
    _flag_cord("prt_flags", (-8.5, -1.5, 4.55), (3.7, -4.3, 4.25), 14, 0.7, flagm, wirem, seed=131)

    # lake-point lights: tiny warm lights on the far shore + faint reflections on the water
    if lit:
        Bl = Batch("prt_far_lights")
        shore = emit_mat("prt_shorelight", "#ffb45a", 2.4)
        refl = emit_mat("prt_shorerefl", "#ff9a48", 0.75)
        for lx in (-15.0, -10.5, -6.0, -2.5, 2.0, 6.5, 10.0, 14.5, 19.0):
            Bl.box((lx, -69.4, -1.45), (0.26, 0.26, 0.26), shore)
            Bl.box((lx, -67.4, -2.14), (0.22, 3.0, 0.03), refl)
        Bl.build()
        Bm = Batch("prt_roof_lights")
        for lx in (-7.8, -3.2, 1.4, 6.0):
            Bm.box((lx, -2.2, 4.5 if abs(lx) > 4 else 4.45), (0.16, 0.16, 0.16), emit_mat("prt_bulbglow", "#ffe2a8", 2.2))
        Bm.build()

    if lit:
        point((-4.5, -2.4, 4.0), "#ffc27a", 26, 0.5)
        point((5.0, -2.4, 4.0), "#ffc27a", 20, 0.5)
    if night:
        lk["haze"] = dict(color="#26365c", start=24.0, scale=55.0, max=0.26)
    if look == "dusk":
        lk["haze"] = dict(color="#e8b592", start=45.0, scale=130.0, max=0.45)
        mote = emit_mat("prt_mote", "#ffe0a8", 1.5)
        Bmo = Batch("prt_motes")
        for i in range(28):
            s = rng.uniform(0.02, 0.04)
            Bmo.box((rng.uniform(-8, 8), rng.uniform(-10, 8), rng.uniform(0.8, 4.6)), (s, s, s), mote)
        Bmo.build()

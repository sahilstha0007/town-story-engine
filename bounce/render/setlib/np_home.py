"""np_home: Nepali house interior + courtyard (aangan) (2026-12-15, see NEPALI_TOWN.md).

Actors centre in the courtyard. North: house with open veranda front (cutaway
upper front) — kitchen west (counter, silauta, gagri by the tap, gas stove,
spice shelf), living east (takhat with cushions, TV console, photo shelf).
Courtyard: tulsi pedestal SE, washing line east, firewood stack west, doko by
the kitchen door. South boundary wall + gate, lane and far houses behind the
default camera (for reverse angles). Look: room.
"""
import math
import os
import random

import bpy

import proplib
import sets as S
from sets import Batch, mat, plane, cutaway

X0, X1 = -15.0, 15.0
Y_BACK, Y_FRONT, H = -16.0, -4.0, 11.0


def _lib(name, x, y, z=0.0, yaw=0.0, scale=1.0):
    r = proplib.build(name)
    r.location = (x, y, z)
    r.rotation_euler = (0, 0, math.radians(yaw))
    r.scale = (scale, scale, scale)
    return r


def build(rng, lk):
    rng = random.Random(53)
    plane("np_home_ground", -170, -170, 170, 170, 0.0,
          S._noise_mat("np_home_yard", "#B8A88F", "#A99577", scale=50.0, rough=0.95, bump=0.25))
    floor = S.concrete_mat("np_home_floor", "#CFC4AE")
    plane("np_home_floor", X0 - 20, Y_BACK - 20, X1 + 20, 16, 0.06, floor)
    lane = S.asphalt_mat("np_home_lane")
    LB = Batch("np_home_lane")
    LB.box((0, 19.5, 0.05), (340, 7, 0.1), lane)
    LB.build()

    wallm = mat("np_home_wall", "#E8DCC2", 0.85)          # limewashed plaster
    lowm = mat("np_home_low", "#B4653A", 0.85)            # ochre lower band
    timber = mat("np_home_timber", "#5C4630", 0.7)
    darkm = mat("np_home_dark", "#2C1D12", 0.75)
    tile = S._noise_mat("np_home_tile", "#7A4A3A", "#8A5A44", scale=80.0, rough=0.9, bump=0.3)

    def wall(name, center, size, p, n):
        B = Batch(name)
        cx, cy = center
        B.box((cx, cy, 1.7), (size[0], size[1], 3.4), lowm)
        B.box((cx, cy, 3.4 + (H - 3.4) / 2), (size[0], size[1], H - 3.4), wallm)
        cutaway(B.build(), p, n)
        return B

    # back + side walls (interior visible from the courtyard/camera side)
    wall("np_home_back", (0, Y_BACK - 0.3), (X1 - X0, 0.6), (0, Y_BACK, 0), (0, 1, 0))
    wall("np_home_left", (X0 - 0.3, (Y_BACK + Y_FRONT) / 2), (0.6, Y_FRONT - Y_BACK), (X0, -10, 0), (1, 0, 0))
    wall("np_home_right", (X1 + 0.3, (Y_BACK + Y_FRONT) / 2), (0.6, Y_FRONT - Y_BACK), (X1, -10, 0), (-1, 0, 0))

    # low front wall (always visible) + pillars/upper front (cutaway) + roof
    F = Batch("np_home_frontlow")
    F.box((-9.5, Y_FRONT, 1.55), (11, 0.55, 3.1), wallm)
    F.box((9.5, Y_FRONT, 1.55), (11, 0.55, 3.1), wallm)
    F.box((-9.5, Y_FRONT, 3.55), (11, 0.65, 0.9), lowm)
    F.box((9.5, Y_FRONT, 3.55), (11, 0.65, 0.9), lowm)
    F.build()
    # sitcom cutaway: from the courtyard the low front wall hides so interiors read behind courtyard actors
    cutaway([o for o in bpy.context.scene.objects if o.name.startswith("np_home_frontlow")],
            (0, Y_FRONT, 2), (0, -1, 0))
    U = Batch("np_home_frontup")
    for px in (-14, -5, 5, 14):
        U.box((px, Y_FRONT, 7.2), (0.55, 0.55, 7.2), timber)
    U.box((0, Y_FRONT, 10.2), (X1 - X0, 0.55, 1.6), wallm)
    U.build()
    cutaway([o for o in bpy.context.scene.objects if o.name.startswith("np_home_frontup")],
            (0, Y_FRONT, 6), (0, -1, 0))

    R = Batch("np_home_roof")
    R.box((0, (Y_BACK + Y_FRONT) / 2 - 0.5, H + 0.9), (X1 - X0 + 2.5, (Y_FRONT - Y_BACK) + 3.5, 0.55), tile)
    R.cone((11.5, -12, H + 1.15), 1.9, 1.9, 2.6, mat("np_home_tank", "#17181C", 0.45), sides=14)
    R.build()
    cutaway([o for o in bpy.context.scene.objects if o.name.startswith("np_home_roof")],
            (0, -9, H), (0, 0, -1))

    # ---- kitchen (west interior): counter along west wall, silauta, stove, spice shelf
    K = Batch("np_kitchen")
    K.box((-12.6, -9.5, 1.55), (4.2, 10.5, 3.1), mat("np_counter", "#8D8578", 0.8))
    K.box((-12.6, -9.5, 3.25), (4.6, 11.3, 0.3), mat("np_countertop", "#C7CED6", 0.35))
    K.box((-13.8, -14.2, 5.4), (1.9, 0.5, 4.6), timber)                    # shelf on back wall
    spice = ("#B91C1C", "#E4572E", "#F2C230", "#7A4A21", "#2E9E4F", "#F5E9D0")
    for i in range(6):
        K.cone((-14.4 + i * 0.55, -14.05, 5.75), 0.24, 0.20, 0.85, mat("np_spice%d" % i, spice[i], 0.6), sides=8)
    for i in range(3):                                                     # aluminium pots on counter
        K.cone((-12.6, -6.2 + i * 1.5, 3.4), 0.75, 0.62, 1.0, mat("np_pot", "#C7CED6", 0.3), sides=12)
        K.cone((-12.6, -6.2 + i * 1.5, 4.4), 0.62, 0.30, 0.35, mat("np_potlid", "#AEB8C2", 0.35), sides=12)
    K.build()
    _lib("silauta", -12.4, -11.6, 3.4, yaw=90)
    _lib("gagri", -11.2, -13.6, 0)
    _lib("gagri", -12.9, -12.4, 0, yaw=70)
    _lib("doko", -10.4, -5.6, 0, yaw=210, scale=0.95)

    # tap on west wall above the gagri corner
    TP = Batch("np_tap")
    TP.box((X0 + 0.55, -13.8, 3.4), (0.4, 0.4, 4.4), mat("np_pipe", "#5B7C8C", 0.4))
    TP.box((X0 + 1.2, -13.8, 5.45), (1.3, 0.32, 0.32), mat("np_pipe2", "#5B7C8C", 0.4))
    TP.cone((-11.6, -13.8, 0), 0.95, 1.15, 1.5, mat("np_bucket", "#2563EB", 0.5), sides=12)
    TP.build()

    # ---- living (east interior): takhat, cushions, table, TV console, photo shelf
    L = Batch("np_living")
    L.box((10.5, -11.5, 0.9), (7.5, 4.6, 1.8), timber)                     # takhat platform
    cush = ("#A61C24", "#0E7C7B", "#F2C230")
    for i, dx in enumerate((-2.4, 0.0, 2.4)):
        L.box((10.5 + dx, -12.6, 2.25), (2.1, 1.1, 0.9), mat("np_cush%d" % i, cush[i], 0.7))
    L.box((10.5, -9.2, 1.3), (3.4, 1.8, 0.25), mat("np_ltable", "#8B5A2B", 0.6))
    for (dx, dy) in ((-1.5, -0.7), (1.5, -0.7), (-1.5, 0.7), (1.5, 0.7)):
        L.box((10.5 + dx, -9.2 + dy, 0.6), (0.22, 0.22, 1.2), timber)
    L.build()
    _lib("console", 12.8, -14.6, 0, yaw=-90)
    _lib("shelf_photo", 8.5, -15.35, 7.4, yaw=0)
    _lib("plastic_chair_red", 13.4, -7.8, 0, yaw=215)

    # marigold garland over the front doorway gap
    MG = Batch("np_garland")
    mg = mat("np_mg", "#F39C12", 0.7)
    mg2 = mat("np_mg2", "#F2C230", 0.7)
    for i in range(9):
        x = -3.6 + i * 0.9
        MG.box((x, Y_FRONT + 0.45, 6.6 - abs(i - 4) * 0.28), (0.42, 0.35, 0.42), mg if i % 2 else mg2)
    MG.build()

    # ---- courtyard: tulsi pedestal SE, washing line east, firewood west
    C = Batch("np_court")
    C.box((11, 8, 1.2), (2.6, 2.6, 2.4), S._brick_mat("np_tulsi_brick", "#9E3B2E", "#8A3226", mortar="#CBB9A6", scale=2.0))
    C.cone((11, 8, 2.4), 0.95, 0.65, 1.3, mat("np_tulsi_pot", "#B4653A", 0.8), sides=10)
    C.cone((11, 8, 3.5), 1.15, 0.25, 2.0, mat("np_tulsi_leaf", "#2E7A34", 0.85), sides=9)
    for i in range(6):
        a = math.radians(i * 60)
        C.box((11 + 0.85 * math.cos(a), 8 + 0.85 * math.sin(a), 3.15), (0.3, 0.3, 0.3), mg if i % 2 else mg2)
    for py in (1.5, 10.5):                                                 # washing-line poles
        C.box((13.8, py, 3.8), (0.3, 0.3, 7.6), timber)
    C.box((13.8, 6.0, 7.4), (0.09, 9.4, 0.09), darkm)
    cloth = ("#E4572E", "#2563EB", "#F2C230", "#F5E9D0")
    for i, yy in enumerate((3.0, 5.2, 7.4, 9.4)):
        C.box((13.8, yy, 6.2), (0.10, 1.7, 2.5), mat("np_cloth%d" % i, cloth[i], 0.85))
    for lvl in range(3):                                                   # firewood stack west
        for i in range(4 - (lvl == 2)):
            C.box((-13.4 + (i % 2) * 0.15, 4.5 + i * 1.15 + lvl * 0.1, 0.55 + lvl * 0.95),
                  (2.6, 0.85, 0.8), mat("np_log", "#7A5230", 0.9), yaw=rng.uniform(-6, 6))
    C.build()
    _lib("gagri", 12.6, 11.2, 0, yaw=120)

    # ---- south boundary wall + OPEN gateway (wide centre gap so default cameras never block) + far houses
    BND = Batch("np_boundary")
    BND.box((-11.5, 15, 1.0), (17, 0.6, 2.0), wallm)
    BND.box((11.5, 15, 1.0), (17, 0.6, 2.0), wallm)
    for gx in (-7.2, 7.2):
        BND.box((gx, 15, 1.7), (0.9, 0.9, 3.4), lowm)
        BND.cone((gx, 15, 3.4), 1.15, 0.0, 1.1, tile, sides=4, rot=math.radians(45))
    BND.box((7.6, 13.4, 1.45), (0.18, 3.4, 2.7), timber, yaw=18)             # gate leaf swung open inward
    BND.box((0, 15.5, 0.16), (13.5, 2.6, 0.24), mat("np_gatepath", "#CBB98F", 0.95))
    BND.build()
    FAR = Batch("np_farhouses")
    for (hx, hw, hh) in ((-26, 18, 13), (2, 20, 16), (28, 17, 12)):
        FAR.box((hx, 34, hh / 2), (hw, 10, hh), wallm)
        FAR.box((hx, 34, hh + 0.8), (hw + 1.5, 11.5, 1.6), tile)
        for wx in (-hw * 0.28, hw * 0.28):
            FAR.box((hx + wx, 28.9, hh * 0.55), (2.2, 0.3, 3.0), darkm)
    FAR.build()

    S.point((0, -9, 9.5), "#FFE9C4", 500.0, 0.6)
    S.point((-11, -10, 6.5), "#FFF1DC", 200.0, 0.8)

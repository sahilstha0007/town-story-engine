"""np_village: hill village with terraces (2026-12-15, see NEPALI_TOWN.md).

Actors centre on a flat beaten-earth courtyard. North upslope backdrop: stone
slate-roof houses and a mud-brick ochre/whitewash house with tin roof on rising
terrace bands (one flooded reflective), snow peaks far behind. East: stream
with a water-mill house and paddle wheel, suspension bridge across the gorge
with prayer flags. Props: doko, gagri, firewood, drying maize under the eaves.
Look: day.
"""
import math
import os
import random

import bpy

import proplib
import sets as S
from sets import Batch, mat, plane

FLAG_COLS = ("#2E6FD8", "#F4F1E8", "#D6493B", "#2E9E4F", "#F2C230")


def _lib(name, x, y, z=0.0, yaw=0.0, scale=1.0):
    r = proplib.build(name)
    r.location = (x, y, z)
    r.rotation_euler = (0, 0, math.radians(yaw))
    r.scale = (scale, scale, scale)
    return r


def _roof(cx, cy, base_z, w, d, rise, roofm, pitch_deg):
    pitch = math.radians(pitch_deg)
    slab = d / 2 / math.cos(pitch) + 1.0
    for side in (-1, 1):
        r = S.box("np_vroof", (cx, cy + side * (d / 4 + 0.15), base_z + rise / 2 + 0.3), (w + 1.2, slab, 0.5), roofm, bevel=0)
        r.rotation_euler[0] = -side * pitch


def _vhouse(B, cx, cy, bz, w, h, d, wallm, loftm, dark, roofm, pitch, maize=False, name="np_vhouse"):
    if loftm is not None:
        B.box((cx, cy, bz + h * 0.28), (w, d, h * 0.56), wallm)
        B.box((cx, cy, bz + h * 0.56 + h * 0.22), (w, d, h * 0.44), loftm)
    else:
        B.box((cx, cy, bz + h / 2), (w, d, h), wallm)
    front = cy + d / 2
    B.box((cx - w * 0.2, front + 0.2, bz + 3.2), (2.8, 0.35, 6.2), dark)          # door
    B.box((cx + w * 0.24, front + 0.2, bz + h * 0.62), (2.2, 0.35, 2.6), dark)    # window
    B.box((cx + w * 0.24, front + 0.42, bz + h * 0.62), (0.16, 0.1, 2.6), wallm)
    B.box((cx - w * 0.32, front + 0.2, bz + h * 0.62), (1.9, 0.35, 2.3), dark)
    if maize:                                                                  # drying maize under the eaves
        corn = mat("np_maize", "#F2C230", 0.7)
        for i in range(9):
            B.box((cx - w * 0.42 + i * (w * 0.84 / 8), front + 0.55, bz + h - 1.15), (0.5, 0.45, 1.5), corn)
    _roof(cx, cy, bz + h, w, d, d / 2 * math.tan(math.radians(pitch)), roofm, pitch)


def _seg3d(name, p0, p1, thick, material):
    from mathutils import Vector
    d = Vector(p1) - Vector(p0)
    ob = S.box(name, tuple((Vector(p0) + Vector(p1)) / 2), (d.length + 0.1, thick, thick), material, bevel=0)
    ob.rotation_euler = d.normalized().to_track_quat("X", "Z").to_euler()
    return ob


def _flag_string(B, p0, p1, sag=1.8, n=12):
    dark = mat("np_vwire", "#23262B", 0.6)
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
                    p0[2] + (p1[2] - p0[2]) * t - sag * 4 * t * (1 - t)))
    yaw = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    for i in range(n):
        (x0, y0, z0), (x1, y1, z1) = pts[i], pts[i + 1]
        _seg3d("np_vwire_seg", (x0, y0, z0), (x1, y1, z1), 0.07, dark)
        B.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - 0.55), (1.15, 0.06, 0.85),
              mat("np_vflag%d" % (i % 5), FLAG_COLS[i % 5], 0.75), yaw=yaw)


def build(rng, lk):
    rng = random.Random(67)
    plane("np_v_ground", -400, -400, 400, 400, 0.0, S.grass_mat("np_v_grass"))

    stone = S._noise_mat("np_v_stone", "#8D8578", "#7A7264", scale=26.0, rough=0.92, bump=0.35)
    slate = S._noise_mat("np_v_slate", "#4E5560", "#5E6773", scale=55.0, rough=0.85, bump=0.3)
    ochre = mat("np_v_ochre", "#B4653A", 0.85)
    whitew = mat("np_v_white", "#F2EDE4", 0.85)
    tin = S._noise_mat("np_v_tin", "#9AA7B4", "#8A97A5", scale=60.0, rough=0.55, bump=0.15)
    dark = mat("np_v_dark", "#2C1D12", 0.75)
    riser = mat("np_v_riser", "#8D8578", 0.92)
    terrace_g = mat("np_v_terrace", "#5CA653", 0.9)
    flooded = mat("np_v_flooded", "#7FB8A8", 0.08)

    # ---- rising terrace bands north (backdrop), houses sit on the first two
    T = Batch("np_v_terraces")
    band_tops = []
    for i in range(4):
        top_z = 2.2 + i * 2.2
        y = -34 - i * 16
        T.box((0, y, top_z / 2 - 0.5), (260, 17, top_z), riser)
        T.box((0, y, top_z + 0.12), (260, 17.4, 0.5), flooded if i == 1 else terrace_g)
        band_tops.append((y, top_z + 0.37))
        # crop rows: little green cones on the band top
        crop = mat("np_v_crop", "#3E7A34", 0.85)
        for gx in range(-70, 76, 8):
            if abs(gx) < 26 and i < 2:
                continue                      # keep the house fronts clear
            T.cone((gx + rng.uniform(-1, 1), y + rng.uniform(-4, 4), top_z + 0.37), 0.55, 0.12, 1.25, crop, sides=6)
    T.build()

    # snow peaks + ridge silhouettes far north
    FAR = Batch("np_v_peaks")
    snow = mat("np_v_snow", "#F4F8FB", 0.7)
    ridge = mat("np_v_ridge", "#5B7A8C", 0.9)
    for (px, pr, ph) in ((-120, 52, 46), (-45, 62, 58), (35, 55, 50), (115, 46, 42)):
        FAR.cone((px, -185, 0), pr, pr * 0.22, ph, snow, sides=7)
    for (px, pr, ph) in ((-80, 40, 26), (5, 48, 32), (85, 42, 28)):
        FAR.cone((px, -120, 0), pr, pr * 0.3, ph, ridge, sides=7)
    FAR.build()

    # ---- houses
    H = Batch("np_v_houses")
    _vhouse(H, -17, -27, 2.2, 15, 11, 10, stone, None, dark, slate, 38)
    _vhouse(H, 1, -29, 2.2, 17, 12, 11, ochre, whitew, dark, tin, 24, maize=True)
    _vhouse(H, 19, -27, 2.2, 13, 10, 10, stone, None, dark, slate, 36)
    _vhouse(H, -8, -43, 4.4 + 1.0, 13, 10, 10, stone, None, dark, slate, 38)
    _vhouse(H, 13, -44, 5.4, 12, 9, 10, ochre, whitew, dark, tin, 24)
    H.build()

    # ---- centre courtyard + paths
    C = Batch("np_v_court")
    C.cone((0, 0, 0), 11, 11, 0.35, mat("np_v_earth", "#B8A88F", 0.95), sides=16)
    path = mat("np_v_path", "#CBB98F", 0.95)
    C.box((1, -14, 0.14), (3.2, 17, 0.28), path)
    C.box((10, -8, 0.14), (17, 3.0, 0.28), path, yaw=32)
    C.build()

    # ---- stream + water mill east
    ST = Batch("np_v_stream")
    ST.box((26, 2, 0.10), (7, 60, 0.2), mat("np_v_streamwater", "#3E7CB1", 0.08))
    ST.box((19.5, 6, 2.6), (6.5, 5, 5.2), stone)                              # mill house
    ST.box((19.5, 6, 5.6), (7.5, 6, 1.6), slate)
    ST.build()
    # paddle wheel: paddles around an axle on the mill's east face (individual boxes)
    axle = S.box("np_v_axle", (23.2, 6, 2.4), (0.5, 3.4, 0.5), dark, bevel=0)
    for i in range(8):
        a = math.radians(i * 45)
        p = S.box("np_v_paddle", (23.2, 6 + 1.55 * math.cos(a), 2.4 + 1.55 * math.sin(a)),
                  (0.28, 1.5, 0.85), mat("np_v_paddlewood", "#7A5230", 0.85), bevel=0.03)
        p.rotation_euler = (a, 0, 0)

    # ---- suspension bridge east across the stream/gorge line
    BR = Batch("np_v_bridge")
    t1, t2 = (27, -13), (49, -21)
    BR.box((t1[0], t1[1], 6.5), (1.6, 1.6, 13), stone)
    BR.box((t2[0], t2[1], 6.5), (1.6, 1.6, 13), stone)
    deck_yaw = math.degrees(math.atan2(t2[1] - t1[1], t2[0] - t1[0]))
    deck_len = math.hypot(t2[0] - t1[0], t2[1] - t1[1]) + 4
    BR.box(((t1[0] + t2[0]) / 2, (t1[1] + t2[1]) / 2, 3.4), (deck_len, 3.2, 0.5),
           mat("np_v_deck", "#8B6A38", 0.85), yaw=deck_yaw)
    BR.build()
    CB = Batch("np_v_cables")
    for (dy_off, dz) in ((-1.5, 12.6), (1.5, 12.6)):
        p0 = (t1[0], t1[1] + dy_off, dz)
        p1 = (t2[0], t2[1] + dy_off, dz)
        n = 12
        pts = []
        for i in range(n + 1):
            t = i / n
            pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
                        p0[2] + (p1[2] - p0[2]) * t - 3.2 * 4 * t * (1 - t)))
        for i in range(n):
            (x0, y0, z0), (x1, y1, z1) = pts[i], pts[i + 1]
            _seg3d("np_v_cable_seg", (x0, y0, z0), (x1, y1, z1), 0.16, mat("np_v_cable", "#23262B", 0.5))
            if i % 2 == 0:
                zm = (z0 + z1) / 2
                hlen = max(0.4, zm - 3.65)
                CB.box(((x0 + x1) / 2, (y0 + y1) / 2, 3.65 + hlen / 2),
                       (0.10, 0.10, hlen), mat("np_v_hanger", "#23262B", 0.5))
    CB.build()
    FG = Batch("np_v_flags")
    _flag_string(FG, (t1[0], t1[1], 12.6), (8, -26, 13.5), sag=2.4, n=13)
    _flag_string(FG, (t2[0], t2[1], 12.6), (19, -25, 13.0), sag=2.2, n=12)
    FG.build()

    # ---- dressing: trees, firewood, props
    TR = Batch("np_v_trees")
    leaf, trunk = mat("np_v_leaf", "#3E7A34", 0.85), mat("np_v_trunk", "#6B4A2F", 0.9)
    for (x, y, s) in ((-26, -12, 1.5), (24, -34, 1.3), (-32, 4, 1.4), (30, 10, 1.2), (-20, -38, 1.2)):
        S.lowpoly_pine(TR, x, y, s, leaf, trunk, rot=rng.uniform(0, 1))
    TR.cone((-13, 3, 0), 0.75, 0.45, 5.5, trunk, sides=8)                   # broad tree west of courtyard
    TR.cone((-13, 3, 5.0), 5.2, 2.6, 2.8, leaf, sides=10)
    TR.cone((-13, 3, 7.2), 3.2, 0.5, 2.4, leaf, sides=10)
    for lvl in range(3):
        for i in range(3):
            TR.box((-8.5, 7.5 + i * 1.1 + lvl * 0.08, 0.55 + lvl * 0.95), (2.8, 0.85, 0.8),
                   mat("np_v_log", "#7A5230", 0.9), yaw=rng.uniform(-5, 5))
    TR.build()
    _lib("doko", 7.5, -6.5, 0.35, yaw=160)
    _lib("gagri", -5.5, -22.5, 2.2)
    _lib("gagri", -3.8, -21.8, 2.2, yaw=80)
    _lib("bike", 12, 10, 0, yaw=115)

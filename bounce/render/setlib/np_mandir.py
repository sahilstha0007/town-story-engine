"""np_mandir: Nepali temple courtyard (2026-12-15, see NEPALI_TOWN.md).

Stone-paved courtyard, actors centre. North: pagoda temple on a stepped
platform (timber door, torana marigolds, diya lamp niches with flames, gold
gajur finial), entrance torana with hanging bells, stone guardian lions.
Sides: mini shrines, a bell-frame pavilion, offering stall. East: lotus pond.
Big pipal west, prayer flags temple-to-torana. Look: day.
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


def _seg3d(name, p0, p1, thick, material):
    from mathutils import Vector
    d = Vector(p1) - Vector(p0)
    ob = S.box(name, tuple((Vector(p0) + Vector(p1)) / 2), (d.length + 0.1, thick, thick), material, bevel=0)
    ob.rotation_euler = d.normalized().to_track_quat("X", "Z").to_euler()
    return ob


def _flag_string(B, p0, p1, sag=1.8, n=12, cols=FLAG_COLS):
    dark = mat("np_mwire", "#23262B", 0.6)
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
                    p0[2] + (p1[2] - p0[2]) * t - sag * 4 * t * (1 - t)))
    yaw = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    for i in range(n):
        (x0, y0, z0), (x1, y1, z1) = pts[i], pts[i + 1]
        _seg3d("np_mwire_seg", (x0, y0, z0), (x1, y1, z1), 0.07, dark)
        B.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - 0.55), (1.15, 0.06, 0.85),
              mat("np_mflag%d" % (i % 5), cols[i % 5], 0.75), yaw=yaw)


def _bell(B, x, y, ztop, s=1.0, gold=None):
    """Hanging temple bell: cone body (wide bottom) + crown loop, top at ztop."""
    gold = gold or mat("np_mgold", "#C9971F", 0.35)
    B.cone((x, y, ztop - 1.05 * s), 0.62 * s, 0.30 * s, 1.0 * s, gold, sides=12)
    B.box((x, y, ztop + 0.05), (0.16 * s, 0.16 * s, 0.35 * s), gold)


def _garland(B, x0, x1, y, z, sag=0.9, n=11):
    mg = mat("np_mmarigold", "#F39C12", 0.7)
    mg2 = mat("np_mmarigold2", "#F2C230", 0.7)
    for i in range(n):
        t = i / (n - 1)
        B.box((x0 + (x1 - x0) * t, y, z - sag * 4 * t * (1 - t)), (0.42, 0.35, 0.42), mg if i % 2 else mg2)


def build(rng, lk):
    rng = random.Random(79)
    plane("np_m_ground", -200, -200, 200, 200, 0.0,
          S._noise_mat("np_m_paving", "#B3A48C", "#A4937A", scale=55.0, rough=0.95, bump=0.2))
    brick = S._brick_mat("np_m_brick", "#9E3B2E", "#8A3226", mortar="#CBB9A6", scale=1.5)
    stone = S._noise_mat("np_m_stone", "#8D8578", "#7A7264", scale=28.0, rough=0.9, bump=0.3)
    tile = S._noise_mat("np_m_tile", "#6E4A38", "#7D5741", scale=80.0, rough=0.9, bump=0.3)
    timber = mat("np_m_timber", "#4A2E1B", 0.65)
    dark = mat("np_m_darkwood", "#2C1D12", 0.75)
    whitew = mat("np_m_white", "#EFE6D2", 0.85)
    gold = mat("np_m_gold", "#D9A62E", 0.3)
    flame = mat("np_m_flame", "#FF9A3C", 0.4, emit=2.2)

    # ---- stepped temple platform + main pagoda temple (north)
    T = Batch("np_m_temple")
    for i, (w, zz, hh) in enumerate(((30, 0.7, 1.4), (26, 2.1, 1.4), (22, 3.5, 1.4))):
        T.box((0, -27, zz), (w, 17, hh), stone if i < 2 else brick)
    T.box((0, -29, 8.2), (15, 12, 8), brick)                                   # sanctum lower
    T.box((0, -29, 12.6), (16.5, 13.5, 0.9), timber)
    front = -29 + 6
    T.box((0, front + 0.25, 7.6), (4.2, 0.5, 7.0), timber)                     # carved door frame
    T.box((0, front + 0.45, 7.6), (3.2, 0.3, 6.2), dark)
    T.box((0, front + 0.55, 7.6), (0.18, 0.14, 6.2), gold)                     # door centre strip
    for sx in (-1, 1):
        T.box((sx * 5.2, front + 0.25, 8.6), (2.6, 0.45, 3.4), timber)         # lattice windows
        T.box((sx * 5.2, front + 0.48, 8.6), (1.9, 0.18, 2.7), dark)
        for dx in (-0.6, 0, 0.6):
            T.box((sx * 5.2 + dx, front + 0.60, 8.6), (0.15, 0.10, 2.7), timber)
    # tiered pagoda roofs + gajur
    T.cone((0, -29, 12.9), 10.5, 4.6, 3.4, tile, sides=4, rot=math.radians(45))
    T.box((0, -29, 15.6), (9, 9, 2.2), brick)
    T.cone((0, -29, 16.6), 7.4, 3.2, 2.8, tile, sides=4, rot=math.radians(45))
    T.box((0, -29, 18.8), (6, 6, 1.8), brick)
    T.cone((0, -29, 19.6), 4.8, 1.4, 2.4, tile, sides=4, rot=math.radians(45))
    T.cone((0, -29, 22.0), 0.5, 0.0, 3.2, gold, sides=8)
    # diya lamp niches along the platform front edge (dark niche + flame)
    for i in range(9):
        x = -10 + i * 2.5
        T.box((x, -18.9, 3.1), (1.3, 0.5, 1.7), dark)
        T.box((x, -18.55, 2.75), (0.55, 0.3, 0.75), flame)
    T.build()
    G = Batch("np_m_garlands")
    _garland(G, -3.2, 3.2, front + 1.15, 11.9, sag=1.1, n=13)
    _garland(G, -12, -7, -18.2, 8.4, sag=0.7, n=7)
    _garland(G, 7, 12, -18.2, 8.4, sag=0.7, n=7)
    G.build()

    # ---- entrance torana with hanging bells (mid-court)
    E = Batch("np_m_torana")
    for sx in (-1, 1):
        E.box((sx * 5.5, -13, 3.6), (1.3, 1.3, 7.2), stone)
        E.box((sx * 5.5, -13, 7.6), (1.9, 1.9, 0.8), brick)
    E.box((0, -13, 8.6), (13.5, 1.1, 1.1), timber)
    E.box((0, -13, 9.7), (12, 0.9, 1.0), brick)
    E.cone((0, -13, 10.2), 5.5, 0.8, 1.6, tile, sides=4, rot=math.radians(45))
    for bx in (-3.6, 0, 3.6):
        _bell(E, bx, -13, 8.0, s=0.85, gold=gold)
    E.build()

    # ---- stone guardian lions flanking the platform steps
    LN = Batch("np_m_lions")
    for sx in (-1, 1):
        x, y = sx * 8.5, -16.5
        LN.box((x, y, 1.1), (2.6, 3.2, 2.2), stone)                            # plinth
        LN.box((x, y - 0.2, 3.3), (2.0, 2.6, 2.2), stone)                      # seated body
        LN.box((x, y + 0.5, 5.1), (2.2, 1.6, 1.7), stone)                      # head
        LN.box((x, y + 0.45, 5.0), (2.7, 1.1, 2.2), stone)                     # mane block
        LN.box((x, y + 1.45, 4.7), (1.5, 0.5, 0.9), stone)                     # muzzle
        for lx in (-0.75, 0.75):
            LN.box((x + lx, y + 1.5, 2.6), (0.55, 0.6, 1.6), stone)            # front legs
    LN.build()

    # ---- mini shrines row (west + east edges)
    SH = Batch("np_m_shrines")
    for (sx_, sy_) in ((-17, -20), (-17, -9), (17, -20), (17, -9)):
        SH.box((sx_, sy_, 2.2), (5.5, 5, 4.4), brick)
        SH.box((sx_, sy_ + (2.6 if sy_ < -14 else 2.6), 2.2), (2.0, 0.4, 3.2), dark)
        SH.cone((sx_, sy_, 4.4), 4.4, 1.2, 2.6, tile, sides=4, rot=math.radians(45))
        SH.cone((sx_, sy_, 7.0), 0.35, 0.0, 1.6, gold, sides=8)
        SH.box((sx_, sy_ + 2.9, 1.1), (1.6, 0.9, 2.2), stone)                  # shrine step facing court (+y side)
    SH.build()

    # ---- bell-frame pavilion (west) with a big bell
    BF = Batch("np_m_bellframe")
    for (dx, dy) in ((-2.6, -2.6), (2.6, -2.6), (-2.6, 2.6), (2.6, 2.6)):
        BF.box((-15 + dx, 2 + dy, 3.4), (0.55, 0.55, 6.8), timber)
    BF.box((-15, 2, 7.0), (7.2, 7.2, 0.5), timber)
    BF.cone((-15, 2, 7.25), 5.2, 1.0, 1.8, tile, sides=4, rot=math.radians(45))
    BF.build()
    BB = Batch("np_m_bigbell")
    _bell(BB, -15, 2, 6.9, s=1.9, gold=gold)
    BB.box((-15, 2, 7.05), (0.3, 0.3, 0.7), timber)
    BB.build()

    # ---- lotus pond (east-south) + offering stall (east edge) + pipal west
    PD = Batch("np_m_pond")
    PD.box((16, 7, 0.55), (13, 9, 1.1), stone)
    PD.box((16, 7, 1.02), (11.4, 7.4, 0.3), mat("np_m_pondwater", "#3E7CB1", 0.08))
    for (lx, ly) in ((13, 5), (18, 8), (15, 9.5), (20, 5.5)):
        PD.cone((lx, ly, 1.12), 0.95, 0.75, 0.22, mat("np_m_lotusleaf", "#2E7A34", 0.8), sides=9)
    PD.cone((18, 8, 1.3), 0.4, 0.12, 0.6, mat("np_m_lotus", "#F2A0C0", 0.7), sides=8)
    PD.box((16, -1.5, 2.4), (5.5, 1.6, 3.0), timber)                           # offering stall counter
    PD.build()
    _lib("momo_steamer", 14.8, -1.5, 3.9, scale=0.8)
    _lib("kettle", 17.4, -1.5, 3.9, scale=0.85)

    TR = Batch("np_m_pipal")
    TR.cone((-19, 0, 0), 3.4, 2.6, 1.7, brick, sides=10)
    TR.cone((-19, 0, 1.5), 0.9, 0.55, 7.0, mat("np_m_bark", "#6B4A2F", 0.9), sides=8)
    leaf = mat("np_m_leaf", "#3E7A34", 0.85)
    leaf2 = mat("np_m_leaf2", "#4C8F3E", 0.85)
    TR.cone((-19, 0, 7.8), 7.2, 4.0, 3.4, leaf, sides=10)
    TR.cone((-19, 0, 10.4), 4.6, 0.8, 3.2, leaf2, sides=10)
    TR.build()

    FL = Batch("np_m_flags")
    _flag_string(FL, (0, -29, 24.5), (-5.5, -13, 11.5), sag=2.4, n=13)
    _flag_string(FL, (0, -29, 24.5), (5.5, -13, 11.5), sag=2.4, n=13)
    _flag_string(FL, (0, -29, 24.5), (-15, 2, 9.2), sag=2.8, n=14)
    FL.build()
    S.point((0, -22, 9), "#FFD9A0", 350.0, 0.6)

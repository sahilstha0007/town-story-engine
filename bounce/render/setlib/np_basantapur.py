"""np_basantapur: Basantapur Durbar Square, Kathmandu (2026-12-15, see NEPALI_TOWN.md).

Brick-paved square, actors centre. North backdrop: tiered Taleju-style temple
centre, Kasthamandap timber pavilion west (pillar rows, wide triple roofs),
Kumari Ghar east (red brick, carved-window rows, basantapur sign). Bronze
statue column, pipal, pigeon flock, fruit cart + tea stall at the edges,
prayer flags overhead. Look: day.
"""
import math
import os
import random

import bpy

import proplib
import sets as S
from sets import Batch, mat, plane

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SIGN_DIR = os.path.join(ROOT, "assets", "signs")
FLAG_COLS = ("#2E6FD8", "#F4F1E8", "#D6493B", "#2E9E4F", "#F2C230")


def _lib(name, x, y, z=0.0, yaw=0.0, scale=1.0):
    r = proplib.build(name)
    r.location = (x, y, z)
    r.rotation_euler = (0, 0, math.radians(yaw))
    r.scale = (scale, scale, scale)
    return r


def _sign(name, tex, loc, w, h, yaw=0.0):
    m = bpy.data.materials.new("np_sign_" + name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.55
    ti = m.node_tree.nodes.new("ShaderNodeTexImage")
    ti.image = bpy.data.images.load(os.path.join(SIGN_DIR, tex), check_existing=True)
    m.node_tree.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
    cx, cy, cz = loc
    S.box("np_signback_" + name, (cx, cy - 0.09, cz), (w + 0.25, 0.16, h + 0.25),
          mat("np_signback", "#4A3220", 0.7), yaw=yaw, bevel=0.03)
    me = bpy.data.meshes.new("np_sign_" + name)
    hw, hh = w / 2, h / 2
    me.from_pydata([(-hw, 0, -hh), (-hw, 0, hh), (hw, 0, hh), (hw, 0, -hh)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="uv")
    for loop in me.loops:
        vert = me.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = ((hw - vert.x) / w, (vert.z + hh) / h)
    me.materials.append(m)
    ob = S._link(bpy.data.objects.new("np_sign_" + name, me))
    ob.location = loc
    ob.rotation_euler = (0, 0, math.radians(yaw))
    return ob


def _seg3d(name, p0, p1, thick, material):
    from mathutils import Vector
    d = Vector(p1) - Vector(p0)
    ob = S.box(name, tuple((Vector(p0) + Vector(p1)) / 2), (d.length + 0.1, thick, thick), material, bevel=0)
    ob.rotation_euler = d.normalized().to_track_quat("X", "Z").to_euler()
    return ob


def _flag_string(B, p0, p1, sag=1.8, n=12):
    dark = mat("np_bwire", "#23262B", 0.6)
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
                    p0[2] + (p1[2] - p0[2]) * t - sag * 4 * t * (1 - t)))
    yaw = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    for i in range(n):
        (x0, y0, z0), (x1, y1, z1) = pts[i], pts[i + 1]
        _seg3d("np_bwire_seg", (x0, y0, z0), (x1, y1, z1), 0.07, dark)
        B.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - 0.55), (1.15, 0.06, 0.85),
              mat("np_bflag%d" % (i % 5), FLAG_COLS[i % 5], 0.75), yaw=yaw)


def _tiered_roofs(B, cx, cy, z0, w0, tiers, tile, gold):
    w = w0
    z = z0
    for t in range(tiers):
        B.cone((cx, cy, z), w * 0.72, w * 0.30, 2.6, tile, sides=4, rot=math.radians(45))
        z += 3.6
        w *= 0.74
        if t < tiers - 1:
            B.box((cx, cy, z - 1.2), (w * 1.15, w * 1.15, 1.6), mat("np_bwall", "#E8DCC2", 0.85))
    B.cone((cx, cy, z - 0.4), 0.55, 0.0, 2.8, gold, sides=8)


def build(rng, lk):
    rng = random.Random(71)
    plane("np_b_ground", -220, -220, 220, 220, 0.0,
          S._noise_mat("np_b_paving", "#A9765A", "#9A6A50", scale=70.0, rough=0.95, bump=0.2))
    brick = S._brick_mat("np_b_brick", "#9E3B2E", "#8A3226", mortar="#CBB9A6", scale=1.5)
    brick2 = S._brick_mat("np_b_brick2", "#A6533C", "#95502F", mortar="#D8C4AC", scale=1.5)
    tile = S._noise_mat("np_b_tile", "#6E4A38", "#7D5741", scale=80.0, rough=0.9, bump=0.3)
    timber = mat("np_b_timber", "#4A2E1B", 0.65)
    dark = mat("np_b_darkwood", "#2C1D12", 0.75)
    whitew = mat("np_b_white", "#F2EDE4", 0.85)
    gold = mat("np_b_gold", "#F2C230", 0.35)
    stone = S._noise_mat("np_b_stone", "#8D8578", "#7A7264", scale=30.0, rough=0.9, bump=0.3)

    # raised square platform centre-north
    P = Batch("np_b_platform")
    P.box((0, -14, 0.35), (84, 44, 0.7), stone)
    P.box((0, -14, 0.85), (76, 38, 0.35), mat("np_b_pave2", "#B08A68", 0.9))
    P.build()

    # ---- Taleju-style tiered temple (centre backdrop)
    T = Batch("np_b_taleju")
    T.box((0, -40, 4.5), (17, 15, 8), brick2)
    T.box((0, -40, 9.5), (19, 17, 2), brick)
    for sx in (-4.5, 0, 4.5):
        T.box((sx, -32.2, 4.8), (2.4, 0.5, 4.6), dark)
        T.box((sx, -31.9, 7.3), (3.0, 0.6, 0.5), timber)
    _tiered_roofs(T, 0, -40, 10.2, 21, 4, tile, gold)
    T.build()

    # ---- Kasthamandap pavilion (west): stepped platform, pillar rows, triple roofs
    K = Batch("np_b_kastha")
    kx, ky = -27, -26
    for i, (w, zz) in enumerate(((24, 0.8), (21, 2.2), (18, 3.6))):
        K.box((kx, ky, zz), (w, w * 0.78, 1.5), brick2 if i % 2 else brick)
    # pillar rows (front/back/sides), 2 tiers of open timber
    for lvl, (z0, ph) in enumerate(((4.3, 4.6), (9.2, 3.4))):
        for py in (-7.6, 7.6):
            for i in range(6):
                K.box((kx - 8.5 + i * 3.4, ky + py, z0 + ph / 2), (0.85, 0.85, ph), timber)
        for px in (-9.6, 9.6):
            for i in range(4):
                K.box((kx + px, ky - 5.4 + i * 3.6, z0 + ph / 2), (0.85, 0.85, ph), timber)
        K.box((kx, ky, z0 + ph + 0.35), (21 - lvl * 3, 17.5 - lvl * 2.5, 0.7), timber)
    _tiered_roofs(K, kx, ky, 13.4, 27, 3, tile, gold)
    K.build()

    # ---- Kumari Ghar (east): red brick, carved window rows, protruding balcony
    G = Batch("np_b_kumari")
    gx, gy = 26, -30
    G.box((gx, gy, 7), (19, 12, 14), brick)
    front = gy + 6
    for fl in range(3):
        z = 3.4 + fl * 4.4
        for i in range(5):
            wx = gx - 7.2 + i * 3.6
            G.box((wx, front + 0.28, z), (2.1, 0.45, 2.9), timber)
            G.box((wx, front + 0.48, z), (1.6, 0.18, 2.4), dark)
            for dx in (-0.5, 0, 0.5):
                G.box((wx + dx, front + 0.58, z), (0.13, 0.10, 2.4), timber)
        G.box((gx, front + 0.3, z + 1.85), (18.5, 0.5, 0.4), timber)
    # central carved balcony (upper floor)
    G.box((gx, front + 0.9, 10.6), (4.6, 1.8, 0.5), timber)
    G.box((gx, front + 1.35, 11.9), (4.2, 0.35, 2.6), dark)
    for dx in (-1.4, -0.5, 0.5, 1.4):
        G.box((gx + dx, front + 1.58, 11.9), (0.18, 0.12, 2.6), timber)
    # carved door + torana
    G.box((gx, front + 0.3, 3.1), (3.4, 0.5, 6.2), timber)
    G.box((gx, front + 0.5, 3.1), (2.6, 0.25, 5.5), dark)
    G.box((gx, front + 0.45, 6.6), (4.4, 0.6, 0.6), timber)
    # sloped tile cap roof
    pitch = math.radians(30)
    slab = 12 / 2 / math.cos(pitch) + 1.2
    for side in (-1, 1):
        r = S.box("np_b_kumariroof", (gx, gy + side * 3.1, 14 + 3.1), (20.5, slab, 0.55), tile, bevel=0)
        r.rotation_euler[0] = -side * pitch
    G.build()
    _sign("basantapur", "np_basantapur.png", (gx, front + 0.75, 15.2), 9.5, 2.8, yaw=0)

    # palace facade continuations far west/east
    F = Batch("np_b_facades")
    for (hx, hw, hh, bm) in ((-48, 18, 15, brick2), (47, 17, 13, brick)):
        F.box((hx, -34, hh / 2), (hw, 11, hh), bm)
        F.box((hx, -34, hh + 1.2), (hw + 1.5, 12.5, 2.4), tile)
        for fl in range(2):
            for i in range(4):
                F.box((hx - hw * 0.34 + i * hw * 0.23, -28.2, 4.5 + fl * 5), (2.0, 0.4, 2.8), dark)
    F.build()

    # ---- statue column (Pratap Malla style) centre-north of the square
    ST = Batch("np_b_statue")
    bronze = mat("np_b_bronze", "#6E5A3A", 0.45)
    ST.box((7, -19, 1.2), (6.5, 6.5, 2.4), stone)
    ST.box((7, -19, 6.4), (2.2, 2.2, 8.2), stone)
    ST.box((7, -19, 11.3), (3.4, 3.4, 1.4), stone)
    ST.box((7, -19.6, 13.1), (1.7, 1.3, 2.2), bronze)          # seated figure torso
    ST.box((7, -19.6, 14.9), (1.15, 1.15, 1.15), bronze)      # head
    ST.cone((7, -19.6, 15.45), 0.62, 0.62, 0.5, gold, sides=10)
    ST.box((7, -17.8, 12.3), (2.6, 0.9, 0.9), bronze)          # lap/base front
    ST.build()

    # ---- pipal NE + pigeons + stalls
    TR = Batch("np_b_pipal")
    TR.cone((20, -13, 0), 3.2, 2.5, 1.7, brick2, sides=10)
    TR.cone((20, -13, 1.5), 0.85, 0.55, 6.8, mat("np_b_bark", "#6B4A2F", 0.9), sides=8)
    leaf = mat("np_b_leaf", "#3E7A34", 0.85)
    leaf2 = mat("np_b_leaf2", "#4C8F3E", 0.85)
    TR.cone((20, -13, 7.6), 6.8, 3.8, 3.2, leaf, sides=10)
    TR.cone((20, -13, 10.0), 4.4, 0.8, 3.0, leaf2, sides=10)
    TR.build()

    PG = Batch("np_b_pigeons")
    greys = ("#9AA3AD", "#C7CED6", "#6B7280", "#F2EDE4")
    for i in range(26):
        x = rng.uniform(8, 24)
        y = rng.uniform(-12, 4)
        PG.box((x, y, 1.25), (0.38, 0.55, 0.42), mat("np_pigeon%d" % (i % 4), greys[i % 4], 0.8),
               yaw=rng.uniform(0, 360))
        PG.box((x + rng.uniform(-0.15, 0.15), y + 0.28, 1.55), (0.22, 0.24, 0.24),
               mat("np_pigeonh%d" % (i % 4), greys[(i + 1) % 4], 0.8))
    for i in range(8):                                          # pigeons on the statue plinth edge
        PG.box((4.4 + i * 0.75, -16.1, 2.65), (0.36, 0.5, 0.4), mat("np_pigeon%d" % (i % 4), greys[i % 4], 0.8),
               yaw=rng.uniform(-30, 30))
    PG.build()

    # fruit cart west
    FC = Batch("np_b_fruitcart")
    FC.box((-15, -9, 2.2), (6.5, 3.6, 0.4), timber)
    FC.box((-15, -9, 1.2), (5.5, 2.8, 1.6), mat("np_b_cartbody", "#8B5A2B", 0.7))
    for sx in (-1, 1):
        FC.box((-15 + sx * 2.6, -9, 0.85), (0.32, 1.7, 1.7), dark)              # blocky cart wheels
    cols = ("#F39C12", "#E4572E", "#2E9E4F")
    for i in range(7):
        FC.cone((-17.4 + i * 0.8, -9.6 + (i % 2) * 1.2, 2.6), 0.42, 0.18, 0.55,
                mat("np_fruit%d" % (i % 3), cols[i % 3], 0.6), sides=8)
    for (dx, dy) in ((-3.0, -1.6), (3.0, -1.6), (-3.0, 1.6), (3.0, 1.6)):
        FC.box((-15 + dx, -9 + dy, 3.4), (0.18, 0.18, 4.2), timber)
    FC.cone((-15, -9, 5.4), 4.6, 0.4, 1.1, mat("np_b_canopy", "#A61C24", 0.8), sides=4, rot=math.radians(45))
    FC.build()

    # tea stall east with umbrella + kettle
    TS = Batch("np_b_teastall")
    TS.box((16, -7, 1.6), (5.5, 3.2, 3.2), timber)
    TS.box((16, -7, 3.35), (6.0, 3.7, 0.3), mat("np_b_stalltop", "#C7CED6", 0.4))
    TS.box((16, -9.2, 2.2), (5.5, 0.5, 4.4), mat("np_b_stallback", "#7A5230", 0.7))
    TS.build()
    _lib("kettle", 14.8, -7, 3.5)
    _lib("plastic_chair", 12.8, -4.2, 1.05, yaw=140)
    _lib("plastic_chair_red", 19.2, -4.6, 1.05, yaw=225)

    # prayer flags: kasthamandap -> temple, kumari roof -> pipal
    FL = Batch("np_b_flags")
    _flag_string(FL, (-27, -26, 15.5), (-4, -38, 19.0), sag=2.2, n=12)
    _flag_string(FL, (26, -24, 14.5), (20, -13, 11.0), sag=1.8, n=9)
    _flag_string(FL, (0, -40, 21.5), (7, -19, 15.5), sag=2.0, n=11)
    FL.build()

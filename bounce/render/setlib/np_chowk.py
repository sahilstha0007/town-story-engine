"""np_chowk: Kathmandu chowk street (2026-12-15, see NEPALI_TOWN.md).

Dusty chowk centre (actors at origin). Backdrop north (-y): row of Newari brick
houses with ankhi jhyal lattice windows and a stupa shading behind the tea shop.
East: chiya pasal (open front, kettle + momo steamer, Devanagari sign, plastic
chairs) and a parked motorcycle. West: kirana pasal with half-raised shutter,
hiti stone spout, pipal in a brick planter, bicycle. Prayer-flag strings cross
the lane; a safa tempo waits on the south road. Look: day.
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
    """Textured sign board facing +y (camera side), backing box behind."""
    tex_path = os.path.join(SIGN_DIR, tex)
    m = bpy.data.materials.new("np_sign_" + name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.55
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bpy.data.images.load(tex_path, check_existing=True)
    nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
    cx, cy, cz = loc
    S.box("np_signback_" + name, (cx, cy - 0.09, cz), (w + 0.25, 0.16, h + 0.25),
          mat("np_signback", "#4A3220", 0.7), yaw=yaw, bevel=0.03)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    me = bpy.data.meshes.new("np_sign_" + name)
    hw, hh = w / 2, h / 2
    # u=1 at -x (screen-right at az 0) so Devanagari reads correctly from the +y camera
    v = [(-hw, 0, -hh), (-hw, 0, hh), (hw, 0, hh), (hw, 0, -hh)]
    me.from_pydata(v, [], [(0, 1, 2, 3)])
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
    """One true-3D segment box between two points (wires/cables read as continuous lines)."""
    from mathutils import Vector
    d = Vector(p1) - Vector(p0)
    ob = S.box(name, tuple((Vector(p0) + Vector(p1)) / 2), (d.length + 0.1, thick, thick), material, bevel=0)
    ob.rotation_euler = d.normalized().to_track_quat("X", "Z").to_euler()
    return ob


def _flag_string(B, p0, p1, sag=1.6, n=9, wire=False):
    """Prayer flags (or plain sagging wire if wire=True) between two points."""
    dark = mat("np_wire", "#23262B", 0.6)
    pts = []
    for i in range(n + 1):
        t = i / n
        x = p0[0] + (p1[0] - p0[0]) * t
        y = p0[1] + (p1[1] - p0[1]) * t
        z = p0[2] + (p1[2] - p0[2]) * t - sag * 4 * t * (1 - t)
        pts.append((x, y, z))
    yaw = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    for i in range(n):
        (x0, y0, z0), (x1, y1, z1) = pts[i], pts[i + 1]
        _seg3d("np_wire_seg", (x0, y0, z0), (x1, y1, z1), 0.07, dark)
        if not wire:
            fm = mat("np_flag%d" % (i % 5), FLAG_COLS[i % 5], 0.75)
            B.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - 0.55), (1.15, 0.06, 0.85), fm, yaw=yaw)


def _ankhi(B, x, y, z, timber, dark):
    """Projecting ankhi jhyal lattice window on a north house front (faces +y)."""
    B.box((x, y + 0.35, z), (2.3, 0.7, 3.3), timber)
    B.box((x, y + 0.62, z), (1.8, 0.18, 2.8), dark)
    for dx in (-0.55, 0.0, 0.55):
        B.box((x + dx, y + 0.74, z), (0.14, 0.10, 2.7), timber)
    for dz in (-0.85, 0.0, 0.85):
        B.box((x, y + 0.74, z + dz), (1.75, 0.10, 0.14), timber)
    B.box((x, y + 0.45, z + 1.85), (2.7, 0.9, 0.35), timber)          # stepped lintel


def _house(B, cx, cy, w, h, d, brick, tile, timber, dark, roof_kind="tile", floors=3):
    B.box((cx, cy, h / 2), (w, d, h), brick)
    front = cy + d / 2
    # door + torana + marigold row
    B.box((cx - w * 0.22, front + 0.18, 3.4), (3.0, 0.35, 6.8), timber)
    B.box((cx - w * 0.22, front + 0.30, 3.4), (2.3, 0.20, 6.1), dark)
    B.box((cx - w * 0.22, front + 0.35, 7.15), (3.8, 0.5, 0.55), timber)
    mg = mat("np_marigold", "#F39C12", 0.7)
    mg2 = mat("np_marigold2", "#F2C230", 0.7)
    for i in range(7):
        B.box((cx - w * 0.22 - 1.65 + i * 0.55, front + 0.55, 6.75 - abs(i - 3) * 0.12), (0.34, 0.3, 0.34),
              mg if i % 2 else mg2)
    for f in range(floors):
        z = 4.6 + f * (h - 6.0) / max(1, floors - 0.4)
        if f > 0:
            _ankhi(B, cx, front, z, timber, dark)
        for sx in (-1, 1):
            wx = cx + sx * w * 0.30
            B.box((wx, front + 0.25, z - 0.6), (2.0, 0.4, 2.6), timber)
            B.box((wx, front + 0.40, z - 0.6), (1.5, 0.15, 2.1), dark)
            B.box((wx, front + 0.55, z - 0.6), (0.16, 0.08, 2.1), timber)
    # pitched roof slabs (clayed tiles / tin), ridge along x
    pitch = math.radians(34 if roof_kind == "tile" else 22)
    rise = d / 2 * math.tan(pitch)
    slab = d / 2 / math.cos(pitch) + 1.2
    roofm = tile
    for side in (-1, 1):
        r = S.box("np_roof", (cx, cy + side * (d / 4 + 0.2), h + rise / 2 + 0.35), (w + 1.4, slab, 0.55), roofm, bevel=0)
        r.rotation_euler[0] = -side * pitch
    B.box((cx, cy, h + rise + 0.35), (w + 1.2, 0.6, 0.5), timber)


def build(rng, lk):
    rng = random.Random(31)
    # ---- ground: dusty chowk + south road with zebra
    plane("np_ground", -170, -170, 170, 170, 0.0, S._noise_mat("np_dust", "#B29B78", "#A38A64", scale=50.0, rough=0.95, bump=0.25))
    G = Batch("np_ground_extra")
    asphalt = S.asphalt_mat("np_road")
    G.box((0, 21, 0.06), (340, 13, 0.12), asphalt)
    white = mat("np_zebra", "#E8E4DA", 0.8)
    for i in range(7):
        G.box((-9 + i * 3.0, 21, 0.15), (1.6, 12, 0.06), white)
    G.box((0, 12.5, 0.10), (340, 1.2, 0.16), mat("np_kerbstone", "#8D8578", 0.9))
    G.build()

    brick = S._brick_mat("np_brick", "#9E3B2E", "#8A3226", mortar="#CBB9A6", scale=1.5)
    brick2 = S._brick_mat("np_brick2", "#A6533C", "#95502F", mortar="#D8C4AC", scale=1.5)
    tile = S._noise_mat("np_tile", "#7A4A3A", "#8A5A44", scale=80.0, rough=0.9, bump=0.3)
    tin = S._noise_mat("np_tin", "#9AA7B4", "#8A97A5", scale=60.0, rough=0.55, bump=0.15)
    timber = mat("np_timber", "#4A2E1B", 0.65)
    dark = mat("np_darkwood", "#2C1D12", 0.75)
    plaster = mat("np_plaster", "#E5D7BE", 0.85)

    H = Batch("np_houses")
    _house(H, -25, -30, 20, 17, 12, brick, tile, timber, dark, "tile", 3)
    _house(H, -2, -31, 22, 19, 12, brick2, tile, timber, dark, "tile", 3)
    _house(H, 22, -30, 18, 15, 12, brick, tin, timber, dark, "tin", 2)
    # far side houses west/east (lane continues)
    _house(H, -46, -24, 16, 14, 11, brick2, tile, timber, dark, "tile", 2)
    _house(H, 44, -22, 16, 16, 11, brick, tile, timber, dark, "tile", 3)
    # rooftop kit on the tea-shop flat roof: black water tank + satellite dish
    tank = mat("np_tank", "#17181C", 0.45)
    H.cone((25.5, -17.5, 8.85), 1.7, 1.7, 2.4, tank, sides=14)
    H.box((25.5, -15.9, 10.9), (2.4, 0.25, 1.7), mat("np_dish", "#E8E8E8", 0.35))
    H.build()
    dish = S.box("np_dish_pole", (25.5, -16.3, 9.7), (0.18, 0.18, 1.7), tank, bevel=0)

    # ---- stupa (NE, behind tea shop gap) + tiered mandir (NW)
    ST = Batch("np_stupa")
    whitew = mat("np_whitewash", "#F2EDE4", 0.8)
    gold = mat("np_gold", "#F2C230", 0.35)
    ST.cone((33, -38, 0), 6.5, 2.2, 5.5, whitew, sides=14)
    ST.box((33, -38, 6.6), (2.6, 2.6, 2.2), whitew)
    ST.cone((33, -38, 7.6), 1.1, 0.0, 3.4, gold, sides=10)
    ST.cone((33, -38, 0), 7.6, 7.0, 0.8, brick2, sides=14)
    # eyes of buddha: pale angled slabs + dark pupils on the +y face of the harmika
    for sx in (-1, 1):
        ST.box((33 + sx * 0.85, -36.55, 7.0), (1.15, 0.18, 0.55), whitew)
        ST.box((33 + sx * 0.85, -36.43, 7.0), (0.42, 0.10, 0.42), dark)
    ST.box((33, -36.5, 6.15), (0.5, 0.16, 0.5), gold)
    ST.build()

    MD = Batch("np_mandir")
    mx, my = -38, -40
    wdt = 13.0
    for tier in range(3):
        MD.box((mx, my, 2.2 + tier * 4.6), (wdt, wdt, 4.4), brick if tier % 2 == 0 else brick2)
        MD.cone((mx, my, 4.4 + tier * 4.6), wdt * 0.78, wdt * 0.30, 3.4, tile, sides=4, rot=math.radians(45))
        wdt *= 0.72
    MD.cone((mx, my, 18.2), 1.0, 0.0, 3.2, gold, sides=8)
    MD.build()

    # ---- chiya pasal (east, open front facing the chowk/camera)
    C = Batch("np_chiya_shop")
    cx0, cy0 = 19, -15
    C.box((cx0, cy0 - 5.5, 4.5), (17, 0.6, 9), plaster)                       # back wall
    for sx in (-1, 1):
        C.box((cx0 + sx * 8.2, cy0 - 2.8, 4.0), (0.6, 6, 8), plaster)         # side walls
    C.box((cx0, cy0 - 2.8, 8.6), (17.6, 7.5, 0.5), tile)                      # flat-ish roof slab
    C.box((cx0, cy0 + 1.1, 7.6), (17.6, 0.5, 2.2), timber)                    # front fascia beam (sign mounts here)
    C.box((cx0 - 2.5, cy0 + 0.8, 1.55), (11, 1.6, 3.1), timber)               # counter
    C.box((cx0 - 2.5, cy0 + 0.8, 3.25), (11.6, 2.0, 0.3), mat("np_countertop", "#C7CED6", 0.35))
    C.box((cx0 + 5.5, cy0 - 4.6, 4.4), (5.5, 0.8, 8.8), timber)               # store shelf block
    shelf_cols = ("#E4572E", "#F2C230", "#2E9E4F", "#2563EB", "#F5E9D0")
    for lvl in range(3):
        for i in range(6):
            C.box((cx0 + 3.6 + i * 0.85, cy0 - 4.05, 2.2 + lvl * 2.6), (0.6, 0.5, 1.1),
                  mat("np_packet%d" % ((i + lvl) % 5), shelf_cols[(i + lvl) % 5], 0.6))
    C.build()
    _sign("chiya", "np_chiya.png", (cx0 - 1.5, cy0 + 1.45, 8.3), 11.5, 3.2, yaw=0)
    _lib("kettle", cx0 - 5.5, cy0 + 0.8, 3.4)
    _lib("momo_steamer", cx0 + 0.5, cy0 + 0.8, 3.4)
    _lib("mug", cx0 - 2.2, cy0 + 1.1, 3.4)
    _lib("helmet", cx0 + 3.4, cy0 + 0.8, 3.4, yaw=40)
    # plastic chairs + little table in front of the tea shop
    _lib("plastic_chair", 13.5, -6.5, 0, yaw=160)
    _lib("plastic_chair_red", 16.5, -5.0, 0, yaw=200)
    _lib("plastic_chair", 15.2, -8.6, 0, yaw=110)
    TB = Batch("np_tea_table")
    TB.box((15, -6.8, 1.45), (3.0, 2.4, 0.22), mat("np_table", "#9A6A43", 0.6))
    for (dx, dy) in ((-1.3, -1.0), (1.3, -1.0), (-1.3, 1.0), (1.3, 1.0)):
        TB.box((15 + dx, -6.8 + dy, 0.7), (0.22, 0.22, 1.4), timber)
    TB.build()
    _lib("mug", 14.4, -6.4, 1.56)
    _lib("mug", 15.7, -7.2, 1.56)

    # ---- kirana pasal (west, half-raised shutter)
    K = Batch("np_kirana")
    kx, ky = -19, -16
    K.box((kx, ky - 5.5, 4.5), (16, 0.6, 9), brick2)
    for sx in (-1, 1):
        K.box((kx + sx * 7.8, ky - 2.8, 4.0), (0.6, 6, 8), brick2)
    K.box((kx, ky - 2.8, 8.8), (17, 7.5, 0.5), tin)
    K.box((kx, ky + 0.5, 8.3), (17, 0.5, 2.0), timber)                        # fascia beam above shutter
    shutter = mat("np_shutter", "#9AA7B4", 0.5)
    K.box((kx, ky + 0.35, 7.3), (13, 0.25, 3.4), shutter)                    # rolled-up shutter top
    for i in range(4):
        K.box((kx, ky + 0.55, 6.2 + i * 0.8), (13, 0.12, 0.18), mat("np_shutterline", "#6B7785", 0.5))
    K.box((kx - 3, ky - 2.0, 3.0), (9, 1.2, 6), timber)                       # inner shelf block
    for lvl in range(2):
        for i in range(7):
            K.box((kx - 6.5 + i * 1.3, ky - 1.2, 2.0 + lvl * 2.4), (0.85, 0.6, 1.3),
                  mat("np_kpacket%d" % ((i + lvl) % 5), shelf_cols[(i * 2 + lvl) % 5], 0.6))
    for (dx, dy) in ((-5, 2.6), (4.5, 2.8), (6, 1.8)):                       # crates outside
        K.box((kx + dx, ky + dy, 0.8), (2.6, 1.8, 1.6), mat("np_crate", "#B0894A", 0.8))
        K.box((kx + dx, ky + dy, 1.75), (2.2, 1.4, 0.5), mat("np_crateveg", "#2E9E4F", 0.8))
    K.build()
    _sign("kirana", "np_kirana.png", (kx, ky + 0.85, 8.7), 11.5, 3.0, yaw=0)

    # ---- hiti stone spout (west) + pipal
    HT = Batch("np_hiti")
    stone = S._noise_mat("np_stone", "#8D8578", "#7A7264", scale=30.0, rough=0.9, bump=0.3)
    HT.box((-15, -2, 2.6), (7, 2.2, 5.2), stone)
    HT.box((-15, -0.8, 3.1), (1.8, 1.6, 1.6), stone)                          # spout block
    HT.box((-15, 0.1, 3.0), (0.9, 0.8, 0.7), dark)                           # spout mouth
    HT.box((-15, 1.8, 0.9), (5.5, 3.5, 1.8), stone)                          # basin rim
    HT.box((-15, 1.8, 1.55), (4.4, 2.5, 0.35), mat("np_hitiwater", "#3E7CB1", 0.08))
    HT.box((-15, -1.2, 6.4), (3.2, 2.4, 2.2), brick2)                        # shrine above spout
    HT.cone((-15, -1.2, 7.5), 2.4, 0.0, 1.6, tile, sides=4, rot=math.radians(45))
    HT.build()

    TR = Batch("np_pipal")
    TR.cone((-21, -6, 0), 3.4, 2.6, 1.6, brick2, sides=10)                   # brick planter
    TR.cone((-21, -6, 1.4), 0.85, 0.55, 6.5, mat("np_bark", "#6B4A2F", 0.9), sides=8)
    leaf = mat("np_pipalleaf", "#3E7A34", 0.85)
    leaf2 = mat("np_pipalleaf2", "#4C8F3E", 0.85)
    TR.cone((-21, -6, 7.2), 6.5, 3.6, 3.2, leaf, sides=10)
    TR.cone((-21, -6, 9.6), 4.2, 0.8, 3.0, leaf2, sides=10)
    TR.build()

    # ---- prayer flags + wires overhead
    F = Batch("np_flags")
    _flag_string(F, (33, -36, 10.5), (17, -16, 10.5), sag=2.2, n=11)
    _flag_string(F, (33, -36, 10.5), (-2, -26, 20.5), sag=2.6, n=14)
    _flag_string(F, (-38, -38, 17.0), (-20, -24, 15.0), sag=2.0, n=9)
    _flag_string(F, (10, -20, 17.5), (26, -6, 12.0), sag=1.8, n=16, wire=True)
    F.build()

    # ---- leaning electric pole NE + sagging wires
    EP = Batch("np_pole")
    EP.box((10, -20, 8.5), (0.55, 0.55, 17), mat("np_polewood", "#5C4630", 0.85))
    EP.box((10, -20, 16.2), (3.4, 0.3, 0.35), mat("np_polewood2", "#5C4630", 0.85))
    EP.build()
    W = Batch("np_wires")
    _flag_string(W, (10, -20, 16.2), (-8, -29, 19.0), sag=2.4, n=18, wire=True)
    _flag_string(W, (10, -20, 16.2), (24, -27, 15.5), sag=2.2, n=16, wire=True)
    W.build()

    # ---- transport: parked motorcycles, tempo on the road, bicycle at the hiti
    _lib("motorcycle", 11.5, -4.5, 0, yaw=-32)
    _lib("motorcycle", -11, -9.5, 0, yaw=18)
    _lib("safa_tempo", 23, 20.5, 0, yaw=168)
    _lib("bike", -11.5, 4.5, 0, yaw=75)
    _lib("doko", -16.5, 3.5, 0, yaw=200, scale=0.9)

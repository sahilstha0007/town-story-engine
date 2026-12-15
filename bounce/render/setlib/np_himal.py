"""np_himal: Himalaya base-camp clearing (2026-12-15, see NEPALI_TOWN.md).

High rocky clearing, actors on the stone-slab trail centre. Huge snow peaks
fill the north backdrop (look: aerial, no haze wash). East: stone tea-house
lodge with warm windows + lodge sign. Northwest: white chorten with gold spire
and Eyes. West: mani wall of stacked mantra slabs. Prayer-flag pole radiating
strings, caution cairns, grazing yaks. Look: aerial.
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
    dark = mat("np_hwire", "#23262B", 0.6)
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
                    p0[2] + (p1[2] - p0[2]) * t - sag * 4 * t * (1 - t)))
    yaw = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    for i in range(n):
        (x0, y0, z0), (x1, y1, z1) = pts[i], pts[i + 1]
        _seg3d("np_hwire_seg", (x0, y0, z0), (x1, y1, z1), 0.07, dark)
        B.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - 0.55), (1.15, 0.06, 0.85),
              mat("np_hflag%d" % (i % 5), FLAG_COLS[i % 5], 0.75), yaw=yaw)


def build(rng, lk):
    rng = random.Random(83)
    plane("np_h_ground", -300, -300, 300, 300, 0.0,
          S._noise_mat("np_h_rock", "#8A8178", "#776E63", scale=45.0, rough=0.95, bump=0.35))
    stone = S._noise_mat("np_h_stone", "#8D8578", "#786F62", scale=26.0, rough=0.92, bump=0.35)
    slate = S._noise_mat("np_h_slate", "#4E5560", "#5E6773", scale=55.0, rough=0.85, bump=0.3)
    snow_m = mat("np_h_snow", "#F4F8FB", 0.65)
    rock_blue = mat("np_h_rockblue", "#6E7F92", 0.9)
    whitew = mat("np_h_white", "#F2EDE4", 0.85)
    gold = mat("np_h_gold", "#D9A62E", 0.3)
    dark = mat("np_h_dark", "#2C1D12", 0.75)
    timber = mat("np_h_timber", "#5C4630", 0.7)

    # ---- snow peaks north (close, big; aerial look = no haze wash)
    PK = Batch("np_h_peaks")
    for (px, py, pr, ph) in ((-58, -105, 38, 44), (-18, -118, 48, 58), (26, -108, 42, 50),
                             (66, -100, 34, 40), (-95, -95, 30, 34), (100, -92, 28, 32)):
        PK.cone((px, py, 0), pr, pr * 0.18, ph, snow_m, sides=7)
        PK.cone((px, py, 0), pr * 1.25, pr * 0.55, ph * 0.42, rock_blue, sides=7)
    PK.build()

    # ---- rocky foreground shoulders east/west + snow patches + slab trail
    G = Batch("np_h_ground_extra")
    for i in range(16):
        G.box((rng.uniform(-34, 34), rng.uniform(-30, 18), 0.12), (rng.uniform(3, 7), rng.uniform(2, 5), 0.25),
              snow_m, yaw=rng.uniform(0, 180))
    for i in range(9):                                       # slab trail south -> north through centre
        G.box((rng.uniform(-1.2, 1.2), 14 - i * 4.2, 0.22), (3.4, 3.0, 0.45), stone, yaw=rng.uniform(-14, 14))
    for (cx, cy, s) in ((-24, -18, 5.5), (27, -22, 6.5), (-30, 6, 7), (31, 2, 5)):
        G.cone((cx, cy, 0), s, s * 0.45, s * 0.55, rock_blue, sides=8)   # rocky shoulders
        G.cone((cx, cy, s * 0.42), s * 0.62, s * 0.18, s * 0.3, snow_m, sides=8)
    G.build()

    # ---- tea-house lodge (east)
    L = Batch("np_h_lodge")
    lx, ly = 17, -13
    L.box((lx, ly, 3.4), (13, 9, 6.8), stone)
    L.box((lx, ly, 7.1), (13.6, 9.6, 0.6), timber)
    front = ly + 4.5
    warm = mat("np_h_warmwin", "#FFC978", 0.3, emit=1.4)
    for wx in (lx - 3.8, lx + 3.8):
        L.box((wx, front + 0.25, 4.2), (2.6, 0.4, 2.6), timber)
        L.box((wx, front + 0.42, 4.2), (2.0, 0.18, 2.0), warm)
    L.box((lx, front + 0.25, 3.0), (3.2, 0.45, 5.6), dark)
    L.box((lx, front + 0.42, 3.0), (2.4, 0.2, 4.8), timber)
    L.box((lx + 4.2, ly - 2.5, 8.6), (1.1, 1.1, 2.8), stone)                   # chimney
    L.build()
    pitch = math.radians(36)
    slab = 9.6 / 2 / math.cos(pitch) + 1.2
    for side in (-1, 1):
        r = S.box("np_h_lodgeroof", (lx, ly + side * 2.4, 7.4 + 2.4), (14.6, slab, 0.5), slate, bevel=0)
        r.rotation_euler[0] = -side * pitch
    _sign("lodge", "np_lodge.png", (lx, front + 0.55, 8.3), 8.5, 2.5, yaw=0)
    _lib("doko", lx - 4.5, front + 2.2, 0, yaw=170)

    # ---- chorten (northwest): stepped white tiers, red harmika, gold spire, eyes
    CH = Batch("np_h_chorten")
    cx, cy = -15, -17
    CH.box((cx, cy, 1.6), (8.5, 8.5, 3.2), stone)
    CH.box((cx, cy, 4.4), (6.8, 6.8, 2.6), whitew)
    CH.box((cx, cy, 6.8), (5.2, 5.2, 2.4), whitew)
    CH.box((cx, cy, 8.9), (3.6, 3.6, 2.0), mat("np_h_harmika", "#A61C24", 0.7))
    CH.cone((cx, cy, 9.9), 1.5, 0.0, 3.4, gold, sides=10)
    for sx in (-1, 1):
        CH.box((cx + sx * 0.95, cy + 1.85, 9.2), (1.25, 0.18, 0.6), whitew)
        CH.box((cx + sx * 0.95, cy + 1.98, 9.2), (0.45, 0.10, 0.45), dark)
    CH.box((cx, cy + 4.3, 2.6), (2.2, 0.3, 3.4), dark)                         # niche door south face
    CH.build()

    # ---- mani wall (west of trail): stacked stones + coloured mantra slabs on top row
    MW = Batch("np_h_maniwall")
    for lvl in range(3):
        for i in range(10):
            MW.box((-10.5 + i * 1.15 + (0.5 if lvl == 1 else 0), -5, 0.55 + lvl * 1.05),
                   (1.15, 1.5, 0.95), stone, yaw=rng.uniform(-4, 4))
    mantra = ("#A61C24", "#F2EDE4", "#2E9E4F", "#2E6FD8", "#F2C230")
    for i in range(10):
        MW.box((-10.5 + i * 1.15, -4.15, 3.35), (1.0, 0.22, 0.85), mat("np_mantra%d" % (i % 5), mantra[i % 5], 0.7))
    MW.build()

    # ---- cairns along the trail + flag pole with radiating strings
    CR = Batch("np_h_cairns")
    for (cx2, cy2) in ((-4.5, 6), (4.8, -8), (-5, -14)):
        for lvl in range(4):
            CR.box((cx2, cy2, 0.4 + lvl * 0.62), (1.7 - lvl * 0.3, 1.5 - lvl * 0.25, 0.55), stone,
                   yaw=rng.uniform(-12, 12))
    CR.build()
    FP = Batch("np_h_flagpole")
    FP.box((-3, -21, 6.5), (0.45, 0.45, 13), timber)
    FP.build()
    FL = Batch("np_h_flags")
    _flag_string(FL, (-3, -21, 12.8), (17, -11, 9.5), sag=2.0, n=11)
    _flag_string(FL, (-3, -21, 12.8), (-15, -17, 11.0), sag=1.8, n=10)
    _flag_string(FL, (-3, -21, 12.8), (-11, -4.2, 4.2), sag=1.6, n=9)
    _flag_string(FL, (-3, -21, 12.8), (4.8, -8, 3.2), sag=1.8, n=9)
    FL.build()

    _lib("yak", 9, -3, 0, yaw=135)
    _lib("yak", -14, 5, 0, yaw=-55, scale=0.9)
    _lib("doko", 3.8, 3.5, 0, yaw=200, scale=0.9)

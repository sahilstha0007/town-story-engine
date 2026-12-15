"""np_school: Nepali school exterior with assembly ground (2026-12-15, see NEPALI_TOWN.md).

Centre: flagpole flying the double-pennant Nepal flag (custom polygon mesh:
crimson field, deep-blue border, white crescent + 12-ray sun) over a concrete
assembly ground with white lines. North: cream main block (vidyalaya sign,
blue doors/windows), classroom wings forming a U. East: Saraswati shrine +
water-tap row. West: notice board, bicycle lean-to, tall Dashain ping in the
yard. Look: day.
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


def _poly_face(name, pts_xz, y, material):
    """Flat polygon in the XZ plane at depth y, normal +y (pts ordered bottom-left -> top-left -> ...)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, z) for x, z in pts_xz], [], [tuple(range(len(pts_xz)))])
    me.materials.append(material)
    return S._link(bpy.data.objects.new(name, me))


def _disc(name, cx, cy, cz, r, material, seg=16):
    pts = [(cx + r * math.cos(2 * math.pi * i / seg), cz + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    return _poly_face(name, pts, cy, material)


def _nepal_flag(px, py, ztop):
    """Double-pennant flag on a pole at (px, py): blue border polygon, crimson inner, crescent + sun."""
    blue = mat("np_flag_blue", "#003893", 0.7)
    crimson = mat("np_flag_crimson", "#DC143C", 0.7)
    white = mat("np_flag_white", "#FFFFFF", 0.6)
    s = 1.35
    # outline in (u along fly, v down from top); order: bottom-hoist -> top-hoist -> tips -> bottom-fly
    outer = [(0, 4.9), (0, 0), (3.1, 0), (4.0, 1.75), (2.5, 2.55), (4.5, 4.35), (0.9, 4.9)]
    c = (1.9, 2.45)
    inner = [(c[0] + (u - c[0]) * 0.84, c[1] + (v - c[1]) * 0.84) for u, v in outer]
    def wpts(pts, yoff):
        return [(px + u * s, ztop - v * s) for u, v in pts], py + yoff
    pts, y = wpts(outer, 0.0)
    _poly_face("np_flag_outer", pts, y, blue)
    pts, y = wpts(inner, 0.06)
    _poly_face("np_flag_inner", pts, y, crimson)
    # crescent moon (upper pennant): white disc, crimson disc overlapping its upper-right
    mx, mz = px + 1.55 * s, ztop - 1.30 * s
    _disc("np_flag_moon", mx, py + 0.12, mz, 0.44, white)
    _disc("np_flag_mooncut", mx + 0.20, py + 0.13, mz + 0.16, 0.37, crimson)
    # 12-ray sun (lower pennant)
    sx, sz = px + 1.75 * s, ztop - 3.55 * s
    _disc("np_flag_sun", sx, py + 0.12, sz, 0.40, white)
    for i in range(12):
        a = math.radians(i * 30)
        ray = S.box("np_flag_ray", (sx + 0.62 * math.cos(a), py + 0.12, sz + 0.62 * math.sin(a)),
                    (0.38, 0.05, 0.11), white, bevel=0)
        ray.rotation_euler = (0, -a, 0)


def build(rng, lk):
    rng = random.Random(97)
    plane("np_s_ground", -220, -220, 220, 220, 0.0,
          S._noise_mat("np_s_earth", "#B3A48C", "#A08B6D", scale=50.0, rough=0.95, bump=0.25))
    cream = mat("np_s_cream", "#EBDCC0", 0.85)
    bluewin = mat("np_s_bluewin", "#1D4E9E", 0.6)
    glass = mat("np_s_glass", "#BFE3F5", 0.15)
    roofm = S._noise_mat("np_s_roof", "#9A6A55", "#8A5A44", scale=70.0, rough=0.8, bump=0.2)
    timber = mat("np_s_timber", "#5C4630", 0.7)
    tin = S._noise_mat("np_s_tin", "#9AA7B4", "#8A97A5", scale=60.0, rough=0.55, bump=0.15)

    # assembly ground slab + white lines
    A = Batch("np_s_assembly")
    A.box((0, -8, 0.16), (38, 30, 0.32), mat("np_s_concrete", "#C4BBA8", 0.9))
    lw = mat("np_s_line", "#F2EDE4", 0.8)
    for i in range(4):
        A.box((-12 + i * 8, -10, 0.36), (0.35, 24, 0.08), lw)
    A.box((0, -19, 0.36), (34, 0.35, 0.08), lw)
    A.build()

    # main block (north) + sign
    M = Batch("np_s_main")
    M.box((0, -31, 7.5), (36, 12, 15), cream)
    front = -31 + 6
    for fl in range(2):
        z = 4.2 + fl * 6.4
        for i in range(6):
            wx = -14 + i * 5.6
            M.box((wx, front + 0.22, z), (3.4, 0.4, 3.6), bluewin)
            M.box((wx, front + 0.38, z), (2.8, 0.15, 3.0), glass)
    M.box((0, front + 0.3, 3.4), (5.2, 0.5, 6.6), bluewin)                        # main doors
    M.box((0, front + 0.45, 3.4), (4.2, 0.2, 5.8), mat("np_s_door", "#17407F", 0.6))
    pitch = math.radians(28)
    slab = 12 / 2 / math.cos(pitch) + 1.4
    M.build()
    for side in (-1, 1):
        r = S.box("np_s_mainroof", (0, -31 + side * 3.1, 15 + 2.9), (38, slab, 0.5), roofm, bevel=0)
        r.rotation_euler[0] = -side * pitch
    _sign("vidyalaya", "np_vidyalaya.png", (9.5, front + 0.55, 13.2), 15, 3.2, yaw=0)

    # classroom wings (U arms) + tin temporary classroom east-back
    W = Batch("np_s_wings")
    for sx in (-1, 1):
        W.box((sx * 23, -22, 5.5), (9, 22, 11), cream)
        W.box((sx * 23, -22, 11.4), (10.5, 23.5, 0.8), roofm)
        for i in range(3):
            W.box((sx * 23 - sx * 4.6, -28 + i * 6, 5.5), (0.4, 3.2, 3.4), bluewin)   # inner-facing windows (west/east faces)
            W.box((sx * 23, -24 + i * 5, 6.0), (3.0, 2.6, 3.0), glass)
    W.box((29, -34, 2.6), (8, 7, 5.2), tin)                                        # tin classroom
    W.box((29, -34, 5.6), (9, 8, 0.5), roofm)
    W.build()

    # flagpole + Nepal flag (centre-north of assembly ground)
    FP = Batch("np_s_flagpole")
    FP.cone((0, -15, 0), 0.30, 0.16, 19, mat("np_s_pole", "#5B6066", 0.45), sides=10)
    FP.box((0, -15, 0.7), (2.2, 2.2, 1.4), mat("np_s_polebase", "#C4BBA8", 0.9))
    FP.build()
    _nepal_flag(0.25, -14.8, 18.6)

    # Saraswati shrine (east)
    SH = Batch("np_s_shrine")
    SH.box((15, -17, 2.4), (4.6, 4.2, 4.8), mat("np_s_shrinewhite", "#F8F4EC", 0.8))
    SH.box((15, -14.8, 2.2), (2.0, 0.35, 3.4), mat("np_s_shrinedoor", "#A61C24", 0.6))
    SH.cone((15, -17, 4.8), 3.8, 0.9, 2.4, mat("np_s_shrineroof", "#A61C24", 0.7), sides=4, rot=math.radians(45))
    SH.cone((15, -17, 7.2), 0.3, 0.0, 1.4, mat("np_s_shrinegold", "#D9A62E", 0.35), sides=8)
    SH.build()
    _sign("saraswati", "np_saraswati.png", (15, -14.55, 5.6), 4.4, 1.5, yaw=0)
    _lib("sel_roti", 13.6, -13.2, 0.35)                                            # prasad plate by the shrine

    # notice board (west)
    NB = Batch("np_s_notice")
    for dx in (-3.4, 3.4):
        NB.box((-15 + dx, -14, 1.9), (0.35, 0.35, 3.8), timber)
    NB.box((-15, -14, 4.6), (8.4, 0.3, 3.6), timber)
    NB.box((-15, -13.8, 4.6), (7.6, 0.14, 3.0), mat("np_s_boardface", "#FBF7EE", 0.85))
    for i in range(6):
        NB.box((-17.6 + (i % 3) * 2.6, -13.65, 3.9 + (i // 3) * 1.4), (1.9, 0.1, 1.1),
               mat("np_s_paper", "#FFFFFF", 0.85) if i % 2 else mat("np_s_papery", "#FDE68A", 0.85))
    NB.build()

    # bicycle lean-to (southwest) + water tap row (east)
    BS = Batch("np_s_bicycle_stand")
    for (dx, dy) in ((-3.2, -1.8), (3.2, -1.8), (-3.2, 1.8), (3.2, 1.8)):
        BS.box((-15 + dx, 5 + dy, 2.6), (0.3, 0.3, 5.2), timber)
    roof = S.box("np_s_leanroof", (-15, 5, 5.5), (8.6, 5.4, 0.3), roofm, bevel=0)
    roof.rotation_euler = (math.radians(-14), 0, 0)
    BS.build()
    _lib("bike", -16.8, 5, 0.35, yaw=88)
    _lib("bike", -14.6, 5.2, 0.35, yaw=95)
    _lib("bike", -12.4, 4.8, 0.35, yaw=82)

    WT = Batch("np_s_taps")
    WT.box((15, 3, 2.8), (5.5, 1.2, 0.4), timber)                                  # stand top
    for dx in (-2.4, 2.4):
        WT.box((15 + dx, 3, 1.4), (0.35, 1.0, 2.8), timber)
    WT.cone((15, 3, 3.0), 1.7, 1.9, 2.4, mat("np_s_tank", "#2563EB", 0.5), sides=14)  # blue water tank
    for i in range(3):
        WT.box((13.4 + i * 1.6, 3.8, 2.2), (0.28, 0.5, 0.9), mat("np_s_tap", "#5B7C8C", 0.4))
        WT.cone((13.4 + i * 1.6, 4.1, 0.35), 0.55, 0.7, 1.0, mat("np_s_bucket", "#2563EB", 0.5), sides=10)
    WT.build()

    # boundary south (low, wide gate gap) + trees + ping in yard + backpacks by gate
    BD = Batch("np_s_boundary")
    BD.box((-11.5, 16, 1.0), (17, 0.55, 2.0), mat("np_s_bwall", "#D8CDB4", 0.9))
    BD.box((11.5, 16, 1.0), (17, 0.55, 2.0), mat("np_s_bwall2", "#D8CDB4", 0.9))
    for gx in (-4.2, 4.2):
        BD.box((gx, 16, 1.9), (0.9, 0.9, 3.8), bluewin)
        BD.cone((gx, 16, 3.8), 1.1, 0.0, 1.0, roofm, sides=4, rot=math.radians(45))
    leaf = mat("np_s_leaf", "#3E7A34", 0.85)
    leaf2 = mat("np_s_leaf2", "#4C8F3E", 0.85)
    for (x, y) in ((-20, 14), (20, 14), (-21, -2), (21, -4)):
        BD.cone((x, y, 0), 0.55, 0.4, 3.4, timber, sides=8)
        BD.cone((x, y, 3.0), 3.4, 0.7, 3.2, leaf if x < 0 else leaf2, sides=9)
    BD.build()
    _lib("ping", -17.5, -6, 0, yaw=12)
    _lib("backpack", -3.2, 13.5, 0.35, yaw=40)
    _lib("backpack", 3.8, 14.2, 0.35, yaw=-25)

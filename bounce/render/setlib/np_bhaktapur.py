"""np_bhaktapur: Bhaktapur Durbar + Pottery Square (2026-12-15, see NEPALI_TOWN.md).

Brick plaza, actors centre. North-centre: Nyatapola, five plinths with guardian
pairs ascending (wrestlers, elephants, lions, griffins, goddesses), five roofs,
gold finial. East: Bhairavnath temple + Peacock Window house. West foreground:
Pottery Square (kick wheels, drying pot rows, domed kiln). SE: Dattatreya
temple + woodcarving stall. Look: day.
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


def _guardian(B, kind, x, y, z, s, mats):
    """Chunky guardian statue pair figure (front +y). kind: wrestler/elephant/lion/griffin/goddess."""
    body_c, dark_c = mats
    if kind == "elephant":
        B.box((x, y, z + 1.5 * s), (2.6 * s, 3.0 * s, 2.4 * s), body_c)
        B.box((x, y + 1.9 * s, z + 2.0 * s), (1.9 * s, 1.2 * s, 1.8 * s), body_c)
        B.box((x, y + 2.6 * s, z + 1.2 * s), (0.55 * s, 0.5 * s, 1.9 * s), body_c)   # trunk
        for sx in (-1, 1):
            B.box((x + sx * 1.25 * s, y + 1.55 * s, z + 2.1 * s), (0.35 * s, 1.1 * s, 1.7 * s), body_c)  # ears
            B.box((x + sx * 0.95 * s, y + 1.2 * s, z + 0.5 * s), (0.7 * s, 0.7 * s, 1.0 * s), body_c)   # legs hint
    elif kind == "lion":
        B.box((x, y, z + 1.4 * s), (1.7 * s, 2.4 * s, 2.2 * s), body_c)
        B.box((x, y + 0.4 * s, z + 2.9 * s), (2.1 * s, 1.8 * s, 1.7 * s), dark_c)      # mane
        B.box((x, y + 1.35 * s, z + 2.7 * s), (1.2 * s, 0.7 * s, 1.1 * s), body_c)     # muzzle
        for sx in (-1, 1):
            B.box((x + sx * 0.6 * s, y + 1.2 * s, z + 0.8 * s), (0.5 * s, 0.5 * s, 1.6 * s), body_c)
    elif kind == "griffin":
        B.box((x, y, z + 1.5 * s), (1.8 * s, 2.6 * s, 2.3 * s), body_c)
        B.box((x, y + 0.9 * s, z + 3.0 * s), (1.3 * s, 1.5 * s, 1.4 * s), body_c)      # head
        B.cone((x, y + 1.9 * s, z + 2.9 * s), 0.45 * s, 0.05, 0.8 * s, dark_c, sides=6)  # beak (cone up; reads blocky)
        for sx in (-1, 1):
            B.box((x + sx * 1.25 * s, y - 0.3 * s, z + 2.2 * s), (0.35 * s, 1.9 * s, 1.5 * s), dark_c, yaw=sx * 18)  # wings
    elif kind == "goddess":
        B.box((x, y, z + 0.9 * s), (1.5 * s, 1.8 * s, 1.8 * s), body_c)          # skirt/seat
        B.box((x, y, z + 2.4 * s), (1.35 * s, 1.1 * s, 1.5 * s), body_c)        # torso
        B.box((x, y, z + 3.5 * s), (0.95 * s, 0.95 * s, 0.95 * s), body_c)      # head
        B.cone((x, y, z + 3.95 * s), 0.65 * s, 0.05, 0.8 * s, dark_c, sides=8)  # crown
    else:  # wrestler
        for sx in (-1, 1):
            B.box((x + sx * 0.45 * s, y, z + 0.8 * s), (0.62 * s, 0.62 * s, 1.6 * s), body_c)  # legs
        B.box((x, y, z + 2.3 * s), (1.9 * s, 1.15 * s, 1.5 * s), body_c)        # torso
        B.box((x, y, z + 3.5 * s), (0.95 * s, 0.95 * s, 0.95 * s), body_c)      # head
        for sx in (-1, 1):
            B.box((x + sx * 1.2 * s, y + 0.25 * s, z + 2.2 * s), (0.5 * s, 0.5 * s, 1.5 * s), body_c)  # arms


def build(rng, lk):
    rng = random.Random(103)
    plane("np_bh_ground", -240, -240, 240, 240, 0.0,
          S._noise_mat("np_bh_paving", "#A9765A", "#9A6A50", scale=65.0, rough=0.95, bump=0.2))
    brick = S._brick_mat("np_bh_brick", "#9E3B2E", "#8A3226", mortar="#CBB9A6", scale=1.5)
    brick2 = S._brick_mat("np_bh_brick2", "#A6533C", "#95502F", mortar="#D8C4AC", scale=1.5)
    tile = S._noise_mat("np_bh_tile", "#6E4A38", "#7D5741", scale=80.0, rough=0.9, bump=0.3)
    timber = mat("np_bh_timber", "#4A2E1B", 0.65)
    dark = mat("np_bh_darkwood", "#2C1D12", 0.75)
    gold = mat("np_bh_gold", "#D9A62E", 0.3)
    stone = S._noise_mat("np_bh_stone", "#8D8578", "#7A7264", scale=28.0, rough=0.9, bump=0.3)

    # ---- Nyatapola: five plinths + guardians + shaft + five roofs
    N = Batch("np_bh_nyatapola")
    cx, cy = -4, -36
    plinth_tops = []
    z = 0.0
    for i in range(5):
        w = 27 - i * 2.4
        d = 24 - i * 2.2
        N.box((cx, cy, z + 1.1), (w, d, 2.2), brick if i % 2 == 0 else brick2)
        z += 2.2
        plinth_tops.append((w, z))
    # front centre stair strip down the plinth faces
    for i in range(10):
        N.box((cx, cy + 12.6 - i * 1.15, 0.55 + i * 1.15), (4.4, 1.6, 1.1), stone)
    # guardian pairs on each plinth front edge
    kinds = ["wrestler", "elephant", "lion", "griffin", "goddess"]
    gmats = {"wrestler": (mat("np_bh_gwrestle", "#B0894A", 0.8), dark),
             "elephant": (mat("np_bh_geleph", "#8D8578", 0.85), dark),
             "lion": (mat("np_bh_glion", "#C98A3E", 0.8), mat("np_bh_glionm", "#7A5230", 0.85)),
             "griffin": (mat("np_bh_ggriff", "#9AA3AD", 0.85), dark),
             "goddess": (mat("np_bh_ggod", "#EFE6D2", 0.85), gold)}
    for i, (w, topz) in enumerate(plinth_tops):
        d = 24 - i * 2.2
        fy = cy + d / 2 - 1.6
        for sx in (-1, 1):
            _guardian(N, kinds[i], cx + sx * (w / 2 - 2.4), fy, topz, 0.72, gmats[kinds[i]])
    # temple shaft + 5 roofs
    shaft_z = z
    N.box((cx, cy, shaft_z + 2.6), (11, 10, 5.2), brick2)
    N.box((cx, cy + 5.2, shaft_z + 2.4), (3.2, 0.4, 4.4), dark)                 # door
    rz = shaft_z + 5.2
    rw = 15.5
    for t in range(5):
        N.cone((cx, cy, rz), rw * 0.72, rw * 0.34, 2.2, tile, sides=4, rot=math.radians(45))
        rz += 3.1
        rw *= 0.80
        if t < 4:
            N.box((cx, cy, rz - 0.9), (rw * 1.05, rw * 0.95, 1.7), brick)
    N.cone((cx, cy, rz - 0.3), 0.55, 0.0, 3.0, gold, sides=8)
    N.build()

    # ---- Bhairavnath (east): broad 3-tier temple
    B2 = Batch("np_bh_bhairavnath")
    bx, by = 21, -34
    B2.box((bx, by, 3.2), (17, 13, 6.4), brick)
    B2.box((bx, by + 6.7, 3.4), (4.4, 0.5, 6.2), timber)
    B2.box((bx, by + 6.9, 3.4), (3.4, 0.3, 5.4), dark)
    B2.cone((bx, by, 6.4), 11.5, 5.0, 2.8, tile, sides=4, rot=math.radians(45))
    B2.box((bx, by, 10.2), (11, 10, 2.0), brick2)
    B2.cone((bx, by, 11.2), 8.6, 3.6, 2.4, tile, sides=4, rot=math.radians(45))
    B2.box((bx, by, 14.6), (7.5, 7, 1.8), brick)
    B2.cone((bx, by, 15.5), 5.6, 1.6, 2.2, tile, sides=4, rot=math.radians(45))
    B2.cone((bx, by, 17.7), 0.5, 0.0, 2.6, gold, sides=8)
    B2.build()
    _sign("bhaktapur", "np_bhaktapur.png", (bx, by + 7.3, 13.2), 8.5, 2.6, yaw=0)

    # ---- Peacock Window house (east, facade facing +y/camera)
    PW = Batch("np_bh_peacockhouse")
    px_, py_ = 25, -16
    PW.box((px_, py_, 6.5), (14, 9, 13), brick2)
    front = py_ + 4.5
    for fl in range(3):
        z = 3.2 + fl * 4.4
        for i in range(4):
            PW.box((px_ - 4.8 + i * 3.2, front + 0.25, z), (2.2, 0.4, 2.9), timber)
            PW.box((px_ - 4.8 + i * 3.2, front + 0.42, z), (1.7, 0.16, 2.4), dark)
    PW.box((px_, front + 0.3, 3.0), (3.4, 0.45, 5.8), timber)
    PW.box((px_, front + 0.48, 3.0), (2.6, 0.22, 5.0), dark)
    PW.box((px_, front + 0.3, 13.6), (14.6, 10.2, 0.7), timber)
    PW.build()
    # peacock window: dark panel + radiating fan blades (individual boxes rotated about Y)
    panel = S.box("np_bh_peacockpanel", (px_, front + 0.55, 8.6), (3.6, 0.3, 4.4), dark, bevel=0.03)
    for i in range(7):
        a = math.radians(-72 + i * 24)
        bx2 = px_ + 1.55 * math.sin(a)
        bz2 = 7.4 + 1.55 * math.cos(a)
        blade = S.box("np_bh_peacockfan", (bx2, front + 0.78, bz2), (0.17, 0.14, 3.1),
                      mat("np_bh_peacockwood", "#6E4A2A", 0.6), bevel=0)
        blade.rotation_euler = (0, -a, 0)
    hub = S.box("np_bh_peacockhub", (px_, front + 0.82, 7.15), (0.85, 0.18, 0.85),
                mat("np_bh_peacockhub", "#A61C24", 0.6), bevel=0.05)
    hub.rotation_euler = (0, math.radians(45), 0)

    # ---- Newari houses north-west row
    HR = Batch("np_bh_houses")
    for (hx, hw, hh) in ((-30, 15, 13), (-44, 13, 11)):
        HR.box((hx, -30, hh / 2), (hw, 10, hh), brick if hx < -35 else brick2)
        HR.box((hx, -30, hh + 1.4), (hw + 1.4, 11.4, 2.4), tile)
        for fl in range(2):
            for i in range(3):
                HR.box((hx - hw * 0.3 + i * hw * 0.3, -24.8, 4 + fl * 5), (2.2, 0.4, 3.0), dark)
    HR.build()

    # ---- Pottery Square (west foreground): kick wheels, drying rows, kiln
    PT = Batch("np_bh_pottery")
    clay = mat("np_bh_clay", "#B08968", 0.85)
    clay2 = mat("np_bh_clay2", "#9A7A5C", 0.9)
    for (wx, wy) in ((-17, -3), (-13.5, -7), (-19, -10)):
        PT.box((wx, wy, 0.8), (1.6, 1.6, 1.6), stone)                            # wheel stand
        PT.cone((wx, wy, 1.6), 1.15, 1.15, 0.35, stone, sides=14)               # stone disc
        PT.cone((wx, wy, 1.95), 0.55, 0.28, 0.9, clay2, sides=10)               # wet clay lump being shaped
    # drying planks with pot rows (inverted cones)
    for row, (py0, px0, n) in enumerate(((-1, -22, 7), (2.5, -21, 6), (-7.5, -24, 5))):
        PT.box((px0 + 4, py0, 0.45), (n * 1.25, 1.6, 0.35), timber)
        for i in range(n):
            PT.cone((px0 + 0.8 + i * 1.25, py0, 0.62), 0.42, 0.26, 0.85, clay if (i + row) % 2 else clay2, sides=9)
    for i in range(8):                                                           # loose pots on the ground
        PT.cone((-10 + i * 1.4, 3.5 + (i % 2) * 1.2, 0), 0.48, 0.30, 1.0, clay, sides=9)
    # domed kiln + firewood
    PT.cone((-25, -16, 0), 3.4, 1.2, 3.8, mat("np_bh_kiln", "#8A6A52", 0.95), sides=12)
    PT.box((-25, -12.9, 1.1), (1.8, 0.5, 2.2), dark)
    for lvl in range(3):
        for i in range(4):
            PT.box((-21.5 + (i % 2) * 0.2, -15 + i * 1.15, 0.55 + lvl * 0.9), (2.6, 0.85, 0.75),
                   mat("np_bh_firewood", "#7A5230", 0.9), yaw=rng.uniform(-5, 5))
    PT.build()

    # ---- Dattatreya temple + woodcarving stall (southeast)
    DT = Batch("np_bh_dattatreya")
    DT.box((27, 3, 3.0), (10, 9, 6), brick)
    DT.cone((27, 3, 6.0), 7.6, 3.4, 2.4, tile, sides=4, rot=math.radians(45))
    DT.box((27, 3, 9.2), (7, 6.5, 1.8), brick2)
    DT.cone((27, 3, 10.1), 5.2, 1.6, 2.0, tile, sides=4, rot=math.radians(45))
    DT.cone((27, 3, 12.1), 0.4, 0.0, 2.0, gold, sides=8)
    DT.box((27, 7.8, 3.0), (3.2, 0.4, 5.4), timber)
    DT.box((27, 8.0, 3.0), (2.4, 0.25, 4.6), dark)
    DT.build()
    WC = Batch("np_bh_woodcarve")
    WC.box((20, 7, 1.5), (6.5, 2.6, 0.35), timber)                                # stall table
    for (dx, dy) in ((-2.9, -1.0), (2.9, -1.0), (-2.9, 1.0), (2.9, 1.0)):
        WC.box((20 + dx, 7 + dy, 0.75), (0.28, 0.28, 1.5), timber)
    for i in range(3):                                                            # miniature carved windows leaning
        wx = 18.2 + i * 1.8
        WC.box((wx, 6.2, 2.3), (1.5, 0.16, 1.9), dark)
        WC.box((wx, 6.05, 2.3), (1.2, 0.10, 1.6), timber)
        WC.box((wx, 6.0, 2.3), (0.14, 0.08, 1.6), dark)
    WC.build()

    # pigeons centre-east
    PG = Batch("np_bh_pigeons")
    greys = ("#9AA3AD", "#C7CED6", "#6B7280", "#F2EDE4")
    for i in range(18):
        PG.box((rng.uniform(6, 18), rng.uniform(-10, 2), 0.25), (0.38, 0.55, 0.42),
               mat("np_bh_pigeon%d" % (i % 4), greys[i % 4], 0.8), yaw=rng.uniform(0, 360))
    PG.build()

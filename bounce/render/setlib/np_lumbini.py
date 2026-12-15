"""np_lumbini: Lumbini sacred garden (2026-12-15, see NEPALI_TOWN.md).

Serene pilgrim garden, actors on the pale central path. North centre: white
Maya Devi temple over exposed red-brick foundation (lumbini sign), Ashoka
pillar west, sacred pond front-left, Bodhi tree east with cloth strips and
seated meditators, votive stupas along the path, prayer-wheel row, shoe rack.
Distant simplified international monastery silhouettes (Myanmar gold pagoda,
China-style roofs, Japan peace stupa) on the far sides. Look: day.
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


def build(rng, lk):
    rng = random.Random(109)
    plane("np_l_ground", -300, -300, 300, 300, 0.0, mat("np_l_lawn", "#6FA85A", 0.95))
    brick = S._brick_mat("np_l_brick", "#9E3B2E", "#8A3226", mortar="#CBB9A6", scale=1.6)
    whitew = mat("np_l_white", "#F6F1E6", 0.85)
    sandstone = mat("np_l_sandstone", "#C9A878", 0.85)
    gold = mat("np_l_gold", "#D9A62E", 0.3)
    dark = mat("np_l_dark", "#2C1D12", 0.75)
    timber = mat("np_l_timber", "#5C4630", 0.7)

    # central pilgrim path (pale slabs south -> north) + hedges
    P = Batch("np_l_path")
    for i in range(9):
        P.box((rng.uniform(-0.4, 0.4), 12 - i * 4.4, 0.16), (5.2, 3.8, 0.3),
              mat("np_l_pathslab", "#EDE4CE", 0.9), yaw=rng.uniform(-3, 3))
    for sx in (-1, 1):
        for i in range(5):
            P.box((sx * 7.5, 8 - i * 7, 0.85), (2.6, 4.6, 1.7), mat("np_l_hedge", "#3E6B34", 0.9))
    P.build()

    # Maya Devi temple: exposed red-brick foundation grid + white temple above
    T = Batch("np_l_mayadevi")
    T.box((0, -30, 1.4), (20, 13, 2.8), brick)
    for gx in (-8, -4, 0, 4, 8):                                            # foundation grid walls front
        T.box((gx, -23.3, 1.4), (0.7, 0.4, 2.8), brick)
    T.box((0, -30, 5.6), (17, 11, 5.6), whitew)
    T.box((0, -30, 8.7), (18.5, 12.5, 0.9), mat("np_l_templerooftrim", "#B08968", 0.8))
    T.box((0, -24.3, 5.4), (4.6, 0.4, 6.4), timber)                           # entrance
    T.box((0, -24.1, 5.4), (3.6, 0.25, 5.6), dark)
    for sx in (-1, 1):
        T.box((sx * 6.2, -24.3, 6.2), (3.0, 0.35, 2.6), dark)
        T.box((sx * 6.2, -24.1, 6.2), (2.3, 0.18, 2.0), mat("np_l_twin", "#9CC8E8", 0.2))
    pitch = math.radians(30)
    slab = 11 / 2 / math.cos(pitch) + 1.2
    T.build()
    for side in (-1, 1):
        r = S.box("np_l_mayaroof", (0, -30 + side * 2.8, 9.1 + 2.7), (19, slab, 0.5),
                  mat("np_l_mayaroof", "#8A5A44", 0.8), bevel=0)
        r.rotation_euler[0] = -side * pitch
    _sign("lumbini", "np_lumbini.png", (0, -24.0, 10.6), 9.5, 2.7, yaw=0)

    # Ashoka pillar west of temple + low fence
    AP = Batch("np_l_ashoka")
    AP.cone((-12, -27, 0.8), 1.5, 1.15, 1.6, sandstone, sides=10)
    AP.cone((-12, -27, 2.2), 1.15, 0.62, 15.5, sandstone, sides=10)
    AP.box((-12, -27, 18.3), (2.2, 2.2, 1.2), sandstone)
    AP.build()
    FN = Batch("np_l_fence")
    for i in range(7):
        FN.box((-15.5 + i * 1.15, -24.6, 1.1), (0.28, 0.28, 2.2), timber)
    FN.box((-12, -24.6, 2.0), (7.6, 0.2, 0.3), timber)
    FN.build()

    # sacred pond front-left (west-south) + votive stupas along path
    PD = Batch("np_l_pond")
    PD.box((-15, -8, 0.55), (11, 8, 1.1), brick)
    PD.box((-15, -8, 1.05), (9.6, 6.6, 0.3), mat("np_l_pondwater", "#4E9E96", 0.08))
    for (sx, sy) in ((-6.5, -2), (6.5, -6), (-6.5, -14), (6.5, -18), (-6.5, -22)):
        PD.box((sx, sy, 0.7), (2.2, 2.2, 1.4), whitew)
        PD.cone((sx, sy, 1.4), 1.15, 0.25, 1.7, whitew, sides=10)
        PD.cone((sx, sy, 3.1), 0.22, 0.0, 0.9, gold, sides=8)
    PD.build()

    # Bodhi tree east with cloth strips + seated meditators
    TR = Batch("np_l_bodhi")
    TR.cone((15, -15, 0), 1.1, 0.65, 7.5, mat("np_l_bark", "#6B4A2F", 0.9), sides=9)
    leaf = mat("np_l_leaf", "#3E7A34", 0.85)
    leaf2 = mat("np_l_leaf2", "#57A047", 0.85)
    TR.cone((15, -15, 7.2), 6.4, 3.4, 3.2, leaf, sides=10)
    TR.cone((15, -15, 9.6), 4.2, 0.8, 3.0, leaf2, sides=10)
    TR.box((15, -15, 0.5), (7.5, 7.5, 1.0), sandstone)                          # platform under tree
    TR.build()
    cols = ("#F2C230", "#F8F3E8", "#D6493B", "#2563EB", "#2E9E4F")
    for i in range(10):
        a = math.radians(i * 36)
        x = 15 + 3.4 * math.cos(a)
        y = -15 + 3.4 * math.sin(a)
        strip = S.box("np_l_clothstrip", (x, y, 7.6), (0.55, 0.07, 2.3 - (i % 3) * 0.35),
                      mat("np_l_cloth%d" % (i % 5), cols[i % 5], 0.85), bevel=0.01)
        strip.rotation_euler = (math.radians(8), 0, -a)
    MD = Batch("np_l_meditators")
    for (mx, my) in ((12.6, -12.6), (17.4, -13.4), (15, -11.8)):
        MD.box((mx, my, 1.35), (1.7, 1.5, 0.7), mat("np_l_medbase", "#D8CDB4", 0.85))   # crossed-leg base
        MD.box((mx, my, 2.45), (1.25, 1.0, 1.5), mat("np_l_medrobe", "#D97A2B", 0.8))    # saffron robe torso
        MD.box((mx, my, 3.5), (0.9, 0.9, 0.9), mat("np_l_medhead", "#C99968", 0.7))       # head
    MD.build()

    # prayer-wheel row in timber frame near temple steps (east) + shoe rack
    PW = Batch("np_l_prayerwheels")
    PW.box((8.5, -20, 2.2), (7.5, 1.1, 0.5), timber)
    PW.box((8.5, -20, 0.4), (7.5, 1.1, 0.5), timber)
    for sx in (5.2, 11.8):
        PW.box((sx, -20, 1.3), (0.45, 1.0, 2.4), timber)
    PW.build()
    for i in range(4):
        _lib("prayer_wheel", 5.9 + i * 1.75, -20, 0.65, yaw=0, scale=0.78)
    SR = Batch("np_l_shoerack")
    for lvl in range(2):
        SR.box((-6.5, -21, 1.0 + lvl * 1.1), (5.5, 1.1, 0.25), timber)
    shoe_cols = ("#A61C24", "#2563EB", "#17181C", "#F2C230")
    for i in range(8):
        SR.box((-8.6 + i * 0.62, -21, 1.35 if i < 4 else 2.45), (0.45, 0.8, 0.35),
               mat("np_l_shoe%d" % (i % 4), shoe_cols[i % 4], 0.7))
    SR.build()

    # distant international monastery silhouettes (simplified)
    IM = Batch("np_l_monasteries")
    # Myanmar-style gold pagoda far west
    IM.cone((-34, -36, 0), 5.5, 3.2, 6, gold, sides=10)
    IM.cone((-34, -36, 6), 3.4, 1.6, 5, gold, sides=10)
    IM.cone((-34, -36, 11), 1.7, 0.2, 4.5, gold, sides=10)
    IM.box((-34, -36, 1.5), (11, 10, 3), whitew)
    # China-style red pillars + white roofs far east
    IM.box((32, -34, 3.0), (12, 9, 6), mat("np_l_chinared", "#A63A2E", 0.7))
    IM.box((32, -34, 6.8), (14, 11, 1.2), whitew)
    IM.box((32, -34, 8.6), (9, 7.5, 2.4), whitew)
    IM.box((32, -34, 10.4), (11, 9.5, 0.9), mat("np_l_chinaroof", "#374151", 0.7))
    IM.cone((32, -34, 11.3), 3.4, 1.4, 2.2, mat("np_l_chinaroof2", "#374151", 0.7), sides=4, rot=math.radians(45))
    # Japan Peace Stupa dome south-east far
    IM.cone((27, 4, 0), 5.2, 2.0, 4.2, whitew, sides=12)
    IM.box((27, 4, 4.6), (2.4, 2.4, 1.6), whitew)
    IM.cone((27, 4, 5.4), 1.1, 0.15, 2.6, gold, sides=10)
    IM.build()

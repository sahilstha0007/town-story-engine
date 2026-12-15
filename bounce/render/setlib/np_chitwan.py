"""np_chitwan: Chitwan Terai grassland (2026-12-15, see NEPALI_TOWN.md).

Flat Terai, actors on the dirt safari track centre. North: Siwalik ridge +
sal forest. West: Tharu mud houses with thatch roofs and hand-painted wall
panels, mustard field, hand pump, grain store. East: Narayani river with sand
bars + sugarcane rows. Jeep on the track, rhino grazing mid-distance, distant
elephant silhouette by the river (background only). Look: day.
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
    rng = random.Random(113)
    plane("np_ct_ground", -320, -320, 320, 320, 0.0,
          S._noise_mat("np_ct_grassland", "#A9A45E", "#978E52", scale=55.0, rough=0.95, bump=0.2))
    timber = mat("np_ct_timber", "#5C4630", 0.7)
    dark = mat("np_ct_dark", "#2C1D12", 0.75)
    thatch = S._noise_mat("np_ct_thatch", "#C9A44A", "#B8933E", scale=70.0, rough=0.95, bump=0.35)
    mudwall = mat("np_ct_mudwall", "#E8DCC2", 0.9)

    # Siwalik ridge far north + sal forest band
    R = Batch("np_ct_ridge")
    S.stepped_wall(R, 0, -78, 340, 13.0, mat("np_ct_siwalik", "#5B7A52", 0.95), depth=16.0, yaw=0, rng=rng, w=(24, 52))
    R.build()
    SF = Batch("np_ct_salforest")
    trunkm = mat("np_ct_saltrunk", "#6B4A2F", 0.9)
    canopym = mat("np_ct_salcanopy", "#2E5B34", 0.9)
    for i in range(16):
        x = -70 + i * 9 + rng.uniform(-2, 2)
        SF.cone((x, -56 + rng.uniform(-3, 3), 0), 0.8, 0.5, 9, trunkm, sides=7)
        SF.cone((x, -56, 8.2), 5.2, 1.2, 5.5, canopym, sides=8)
    SF.build()

    # dirt safari track (gentle S-curve segments through centre)
    TK = Batch("np_ct_track")
    trackm = mat("np_ct_track", "#C4A878", 0.95)
    for i, (tx, ty, yaw) in enumerate(((0, 16, 0), (1, 8, 6), (2, 0, 10), (2.5, -8, 14), (5, -16, 20), (9, -24, 26))):
        TK.box((tx, ty, 0.14), (5.2, 9.5, 0.28), trackm, yaw=yaw)
    TK.build()

    # mustard field west-south + sugarcane rows east-back
    MF = Batch("np_ct_mustard")
    MF.box((-24, 7, 0.18), (26, 15, 0.35), mat("np_ct_mustard", "#E3B81E", 0.7))
    MF.build()
    SC = Batch("np_ct_sugarcane")
    canem = mat("np_ct_cane", "#4C8F3E", 0.9)
    for row in range(4):
        for i in range(9):
            SC.cone((22 + row * 2.4, -14 - i * 1.9 + rng.uniform(-0.4, 0.4), 0), 0.34, 0.10, 5.2, canem, sides=6)
    SC.build()

    # Tharu houses west row: mud walls, deep thatch, verandah posts, painted panels
    TH = Batch("np_ct_tharu")
    for (hx, hy) in ((-19, -13), (-21, -2)):
        TH.box((hx, hy, 2.6), (12, 7, 5.2), mudwall)
        TH.cone((hx, hy, 5.2), 8.6, 2.2, 3.4, thatch, sides=4, rot=math.radians(45))   # deep thatch cap
        for px in (-4.5, -1.5, 1.5, 4.5):
            TH.box((hx + px, hy + 4.4, 1.9), (0.35, 0.35, 3.8), timber)                 # verandah posts front
        TH.box((hx - 2.5, hy + 3.6, 2.4), (2.6, 0.25, 4.2), dark)                        # door
        # hand-painted wall panel: white ground + simple peacock/flower blocks
        TH.box((hx + 2.8, hy + 3.58, 2.8), (4.6, 0.18, 2.6), mat("np_ct_panel", "#F8F3E8", 0.85))
        TH.box((hx + 2.0, hy + 3.72, 3.3), (1.1, 0.10, 1.1), mat("np_ct_paint_r", "#A61C24", 0.7))
        TH.box((hx + 3.4, hy + 3.72, 3.1), (0.9, 0.10, 0.9), mat("np_ct_paint_g", "#1E7A46", 0.7))
        TH.box((hx + 2.7, hy + 3.72, 2.1), (0.8, 0.10, 0.7), mat("np_ct_paint_b", "#17181C", 0.7))
        TH.cone((hx + 4.8, hy + 2.5, 0), 1.3, 0.3, 2.8, thatch, sides=10)               # grain store with thatch top
        TH.box((hx + 4.8, hy + 2.5, 1.2), (2.2, 2.2, 2.4), mudwall)
    # hand pump by the first house
    TH.box((-11.5, -9.5, 1.6), (0.4, 0.4, 3.2), mat("np_ct_pump", "#5B7C8C", 0.45))
    TH.box((-11.5, -8.9, 3.0), (0.3, 1.1, 0.3), mat("np_ct_pump2", "#5B7C8C", 0.45))
    TH.box((-11.9, -9.9, 2.5), (1.5, 0.22, 0.22), mat("np_ct_pumphandle", "#374151", 0.5))
    TH.build()

    # river east-north + sand bars + canoe
    RV = Batch("np_ct_river")
    RV.box((34, -30, 0.18), (52, 15, 0.35), mat("np_ct_riverwater", "#7FB0B5", 0.12), yaw=-18)
    for (sx, sy, sw) in ((26, -24, 9), (40, -33, 12), (30, -37, 8)):
        RV.box((sx, sy, 0.3), (sw, 3.2, 0.5), mat("np_ct_sandbar", "#E3D3AC", 0.95), yaw=-18)
    RV.build()
    _lib("boat", 27, -25, 0.35, yaw=58, scale=0.92)

    # elephant grass clumps flanking the track (sides only, centre sightline clear)
    EG = Batch("np_ct_elephantgrass")
    grassm = mat("np_ct_egrass", "#B8B45E", 0.9)
    grassm2 = mat("np_ct_egrass2", "#9AA84E", 0.9)
    for i in range(26):
        side = -1 if i % 2 == 0 else 1
        x = side * rng.uniform(17, 27)
        y = rng.uniform(-18, 8)
        h = rng.uniform(3.2, 4.8)
        EG.cone((x, y, 0), rng.uniform(0.6, 1.0), 0.12, h, grassm if i % 3 else grassm2, sides=7)
    EG.build()

    # distant elephant silhouette by the river (background only)
    EL = Batch("np_ct_elephant")
    grey = mat("np_ct_elegrey", "#8A8F96", 0.9)
    EL.box((40, -42, 3.6), (4.2, 7.5, 3.8), grey)
    EL.box((40, -37.2, 3.9), (3.2, 2.2, 3.2), grey)
    EL.box((40, -35.6, 2.8), (0.9, 1.2, 3.4), grey)                                 # trunk hint
    for sx in (-1, 1):
        EL.box((40 + sx * 2.2, -37.6, 4.0), (0.4, 1.8, 2.6), grey)                  # ears
        EL.box((40 + sx * 1.5, -40.5, 1.2), (1.1, 1.1, 2.4), grey)                 # legs
        EL.box((40 + sx * 1.5, -43.5, 1.2), (1.1, 1.1, 2.4), grey)
    EL.build()

    # jeep on the track + rhino grazing mid-distance east + park sign (west side, clear of the rhino sightline)
    _lib("jeep", 7, -22, 0, yaw=168)
    _lib("rhino", 12, -18, 0, yaw=-35)
    SG = Batch("np_ct_signposts")
    for dx in (-3.4, 3.4):
        SG.box((-9 + dx, -8, 1.7), (0.35, 0.35, 3.4), timber)
    SG.build()
    _sign("chitwan", "np_chitwan.png", (-9, -7.7, 4.0), 8.0, 2.4, yaw=0)
    _lib("doko", -13.5, -6, 0, yaw=150, scale=0.9)

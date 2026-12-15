"""np_pahad: hill viewpoint (2026-12-15, see NEPALI_TOWN.md).

Actors on a gravel viewpoint platform at a hilltop. North: layered green
ridges falling away (stepped walls), a tiny village cluster on the far slope,
snow peaks on the horizon. West: terraced slope + mini pagoda shrine. East:
pine slope + tea cart. Pahad sign board, bench, prayer flags shrine-to-sign.
Look: day.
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


def _flag_string(B, p0, p1, sag=1.6, n=10):
    dark = mat("np_pwire", "#23262B", 0.6)
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
                    p0[2] + (p1[2] - p0[2]) * t - sag * 4 * t * (1 - t)))
    yaw = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    for i in range(n):
        (x0, y0, z0), (x1, y1, z1) = pts[i], pts[i + 1]
        _seg3d("np_pwire_seg", (x0, y0, z0), (x1, y1, z1), 0.07, dark)
        B.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - 0.55), (1.15, 0.06, 0.85),
              mat("np_pflag%d" % (i % 5), FLAG_COLS[i % 5], 0.75), yaw=yaw)


def build(rng, lk):
    rng = random.Random(89)
    plane("np_p_ground", -400, -400, 400, 400, 0.0, S.grass_mat("np_p_grass"))
    stone = S._noise_mat("np_p_stone", "#8D8578", "#786F62", scale=26.0, rough=0.92, bump=0.3)
    timber = mat("np_p_timber", "#5C4630", 0.7)
    dark = mat("np_p_dark", "#2C1D12", 0.75)
    gold = mat("np_p_gold", "#D9A62E", 0.3)
    tile = S._noise_mat("np_p_tile", "#6E4A38", "#7D5741", scale=80.0, rough=0.9, bump=0.3)

    # ---- layered ridges falling north (stepped walls) + far snow peaks
    R = Batch("np_p_ridges")
    ridge1 = mat("np_p_ridge1", "#4C7A3E", 0.9)
    ridge2 = mat("np_p_ridge2", "#5B85A0", 0.9)
    ridge3 = mat("np_p_ridge3", "#7E97AD", 0.9)
    S.stepped_wall(R, 0, -38, 260, 10.0, ridge1, depth=10.0, yaw=0, rng=rng, w=(14, 30))
    S.stepped_wall(R, -20, -70, 320, 16.0, ridge2, depth=14.0, yaw=0, rng=rng, w=(20, 44))
    S.stepped_wall(R, 10, -108, 380, 22.0, ridge3, depth=18.0, yaw=0, rng=rng, w=(26, 60))
    snow_m = mat("np_p_snow", "#F4F8FB", 0.7)
    for (px, pr, ph) in ((-70, 36, 36), (0, 46, 44), (75, 38, 38)):
        R.cone((px, -150, 0), pr, pr * 0.2, ph, snow_m, sides=7)
    R.build()

    # tiny village cluster on the far NE slope
    V = Batch("np_p_farvillage")
    wall_cols = ("#F2EDE4", "#B4653A", "#E8DCC2", "#9E3B2E")
    for i in range(9):
        vx = 30 + rng.uniform(-9, 9)
        vy = -45 + rng.uniform(-4, 4)
        vw, vh = rng.uniform(3.2, 4.6), rng.uniform(2.6, 3.6)
        V.box((vx, vy, 10.0 + vh / 2), (vw, vw * 0.8, vh), mat("np_p_fvw%d" % (i % 4), wall_cols[i % 4], 0.9))
        V.cone((vx, vy, 10.0 + vh), vw * 0.72, vw * 0.2, 1.4, tile, sides=4, rot=math.radians(45))
    V.build()

    # ---- terraced west slope (descending bands away from viewpoint)
    T = Batch("np_p_terraces")
    tgreen = mat("np_p_tgreen", "#5CA653", 0.9)
    tgdal = mat("np_p_tgold", "#C9A44A", 0.9)
    for i in range(5):
        top_z = 3.2 - i * 0.75
        x = -19 - i * 5.5
        T.box((x, -8 - i * 2, top_z / 2), (5.2, 34, top_z), stone)
        T.box((x, -8 - i * 2, top_z + 0.18), (5.4, 34.4, 0.4), tgdal if i % 2 else tgreen)
    T.build()

    # ---- viewpoint platform + path + retaining stones south edge
    VP = Batch("np_p_viewpoint")
    VP.cone((0, 0, 0), 13, 13, 0.5, mat("np_p_gravel", "#B8A88F", 0.95), sides=18)
    VP.box((0, 14.5, 0.4), (15, 13, 0.3), mat("np_p_path", "#CBB98F", 0.95))
    for i in range(11):
        VP.box((-11 + i * 2.2, 12.8, 0.55), (1.9, 1.0, 0.7), stone, yaw=rng.uniform(-8, 8))
    VP.build()

    # ---- mini pagoda shrine (west edge of viewpoint)
    SH = Batch("np_p_shrine")
    sx, sy = -8.5, -4
    SH.box((sx, sy, 1.6), (5.5, 5, 3.2), S._brick_mat("np_p_shrinebrick", "#9E3B2E", "#8A3226", mortar="#CBB9A6", scale=2.0))
    SH.box((sx, sy + 2.6, 1.9), (2.4, 0.35, 3.0), dark)
    SH.box((sx, sy + 2.75, 2.2), (0.5, 0.15, 0.9), gold)
    SH.cone((sx, sy, 3.2), 4.6, 1.8, 2.2, tile, sides=4, rot=math.radians(45))
    SH.box((sx, sy, 5.9), (3.4, 3.4, 1.1), mat("np_p_shrineup", "#EFE6D2", 0.85))
    SH.cone((sx, sy, 6.4), 3.2, 0.9, 1.9, tile, sides=4, rot=math.radians(45))
    SH.cone((sx, sy, 8.3), 0.35, 0.0, 1.8, gold, sides=8)
    SH.build()
    _sign("pahad", "np_pahad.png", (5.5, -8.5, 3.6), 8.5, 2.6, yaw=0)
    SG = Batch("np_p_signposts")
    for dx in (-3.6, 3.6):
        SG.box((5.5 + dx, -8.8, 1.6), (0.35, 0.35, 3.4), timber)
    SG.box((9, -1, 1.1), (4.6, 1.4, 0.5), stone)                                 # viewpoint bench
    SG.box((9, -1.6, 2.1), (4.6, 0.35, 1.1), timber)
    SG.build()

    # ---- pine slope east + lone broad tree west
    TR = Batch("np_p_trees")
    leaf, trunk = mat("np_p_leaf", "#2F6B48", 0.85), mat("np_p_trunk", "#5A3A28", 0.9)
    for i in range(14):
        S.lowpoly_pine(TR, rng.uniform(16, 34), rng.uniform(-26, 6), rng.uniform(1.1, 2.0), leaf, trunk,
                       rot=rng.uniform(0, 1))
    TR.cone((-17, 6, 0), 0.8, 0.5, 6.0, trunk, sides=8)
    TR.cone((-17, 6, 5.4), 5.6, 2.8, 3.0, mat("np_p_broadleaf", "#3E7A34", 0.85), sides=10)
    TR.cone((-17, 6, 7.8), 3.4, 0.6, 2.6, leaf, sides=10)
    TR.build()

    # ---- tea cart east edge + flags shrine->sign
    TC = Batch("np_p_teacart")
    TC.box((14, 3, 2.0), (5.5, 3.2, 0.4), timber)
    TC.box((14, 3, 1.1), (4.6, 2.6, 1.5), mat("np_p_cartbody", "#8B5A2B", 0.7))
    for sx2 in (-1, 1):
        TC.box((14 + sx2 * 2.2, 3, 0.8), (0.3, 1.6, 1.6), dark)
    for (dx, dy) in ((-2.4, -1.3), (2.4, -1.3), (-2.4, 1.3), (2.4, 1.3)):
        TC.box((14 + dx, 3 + dy, 3.2), (0.16, 0.16, 3.6), timber)
    TC.cone((14, 3, 5.0), 4.6, 0.4, 1.1, mat("np_p_canopy", "#A61C24", 0.8), sides=8)
    TC.build()
    _lib("kettle", 13.2, 3, 2.2, scale=0.9)
    _lib("plastic_chair", 11.5, 5.5, 0, yaw=160)
    FL = Batch("np_p_flags")
    _flag_string(FL, (sx, sy, 9.6), (5.5, -8.5, 5.2), sag=1.5, n=10)
    FL.build()
    _lib("doko", -6.5, 4.5, 0.5, yaw=190, scale=0.9)

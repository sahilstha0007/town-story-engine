"""np_buspark: Kathmandu New Bus Park / tempo stand (2026-12-15, NEPALI_TOWN.md).

Long concrete boarding apron centre. North: terminal building with ticket
counter row + buspark sign. Buses angled nose-in along both sides (destination
boards), microbus, rows of green-white safa tempos foreground-east, traffic
police booth, porter dokos stacked with luggage, tea stall west. Look: day.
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
    rng = random.Random(107)
    plane("np_bp_ground", -260, -260, 260, 260, 0.0, S.asphalt_mat("np_bp_asphalt"))
    timber = mat("np_bp_timber", "#5C4630", 0.7)
    dark = mat("np_bp_dark", "#23262B", 0.6)

    # apron bay lines (faded white/yellow)
    L = Batch("np_bp_lines")
    lw = mat("np_bp_line", "#E8E4DA", 0.85)
    ly = mat("np_bp_liney", "#D9B44A", 0.85)
    for i in range(5):
        L.box((-24 + i * 12, -12, 0.06), (0.35, 26, 0.12), lw if i % 2 else ly)
    L.box((0, 2, 0.06), (70, 0.35, 0.12), lw)
    L.build()

    # terminal building north: counter row + sign + roof slab
    TB = Batch("np_bp_terminal")
    TB.box((0, -32, 6), (56, 9, 12), mat("np_bp_termwall", "#D8CDB4", 0.85))
    TB.box((0, -32, 12.4), (58, 11, 0.9), mat("np_bp_termroof", "#7A4A3A", 0.8))
    for i in range(6):
        cx = -22.5 + i * 9
        TB.box((cx, -27.2, 3.4), (6.5, 0.5, 6.8), mat("np_bp_counterdark", "#2C3E55", 0.7))
        TB.box((cx, -26.9, 5.6), (5.5, 0.3, 2.2), mat("np_bp_counterglass", "#FFE9B0", 0.3, emit=0.35))
        TB.box((cx, -27.1, 7.6), (7.0, 0.4, 0.5), timber)
    # route / destination pillars along the apron
    for i, px in enumerate((-16, -8, 8, 16)):
        TB.box((px, -16, 4.2), (0.7, 0.7, 8.4), dark)
        TB.box((px, -16, 8.8), (2.6, 0.5, 1.3), mat("np_bp_route%d" % i, ("#A61C24", "#1D4E9E", "#14532D", "#6E3A8E")[i], 0.6))
    TB.build()
    _sign("buspark", "np_buspark.png", (0, -27.0, 10.6), 13, 3.0, yaw=0)

    # buses nose-in along both sides + microbus
    _lib("bus", -15, -18, 0, yaw=18)
    _lib("bus", 1, -21, 0, yaw=-6)
    _lib("bus", 18, -17, 0, yaw=165)
    _lib("bus", -22, -4, 0, yaw=78, scale=0.74)

    # tempo stand foreground-east (+x): green-white safa tempos row
    _lib("safa_tempo", 17, 7, 0, yaw=195)
    _lib("safa_tempo", 21, 1, 0, yaw=210)
    _lib("safa_tempo", 15.5, 13, 0, yaw=180)

    # traffic police booth (navy/white cabin, cone roof) centre-east
    TP = Batch("np_bp_trafficbooth")
    TP.box((11, -3, 2.2), (3.4, 3.4, 4.4), mat("np_bp_boothnavy", "#1D2A4E", 0.6))
    TP.box((11, -3, 3.9), (3.6, 3.6, 1.1), mat("np_bp_boothwhite", "#F2F0EC", 0.6))
    TP.box((11, -1.15, 3.6), (2.8, 0.25, 1.6), mat("np_bp_boothglass", "#9CC8E8", 0.15))
    TP.cone((11, -3, 4.4), 3.1, 0.6, 1.9, mat("np_bp_boothroof", "#A61C24", 0.7), sides=8)
    TP.box((11, -3, 6.5), (0.3, 0.3, 0.7), mat("np_bp_boothfin", "#F2C230", 0.5))
    TP.build()

    # porter dokos stacked with luggage + luggage piles + waiting bench
    LG = Batch("np_bp_luggage")
    suit = ("#A61C24", "#2563EB", "#14532D", "#8B6A38", "#6E3A8E")
    for (dx, dy) in ((-9, -4), (-14, 3), (6, 6)):
        for lvl in range(3):
            LG.box((dx + rng.uniform(-0.3, 0.3), dy + rng.uniform(-0.3, 0.3), 0.75 + lvl * 1.35),
                   (rng.uniform(2.2, 3.0), rng.uniform(1.6, 2.2), 1.25),
                   mat("np_bp_case%d" % ((lvl + int(dx)) % 5), suit[(lvl + int(abs(dx))) % 5], 0.6),
                   yaw=rng.uniform(-14, 14))
    # bench with seated passenger blocks (simple distant figures)
    LG.box((-4, -13, 1.4), (13, 1.8, 0.4), timber)
    for dx in (-5.5, -5.5, 5.5, 5.5):
        LG.box((-4 + dx, -13, 0.7), (0.35, 1.5, 1.4), timber)
    for i, dx in enumerate((-4.2, -1.2, 1.8)):
        pc = ("#6E3A8E", "#2B3A67", "#8A5A2A")[i]
        LG.box((-4 + dx, -13.2, 2.6), (1.5, 1.1, 2.0), mat("np_bp_pass%d" % i, pc, 0.8))      # torso
        LG.box((-4 + dx, -13.2, 4.1), (0.95, 0.95, 0.95), mat("np_bp_passh%d" % i, "#C99968", 0.7))  # head
        LG.box((-4 + dx, -12.4, 1.7), (1.4, 0.9, 0.5), mat("np_bp_passl%d" % i, pc, 0.8))    # lap
    LG.build()
    _lib("doko", -8.2, -2.5, 0, yaw=170)
    _lib("doko", -15.5, 4.5, 0, yaw=205)

    # tea stall west edge + rickshaw by the booth + motorcycle pair east
    TS = Batch("np_bp_tea")
    TS.box((-21, -13, 1.7), (6, 3.4, 3.4), timber)
    TS.box((-21, -13, 3.55), (6.6, 4.0, 0.35), mat("np_bp_teatop", "#C7CED6", 0.4))
    TS.build()
    _lib("kettle", -22.2, -13, 3.75, scale=0.9)
    _lib("mug", -20.2, -12.4, 3.75)
    _sign("chiya2", "np_chiya.png", (-21, -11.2, 6.4), 6.5, 2.0, yaw=0)
    _lib("rickshaw", 12.5, 6.5, 0, yaw=-38)
    _lib("motorcycle", 21, -7, 0, yaw=100)
    _lib("motorcycle", 22.5, -3.5, 0, yaw=88)
    _lib("backpack", -6.5, -11, 0, yaw=30)
    _lib("plastic_chair_red", -19.5, -10.5, 0, yaw=210)

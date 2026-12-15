"""np_pokhara: Pokhara Lakeside / Phewa Lake (2026-12-15, see NEPALI_TOWN.md).

Actors on the lakeside promenade centre. North: turquoise lake with doongaa
boats, Tal Barahi island temple, forested hills, and the twin-pronged
Machhapuchhre (Fishtail) snow peak. East: Lakeside cafes/hotels with balcony
bands + pokhara sign. Paragliders over the lake. Jetty + boat-hire + flower
stall at the promenade edge. Look: day.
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
    rng = random.Random(101)
    plane("np_pk_apron", -300, -300, 300, 300, 0.0,
          S._noise_mat("np_pk_shore", "#B8A88F", "#A99577", scale=50.0, rough=0.95, bump=0.2))
    timber = mat("np_pk_timber", "#5C4630", 0.7)
    gold = mat("np_pk_gold", "#D9A62E", 0.3)
    tile = S._noise_mat("np_pk_tile", "#6E4A38", "#7D5741", scale=80.0, rough=0.9, bump=0.3)

    # ---- lake + reflection strip + far forested hills + Machhapuchhre twin prongs
    LK = Batch("np_pk_lake")
    LK.box((0, -85, 0.10), (340, 150, 0.2), mat("np_pk_water", "#2E8FA3", 0.08))
    LK.box((-18, -95, 0.22), (16, 80, 0.06), mat("np_pk_reflect", "#BFE3E8", 0.25))
    LK.build()
    FH = Batch("np_h_far")
    green = mat("np_pk_hillgreen", "#3E6B45", 0.9)
    green2 = mat("np_pk_hillgreen2", "#527A52", 0.9)
    for i, yy in enumerate((-150, -132)):
        FH.box((0, yy, (6 + i * 5) / 2), (340, 18, 6 + i * 5), green if i == 0 else green2)
    snow_m = mat("np_pk_snow", "#F4F8FB", 0.65)
    rock_blue = mat("np_pk_rockblue", "#6E7F92", 0.9)
    # Machhapuchhre: two pointed prongs with a central notch (not a generic cone)
    FH.cone((-30, -168, 8), 26, 3.5, 46, snow_m, sides=7)
    FH.cone((-13, -168, 8), 21, 2.5, 38, snow_m, sides=7)
    FH.cone((-22, -168, 8), 34, 10, 22, rock_blue, sides=7)
    FH.cone((38, -170, 8), 30, 6, 34, snow_m, sides=7)      # neighbouring Annapurna shoulder
    FH.cone((38, -170, 8), 40, 14, 16, rock_blue, sides=7)
    FH.build()

    # ---- promenade: paved strip, rail posts + rail, lamps, grass bank west
    PR = Batch("np_pk_promenade")
    PR.box((0, 2, 0.22), (90, 20, 0.45), mat("np_pk_pave", "#C4BBA8", 0.9))
    rail_m = mat("np_pk_rail", "#374151", 0.5)
    for i in range(13):
        PR.box((-30 + i * 5, -7.6, 1.5), (0.28, 0.28, 2.2), rail_m)
    PR.box((0, -7.6, 2.65), (62, 0.18, 0.18), rail_m)
    for lx in (-18, -9, 9, 18):
        PR.box((lx, -6.2, 3.0), (0.3, 0.3, 6.0), timber)
        PR.box((lx, -6.2, 6.2), (0.85, 0.85, 0.5), mat("np_pk_lamp", "#FFF3D0", 0.4, emit=0.7))
    PR.box((-24, 8, 0.5), (22, 7, 0.6), mat("np_pk_grassbank", "#5CA653", 0.95))   # grass bank west (foreground-left in az0 is +x; this is -x)
    PR.build()

    # ---- Tal Barahi island temple in the lake
    TB = Batch("np_pk_talbarahi")
    TB.cone((-17, -36, 0), 7.5, 5.5, 2.2, mat("np_pk_islandgreen", "#4C7A3E", 0.9), sides=10)
    TB.box((-17, -36, 3.0), (6.5, 6, 1.8), S._brick_mat("np_pk_tbbrick", "#9E3B2E", "#8A3226", mortar="#CBB9A6", scale=2.0))
    TB.box((-17, -32.8, 3.4), (2.2, 0.35, 3.4), mat("np_pk_tbdoor", "#2C1D12", 0.75))
    TB.cone((-17, -36, 3.9), 5.4, 2.2, 2.4, tile, sides=4, rot=math.radians(45))
    TB.box((-17, -36, 6.6), (3.6, 3.6, 1.0), mat("np_pk_tbupper", "#EFE6D2", 0.85))
    TB.cone((-17, -36, 7.1), 3.6, 1.0, 1.9, tile, sides=4, rot=math.radians(45))
    TB.cone((-17, -36, 9.0), 0.4, 0.0, 2.2, gold, sides=8)
    TB.build()

    # ---- Lakeside cafes/hotels east (+x, screen-left): balcony bands, glass, pergola roofs
    CF = Batch("np_pk_cafes")
    cream = mat("np_pk_cafecream", "#F2EDE4", 0.85)
    glass = mat("np_pk_cafeglass", "#9CC8E8", 0.15)
    for (hx, hy, hw, hh) in ((19, -18, 15, 13), (21, -1, 16, 11)):
        CF.box((hx, hy, hh / 2), (hw, 10, hh), cream)
        CF.box((hx, hy, hh + 0.4), (hw + 1.2, 11.2, 0.8), timber)                 # roof slab / pergola base
        for fl in range(2):
            z = 3.4 + fl * 5.2
            CF.box((hx - hw / 2 - 0.55, hy, z), (0.5, 9.5, 0.35), timber)            # balcony slab west face (toward lake centre)
            CF.box((hx - hw / 2 - 0.75, hy, z - 1.5), (0.25, 9.5, 2.6), glass)       # glass band
            CF.box((hx - hw / 2 - 0.65, hy, z - 0.2), (0.2, 9.5, 0.25), timber)      # balcony rail
        for px in (-3, 0, 3):
            CF.box((hx + px * 1.8, hy - 3, hh + 1.6), (0.3, 0.3, 2.4), timber)       # pergola posts
        CF.box((hx, hy - 3, hh + 2.9), (hw * 0.7, 4.5, 0.3), timber)
    CF.build()
    _sign("pokhara", "np_pokhara.png", (19, -12.7, 12.0), 8.5, 2.6, yaw=0)

    # boat-hire counter (west, -x) + jetsam of life jackets, flower stall by jetty
    BH = Batch("np_pk_boathire")
    BH.box((-18, -5, 1.9), (6.5, 3.4, 3.8), timber)
    BH.box((-18, -5, 4.0), (7.2, 4.0, 0.35), mat("np_pk_hiretop", "#2E8FA3", 0.6))
    for i in range(4):
        BH.box((-20.2 + i * 1.5, -3.2, 1.1), (1.1, 0.8, 2.0), mat("np_pk_lifejacket", "#F06423", 0.7))
    BH.build()
    FS = Batch("np_pk_flowerstall")
    FS.box((12, -3, 1.5), (4.5, 2.4, 0.35), timber)
    for (dx, dy) in ((-2.0, -1.0), (2.0, -1.0), (-2.0, 1.0), (2.0, 1.0)):
        FS.box((12 + dx, -3 + dy, 0.75), (0.25, 0.25, 1.5), timber)
    for i in range(6):
        FS.cone((10.4 + i * 0.65, -3 + (0.7 if i % 2 else -0.7), 1.7), 0.34, 0.14, 0.55,
                mat("np_pk_flower%d" % (i % 2), "#F39C12" if i % 2 else "#F2C230", 0.7), sides=8)
    FS.build()

    # jetty planks into the lake (east) + boats
    JT = Batch("np_pk_jetty")
    JT.box((13, -11, 0.55), (3.2, 8, 0.5), timber)
    for py in (-8.5, -11, -13.5):
        JT.box((11.8, py, 0.3), (0.4, 0.4, 0.9), timber)
        JT.box((14.2, py, 0.3), (0.4, 0.4, 0.9), timber)
    JT.build()
    _lib("boat", -7, -22, 0.2, yaw=28)
    _lib("boat", 9, -30, 0.2, yaw=-18)
    _lib("boat", 17, -13, 0.2, yaw=75)
    _lib("boat", -24, -40, 0.2, yaw=140, scale=0.9)

    # paragliders over the lake
    _lib("paraglider", 22, -58, 24, yaw=25)
    _lib("paraglider", -28, -82, 31, yaw=-15, scale=0.85)

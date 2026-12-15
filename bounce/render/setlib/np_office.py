"""np_office: small Nepali office interior (2026-12-15, see NEPALI_TOWN.md).

Cutaway room, actors centre on grey-blue tile. Two desks face the centre with
computer props (monitor/keyboard/CPU), office chairs behind them, file stacks
and tea mugs on top. North wall: notice board with papers, clock, calendar,
window with bars, Devanagari office sign. Ceiling fan + tube lights overhead,
printer cabinet and inverter box at the edges. Look: room.
"""
import math
import os
import random

import bpy

import proplib
import sets as S
from sets import Batch, mat, plane, cutaway

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SIGN_DIR = os.path.join(ROOT, "assets", "signs")
X0, X1, Y0, Y1, H = -16.0, 16.0, -13.0, 11.0, 13.0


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


def _desk(B, cx, cy, wood, dark, facing):
    """Desk facing centre: facing=+1 desk on west side (user west, screen faces -x after yaw)."""
    top_z = 3.0
    B.box((cx, cy, top_z), (3.4, 6.8, 0.35), wood)
    for (dx, dy) in ((-1.45, -3.1), (1.45, -3.1), (-1.45, 3.1), (1.45, 3.1)):
        B.box((cx + dx, cy + dy, 1.45), (0.35, 0.35, 2.9), dark)
    B.box((cx + facing * 1.55, cy, 1.9), (0.25, 6.4, 2.2), dark)          # modesty panel toward centre
    # file/register stack + papers + mug spot at the far end of the desk
    cols = ("#B91C1C", "#2563EB", "#14532D", "#F2C230")
    for i in range(4):
        B.box((cx - facing * 0.9, cy - 2.5, top_z + 0.35 + i * 0.28), (1.5, 1.9, 0.24),
              mat("np_file%d" % i, cols[i], 0.7), )
    B.box((cx - facing * 0.8, cy + 2.4, top_z + 0.28), (1.7, 2.3, 0.12), mat("np_paper", "#F8F6EF", 0.85))
    B.box((cx + facing * 1.1, cy + 2.2, top_z + 0.45), (0.55, 0.55, 0.3), mat("np_phone", "#17181C", 0.4))


def _office_chair(B, cx, cy, facing, mat_seat, mat_dark):
    """Blocky office chair behind a desk: facing=+1 sits west of desk facing east."""
    B.box((cx, cy, 1.75), (2.0, 2.0, 0.35), mat_seat)
    B.box((cx - facing * 0.95, cy, 3.3), (0.35, 2.0, 2.6), mat_seat)
    B.box((cx, cy, 0.85), (0.35, 0.35, 1.4), mat_dark)
    for (dx, dy) in ((-0.85, -0.85), (0.85, -0.85), (-0.85, 0.85), (0.85, 0.85)):
        B.box((cx + dx, cy + dy, 0.18), (0.16, 0.16, 0.36), mat_dark)


def build(rng, lk):
    rng = random.Random(41)
    plane("np_off_floor", X0 - 40, Y0 - 40, X1 + 40, Y1 + 40, 0.0,
          S.concrete_mat("np_off_tile", "#93A7BC"))
    wallm = mat("np_off_wall", "#EFE9DC", 0.85)
    lowm = mat("np_off_low", "#7A5230", 0.7)
    darkm = mat("np_off_dark", "#374151", 0.6)
    wood = mat("np_off_wood", "#9A6A43", 0.6)
    seatm = mat("np_off_seat", "#1D4E9E", 0.55)

    def wall_group(name, center, size, p, n, extra=None):
        B = Batch(name)
        cx, cy = center
        B.box((cx, cy, 1.6), (size[0], size[1], 3.2), lowm)
        B.box((cx, cy, 3.2 + (H - 3.2) / 2), (size[0], size[1], H - 3.2), wallm)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def north_extra(B):
        # notice board with papers (west-centre of back wall)
        B.box((-7, Y0 + 0.35, 8.2), (8.5, 0.25, 4.2), mat("np_board", "#5C4630", 0.7))
        paper = mat("np_notice", "#F8F6EF", 0.85)
        for i in range(8):
            B.box((-10.2 + (i % 4) * 2.1, Y0 + 0.55, 7.2 + (i // 4) * 2.0), (1.55, 0.12, 1.6),
                  paper if i % 3 else mat("np_notice_y", "#FDE68A", 0.85))
        # window with bars (east section, dark glass inset + bars)
        B.box((9.5, Y0 + 0.30, 8.4), (6.4, 0.3, 4.6), mat("np_offglass", "#9CC8E8", 0.12))
        for i in range(5):
            B.box((7.2 + i * 1.15, Y0 + 0.55, 8.4), (0.16, 0.14, 4.6), darkm)
        B.box((9.5, Y0 + 0.35, 10.85), (6.8, 0.4, 0.35), lowm)
        B.box((9.5, Y0 + 0.35, 5.95), (6.8, 0.4, 0.35), lowm)
        # calendar: red header + white body with grid dots
        B.box((3.2, Y0 + 0.40, 8.6), (2.4, 0.18, 3.2), mat("np_cal", "#F8F6EF", 0.8))
        B.box((3.2, Y0 + 0.52, 9.7), (2.4, 0.10, 1.0), mat("np_calred", "#B91C1C", 0.7))
        for r in range(3):
            for c in range(4):
                B.box((2.45 + c * 0.5, Y0 + 0.55, 8.15 - r * 0.7), (0.32, 0.08, 0.4), darkm)

    wall_group("np_off_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), north_extra)
    wall_group("np_off_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0))
    wall_group("np_off_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0))
    wall_group("np_off_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1, 0, 0), (-1, 0, 0))

    _sign("office", "np_office.png", (0, Y0 + 0.75, 11.6), 9.0, 2.6, yaw=0)

    # clock on back wall east of the sign (individual boxes so the hands can tilt)
    clock_face = S.box("np_clock", (6.2, Y0 + 0.55, 11.5), (2.2, 0.25, 2.2), mat("np_clockface", "#F8F6EF", 0.5), bevel=0.05)
    rim = S.box("np_clockrim", (6.2, Y0 + 0.62, 11.5), (2.45, 0.15, 2.45), darkm, bevel=0.05)
    hour = S.box("np_hourhand", (6.05, Y0 + 0.82, 11.35), (0.16, 0.10, 0.95), darkm, bevel=0)
    hour.rotation_euler = (0, math.radians(38), 0)
    minute = S.box("np_minhand", (6.45, Y0 + 0.82, 11.65), (0.12, 0.10, 1.25), mat("np_redhand", "#B91C1C", 0.5), bevel=0)
    minute.rotation_euler = (0, math.radians(-115), 0)

    # desks + computers + chairs
    D = Batch("np_off_desks")
    _desk(D, -8.5, -1, wood, darkm, facing=+1)
    _desk(D, 8.5, -1, wood, darkm, facing=-1)
    _office_chair(D, -12.3, -1, +1, seatm, darkm)
    _office_chair(D, 12.3, -1, -1, seatm, darkm)
    D.build()
    _lib("computer", -8.8, -0.6, 3.18, yaw=90)
    _lib("computer", 8.8, -1.4, 3.18, yaw=-90)
    _lib("mug", -9.6, 1.4, 3.18)
    _lib("mug", 9.8, 0.6, 3.18)

    # printer cabinet SW + water dispenser NE + plant SE
    E = Batch("np_off_extras")
    E.box((-13.2, 7.5, 1.8), (3.4, 3.0, 3.6), wood)
    E.box((-13.2, 7.5, 3.95), (2.6, 2.0, 0.7), mat("np_printer", "#D8DDE3", 0.45))
    E.box((-13.2, 7.5, 4.35), (1.9, 1.3, 0.12), mat("np_printerpaper", "#F8F6EF", 0.85))
    E.box((13.8, -9.5, 1.4), (1.7, 1.7, 2.8), mat("np_dispenser", "#E8E8E8", 0.4))
    E.cone((13.8, -9.5, 2.8), 0.75, 0.75, 1.9, mat("np_bottle", "#7FB8D8", 0.1), sides=14)
    E.cone((-14.2, -10.5, 0), 1.15, 0.8, 1.5, mat("np_pot", "#B4653A", 0.8), sides=10)
    E.cone((-14.2, -10.5, 1.4), 1.5, 0.4, 2.6, mat("np_plant", "#3E7A34", 0.85), sides=9)
    E.box((14.6, 3.0, 1.1), (1.7, 2.6, 2.2), darkm)                            # inverter battery box
    E.box((14.6, 3.0, 2.35), (1.8, 2.7, 0.3), mat("np_invtop", "#B91C1C", 0.5))
    E.build()
    _lib("plastic_chair", -13.8, 6.5, 0, yaw=-80)
    _lib("plastic_chair_red", -13.8, 3.2, 0, yaw=-95)

    # ceiling + fan + tube lights (cutaway ceiling)
    C = Batch("np_off_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 1, Y1 - Y0 + 1, 0.4), mat("np_off_ceil", "#EDE7D8", 0.85))
    C.box((0, -1, H - 0.7), (0.35, 0.35, 1.2), darkm)
    for i in range(3):
        a = math.radians(i * 120 + 20)
        C.box((2.3 * math.cos(a), -1 + 2.3 * math.sin(a), H - 1.25), (4.4, 1.0, 0.14),
              mat("np_fanblade", "#8A97A5", 0.5), yaw=math.degrees(a))
    C.cone((0, -1, H - 1.7), 0.55, 0.35, 0.8, darkm, sides=12)
    for tx in (-8, 8):
        C.box((tx, -1, H - 0.45), (5.5, 0.7, 0.22), mat("np_tube", "#FFF6E0", 0.3))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    S.point((0, -1, H - 2.2), "#FFE9C4", 700.0, 0.6)
    S.point((-9, 3, 8), "#FFFFFF", 200.0, 1.0)

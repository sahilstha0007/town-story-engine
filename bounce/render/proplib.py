"""Prop library (Blender side): chunky, bevelled, Roblox-style props built from code. Sizes and hand grips:
core/propinfo.py. Every builder makes its parts around a root empty: base at z = 0, front facing +y, 1 unit = 1 stud.

    root = build("cookie_jar")            # -> empty with the parts parented to it
"""
import math
import random

import bmesh
import bpy

import sets as S

_MATS = {}


def _m(color, rough=0.5, emit=0.0, spec=0.35):
    key = (color, rough, emit)
    if key not in _MATS:
        _MATS[key] = S.mat("prop_%s" % color.strip("#"), color, rough, emit, spec)
    return _MATS[key]


class Kit:
    def __init__(self, name):
        self.root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.name = name

    def _ob(self, bm, color, loc, rot, rough, emit, bevel, smooth):
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        me.materials.append(_m(color, rough, emit))
        ob = bpy.data.objects.new(self.name + "_part", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = self.root
        ob.location = loc
        ob.rotation_euler = tuple(math.radians(a) for a in rot)
        if bevel:
            md = ob.modifiers.new("bevel", "BEVEL")
            md.width = bevel
            md.segments = 2
            md.limit_method = "ANGLE"
        return ob

    def box(self, size, loc, color, rot=(0, 0, 0), rough=0.5, emit=0.0, bevel=0.05):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        return self._ob(bm, color, loc, rot, rough, emit, min(bevel, min(size) * 0.3), False)

    def cyl(self, r, h, loc, color, rot=(0, 0, 0), r2=None, sides=24, rough=0.5, emit=0.0, bevel=0.03):
        """Cylinder / frustum centred on loc (axis = local z before rot)."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sides, radius1=r,
                              radius2=r if r2 is None else r2, depth=h)
        return self._ob(bm, color, loc, rot, rough, emit, min(bevel, h * 0.3, r * 0.3), True)

    def torus(self, R, r, loc, color, rot=(0, 0, 0), seg=28, ring=10, rough=0.6, emit=0.0):
        bm = bmesh.new()
        rows = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            row = []
            for j in range(ring):
                b = 2 * math.pi * j / ring
                x = (R + r * math.cos(b)) * math.cos(a)
                y = (R + r * math.cos(b)) * math.sin(a)
                z = r * math.sin(b)
                row.append(bm.verts.new((x, y, z)))
            rows.append(row)
        for i in range(seg):
            for j in range(ring):
                a, b = rows[i][j], rows[(i + 1) % seg][j]
                c, d = rows[(i + 1) % seg][(j + 1) % ring], rows[i][(j + 1) % ring]
                bm.faces.new((a, b, c, d))
        return self._ob(bm, color, loc, rot, rough, emit, 0.0, True)

    def sphere(self, r, loc, color, scale=(1, 1, 1), rough=0.5, emit=0.0):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r)
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
        return self._ob(bm, color, loc, (0, 0, 0), rough, emit, 0.0, True)


# ------------------------------------------------------------------ hand props

def controller(k):
    k.box((1.1, 0.55, 0.32), (0, 0, 0.16), "#2b2f3a", bevel=0.12)
    for sx in (-1, 1):
        k.box((0.36, 0.5, 0.36), (sx * 0.52, -0.15, 0.16), "#2b2f3a", rot=(0, 0, sx * 18), bevel=0.14)
    k.cyl(0.11, 0.12, (-0.28, 0.08, 0.36), "#111318")                           # sticks
    k.cyl(0.11, 0.12, (0.12, -0.1, 0.36), "#111318")
    for (x, y, c) in ((0.38, 0.14, "#ef4444"), (0.48, 0.04, "#3b82f6"), (0.28, 0.04, "#22c55e"), (0.38, -0.06, "#facc15")):
        k.cyl(0.05, 0.06, (x, y, 0.34), c, bevel=0.01)
    k.box((0.3, 0.12, 0.04), (0, 0.12, 0.33), "#60a5fa", emit=0.8, bevel=0.01)  # light bar


def mug(k):
    k.cyl(0.32, 0.8, (0, 0, 0.4), "#f8fafc", sides=24)
    k.cyl(0.27, 0.05, (0, 0, 0.78), "#5b3a1e", bevel=0.0)                       # coffee
    k.torus(0.2, 0.06, (0.36, 0, 0.42), "#f8fafc", rot=(90, 0, 0))
    k.cyl(0.325, 0.12, (0, 0, 0.5), "#ef4444", bevel=0.01)                      # stripe


def knife(k):
    k.box((0.16, 0.8, 0.12), (0, -0.55, 0.06), "#3a2416", bevel=0.05)            # handle
    k.box((0.2, 0.08, 0.16), (0, -0.13, 0.06), "#9ca3af", bevel=0.02)            # bolster
    k.box((0.22, 1.05, 0.03), (0, 0.45, 0.06), "#e5e7eb", rough=0.2, bevel=0.01)  # blade
    k.box((0.12, 0.25, 0.03), (0.04, 0.95, 0.06), "#e5e7eb", rot=(0, 0, 20), rough=0.2, bevel=0.01)


def soda(k):
    k.cyl(0.26, 0.95, (0, 0, 0.475), "#dc2626", sides=24, rough=0.3)
    k.cyl(0.2, 0.05, (0, 0, 0.97), "#d1d5db", rough=0.25)
    k.cyl(0.265, 0.25, (0, 0, 0.55), "#f8fafc", bevel=0.0)                       # label band


def toothbrush(k):
    k.box((0.12, 1.2, 0.1), (0, 0, 0.05), "#38bdf8", bevel=0.04)
    k.box((0.16, 0.32, 0.12), (0, 0.55, 0.15), "#f8fafc", bevel=0.03)            # bristles
    k.box((0.14, 0.2, 0.05), (0, 0.6, 0.24), "#7dd3fc", bevel=0.02)             # toothpaste


def ticket(k):
    k.box((1.0, 0.03, 0.5), (0, 0, 0.25), "#fbbf24", bevel=0.01)
    k.box((0.04, 0.035, 0.5), (0.3, 0, 0.25), "#b45309", bevel=0.0)
    k.box((0.5, 0.035, 0.12), (-0.15, 0, 0.32), "#7c2d12", bevel=0.0)


def remote(k):
    k.box((0.36, 1.2, 0.16), (0, 0, 0.08), "#1f2937", bevel=0.08)
    k.cyl(0.07, 0.04, (0, 0.42, 0.17), "#ef4444", bevel=0.01)
    for i in range(3):
        for j in range(2):
            k.box((0.08, 0.08, 0.03), (-0.07 + j * 0.14, 0.1 - i * 0.16, 0.17), "#9ca3af", bevel=0.01)


def remote_floor(k):
    remote(k)


def cookie(k):
    k.cyl(0.28, 0.12, (0, 0, 0.06), "#c98a4b", sides=20, bevel=0.04)
    rng = random.Random(3)
    for _ in range(5):
        k.box((0.06, 0.06, 0.04), (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0.13), "#3b2314", bevel=0.01)


def pizza_slice(k):
    me = bmesh.new()
    v = [me.verts.new(p) for p in ((-0.5, 0.7, 0), (0.5, 0.7, 0), (0, -0.7, 0))]
    me.faces.new(v)
    ret = bmesh.ops.extrude_face_region(me, geom=me.faces[:])
    for vv in [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]:
        vv.co.z = 0.08
    k._ob(me, "#f59e0b", (0, 0, 0), (0, 0, 0), 0.6, 0.0, 0.02, False)
    k.box((1.0, 0.18, 0.14), (0, 0.66, 0.07), "#d97706", bevel=0.06)             # crust
    for (x, y) in ((-0.15, 0.3), (0.15, 0.25), (0.0, -0.05), (0.05, 0.45)):
        k.cyl(0.09, 0.03, (x, y, 0.1), "#b91c1c", bevel=0.0)                     # pepperoni


def homework(k):
    k.box((1.3, 1.7, 0.08), (0, 0, 0.04), "#2563eb", bevel=0.03)                 # notebook cover
    k.box((1.2, 1.6, 0.04), (0.02, 0, 0.09), "#f8fafc", bevel=0.01)
    for i in range(6):
        k.box((1.0, 0.025, 0.005), (0.05, 0.6 - i * 0.22, 0.112), "#93c5fd", bevel=0.0)
    k.box((0.08, 0.9, 0.08), (0.3, -0.1, 0.16), "#facc15", rot=(0, 0, 30), bevel=0.02)  # pencil


def homework_desk(k):
    for i, (dx, dy, r) in enumerate(((0, 0, 0), (0.25, 0.1, 12), (-0.3, -0.05, -9))):
        k.box((1.2, 1.55, 0.02), (dx, dy, 0.012 + i * 0.022), "#f8fafc", rot=(0, 0, r), bevel=0.0)
    k.box((0.08, 0.9, 0.08), (0.5, 0.2, 0.1), "#facc15", rot=(0, 0, 30), bevel=0.02)


# ------------------------------------------------------------------ table / floor props

def lamp(k):
    k.cyl(0.55, 0.15, (0, 0, 0.075), "#374151", bevel=0.05)
    k.cyl(0.08, 2.2, (0, 0, 1.25), "#9ca3af")
    k.cyl(0.65, 0.8, (0, 0, 2.7), "#fde68a", r2=0.38, rough=0.8, emit=0.6)
    k.sphere(0.2, (0, 0, 2.45), "#fff7d6", emit=2.0)


def lamp_broken(k):
    k.cyl(0.55, 0.15, (-0.6, 0.2, 0.075), "#374151", bevel=0.05)                  # base on its side
    k.cyl(0.08, 2.0, (0.2, -0.1, 0.12), "#9ca3af", rot=(0, 90, 25))               # pole lying down
    k.cyl(0.65, 0.8, (1.2, -0.4, 0.45), "#fde68a", r2=0.38, rot=(80, 0, 40), rough=0.8)   # shade tipped over
    rng = random.Random(7)
    for _ in range(6):                                                             # bulb glass shards
        s = rng.uniform(0.1, 0.22)
        k.box((s, s * 0.7, 0.03), (rng.uniform(-1.2, 1.4), rng.uniform(-1.0, 1.0), 0.02), "#e0f2fe",
              rot=(0, 0, rng.uniform(0, 90)), rough=0.15, bevel=0.0)


def mud(k):
    k.cyl(1.4, 0.04, (0, 0, 0.02), "#5b3a1e", sides=14, rough=0.9, bevel=0.0)
    k.cyl(0.8, 0.045, (1.2, 0.6, 0.022), "#4a2e17", sides=11, rough=0.9, bevel=0.0)
    for i in range(4):                                                              # muddy footprints leading off
        side = 0.35 if i % 2 else -0.35
        k.box((0.45, 0.75, 0.02), (1.6 + i * 0.75, -0.6 + side * 0.3, 0.012), "#5b3a1e", rot=(0, 0, -70), rough=0.9,
              bevel=0.0)


def cookie_jar(k):
    k.cyl(0.6, 1.2, (0, 0, 0.6), "#bfe3f5", rough=0.15, sides=28)                  # glass
    k.cyl(0.66, 0.2, (0, 0, 1.3), "#b45309", sides=28)                             # lid
    k.sphere(0.16, (0, 0, 1.48), "#92400e")
    k.box((0.7, 0.04, 0.35), (0, 0.6, 0.65), "#fef3c7", bevel=0.02)                # label
    k.box((0.5, 0.045, 0.08), (0, 0.61, 0.7), "#b45309", bevel=0.0)


def plates_broken(k):
    rng = random.Random(11)
    for _ in range(9):
        s = rng.uniform(0.3, 0.7)
        x, y = rng.uniform(-1.4, 1.4), rng.uniform(-1.1, 1.1)
        k.box((s, s * 0.6, 0.05), (x, y, 0.03), "#f8fafc", rot=(rng.uniform(-8, 8), 0, rng.uniform(0, 180)), rough=0.7,
              bevel=0.01)
        k.box((s * 0.9, 0.04, 0.055), (x, y + s * 0.25, 0.035), "#2563eb", rot=(0, 0, rng.uniform(0, 180)), bevel=0.0)
    k.cyl(0.5, 0.06, (1.0, -0.8, 0.03), "#f8fafc", r2=0.4, rough=0.7)               # one plate still whole


def tray(k):
    k.box((1.8, 1.3, 0.1), (0, 0, 0.05), "#ff7a59", bevel=0.05)
    for sx in (-1, 1):
        k.box((0.08, 1.3, 0.16), (sx * 0.86, 0, 0.12), "#e8663f", bevel=0.03)
    k.cyl(0.35, 0.08, (-0.45, 0.15, 0.14), "#f8fafc", rough=0.6)                     # plate
    k.sphere(0.24, (-0.45, 0.15, 0.24), "#fbbf24", scale=(1, 1, 0.5))               # mac and cheese
    k.box((0.55, 0.4, 0.22), (0.35, 0.25, 0.21), "#7cb342", bevel=0.06)              # salad cup
    k.box((0.3, 0.3, 0.45), (0.45, -0.35, 0.32), "#f8fafc", bevel=0.05)              # milk carton
    k.box((0.31, 0.31, 0.12), (0.45, -0.35, 0.4), "#3b82f6", bevel=0.02)
    k.box((0.5, 0.35, 0.1), (-0.3, -0.35, 0.15), "#c98a4b", bevel=0.04)              # cookie


def plate_stack(k):
    for i in range(5):
        k.cyl(0.75, 0.08, (0, 0, 0.05 + i * 0.1), "#f8fafc", r2=0.65, rough=0.7)
        k.cyl(0.76, 0.02, (0, 0, 0.08 + i * 0.1), "#60a5fa", bevel=0.0)


def pizza_box(k):
    k.box((2.4, 2.4, 0.3), (0, 0, 0.15), "#d4a373", rough=0.8)
    k.box((2.4, 0.06, 2.4), (0, -1.2, 1.3), "#d4a373", rot=(-15, 0, 0), rough=0.8)  # open lid
    k.box((1.2, 0.07, 0.5), (0, -1.22, 1.6), "#dc2626", rot=(-15, 0, 0), rough=0.8)
    k.cyl(1.05, 0.08, (0, 0, 0.34), "#d97706")
    k.cyl(0.95, 0.06, (0, 0, 0.39), "#f59e0b")
    for a in range(8):
        r = 0.55 if a % 2 else 0.3
        k.cyl(0.13, 0.04, (r * math.cos(a), r * math.sin(a), 0.43), "#b91c1c", bevel=0.0)


def nest(k):
    for i in range(3):
        k.torus(0.7 - i * 0.05, 0.16, (0, 0, 0.18 + i * 0.13), ("#7a5230", "#8b6238", "#6b4423")[i])
    k.cyl(0.62, 0.12, (0, 0, 0.12), "#6b4423")
    for (x, y) in ((-0.18, 0.1), (0.15, 0.12), (0.0, -0.18)):
        k.sphere(0.17, (x, y, 0.32), "#bfdbfe", scale=(1, 1, 1.3))                   # eggs


def night_light(k):
    k.box((0.5, 0.15, 0.5), (0, 0, 0.25), "#f8fafc", bevel=0.06)
    k.sphere(0.2, (0, 0.1, 0.3), "#fff3a0", scale=(1, 0.6, 1), emit=4.0)


def console(k):
    k.box((3.0, 1.4, 1.2), (0, 0, 0.6), "#8b5a2b", rough=0.7)                    # TV stand
    k.box((2.8, 0.25, 1.6), (0, -0.2, 2.0), "#111318", rough=0.3, bevel=0.06)     # TV
    k.box((2.5, 0.05, 1.35), (0, -0.06, 2.0), "#38bdf8", emit=1.2, bevel=0.0)     # game on screen
    k.box((1.6, 0.06, 0.35), (0, -0.04, 2.25), "#22c55e", emit=1.4, bevel=0.0)
    k.box((0.9, 0.8, 0.25), (0.6, 0.1, 1.33), "#f8fafc", bevel=0.06)              # console


def skateboard(k):
    k.box((0.8, 2.6, 0.08), (0, 0, 0.36), "#7c3aed", bevel=0.04)
    k.box((0.78, 2.4, 0.01), (0, 0, 0.405), "#1f2937", bevel=0.0)                 # grip tape
    for y in (-0.85, 0.85):
        k.box((0.6, 0.12, 0.12), (0, y, 0.26), "#9ca3af", bevel=0.02)
        for x in (-0.33, 0.33):
            k.cyl(0.12, 0.12, (x, y, 0.13), "#facc15", rot=(0, 90, 0))


def bike(k):
    for y in (-1.6, 1.6):
        k.torus(0.8, 0.12, (0, y, 0.92), "#111318", rot=(0, 90, 0))
        k.cyl(0.08, 0.2, (0, y, 0.92), "#9ca3af", rot=(0, 90, 0))
        for a in range(0, 180, 45):                                                   # spokes
            k.box((0.03, 1.5, 0.03), (0, y, 0.92), "#d1d5db", rot=(a, 0, 0), bevel=0.0)
    col = "#ef4444"
    k.box((0.14, 2.1, 0.14), (0, 0.1, 1.75), col, rot=(-8, 0, 0), bevel=0.05)        # top tube
    k.box((0.14, 1.8, 0.14), (0, -0.6, 1.25), col, rot=(38, 0, 0), bevel=0.05)        # down tube
    k.box((0.14, 0.14, 1.3), (0, -0.55, 1.55), col, rot=(-15, 0, 0), bevel=0.05)      # seat tube
    k.box((0.14, 0.14, 1.2), (0, 1.35, 1.45), col, rot=(18, 0, 0), bevel=0.05)        # fork
    k.box((0.4, 0.8, 0.14), (0, -0.75, 2.27), "#1f2937", bevel=0.06)                   # seat
    k.box((1.4, 0.12, 0.12), (0, 1.15, 2.2), "#1f2937", bevel=0.04)                    # handlebar
    k.cyl(0.18, 0.2, (0, -0.1, 0.92), "#9ca3af", rot=(0, 90, 0))                        # pedals hub


def swing_set(k):
    wood, rope = "#8b5a2b", "#d6c4a8"
    for x in (-4.8, 4.8):
        for dy in (-1.6, 1.6):
            k.box((0.35, 0.35, 7.3), (x, dy * 0.5, 3.4), wood, rot=(math.degrees(math.atan2(dy, 7.0)) * -1, 0, 0),
                  bevel=0.06)
    k.box((10.0, 0.4, 0.4), (0, 0, 6.9), wood, bevel=0.06)
    for x in (-2.2, 2.2):
        for dx in (-0.55, 0.55):
            k.cyl(0.05, 5.2, (x + dx, 0, 4.25), rope, sides=8)
        k.box((1.4, 0.6, 0.12), (x, 0, 1.6), "#ef4444" if x < 0 else "#3b82f6", bevel=0.04)   # seats


def bleachers(k):
    for i in range(4):
        z = 0.9 + i * 1.0
        y = 2.0 - i * 1.3
        k.box((12.0, 1.0, 0.18), (0, y, z), "#cbd5e1", rough=0.3, bevel=0.03)              # bench plank
        k.box((12.0, 0.12, z - 0.1), (0, y + 0.55, (z - 0.1) / 2), "#64748b", bevel=0.0)      # riser
    for x in (-5.8, -2, 2, 5.8):
        k.box((0.2, 5.4, 0.2), (x, 0.0, 2.2), "#475569", rot=(-37, 0, 0), bevel=0.03)


def stairs(k):
    for i in range(6):
        k.box((5.0, 1.0, 0.5 * (i + 1)), (0, 2.5 - i * 1.0, 0.25 * (i + 1)), "#d6d3d1", rough=0.8, bevel=0.04)
    for x in (-2.6, 2.6):
        k.box((0.15, 6.4, 0.15), (x, 0, 3.4), "#9ca3af", rot=(-26, 0, 0), bevel=0.04)       # rails
        for i in range(4):
            k.box((0.12, 0.12, 1.2), (x, 2.2 - i * 1.6, 0.5 * (2 + i * 1.6) + 0.6), "#9ca3af", bevel=0.03)


# ------------------------------------------------------------------ cooties props (2026-11-19)

def marker(k):
    # chunky cartoon marker (about 1.7x real size, so it reads in a medium shot)
    k.cyl(0.24, 1.9, (0, 0, 0.95), "#f8fafc", sides=16, bevel=0.05)                    # barrel
    k.cyl(0.26, 0.7, (0, 0, 2.15), "#16a34a", sides=16, bevel=0.05)                     # cap
    k.cyl(0.25, 0.3, (0, 0, 0.6), "#16a34a", sides=16, bevel=0.03)                      # colour band
    k.cyl(0.11, 0.24, (0, 0, 2.62), "#16a34a", r2=0.04, sides=12, bevel=0.0)            # nib


def pool_noodle(k):
    k.cyl(0.32, 5.0, (0, 1.9, 0.32), "#f472b6", rot=(90, 0, 0), sides=10, rough=0.7, bevel=0.06)
    k.cyl(0.12, 5.02, (0, 1.9, 0.32), "#be185d", rot=(90, 0, 0), sides=10, bevel=0.0)   # hollow core


def oven_mitt(k):
    k.box((0.75, 0.6, 1.0), (0, 0, 0.5), "#ef4444", rough=0.9, bevel=0.22)
    k.box((0.3, 0.45, 0.55), (0.42, 0.05, 0.62), "#ef4444", rot=(0, 25, 0), rough=0.9, bevel=0.12)  # thumb
    k.box((0.8, 0.65, 0.25), (0, 0, 0.05), "#fde68a", rough=0.9, bevel=0.08)            # cuff


def mailbag(k):
    k.box((1.5, 0.6, 1.2), (0, 0, 0.6), "#1e3a8a", rough=0.8, bevel=0.15)
    k.box((1.52, 0.62, 0.45), (0, 0.02, 1.0), "#1e40af", rough=0.8, bevel=0.1)          # flap
    for i, c in enumerate(("#f8fafc", "#fde68a", "#f8fafc")):                            # letters poking out
        k.box((0.5, 0.06, 0.4), (-0.4 + i * 0.4, -0.1, 1.3), c, rot=(0, 0, 6 - i * 6), bevel=0.01)


def microphone(k):
    k.cyl(0.6, 0.12, (0, 0, 0.06), "#1f2937", sides=20)
    k.cyl(0.07, 4.2, (0, 0, 2.15), "#4b5563", sides=10, bevel=0.0)
    k.cyl(0.12, 0.6, (0, 0.1, 4.35), "#111827", rot=(-25, 0, 0), sides=12)
    k.sphere(0.2, (0, 0.25, 4.65), "#9ca3af", rough=0.3)


def guitar(k):
    """Chunky acoustic guitar held upright: body, sound hole, bridge, neck, headstock."""
    k.box((1.7, 0.5, 1.9), (0, 0, 1.05), "#b06a2e", bevel=0.12)          # body
    k.box((1.25, 0.45, 0.8), (0, 0, 2.05), "#b06a2e", bevel=0.1)          # upper bout
    k.cyl(0.42, 0.1, (0, 0.27, 1.35), "#241407", rot=(90, 0, 0), sides=20)  # sound hole
    k.box((0.95, 0.12, 0.25), (0, 0.3, 0.72), "#5b3a1a", bevel=0.02)      # bridge
    k.box((0.38, 0.3, 1.5), (0.42, 0, 2.75), "#6b4423", rot=(0, 0, -8), bevel=0.03)   # neck
    k.box((0.45, 0.25, 0.6), (0.62, 0, 3.4), "#6b4423", rot=(0, 0, -8), bevel=0.03)   # headstock
    k.box((0.07, 0.06, 2.3), (0.05, 0.3, 1.9), "#d9d9d9", bevel=0.0)      # strings


def soccer_ball(k):
    k.sphere(0.65, (0, 0, 0.65), "#f8fafc", rough=0.4)
    for i in range(12):                                   # small dark patches spread over the whole ball
        th = math.acos(1 - 2 * (i + 0.5) / 12)
        ph = math.pi * (1 + 5 ** 0.5) * i
        x, y, z = math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)
        k.sphere(0.13, (0.6 * x, 0.6 * y, 0.65 + 0.6 * z), "#111827", rough=0.4)


def cereal_bowl(k):
    k.cyl(0.65, 0.5, (0, 0, 0.25), "#60a5fa", r2=0.8, sides=24, bevel=0.04)
    k.cyl(0.72, 0.06, (0, 0, 0.47), "#fef3c7", sides=24, bevel=0.0)                     # milk
    for i in range(9):
        a = i * 0.7
        k.torus(0.1, 0.04, (math.cos(a) * 0.4 * (i % 3) / 2, math.sin(a) * 0.4 * (i % 3) / 2, 0.52),
                ("#f59e0b", "#ef4444", "#22c55e")[i % 3], seg=10, ring=6)
    k.box((0.12, 1.1, 0.06), (0.35, 0.2, 0.62), "#d1d5db", rot=(20, 0, 30), rough=0.25, bevel=0.02)  # spoon


def wedding_arch(k):
    for x in (-3.4, 3.4):
        k.box((0.4, 0.4, 6.0), (x, 0, 3.0), "#f8fafc", bevel=0.08)
    for i in range(9):                                                                   # arched top
        a = math.radians(180 * i / 8)
        k.box((0.5, 0.5, 0.9), (-3.4 * math.cos(a), 0, 6.0 + 1.6 * math.sin(a)), "#f8fafc", rot=(0, -90 + 180 * i / 8, 0), bevel=0.08)
    for i in range(14):                                                                  # flowers
        a = math.radians(180 * i / 13)
        k.sphere(0.32, (-3.4 * math.cos(a), 0.25, 6.0 + 1.6 * math.sin(a)), ("#f9a8d4", "#fde68a", "#f8fafc")[i % 3])
    for x in (-3.4, 3.4):
        for j in range(4):
            k.sphere(0.28, (x, 0.25, 1.2 + j * 1.3), ("#f9a8d4", "#86efac")[j % 2])


def rocking_chair(k):
    wood = "#92400e"
    for x in (-0.9, 0.9):
        k.box((0.2, 2.6, 0.2), (x, 0, 0.15), wood, rot=(0, 0, 0), bevel=0.06)           # rockers
        k.box((0.2, 0.2, 1.4), (x, 0.8, 0.85), wood, bevel=0.05)
        k.box((0.2, 0.2, 3.4), (x, -0.8, 1.9), wood, rot=(-8, 0, 0), bevel=0.05)
        k.box((0.18, 1.6, 0.18), (x, 0.05, 2.3), wood, bevel=0.05)                     # arms
    k.box((2.0, 1.8, 0.25), (0, 0, 1.55), wood, bevel=0.06)                             # seat
    k.box((1.6, 0.18, 2.0), (0, -0.85, 2.9), wood, rot=(-8, 0, 0), bevel=0.06)          # back
    k.box((1.7, 1.5, 0.2), (0, 0.05, 1.75), "#dc2626", rough=0.9, bevel=0.08)           # cushion


def shelf_photo(k):
    k.box((3.0, 0.9, 0.18), (0, 0, 0), "#a16207", bevel=0.04)
    k.box((1.0, 0.12, 1.2), (-0.6, 0.0, 0.7), "#78350f", rot=(-8, 0, 0), bevel=0.04)    # frame
    k.box((0.8, 0.04, 1.0), (-0.6, 0.07, 0.7), "#93c5fd", rot=(-8, 0, 0), bevel=0.0)    # photo
    k.box((0.3, 0.05, 0.45), (-0.6, 0.1, 0.6), "#ef4444", rot=(-8, 0, 0), bevel=0.0)    # kid in the photo
    k.box((0.22, 0.05, 0.22), (-0.6, 0.1, 0.92), "#facc15", rot=(-8, 0, 0), bevel=0.0)


def sandbox(k):
    for (sx, sy, x, y) in ((9.0, 0.6, 0, 3.9), (9.0, 0.6, 0, -3.9), (0.6, 8.4, 4.2, 0), (0.6, 8.4, -4.2, 0)):
        k.box((sx, sy, 0.9), (x, y, 0.45), "#a16207", rough=0.8, bevel=0.08)
    k.box((7.8, 7.2, 0.5), (0, 0, 0.3), "#f2d48a", rough=1.0, bevel=0.0)                # sand
    k.box((1.0, 1.0, 0.8), (-2.5, 1.5, 0.75), "#ef4444", rot=(0, 0, 20), bevel=0.12)    # toy bucket
    k.box((0.4, 1.2, 0.15), (2.0, -1.8, 0.6), "#3b82f6", rot=(10, 0, -30), bevel=0.05)  # spade
    for i in range(5):                                                                   # mounds
        k.sphere(0.9, (-2.6 + i * 1.3, -0.6 + (i % 2) * 1.4, 0.45), "#ebc877", scale=(1, 1, 0.45), rough=1.0)


def slide(k):
    k.box((3.0, 3.0, 0.3), (0, -3.0, 5.0), "#f59e0b", bevel=0.08)                       # deck
    for (x, y) in ((-1.4, -4.4), (1.4, -4.4), (-1.4, -1.6), (1.4, -1.6)):
        k.cyl(0.18, 5.0, (x, y, 2.5), "#2563eb", sides=12)
    for i in range(6):                                                                   # ladder
        k.box((2.0, 0.2, 0.2), (0, -4.6, 0.8 * (i + 1)), "#2563eb", bevel=0.05)
    k.box((2.4, 8.0, 0.25), (0, 2.4, 2.6), "#ef4444", rot=(-35, 0, 0), bevel=0.06)       # chute
    for x in (-1.25, 1.25):
        k.box((0.18, 8.0, 0.6), (x, 2.4, 2.9), "#dc2626", rot=(-35, 0, 0), bevel=0.05)
    for x in (-1.4, 1.4):
        k.box((0.15, 3.0, 0.15), (x, -3.0, 6.2), "#2563eb", bevel=0.04)                 # rails


def jungle_gym(k):
    blue, yel = "#2563eb", "#facc15"
    for x in (-3.0, 0.0, 3.0):
        for y in (-1.5, 1.5):
            k.cyl(0.14, 5.0, (x, y, 2.5), blue, sides=10)
    for z in (1.6, 3.2, 4.8):
        for y in (-1.5, 1.5):
            k.cyl(0.11, 6.0, (0, y, z), yel, rot=(0, 90, 0), sides=10)
        for x in (-3.0, 0.0, 3.0):
            k.cyl(0.11, 3.0, (x, 0, z), yel, rot=(90, 0, 0), sides=10)


def exam_bed(k):
    k.box((2.6, 6.0, 0.5), (0, 0, 2.6), "#93c5fd", rough=0.7, bevel=0.12)                # padded top
    k.box((2.7, 6.1, 0.2), (0, 0, 2.3), "#e5e7eb", bevel=0.05)
    for (x, y) in ((-1.1, -2.6), (1.1, -2.6), (-1.1, 2.6), (1.1, 2.6)):
        k.box((0.25, 0.25, 2.2), (x, y, 1.1), "#9ca3af", bevel=0.04)
    k.box((2.4, 1.6, 0.2), (0, -2.3, 3.1), "#bfdbfe", rot=(-20, 0, 0), bevel=0.08)       # pillow end
    k.box((2.5, 5.8, 0.04), (0, 0.3, 2.87), "#f8fafc", rough=0.9, bevel=0.0)           # paper sheet


def medical_cabinet(k):
    k.box((4.0, 1.6, 3.2), (0, 0, 1.6), "#f8fafc", bevel=0.06)
    k.box((4.1, 1.7, 0.15), (0, 0, 3.25), "#cbd5e1", bevel=0.04)
    for x in (-1.0, 1.0):
        k.box((1.85, 0.06, 2.8), (x, 0.82, 1.6), "#e2e8f0", bevel=0.02)
        k.box((0.12, 0.1, 0.6), (x * 0.2, 0.88, 1.8), "#94a3b8", bevel=0.02)
    k.box((1.2, 0.1, 1.2), (0, 0.85, 4.6), "#f8fafc", bevel=0.04)                       # red cross sign
    k.box((0.8, 0.12, 0.25), (0, 0.9, 4.6), "#ef4444", bevel=0.0)
    k.box((0.25, 0.12, 0.8), (0, 0.9, 4.6), "#ef4444", bevel=0.0)
    k.cyl(0.3, 0.7, (1.3, 0, 3.7), "#fbbf24", sides=12)                                  # jar of lollipops
    for i in range(4):
        k.sphere(0.13, (1.15 + i * 0.1, 0.1 * (i % 2), 4.25), ("#ef4444", "#22c55e", "#3b82f6", "#f472b6")[i])



# ------------------------------------------------------------------ the maze (2026-11-20)

STONE, STONE2, GROOVE, IVY = "#8a8e93", "#9da0a3", "#55595e", "#2f8f3a"


def maze_door(k):
    """One leaf of the great gate: a 36-stud stone slab with iron bands (slides sideways to shut)."""
    k.box((7.4, 2.0, 36.0), (0, 0, 18.0), STONE, rough=0.9, bevel=0.1)
    for z in range(3, 36, 3):
        k.box((7.5, 2.06, 0.18), (0, 0, z), GROOVE, rough=0.9, bevel=0.0)
    for z in (6.0, 18.0, 30.0):
        k.box((7.6, 2.3, 0.8), (0, 0, z), "#3a3f47", rough=0.45, bevel=0.06)
        for x in (-2.8, 0.0, 2.8):
            k.sphere(0.28, (x, 1.18, z), "#2b2f36", rough=0.4)
    k.box((1.2, 0.3, 14.0), (2.4, 1.05, 22.0), IVY, rough=0.9, bevel=0.05)


def maze_slab(k):
    """A moving maze wall segment, 16 long x 3 thick x 36 tall (slides across a hall at night)."""
    k.box((16.0, 3.0, 36.0), (0, 0, 18.0), STONE, rough=0.9, bevel=0.1)
    for z in range(3, 36, 3):
        k.box((16.1, 3.06, 0.18), (0, 0, z), GROOVE, rough=0.9, bevel=0.0)
    k.box((16.6, 3.6, 0.8), (0, 0, 36.4), "#b9bcbf", rough=0.85, bevel=0.05)
    k.box((16.5, 3.5, 1.2), (0, 0, 0.6), "#3f7d36", rough=0.95, bevel=0.05)
    for (x, L) in ((-5.0, 16.0), (3.5, 11.0)):
        k.box((2.2, 3.4, L), (x, 0, 36 - L / 2), IVY, rough=0.9, bevel=0.05)


def door_leaf(k):
    """The tiny door's wooden leaf, hinged at x = 0 and extending to +x (swing it with path yaw)."""
    k.box((3.5, 0.3, 5.5), (1.8, 0, 2.75), "#7c4a24", rough=0.7, bevel=0.06)
    for z in (1.0, 4.4):
        k.box((3.6, 0.42, 0.35), (1.8, 0, z), "#3a3f47", rough=0.45, bevel=0.04)
    k.sphere(0.2, (3.1, 0.28, 2.7), "#facc15", rough=0.3)


def statue_broken(k):
    """A broken stone statue on a pedestal: legs and half a torso standing, the head on the ground."""
    k.box((4.0, 4.0, 2.4), (0, 0, 1.2), STONE2, rough=0.9, bevel=0.15)
    k.box((4.4, 4.4, 0.4), (0, 0, 2.5), STONE, rough=0.9, bevel=0.1)
    for x in (-0.6, 0.6):
        k.box((1.0, 1.0, 3.0), (x, 0, 4.2), STONE2, rough=0.9, bevel=0.1)
    k.box((2.4, 1.2, 2.0), (0, 0, 6.6), STONE2, rough=0.9, bevel=0.1)
    k.box((1.2, 1.1, 0.8), (-0.4, 0.1, 7.9), STONE2, rot=(0, 25, 10), rough=0.9, bevel=0.1)
    k.box((1.0, 1.0, 1.0), (1.5, 0.2, 3.2), STONE2, rot=(30, 10, 0), rough=0.9, bevel=0.1)
    k.box((1.6, 1.6, 1.6), (2.6, 2.0, 0.8), STONE2, rot=(15, 0, 35), rough=0.9, bevel=0.2)
    for x in (2.3, 2.9):
        k.box((0.3, 0.1, 0.3), (x, 2.75, 1.05), "#3b3f45", rot=(15, 0, 35), rough=0.9, bevel=0.0)
    k.box((1.5, 0.35, 6.0), (-1.4, 2.0, 4.0), IVY, rough=0.9, bevel=0.05)


def puddle(k):
    """A dark, shiny puddle with two ripple rings (the stomps make it ripple)."""
    k.cyl(2.2, 0.05, (0, 0, 0.04), "#1e3a5f", rough=0.05, bevel=0.0, sides=28)
    k.cyl(1.4, 0.06, (0.4, -0.5, 0.045), "#27507d", rough=0.04, bevel=0.0, sides=24)
    k.torus(1.0, 0.05, (0.3, 0.2, 0.08), "#9cc3e6", rough=0.1)
    k.torus(1.6, 0.04, (0.3, 0.2, 0.08), "#7ea7cf", rough=0.1)


def fallen_slab(k):
    """A big wall slab fallen against the wall behind it (-y), leaving a low gap underneath to hide in."""
    k.box((9.0, 1.6, 9.5), (0, -1.8, 3.6), STONE, rot=(-48, 0, 0), rough=0.9, bevel=0.12)
    for (x, y, sz) in ((-4.0, 1.2, 1.2), (4.2, 0.8, 1.0), (3.4, 2.0, 0.7), (-3.0, 2.1, 0.6)):
        k.box((sz, sz, sz), (x, y, sz / 2), STONE2, rot=(0, 0, 25), rough=0.9, bevel=0.1)
    k.box((2.0, 0.4, 5.0), (-2.5, -0.2, 6.0), IVY, rot=(-48, 0, 0), rough=0.9, bevel=0.05)


def _maze_lines(k, w, h, y, z0, color="#3b2f2f", seed=3):
    r = random.Random(seed)
    for i in range(7):
        horiz = r.random() < 0.5
        L = r.uniform(0.25, 0.7) * (w if horiz else h)
        x, z = r.uniform(-w / 2 + 0.1, w / 2 - 0.1), r.uniform(z0 - h / 2 + 0.1, z0 + h / 2 - 0.1)
        sx, sz = (L, 0.05) if horiz else (0.05, L)
        x = max(-w / 2 + sx / 2, min(w / 2 - sx / 2, x))
        z = max(z0 - h / 2 + sz / 2, min(z0 + h / 2 - sz / 2, z))
        k.box((sx, 0.02, sz), (x, y, z), color, rough=0.8, bevel=0.0)


def map_paper(k):
    """A hand-drawn paper map of the maze (held up in the fist, face toward +y)."""
    k.box((1.5, 0.04, 1.15), (0, 0, 0.58), "#f3e3bf", rough=0.85, bevel=0.0)
    _maze_lines(k, 1.4, 1.05, 0.03, 0.58)


def map_stack(k):
    """A tall wobbly stack of paper maps (stack several to reach a ceiling)."""
    r = random.Random(9)
    z = 0.0
    while z < 9.6:
        t = r.uniform(0.25, 0.6)
        k.box((2.4, 1.8, t), (r.uniform(-0.15, 0.15), r.uniform(-0.12, 0.12), z + t / 2),
              r.choice(("#f3e3bf", "#efe0bb", "#f8ecd0", "#e9d6aa")), rot=(0, 0, r.uniform(-6, 6)), rough=0.9, bevel=0.0)
        z += t
    k.box((2.0, 0.02, 1.4), (0.1, 0.92, 9.0), "#f3e3bf", rot=(70, 0, 8), rough=0.9, bevel=0.0)


def map_pile(k):
    """Maps spread on a desk, the same corner circled in red on every one (top at z ~0.3)."""
    r = random.Random(4)
    for i in range(6):
        x, y = r.uniform(-1.1, 1.1), r.uniform(-0.6, 0.6)
        k.box((1.5, 1.15, 0.04), (x, y, 0.05 + i * 0.045), "#f3e3bf", rot=(0, 0, r.uniform(-20, 20)), rough=0.9, bevel=0.0)
        k.torus(0.18, 0.025, (x + 0.45, y - 0.3, 0.09 + i * 0.045), "#dc2626", rough=0.6)


def pizza_box_open(k):
    """An open pizza box, lid up, completely empty except crumbs."""
    k.box((2.4, 2.4, 0.3), (0, 0, 0.15), "#d4a373", rough=0.8)
    k.box((2.2, 2.2, 0.04), (0, 0, 0.31), "#c08a5a", rough=0.85, bevel=0.0)
    k.box((2.4, 0.06, 2.4), (0, -1.2, 1.3), "#d4a373", rot=(-15, 0, 0), rough=0.8)
    k.box((1.2, 0.07, 0.5), (0, -1.22, 1.6), "#dc2626", rot=(-15, 0, 0), rough=0.8)
    for (x, y) in ((0.3, 0.2), (-0.5, -0.1), (0.1, -0.6)):
        k.box((0.12, 0.12, 0.06), (x, y, 0.35), "#b45309", rough=0.9, bevel=0.0)


def present(k):
    k.box((1.3, 1.3, 1.3), (0, 0, 0.65), "#e0242c", bevel=0.06)
    k.box((0.32, 1.36, 0.1), (0, 0, 1.32), "#ffffff", bevel=0.01)
    k.box((1.36, 0.32, 0.1), (0, 0, 1.32), "#ffffff", bevel=0.01)
    k.box((0.3, 0.16, 0.22), (-0.22, 0, 1.42), "#ffd23f", rot=(0, 0, 25), bevel=0.03)
    k.box((0.3, 0.16, 0.22), (0.22, 0, 1.42), "#ffd23f", rot=(0, 0, -25), bevel=0.03)


def finish_ribbon(k):
    """Two posts with a finish banner on top and a ribbon across (race finish line)."""
    for x in (-4.0, 4.0):
        k.box((0.35, 0.35, 4.6), (x, 0, 2.3), "#f8fafc", rough=0.5, bevel=0.05)
    k.box((8.4, 0.2, 1.0), (0, 0, 4.3), "#16a34a", rough=0.6, bevel=0.05)
    k.box((8.0, 0.06, 0.14), (0, 0, 2.7), "#ef4444", rough=0.6, bevel=0.0)
    for x in range(-3, 4):
        k.box((0.45, 0.22, 0.45), (x * 1.1, 0.02, 4.3), "#111827" if x % 2 else "#ffffff", rough=0.6, bevel=0.0)


# ------------------------------------------------------------------ nepali town (2026-12-15)

def computer(k):
    """Office desktop on a desk surface: monitor facing +y (user sits +y side), keyboard, mouse, CPU tower."""
    k.box((0.9, 1.5, 0.18), (1.55, -0.25, 0.09), "#1F2733", bevel=0.04)                 # CPU tower
    k.box((0.7, 0.08, 0.9), (0, -0.55, 0.95), "#1F2733", bevel=0.03)                    # monitor neck arm
    k.box((2.9, 0.22, 1.85), (0, -0.62, 1.95), "#11151C", bevel=0.05)                   # monitor slab
    k.box((2.65, 0.06, 1.6), (0, -0.48, 1.95), "#BFE3F5", emit=1.1, bevel=0.0)           # lit screen
    k.box((1.5, 0.05, 0.35), (-0.4, -0.47, 2.35), "#2563EB", emit=0.7, bevel=0.0)        # window bar on screen
    k.box((0.9, 1.3, 0.14), (0, -0.65, 2.75), "#374151", bevel=0.03)                    # monitor top vent hint
    for sx in (-1, 1):
        k.box((0.5, 0.7, 0.45), (sx * 1.15, -0.6, 0.22), "#1F2733", bevel=0.04)         # monitor feet
    k.box((2.3, 0.85, 0.16), (0, 0.55, 0.10), "#2B3442", rot=(6, 0, 0), bevel=0.05)      # keyboard
    for i in range(3):
        k.box((2.0, 0.10, 0.05), (0, 0.32 + i * 0.22, 0.20), "#9AA7B4", rot=(6, 0, 0), bevel=0.0)
    k.sphere(0.22, (1.55, 0.5, 0.16), "#2B3442", scale=(0.75, 1.25, 0.55))              # mouse


def motorcycle(k):
    """Commuter motorcycle (Pulsar-type), front +y, wheels on the ground. Parked or ridden in sets."""
    red, black, chrome, grey = "#A61C24", "#17181C", "#C7CED6", "#4B5563"
    for y in (-1.55, 1.55):
        k.torus(0.60, 0.17, (0, y, 0.62), black, rot=(0, 90, 0))
        k.cyl(0.20, 0.22, (0, y, 0.62), grey, rot=(0, 90, 0))
        for a in range(0, 180, 60):
            k.box((0.05, 1.05, 0.05), (0, y, 0.62), "#9AA7B4", rot=(a, 0, 0), bevel=0.0)
    k.box((0.72, 1.15, 0.72), (0, -0.15, 0.95), "#39404A", bevel=0.08)                  # engine block
    k.box((0.62, 1.55, 0.55), (0, 0.42, 1.52), red, rot=(-10, 0, 0), bevel=0.14)         # fuel tank
    k.box((0.58, 1.25, 0.30), (0, -1.05, 1.48), black, rot=(4, 0, 0), bevel=0.10)        # seat
    k.box((0.52, 0.95, 0.10), (0, -1.15, 1.78), red, bevel=0.03)                        # rear cowl
    k.box((0.14, 0.14, 1.65), (0, 1.28, 1.45), chrome, rot=(24, 0, 0), bevel=0.03)       # front fork
    k.box((1.30, 0.12, 0.12), (0, 1.12, 2.18), black, bevel=0.04)                       # handlebar
    for sx in (-1, 1):
        k.box((0.08, 0.08, 0.55), (sx * 0.58, 1.10, 2.42), chrome, bevel=0.02)          # mirror stalks
        k.box((0.34, 0.06, 0.24), (sx * 0.58, 1.06, 2.72), "#1F2733", bevel=0.03)       # mirrors
    k.sphere(0.20, (0, 1.52, 1.78), "#FFF3B0", emit=0.8)                               # headlight
    k.cyl(0.11, 1.5, (0.42, -0.55, 0.62), chrome, rot=(88, 0, 0))                       # exhaust
    k.box((0.66, 1.15, 0.09), (0, -1.62, 1.28), red, rot=(18, 0, 0), bevel=0.03)         # rear mudguard
    k.box((0.50, 0.08, 0.38), (0, -2.05, 1.05), "#F8FAFC", bevel=0.02)                  # number plate
    k.cyl(0.05, 1.1, (-0.38, -0.45, 0.42), grey, rot=(0, 0, 32))                        # side stand


def kettle(k):
    """Chiya kettle on a small stove (tea shop / kitchen)."""
    k.cyl(0.62, 0.85, (0, 0, 0.42), "#374151", sides=18)
    k.cyl(0.45, 0.10, (0, 0, 0.88), "#111318", sides=18)
    k.sphere(0.52, (0, 0, 1.28), "#C7CED6", scale=(1, 1, 0.82))                        # kettle body
    k.cyl(0.20, 0.18, (0, 0, 1.66), "#9AA7B4", sides=14)
    k.sphere(0.11, (0, 0, 1.80), "#111318")
    k.cyl(0.09, 0.62, (0.48, 0.08, 1.42), "#C7CED6", rot=(55, 0, -38), sides=12)        # spout
    k.torus(0.34, 0.05, (0, -0.10, 1.62), "#111318", rot=(0, 65, 0))                   # handle


def momo_steamer(k):
    """Stack of aluminium momo steamers with a side plate of momos + chutney pot."""
    for i in range(3):
        k.cyl(0.88, 0.42, (0, 0, 0.28 + i * 0.46), "#C7CED6", sides=24)
        k.torus(0.88, 0.045, (0, 0, 0.48 + i * 0.46), "#9AA7B4")
    k.cyl(0.88, 0.14, (0, 0, 1.72), "#AEB8C2", r2=0.25, sides=24)                       # lid
    k.sphere(0.12, (0, 0, 1.84), "#111318")
    k.cyl(0.75, 0.08, (1.35, 0.55, 0.06), "#F8FAFC", sides=22)                          # plate
    for (x, y) in ((1.05, 0.35), (1.35, 0.30), (1.65, 0.42), (1.20, 0.72), (1.55, 0.75)):
        k.sphere(0.21, (x, y, 0.20), "#FFF6E8", scale=(1, 1, 0.62))
        k.sphere(0.07, (x, y, 0.36), "#F3E2C7", scale=(1, 1, 0.6))
    k.cyl(0.26, 0.34, (1.35, -0.55, 0.17), "#B91C1C", sides=16)                         # chutney pot
    k.cyl(0.22, 0.06, (1.35, -0.55, 0.36), "#DC2626", sides=16)


def _plastic_chair(k, color):
    k.box((1.55, 1.45, 0.16), (0, 0, 1.32), color, bevel=0.06)
    for (x, y) in ((-0.62, -0.58), (0.62, -0.58), (-0.62, 0.58), (0.62, 0.58)):
        k.box((0.18, 0.18, 1.32), (x * 1.06, y * 1.06, 0.66), color, rot=(y * 4, x * -4, 0), bevel=0.04)
    for x in (-0.62, 0.62):
        k.box((0.16, 0.16, 1.75), (x, -0.66, 2.20), color, rot=(-7, 0, 0), bevel=0.04)
    k.box((1.45, 0.14, 0.42), (0, -0.76, 2.95), color, rot=(-7, 0, 0), bevel=0.05)
    k.box((1.45, 0.14, 0.34), (0, -0.70, 2.35), color, rot=(-7, 0, 0), bevel=0.05)


def plastic_chair(k):
    _plastic_chair(k, "#2563EB")


def plastic_chair_red(k):
    _plastic_chair(k, "#DC2626")


def doko(k):
    """Bamboo doko basket (frustum) with woven bands + carrying straps."""
    k.cyl(0.62, 1.55, (0, 0, 0.78), "#B0894A", r2=0.98, sides=14)
    k.cyl(0.88, 0.10, (0, 0, 1.52), "#3A2A16", sides=14)                       # dark open mouth
    for z, r in ((0.35, 0.72), (0.80, 0.85), (1.25, 0.96)):
        k.torus(r, 0.055, (0, 0, z), "#8B6A38")
    k.torus(0.98, 0.07, (0, 0, 1.55), "#6E5329")
    for sx in (-1, 1):
        k.box((0.14, 0.08, 1.15), (sx * 0.55, 0.78, 1.05), "#7A4A21", rot=(18, 0, sx * 10), bevel=0.03)


def gagri(k):
    """Metal gagri water pot (brass/steel) for kitchen tap corner."""
    k.sphere(0.62, (0, 0, 0.60), "#B08D4F", scale=(1, 1, 0.95))
    k.cyl(0.34, 0.42, (0, 0, 1.18), "#B08D4F", r2=0.40, sides=18)
    k.torus(0.40, 0.06, (0, 0, 1.38), "#8A6D3B")
    k.sphere(0.30, (0.52, 0, 0.88), "#B08D4F", scale=(0.55, 1, 1))


def silauta(k):
    """Silauta grinding stone with lohoro roller + red chutney paste."""
    k.box((1.9, 1.45, 0.30), (0, 0, 0.15), "#6B7280", bevel=0.08)
    k.box((1.6, 1.15, 0.10), (0, 0, 0.34), "#9AA3AD", bevel=0.04)
    k.cyl(0.18, 1.25, (0.15, -0.1, 0.55), "#4B5563", rot=(0, 90, 12), sides=16)
    k.sphere(0.30, (-0.45, 0.25, 0.46), "#C1272D", scale=(1, 1, 0.35))


def topi(k):
    """Dhaka topi cap prop (patterned band of cream diamonds on crimson) — shelf/counter dressing or thumb prop."""
    k.cyl(0.82, 0.62, (0, 0, 0.42), "#7A1E28", r2=0.68, sides=16)
    k.cyl(0.68, 0.10, (0, 0, 0.76), "#8E2432", sides=16)
    k.torus(0.82, 0.05, (0, 0, 0.16), "#F39C12")
    for i in range(8):
        a = math.radians(i * 45)
        x, y = 0.80 * math.cos(a), 0.80 * math.sin(a)
        k.box((0.24, 0.06, 0.24), (x, y, 0.44), "#F5E9D0", rot=(0, 0, 45 - math.degrees(a)), bevel=0.0)
    k.box((0.9, 0.14, 0.08), (0, 0, 0.84), "#5C1420", bevel=0.02)


def helmet(k):
    """Motorcycle helmet dome with visor (parked on a bike seat / held)."""
    k.sphere(0.68, (0, 0, 0.62), "#17181C", scale=(1, 1.08, 0.88))
    k.torus(0.62, 0.07, (0, 0, 0.30), "#A61C24", rot=(0, 0, 0))
    k.box((0.95, 0.42, 0.10), (0, 0.62, 0.72), "#9CC8E8", rot=(22, 0, 0), bevel=0.03)


def safa_tempo(k):
    """Safa tempo electric three-wheeler: green body, canvas roof, open bench — front +y."""
    green, canvas, black = "#1E7A46", "#E8DFC8", "#17181C"
    for (x, y) in ((-1.05, -1.7), (1.05, -1.7), (0, 1.95)):
        k.torus(0.48, 0.14, (x, y, 0.48), black, rot=(0, 90, 0))
    k.box((2.5, 4.9, 0.35), (0, 0, 0.95), green, bevel=0.08)                            # floor/body base
    k.box((2.3, 1.5, 1.5), (0, 1.55, 1.85), green, bevel=0.10)                          # front cab
    k.box((2.05, 0.10, 0.85), (0, 2.18, 2.25), "#BFE3F5", rot=(-14, 0, 0), bevel=0.02)   # windshield
    k.box((1.9, 0.9, 0.55), (0, 1.05, 1.55), "#14532D", bevel=0.08)                     # driver saddle area
    for sx in (-1, 1):
        k.box((0.16, 3.1, 1.05), (sx * 1.17, -0.85, 1.65), green, bevel=0.04)           # side walls
        k.box((0.14, 0.14, 2.2), (sx * 1.12, -2.3, 2.2), "#374151", bevel=0.03)         # roof posts rear
    k.box((2.4, 0.16, 1.5), (0, -2.42, 1.6), green, bevel=0.04)                         # rear panel
    k.box((2.1, 2.4, 0.35), (0, -1.15, 1.45), "#374151", bevel=0.06)                    # bench seat
    k.box((2.1, 0.30, 0.9), (0, -2.25, 1.95), "#374151", bevel=0.06)                    # bench back
    k.box((2.75, 5.1, 0.18), (0, -0.15, 3.35), canvas, bevel=0.06)                      # canvas roof
    k.box((0.8, 0.10, 0.4), (0, 2.40, 2.75), "#F2C230", bevel=0.02)                     # destination board


def yak(k):
    """Blocky Himalayan yak with saddle blanket + load boxes, front +y."""
    fur, dark, horn = "#4A3626", "#2C2019", "#E8DFC8"
    for (x, y) in ((-0.62, -1.25), (0.62, -1.25), (-0.62, 1.25), (0.62, 1.25)):
        k.box((0.42, 0.42, 1.55), (x, y, 0.78), dark, bevel=0.10)              # legs
    k.box((1.85, 3.5, 1.75), (0, 0, 2.35), fur, bevel=0.22)                    # shaggy body
    k.box((1.95, 3.1, 0.85), (0, -0.05, 1.85), "#3B2C1E", bevel=0.18)          # skirt of hair
    k.box((1.15, 0.9, 0.55), (0, 1.55, 3.30), "#3B2C1E", bevel=0.16)           # shoulder hump
    k.box((1.25, 1.15, 1.15), (0, 2.15, 2.55), fur, bevel=0.18)                # head
    k.box((0.95, 0.55, 0.70), (0, 2.75, 2.15), "#6B5A48", bevel=0.12)          # muzzle
    for sx in (-1, 1):
        k.cyl(0.09, 0.95, (sx * 0.85, 2.10, 3.25), horn, rot=(18, 0, sx * -52), sides=10)   # horns out+up
        k.sphere(0.13, (sx * 0.42, 2.74, 2.75), "#17181C")                    # eyes
    k.box((1.95, 1.5, 0.18), (0, -0.25, 3.38), "#A61C24", bevel=0.03)          # saddle blanket
    k.box((1.95, 1.5, 0.14), (0, -0.25, 3.52), "#0E7C7B", bevel=0.03)
    k.box((0.75, 1.1, 0.65), (-0.85, -0.25, 3.35), "#8B6A38", bevel=0.06)      # load boxes
    k.box((0.75, 1.1, 0.65), (0.85, -0.25, 3.35), "#7A5230", bevel=0.06)
    k.cyl(0.10, 1.5, (0, -1.95, 2.55), dark, rot=(22, 0, 0), sides=10)         # tail
    k.sphere(0.22, (0, -2.25, 1.95), dark, scale=(1, 1, 1.4))


def prayer_wheel(k):
    """Hand-held copper mani prayer wheel with handle."""
    k.cyl(0.09, 1.0, (0, -0.05, 0.5), "#7A4A21", sides=12)
    k.sphere(0.14, (0, -0.05, 1.02), "#7A4A21")
    k.cyl(0.44, 1.05, (0, 0, 1.62), "#B08D4F", sides=18)
    for z in (1.18, 2.06):
        k.torus(0.44, 0.05, (0, 0, z), "#6E5329")
    k.cyl(0.44, 0.14, (0, 0, 2.18), "#8A6D3B", r2=0.20, sides=18)
    k.sphere(0.11, (0, 0, 2.32), "#A61C24")


def madal(k):
    """Madal hand drum (tapered both ends, skin heads), held upright."""
    k.cyl(0.34, 0.16, (0, 0, 0.10), "#EFE3C8", sides=18)                       # bottom head
    k.cyl(0.30, 0.75, (0, 0, 0.52), "#8B5A2B", r2=0.46, sides=18)               # lower taper
    k.torus(0.46, 0.06, (0, 0, 0.92), "#4A2E1B")
    k.cyl(0.46, 0.60, (0, 0, 1.22), "#7A4A21", r2=0.30, sides=18)               # upper taper
    k.cyl(0.34, 0.16, (0, 0, 1.58), "#EFE3C8", sides=18)                       # top head
    k.cyl(0.15, 0.04, (0, 0, 1.67), "#17181C", sides=14)                       # khari black paste circle
    k.torus(0.40, 0.035, (0, 0, 0.95), "#C1272D", rot=(90, 0, 0))               # strap hint


def sarangi(k):
    """Sarangi bowed lute: rounded body, long neck, pegbox, bow leaning alongside."""
    k.sphere(0.48, (0, 0, 0.55), "#9A6A38", scale=(1, 0.78, 1.25))             # body bowl
    k.box((0.62, 0.42, 0.85), (0, 0, 1.25), "#8B5A2B", bevel=0.10)              # waist
    k.box((0.20, 0.20, 1.35), (0, -0.05, 2.05), "#6E4520", bevel=0.04)          # neck
    k.box((0.34, 0.28, 0.55), (0, -0.10, 2.85), "#4A2E1B", rot=(18, 0, 0), bevel=0.05)  # pegbox
    for i, dz in enumerate((2.55, 2.75, 2.95)):
        k.cyl(0.045, 0.42, (0, -0.10, dz), "#E8DFC8", rot=(0, 90, 0), sides=8)  # pegs
    k.cyl(0.035, 2.5, (0.48, 0.25, 1.25), "#C9A44A", rot=(12, 0, -10), sides=8)  # bow


def khukuri(k):
    """Khukuri in its black sheath, held upright by the handle."""
    k.box((0.34, 0.20, 1.35), (0.10, 0, 0.85), "#17181C", rot=(0, 0, -7), bevel=0.06)   # sheath
    k.box((0.30, 0.16, 0.55), (0.02, 0, 1.72), "#C7CED6", rot=(0, 0, 14), bevel=0.03)   # blade flare (barrel)
    k.cyl(0.10, 0.62, (-0.06, 0, 2.18), "#4A2E1B", rot=(0, 0, 10), sides=12)             # handle
    k.sphere(0.13, (-0.11, 0, 2.50), "#6E5329")                                          # pommel


def backpack(k):
    """School backpack: main body, flap, front pocket, straps, side bottle."""
    k.box((1.35, 0.85, 1.75), (0, 0, 0.92), "#1D4E9E", bevel=0.16)
    k.box((1.42, 0.92, 0.55), (0, 0, 1.72), "#17407F", bevel=0.12)              # top flap
    k.box((0.95, 0.22, 0.85), (0, 0.50, 0.85), "#2563EB", bevel=0.08)           # front pocket
    k.box((1.0, 0.08, 0.14), (0, 0.55, 1.32), "#F2C230", bevel=0.02)            # zipper stripe
    for sx in (-1, 1):
        k.box((0.20, 0.10, 1.25), (sx * 0.38, -0.48, 0.95), "#334155", bevel=0.03)  # shoulder straps (back)
    k.torus(0.22, 0.05, (0, -0.1, 2.05), "#334155", rot=(0, 0, 0))              # top loop
    k.cyl(0.16, 0.62, (0.78, 0, 0.75), "#B91C1C", sides=12)                    # water bottle in side pocket


def boat(k):
    """Phewa Lake doongaa boat: raised bow/stern, plank seats, paddle across, painted blue rim."""
    k.box((1.75, 5.4, 0.80), (0, 0, 0.55), "#7A5230", bevel=0.18)
    for sx in (-1, 1):
        k.box((0.14, 5.3, 0.22), (sx * 0.86, 0, 0.95), "#2563EB", bevel=0.03)   # painted rim stripe
    k.box((1.45, 4.7, 0.18), (0, 0, 0.98), "#3A2A16", bevel=0.04)               # dark interior
    for sy in (-1, 1):
        k.box((1.55, 1.15, 0.65), (0, sy * 2.95, 0.95), "#8B6A38", rot=(sy * -32, 0, 0), bevel=0.12)  # bow/stern rise
    for y in (-1.5, 0.2, 1.9):
        k.box((1.5, 0.55, 0.16), (0, y, 1.05), "#C9A44A", bevel=0.03)          # seat planks
    k.cyl(0.06, 3.4, (0.45, 0.9, 1.35), "#8B6A38", rot=(55, 0, -24), sides=10)  # paddle shaft
    k.box((0.42, 0.9, 0.08), (0.95, 2.05, 0.75), "#A67C44", rot=(55, 0, -24), bevel=0.03)  # paddle blade


def rickshaw(k):
    """Cycle rickshaw: passenger bench + canopy behind, bicycle front, front +y."""
    black, chrome, canvas = "#17181C", "#C7CED6", "#A61C24"
    for (x, y) in ((-1.15, -0.6), (1.15, -0.6), (0, 2.05)):
        k.torus(0.58, 0.11, (x, y, 0.58), black, rot=(0, 90, 0))
    k.box((2.3, 1.15, 0.35), (0, -0.65, 1.55), "#334155", bevel=0.08)           # bench seat
    k.box((2.3, 0.30, 1.15), (0, -1.25, 2.15), "#334155", rot=(-10, 0, 0), bevel=0.08)  # bench back
    for sx in (-1, 1):
        k.cyl(0.06, 2.3, (sx * 1.12, -1.15, 2.6), chrome, rot=(12, 0, 0), sides=10)     # canopy rear posts
        k.cyl(0.06, 2.0, (sx * 1.12, 0.35, 2.45), chrome, rot=(-16, 0, 0), sides=10)   # canopy front posts
    k.box((2.55, 2.3, 0.14), (0, -0.45, 3.75), canvas, rot=(6, 0, 0), bevel=0.04)       # canopy top
    k.box((2.55, 0.5, 0.12), (0, 0.62, 3.55), canvas, rot=(38, 0, 0), bevel=0.03)       # canopy front flap
    k.box((0.16, 1.9, 0.16), (0, 0.95, 1.25), "#7A4A21", rot=(24, 0, 0), bevel=0.04)    # frame down tube
    k.box((0.14, 0.14, 1.5), (0, 1.62, 1.55), chrome, rot=(28, 0, 0), bevel=0.03)       # fork
    k.box((1.25, 0.12, 0.12), (0, 1.38, 2.25), black, bevel=0.04)               # handlebar
    k.box((0.55, 0.85, 0.18), (0, 0.55, 2.05), black, bevel=0.06)               # driver saddle


def bus(k):
    """Minibus (micro/coaster): white body, blue stripe, window row, roof luggage."""
    white, blue, black = "#F2F0EC", "#1D4E9E", "#17181C"
    for (x, y) in ((-1.35, -2.9), (1.35, -2.9), (-1.35, 2.9), (1.35, 2.9)):
        k.torus(0.62, 0.20, (x, y, 0.62), black, rot=(0, 90, 0))
    k.box((3.1, 9.2, 2.7), (0, 0, 2.25), white, bevel=0.14)
    for sx in (-1, 1):
        k.box((0.10, 9.25, 0.65), (sx * 1.56, 0, 1.55), blue, bevel=0.02)       # side stripe
        for i in range(5):
            k.box((0.08, 1.25, 1.05), (sx * 1.57, -3.2 + i * 1.6, 2.95), "#9CC8E8", bevel=0.02)
    k.box((2.7, 0.14, 1.25), (0, 4.62, 2.85), "#9CC8E8", rot=(-10, 0, 0), bevel=0.03)  # windshield
    k.box((2.2, 0.18, 0.55), (0, 4.68, 3.95), "#F2C230", bevel=0.03)            # destination board
    k.box((2.4, 0.5, 0.55), (0, 4.62, 1.15), "#374151", bevel=0.05)             # grille/bumper
    for sx in (-1, 1):
        k.sphere(0.17, (sx * 1.15, 4.66, 1.85), "#FFF3B0", emit=0.5)
    k.box((2.6, 5.5, 0.55), (0, -0.4, 3.85), "#8B6A38", bevel=0.10)             # roof luggage bundle


def jeep(k):
    """Open safari jeep: hood, windshield frame, bench seats, spare wheel."""
    body_c, black = "#E3DED2", "#17181C"
    for (x, y) in ((-1.12, -1.85), (1.12, -1.85), (-1.12, 1.85), (1.12, 1.85)):
        k.torus(0.66, 0.24, (x, y, 0.66), black, rot=(0, 90, 0))
    k.box((2.35, 5.4, 1.15), (0, 0, 1.45), body_c, bevel=0.12)
    k.box((2.2, 1.7, 0.55), (0, 2.15, 2.15), body_c, rot=(-7, 0, 0), bevel=0.12)   # hood
    k.box((2.0, 0.12, 0.9), (0, 1.28, 2.85), "#BFE3F5", rot=(-12, 0, 0), bevel=0.03)  # windshield glass
    for sx in (-1, 1):
        k.box((0.14, 0.14, 1.25), (sx * 1.05, 1.22, 2.80), "#374151", bevel=0.03)    # windshield posts
        k.box((0.95, 0.95, 0.35), (sx * 0.55, 0.35, 2.15), "#7A5230", bevel=0.06)    # front seats
    k.box((2.1, 0.85, 0.95), (0, -1.55, 2.35), "#7A5230", bevel=0.08)               # rear bench
    k.box((2.2, 0.14, 0.9), (0, -2.05, 3.05), "#7A5230", bevel=0.04)
    k.torus(0.58, 0.20, (0, -2.85, 1.55), black, rot=(0, 0, 0))                     # spare wheel (rear, vertical facing -y)
    k.box((2.0, 0.25, 0.5), (0, 2.85, 1.15), "#374151", bevel=0.05)                  # bull bar


def stethoscope(k):
    """Stethoscope held/draped: ear loop tube + chestpiece."""
    k.torus(0.42, 0.07, (0, 0, 1.25), "#17181C", rot=(90, 0, 0))
    for sx in (-1, 1):
        k.cyl(0.05, 0.85, (sx * 0.30, 0, 0.72), "#2B3442", rot=(0, 0, sx * 18), sides=10)
        k.sphere(0.075, (sx * 0.42, 0, 1.55), "#C7CED6")
    k.cyl(0.07, 0.5, (0, 0.05, 0.42), "#2B3442", sides=10)
    k.cyl(0.17, 0.12, (0, 0.15, 0.22), "#C7CED6", rot=(70, 0, 0), sides=16)     # chestpiece


def ping(k):
    """Dashain linge ping: four tall bamboo poles lashed at the top (~6m), jute ropes, plank seat (kaapro)."""
    bamboo, rope = "#C9A44A", "#8B6A38"
    for sx in (-1, 1):
        for dy in (-1, 1):
            k.box((0.36, 0.36, 13.5), (sx * 3.9, dy * 2.6, 6.1), bamboo,
                  rot=(dy * -16, 0, 0), bevel=0.05)
        k.box((0.42, 5.6, 0.3), (sx * 3.9, 0, 1.6), "#7A4A21", bevel=0.05)      # cross brace low
    k.box((8.6, 0.42, 0.42), (0, 0, 12.3), bamboo, bevel=0.06)                 # top beam
    for sx in (-1, 1):
        k.box((0.46, 0.46, 0.55), (sx * 3.9, 0, 12.3), "#A61C24", bevel=0.05)   # lashing wraps
        k.cyl(0.06, 9.2, (sx * 2.3, 0, 7.6), rope, sides=8)                    # ropes
    k.box((5.4, 1.6, 0.24), (0, 0, 3.0), "#9A6A43", bevel=0.05)                # seat plank hung high


def kite(k):
    """Changa kite: red/white diamond with tail bows (Dashain)."""
    k.box((1.55, 0.06, 1.55), (0, 0, 1.45), "#D6493B", rot=(0, 45, 0), bevel=0.0)
    k.box((0.75, 0.08, 0.75), (0, 0.03, 1.45), "#F8F3E8", rot=(0, 45, 0), bevel=0.0)
    for i in range(4):
        k.box((0.16 - i * 0.02, 0.10, 0.05), (0.35 + i * 0.22, 0, 0.55 - i * 0.30),
              ("#F2C230", "#2563EB", "#2E9E4F", "#F39C12")[i], rot=(0, 0, 26), bevel=0.0)


def paraglider(k):
    """Paraglider in the sky: striped canopy arc, lines, pilot seat. Base = pilot feet; place at z~18-26 in sets."""
    cols = ("#D6493B", "#F8F3E8", "#2563EB", "#F8F3E8", "#D6493B")
    for i in range(5):
        x = -3.2 + i * 1.6
        droop = abs(i - 2) * 13
        k.box((1.62, 2.5, 0.16), (x, 0, 4.6 - abs(i - 2) * 0.35), cols[i], rot=(0, (i - 2) * 6, (i - 2) * -13), bevel=0.04)
    dark = "#23262B"
    for (x, y) in ((-3.9, -0.9), (-3.9, 0.9), (3.9, -0.9), (3.9, 0.9), (0, -1.1), (0, 1.1)):
        k.cyl(0.03, 4.3, (x * 0.45, y * 0.5, 2.4), dark, rot=(y * 4, x * -6, 0), sides=6)
    k.box((0.85, 0.6, 1.15), (0, 0, 0.95), "#17181C", bevel=0.08)               # pilot torso/seat
    k.box((0.62, 0.5, 0.62), (0, 0.15, 1.85), "#F0BE97", bevel=0.10)            # pilot head
    for sx in (-1, 1):
        k.box((0.28, 0.30, 1.15), (sx * 0.22, 0.25, 0.25), "#26324D", rot=(8, 0, 0), bevel=0.06)  # legs dangling


def rhino(k):
    """One-horned rhinoceros grazing (Chitwan), front +y, head down."""
    grey, dark = "#7A7F85", "#5B6066"
    for (x, y) in ((-0.62, -1.25), (0.62, -1.25), (-0.62, 1.25), (0.62, 1.25)):
        k.box((0.48, 0.48, 1.7), (x, y, 0.85), dark, bevel=0.12)                # legs
    k.box((1.95, 3.8, 1.95), (0, 0, 2.55), grey, bevel=0.30)                    # barrel body
    k.box((1.55, 0.9, 0.85), (0, 1.45, 3.35), grey, bevel=0.22)                 # shoulder hump
    for yy in (0.85, -0.55):                                                   # armour plate fold grooves
        k.box((2.02, 0.16, 1.55), (0, yy, 2.55), dark, bevel=0.02)
    k.box((1.45, 1.35, 1.25), (0, 2.35, 2.05), grey, rot=(22, 0, 0), bevel=0.20)  # head lowered, grazing
    k.box((1.05, 0.6, 0.65), (0, 2.95, 1.55), dark, bevel=0.12)                 # muzzle
    k.cyl(0.16, 0.85, (0, 2.85, 2.35), "#D8D2C4", rot=(38, 0, 0), r2=0.02, sides=10)  # single forehead horn
    for sx in (-1, 1):
        k.cyl(0.14, 0.42, (sx * 0.55, 2.05, 2.95), grey, rot=(0, 0, sx * -18), r2=0.03, sides=8)  # ears
        k.sphere(0.11, (sx * 0.52, 2.62, 2.28), "#17181C")                     # eyes
    k.cyl(0.07, 1.1, (0, -2.05, 2.5), dark, rot=(18, 0, 0), sides=8)            # tail


def sel_roti(k):
    """Plate of sel roti rings (golden torus stack) + small steel glass."""
    k.cyl(1.05, 0.10, (0, 0, 0.06), "#C7CED6", sides=22)
    for i in range(3):
        k.torus(0.58, 0.17, (0, 0, 0.24 + i * 0.30), "#C98A3E")
    k.cyl(0.30, 0.65, (1.25, 0.35, 0.33), "#C7CED6", sides=16)


def thukpa_bowl(k):
    """Steaming thukpa bowl: deep bowl, broth, noodle swirls, egg + greens."""
    k.cyl(0.85, 0.55, (0, 0, 0.42), "#2563EB", r2=0.62, sides=20)
    k.cyl(0.78, 0.08, (0, 0, 0.68), "#D9A44A", sides=20)                       # broth
    for (x, y) in ((-0.3, 0.15), (0.25, -0.2), (0.05, 0.3)):
        k.torus(0.20, 0.055, (x, y, 0.74), "#F5E9D0")
    k.sphere(0.20, (0.35, 0.25, 0.74), "#F8F3E8", scale=(1, 1, 0.55))          # egg
    k.sphere(0.09, (0.35, 0.25, 0.82), "#F39C12", scale=(1, 1, 0.5))
    k.box((0.3, 0.3, 0.08), (-0.3, -0.25, 0.74), "#2E9E4F", rot=(0, 0, 24), bevel=0.02)  # greens


def lattai(k):
    """Kite spool (lattai): wooden spool with wound manjha string, hand prop."""
    k.cyl(0.16, 0.85, (0, 0, 0.55), "#7A4A21", rot=(0, 90, 0), sides=12)
    for sx in (-1, 1):
        k.cyl(0.38, 0.10, (sx * 0.42, 0, 0.55), "#9A6A38", rot=(0, 90, 0), sides=16)
    k.torus(0.26, 0.07, (0, 0, 0.55), "#E8E4DA", rot=(0, 90, 0))               # wound string


def doorway(k):
    """Free-standing wooden door in a frame (no house): posts, lintel, slab, knob, hinges."""
    wood, dark = "#8a5a33", "#6b4423"
    for sx in (-2.1, 2.1):
        k.box((0.6, 0.7, 7.8), (sx, 0, 3.9), wood, bevel=0.04)
    k.box((4.8, 0.7, 0.7), (0, 0, 7.55), wood, bevel=0.04)
    k.box((3.6, 0.25, 7.0), (0, 0, 3.5), "#7a4a26", bevel=0.03)
    for pz in (2.1, 4.9):
        k.box((2.6, 0.1, 2.3), (0, 0.18, pz), dark, bevel=0.02)
    k.sphere(0.32, (1.35, 0.35, 3.4), "#d4a017", rough=0.3)
    k.sphere(0.32, (1.35, -0.35, 3.4), "#d4a017", rough=0.3)
    for hz in (2.0, 5.5):
        k.box((0.3, 0.3, 0.5), (-1.75, 0, hz), "#374151", bevel=0.01)


def router(k):
    """Wi-Fi router: dark base, two antennas, green LED."""
    k.box((1.7, 1.1, 0.4), (0, 0, 0.2), "#22262e", bevel=0.05)
    k.box((1.5, 0.9, 0.15), (0, 0, 0.47), "#2f3642", bevel=0.03)
    for sx in (-0.6, 0.6):
        k.cyl(0.05, 1.6, (sx, -0.1, 1.15), "#9ca3af", rot=(-15, 0, 0), sides=8, bevel=0.0)
    k.box((0.22, 0.06, 0.22), (0.4, 0.57, 0.28), "#22ff88", emit=2.0, bevel=0.0)
    k.box((0.22, 0.06, 0.22), (-0.1, 0.57, 0.28), "#22ff88", emit=2.0, bevel=0.0)


def clipboard(k):
    """Clipboard: board, paper, metal clip."""
    k.box((1.3, 0.08, 1.9), (0, 0, 0.95), "#9a6a38", bevel=0.02)
    k.box((1.1, 0.05, 1.6), (0, 0.07, 0.9), "#f8fafc", bevel=0.0)
    k.box((0.5, 0.14, 0.3), (0, 0.05, 1.8), "#9ca3af", bevel=0.01)


def extinguisher(k):
    """Fire extinguisher: red cylinder, black top, hose."""
    k.cyl(0.34, 1.15, (0, 0, 0.65), "#d9262c", sides=16)
    k.cyl(0.1, 0.3, (0, 0, 1.35), "#374151", sides=10)
    k.box((0.5, 0.12, 0.12), (0.1, 0, 1.55), "#111827", bevel=0.01)
    k.torus(0.28, 0.05, (0.32, 0, 1.05), "#111827", rot=(0, 90, 0))


def fridge(k):
    """Tall fridge: body, freezer/fridge doors, handles, feet."""
    k.box((2.3, 1.7, 5.2), (0, 0, 2.65), "#cfe3ee", rough=0.35, bevel=0.06)
    k.box((2.1, 0.08, 1.5), (0, 0.88, 4.3), "#e6f2f8", bevel=0.02)
    k.box((2.1, 0.08, 3.2), (0, 0.88, 1.9), "#dcecf5", bevel=0.02)
    k.cyl(0.06, 1.4, (-0.85, 0.98, 2.6), "#7d8a96", sides=10, bevel=0.0)
    k.cyl(0.06, 1.0, (-0.85, 0.98, 4.1), "#7d8a96", sides=10, bevel=0.0)
    for sx in (-0.9, 0.9):
        k.box((0.3, 0.3, 0.25), (sx, 0.5, 0.12), "#374151", bevel=0.0)


def tangerine(k):
    """Jeju tangerine: orange sphere, brown stem, green leaf."""
    k.sphere(0.42, (0, 0, 0.42), "#f97316", scale=(1, 1, 0.88), rough=0.45)
    k.cyl(0.05, 0.22, (0, 0, 0.85), "#7c4a21", sides=8, bevel=0.0)
    k.box((0.5, 0.16, 0.05), (0.22, 0, 0.92), "#3f9e4d", rot=(0, 18, 25), bevel=0.02)


def cabbage(k):
    """Market cabbage: pale green layered sphere with two outer leaves."""
    k.sphere(0.52, (0, 0, 0.46), "#a8d08d", scale=(1, 1, 0.85), rough=0.6)
    k.sphere(0.38, (0.1, 0.08, 0.62), "#cdeac0", scale=(1, 1, 0.8), rough=0.6)
    k.box((0.7, 0.08, 0.4), (-0.35, -0.3, 0.3), "#7fb35a", rot=(12, 0, 30), bevel=0.03)
    k.box((0.7, 0.08, 0.4), (0.35, 0.3, 0.3), "#7fb35a", rot=(-12, 0, -150), bevel=0.03)


def default_cube(k):
    """Blender Default Cube: grey cube with darker edge beams (base at z=0, 2 units tall; scale up in plan)."""
    k.box((2.0, 2.0, 2.0), (0, 0, 1.0), "#8a8f98", rough=0.6, bevel=0.02)
    edge = "#4b5058"
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((0.22, 0.22, 2.16), (sx * 1.0, sy * 1.0, 1.0), edge, bevel=0.0)
    for sz in (0.0, 2.0):
        for sy in (-1, 1):
            k.box((2.16, 0.22, 0.22), (0, sy * 1.0, sz), edge, bevel=0.0)
        for sx in (-1, 1):
            k.box((0.22, 2.16, 0.22), (sx * 1.0, 0, sz), edge, bevel=0.0)


def xkey(k):
    """Giant floating keyboard X key: two crossed glowing bars on a base plate."""
    k.box((5.2, 0.7, 0.7), (0, 0, 2.6), "#ff4444", rot=(0, 0, 32), emit=0.6, bevel=0.08)
    k.box((5.2, 0.7, 0.7), (0, 0, 2.6), "#ff2222", rot=(0, 0, -32), emit=0.6, bevel=0.08)
    k.box((2.2, 1.4, 0.35), (0, 0, 0.18), "#7f1d1d", bevel=0.05)


BUILDERS = {name: fn for name, fn in globals().items() if callable(fn) and name in (
    "controller mug knife soda toothbrush ticket remote remote_floor cookie pizza_slice homework homework_desk lamp "
    "lamp_broken mud cookie_jar plates_broken plate_stack tray pizza_box nest night_light console skateboard bike "
    "swing_set bleachers stairs marker pool_noodle oven_mitt mailbag microphone guitar soccer_ball cereal_bowl wedding_arch "
    "present rocking_chair shelf_photo sandbox slide jungle_gym exam_bed medical_cabinet maze_door maze_slab door_leaf "
    "statue_broken puddle fallen_slab map_paper map_stack map_pile pizza_box_open finish_ribbon "
    "computer motorcycle kettle momo_steamer plastic_chair plastic_chair_red doko gagri silauta topi helmet safa_tempo yak "
    "prayer_wheel madal sarangi khukuri backpack boat rickshaw bus jeep stethoscope ping kite paraglider rhino sel_roti thukpa_bowl lattai "
    "doorway router clipboard extinguisher fridge default_cube xkey tangerine cabbage").split()}


def build(name, parent=None):
    k = Kit("prop_" + name)
    BUILDERS[name](k)
    if parent is not None:
        k.root.parent = parent
    return k.root

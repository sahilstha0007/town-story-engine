"""Reusable Nepali street dressing kit (Batch-based, bloxy) for town sets.

All builders take a sets.Batch `B` plus world (x, y) and a yaw in degrees
(0 = facing +x/east). Local offsets are rotated by yaw. Call before B.build().
"""
import math

import bpy
from sets import mat


def _rot(x, y, dx, dy, yaw):
    a = math.radians(yaw)
    return (x + dx * math.cos(a) - dy * math.sin(a), y + dx * math.sin(a) + dy * math.cos(a))


def _wheel(x, y, z, yaw, dark):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.28, depth=0.13,
                                        location=(x, y, z))
    ob = bpy.context.object
    ob.name = "streetkit_wheel"
    ob.rotation_euler = (math.radians(90), 0, math.radians(yaw))
    ob.data.materials.append(dark)
    return ob


def scooter(B, x, y, yaw, body_mat, dark=None):
    dark = dark or mat("kit_dark", "#222228", 0.8)
    for dx in (-0.75, 0.75):
        wx, wy = _rot(x, y, dx, 0, yaw)
        _wheel(wx, wy, 0.28, yaw, dark)
    def bx(dx, dy, z, sx, sy, sz, m, yaw_extra=0.0):
        cx, cy = _rot(x, y, dx, dy, yaw)
        B.box((cx, cy, z), (sx, sy, sz), m, yaw=yaw + yaw_extra)
    bx(0.0, 0, 0.45, 1.5, 0.42, 0.35, body_mat)          # floorboard/body
    bx(-0.55, 0, 0.66, 0.62, 0.46, 0.52, body_mat)       # rear body
    bx(-0.2, 0, 0.92, 0.85, 0.4, 0.16, dark)             # seat
    bx(0.62, 0, 0.88, 0.18, 0.5, 0.9, body_mat)          # front shield
    bx(0.62, 0, 1.38, 0.12, 0.66, 0.1, dark)             # handlebar
    bx(0.66, 0, 1.18, 0.3, 0.3, 0.22, mat("kit_headlamp", "#ffe9b0", 0.3))


def bicycle(B, x, y, yaw, frame_mat, dark=None):
    dark = dark or mat("kit_dark", "#222228", 0.8)
    for dx in (-0.55, 0.55):
        wx, wy = _rot(x, y, dx, 0, yaw)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.42, minor_radius=0.045,
                                         major_segments=14, minor_segments=6,
                                         location=(wx, wy, 0.42))
        ob = bpy.context.object
        ob.name = "streetkit_bikewheel"
        ob.rotation_euler = (0, math.radians(90), math.radians(yaw))
        ob.data.materials.append(dark)
    def bx(dx, dy, z, sx, sy, sz, m, yaw_extra=0.0):
        cx, cy = _rot(x, y, dx, dy, yaw)
        B.box((cx, cy, z), (sx, sy, sz), m, yaw=yaw + yaw_extra)
    bx(0.0, 0, 0.82, 0.95, 0.07, 0.07, frame_mat)        # top tube
    bx(-0.28, 0, 0.62, 0.07, 0.07, 0.55, frame_mat)      # seat post
    bx(0.48, 0, 0.72, 0.07, 0.07, 0.6, frame_mat)        # fork
    bx(-0.28, 0, 0.95, 0.4, 0.22, 0.08, dark)            # seat
    bx(0.48, 0, 1.05, 0.1, 0.5, 0.07, dark)              # handlebar


def dog(B, x, y, yaw, coat_mat, dark):
    def bx(dx, dy, z, sx, sy, sz, m, yaw_extra=0.0):
        cx, cy = _rot(x, y, dx, dy, yaw)
        B.box((cx, cy, z), (sx, sy, sz), m, yaw=yaw + yaw_extra)
    bx(0, 0, 0.55, 0.85, 0.4, 0.45, coat_mat)
    bx(0.55, 0, 0.78, 0.36, 0.32, 0.35, coat_mat)
    bx(0.8, 0, 0.7, 0.26, 0.2, 0.2, coat_mat)
    for dy in (-0.12, 0.12):
        bx(0.5, dy, 1.02, 0.1, 0.08, 0.22, dark)
    for dx, dy in [(0.3, 0.13), (0.3, -0.13), (-0.3, 0.13), (-0.3, -0.13)]:
        bx(dx, dy, 0.22, 0.12, 0.12, 0.45, coat_mat)
    bx(-0.55, 0, 0.72, 0.42, 0.09, 0.09, coat_mat, yaw_extra=-35)


def cow(B, x, y, yaw, coat_mat, dark, horn_mat=None):
    horn_mat = horn_mat or mat("kit_horns", "#e8dcc0", 0.7)
    def bx(dx, dy, z, sx, sy, sz, m, yaw_extra=0.0):
        cx, cy = _rot(x, y, dx, dy, yaw)
        B.box((cx, cy, z), (sx, sy, sz), m, yaw=yaw + yaw_extra)
    bx(0, 0, 1.05, 1.9, 0.85, 0.95, coat_mat)
    bx(0.72, 0, 1.62, 0.55, 0.6, 0.35, coat_mat)         # hump
    bx(1.18, 0, 1.12, 0.55, 0.5, 0.55, coat_mat)         # head
    bx(1.5, 0, 0.95, 0.35, 0.4, 0.35, coat_mat)          # muzzle
    for dy in (-0.3, 0.3):
        bx(1.15, dy, 1.45, 0.1, 0.28, 0.1, horn_mat)
    for dx, dy in [(0.7, 0.28), (0.7, -0.28), (-0.7, 0.28), (-0.7, -0.28)]:
        bx(dx, dy, 0.42, 0.17, 0.17, 0.85, coat_mat)
    bx(-1.05, 0, 0.85, 0.08, 0.08, 0.9, dark)            # tail


def cafe_set(B, x, y, canopy_mat, wood, darkwood):
    B.cone((x, y, 0.0), 0.09, 0.09, 2.3, darkwood, 8, 0)
    B.cone((x, y, 2.25), 1.55, 0.25, 0.55, canopy_mat, 10, 0)
    B.box((x + 1.4, y - 0.9, 0.38), (1.1, 1.1, 0.76), wood)
    B.box((x + 0.6, y - 1.9, 0.25), (0.5, 0.5, 0.5), darkwood)
    B.box((x + 2.2, y - 0.9, 0.25), (0.5, 0.5, 0.5), darkwood)


def bus_shelter(B, x, y, yaw, wood, darkwood, slate):
    def bx(dx, dy, z, sx, sy, sz, m):
        cx, cy = _rot(x, y, dx, dy, yaw)
        B.box((cx, cy, z), (sx, sy, sz), m, yaw=yaw)
    for dx, dy in [(-1.6, -0.8), (1.6, -0.8), (-1.6, 0.8), (1.6, 0.8)]:
        bx(dx, dy, 1.2, 0.16, 0.16, 2.4, darkwood)
    bx(0, 0, 2.5, 3.8, 2.0, 0.16, slate)
    bx(0, -0.55, 0.55, 3.2, 0.5, 0.16, wood)
    bx(0, -0.85, 1.05, 3.2, 0.12, 0.4, wood)


def wire_string(B, x0, y0, z0, x1, y1, z1, sag, wire_mat, n=10):
    yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
    seg = math.hypot(x1 - x0, y1 - y0) / n + 0.18
    for i in range(n):
        t = (i + 0.5) / n
        cx = x0 + (x1 - x0) * t
        cy = y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t - sag * (1 - (2 * t - 1) ** 2)
        B.box((cx, cy, cz), (seg, 0.05, 0.05), wire_mat, yaw=yaw)

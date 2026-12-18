"""store: a small Korean convenience store ("MOON MART") interior (saved set; metadata in store.json).

Shelves full of colourful products along the back wall under a glowing MOON MART sign, a row of glowing drink
fridges on the left wall, the checkout counter with a register on the right and a cigarette rack behind it.
Indoor: every wall and the ceiling are cutaways. Built for Lookism chapter 5 ("the convenience store job").
"""
import math
import random as _r

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway, _noise_mat


def build(rng, lk):
    night = lk.get("name") == "night" or bool(lk.get("night"))
    X0, X1, Y0, Y1, H = -14.0, 14.0, -10.0, 9.0, 10.5
    # floor: cool checker tiles
    try:
        floor = K.checker_mat("st_floor", "#e8edf3", "#c4cfdb", 2.2, rough=0.3)
    except Exception:
        floor = mat("st_floor", "#dfe6ee", 0.4)
    plane("st_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, floor)

    wall = mat("st_wall", "#eef3f7", 0.8)
    low = mat("st_low", "#5aa9c9", 0.6)
    trim = mat("st_trim", "#ffffff", 0.5)
    dark = mat("st_dark", "#27303f", 0.5)

    def wall_group(name, center, size, p, n, extra=None):
        B = Batch(name)
        B.box((center[0], center[1], 1.4), (size[0], size[1], 2.8), low)
        B.box((center[0], center[1], 2.8 + (H - 2.8) / 2), (size[0], size[1], H - 2.8), wall)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):
        # glowing MOON MART sign (top centre)
        B.box((0.0, Y0 + 0.42, 8.4), (9.6, 0.16, 1.7), mat("st_sign_bg", "#16264a", 0.4))
        B.box((-3.6, Y0 + 0.52, 8.4), (0.9, 0.08, 0.9), emit_mat("st_moon", "#ffe27a", 2.2))
        B.box((3.8, Y0 + 0.52, 8.55), (0.45, 0.08, 0.45), emit_mat("st_star", "#ffe27a", 2.2))
        # decorative candy stripe
        cols = ["#ff6b6b", "#ffd93d", "#6bcb77", "#4d96ff", "#ff9f45"]
        for i, c in enumerate(cols * 3):
            B.box((-12.5 + i * 1.45, Y0 + 0.45, 6.55), (1.25, 0.1, 0.35), mat("st_stripe_%d" % (i % 5), c, 0.5))

    def left(B):
        # glowing drink fridges on the left wall
        B.box((X0 + 0.75, -4.0, 3.6), (1.3, 9.6, 6.4), mat("st_fridge", "#dbe8ef", 0.35))
        for k in range(3):
            y = -7.4 + k * 3.2
            B.box((X0 + 1.42, y + 1.35, 3.6), (0.08, 2.7, 5.4), emit_mat("st_fridge_glass", "#9fe0ff", 1.3))
            for row in range(4):
                B.box((X0 + 1.47, y + 1.35, 1.6 + row * 1.25), (0.06, 2.5, 0.16), mat("st_fridge_shelf", "#5c7a8f", 0.4))
                for b in range(6):
                    c = ["#ff6b6b", "#ffd93d", "#6bcb77", "#4d96ff", "#ff9f45", "#c084fc"][(b + row + k) % 6]
                    B.box((X0 + 1.50, y + 0.3 + b * 0.40, 1.6 + row * 1.25 + 0.38), (0.1, 0.2, 0.56),
                          mat("st_bottle_%s" % c[1:], c, 0.3))

    def right(B):
        # cigarette rack behind the counter + clock
        B.box((X1 - 0.4, -3.2, 5.1), (0.16, 5.2, 3.4), mat("st_rack_bg", "#1f2937", 0.5))
        pal = ["#ffffff", "#ef4444", "#f59e0b", "#3b82f6", "#10b981", "#a855f7", "#f97316", "#eab308"]
        for r in range(6):
            for c in range(7):
                col = pal[(r * 3 + c) % len(pal)]
                B.box((X1 - 0.5, -5.4 + c * 0.72, 3.75 + r * 0.52), (0.08, 0.5, 0.38),
                      mat("st_pack_%s" % col[1:], col, 0.45))
        B.box((X1 - 0.4, 2.6, 6.9), (0.14, 1.5, 1.5), mat("st_clock", "#f8fafc", 0.4))
        B.box((X1 - 0.48, 2.6, 7.0), (0.06, 1.05, 0.09), dark)
        B.box((X1 - 0.48, 2.95, 6.85), (0.06, 0.09, 0.75), dark)

    wall_group("st_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), back)
    wall_group("st_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0))
    wall_group("st_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0 + 2.6, 0, 0), (1, 0, 0), left)
    wall_group("st_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1, 0, 0), (-1, 0, 0), right)

    # 3D sign text on the back board
    K.text("MOON MART", (0.0, Y0 + 0.54, 8.35), 0.78, "#ffe27a", extrude=0.05, emit=2.4)

    # product shelves along the back wall
    B = Batch("st_shelves")
    pal = ["#ef4444", "#f59e0b", "#facc15", "#22c55e", "#3b82f6", "#8b5cf6", "#ec4899", "#14b8a6", "#fb923c", "#e2e8f0"]
    r = _r.Random(11)
    units = [-10.2, -4.6, 1.0, 6.6, 12.0]
    for ux in units:
        B.box((ux, Y0 + 0.95, 2.6), (4.6, 0.95, 5.2), mat("st_shelf_body", "#cbd5e1", 0.55))
        B.box((ux, Y0 + 1.44, 2.6), (4.5, 0.08, 5.15), mat("st_shelf_in", "#8fa3b8", 0.6))
        for sh in range(4):
            z = 0.85 + sh * 1.25
            B.box((ux, Y0 + 1.50, z), (4.4, 0.14, 0.14), mat("st_shelf_lip", "#f1f5f9", 0.4))
            x = ux - 2.05
            while x < ux + 1.95:
                w = r.uniform(0.34, 0.62)
                h = r.uniform(0.55, 0.95)
                c = r.choice(pal)
                if x + w > ux + 2.1:
                    break
                B.box((x + w / 2, Y0 + 1.56, z + 0.08 + h / 2), (w, 0.26, h), mat("st_prod_%s" % c[1:], c, 0.5))
                x += w + r.uniform(0.05, 0.14)
    B.build()

    # checkout counter on the right side (in front of the rack)
    C = Batch("st_counter")
    C.box((10.6, -1.6, 1.35), (3.2, 5.4, 2.7), mat("st_counter", "#e2e8f0", 0.5))
    C.box((10.6, -1.6, 2.76), (3.4, 5.6, 0.22), mat("st_counter_top", "#334155", 0.35))
    C.box((10.6, -3.3, 3.1), (1.3, 0.9, 0.55), mat("st_reg", "#111827", 0.4))            # register
    C.box((10.6, -3.3, 3.55), (0.9, 0.12, 0.5), emit_mat("st_reg_screen", "#7dd3fc", 1.8))
    C.box((10.2, -0.2, 3.0), (1.4, 0.8, 0.25), mat("st_basket", "#ef4444", 0.5))         # basket
    C.build()

    # ceiling + light panels
    C = Batch("st_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("st_ceil", "#eef2f6", 0.8))
    for lx in (-7.5, 0.0, 7.5):
        C.box((lx, -2.6, H - 0.15), (5.2, 1.5, 0.2), emit_mat("st_panel", "#f5fbff", 1.7 if not night else 1.2))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))

    if night:
        K.area_light((0, -2.0, H - 0.4), (8.0, 8.0), 300.0, "#cfe0ff", shadow=True, square=True)
        S.point((0, 4.0, 7.0), "#dbe7ff", 70.0, 1.0)
        S.point((9.0, -2.0, 7.5), "#ffe2b0", 60.0, 1.0)
    else:
        K.area_light((0, -2.0, H - 0.4), (9.0, 9.0), 620.0, "#f4fbff", shadow=True, square=True)
        S.point((0, 4.0, 7.0), "#ffffff", 130.0, 1.0)
        S.point((9.0, -2.0, 7.5), "#fff1d6", 80.0, 1.0)

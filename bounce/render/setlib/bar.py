"""bar: a gritty late-night bar / hangout interior ("NIGHT OWL") (saved set; metadata in bar.json).

Neon sign and glowing bottle shelves behind a wooden bar counter on the back wall, three pendant lamps over
tables with bottles and red stools, posters and neon strips on the walls, dim warm-violet light.
Indoor: every wall and the ceiling are cutaways. Built for Lookism chapters 10-12 (the hangout / party).
"""
import math
import random as _r

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway


def build(rng, lk):
    X0, X1, Y0, Y1, H = -14.0, 14.0, -9.0, 8.0, 10.5
    floor = K.checker_mat("bar_floor", "#63383c", "#33252e", 2.2, rough=0.3)
    plane("bar_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, floor)

    wall_up = mat("bar_wall", "#3b3664", 0.85)
    wain = mat("bar_wain", "#4b3333", 0.7)
    trim = mat("bar_trim", "#c9a25e", 0.45)          # brass trim
    dark = mat("bar_dark", "#191622", 0.6)
    wood = mat("bar_wood", "#5a3a2a", 0.55)
    wood_dk = mat("bar_wood_dk", "#3a241c", 0.6)

    def wall_group(name, center, size, p, n, extra=None):
        B = Batch(name)
        B.box((center[0], center[1], 1.5), (size[0], size[1], 3.0), wain)
        B.box((center[0], center[1], 3.0 + (H - 3.0) / 2), (size[0], size[1], H - 3.0), wall_up)
        B.box((center[0], center[1], 3.05), (size[0] + 0.06, size[1] + 0.06, 0.22), trim)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def poster(B, x, z, w, h, c1, c2, y=0.0, wall="back"):
        # simple two-tone poster with a white bar (reads as a band/event poster at a distance)
        if wall == "back":
            B.box((x, Y0 + 0.42 + y, z), (w, 0.1, h), mat("bar_poster_bg_" + c1[1:], c1, 0.6))
            B.box((x - w * 0.12, Y0 + 0.50 + y, z + h * 0.12), (w * 0.52, 0.05, h * 0.34),
                  mat("bar_poster_fg_" + c2[1:], c2, 0.5))
            B.box((x - w * 0.10, Y0 + 0.52 + y, z - h * 0.26), (w * 0.62, 0.04, h * 0.07), mat("bar_white", "#f1ece4", 0.5))
        elif wall == "left":
            B.box((X0 + 0.42 + y, x, z), (0.1, w, h), mat("bar_poster_bg_" + c1[1:], c1, 0.6))
            B.box((X0 + 0.50 + y, x - w * 0.12, z + h * 0.12), (0.05, w * 0.52, h * 0.34),
                  mat("bar_poster_fg_" + c2[1:], c2, 0.5))
        elif wall == "right":
            B.box((X1 - 0.42 - y, x, z), (0.1, w, h), mat("bar_poster_bg_" + c1[1:], c1, 0.6))
            B.box((X1 - 0.50 - y, x - w * 0.12, z + h * 0.12), (0.05, w * 0.52, h * 0.34),
                  mat("bar_poster_fg_" + c2[1:], c2, 0.5))

    def back(B):
        # big dark board behind the right-hand neon sign
        B.box((5.6, Y0 + 0.40, 7.75), (11.4, 0.14, 2.2), dark)
        B.box((5.6, Y0 + 0.49, 6.58), (10.4, 0.06, 0.12), emit_mat("bar_neon_cyan", "#3ec6ff", 2.4))
        B.box((5.6, Y0 + 0.49, 8.92), (10.4, 0.06, 0.12), emit_mat("bar_neon_pink2", "#ff5fa8", 2.4))
        # a few posters on the right half
        poster(B, 10.6, 5.0, 2.0, 2.8, "#e0554d", "#ffd34d")
        poster(B, 0.6, 5.0, 2.0, 2.8, "#3fa7d6", "#f6e7b0")
        # string lights along the top
        cols = ["#ffd166", "#ff6b8b", "#6ee7ff", "#ffd166", "#b48cff"]
        for i in range(28):
            x = -13.0 + i * 0.95
            c = cols[i % len(cols)]
            B.box((x, Y0 + 0.52, 6.45 + 0.28 * math.sin(i * 0.9)), (0.30, 0.08, 0.30), emit_mat("bar_bulb_" + c[1:], c, 2.6))

    def left(B):
        poster(B, -4.2, 4.9, 2.0, 2.7, "#8b5cf6", "#fef08a", wall="left")
        poster(B, -1.6, 4.9, 2.0, 2.7, "#f97316", "#fde68a", wall="left")
        poster(B, 0.8, 4.9, 2.0, 2.7, "#10b981", "#f8fafc", wall="left")
        # glowing neon strip high on the left wall
        B.box((X0 + 0.46, -2.0, 8.2), (0.06, 16.0, 0.16), emit_mat("bar_neon_pink_l", "#ff5fa8", 2.6))
        # a dark door with a green EXIT sign above
        B.box((X0 + 0.44, 2.4, 3.0), (0.12, 3.0, 6.0), mat("bar_door", "#241d2e", 0.5))
        B.box((X0 + 0.50, 2.4, 6.35), (0.08, 1.5, 0.6), emit_mat("bar_exit", "#3ddc84", 2.4))

    def right(B):
        # dartboard on the right wall
        B.box((X1 - 0.42, -2.8, 5.2), (0.1, 2.2, 2.2), mat("bar_dart_0", "#15221c", 0.6))
        B.box((X1 - 0.50, -2.8, 5.2), (0.06, 1.6, 1.6), mat("bar_dart_1", "#b91c1c", 0.6))
        B.box((X1 - 0.54, -2.8, 5.2), (0.05, 0.7, 0.7), mat("bar_dart_2", "#f5f5f4", 0.5))
        B.box((X1 - 0.58, -2.8, 5.2), (0.04, 0.24, 0.24), mat("bar_dart_3", "#dc2626", 0.5))
        poster(B, 0.4, 5.2, 2.0, 2.8, "#e11d48", "#fde047", wall="right")
        poster(B, 2.9, 5.2, 2.0, 2.8, "#2563eb", "#f8fafc", wall="right")
        B.box((X1 - 0.46, 2.0, 8.0), (0.06, 12.0, 0.16), emit_mat("bar_neon_cyan_r", "#3ec6ff", 2.6))

    wall_group("bar_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), back)
    wall_group("bar_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0))
    wall_group("bar_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0 + 2.6, 0, 0), (1, 0, 0), left)
    wall_group("bar_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1, 0, 0), (-1, 0, 0), right)

    # --- bar counter + back-bar bottle shelves (back-left)
    r = _r.Random(7)
    BC = Batch("bar_counter")
    BC.box((-8.0, Y0 + 1.9, 1.45), (11.4, 3.0, 2.9), wood_dk)
    BC.box((-8.0, Y0 + 1.9, 2.98), (11.8, 3.3, 0.26), wood)
    BC.box((-8.0, Y0 + 3.38, 2.2), (11.8, 0.12, 0.22), trim)
    BC.box((-8.0, Y0 + 3.42, 1.1), (10.6, 0.1, 0.16), emit_mat("bar_foot_glow", "#ffb26b", 1.6))
    BC.build()
    SB = Batch("bar_shelves")
    SB.box((-8.0, Y0 + 0.55, 5.9), (11.6, 0.8, 5.2), mat("bar_shelf_bg", "#241a24", 0.7))
    pal = ["#f59e0b", "#10b981", "#3b82f6", "#ef4444", "#e879f9", "#fde047", "#fb923c", "#2dd4bf"]
    for row in range(4):
        z = 3.9 + row * 1.22
        SB.box((-8.0, Y0 + 1.0, z - 0.28), (11.2, 0.16, 0.16), mat("bar_shelf_lip", "#7a5a3a", 0.5))
        x = -13.4
        while x < -2.6:
            w = r.uniform(0.26, 0.4)
            h = r.uniform(0.62, 0.98)
            c = r.choice(pal)
            SB.box((x + w / 2, Y0 + 1.05, z + h / 2), (w, 0.3, h), emit_mat("bar_btl_%s_%d" % (c[1:], row), c, 0.85))
            x += w + r.uniform(0.12, 0.34)
    SB.build()
    K.text("NIGHT OWL", (-8.0, Y0 + 0.98, 7.65), 1.05, "#ff5fa8", extrude=0.06, emit=3.2)

    # --- tables with bottles + red stools
    TB = Batch("bar_tables")
    bowls = Batch("bar_tablewear")
    tables = [(-6.6, -3.3), (0.2, -3.4), (6.8, -3.2)]
    for ti, (tx, ty) in enumerate(tables):
        TB.box((tx, ty, 2.5), (3.4, 2.0, 0.28), wood)
        TB.box((tx, ty, 1.2), (0.7, 0.7, 2.4), wood_dk)
        TB.box((tx, ty, 0.14), (2.2, 1.5, 0.28), mat("bar_tbase", "#2b1c18", 0.6))
        # red plastic stools around it
        for sx, sy in ((-2.5, 0.2), (2.5, 0.2), (-1.2, 1.5), (1.2, 1.5), (0.0, -1.6)):
            TB.box((tx + sx, ty + sy, 0.95), (1.05, 1.05, 0.2), mat("bar_stool", "#d6483f", 0.45))
            TB.box((tx + sx, ty + sy, 0.42), (0.76, 0.76, 0.84), mat("bar_stool_leg", "#8f2b26", 0.5))
        # bottles, cups and an ashtray on the top
        for k in range(6):
            bx = tx + r.uniform(-1.25, 1.25)
            by = ty + r.uniform(-0.6, 0.6)
            c = r.choice(pal)
            if k % 2 == 0:
                bowls.box((bx, by, 3.02), (0.26, 0.26, 0.74), emit_mat("bar_tb_%s_%d_%d" % (c[1:], ti, k), c, 0.7))
            else:
                bowls.box((bx, by, 2.86), (0.42, 0.42, 0.30), mat("bar_cup_%d_%d" % (ti, k), "#e8e2d6", 0.4))
        bowls.box((tx + 0.5, ty + 0.1, 2.70), (0.7, 0.7, 0.10), mat("bar_ashtray_%d" % ti, "#30323a", 0.5))
    TB.build()
    bowls.build()

    # bottles on the bar counter
    CB = Batch("bar_counterwear")
    for k in range(9):
        bx = -13.0 + k * 1.1 + r.uniform(-0.2, 0.2)
        c = r.choice(pal)
        CB.box((bx, Y0 + 2.6 + r.uniform(-0.4, 0.4), 3.42), (0.28, 0.28, 0.8), emit_mat("bar_cb_%s_%d" % (c[1:], k), c, 0.65))
    CB.box((-4.0, Y0 + 2.4, 3.26), (0.7, 0.7, 0.26), mat("bar_tap", "#9aa4b2", 0.35))    # beer tap block
    CB.box((-4.0, Y0 + 2.4, 3.62), (0.22, 0.22, 0.7), mat("bar_tap2", "#cbd5e1", 0.3))
    CB.build()

    # --- ceiling + pendant lamps
    CE = Batch("bar_ceil")
    CE.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("bar_ceil", "#1c1728", 0.8))
    cutaway(CE.build(shadows=False), (0, 0, H), (0, 0, -1))

    PD = Batch("bar_pendants")
    bulbs = []
    for px, py, pz in ((-6.6, -3.3, 7.3), (0.2, -3.4, 7.3), (6.8, -3.2, 7.3),
                       (-10.2, -6.4, 6.9), (-5.8, -6.4, 6.9)):
        PD.box((px, py, (pz + 0.35 + H) / 2), (0.12, 0.12, H - pz - 0.35), mat("bar_cord", "#0f0d16", 0.6))
        PD.box((px, py, pz + 0.22), (1.35, 1.35, 0.34), mat("bar_shade", "#6d2f2f", 0.5))
        PD.box((px, py, pz - 0.04), (0.52, 0.52, 0.24), emit_mat("bar_bulb_%d" % len(bulbs), "#ffc36b", 4.5))
        bulbs.append((px, py, pz))
    PD.build()

    # --- lights (dim, moody, practical-driven)
    K.area_light((0.2, -3.4, 7.0), (1.6, 1.6), 280.0, "#ffc27d", shadow=True, square=True)
    K.area_light((-6.6, -3.3, 7.0), (1.6, 1.6), 220.0, "#ffc27d", shadow=False, square=True)
    K.area_light((6.8, -3.2, 7.0), (1.6, 1.6), 220.0, "#ffc27d", shadow=False, square=True)
    K.area_light((-8.0, -6.6, 6.4), (2.2, 1.6), 180.0, "#ffcf8f", shadow=False, square=True)
    K.area_light((0.0, 2.0, H - 0.6), (9.0, 6.0), 260.0, "#c9b6ff", shadow=False, square=True)  # top wash on the acting area
    S.point((5.6, Y0 + 1.6, 7.6), "#ff5fa8", 80.0, 1.0)        # pink neon wash
    S.point((3.0, 1.5, 6.5), "#8f9af0", 120.0, 1.0)            # cool fill so faces read
    S.point((0.2, 1.8, 4.2), "#ffd9b0", 80.0, 1.0)             # soft front fill

"""Lakeside shopfront row, split awnings, hero balconies, plinths and context houses."""
import math

from sets import Batch
from nepalikit import ghar
from . import palette
from .materials import rod

# Right-hand unit kind per bay (left unit is always the shop carrying the sign anchor).
H_RIGHT = ("ghar", "newari", "ghar", "newari", "ghar")
# 3-floor units: (bay index, side); left unit 3-floor changes the sign height via fh.
H_FLOORS = ((0, 1), (1, 0), (2, 1), (3, 0))
# Hero units with custom upper-floor balconies (ghar balcony disabled for these).
HERO_BALC = {
    (1, 0): dict(bw=4.70, depth=0.72, gap=0.20, lattice=False, low=False),
    (2, 0): dict(bw=4.95, depth=0.64, gap=0.18, lattice=False, low=True),
    (2, 1): dict(bw=4.40, depth=0.68, gap=0.24, lattice=True, low=False),
}
HERO_STRUT_BAYS = (1, 2)
AWN_Z = 3.26
# Per-bay awnings: (left unit, right unit); each = (width, depth, dx, tilt, canvas, trim, valance).
AWNING_SPECS = (
    ((5.55, 1.30, 0.00, 14, "canvas_red", "canvas_cream", "scallop"),
     (5.10, 1.05, 0.00, 18, "canvas_teal", "canvas_cream", "fringe")),
    ((5.40, 1.42, 0.18, 12, "canvas_blue", "canvas_cream", "striped"),
     (5.05, 1.10, 0.00, 16, "canvas_red", "canvas_cream", "straight")),
    ((5.30, 1.22, 0.00, 15, "canvas_teal", "flower_y", "scallop"),
     (5.30, 1.36, -0.20, 12, "canvas_cream", "canvas_teal", "fringe")),
    ((5.55, 1.16, 0.00, 14, "canvas_red", "flower_y", "straight"),
     (5.20, 1.40, 0.00, 11, "canvas_blue", "flower_y", "striped")),
    ((5.20, 1.30, 0.00, 15, "canvas_cream", "canvas_teal", "fringe"),
     (5.55, 1.10, 0.00, 13, "canvas_teal", "canvas_red", "scallop")),
)


def _awning(name, spec, mats, trim, ux):
    """One per-unit awning batch, hinged at the wall so motion.py can sway it."""
    width, depth, dx, tilt, ckey, tkey, val = spec
    aw = Batch(name)
    cm, tm = mats[ckey], mats[tkey]
    aw.box((0.0, depth / 2, 0.0), (width, depth, 0.05), cm)
    for sgn in (-1.0, 1.0):
        aw.box((sgn * (width / 2 + 0.015), depth / 2, 0.0), (0.05, depth, 0.10), trim)
    if val == "scallop":
        aw.box((0.0, depth, -0.09), (width, 0.04, 0.18), tm)
        aw.box((0.0, depth + 0.005, -0.185), (width, 0.05, 0.05), trim)
        for i in range(5):
            x = -width / 2 + width * (i + 0.5) / 5
            aw.box((x, depth - 0.005, -0.225), (width / 8.5, 0.035, 0.10), tm)
    elif val == "straight":
        aw.box((0.0, depth, -0.08), (width, 0.05, 0.16), tm)
        aw.box((0.0, depth + 0.005, -0.18), (width + 0.06, 0.055, 0.06), trim)
        aw.box((0.0, depth / 2, 0.04), (0.05, depth, 0.035), trim)
    elif val == "striped":
        for i in range(4):
            x = -width * 0.375 + i * width * 0.25
            aw.box((x, depth / 2, 0.036), (width * 0.09, depth, 0.025), tm)
        aw.box((0.0, depth, -0.09), (width, 0.045, 0.18), tm)
        aw.box((0.0, depth + 0.005, -0.195), (width + 0.04, 0.05, 0.05), trim)
    else:  # fringe
        aw.box((0.0, depth, -0.06), (width, 0.04, 0.12), tm)
        for i in range(7):
            x = -width / 2 + 0.15 + (width - 0.30) * i / 6
            aw.box((x, depth - 0.005, -0.19), (0.10, 0.035, 0.22),
                   tm if i % 2 == 0 else trim)
    for ob in aw.build():
        ob.location = (ux + dx, -11.20, AWN_Z)
        ob.rotation_euler = (math.radians(-tilt), 0.0, 0.0)


def _balcony(B, k, NM, ux, bw, depth, gap, lattice, low):
    """Shallow timber balcony above the awning line (2-floor: deck top 3.57; 3-floor: deck top 4.92)."""
    fy = -11.20
    wood, dark, gold = k["wood"], k["darkwood"], NM["gold"]
    ztop, rail_h, dth = (3.57, 0.36, 0.12) if low else (4.92, 0.56, 0.12)
    zc = ztop - dth / 2
    B.box((ux, fy + depth / 2, zc), (bw, depth, dth), wood)
    B.box((ux, fy + depth - 0.04, zc - 0.03), (bw + 0.10, 0.09, 0.16), dark)
    # handrail, end posts and gold finials
    B.box((ux, fy + depth - 0.05, ztop + rail_h - 0.04), (bw + 0.08, 0.09, 0.08), dark)
    for sgn in (-1.0, 1.0):
        px = ux + sgn * (bw / 2 - 0.07)
        B.box((px, fy + depth - 0.05, ztop - 0.01 + (rail_h - 0.02) / 2),
              (0.11, 0.11, rail_h), dark)
        B.box((px, fy + depth - 0.05, ztop + rail_h + 0.015), (0.14, 0.14, 0.035), gold)
    # vertical rail slats
    n = max(3, int(round((bw - 0.25) / gap)))
    slat_h = rail_h - 0.05
    zs = ztop + 0.01 + slat_h / 2
    for i in range(n + 1):
        x = ux - (bw - 0.28) / 2 + (bw - 0.28) * i / n
        B.box((x, fy + depth - 0.05, zs), (0.05, 0.045, slat_h), wood)
    if lattice:
        for dz in (-0.13, 0.13):
            B.box((ux, fy + depth - 0.05, ztop + rail_h / 2 + dz),
                  (bw - 0.24, 0.035, 0.05), dark)
    for sgn in (-1.0, 1.0):
        bx = ux + sgn * (bw / 2 - 0.45)
        if low:
            # wall-hugging corbel blocks under the low deck (kept at/above z 3.40)
            B.box((bx, fy + 0.17, 3.46), (0.16, 0.34, 0.12), dark)
        else:
            B.box((bx, fy + 0.05, ztop - 0.36), (0.15, 0.10, 0.26), dark)
            rod(B, dark, (bx, fy + 0.02, ztop - 0.50), (bx, fy + 0.58, ztop - 0.07), 0.08, 0.09)


def _eave_struts(B, k, NM, ux, floors):
    """Carved diagonal struts and wall plates under the eave overhang, clear of windows/signs."""
    fy = -11.20
    dark, wood, gold = k["darkwood"], k["wood"], NM["gold"]
    z0 = 6.74 if floors == 3 else 4.86
    z1 = z0 + 0.31
    for sgn in (-1.0, 1.0):
        x = ux + sgn * 2.62
        rod(B, dark, (x, fy, z0), (x, fy + 0.92, z1), 0.09, 0.11)
        B.box((x, fy + 0.05, z0 - 0.02), (0.16, 0.14, 0.26), wood)
        B.box((x, fy + 0.125, z0), (0.08, 0.035, 0.08), gold)
        B.box((x, fy + 0.88, z1 - 0.02), (0.14, 0.18, 0.10), wood)


def _ground_accent(B, k, NM, bi, gx, kind):
    """Per-unit ground-floor dressing kept within 0.3 m of the wall (clear of crates/planters)."""
    fy = -11.20
    wood, dark = k["wood"], k["darkwood"]
    if kind == "shop":
        style = bi % 3
        if style == 0:
            # timber display counter across the lower roller shutter
            B.box((gx - 0.48, fy + 0.16, 1.10), (2.90, 0.20, 0.07), wood)
            for dx in (-1.30, 0.95):
                B.box((gx - 0.48 + dx, fy + 0.07, 1.02), (0.08, 0.18, 0.14), dark)
        elif style == 1:
            # half-drawn slatted grille over the right half of the shutter
            B.box((gx + 0.30, fy + 0.15, 1.60), (1.55, 0.07, 0.08), dark)
            B.box((gx + 0.30, fy + 0.15, 2.24), (1.55, 0.07, 0.08), dark)
            for i in range(5):
                B.box((gx - 0.30 + i * 0.30, fy + 0.13, 1.92), (0.06, 0.05, 0.62), wood)
        else:
            # folded cloth shelf beside the shutter (clear of the facade planter at -5.2)
            B.box((gx - 0.05, fy + 0.16, 0.50), (2.20, 0.22, 0.07), wood)
            for i, ck in enumerate(("canvas_red", "canvas_cream", "canvas_teal")):
                B.box((gx - 0.05, fy + 0.16, 0.60 + i * 0.165),
                      (2.00 - i * 0.12, 0.18, 0.15), k["PM"][ck])
            for dx in (-0.90, 0.90):
                B.box((gx - 0.05 + dx, fy + 0.08, 0.44), (0.08, 0.16, 0.20), dark)
    elif kind == "ghar":
        # timber sill ledges under both ground-floor windows
        for sgn in (-1.0, 1.0):
            wx = gx + sgn * 1.86
            B.box((wx, fy + 0.08, 0.84), (1.22, 0.18, 0.09), wood)
            for dx in (-0.42, 0.42):
                B.box((wx + dx, fy + 0.04, 0.76), (0.07, 0.14, 0.12), dark)
    else:  # newari: low wall bench under the outer (right) window
        wx = gx + 1.86
        B.box((wx, fy + 0.15, 0.58), (1.50, 0.30, 0.07), wood)
        for dx in (-0.60, 0.60):
            B.box((wx + dx, fy + 0.10, 0.28), (0.08, 0.14, 0.56), dark)


def build(k):
    B = Batch("pct_city_set")
    NM, PM, lit = k["NM"], k["PM"], k["lit"]
    bay_xs = [-26.0, -13.0, 0.0, 13.0, 26.0]
    k["bay_xs"] = bay_xs
    wall_keys = palette.WALL_KEYS
    awning_mats = {key: PM[key] for key in palette.AWNING_KEYS}
    awn_trim = PM["darkwood"]
    sign_idx = 0
    for bi, cx in enumerate(bay_xs):
        for side, sgn in ((0, -1.0), (1, 1.0)):
            gx = cx + sgn * 3.25
            right_unit = side == 1
            kind = H_RIGHT[bi] if right_unit else "shop"
            wall_key = wall_keys[(bi * 2 + side * 3) % len(wall_keys)]
            floors = 3 if (bi, side) in H_FLOORS else 2
            fh = 2.25 if floors == 3 else 2.42
            hero = HERO_BALC.get((bi, side))
            ghar(B, NM, gx, -13.2, w=6.0, d=4.0, floors=floors, fh=fh, kind=kind,
                 wall=NM[wall_key], face=1, lit=lit, seed=100 + bi * 2 + side,
                 side_windows=True, detail=True, chimney=(kind == "ghar"),
                 balcony=False if hero else None,
                 garland=((bi + side) % 2 == 0))
            k["houses"].append(dict(name="bay%d_%d" % (bi, side), kind=kind, x=gx, y=-13.2,
                                    w=6.0, fh=fh, front_row=True))
            if kind == "shop":
                # Flow Devanagari sign card over the roller shutter (ghar signboard sits at z=fh+0.04)
                sx = gx - 6.0 * 0.08
                k["sign_slots"].append((sx, 0.32 + fh - 0.28 + 0.02, sign_idx))
                sign_idx += 1
            _ground_accent(B, k, NM, bi, gx, kind)
            if hero:
                _balcony(B, k, NM, gx, **hero)
            if bi in HERO_STRUT_BAYS:
                _eave_struts(B, k, NM, gx, floors)
        # split per-unit canvas awnings, one sway batch per unit
        for side in (0, 1):
            ux = cx - 3.25 if side == 0 else cx + 3.25
            _awning("pct_awning%d_%s" % (bi, "ab"[side]), AWNING_SPECS[bi][side],
                    awning_mats, awn_trim, ux)

    # existing character/context houses (all v2 detailed with side gable windows)
    for args in [
        ("newari", -39.2, -13.0, 5.6, 4.0, 3, 2.3, None, 21, False),
        ("newari", 39.2, -13.0, 5.6, 4.0, 3, 2.3, None, 22, False),
        ("newari", -31.0, -27.0, 6.0, 4.2, 3, 2.35, None, 11, False),
        ("ghar", -16.0, -28.0, 5.6, 4.0, 3, 2.3, "ochre", 12, True),
        ("shop", -1.0, -27.0, 6.2, 4.2, 4, 2.3, "rose", 13, False),
        ("newari", 15.0, -28.0, 5.6, 4.0, 3, 2.35, None, 14, False),
        ("ghar", 30.0, -27.0, 5.8, 4.0, 3, 2.3, "rose", 15, True),
        ("newari", -39.0, 20.0, 5.4, 4.0, 2, 2.3, None, 31, False),
        ("ghar", -24.5, 19.5, 5.4, 4.0, 2, 2.35, "ochre", 32, True),
        ("ghar", -16.0, 20.5, 5.2, 4.0, 2, 2.3, "white", 36, True),
        ("shop", 16.5, 19.5, 5.8, 4.0, 3, 2.3, "teal", 33, False),
        ("newari", 25.0, 20.0, 5.4, 4.0, 2, 2.3, None, 34, False),
        ("ghar", 39.0, 19.5, 5.2, 3.8, 2, 2.3, "rose", 35, True),
    ]:
        kind, gx, gy, gw, gd, fl, fh, wk, sd, ch = args
        ghar(B, NM, gx, gy, w=gw, d=gd, floors=fl, fh=fh, kind=kind,
             wall=NM[wk] if wk else None, sign=NM["green"] if kind == "shop" else None,
             face=-1 if gy > 0 else 1, lit=lit, seed=sd, side_windows=True, detail=True, chimney=ch)
        k["houses"].append(dict(name="ctx_%d" % sd, kind=kind, x=gx, y=gy, w=gw, fh=fh,
                                front_row=False))
    # per-unit stone plinth steps with a dark slate nosing strip (no coplanar faces, 5.5 cm off crates)
    for cx in bay_xs:
        for sgn in (-1.0, 1.0):
            ux = cx + sgn * 3.25
            B.box((ux, -10.955, 0.0575), (5.70, 0.10, 0.115), k["stone"])
            B.box((ux, -10.9275, 0.075), (5.62, 0.055, 0.092), k["slate"])
    B.build()

"""Street props, dressing and utility poles/wires."""
import math
import random

from sets import Batch
import pokhara_props
from .materials import rod

# unit icosahedron for cheap 20-tri produce lumps
_PHI = (1.0 + 5.0 ** 0.5) / 2.0
_INV = 1.0 / math.sqrt(1.0 + _PHI * _PHI)
_ICO_V = tuple((x * _INV, y * _INV, z * _INV) for x, y, z in (
    (-1, _PHI, 0), (1, _PHI, 0), (-1, -_PHI, 0), (1, -_PHI, 0),
    (0, -1, _PHI), (0, 1, _PHI), (0, -1, -_PHI), (0, 1, -_PHI),
    (_PHI, 0, -1), (_PHI, 0, 1), (-_PHI, 0, -1), (-_PHI, 0, 1),
))
_ICO_F = ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
          (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
          (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
          (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1))

_CRATE_W = 0.28      # half-width
_CRATE_H = 0.40
_SLOT = 0.04
_BOARD = (_CRATE_H - 0.055 - 2.0 * _SLOT) / 3.0


def _quad(B, matl, p0, p1, p2, p3):
    vs, fs = B.parts.setdefault(matl, ([], []))
    o = len(vs)
    vs.extend((p0, p1, p2, p3))
    fs.append((o, o + 1, o + 2, o + 3))


def _lump(B, matl, c, rx, ry, rz, yaw=0.0):
    c_, s_ = math.cos(yaw), math.sin(yaw)
    vs, fs = B.parts.setdefault(matl, ([], []))
    o = len(vs)
    for ux, uy, uz in _ICO_V:
        x, y = ux * rx, uy * ry
        vs.append((c[0] + x * c_ - y * s_, c[1] + x * s_ + y * c_, c[2] + uz * rz))
    fs.extend((o + a, o + b, o + c) for a, b, c in _ICO_F)


def _crate(B, PM, wood, dark, cx, cy, z0, veg, rng, yaw=0.0):
    """Slatted produce crate (0.56 m square, 0.40 m tall): 3 wood boards per side with 4 cm slots over a dark liner, 5 produce lumps piled above the rim."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def P(lx, ly, lz):
        return (cx + lx * c - ly * s, cy + lx * s + ly * c, z0 + lz)

    hw, hd, hl = _CRATE_W, 0.285, 0.235
    B.box(P(0.0, 0.0, 0.0275), (0.56, 0.56, 0.055), dark, yaw=yaw)
    # dark inward-facing liner (5 quads) so the slots read as depth, not sky/facade
    _quad(B, dark, P(-hl, -hl, 0.06), P(-hl, -hl, _CRATE_H), P(hl, -hl, _CRATE_H), P(hl, -hl, 0.06))
    _quad(B, dark, P(-hl, hl, 0.06), P(hl, hl, 0.06), P(hl, hl, _CRATE_H), P(-hl, hl, _CRATE_H))
    _quad(B, dark, P(hl, hl, 0.06), P(hl, -hl, 0.06), P(hl, -hl, _CRATE_H), P(hl, hl, _CRATE_H))
    _quad(B, dark, P(-hl, -hl, 0.06), P(-hl, hl, 0.06), P(-hl, hl, _CRATE_H), P(-hl, -hl, _CRATE_H))
    _quad(B, dark, P(-hl, -hl, 0.06), P(hl, -hl, 0.06), P(hl, hl, 0.06), P(-hl, hl, 0.06))
    # horizontal slats: 12 single-sided boards = 24 tris
    zb = 0.055
    for _ in range(3):
        zlo, zhi = zb, zb + _BOARD
        zb += _BOARD + _SLOT
        _quad(B, wood, P(-hw, hd, zlo), P(-hw, hd, zhi), P(hw, hd, zhi), P(hw, hd, zlo))
        _quad(B, wood, P(-hw, -hd, zlo), P(hw, -hd, zlo), P(hw, -hd, zhi), P(-hw, -hd, zhi))
        _quad(B, wood, P(hd, -hw, zlo), P(hd, hw, zlo), P(hd, hw, zhi), P(hd, -hw, zhi))
        _quad(B, wood, P(-hd, hw, zlo), P(-hd, -hw, zlo), P(-hd, -hw, zhi), P(-hd, hw, zhi))
    # corner battens (8 quads) proud of the slats on both faces of each corner
    bo, hb = hd + 0.012, 0.055
    for sx in (-1.0, 1.0):
        x0, x1 = sorted((sx * hw, sx * (hw - hb)))
        _quad(B, wood, P(x0, bo, 0.0), P(x0, bo, _CRATE_H), P(x1, bo, _CRATE_H), P(x1, bo, 0.0))
        _quad(B, wood, P(x0, -bo, 0.0), P(x1, -bo, 0.0), P(x1, -bo, _CRATE_H), P(x0, -bo, _CRATE_H))
    for sy in (-1.0, 1.0):
        y0, y1 = sorted((sy * hw, sy * (hw - hb)))
        _quad(B, wood, P(bo, y0, 0.0), P(bo, y1, 0.0), P(bo, y1, _CRATE_H), P(bo, y0, _CRATE_H))
        _quad(B, wood, P(-bo, y0, 0.0), P(-bo, y0, _CRATE_H), P(-bo, y1, _CRATE_H), P(-bo, y1, 0.0))
    # 5 PM-coloured produce lumps piled above the rim (leafy types flattened & wider)
    for i, (ox, oy, oz) in enumerate(((-0.115, -0.075, 0.045), (0.085, -0.105, 0.035),
                                      (-0.06, 0.10, 0.05), (0.125, 0.085, 0.04),
                                      (0.015, -0.005, 0.125))):
        mk = veg[i % len(veg)]
        r = rng.uniform(0.068, 0.088) * (1.12 if i == 4 else 1.0)
        leafy = mk.startswith("leaf")
        px, py = ox * c - oy * s, ox * s + oy * c
        _lump(B, PM[mk], (cx + px, cy + py, z0 + _CRATE_H + oz),
              r * (1.35 if leafy else 1.0), r * rng.uniform(0.9, 1.05),
              r * (0.62 if leafy else 0.92) * rng.uniform(0.92, 1.06), yaw=rng.uniform(0.0, math.pi))


def build(k):
    PM, darkwood, wood, wirem = k["PM"], k["darkwood"], k["wood"], k["wirem"]
    Bk = Batch("pct_kit")
    pokhara_props.bus_shelter(Bk, PM, 15, 8.2, 0, yaw=0, seed=5)
    # lane cart stays at (11.5,-3.8); a second cart is parked by the shopfronts, visible in street + shop views
    pokhara_props.street_cart(Bk, PM, 11.5, -3.8, 0, yaw=0, seed=6)
    pokhara_props.street_cart(Bk, PM, -13.0, -10.1, 0, yaw=0, seed=16)
    pokhara_props.trash_bin(Bk, PM, -17.0, 7.2, 0.03, yaw=20, seed=7)
    pokhara_props.trash_bin(Bk, PM, 13.0, 7.0, 0.03, yaw=200, seed=8)
    pokhara_props.trash_bin(Bk, PM, -10.35, -10.2, 0, yaw=18, seed=17)
    pokhara_props.signpost(Bk, PM, -5.0, 8.2, 0.03, yaw=180, seed=9)
    for kk, (ux, uy, col) in enumerate([(-19, 11.0, "red"), (-10, 10.6, "teal"), (18, 11.0, "blue")]):
        pokhara_props.cafe_umbrella(Bk, PM, ux, uy, 0.03, yaw=kk * 35, color=col, table=True, chairs=2, seed=kk)
    for bx_ in (-17.0, 16.0):
        pokhara_props.lantern_bollard(Bk, PM, bx_, 8.6, 0.03, yaw=0, seed=11)
    # glowing lantern bollards on the shop-side kerb, readable at the right of the street view
    for bx_ in (-18.9, -19.95):
        pokhara_props.lantern_bollard(Bk, PM, bx_, -6.88, 0.03, yaw=0, seed=11)
    # continuous angled overhead utility poles + sagging wires along the shop kerb
    pole_xs = [-38.0, -21.0, -4.0, 13.0, 30.0, 42.0]
    pole_y = -6.7
    for px in pole_xs:
        Bk.box((px, pole_y, 3.35), (0.20, 0.20, 6.7), darkwood)
        Bk.box((px, pole_y, 6.25), (0.14, 1.5, 0.12), darkwood)
        Bk.box((px, pole_y, 5.75), (0.10, 1.0, 0.10), darkwood)
    n_seg = 4
    for p0x, p1x in zip(pole_xs, pole_xs[1:]):
        for wy, wz in ((pole_y - 0.65, 6.22), (pole_y + 0.65, 6.22), (pole_y - 0.42, 5.72)):
            wpts = [(p0x + (p1x - p0x) * (seg / n_seg), wy,
                     wz - 0.55 * math.sin(math.pi * (seg / n_seg))) for seg in range(n_seg + 1)]
            for a, b in zip(wpts, wpts[1:]):
                rod(Bk, wirem, a, b, 0.04, 0.04)
    # service drops from poles to nearby shop facades (one extra to the ghar at x=-9.75)
    for px, hx, pz, hz in ((-21.0, -22.75, 6.20, 5.2), (-4.0, -3.25, 6.20, 5.2),
                           (13.0, 9.75, 6.20, 5.2), (30.0, 29.25, 6.20, 5.2),
                           (-4.0, -9.75, 5.72, 5.0)):
        rod(Bk, wirem, (px, pole_y, pz), (hx, -11.0, hz), 0.03, 0.03)
    # slatted produce-crate displays along the plinth line (0.4 m off the shopfronts), visible in street/shop/lane
    rng = random.Random(41)
    displays = [
        (-21.8, ((-0.30, 0.0, ("vest_orange", "flower_y")), (0.30, 0.0, ("vest_red", "vest_orange")),
                 (0.30, _CRATE_H, ("leaf_sun", "leaf_mid")))),
        (-17.1, ((-0.60, 0.0, ("vest_orange", "vest_orange")), (0.0, 0.0, ("leaf_sun", "vest_orange")),
                 (0.60, 0.0, ("vest_red", "marigold")))),
        (-8.2, ((-0.30, 0.0, ("leaf_mid", "leaf_sun")), (0.30, 0.0, ("vest_orange", "vest_red")),
                (-0.30, _CRATE_H, ("flower_y", "leaf_sun")))),
        (-3.1, ((-0.30, 0.0, ("vest_red", "vest_red")), (0.30, 0.0, ("vest_orange", "leaf_mid")))),
    ]
    for gx, stack in displays:
        for dx, dz, veg in stack:
            _crate(Bk, PM, wood, darkwood, gx + dx, -10.56, dz, veg, rng,
                   yaw=((gx * 7 + dx * 53) % 5 - 2) * 1.5)
    Bk.build()

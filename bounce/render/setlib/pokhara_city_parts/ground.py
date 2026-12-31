"""Ground planes, road, sidewalks, kerbs, markings, wear patches and wet puddles."""
import math

from sets import Batch, plane, mat
from . import palette


def _mix(a, b, t, mul=1.0):
    A = [int(a.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    B = [int(b.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(min(255, int((x + (y - x) * t) * mul)) for x, y in zip(A, B))


def _h(i, s=0.0):
    v = math.sin(i * 12.9898 + s * 78.233) * 43758.5453
    return v - math.floor(v)


def _poly(B, pts, material):
    vs, fs = B.parts.setdefault(material, ([], []))
    o = len(vs)
    vs.extend(pts)
    fs.append(tuple(o + i for i in range(len(pts))))


def _quad(B, x0, y0, x1, y1, z, material):
    _poly(B, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], material)


def _blob(B, material, cx, cy, z, rx, ry, yaw, phase, n=9, wob=0.2):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1 + wob * math.sin(2 * a + phase) + wob * 0.55 * math.cos(3 * a - phase)
        x, y = rx * r * math.cos(a), ry * r * math.sin(a)
        pts.append((cx + x * c - y * s, cy + x * s + y * c, z))
    _poly(B, pts, material)


def build(k):
    plane("pct_ground", -90, -60, 90, 40, 0.0, k["grass"])
    plane("pct_road", -90, -6, 90, 6, 0.02, k["road"])
    plane("pct_walk_n", -90, -15, 90, -6, 0.03, k["walk"])
    plane("pct_walk_s", -90, 6, 90, 15, 0.03, k["walk"])

    # kerbs
    Bk = Batch("pct_kerbs")
    for ky in (-6.0, 6.0):
        Bk.box((0, ky, 0.075), (180, 0.26, 0.15), k["walk"])
    Bk.build()

    # road markings + broken wear patches + wet puddles + gutters + sidewalk joints
    Bm = Batch("pct_road_marks")
    mark = k["mark"]
    mark_dim = mat("pct_road_mark_dim", _mix(palette.MARK_TINT, palette.MARK_TINT, 0, 0.86), 0.88)
    for i, dx in enumerate(range(-30, 31, 4)):
        ln = (1.8, 1.5, 1.8, 1.62, 1.8, 1.46, 1.8, 1.68)[i % 8]
        Bm.box((dx + (0.08 if i % 5 == 3 else 0.0), 0, 0.034), (ln, 0.16, 0.012),
               mark_dim if i in (2, 5, 11) else mark)
    for cz2 in range(-5, 6, 2):
        Bm.box((6, cz2, 0.034), (0.62, 1.4, 0.012), mark)

    # short irregular wear patches along the wheel tracks, low contrast vs road
    wear_a = mat("pct_road_wear", _mix(palette.WEAR_TINT, palette.ROAD_TINT, 0.45), 0.92)
    wear_b = mat("pct_road_wear_soft", _mix(palette.WEAR_TINT, palette.ROAD_TINT, 0.3), 0.92)
    for ti, wy in enumerate((-4.4, -3.4, 3.4, 4.4)):
        for i in range(8):
            s = ti * 8 + i
            cx = -33 + i * 9.4 + (_h(s, 1) - 0.5) * 2.4
            cy = wy + (_h(s, 2) - 0.5) * 0.16
            _blob(Bm, wear_a if _h(s, 3) > 0.4 else wear_b, cx, cy, 0.023,
                  0.55 + 0.65 * _h(s, 4), 0.17 + 0.1 * _h(s, 5), (_h(s, 6) - 0.5) * 7,
                  _h(s, 7) * 6.28, n=8, wob=0.24)

    # single-face wobbly puddles: near-black base, low spec so EEVEE's flat sky reflection cannot wash them pale
    pud = mat("pct_puddle_wet", _mix(palette.PUDDLE_TINT, "#0a0f14", 0.85, 0.9), 0.32, spec=0.3)
    rim = mat("pct_puddle_rim", _mix(palette.ROAD_TINT, "#0a0f14", 0.6), 0.65, spec=0.12)
    for px, py, yaw, rx, ry, ph in ((-13.6, 3.6, 6, 0.82, 0.44, 0.4),
                                   (-5.4, 2.4, -18, 0.60, 0.38, 1.8),
                                   (2.8, -4.1, 24, 0.74, 0.40, 3.1),
                                   (9.2, 3.3, -8, 0.80, 0.46, 4.4),
                                   (13.8, -2.6, 14, 0.64, 0.38, 5.2),
                                   (-17.2, -1.2, -26, 0.68, 0.40, 2.6),
                                   (16.8, 4.5, -12, 0.56, 0.34, 0.9)):
        _blob(Bm, rim, px, py, 0.0236, rx * 1.2, ry * 1.25, yaw, ph + 0.5, n=9, wob=0.22)
        _blob(Bm, pud, px, py, 0.0245, rx, ry, yaw, ph, n=9, wob=0.2)

    # 0.25 m gutter strip on the road side of both kerbs (kerb inner edge at |y| = 5.87)
    gutter = mat("pct_gutter", _mix(palette.STONE_TINT, palette.WALK_TINT, 0.35, 0.62), 0.9)
    _quad(Bm, -90, -5.87, 90, -5.62, 0.0235, gutter)
    _quad(Bm, -90, 5.62, 90, 5.87, 0.0235, gutter)

    # thin darker slab grooves every 2.5 m across both sidewalks
    joint = mat("pct_walk_joint", _mix(palette.WALK_TINT, "#3a3833", 0.6), 0.92)
    for j in range(-36, 37):
        x = j * 2.5
        _quad(Bm, x - 0.025, -14.9, x + 0.025, -6.14, 0.0315, joint)
        _quad(Bm, x - 0.025, 6.14, x + 0.025, 14.9, 0.0315, joint)
    Bm.build()

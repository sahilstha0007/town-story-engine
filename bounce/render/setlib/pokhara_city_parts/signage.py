"""Devanagari sign cards, marigold garlands and prayer-flag cords."""
import math

from sets import Batch, mat, pic_plane
from . import palette
from .materials import pic_safe, rod


def _flag_cord(name, p0, p1, n, sag, flagm, wirem, seed=0):
    """Sagging prayer-flag cord built around its midpoint pivot (sway registered by motion.py)."""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    yaw = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2)
    B = Batch(name)
    pts = []
    for i in range(n + 1):
        u = i / n
        lx = -L / 2 + L * u
        lz = (p0[2] + (p1[2] - p0[2]) * u) - mid[2] - sag * (1 - (2 * u - 1) ** 2)
        pts.append((lx, 0.0, lz))
    for a, b in zip(pts, pts[1:]):
        rod(B, wirem, a, b, 0.03, 0.03)
    for i in range(n):
        u = (i + 0.5) / n
        lx = -L / 2 + L * u
        lz = (p0[2] + (p1[2] - p0[2]) * u) - mid[2] - sag * (1 - (2 * u - 1) ** 2)
        # wavy 2-row cloth strip: snapped bottom, rolled edge and ripple in local y
        h1, h2 = 0.14, 0.08
        w = 0.13
        s = math.sin(seed * 1.73 + i * 2.41)
        c = math.cos(seed * 0.91 + i * 3.17)
        dx = 0.045 * s          # roll / hang skew
        wv = 0.05 * c           # wave bulge
        vs, fs = B.parts.setdefault(flagm[i % 5], ([], []))
        o = len(vs)
        vs.extend([
            (lx - w, 0.0, lz), (lx + w, 0.0, lz),
            (lx - w + dx * 0.5, wv, lz - h1), (lx + w + dx * 0.5, wv, lz - h1),
            (lx - w + dx, 0.0, lz - h1 - h2), (lx + w + dx, 0.0, lz - h1 - h2),
        ])
        fs.extend([(o, o + 1, o + 3, o + 2), (o + 2, o + 3, o + 5, o + 4)])
    for ob in B.build():
        ob.location = mid
        ob.rotation_euler = (0, 0, yaw)


def build(k):
    sign_mats = [pic_safe("pct_signm%d" % i, rel, 1.1)
                 for i, rel in enumerate(palette.SIGN_RELS)]
    for sx, sz, idx in k["sign_slots"]:
        pic_plane("pct_sign%d" % idx, (sx, -13.2 + 2.0 + 0.24, sz), 1.95, 0.46,
                  sign_mats[idx % len(sign_mats)], flip=True)

    # Devanagari cards for the front-row newari/ghar units, tucked above one ground-floor
    # window lintel (clear of the torana and under the awning overhang)
    idx = len(k["sign_slots"])
    for hi, h in enumerate(k["houses"]):
        if not h.get("front_row") or h.get("kind") == "shop":
            continue
        gx = h["x"]
        off = 1.86 if (hi % 2 == 0) else -1.86
        for tx in (-19.3, 5.6):
            if abs(gx + off - tx) < 1.8:
                off = -off
        pic_plane("pct_sign%d" % idx, (gx + off, -13.2 + 2.0 + 0.25, 2.62),
                  1.55, 0.38, sign_mats[idx % len(sign_mats)], flip=True)
        idx += 1

    # marigold garlands (sayapatri): clusters of small faceted blooms under the awning edge
    mari1 = mat("pct_mari1", "#f28c1e", 0.7)
    mari2 = mat("pct_mari2", "#f7c948", 0.7)
    Bg = Batch("pct_garlands")
    for si in range(4):
        scx = k["bay_xs"][si]
        hz = 3.00
        for i in range(13):
            t = i / 12.0
            gx = scx - 4.5 + 9.0 * t
            gz = hz - 0.24 * (1 - (2 * t - 1) ** 2)
            for j in range(3):
                a = i * 1.7 + j * 2.3 + si * 0.9
                r = 0.065 + 0.045 * (0.5 + 0.5 * math.sin(a * 1.9))
                ox = 0.11 * math.sin(a)
                oz = 0.09 * math.cos(a * 1.3)
                oy = -10.45 + 0.08 * math.sin(a * 2.1)
                Bg.cone((gx + ox, oy, gz + oz - r), r, r * 0.45, 2 * r,
                        mari1 if (i + j) % 2 else mari2, sides=5, rot=a)
    Bg.build()

    # prayer-flag cords across the road (sway via lifelib in motion.py)
    for fi, fx0 in enumerate((-20.0, -7.0, 7.0, 20.0)):
        _flag_cord("pct_flags%d" % fi, (fx0, -7.5, 4.05), (fx0, 8.5, 4.05), 16, 0.75,
                   k["flagm"], k["wirem"], seed=300 + fi)

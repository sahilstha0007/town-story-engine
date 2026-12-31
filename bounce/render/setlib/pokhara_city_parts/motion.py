"""Ambient motion for pokhara_city: awning sway, prayer-flag sway/flutter, dusk bird flock
and two hanging cloth banners.

lifelib allows one registration per object, so each object gets exactly one kind:
  - pct_awning{bi}_{a,b}* (all material parts share one seed per awning): sway x, gentle 2.2 deg
  - pct_flags{0,2}*: sway z; pct_flags{1,3}*: flap x (slight flutter); all parts of a cord share a seed
  - pct_bird_0..4: cruise on a closed sky loop high over the far side of the street
  - pct_hang_banner0..1: sway x, slow 5 deg swing
"""
import bpy
import lifelib
from sets import Batch, mat


def _part_objs(prefix):
    """Every Batch material-part object of a batch (base name, base.001, ...), sorted."""
    out = [ob for ob in bpy.data.objects
           if ob.name == prefix or ob.name.startswith(prefix + ".")]
    return sorted(out, key=lambda ob: ob.name)


ROUTE = [(-28.0, -14.0, 11.6), (-10.0, -15.3, 12.6), (10.0, -14.3, 11.9), (28.0, -14.0, 12.9),
         (18.0, -17.0, 14.0), (-10.0, -17.1, 13.8), (-28.0, -15.4, 12.4)]


def _bird(name, birdm, i):
    """Low-poly V-wing silhouette; local +Y is forward (cruise face=True)."""
    B = Batch(name)
    B.box((0.0, 0.0, 0.0), (0.07, 0.44, 0.055), birdm)
    vs, fs = B.parts[birdm]
    for sgn in (-1.0, 1.0):
        o = len(vs)
        vs.extend([
            (sgn * 0.03, 0.11, 0.01), (sgn * 0.03, -0.11, 0.01),
            (sgn * 0.34, 0.02, 0.10), (sgn * 0.34, -0.15, 0.10),
            (sgn * 0.66, -0.20, 0.19),
        ])
        fs.extend([(o, o + 1, o + 3, o + 2), (o + 2, o + 3, o + 4)])
    return B.build(shadows=False)[0]


def _banner(name, cloth, h):
    """Wavy cloth strip hanging down from local origin (top centre), facing +-Y."""
    B = Batch(name)
    rows = ((0.0, 0.0), (-0.18, 0.022), (-0.38, -0.016), (-h, 0.026))
    w = 0.17
    vs, fs = B.parts.setdefault(cloth, ([], []))
    for y, z in rows:
        vs.extend([(-w, y, z), (w, y, z)])
    for r in range(len(rows) - 1):
        o = 2 * r
        fs.append((o, o + 1, o + 3, o + 2))
    return B.build()[0]


def build(k):
    # 1. awnings: all material parts of one awning share a seed so the canvas moves as one piece
    for bi in range(5):
        for si, side in enumerate("ab"):
            seed = 210 + bi * 2 + si
            for ob in _part_objs("pct_awning%d_%s" % (bi, side)):
                lifelib.register(ob, "sway", amp=2.2, freq=0.42, axis="x", gust=0.5, seed=seed)

    # 2. prayer-flag cords: sway on cords 0,2; slight twist-flutter on cords 1,3
    for fi in range(4):
        objs = _part_objs("pct_flags%d" % fi)
        if fi % 2 == 0:
            for ob in objs:
                lifelib.register(ob, "sway", amp=2.4, freq=0.38, axis="z", gust=0.6, seed=300 + fi)
        else:
            for ob in objs:
                lifelib.register(ob, "flap", amp=6.0, freq=1.5, axis="x", seed=310 + fi)

    # 3. dusk bird flock cruising above the far side of the street
    birdm = mat("pct_birdm", "#16141c", 0.85)
    for i in range(5):
        ob = _bird("pct_bird_%d" % i, birdm, i)
        dx, dy, dz = 0.25 * (i - 2), 0.35 * (i - 2), 0.15 * ((i % 3) - 1)
        pts = [(x + dx, y + dy, z + dz) for x, y, z in ROUTE]
        ob.location = pts[0]
        lifelib.register(ob, "cruise", points=pts, speed=4.6, closed=True, loop=True,
                         face=True, phase=0.03 + i * 0.026, seed=500 + i)

    # 4. hanging cloth banners (static timber brackets + swaying cloth)
    wood = k["darkwood"]
    cloths = (k["flagm"][2], k["flagm"][4])
    spots = [(-1.30, -10.80, 3.43, 0.48), (12.70, -10.86, 3.02, 0.56)]
    Bk = Batch("pct_hang_brackets")
    # banner 0 hangs just under the low hero-balcony deck (bay 2 left, deck bottom z 3.45)
    Bk.box((-1.30, -10.80, 3.49), (0.05, 0.05, 0.10), wood)
    # banner 1 hangs from a short arm off the wall seam between bay 3 units
    Bk.box((12.70, -11.03, 3.06), (0.06, 0.36, 0.07), wood)
    Bk.box((12.70, -10.86, 3.01), (0.04, 0.04, 0.08), wood)
    Bk.build()
    for i, (x, y, z, h) in enumerate(spots):
        ob = _banner("pct_hang_banner%d" % i, cloths[i], h)
        ob.location = (x, y, z)
        lifelib.register(ob, "sway", amp=5.0, freq=0.30, axis="x", gust=0.6, seed=410 + i)

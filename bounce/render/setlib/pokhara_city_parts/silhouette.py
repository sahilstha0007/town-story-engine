"""Second-row, background roofline and west-end distant mass."""
import math

from sets import Batch, mat
from nepalikit import ghar
import pokhara_props


def _block(B, NM, x, y, w, d, floors, fh, wall, roof, seed, lit):
    """Cheap distant house: box body, timber bands, pane windows, eave slab + hip roof."""
    z0, hb = 0.32, floors * fh
    B.box((x, y, z0 / 2), (w + 0.3, d + 0.3, z0), NM["stone"])
    B.box((x, y, z0 + hb / 2), (w, d, hb), wall)
    for i in range(1, floors):
        B.box((x, y, z0 + i * fh), (w + 0.16, d + 0.16, 0.18), NM["timber"])
    B.box((x, y, z0 + hb), (w + 0.24, d + 0.24, 0.2), NM["timber"])
    fy = y - d / 2.0
    for i in range(floors):
        wz = z0 + i * fh + fh * 0.56
        for k in (-1, 1):
            wx = x + k * w * 0.25
            on = lit and (seed + i * 3 + k * 5) % 3 == 0
            pane = NM["winlit"] if on else NM["win"]
            B.box((wx, fy - 0.03, wz), (1.05, 0.08, 1.15), NM["timber"])
            B.box((wx, fy - 0.075, wz), (0.85, 0.05, 0.95), pane)
    B.box((x, fy - 0.05, z0 + 0.95), (1.05, 0.10, 1.9), NM["timber"])
    side = max(w, d) + 1.44
    zr = z0 + hb + 0.2
    B.box((x, y, zr + 0.09), (side, side, 0.18), roof)
    B.cone((x, y, zr + 0.18), side / 2.0 * 1.4142, 0.0, 0.34 * side, roof, 4, 0.785398)


def _hill(B, material, x_base, x_mid, x_crest, y0, y1, step, height_fn):
    """One long ridge strip: base -> mid -> crest rows, smooth ends, no back faces (camera side only)."""
    n = int(round((y1 - y0) / step)) + 1
    ys = [y0 + (y1 - y0) * i / (n - 1) for i in range(n)]
    vs, fs = B.parts.setdefault(material, ([], []))
    o = len(vs)
    zbase = -0.25
    for row_x, kh in ((x_base, 0.0), (x_mid, 0.55), (x_crest, 1.0)):
        for y in ys:
            t = max(0.0, min(1.0, min((y - y0) / 16.0, (y1 - y) / 16.0)))
            wnd = t * t * (3.0 - 2.0 * t)
            h = zbase + (height_fn(y) - zbase) * wnd
            vs.append((row_x, y, zbase + (h - zbase) * kh if kh < 1.0 else h))
    for band in (0, 1):
        a0, b0 = o + band * n, o + (band + 1) * n
        for i in range(n - 1):
            fs.append((a0 + i, a0 + i + 1, b0 + i + 1, b0 + i))


def build(k):
    NM, lit = k["NM"], k["lit"]
    B = Batch("pct_second_row")
    # second-row taller houses to break the front roofline
    for args in [
        ("ghar", -23.5, -24.5, 6.0, 4.2, 4, 2.3, "sand", 41, True),
        ("newari", 22.5, -24.0, 5.8, 4.4, 4, 2.3, "white", 42, False),
    ]:
        kind, gx, gy, gw, gd, fl, fh, wk, sd, ch = args
        ghar(B, NM, gx, gy, w=gw, d=gd, floors=fl, fh=fh, kind=kind,
             wall=NM[wk], face=1, lit=lit, seed=sd, side_windows=True, detail=True, chimney=ch)
    B.build()

    # background rows: varied-height backdrop mass closing horizon gaps left, centre and right
    # (kind, x, y, w, d, floors, fh, wall, seed, chimney, detail)
    Br = Batch("pct_bg_row")
    for kind, gx, gy, gw, gd, fl, fh, wk, sd, ch, det in [
        ("newari", -42.0, -24.4, 6.0, 4.0, 3, 2.30, "teal", 61, True, True),
        ("ghar", -8.0, -23.4, 5.8, 3.8, 3, 2.30, "rose", 62, False, True),
        ("ghar", 7.5, -24.2, 5.6, 4.0, 4, 2.22, "white", 63, True, True),
        ("newari", 37.2, -23.6, 5.4, 4.0, 3, 2.35, "sand", 64, False, False),
        ("ghar", 44.0, -24.2, 4.4, 4.0, 4, 2.22, "ochre", 65, False, False),
        ("ghar", -36.5, -30.5, 5.6, 4.0, 4, 2.20, "sand", 66, True, False),
        ("ghar", 22.5, -31.2, 5.6, 4.0, 4, 2.20, "teal", 67, True, False),
    ]:
        ghar(Br, NM, gx, gy, w=gw, d=gd, floors=fl, fh=fh, kind=kind,
             wall=NM[wk], face=1, lit=lit, seed=sd, garland=False,
             side_windows=True, detail=det, chimney=ch)
    Br.build()

    # a few canopy breaks set between the backdrop houses
    Bt = Batch("pct_bg_trees")
    PM = k["PM"]
    for br, tx, ty, sc, sd in [
        (True, -46.5, -21.5, 0.88, 711),
        (True, -12.0, -21.0, 0.92, 712),
        (True, -0.5, -21.2, 0.88, 713),
        (False, 46.6, -20.5, 0.85, 714),
    ]:
        if br:
            pokhara_props.broadleaf_tree(Bt, PM, tx, ty, 0.0, scale=sc, seed=sd)
        else:
            pokhara_props.pine_tree(Bt, PM, tx, ty, 0.0, scale=sc, seed=sd)
    Bt.build()

    # distant west-end blocks + hills filling the lane camera's right horizon (due-west past x -55)
    Bw = Batch("pct_west_houses")
    ghar(Bw, NM, -58.0, 8.6, w=6.0, d=4.2, floors=3, fh=2.30, kind="ghar",
         wall=NM["rose"], face=-1, lit=lit, seed=71, garland=False,
         side_windows=True, detail=False, chimney=True)
    for gx, gy, gw, gd, fl, fh, wk, rk, sd in [
        (-67.0, 8.2, 5.8, 4.0, 4, 2.22, "teal", "slate", 72),
        (-76.0, 9.4, 5.6, 4.0, 3, 2.32, "white", "tile", 73),
        (-85.0, 8.2, 6.0, 4.2, 4, 2.20, "sand", "slate", 74),
    ]:
        _block(Bw, NM, gx, gy, gw, gd, fl, fh, NM[wk], NM[rk], sd, lit)
    Bw.build()

    Bh = Batch("pct_west_hills")
    hill_far = mat("pct_west_hill_far", "#5b567c", 0.95, emit=0.30, spec=0.05)
    hill_near = mat("pct_west_hill_near", "#403d5c", 0.95, emit=0.20, spec=0.05)
    _hill(Bh, hill_far, -104.0, -116.0, -126.0, -78.0, 42.0, 7.5,
          lambda y: 9.4 + 1.6 * math.sin(y * 0.17 + 1.4) + 0.9 * math.sin(y * 0.39 + 0.3))
    _hill(Bh, hill_near, -88.0, -99.0, -108.0, -78.0, 42.0, 7.5,
          lambda y: 5.6 + 1.1 * math.sin(y * 0.21 + 0.6) + 0.6 * math.sin(y * 0.47 + 2.1))
    Bh.build()

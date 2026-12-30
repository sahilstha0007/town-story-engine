"""nepalikit: Nepali houses for the 2.5D sets.

Kinds: "newari" (red-brick townhouse: brick facade, white-framed carved lattice
windows, timber floor bands, overhanging slate hip roof, timber balcony),
"ghar" (hill village house: stone base, plaster walls, wood bands, balcony, slate
or tile roof, optional chimney), "shop" (Lakeside shop-house: plaster facade,
roller shutter + coloured signboard, side door, balcony).

Front is the -y side (camera south of the building, looking north); pass face=+1
to turn the front toward +y. Everything is boxes/frustums appended to the caller's
Batch, so a whole row of houses costs one mesh per material.
"""
import math
from sets import mat, emit_mat, tex_mat, box_tex_mat, has_tex, tex_pick


def _plaster(name, color, tile=3.0, rough=0.86, normal=0.22, grime=0.26, flow=None):
    # Flow bespoke tile (Q10) carries its own paint colour; CC0 neutral plaster takes the wall tint.
    if flow and has_tex(flow):
        return box_tex_mat(name, flow, tile=tile, tint=color, tint_mix=0.12, rough=rough, grime=grime,
                           grime_height=1.5)
    return box_tex_mat(name, "plaster", tile=tile, tint=color, tint_mix=0.58, bright=1.02, rough=rough,
                       normal=normal, grime=grime, grime_height=1.5, rough_tex=True)


def materials(pfx, real=False):
    """Shared Nepali house palette for one set (names prefixed per set).
    real=True (opt-in): box-projected PBR materials (brick / stone / rooftile / terracotta / woodplank / plaster;
    Flow tiles 60-64 when present) instead of flat colour."""
    if real:
        sl_k, sl_m = tex_pick("flow/64_slateroof", "rooftile", 0.12, 0.26)
        return dict(
            brick=box_tex_mat(pfx + "_nbrick", "brick", tile=3.2, tint="#b45b42", tint_mix=0.30, rough=0.9,
                              normal=0.65, grime=0.30, grime_height=1.5),
            stone=box_tex_mat(pfx + "_nstone", "stone", tile=3.8, tint="#9a9082", tint_mix=0.25, rough=0.92,
                              normal=0.65, grime=0.30, grime_height=1.4),
            slate=box_tex_mat(pfx + "_nslate", sl_k, tile=3.1, tint="#7a8fa8", tint_mix=sl_m, bright=0.88,
                              rough=0.74, normal=0.8, grime=0.16, grime_height=1.0, rough_tex=True),
            white=_plaster(pfx + "_nwhite", "#e6dcc4"),
            ochre=_plaster(pfx + "_nochre", "#cd9255", flow="flow/60_plaster_ochre"),
            teal=_plaster(pfx + "_nteal", "#4f8a92", flow="flow/61_plaster_teal"),
            rose=_plaster(pfx + "_nrose", "#c3857b"),
            sand=_plaster(pfx + "_nsand", "#d2bb8e"),
            tile=box_tex_mat(pfx + "_ntile", "terracotta", tile=3.0, tint="#9c4a31", tint_mix=0.34, rough=0.8,
                             normal=0.75, grime=0.14, grime_height=0.8, rough_tex=True),
            timber=box_tex_mat(pfx + "_ntimber", "woodplank", tile=2.2, tint="#4a3220", tint_mix=0.62, bright=0.70,
                               rough=0.76, normal=0.45, grime=0.18, grime_height=0.9, rough_tex=True),
            dark=box_tex_mat(pfx + "_ndark", "woodplank", tile=2.0, tint="#2c1c10", tint_mix=0.78, bright=0.50,
                             rough=0.72, normal=0.40, rough_tex=True),
            wood=box_tex_mat(pfx + "_nwood", "woodplank", tile=2.4, tint="#6f4826", tint_mix=0.50, rough=0.68,
                             normal=0.45, grime=0.2, grime_height=0.9, rough_tex=True),
            gold=mat(pfx + "_ngold", "#dfb040", 0.26, spec=0.85),
            win=mat(pfx + "_nwin", "#1b2735", 0.14, spec=0.75),
            winlit=emit_mat(pfx + "_nwinlit", "#ffca7a", 1.7),
            mari1=mat(pfx + "_nmari1", "#e8822a", 0.72),
            mari2=mat(pfx + "_nmari2", "#e8b83a", 0.72),
            red=mat(pfx + "_nred", "#a8382c", 0.78),
            blue=mat(pfx + "_nblue", "#34599e", 0.72),
            green=mat(pfx + "_ngreen", "#3c7a46", 0.75),
        )
    return dict(
        brick=tex_mat(pfx + "_nbrick", "brick", tile=4.0, tint="#b85a40", tint_mix=0.45, rough=0.9, normal=0.7),
        stone=tex_mat(pfx + "_nstone", "stone", tile=5.0, tint="#8f8880", tint_mix=0.35, rough=0.92, normal=0.7),
        slate=tex_mat(pfx + "_nslate", "slate", tile=4.0, tint="#6f86a3", tint_mix=0.42, rough=0.8, normal=0.7),
        white=mat(pfx + "_nwhite", "#ece3d0", 0.86),
        ochre=mat(pfx + "_nochre", "#d39a5b", 0.86),
        teal=mat(pfx + "_nteal", "#5f939b", 0.86),
        rose=mat(pfx + "_nrose", "#c98f86", 0.86),
        sand=mat(pfx + "_nsand", "#d8c39a", 0.86),
        tile=mat(pfx + "_ntile", "#8f4631", 0.82),
        timber=mat(pfx + "_ntimber", "#4a3220", 0.78),
        dark=mat(pfx + "_ndark", "#2f1d10", 0.7),
        wood=mat(pfx + "_nwood", "#6b4423", 0.7),
        gold=mat(pfx + "_ngold", "#dfb040", 0.28, spec=0.8),
        win=mat(pfx + "_nwin", "#1b2735", 0.25, spec=0.7),
        winlit=emit_mat(pfx + "_nwinlit", "#ffca7a", 1.7),
        mari1=mat(pfx + "_nmari1", "#f28c1e", 0.7),
        mari2=mat(pfx + "_nmari2", "#f7c948", 0.7),
        red=mat(pfx + "_nred", "#b33a2e", 0.75),
        blue=mat(pfx + "_nblue", "#3a6fd8", 0.7),
        green=mat(pfx + "_ngreen", "#2f9e44", 0.7),
    )


def ghar(B, M, x, y, w=4.8, d=3.8, floors=2, fh=2.2, kind="newari", face=-1, lit=False,
         wall=None, roof=None, sign=None, seed=0, z=0.0, garland=True, balcony=None, chimney=False,
         side_windows=False):
    """One Nepali house. (x, y) is the centre of the footprint, front wall at y + face*d/2.
    side_windows=True (opt-in) adds framed lattice windows on the +/-x gable walls for corner/lane lots."""
    s = -1.0 if face < 0 else 1.0
    fy = y + s * d / 2.0

    def det(cx, off, cz, sx, sy, sz, m):
        """Box on the front face; off > 0 pushes it out of the wall."""
        B.box((cx, fy + s * off, cz), (sx, sy, sz), m)

    wall = wall or (M["brick"] if kind == "newari" else M["ochre"] if kind == "ghar" else M["white"])
    roof = roof or (M["tile"] if kind == "ghar" else M["slate"])
    z0 = z + 0.32
    hb = floors * fh

    # plinth + body
    B.box((x, y, z + 0.16), (w + 0.4, d + 0.4, 0.32), M["stone"])
    if kind == "ghar":
        bh = 1.1
        B.box((x, y, z0 + bh / 2), (w, d, bh), M["stone"])
        B.box((x, y, z0 + bh + (hb - bh) / 2), (w, d, hb - bh), wall)
    else:
        B.box((x, y, z0 + hb / 2), (w, d, hb), wall)
    for i in range(1, floors):
        B.box((x, y, z0 + i * fh), (w + 0.16, d + 0.16, 0.18), M["timber"])
    B.box((x, y, z0 + hb), (w + 0.24, d + 0.24, 0.2), M["timber"])

    # overhanging square eaves slab + slate/tile hip roof
    over = 0.72
    side = max(w, d) + 2 * over
    zr = z0 + hb + 0.2
    B.box((x, y, zr + 0.09), (side, side, 0.18), roof)
    r0 = side / 2 * 1.4142
    B.cone((x, y, zr + 0.18), r0, r0 * 0.09, 0.34 * side, roof, 4, 0.785398)
    if chimney:
        cx, cy = x + w * 0.27, y + d * 0.18
        B.box((cx, cy, zr + 1.2), (0.55, 0.55, 1.5), M["stone"])
        B.box((cx, cy, zr + 1.98), (0.72, 0.72, 0.12), roof)

    def window(wx, wz, ww, wh, pane, surround=None):
        if surround is not None:
            det(wx, 0.03, wz, ww + 0.36, 0.1, wh + 0.36, surround)
        det(wx, 0.07, wz, ww, 0.12, wh, pane)
        det(wx, 0.10, wz + wh / 2 + 0.06, ww + 0.26, 0.16, 0.13, M["timber"])
        det(wx, 0.10, wz - wh / 2 - 0.06, ww + 0.26, 0.16, 0.13, M["timber"])
        det(wx - ww / 2 - 0.06, 0.10, wz, 0.13, 0.16, wh + 0.25, M["timber"])
        det(wx + ww / 2 + 0.06, 0.10, wz, 0.13, 0.16, wh + 0.25, M["timber"])
        for bo in (-ww * 0.28, ww * 0.28):
            det(wx + bo, 0.115, wz, 0.07, 0.1, wh, M["timber"])
        det(wx, 0.115, wz, ww, 0.1, 0.07, M["timber"])
        det(wx, 0.17, wz - wh / 2 - 0.17, ww + 0.5, 0.3, 0.1, M["timber"])

    def door(dx, dz):
        dh = 1.98
        det(dx, 0.05, z0 + dh / 2, 1.1, 0.1, dh, M["timber"])
        det(dx, 0.085, z0 + dh / 2, 0.84, 0.08, dh - 0.18, M["wood"])
        det(dx, 0.11, z0 + dh / 2, 0.08, 0.06, dh - 0.18, M["dark"])
        det(dx - 0.62, 0.08, z0 + dh / 2, 0.16, 0.2, dh + 0.1, M["timber"])
        det(dx + 0.62, 0.08, z0 + dh / 2, 0.16, 0.2, dh + 0.1, M["timber"])
        det(dx, 0.1, z0 + dh + 0.1, 1.85, 0.24, 0.26, M["timber"])
        det(dx, 0.235, z0 + dh + 0.1, 0.16, 0.06, 0.24, M["red"])          # tika on the lintel
        if garland:
            for i in range(9):
                t = i / 8.0
                gx = dx - 0.86 + 1.72 * t
                gz = z0 + dh + 0.02 - 0.24 * (1 - (2 * t - 1) ** 2)
                det(gx, 0.26, gz, 0.2, 0.2, 0.2, M["mari1"] if i % 2 else M["mari2"])

    # upper floors: carved lattice windows, some lit
    surround = M["white"] if kind == "newari" else None
    for i in range(1, floors):
        n = 3 if w >= 5.8 else 2
        wz = z0 + i * fh + fh * 0.56
        for k in range(n):
            wx = x - w / 2 + w * (k + 1) / (n + 1)
            on = lit and ((seed + i * 3 + k * 5) % 3 == 0)
            window(wx, wz, 1.04 if kind == "newari" else 0.9, 1.12 if kind == "newari" else 1.0,
                   M["winlit"] if on else M["win"], surround)

    # ground floor
    if kind == "shop":
        sw = w * 0.56
        sx = x - w * 0.08
        det(sx, 0.05, z0 + 1.0, sw, 0.1, 1.9, M["slate"])                   # roller shutter
        for k in range(4):
            det(sx, 0.11, z0 + 0.34 + k * 0.42, sw, 0.05, 0.06, M["dark"])
        det(sx, 0.09, z0 + 2.0, sw + 0.3, 0.22, 0.18, M["timber"])
        det(sx, 0.09, z0 + 0.06, sw + 0.3, 0.22, 0.16, M["timber"])
        det(sx - sw / 2 - 0.09, 0.09, z0 + 1.03, 0.16, 0.22, 2.0, M["timber"])
        det(sx + sw / 2 + 0.09, 0.09, z0 + 1.03, 0.16, 0.22, 2.0, M["timber"])
        det(sx, 0.1, z0 + fh - 0.28, sw + 0.15, 0.16, 0.42, sign or M["red"])  # signboard
        door(x + w * 0.34, 0)
    else:
        door(x, 0)
        if w >= 3.8:
            for k, sgn in enumerate((-1, 1)):
                on = lit and ((seed + k * 2 + 1) % 3 == 0)
                window(x + sgn * w * 0.31, z0 + fh * 0.56, 0.86, 1.0,
                       M["winlit"] if on else M["win"], surround)

    # timber balcony on the top floor
    do_balc = balcony if balcony is not None else True
    if do_balc and floors >= 2:
        zb = z0 + (floors - 1) * fh
        bw = w * (0.66 if kind == "ghar" else 0.74)
        det(x, 0.42, zb + 0.06, bw, 0.92, 0.14, M["timber"])
        for bx in (x - bw / 2 + 0.14, x + bw / 2 - 0.14, x):
            det(bx, 0.8, zb + 0.56, 0.12, 0.12, 0.96, M["dark"])
        det(x, 0.8, zb + 1.07, bw, 0.12, 0.12, M["timber"])
        det(x, 0.8, zb + 0.2, bw * 0.94, 0.07, 0.07, M["timber"])
        nb = max(3, int(bw // 0.55))
        for k in range(nb):
            bx = x - bw / 2 + 0.3 + k * (bw - 0.6) / max(1, nb - 1)
            det(bx, 0.8, zb + 0.63, 0.07, 0.07, 0.8, M["dark"])

    # optional east/west gable windows (eliminates blank side walls facing cross lanes)
    if side_windows:
        for xsgn in (-1.0, 1.0):
            wx = x + xsgn * (w / 2.0)
            for i in range(floors):
                wz = z0 + i * fh + fh * 0.56
                ny = 2 if d >= 4.2 and i >= 1 else 1
                for k in range(ny):
                    wy = y if ny == 1 else (y - d * 0.24 + k * d * 0.48)
                    ww, wh = 0.82, 0.96
                    on = lit and ((seed + i * 5 + k * 3 + (1 if xsgn > 0 else 0)) % 3 == 0)
                    pane = M["winlit"] if on else M["win"]
                    if surround is not None:
                        B.box((wx + xsgn * 0.03, wy, wz), (0.10, ww + 0.30, wh + 0.30), surround)
                    B.box((wx + xsgn * 0.07, wy, wz), (0.12, ww, wh), pane)
                    B.box((wx + xsgn * 0.10, wy, wz + wh / 2 + 0.06), (0.16, ww + 0.22, 0.12), M["timber"])
                    B.box((wx + xsgn * 0.10, wy, wz - wh / 2 - 0.06), (0.16, ww + 0.22, 0.12), M["timber"])
                    B.box((wx + xsgn * 0.10, wy - ww / 2 - 0.06, wz), (0.16, 0.12, wh + 0.24), M["timber"])
                    B.box((wx + xsgn * 0.10, wy + ww / 2 + 0.06, wz), (0.16, 0.12, wh + 0.24), M["timber"])
                    B.box((wx + xsgn * 0.115, wy, wz), (0.10, 0.07, wh), M["timber"])
                    B.box((wx + xsgn * 0.115, wy, wz), (0.10, ww, 0.07), M["timber"])
                    B.box((wx + xsgn * 0.17, wy, wz - wh / 2 - 0.16), (0.28, ww + 0.42, 0.10), M["timber"])


def far_house(B, wall, roof, x, y, z=0.0, w=2.2, d=1.8, h=1.9, lit=None, face=-1):
    """Tiny distant house (box + hip roof), front window pane optional; for hillsides / far shore.
    face=-1 puts the front (lit pane) on the -y side, face=+1 on the +y side (toward a +y camera)."""
    B.box((x, y, z + h / 2), (w, d, h), wall)
    side = max(w, d) + 0.7
    B.box((x, y, z + h + 0.07), (side, side, 0.14), roof)
    r0 = side / 2 * 1.4142
    B.cone((x, y, z + h + 0.14), r0, r0 * 0.08, 0.34 * side, roof, 4, 0.785398)
    if lit is not None:
        s = -1.0 if face < 0 else 1.0
        B.box((x, y + s * (d / 2 + 0.04), z + h * 0.62), (w * 0.28, 0.08, h * 0.26), lit)


def hamlet(B, walls, roofs, lit, rng, x0, x1, y, z, n, w=(1.6, 2.8), gap=2.6, lit_prob=0.55, z_jit=0.35, face=-1):
    """Row of distant little houses along x at depth y (front = -y unless face=+1)."""
    x = x0
    for i in range(n):
        ww = rng.uniform(*w)
        if x + ww > x1:
            break
        far_house(B, walls[i % len(walls)], roofs[i % len(roofs)], x + ww / 2, y + rng.uniform(-1.2, 1.2),
                  z + rng.uniform(0, z_jit), ww, ww * rng.uniform(0.72, 0.9), ww * rng.uniform(0.62, 0.82),
                  lit if rng.random() < lit_prob else None, face)
        x += ww + rng.uniform(gap * 0.6, gap * 1.5)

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
import random
from sets import mat, emit_mat, tex_mat, box_tex_mat, has_tex, tex_pick


def _plaster(name, color, tile=3.0, rough=0.86, normal=0.22, grime=0.26, flow=None):
    # Flow bespoke tile (Q10) carries its own paint colour; CC0 neutral plaster takes the wall tint.
    if flow and has_tex(flow):
        return box_tex_mat(name, flow, tile=tile, tint=color, tint_mix=0.12, rough=rough, grime=grime,
                           grime_height=1.5)
    return box_tex_mat(name, "plaster", tile=tile, tint=color, tint_mix=0.58, bright=1.02, rough=rough,
                       normal=normal, grime=grime, grime_height=1.5, rough_tex=True)


def materials(pfx, real=False, detail=False):
    """Shared Nepali house palette for one set (names prefixed per set).
    real=True (opt-in): box-projected PBR materials (brick / stone / rooftile / terracotta / woodplank / plaster;
    Flow tiles 60-64 when present) instead of flat colour.
    detail=True (opt-in) adds shutters / metal / dampness / rust / warm night-window card materials."""
    if real:
        sl_k, sl_m = tex_pick("flow/64_slateroof", "rooftile", 0.12, 0.26)
        M = dict(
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
    else:
        M = dict(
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
    if detail:
        M.update(
            winnight=mat(pfx + "_nwinnight", "#ffc97d", 0.22, emit=1.25, spec=0.6),
            shut_teal=mat(pfx + "_nshut_teal", "#236a70", 0.62, spec=0.3),
            shut_green=mat(pfx + "_nshut_green", "#2e5c39", 0.62, spec=0.3),
            shut_blue=mat(pfx + "_nshut_blue", "#2b4d86", 0.62, spec=0.3),
            metal=mat(pfx + "_nmetal", "#6b7178", 0.42, spec=0.55),
            damp=mat(pfx + "_ndamp", "#39463a", 0.92, spec=0.2),
            rust=mat(pfx + "_nrust", "#8a4f2d", 0.82, spec=0.25),
        )
    return M


def ghar(B, M, x, y, w=4.8, d=3.8, floors=2, fh=2.2, kind="newari", face=-1, lit=False,
         wall=None, roof=None, sign=None, seed=0, z=0.0, garland=True, balcony=None, chimney=False,
         side_windows=False, detail=False):
    """One Nepali house. (x, y) is the centre of the footprint, front wall at y + face*d/2.
    side_windows=True (opt-in) adds framed lattice windows on the +/-x gable walls for corner/lane lots.
    detail=True (opt-in) adds S06 architectural depth: recessed lattice windows + shutters, panelled double
    doors + torana, balcony joists/turned balusters/rooflet, rafter tails/fascia/stepped courses/tin patches,
    drain pipes, meter box and damp base band. Deterministic in `seed`."""
    s = -1.0 if face < 0 else 1.0
    fy = y + s * d / 2.0

    def det(cx, off, cz, sx, sy, sz, m):
        """Box on the front face; off > 0 pushes it out of the wall."""
        B.box((cx, fy + s * off, cz), (sx, sy, sz), m)

    wall = wall or (M["brick"] if kind == "newari" else M["ochre"] if kind == "ghar" else M["white"])
    roof = roof or (M["tile"] if kind == "ghar" else M["slate"])
    z0 = z + 0.32
    hb = floors * fh
    if detail:
        metal = M.get("metal", M["stone"])
        damp = M.get("damp", M["dark"])
        rust = M.get("rust", M["tile"])
        winnight = M.get("winnight", M["winlit"])
        shutters = (M.get("shut_teal", M["teal"]), M.get("shut_green", M["green"]),
                    M.get("shut_blue", M["blue"]))
        shut_col = shutters[(seed * 7 + 3) % 3]

    # plinth + body
    B.box((x, y, z + 0.16), (w + 0.4, d + 0.4, 0.32), M["stone"])
    if detail:
        # damp base band around the plinth + seeded moss patches on the front
        for sgn in (-1, 1):
            det(x, sgn * 0.215, z + 0.10, w + 0.46, 0.03, 0.19, damp)
            B.box((x + sgn * (w / 2 + 0.215), y, z + 0.10), (0.03, d + 0.46, 0.19), damp)
        rq = random.Random(seed * 53 + 7)
        for _ in range(2):
            det(x + (rq.random() - 0.5) * w * 0.7, 0.232, z + 0.15,
                0.45 + 0.5 * rq.random(), 0.025, 0.12, damp)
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
    if not detail:
        B.cone((x, y, zr + 0.18), r0, r0 * 0.09, 0.34 * side, roof, 4, 0.785398)
    else:
        # stepped roof courses instead of a single hip cone, plus ridge cap, fascia, rafter tails
        h1, h2, h3 = 0.13 * side, 0.12 * side, 0.09 * side
        B.cone((x, y, zr + 0.18), r0, r0 * 0.66, h1, roof, 4, 0.785398)
        B.cone((x, y, zr + 0.18 + h1), r0 * 0.70, r0 * 0.34, h2, roof, 4, 0.785398)
        B.cone((x, y, zr + 0.18 + h1 + h2), r0 * 0.38, r0 * 0.08, h3, roof, 4, 0.785398)
        ztop = zr + 0.18 + h1 + h2 + h3
        rl = min(side * 0.22, 0.9)
        B.box((x, y, ztop + 0.03), (rl, 0.13, 0.09), M["dark"])
        B.box((x, y, ztop + 0.04), (0.13, rl, 0.09), M["dark"])
        B.cone((x, y, ztop + 0.07), 0.09, 0.02, 0.22, M["gold"], 6)
        for sgn in (-1, 1):
            B.box((x, y + sgn * (side / 2 + 0.01), zr + 0.09), (side + 0.1, 0.08, 0.20), M["timber"])
            B.box((x + sgn * (side / 2 + 0.01), y, zr + 0.09), (0.08, side + 0.1, 0.20), M["timber"])
        ty = max(0.5, (side - d) / 2 - 0.08)
        nx = max(4, int(round((w + 0.36) / 0.44)))
        for k in range(nx):
            rx = x - (w + 0.36) / 2 + k * (w + 0.36) / max(1, nx - 1)
            for sgn in (-1, 1):
                B.box((rx, y + sgn * (d / 2 + ty / 2), zr - 0.06), (0.09, ty, 0.12), M["dark"])
        tx = max(0.5, (side - w) / 2 - 0.08)
        ny = max(4, int(round((d + 0.36) / 0.44)))
        for k in range(ny):
            ry = y - (d + 0.36) / 2 + k * (d + 0.36) / max(1, ny - 1)
            for sgn in (-1, 1):
                B.box((x + sgn * (w / 2 + tx / 2), ry, zr - 0.06), (tx, 0.09, 0.12), M["dark"])
        if kind == "shop":
            # corrugated seam ribs on the eave fascia + rust patch plates (tin roof read)
            nr = max(6, int(round(side / 0.34)))
            for k in range(nr):
                t = -side / 2 + 0.16 + k * (side - 0.32) / max(1, nr - 1)
                for sgn in (-1, 1):
                    B.box((x + t, y + sgn * (side / 2 + 0.035), zr + 0.09), (0.04, 0.04, 0.24), metal)
                    B.box((x + sgn * (side / 2 + 0.035), y + t, zr + 0.09), (0.04, 0.04, 0.24), metal)
            rq = random.Random(seed * 97 + 11)
            for k in range(2):
                fx = x + (rq.random() - 0.5) * (side * 0.55)
                B.box((fx, y + s * (side / 2 + 0.045), zr + 0.09),
                      (0.42 + 0.20 * rq.random(), 0.02, 0.13 + 0.04 * rq.random()), rust)
            B.box((x + s * (side / 2 + 0.045), y + (rq.random() - 0.5) * (side * 0.5), zr + 0.09),
                  (0.02, 0.50, 0.15), rust)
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

    if detail:
        def dwindow(wx, wz, ww, wh, pane, surround, shut=None):
            frame = surround if surround is not None else M["timber"]
            det(wx, 0.035, wz, ww + 0.36, 0.07, wh + 0.36, frame)
            det(wx, 0.075, wz, ww + 0.12, 0.05, wh + 0.12, M["dark"])
            det(wx, 0.085, wz, ww, 0.04, wh, pane)
            t = 0.075
            det(wx, 0.11, wz + wh / 2 + t, ww + 0.20, 0.08, 0.11, M["timber"])
            det(wx, 0.11, wz - wh / 2 - t, ww + 0.20, 0.08, 0.11, M["timber"])
            det(wx - ww / 2 - t, 0.11, wz, 0.11, 0.08, wh + 0.12, M["timber"])
            det(wx + ww / 2 + t, 0.11, wz, 0.11, 0.08, wh + 0.12, M["timber"])
            # tikijhya lattice bars + carved medallion
            for bo in (-ww * 0.24, ww * 0.24):
                det(wx + bo, 0.11, wz, 0.055, 0.05, wh, M["timber"])
            for bo in (-wh * 0.22, wh * 0.22):
                det(wx, 0.115, wz + bo, ww, 0.05, 0.055, M["timber"])
            det(wx, 0.125, wz, 0.16, 0.05, 0.16, M["gold"])
            # sill overhang + lintel hood with dentils
            det(wx, 0.18, wz - wh / 2 - 0.20, ww + 0.50, 0.34, 0.09, M["timber"])
            det(wx, 0.17, wz + wh / 2 + 0.20, ww + 0.48, 0.30, 0.10, M["timber"])
            det(wx, 0.22, wz + wh / 2 + 0.275, ww + 0.58, 0.16, 0.05, M["dark"])
            for bo in (-ww * 0.30, 0.0, ww * 0.30):
                det(wx + bo, 0.15, wz + wh / 2 + 0.13, 0.09, 0.14, 0.08, M["dark"])
            # half-open painted shutters hinged at the outer sash edges
            if shut is not None:
                a = math.radians(54.0)
                sw_, sh_ = ww * 0.48, wh * 0.98
                for sgn in (-1, 1):
                    hx = wx + sgn * (ww / 2 + 0.14)
                    hy = fy + s * 0.135
                    dx, dy = sgn * math.cos(a), s * math.sin(a)
                    yaw = math.degrees(math.atan2(dy, dx))
                    cx_, cy_ = hx + 0.5 * sw_ * dx, hy + 0.5 * sw_ * dy
                    B.box((cx_, cy_, wz), (sw_, 0.045, sh_), shut, yaw)
                    nx_, ny_ = -dy * sgn * s, dx * sgn * s
                    for bz in (wz + sh_ * 0.27, wz - sh_ * 0.27):
                        B.box((cx_ + nx_ * 0.028, cy_ + ny_ * 0.028, bz), (sw_ * 0.9, 0.025, 0.075),
                              M["dark"], yaw)

        def dswindow(wy, wz, ww, wh, pane, xsgn, surround):
            wx0 = x + xsgn * (w / 2.0)
            frame = surround if surround is not None else M["timber"]
            B.box((wx0 + xsgn * 0.035, wy, wz), (0.07, ww + 0.32, wh + 0.32), frame)
            B.box((wx0 + xsgn * 0.075, wy, wz), (0.05, ww + 0.10, wh + 0.10), M["dark"])
            B.box((wx0 + xsgn * 0.085, wy, wz), (0.04, ww, wh), pane)
            t = 0.075
            B.box((wx0 + xsgn * 0.11, wy, wz + wh / 2 + t), (0.08, ww + 0.18, 0.11), M["timber"])
            B.box((wx0 + xsgn * 0.11, wy, wz - wh / 2 - t), (0.08, ww + 0.18, 0.11), M["timber"])
            B.box((wx0 + xsgn * 0.11, wy - ww / 2 - t, wz), (0.08, 0.11, wh + 0.12), M["timber"])
            B.box((wx0 + xsgn * 0.11, wy + ww / 2 + t, wz), (0.08, 0.11, wh + 0.12), M["timber"])
            for bo in (-ww * 0.24, ww * 0.24):
                B.box((wx0 + xsgn * 0.11, wy + bo, wz), (0.05, 0.055, wh), M["timber"])
            for bo in (-wh * 0.22, wh * 0.22):
                B.box((wx0 + xsgn * 0.115, wy, wz + bo), (0.05, ww, 0.055), M["timber"])
            B.box((wx0 + xsgn * 0.125, wy, wz), (0.05, 0.15, 0.15), M["gold"])
            B.box((wx0 + xsgn * 0.18, wy, wz - wh / 2 - 0.20), (0.32, ww + 0.46, 0.09), M["timber"])
            B.box((wx0 + xsgn * 0.17, wy, wz + wh / 2 + 0.20), (0.28, ww + 0.44, 0.10), M["timber"])
            B.box((wx0 + xsgn * 0.22, wy, wz + wh / 2 + 0.275), (0.16, ww + 0.54, 0.05), M["dark"])

        def ddoor(dx):
            dh = 2.06
            det(dx, 0.34, z0 + 0.03, 1.62, 0.46, 0.14, M["stone"])          # threshold step
            det(dx - 0.66, 0.10, z0 + dh / 2, 0.18, 0.24, dh + 0.10, M["timber"])
            det(dx + 0.66, 0.10, z0 + dh / 2, 0.18, 0.24, dh + 0.10, M["timber"])
            det(dx, 0.12, z0 + dh + 0.04, 1.66, 0.28, 0.20, M["timber"])
            # torana lintel: carved beam, upturned ends, gold medallion, red tika
            det(dx, 0.20, z0 + dh + 0.25, 1.46, 0.30, 0.24, M["timber"])
            for sgn in (-1, 1):
                det(dx + sgn * 0.66, 0.20, z0 + dh + 0.24, 0.20, 0.28, 0.32, M["timber"])
                det(dx + sgn * 0.79, 0.23, z0 + dh + 0.40, 0.16, 0.24, 0.10, M["dark"])
            det(dx, 0.365, z0 + dh + 0.28, 0.30, 0.05, 0.16, M["gold"])
            det(dx, 0.37, z0 + dh + 0.07, 0.14, 0.04, 0.14, M["red"])
            # two leaves with raised panels + brass knobs
            for sgn in (-1, 1):
                lx = dx + sgn * 0.265
                det(lx, 0.06, z0 + dh / 2, 0.50, 0.08, dh - 0.04, M["wood"])
                det(lx, 0.115, z0 + dh * 0.66, 0.34, 0.04, 0.86, M["timber"])
                det(lx, 0.115, z0 + dh * 0.22, 0.34, 0.04, 0.52, M["timber"])
                det(dx + sgn * 0.10, 0.16, z0 + 0.98, 0.07, 0.06, 0.07, M["gold"])
            det(dx, 0.075, z0 + dh / 2, 0.05, 0.10, dh - 0.06, M["dark"])
            if garland:
                for i in range(9):
                    t = i / 8.0
                    gx = dx - 0.86 + 1.72 * t
                    gz = z0 + dh + 0.02 - 0.24 * (1 - (2 * t - 1) ** 2)
                    det(gx, 0.34, gz, 0.2, 0.2, 0.2, M["mari1"] if i % 2 else M["mari2"])

    # upper floors: carved lattice windows, some lit
    surround = M["white"] if kind == "newari" else None
    for i in range(1, floors):
        n = 3 if w >= 5.8 else 2
        wz = z0 + i * fh + fh * 0.56
        for k in range(n):
            wx = x - w / 2 + w * (k + 1) / (n + 1)
            on = lit and ((seed + i * 3 + k * 5) % 3 == 0)
            pw_, ph_ = (1.04, 1.12) if kind == "newari" else (0.9, 1.0)
            pane = (winnight if detail else M["winlit"]) if on else M["win"]
            if detail:
                dwindow(wx, wz, pw_, ph_, pane, surround, shut_col)
            else:
                window(wx, wz, pw_, ph_, pane, surround)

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
        if detail:
            ddoor(x + w * 0.34)
        else:
            door(x + w * 0.34, 0)
    else:
        if detail:
            ddoor(x)
        else:
            door(x, 0)
        if w >= 3.8:
            for k, sgn in enumerate((-1, 1)):
                on = lit and ((seed + k * 2 + 1) % 3 == 0)
                pane = (winnight if detail else M["winlit"]) if on else M["win"]
                if detail:
                    dwindow(x + sgn * w * 0.31, z0 + fh * 0.56, 0.86, 1.0, pane, surround, shut_col)
                else:
                    window(x + sgn * w * 0.31, z0 + fh * 0.56, 0.86, 1.0, pane, surround)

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
        if detail:
            # cantilevered joists + corbel brackets under the slab
            nj = max(3, int(round(bw / 0.62)))
            for k in range(nj):
                jx = x - (bw - 0.2) / 2 + k * (bw - 0.2) / max(1, nj - 1)
                det(jx, 0.42, zb - 0.055, 0.09, 0.86, 0.11, M["dark"])
            for sgn in (-1, 1):
                det(x + sgn * (bw / 2 - 0.09), 0.22, zb - 0.12, 0.14, 0.44, 0.18, M["timber"])
                det(x + sgn * (bw / 2 - 0.09), 0.52, zb - 0.19, 0.11, 0.20, 0.12, M["timber"])
            # turned balusters (base/bulb/waist/bulb/cap)
            nb = max(3, int(bw // 0.55))
            for k in range(nb):
                bx = x - bw / 2 + 0.3 + k * (bw - 0.6) / max(1, nb - 1)
                px_, py_ = bx, fy + s * 0.8
                det(bx, 0.8, zb + 0.285, 0.10, 0.10, 0.10, M["dark"])
                B.cone((px_, py_, zb + 0.335), 0.052, 0.036, 0.20, M["dark"], 6)
                B.cone((px_, py_, zb + 0.535), 0.028, 0.028, 0.20, M["dark"], 6)
                B.cone((px_, py_, zb + 0.735), 0.040, 0.052, 0.18, M["dark"], 6)
                det(bx, 0.8, zb + 0.965, 0.10, 0.10, 0.10, M["dark"])
            if kind == "newari":
                # small pitched balcony rooflet (tiered pent roof + posts)
                z_r = z0 + hb - 0.30
                for sgn in (-1, 1):
                    det(x + sgn * (bw / 2 - 0.05), 0.8, (zb + 0.13 + z_r) / 2, 0.09, 0.09,
                        z_r - zb - 0.13, M["dark"])
                det(x, 0.52, z_r + 0.04, bw + 0.50, 1.35, 0.08, roof)
                det(x, 0.50, z_r + 0.11, bw + 0.20, 0.95, 0.08, roof)
                det(x, 0.48, z_r + 0.20, bw + 0.34, 0.16, 0.10, M["dark"])
        else:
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
                    pane = (winnight if detail else M["winlit"]) if on else M["win"]
                    if detail:
                        dswindow(wy, wz, ww, wh, pane, xsgn, surround)
                        continue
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

    if detail:
        # drain pipes at the front corners + wall-mounted meter box and conduit
        ph = max(0.5, zr - 0.10 - (z + 0.05))
        for sgn in (-1, 1):
            px = x + sgn * (w / 2 + 0.22)
            py = fy + s * 0.22
            B.cone((px, py, z + 0.05), 0.052, 0.052, ph, metal, 6)
            B.box((px, py, zr - 0.14), (0.15, 0.15, 0.16), metal)
            B.box((px, py, z + 0.07), (0.18, 0.18, 0.07), metal)
            for bz in (z0 + 0.75, z0 + hb * 0.62):
                B.box((px, py, bz), (0.13, 0.13, 0.05), M["dark"])
        mx = x - w / 2 + 0.27
        mz = z0 + 1.38
        det(mx, 0.07, mz, 0.28, 0.12, 0.42, metal)
        det(mx, 0.135, mz + 0.03, 0.20, 0.04, 0.26, M["dark"])
        det(mx, 0.16, mz + 0.12, 0.06, 0.02, 0.06, M["red"])
        ch = max(0.1, zr - 0.16 - (mz + 0.21))
        det(mx, 0.065, mz + 0.21 + ch / 2, 0.05, 0.05, ch, metal)
        det(mx, 0.065, zr - 0.17, 0.12, 0.10, 0.10, metal)


def far_house(B, wall, roof, x, y, z=0.0, w=2.2, d=1.8, h=1.9, lit=None, face=-1, detail=False):
    """Tiny distant house (box + hip roof), front window pane optional; for hillsides / far shore.
    face=-1 puts the front (lit pane) on the -y side, face=+1 on the +y side (toward a +y camera).
    detail=True adds plinth/eave trim, window frame + sill/hood and a tiny ridge cap."""
    B.box((x, y, z + h / 2), (w, d, h), wall)
    side = max(w, d) + 0.7
    B.box((x, y, z + h + 0.07), (side, side, 0.14), roof)
    r0 = side / 2 * 1.4142
    B.cone((x, y, z + h + 0.14), r0, r0 * 0.08, 0.34 * side, roof, 4, 0.785398)
    if not detail:
        if lit is not None:
            s = -1.0 if face < 0 else 1.0
            B.box((x, y + s * (d / 2 + 0.04), z + h * 0.62), (w * 0.28, 0.08, h * 0.26), lit)
    else:
        s = -1.0 if face < 0 else 1.0
        B.box((x, y, z + 0.09), (w + 0.10, d + 0.10, 0.18), roof)                  # base band
        B.box((x, y, z + h + 0.47), (0.30, 0.12, 0.10), roof)                      # ridge cap
        ww_, wh_ = w * 0.28, h * 0.26
        wz_ = z + h * 0.62
        B.box((x, y + s * (d / 2 + 0.03), wz_), (ww_ + 0.18, 0.07, wh_ + 0.18), roof)
        B.box((x, y + s * (d / 2 + 0.06), wz_), (ww_, 0.06, wh_), lit if lit is not None else roof)
        B.box((x, y + s * (d / 2 + 0.10), wz_ - wh_ / 2 - 0.07), (ww_ + 0.26, 0.18, 0.07), roof)
        B.box((x, y + s * (d / 2 + 0.10), wz_ + wh_ / 2 + 0.07), (ww_ + 0.26, 0.18, 0.07), roof)


def hamlet(B, walls, roofs, lit, rng, x0, x1, y, z, n, w=(1.6, 2.8), gap=2.6, lit_prob=0.55, z_jit=0.35, face=-1,
           detail=False):
    """Row of distant little houses along x at depth y (front = -y unless face=+1)."""
    x = x0
    for i in range(n):
        ww = rng.uniform(*w)
        if x + ww > x1:
            break
        far_house(B, walls[i % len(walls)], roofs[i % len(roofs)], x + ww / 2, y + rng.uniform(-1.2, 1.2),
                  z + rng.uniform(0, z_jit), ww, ww * rng.uniform(0.72, 0.9), ww * rng.uniform(0.62, 0.82),
                  lit if rng.random() < lit_prob else None, face, detail)
        x += ww + rng.uniform(gap * 0.6, gap * 1.5)

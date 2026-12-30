"""pokhara_city: all-3D set — Lakeside street. Asphalt road along x,
sidewalks, shopfront row behind the actors (-y) built from nepalikit v2
shop/newari/ghar houses with Flow Devanagari signs + swaying awnings,
3D Himalaya + foothills + procedural sky, lamp posts, utility poles/wires. Actors near origin on the road edge; camera side (+y) kept low
and clear."""
import math
import os
import sys

import bpy
from sets import Batch, mat, emit_mat, plane, point, concrete_mat, asphalt_mat, grass_mat, tex_mat, pic_mat, pic_plane
from streetkit import scooter, bicycle
from nepalikit import materials as nep_mats, ghar

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import lifelib
import pokhara_props
from pokhara_stall import _all3d_backdrop

_ROOT = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))
SHOP = ["#c9774a", "#d8cfc0", "#7d9bbd", "#b5a06b", "#9c6b8f"]
FLAG = ["#3a6fd8", "#e8e2d4", "#c93a32", "#2f9e44", "#e8b93a"]


def _rod(B, matl, p0, p1, w, h=None):
    """Oriented rectangular rod between two points (zero-gap sagging cords/wires)."""
    h = w if h is None else h
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    ln = math.sqrt(dx * dx + dy * dy + dz * dz)
    if ln < 1e-6:
        return
    dx, dy, dz = dx / ln, dy / ln, dz / ln
    pad = min(0.03, ln * 0.1)
    a0 = (p0[0] - dx * pad, p0[1] - dy * pad, p0[2] - dz * pad)
    a1 = (p1[0] + dx * pad, p1[1] + dy * pad, p1[2] + dz * pad)
    sl = math.hypot(dy, dx)
    if sl < 1e-5:
        sx, sy, sz = 1.0, 0.0, 0.0
    else:
        sx, sy, sz = dy / sl, -dx / sl, 0.0
    ux = dy * sz - dz * sy
    uy = dz * sx - dx * sz
    uz = dx * sy - dy * sx
    sw, hw = w / 2.0, h / 2.0
    vs, fs = B.parts.setdefault(matl, ([], []))
    o = len(vs)
    for (px, py, pz) in (a0, a1):
        for (a, c) in ((-sw, -hw), (sw, -hw), (sw, hw), (-sw, hw)):
            vs.append((px + sx * a + ux * c, py + sy * a + uy * c, pz + sz * a + uz * c))
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        fs.append(tuple(o + i for i in f))


def _pic_safe(name, rel, strength=1.0):
    path = os.path.join(_ROOT, "assets", "textures", rel)
    if not os.path.exists(path):
        rel = "flow/23_sign_tea.jpg"
        if not os.path.exists(os.path.join(_ROOT, "assets", "textures", rel)):
            return mat(name + "_flat", "#e8b93a", 0.5)
    return pic_mat(name, rel, strength)


def _flag_cord(name, p0, p1, n, sag, flagm, wirem, seed=0):
    """Sagging prayer-flag cord built around its midpoint pivot and registered for lifelib sway."""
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
        _rod(B, wirem, a, b, 0.03, 0.03)
    for i in range(n):
        u = (i + 0.5) / n
        lx = -L / 2 + L * u
        lz = (p0[2] + (p1[2] - p0[2]) * u) - mid[2] - sag * (1 - (2 * u - 1) ** 2)
        B.box((lx, 0.0, lz - 0.17), (0.34, 0.05, 0.30), flagm[i % 5])
    for ob in B.build():
        ob.location = mid
        ob.rotation_euler = (0, 0, yaw)
        lifelib.register(ob, "sway", amp=2.2, freq=0.38, axis="z", seed=seed, gust=0.6)


def build(rng, lk):
    lifelib.clear()
    lit = lk.get("name") in ("dusk", "night")
    NM = nep_mats("pct", real=True, detail=True)
    PM = pokhara_props.props_materials("pct_pkp")
    grass = grass_mat("pct_grass")
    road = asphalt_mat("pct_road")
    walk = concrete_mat("pct_walk", tint="#c4bba8")
    wood = mat("pct_wood", "#6b4423", 0.68)
    darkwood = mat("pct_darkwood", "#3a2415", 0.7)
    stone = mat("pct_stone", "#8c867f", 0.85)
    slate = tex_mat("pct_slate_tex", "slate", tile=5.0, tint="#93a5bb", tint_mix=0.3, rough=0.8, normal=0.7)
    white = mat("pct_white", "#e8e2d4", 0.82)
    lampglow = emit_mat("pct_lamp", "#ffc27a", 3.0)
    wirem = mat("pct_wire", "#1c1c22", 0.7)
    flagm = [mat("pct_flag%d" % i, c, 0.9) for i, c in enumerate(FLAG)]
    shopmats = [mat("pct_shop%d" % i, c, 0.8) for i, c in enumerate(SHOP)]
    signmats = [mat("pct_sign%d" % i, c, 0.5) for i, c in enumerate(("#e8b93a", "#3a6fd8", "#c93a32", "#2f9e44", "#e8e2d4"))]

    plane("pct_ground", -90, -60, 90, 40, 0.0, grass)
    plane("pct_ground_far", -500, -1200, 500, -50, -0.06,
          tex_mat("pct_far_grass", "grass", tile=16.0, tint="#5f7d4f", tint_mix=0.5, rough=0.95, normal=0.3))
    _all3d_backdrop(lk, loc=(60.0, -520.0, -15.0), scale=0.80)
    plane("pct_road", -90, -6, 90, 6, 0.02, road)
    plane("pct_walk_n", -90, -15, 90, -6, 0.03, walk)
    plane("pct_walk_s", -90, 6, 90, 15, 0.03, walk)

    B = Batch("pct_city_set")
    # Lakeside shopfront row (y=-13.2, fronts at y=-11.2): real nepalikit v2 houses,
    # two units per 13 m bay, Flow Devanagari sign cards + swaying canvas awnings.
    bay_xs = [-26.0, -13.0, 0.0, 13.0, 26.0]
    wall_keys = ["ochre", "sand", "rose", "white", "teal"]
    sign_rels = ("flow/23_sign_tea.jpg", "flow/24_sign_food.jpg", "flow/25_sign_momo.jpg",
                 "flow/26_sign_lodge.jpg", "flow/27_sign_guest.jpg")
    sign_mats = [_pic_safe("pct_signm%d" % i, rel, 1.1) for i, rel in enumerate(sign_rels)]
    awning_mats = [PM["canvas_red"], PM["canvas_blue"], PM["canvas_teal"], PM["canvas_cream"], PM["flower_y"]]
    awn_trim = PM["darkwood"]
    sign_idx = 0
    for bi, cx in enumerate(bay_xs):
        for side, sgn in ((0, -1.0), (1, 1.0)):
            gx = cx + sgn * 3.25
            right_unit = side == 1
            kind = ("newari", "ghar", "ghar", "newari", "ghar")[bi] if right_unit else "shop"
            wall_key = wall_keys[(bi + side) % len(wall_keys)]
            floors = 3 if (bi in (1, 3) and not right_unit) else 2
            fh = 2.25 if floors == 3 else 2.42
            ghar(B, NM, gx, -13.2, w=6.0, d=4.0, floors=floors, fh=fh, kind=kind,
                 wall=NM[wall_key], face=1, lit=lit, seed=100 + bi * 2 + side,
                 side_windows=True, detail=True, chimney=(kind == "ghar"))
            if kind == "shop":
                # Flow Devanagari sign card over the roller shutter (ghar signboard sits at z=fh+0.04)
                sign_mats_i = sign_mats[sign_idx % len(sign_mats)]
                sx = gx - 6.0 * 0.08
                pic_plane("pct_sign%d" % sign_idx, (sx, -13.2 + 2.0 + 0.24, 0.32 + fh - 0.28 + 0.02),
                          1.95, 0.46, sign_mats_i, flip=True)
                sign_idx += 1
        # sloped canvas awning over the bay, pivoted on the wall so lifelib can sway it
        aw = Batch("pct_awning%d" % bi)
        aw.box((0.0, 0.80, -0.02), (11.5, 1.62, 0.09), awning_mats[bi % len(awning_mats)])
        aw.box((0.0, 1.61, -0.19), (11.5, 0.05, 0.28), awn_trim)
        for ob in aw.build():
            ob.location = (cx, -11.18, 3.02)
            lifelib.register(ob, "sway", amp=1.8, freq=0.42, axis="x", seed=210 + bi, gust=0.5)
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
    # street lamps along both walks
    for lx in (-20, -7, 7, 20):
        B.box((lx, -7.5, 2.0), (0.16, 0.16, 4.0), darkwood)
        B.box((lx, 8.5, 2.0), (0.16, 0.16, 4.0), darkwood)
    # low planters on the camera side (front-lane dressing, never blocks centre)
    for px in (-16, 17):
        B.box((px, 10, 0.4), (4.5, 1.2, 0.8), stone)
        B.box((px, 10, 1.05), (4.3, 1.0, 0.5), slate)
    # marigold garlands (sayapatri) across the first three shopfronts
    mari1 = mat("pct_mari1", "#f28c1e", 0.7)
    mari2 = mat("pct_mari2", "#f7c948", 0.7)
    for si in range(3):
        scx = bay_xs[si]
        hz = 3.35
        for i in range(13):
            t = i / 12.0
            gx = scx - 4.5 + 9.0 * t
            gz = hz - 0.5 * (1 - (2 * t - 1) ** 2)
            B.box((gx, -10.45, gz), (0.34, 0.34, 0.34), mari1 if i % 2 else mari2)
    B.build()

    # festoon bulbs across two shopfronts (emissive only, dusk/night glow)
    festmat = emit_mat("pct_festoonm", "#ffd9a0", 2.5)
    for fx0 in (-19.5, 6.5):
        for i in range(10):
            t = i / 9.0
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(fx0 + 13.0 * t, -9.6, 4.1 - 0.5 * (1 - (2 * t - 1) ** 2)))
            ob = bpy.context.object
            ob.name = "pct_festoonbulb"
            ob.data.materials.append(festmat)

    # reusable street kit: vehicles, animals, shelter, carts, props, wires, markings
    Bk = Batch("pct_kit")
    scooter(Bk, 8, -8.2, 0, mat("pct_scootb", "#c93a32", 0.5))
    bicycle(Bk, -18, -9.2, 0, mat("pct_bikef", "#2e6b8a", 0.5))
    pokhara_props.street_dog(Bk, PM, 5, 7.6, 0, pose="sit", seed=3)
    pokhara_props.cow_v2(Bk, PM, -14, -8.4, 0, yaw=180, pose="rest", variant="tan", seed=4)
    pokhara_props.bus_shelter(Bk, PM, 15, 8.2, 0, yaw=0, seed=5)
    pokhara_props.street_cart(Bk, PM, 11.5, -3.8, 0, yaw=0, seed=6)
    pokhara_props.trash_bin(Bk, PM, -17.0, 7.2, 0.03, yaw=20, seed=7)
    pokhara_props.trash_bin(Bk, PM, 13.0, 7.0, 0.03, yaw=200, seed=8)
    pokhara_props.signpost(Bk, PM, -5.0, 8.2, 0.03, yaw=180, seed=9)
    for k, (ux, uy, col) in enumerate([(-19, 11.0, "red"), (-10, 10.6, "teal"), (18, 11.0, "blue")]):
        pokhara_props.cafe_umbrella(Bk, PM, ux, uy, 0.03, yaw=k * 35, color=col, table=True, chairs=2, seed=k)
    for bx_, col in [(-17.0, "cream"), (16.0, "cream")]:
        pokhara_props.lantern_bollard(Bk, PM, bx_, 8.6, 0.03, yaw=0, seed=11)
    # continuous angled overhead utility poles + sagging wires along the shop kerb
    pole_xs = [-38.0, -21.0, -4.0, 13.0, 30.0, 42.0]
    pole_y = -6.7
    for px in pole_xs:
        Bk.box((px, pole_y, 3.35), (0.20, 0.20, 6.7), darkwood)
        Bk.box((px, pole_y, 6.25), (0.14, 1.5, 0.12), darkwood)
        Bk.box((px, pole_y, 5.75), (0.10, 1.0, 0.10), darkwood)
    for p0x, p1x in zip(pole_xs, pole_xs[1:]):
        for wy, wz in ((pole_y - 0.65, 6.22), (pole_y + 0.65, 6.22), (pole_y - 0.42, 5.72), (pole_y + 0.42, 5.72)):
            wpts = [(p0x + (p1x - p0x) * (seg / 12.0), wy,
                     wz - 0.55 * math.sin(math.pi * (seg / 12.0))) for seg in range(13)]
            for a, b in zip(wpts, wpts[1:]):
                _rod(Bk, wirem, a, b, 0.04, 0.04)
    # service drops from poles to nearby shop facades
    for px, hx in ((-21.0, -22.75), (-4.0, -3.25), (13.0, 9.75), (30.0, 29.25)):
        _rod(Bk, wirem, (px, pole_y, 6.20), (hx, -11.0, 5.2), 0.03, 0.03)
    # road markings + puddles
    for dx in range(-30, 31, 4):
        Bk.box((dx, 0, 0.07), (1.8, 0.18, 0.05), white)
    for cz2 in range(-5, 6, 2):
        Bk.box((6, cz2, 0.07), (0.7, 1.5, 0.05), white)
    pud = mat("pct_puddle", "#2a3644", 0.05, spec=1.0)
    for px, py in [(-9, 3.2), (11, -3.4)]:
        Bk.box((px, py, 0.06), (3.2, 1.7, 0.05), pud)
    Bk.build()

    # prayer-flag cords across the road (sway via lifelib)
    for fi, fx0 in enumerate((-20.0, -7.0, 7.0, 20.0)):
        _flag_cord("pct_flags%d" % fi, (fx0, -7.5, 4.05), (fx0, 8.5, 4.05), 16, 0.75,
                   flagm, wirem, seed=300 + fi)

    # vegetation: pokhara_props grass fields / trees / shrubs / wildflowers replace cone tufts
    PM = pokhara_props.props_materials("pct_pkp")
    Bv = Batch("pct_veg")
    pokhara_props.grass_field(
        Bv, PM, (-34.0, -22.5, 34.0, -15.4), density=0.10, min_dist=0.85, seed=41,
        keep_clear_fn=lambda x, y: any(abs(x - gx) < 3.7 for gx in (-31, -16, -1, 15, 30)))
    pokhara_props.grass_field(
        Bv, PM, (-34.0, 15.2, 34.0, 17.2), density=0.16, min_dist=0.75, seed=42,
        keep_clear_fn=lambda x, y: any(abs(x - hx) < 3.4 and y > 17.5 for hx in (-39, -24.5, -16, 16.5, 25, 39)))
    for k, (tx, ty, sc, br) in enumerate([(-34.0, -20.0, 1.05, True), (-18.0, -20.5, 0.95, True),
                                         (5.0, -20.8, 1.0, False), (23.0, -20.0, 1.05, True),
                                         (35.0, -19.5, 0.95, True), (-30.0, 17.8, 0.85, True),
                                         (33.0, 18.0, 0.9, True)]):
        if br:
            pokhara_props.broadleaf_tree(Bv, PM, tx, ty, 0.0, scale=sc, seed=500 + k)
        else:
            pokhara_props.pine_tree(Bv, PM, tx, ty, 0.0, scale=sc, seed=520 + k)
    for k, (sx_, sy_, sc) in enumerate([(-15.6, 10.6, 0.85), (-14.0, 10.2, 0.65), (18.2, 10.5, 0.8),
                                        (19.6, 10.1, 0.6), (-29.0, 13.8, 0.9), (30.5, 14.2, 0.85)]):
        pokhara_props.shrub(Bv, PM, sx_, sy_, 0.0, scale=sc, seed=540 + k)
    for k, (wx_, wy_) in enumerate([(-12.5, 15.8), (-4.5, 16.0), (6.5, 15.9), (13.0, 16.2),
                                    (24.5, 15.8), (-24.0, 16.0)]):
        pokhara_props.wildflower_patch(Bv, PM, wx_, wy_, 0.0, radius=1.0, count=8, seed=560 + k)
    Bv.build()

    # warm practical lights at the street lamps
    for lx, ly in [(-20, -7.5), (-7, -7.5), (7, -7.5), (20, -7.5), (-20, 8.5), (20, 8.5)]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(lx, ly, 4.15))
        bulb = bpy.context.object
        bulb.name = "pct_lampbulb"
        bulb.data.materials.append(lampglow)
        point((lx, ly, 4.15), "#ffc27a", 40, 0.4)
    for lx, ly in [(-17.0, 8.6), (16.0, 8.6)]:
        point((lx, ly, 1.45), "#ffc27a", 16, 0.35)

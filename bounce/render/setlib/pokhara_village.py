"""pokhara_village: all-3D set — village square + homestay hero house
behind the actors (-y): nepalikit v2 detailed houses, stone chautari platform
with pipal tree, swaying prayer flags, textured terraced fields backdrop with
detailed hamlets, 3D Himalaya + foothills + procedural sky, pokhara_props trees/grass/props,
Actors near origin."""
import math
import os
import sys

import bpy
from sets import (Batch, mat, plane, point, grass_mat, tex_mat, box_tex_mat, stepped_wall,
                  pic_mat, pic_plane, emit_mat)
from streetkit import cow
from nepalikit import materials as nep_mats, ghar, hamlet

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import lifelib
import pokhara_props
from pokhara_stall import _flag_cord, _rod, _all3d_backdrop

_ROOT = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))
FLAG = ["#3a6fd8", "#e8e2d4", "#c93a32", "#2f9e44", "#e8b93a"]


def build(rng, lk):
    lifelib.clear()
    lit = lk.get("name") in ("dusk", "night")
    NM = nep_mats("pv", real=True, detail=True)
    PM = pokhara_props.props_materials("pv_pkp")
    grass = grass_mat("pv_grass")
    stone = tex_mat("pv_stone_tex", "stone", tile=7.0, tint="#a89f96", tint_mix=0.25, rough=0.95, normal=0.7)
    darkstone = mat("pv_darkstone", "#6e675f", 0.9)
    timber = mat("pv_timber", "#4a3220", 0.8)
    wood = mat("pv_wood", "#6b4423", 0.68)
    white = mat("pv_white", "#e8e2d4", 0.82)
    slate = tex_mat("pv_slate_tex", "slate", tile=5.0, tint="#93a5bb", tint_mix=0.3, rough=0.8, normal=0.7)
    dirt = box_tex_mat("pv_dirt", "dirt", tile=4.0, tint="#8a6844", tint_mix=0.35, rough=0.95, normal=0.5)
    terra = box_tex_mat("pv_terra", "dirt", tile=5.0, tint="#6e7d48", tint_mix=0.55, rough=0.95, normal=0.5)
    terra2 = box_tex_mat("pv_terra2", "grass", tile=6.0, tint="#4f7a3a", tint_mix=0.45, rough=0.95, normal=0.4)
    flagmats = [mat("pv_flag%d" % i, c, 0.9) for i, c in enumerate(FLAG)]
    wirem = mat("pv_wire", "#1c1c22", 0.7)

    plane("pv_ground", -70, -55, 70, 35, 0.0, grass)
    plane("pv_ground_far", -500, -1200, 500, -50, -0.06,
          tex_mat("pv_far_grass", "grass", tile=16.0, tint="#5f7d4f", tint_mix=0.5, rough=0.95, normal=0.3))
    _all3d_backdrop(lk, loc=(40.0, -680.0, -15.0), scale=0.80)
    plane("pv_path", -1.3, -8, 1.3, 26, 0.03, dirt)
    plane("pv_yard", -13, -14, 13, -4, 0.02, dirt)

    # terraced fields backdrop (textured stepped walls) + detailed hillside hamlets
    Bh = Batch("pv_terraces")
    stepped_wall(Bh, -60, -30, 120, 5.0, terra, depth=5.0, rng=rng)
    stepped_wall(Bh, -65, -42, 130, 9.0, terra2, depth=6.0, rng=rng)
    stepped_wall(Bh, -70, -54, 140, 14.0, terra, depth=7.0, rng=rng)
    Bh.box((0, -34.5, 3.15), (96, 3.0, 6.3), terra)
    Bh.box((0, -48.0, 5.7), (116, 3.2, 11.4), terra2)
    hwalls = [NM["white"], NM["ochre"], NM["rose"], NM["sand"]]
    hroofs = [NM["slate"], NM["tile"]]
    hlit = NM["winlit"] if lit else None
    hamlet(Bh, hwalls, hroofs, hlit, rng, -44, 44, -34.2, 6.3, 26, w=(1.8, 3.0), gap=1.2,
           lit_prob=0.3, face=1, detail=True)
    hamlet(Bh, hwalls, hroofs, hlit, rng, -52, 52, -48.0, 11.4, 30, w=(2.0, 3.4), gap=1.2,
           lit_prob=0.3, face=1, detail=True)
    Bh.build()

    B = Batch("pv_village_set")
    # hero homestay house west-centre (-4, -9.5): real nepalikit v2 detailed ghar
    # (stone-style plinth, timber bands, plaster upper walls, slate roof, porch front)
    ghar(B, NM, -4.0, -9.5, w=5.6, d=4.0, floors=2, fh=2.5, kind="ghar", wall=NM["white"],
         face=1, lit=lit, seed=50, chimney=True, detail=True, side_windows=True)
    # front step + Flow guest sign board above the torana
    B.box((-4.0, -7.25, 0.09), (1.9, 0.7, 0.18), stone)
    B.box((-4.45, -7.34, 3.15), (2.5, 0.12, 0.56), timber)
    pic_plane("pv_sign_guest", (-4.45, -7.26, 3.15), 2.3, 0.46,
              pic_mat("pv_sign_guestm", "flow/27_sign_guest.jpg", 1.1), flip=True)
    # neighbour houses (real detailed ghar) east + far west
    ghar(B, NM, 7.5, -11.0, w=4.6, d=3.4, floors=2, fh=2.2, kind="ghar", wall=NM["ochre"],
         face=1, lit=lit, seed=51, chimney=True, detail=True, side_windows=True)
    ghar(B, NM, -13.0, -13.0, w=4.4, d=3.4, floors=2, fh=2.2, kind="newari",
         face=1, lit=lit, seed=52, detail=True, side_windows=True)
    # more village houses around the square: the street side faces the +y camera (face=1)
    ghar(B, NM, -18.5, -10.0, w=5.2, d=3.8, floors=2, kind="newari", face=1, lit=lit, seed=1,
         detail=True, side_windows=True)
    ghar(B, NM, 13.8, -13.2, w=4.8, d=3.6, floors=2, kind="ghar", wall=NM["ochre"], face=1, lit=lit,
         seed=2, chimney=True, detail=True, side_windows=True)
    ghar(B, NM, 2.2, -17.5, w=5.0, d=3.8, floors=3, fh=2.1, kind="newari", face=1, lit=lit, seed=3,
         detail=True, side_windows=True)
    ghar(B, NM, -9.5, -17.0, w=4.8, d=3.6, floors=2, kind="ghar", wall=NM["rose"], face=1, lit=lit,
         seed=4, detail=True, side_windows=True)
    ghar(B, NM, -9.0, 9.5, w=5.2, d=3.8, floors=2, kind="ghar", wall=NM["white"], face=-1, lit=lit,
         seed=5, chimney=True, detail=True, side_windows=True)
    ghar(B, NM, 9.5, 10.5, w=5.4, d=4.0, floors=2, kind="newari", face=-1, lit=lit, seed=6,
         detail=True, side_windows=True)
    # off-corridor flanks only (az0 wide camera sits at x~1.2, y~25.3, z~2.5 looking -y)
    ghar(B, NM, -15.5, 19.5, w=4.6, d=3.6, floors=2, fh=2.45, kind="shop", wall=NM["teal"],
         sign=NM["red"], face=-1, lit=lit, seed=7, detail=True, side_windows=True)
    ghar(B, NM, 15.5, 20.0, w=4.8, d=3.6, floors=2, kind="ghar", wall=NM["sand"], face=-1, lit=lit,
         seed=8, chimney=True, detail=True, side_windows=True)
    # real stone chautari platform + pipal tree east of the yard (7, -3.2), clear of the (7,-0.5) spot
    pokhara_props.chautari_platform(B, PM, 7.0, -4.0, z=0.0, size=4.2, seed=9)
    # woodpile + hay stack dressing
    for i in range(6):
        B.box((-8.6, -6.5, 0.35 + (i // 3) * 0.55), (1.8, 0.5, 0.45), wood if i % 2 else timber)
    cow(B, -9.5, -1.5, 40, white, timber)
    B.box((11.5, -7, 0.9), (2.0, 1.5, 1.8), mat("pv_hay", "#c9a84c", 0.95))
    # marigold garland across the homestay front
    mari1 = mat("pv_mari1", "#f28c1e", 0.7)
    mari2 = mat("pv_mari2", "#f7c948", 0.7)
    for i in range(13):
        t = i / 12.0
        gx = -6.0 + 4.8 * t
        gz = 2.95 - 0.35 * (1 - (2 * t - 1) ** 2)
        B.box((gx, -7.32, gz), (0.30, 0.30, 0.30), mari1 if i % 2 else mari2)
    # low timber fence along the yard front (path gap in the middle; stops before the chautari)
    for fx in (-12, -9, -6, -3):
        B.box((fx, -3.5, 0.45), (0.18, 0.18, 0.9), timber)
    B.box((-7.5, -3.5, 0.72), (9.0, 0.1, 0.12), timber)
    B.build()

    # swaying prayer flags: homestay roof -> chautari pipal top
    _flag_cord("pv_flags", (-1.4, -8.2, 5.2), (7.0, -4.0, 5.7), 15, 0.8, flagmats, wirem, seed=91)

    # utility poles + sagging wires along the lane + service drop
    Bw = Batch("pv_wires")
    for px, py, hh in ((-11.8, 12.0, 6.4), (11.6, 11.6, 6.2)):
        Bw.box((px, py, hh / 2), (0.18, 0.18, hh), timber)
        Bw.box((px, py, hh - 0.38), (0.12, 1.3, 0.10), timber)
    for wy, wz in ((12.0 - 0.55, 6.05), (12.0 + 0.55, 6.05), (12.0 - 0.35, 5.58), (12.0 + 0.35, 5.58)):
        wpts = [(-11.8 + 23.4 * (s / 14.0), wy + (11.6 - 12.0) * (s / 14.0),
                 wz - 0.95 * math.sin(math.pi * (s / 14.0))) for s in range(15)]
        for a, b in zip(wpts, wpts[1:]):
            _rod(Bw, wirem, a, b, 0.04, 0.04)
    _rod(Bw, wirem, (-11.8, 12.0, 6.0), (-9.0, 9.5, 4.8), 0.03, 0.03)
    Bw.build()

    # swaying canvas awning over the homestay front door (pivot at the wall)
    BAw = Batch("pv_awning")
    BAw.box((0.0, 0.55, -0.06), (3.4, 1.1, 0.07), PM["canvas_red"])
    BAw.box((0.0, 1.1, -0.16), (3.4, 0.05, 0.22), PM["canvas_cream"])
    for ob in BAw.build():
        ob.location = (-2.1, -7.5, 3.0)
        lifelib.register(ob, "sway", amp=1.8, freq=0.42, axis="x", seed=31, gust=0.5)

    # trees + vegetation via pokhara_props (broadleaf/pine/shrub/grass/wildflowers)
    Bt = Batch("pv_trees")
    for k, (tx, ty, sc, br) in enumerate([(-16.0, 3.0, 1.15, False), (17.0, 2.0, 1.05, False),
                                          (-23.5, -6.5, 1.25, False), (18.0, -6.0, 1.1, True),
                                          (-14.0, 14.5, 1.0, True)]):
        if br:
            pokhara_props.broadleaf_tree(Bt, PM, tx, ty, 0.0, scale=sc, seed=600 + k)
        else:
            pokhara_props.pine_tree(Bt, PM, tx, ty, 0.0, scale=sc, seed=620 + k)
    pokhara_props.trash_bin(Bt, PM, -10.5, -2.5, 0.03, yaw=15, seed=3)
    pokhara_props.signpost(Bt, PM, 2.2, 4.2, 0.03, yaw=180, seed=4)
    pokhara_props.lantern_bollard(Bt, PM, -2.2, 4.4, 0.03, yaw=0, seed=5)
    pokhara_props.lantern_bollard(Bt, PM, 2.2, 4.4, 0.03, yaw=0, seed=6)
    pokhara_props.cafe_umbrella(Bt, PM, 4.6, 6.6, 0.03, yaw=20, color="teal", table=True, chairs=2, seed=7)
    Bt.build()

    Bv = Batch("pv_veg")

    def _clear(x, y):
        if abs(x) < 1.75:
            return True
        if abs(x + 4.0) < 3.6 and -11.8 < y < -6.6:
            return True
        if abs(x - 7.5) < 3.1 and -13.2 < y < -8.8:
            return True
        if abs(x + 13.0) < 2.9 and -15.2 < y < -10.8:
            return True
        if (x - 7.0) ** 2 + (y + 4.0) ** 2 < 3.6 ** 2:
            return True
        if abs(x) < 13.0 and -14.0 < y < -4.0:
            return True
        if y > 7.5 and (abs(x + 9.0) < 3.4 or abs(x - 9.5) < 3.6):
            return True
        if y > 16.0 and (abs(x + 15.5) < 3.0 or abs(x - 15.5) < 3.1):
            return True
        return False

    pokhara_props.grass_field(Bv, PM, (-15.0, 2.5, 15.0, 21.0), density=0.20, min_dist=0.68,
                              keep_clear_fn=_clear, seed=61)
    pokhara_props.grass_field(Bv, PM, (-20.0, -22.0, 20.0, -6.0), density=0.14, min_dist=0.85,
                              keep_clear_fn=_clear, seed=62)
    for k, (sx_, sy_, sc) in enumerate([(-12.8, 2.2, 0.85), (-11.4, 6.4, 0.75), (12.5, 2.0, 0.85),
                                        (13.8, 6.8, 0.7), (-5.8, 8.2, 0.8), (5.6, 8.6, 0.8),
                                        (-15.2, -2.0, 0.9), (15.4, -3.0, 0.85)]):
        pokhara_props.shrub(Bv, PM, sx_, sy_, 0.0, scale=sc, seed=640 + k)
    for k, (wx_, wy_) in enumerate([(-7.2, 3.6), (7.8, 3.2), (-4.8, 10.4), (4.6, 10.2),
                                    (11.2, 12.8), (-11.8, 9.0)]):
        pokhara_props.wildflower_patch(Bv, PM, wx_, wy_, 0.0, radius=1.0, count=8, seed=660 + k)
    Bv.build()

    # warm practical porch lamp
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=(-2.1, -7.45, 2.75))
    bulb = bpy.context.object
    bulb.name = "pv_porchlamp"
    bulb.data.materials.append(emit_mat("pv_lamp", "#ffc27a", 3.0))
    point((-4, -5.5, 2.2), "#ffc27a", 30, 0.4)

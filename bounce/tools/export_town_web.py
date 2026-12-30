"""Export the pokhara_town layout as a compact JSON scene for the Three.js + Jolt viewer.

    python3 bounce/tools/export_town_web.py [--out pokhara/viewer/public/town.json]

Coordinates stay in town space (x east, y north, z up); the viewer maps them to Three.js
(x, z, -y).  Houses / hill houses / props are placed from the GLB kits exported by
bounce/tools/export_town_glb.py; the lightweight box data here is the collision/fallback layer.
Every hill house is grounded on townplan.hill_z(x, y).
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
import townplan  # noqa: E402

DEFAULT_OUT = os.path.join(ROOT, "pokhara", "viewer", "public", "town.json")

WALL = {"brick": "#8c3a2c", "ochre": "#bd8746", "white": "#d6cec0"}
ROOF = {"slate": "#39404c", "tile": "#96482f", "tin": "#77838f"}
GROUND = {"grass": "#5c6c4c", "pave": "#b3ab9b", "road": "#3a3d44", "foot": "#aba392",
          "bazaar": "#978d7b", "apron": "#c0b7a4", "step": "#b9b09d", "wood": "#77502e"}

TERRAIN = {"x0": -256.0, "x1": 256.0, "y0": -16.0, "y1": 272.0, "zmin": -2.0, "zmax": 40.0,
           "heightmap": "textures/pokhara_heightmap16.png", "splat": "textures/pokhara_splat.png"}

HARLEY_TINT = {
    "harley": [1.0, 1.0, 1.0], "harley_red": [1.0, 0.82, 0.82], "harley_orange": [1.0, 0.9, 0.78],
    "harley_blue": [0.8, 0.87, 1.0], "harley_chrome": [1.0, 1.0, 1.0],
    "harley_olive": [0.9, 0.94, 0.8], "harley_touring": [1.0, 1.0, 1.0],
}
BOAT_KIT = {"rowboat": "rowboat", "rowboat_red": "rowboat", "rowboat_yellow": "rowboat",
            "rowboat_blue": "rowboat", "rowboat_man": "rowboat"}
BOAT_TINT = {"rowboat": [1.0, 1.0, 1.0], "rowboat_red": [1.0, 0.85, 0.8],
             "rowboat_yellow": [1.0, 0.95, 0.72], "rowboat_blue": [0.82, 0.9, 1.0],
             "rowboat_man": [0.97, 0.97, 0.97]}


def _r(v, n=3):
    return round(float(v), n)


def build_scene():
    boxes = []

    def box(kind, color, x, y, z0, z1, w, d, yaw=0.0, collider=True, shadow=True):
        boxes.append({"kind": kind, "color": color, "x": _r(x), "y": _r(y), "z0": _r(z0), "z1": _r(z1),
                      "w": _r(w), "d": _r(d), "yaw": _r(yaw), "collider": bool(collider),
                      "shadow": bool(shadow)})

    def flat(kind, color, rect, z, thick=0.4):
        x0, y0, x1, y1 = rect
        box(kind, color, (x0 + x1) / 2.0, (y0 + y1) / 2.0, z - thick, z, x1 - x0, y1 - y0,
            collider=False, shadow=False)

    # ---- walkable ground surfaces (visual fallback; terrain heightfield drives physics)
    flat("ground", GROUND["grass"], (-240.0, townplan.SHORE_Y, 240.0, 260.0), 0.0, thick=1.0)
    flat("promenade", GROUND["pave"], townplan.PROMENADE, 0.04)
    flat("road", GROUND["road"], townplan.ROAD, 0.045)
    flat("footpath", GROUND["foot"], townplan.FOOTPATH, 0.042)
    flat("bazaar", GROUND["bazaar"], townplan.BAZAAR, 0.043)
    flat("apron", GROUND["apron"], (-22.0, -7.0, 22.0, -5.5), 0.055)
    h = townplan.LANE_WIDTH / 2.0
    for cx in townplan.LANES:
        flat("lane", GROUND["pave"], (cx - h, townplan.LANE_Y0, cx + h, townplan.LANE_Y1), 0.038)

    # ---- kerbs (low boxes you can step over)
    for x0, x1 in ((-150.0, -23.0), (23.0, 150.0)):
        box("kerb", "#cfc8b8", (x0 + x1) / 2.0, -11.35, 0.0, 0.17, x1 - x0, 0.28)
        box("kerb", "#cfc8b8", (x0 + x1) / 2.0, -6.1, 0.0, 0.19, x1 - x0, 0.30)
        box("kerb_tactile", "#d8b24a", (x0 + x1) / 2.0, -10.0, 0.04, 0.064, x1 - x0, 0.4,
            collider=False, shadow=False)
    box("kerb", "#cfc8b8", 0.0, 0.86, 0.0, 0.19, 360.0, 0.30)

    # ---- lakeside road markings (dashed centre, edge lines, zebra crosswalks at cross lanes)
    for rx in range(-175, 176, 6):
        box("paint", "#e8e2d2", float(rx), -2.5, 0.045, 0.057, 2.6, 0.14, collider=False, shadow=False)
    for ry in (-5.55, 0.55):
        box("paint", "#e8e2d2", 0.0, ry, 0.045, 0.057, 360.0, 0.12, collider=False, shadow=False)
    for lx in townplan.LANES:
        for zi in range(-2, 3):
            box("paint", "#e8e2d2", lx + zi * 1.15, -2.5, 0.046, 0.058, 0.62, 5.2,
                collider=False, shadow=False)

    # ---- bazaar stone kerbs + drainage strips across the 5 cross-lane junctions
    bz_spans = [(-180.0, -114.2), (-105.8, -59.2), (-50.8, -4.2), (4.2, 50.8), (59.2, 105.8), (114.2, 180.0)]
    for x0, x1 in bz_spans:
        cx, ln = (x0 + x1) / 2.0, x1 - x0
        for ky, dy_drain in ((60.82, 0.30), (69.18, -0.30)):
            box("kerb", "#cfc8b8", cx, ky, 0.025, 0.165, ln, 0.34)
            box("drain", "#2b3036", cx, ky + dy_drain, 0.04, 0.056, ln, 0.24, collider=False, shadow=False)
    # cross-lane concrete kerbs
    lane_y_spans = [(4.0, 60.5), (69.5, 140.0)]
    for lx in townplan.LANES:
        for y0, y1 in lane_y_spans:
            cy, ln = (y0 + y1) / 2.0, y1 - y0
            for sgn in (-1.0, 1.0):
                box("kerb", "#cfc8b8", lx + sgn * (h + 0.14), cy, 0.025, 0.145, 0.28, ln)
    # low compound walls between rows
    for row_y in (21.0, 43.0, 87.0, 109.0):
        for x0, x1 in bz_spans:
            cx, ln = (x0 + x1) / 2.0, x1 - x0
            box("wall", "#a39c90", cx, row_y, 0.0, 0.96, ln - 0.6, 0.34)
            box("wall_cap", "#c7bda9", cx, row_y, 0.95, 1.05, ln - 0.4, 0.44, collider=False)

    # ---- ghat steps (8 steps down toward the water)
    for i in range(8):
        top = 0.32 - i * 0.075
        box("step", GROUND["step"], 0.0, -7.1 - (i + 0.5) * 0.68, -0.6, top, 44.0, 0.68, shadow=False)

    # ---- jetty: one walkable deck + posts + lamp head
    box("jetty", GROUND["wood"], -75.0, -28.3, -0.15, 0.15, 2.6, 30.8)
    for py in (-13.0, -18.0, -23.0, -28.0, -33.0, -38.0, -43.0):
        for px in (-76.15, -73.85):
            box("post", "#3c2716", px, py, -0.2, 0.75, 0.28, 0.28, collider=False, shadow=False)
    box("post", "#3c2716", -73.95, -43.4, 0.15, 4.2, 0.14, 0.14, collider=False)
    box("lamp", "#ffc27a", -74.58, -43.4, 3.7, 3.95, 0.30, 0.26, collider=False, shadow=False)

    # ---- 210 house instances (kits in viewer; lightweight dims for fallback + colliders)
    templates = {}
    for name, t in townplan.TEMPLATES.items():
        templates[name] = {
            "kind": t["kind"], "w": t["w"], "d": t["d"], "floors": t["floors"],
            "wall": WALL[t["wall"]], "roof": ROOF[t["roof"]],
            "body_h": _r(2.9 * t["floors"] + 0.25),
            "wall_key": t["wall"], "roof_key": t["roof"],
        }
    houses = []
    for p in townplan.house_plots():
        houses.append({
            "id": p["id"], "template": p["template"], "x": _r(p["x"]), "y": _r(p["y"]),
            "face": p["face"], "yaw": _r(p["yaw"]), "side_open": p["side_open"],
            "w": p["w"], "d": p["d"],
        })

    # ---- 220 hill houses grounded on townplan.hill_z(x, y)
    hill_houses = []
    for i, p in enumerate(townplan.hill_plots()):
        hill_houses.append({
            "id": p["id"], "template": p["template"], "x": _r(p["x"]), "y": _r(p["y"]),
            "z": _r(townplan.hill_z(p["x"], p["y"])), "yaw": _r(p["yaw"]),
            "scale": _r(p["scale"]), "face": -1,
        })

    # ---- hill footpath waypoints (z from hill_z)
    hill_path_points = [{"x": _r(x), "y": _r(y), "z": _r(townplan.hill_z(x, y))}
                        for x, y in townplan.hill_path_points()]

    # ---- harleys (5 legacy spots + 2 lakeside pullout bays)
    harley_spots = []
    for prop, hx, hy, hyaw in townplan.harley_spots():
        kit = "harley_touring" if prop == "harley_touring" else "harley"
        harley_spots.append({"prop": prop, "kit": kit, "x": _r(hx), "y": _r(hy), "z": 0.06,
                             "yaw": _r(hyaw), "tint": HARLEY_TINT.get(prop, [1.0, 1.0, 1.0])})

    # ---- chautaris, bazaar arches, hill path
    chautari_spots = [{"x": _r(cx), "y": _r(cy), "z": 0.0, "size": _r(sz), "seed": int(seed),
                       "kit": "chautari", "yaw": 0.0}
                      for cx, cy, sz, seed in townplan.chautari_spots()]
    bazaar_arch_xs = list(townplan.bazaar_arch_xs())
    arches = [{"x": _r(ax), "y": 65.0, "z": 0.0, "yaw": 90.0, "kit": "bazaar_arch"} for ax in bazaar_arch_xs]

    # ---- boats (jetty/ghat moored + 3 out on the lake) -- same spots as pokhara_town.py
    boat_specs = [
        ("rowboat", -77.2, -17.5, 8), ("rowboat_red", -72.7, -22.0, 188),
        ("rowboat_yellow", -77.3, -27.0, 174), ("rowboat_blue", -72.8, -32.5, 8),
        ("rowboat", 25.5, -13.8, 82), ("rowboat_red", -27.0, -13.6, 96),
        ("rowboat_red", -16.5, -62.0, 38), ("rowboat_man", -49.0, -76.0, -24),
        ("rowboat_blue", -15.0, -86.0, 62),
    ]
    boats = [{"prop": prop, "kit": BOAT_KIT[prop], "x": _r(bx), "y": _r(by), "z": -0.02,
              "yaw": _r(yaw), "tint": BOAT_TINT.get(prop, [1.0, 1.0, 1.0])}
             for prop, bx, by, yaw in boat_specs]

    # ---- bazaar tea stalls (same 6 spots as pokhara_town.py)
    stalls = [{"x": _r(sx), "y": _r(sy), "z": 0.0, "yaw": 0.0, "kit": "tea_stall"}
              for sx, sy in ((-150, 63.6), (-100, 66.4), (-70, 64.0), (26, 63.1), (95, 66.4), (145, 63.6))]

    # ---- town lamps (same positions as pokhara_town.py); viewer instances the lamp_post kit
    lamp_pos = [((x, -7.3), 1) for x in (-135, -100, -40, 40, 100, 135)]
    lamp_pos += [((x, 4.4), -1) for x in (-130, -60, 0, 30, 85, 130)]
    lamp_pos += [((x, 69.6), -1) for x in (-140, -100, -70, -35, 0, 35, 70, 100, 140)]
    lamp_pos += [((x, 60.4), 1) for x in (-118, -42, 18, 82, 128)]
    lamps = [{"x": _r(lx), "y": _r(ly), "z": 0.0, "yaw": 0.0 if arm > 0 else 180.0, "kit": "lamp_post",
              "arm": int(arm)} for (lx, ly), arm in lamp_pos]

    # ---- trees: perimeter rows + north ridge (pokhara_town.py) + 150 hillside scatter (seed 59)
    trees = []

    def tree(kit, x, y, z, scale, seed):
        trees.append({"kit": kit, "x": _r(x), "y": _r(y), "z": _r(z), "scale": _r(scale),
                      "seed": int(seed)})

    t_idx = 0
    for sx in (-1, 1):
        for k, py in enumerate((-6.0, 25.0, 55.0, 85.0, 115.0)):
            sc = 1.5 + 0.12 * k
            if (k + (0 if sx < 0 else 1)) % 3 == 0:
                tree("broadleaf_tree", sx * 200.0, py, -0.05, sc * 0.95, 6000 + t_idx)
            else:
                tree("pine_tree", sx * 200.0, py, -0.05, sc, 6100 + t_idx)
            t_idx += 1
    for k, px in enumerate(range(-225, 226, 30)):
        sc = 1.8 + 0.1 * (k % 4)
        hz = townplan.hill_z(float(px), 256.0) - 0.35
        if k % 3 == 0:
            tree("broadleaf_tree", float(px), 256.5, hz, sc * 0.95, 6200 + t_idx)
        else:
            tree("pine_tree", float(px), 256.5, hz, sc, 6300 + t_idx)
        t_idx += 1
    hill_plots = townplan.hill_plots()
    hpr = random.Random(59)
    placed = 0
    while placed < 150:
        x, y = hpr.uniform(-236.0, 236.0), hpr.uniform(133.0, 256.0)
        if y < 175.0 and any(abs(x - lx) < 9.0 for lx in townplan.LANES):
            continue
        if any(abs(x - p["x"]) < 5.5 and abs(y - p["y"]) < 5.0 for p in hill_plots):
            continue
        sc = hpr.uniform(1.3, 2.5)
        hz = townplan.hill_z(x, y) - 0.25
        if placed % 3 == 0:
            tree("broadleaf_tree", x, y, hz, sc * 0.92, 4000 + placed)
        else:
            tree("pine_tree", x, y, hz, sc, 5000 + placed)
        placed += 1

    # ---- prayer-flag strings + festoon bulbs across the bazaar (pokhara_town.py)
    flag_strings = [{"x": fx, "y0": 56.2, "y1": 73.8, "z_end": 6.2, "sag": 1.15, "n": 18,
                     "width": 0.32, "height": 0.26}
                    for fx in (-122.0, -82.0, -32.0, 14.0, 42.0, 78.0, 122.0)]
    festoons = []
    for bx0, bx1 in ((-32.0, 14.0), (14.0, 42.0), (42.0, 78.0)):
        pts = []
        for i in range(9):
            t = (i + 0.5) / 9.0
            pts.append([_r(bx0 + (bx1 - bx0) * t), 59.5 if i % 2 == 0 else 70.5,
                        _r(5.45 - 0.35 * math.sin(math.pi * t))])
        festoons.append(pts)

    # ---- borrowed street props placed on verified clear ground
    kiosks = [{"x": -84.0, "y": -8.6, "z": 0.04, "yaw": 0.0, "kit": "ticket_kiosk", "w": 3.34, "d": 2.8, "h": 3.56}]
    parked_bus = [{"x": 86.0, "y": -4.4, "z": 0.045, "yaw": 0.0, "kit": "bus", "w": 8.76, "d": 2.94, "h": 3.25}]
    # Tal Barahi island temple in Phewa Lake: pokhara_town.TEMPLE = (-40, -95), drum base z = -1.6
    landmarks = [{"kit": "tal_barahi", "x": -40.0, "y": -95.0, "z": 0.0, "yaw": 0.0}]

    route = townplan.walk_route()[0]
    ex, ey, ez, lx, ly, lz = route[1:7]
    yaw = math.atan2(lx - ex, -(ly - ey))
    start = {"x": _r(ex), "y": _r(ey), "z": 0.08, "yaw": round(yaw, 4)}

    colliders = sum(1 for b in boxes if b["collider"]) + len(houses) + 2
    return {
        "meta": {"generator": "bounce/tools/export_town_web.py", "coords": "x east, y north, z up (studs)",
                 "viewer_maps_to": "(x, z, -y)"},
        "templates": templates,
        "water": {"x0": _r(townplan.LAKE[0]), "y0": _r(townplan.LAKE[1]),
                  "x1": _r(townplan.LAKE[2]), "y1": _r(townplan.LAKE[3]), "z": 0.02,
                  "color": "#173c4a", "deep": "#07202b", "shallow": "#1c555a"},
        "start": start,
        "terrain": TERRAIN,
        "models": {"dir": "models/", "manifest": "models/manifest.json"},
        "ground": [b for b in boxes if b["kind"] in ("ground", "promenade", "road", "footpath",
                                                     "bazaar", "apron", "lane")],
        "boxes": [b for b in boxes if b["kind"] not in ("ground", "promenade", "road", "footpath",
                                                        "bazaar", "apron", "lane")],
        "houses": houses,
        "hill_houses": hill_houses,
        "harley_spots": harley_spots,
        "chautari_spots": chautari_spots,
        "bazaar_arch_xs": bazaar_arch_xs,
        "arches": arches,
        "hill_path_points": hill_path_points,
        "boats": boats,
        "stalls": stalls,
        "lamps": lamps,
        "trees": trees,
        "flags": {"strings": flag_strings, "festoons": festoons,
                  "colors": ["#34599e", "#d8d2c4", "#a8382e", "#2f7a42", "#e8b83a"]},
        "kiosks": kiosks,
        "parked_bus": parked_bus,
        "landmarks": landmarks,
        "counts": {
            "ground": sum(1 for b in boxes if b["kind"] in ("ground", "promenade", "road", "footpath",
                                                            "bazaar", "apron", "lane")),
            "boxes": sum(1 for b in boxes if b["kind"] not in ("ground", "promenade", "road", "footpath",
                                                               "bazaar", "apron", "lane")),
            "houses": len(houses), "hill_houses": len(hill_houses), "trees": len(trees),
            "lamps": len(lamps), "boats": len(boats), "stalls": len(stalls),
            "harleys": len(harley_spots), "chautaris": len(chautari_spots),
            "arches": len(arches), "landmarks": len(landmarks), "colliders": colliders,
            "flag_strings": len(flag_strings), "festoons": len(festoons),
        },
    }


def main():
    out = DEFAULT_OUT
    if "--out" in sys.argv:
        out = sys.argv[sys.argv.index("--out") + 1]
    scene = build_scene()
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf8") as f:
        json.dump(scene, f, separators=(",", ":"), sort_keys=False)
    # self-check: every hill house is grounded on townplan.hill_z
    for p, hh in zip(townplan.hill_plots(), scene["hill_houses"]):
        assert abs(hh["z"] - townplan.hill_z(p["x"], p["y"])) < 0.001, hh["id"]
    print("town.json -> %s (%d bytes) | counts %s" % (out, os.path.getsize(out), scene["counts"]))


if __name__ == "__main__":
    main()

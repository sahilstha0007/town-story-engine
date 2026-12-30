"""Pure-Python layout plan for the opt-in pokhara_town set (no bpy).

Coordinates are studs: x east, y north, z up; the lake is on the -y side.
Every function is deterministic for a fixed seed.
"""
import math
import random

SHORE_Y = -12.0
LAKE = (-9000.0, -2800.0, 9000.0, -12.0)
PROMENADE = (-150.0, -11.5, 150.0, -6.0)
ROAD = (-180.0, -6.0, 180.0, 1.0)
FOOTPATH = (-180.0, 1.0, 180.0, 4.0)
GHAT = (-22.0, -12.5, 22.0, -5.5)
# Cross lanes: x centers; each lane is 7 wide and runs from y=4 to y=140.
LANES = (-110.0, -55.0, 0.0, 55.0, 110.0)
LANE_WIDTH = 7.0
LANE_Y0, LANE_Y1 = 4.0, 140.0
BAZAAR = (-180.0, 61.0, 180.0, 69.0)
ROWS = (10.0, 32.0, 54.0, 76.0, 98.0, 120.0)
# North hillside rising behind the town rows (shared by Blender + web viewer).
HILL_Y0, HILL_Y1, HILL_RISE = 128.0, 256.0, 0.22
HILL_PATH_WIDTH = 2.4

HOUSE_X0, HOUSE_X1 = -175.0, 175.0
HOUSE_GAP = (1.6, 3.2)
LANE_CLEAR = 1.0

TEMPLATES = {
    "newari_tall": {"kind": "newari", "w": 5.6, "d": 4.2, "floors": 3, "wall": "brick", "roof": "slate"},
    "newari_wide": {"kind": "newari", "w": 7.2, "d": 4.4, "floors": 2, "wall": "brick", "roof": "slate"},
    "ghar_hill": {"kind": "ghar", "w": 5.0, "d": 4.0, "floors": 2, "wall": "ochre", "roof": "tile"},
    "ghar_slate": {"kind": "ghar", "w": 6.0, "d": 4.2, "floors": 2, "wall": "white", "roof": "slate"},
    "shop_lakeside": {"kind": "shop", "w": 5.8, "d": 4.4, "floors": 2, "wall": "white", "roof": "slate"},
    "shop_small": {"kind": "shop", "w": 4.4, "d": 3.8, "floors": 1, "wall": "ochre", "roof": "tin"},
}
_WEIGHTS = {
    "newari_tall": 3,
    "newari_wide": 2,
    "ghar_hill": 3,
    "ghar_slate": 2,
    "shop_lakeside": 2,
    "shop_small": 2,
}

WALK = [
    (0,   0,  -9, 3.6,  -40, -95, 22.0),  # ghat/promenade: lake + temple (tilt up ~11 deg)
    (5,   0,  -9, 3.6,    0, -70, 15.5),  # open water pan (tilt up ~11 deg)
    (12, -28, -9, 3.6,  -40.0, -44, 10.8),  # pan across lake, peak left + temple (tilt up ~11 deg)
    (22, -75, -9, 3.6,  -85.0, -44, 10.7),  # jetty/lake, peak left of centre (tilt up ~11 deg)
    (28, -75, -9, 3.6,  -85.0, -44, 10.7),  # short hold
    (33, -55, -9, 3.6,  -55,  15, 3.0),   # turn to cross lane x=-55
    (37, -55,  4, 3.6,  -55,  45, 3.2),   # cross road + footpath
    (50, -55, 65, 3.6,  -20,  65, 3.2),   # lane between rows, arrive bazaar
    (62,   0, 65, 3.6,   30,  65, 3.2),   # bazaar walk
    (74,  55, 65, 3.6,   55,  95, 3.6),   # turn north into lane x=55
    (81,  55, 92, 3.6,   55, 120, 4.2),   # climb lane, hill houses ahead
    (86,  55, 92, 3.6,   20, 110, 4.0),   # end hold on houses
]


def _hit(a, b, pad=0.0):
    """Axis-aligned rect overlap, growing `a` by `pad` on every side."""
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or
                a[3] + pad <= b[1] or b[3] + pad <= a[1])


def _lane_rects():
    h = LANE_WIDTH / 2.0
    return tuple((cx - h, LANE_Y0, cx + h, LANE_Y1) for cx in LANES)


def _plot_rect(p):
    return (p["x"] - p["w"] / 2.0, p["y"] - p["d"] / 2.0,
            p["x"] + p["w"] / 2.0, p["y"] + p["d"] / 2.0)


def _side_open(rect, lanes):
    """Return 'w', 'e', 'ew', or None for house ends adjacent to a cross lane."""
    tags = []
    for lx0, _, lx1, _ in lanes:
        if 0.0 <= rect[0] - lx1 <= 5.5:
            tags.append("w")
        if 0.0 <= lx0 - rect[2] <= 5.5:
            tags.append("e")
    return "".join(sorted(set(tags))) or None


def hill_z(x, y):
    """Deterministic north-hillside elevation shared by Blender and the web viewer."""
    if y <= HILL_Y0:
        return 0.0
    dy = y - HILL_Y0
    t = min(1.0, dy / (HILL_Y1 - HILL_Y0))
    ridge = (1.6 * math.sin(x * 0.021 + 0.4) + 1.1 * math.cos(x * 0.047 + y * 0.028)) * t
    return max(0.0, dy * HILL_RISE + ridge)


def hill_path_points():
    """Ordered (x, y) waypoints of the winding stone hill footpath.

    Returns a tuple of 12 float (x, y) pairs from the north end of lane
    x = 55 at y = 140, climbing north over the hill; ground height at each
    point is hill_z(x, y). The HILL_PATH_WIDTH corridor stays clear of every
    house plot and lane.
    """
    return (
        (55.0, 140.0),
        (55.0, 152.0),
        (61.0, 164.0),
        (67.0, 177.0),
        (70.0, 189.0),
        (71.0, 199.0),
        (72.0, 210.0),
        (48.0, 214.0),
        (42.0, 222.0),
        (46.0, 233.0),
        (48.5, 243.0),
        (52.0, 252.0),
    )


def chautari_spots():
    """Existing 3 chautari squares as a tuple of (x, y, size, seed) tuples."""
    return (
        (-42.0, 47.4, 4.6, 101),
        (67.0, 82.6, 4.6, 102),
        (42.0, 104.6, 4.6, 103),
    )


def bazaar_arch_xs():
    """Returns a tuple of the 2 bazaar arch x positions (clearance z >= 5.2); see bazaar_arch_placements()."""
    return (-55.0, 55.0)


def bazaar_arch_placements():
    """(x, y, yaw) of the 2 welcome arches.

    West arches cross-lane x=-55 just south of the bazaar (passage along the lane); east spans the
    bazaar street at x=55. The walk route stays clear of every leg.
    """
    return ((-55.0, 59.5, 0.0), (55.0, 65.0, 90.0))


HARLEY_BAY = (-75.4, 3.7, -68.6, 6.2)  # paved lakeside pullout bay (x0, y0, x1, y1)


def harley_spots():
    """The single Harley-Davidson in Pokhara: Sahil's bike at the lakeside pullout bay (seen at t=29 s)."""
    return (
        ("harley", -72.0, 4.7, -88.0),
    )


def house_plots(seed=7):
    """Street rows of full houses. x, y is the footprint center.

    Row y=54 sits south of the bazaar (y=61..69), so it faces north (face=+1, yaw=180)
    to show active shopfronts instead of blank rear walls. All other rows face south.
    """
    names = list(TEMPLATES)
    weights = [_WEIGHTS[n] for n in names]
    lanes = _lane_rects()
    out = []
    for row_index, y in enumerate(ROWS):
        rng = random.Random(seed + row_index)
        x = HOUSE_X0  # left edge of the next footprint
        face = 1 if y == 54.0 else -1
        yaw = 180.0 if face == 1 else 0.0
        while True:
            name = rng.choices(names, weights=weights)[0]
            t = TEMPLATES[name]
            w, d = t["w"], t["d"]
            if x + w > HOUSE_X1:
                break
            rect = (x, y - d / 2.0, x + w, y + d / 2.0)
            blocker = next((b for b in (*lanes, GHAT) if _hit(rect, b, LANE_CLEAR)), None)
            if blocker is not None:
                # push past the lane (plus its 1.0 clearance) and try again
                x = blocker[2] + LANE_CLEAR + rng.uniform(*HOUSE_GAP)
                continue
            out.append({
                "id": "house_%03d" % len(out),
                "template": name,
                "x": round(x + w / 2.0, 3),
                "y": float(y),
                "face": face,
                "yaw": yaw,
                "side_open": _side_open(rect, lanes),
                "w": w,
                "d": d,
            })
            x += w + rng.uniform(*HOUSE_GAP)
    return out


def walk_route():
    return list(WALK)


def walkable_rects():
    return [PROMENADE, ROAD, FOOTPATH, GHAT, BAZAAR, *_lane_rects()]


def hill_plots(seed=11):
    """220 tiny far houses on the hill north of town, alternating two templates."""
    rng = random.Random(seed)
    houses = [_plot_rect(p) for p in house_plots()]
    blockers = (*_lane_rects(), GHAT, *houses)
    out = []
    while len(out) < 220:
        x = rng.uniform(-230.0, 230.0)
        y = rng.uniform(132.0, 250.0)
        rect = (x - 3.0, y - 2.5, x + 3.0, y + 2.5)
        if any(_hit(rect, b, LANE_CLEAR) for b in blockers):
            continue
        out.append({
            "id": "hill_%03d" % len(out),
            "template": "hill_a" if len(out) % 2 == 0 else "hill_b",
            "x": round(x, 3),
            "y": round(y, 3),
            "yaw": round(rng.uniform(-0.35, 0.35), 4),
            "scale": round(rng.uniform(0.85, 1.25), 3),
        })
    return out

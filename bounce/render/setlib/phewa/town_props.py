"""phewa.town_props: street utility poles, sagging overhead wires and bazaar crate clusters
for the Pokhara town set (pokhara_town), extending the existing dressing props.

Pure Python at import (no bpy; ``bpy``/``sets``/``pokhara_props`` are imported only inside
``build`` / ``_cleanup``), deterministic in ``seed`` and idempotent (removes its own
``town_props_*`` objects and orphan meshes before rebuilding).

layout(seed=0) -> dict:
    poles: 11 dicts {x, y, yaw, height, seed, transformer, junction} along the north footpath
           edge at y=1.95 (footpath strip y 1..4), x in [-158, 158], gaps 30..38 m, >= 4.5 m from
           the cross lanes and >= 5 m from the bus shelter footprint. Crossarm runs across the
           footpath (yaw=90), wires attach at y = pole_y - 0.52, pole_y, pole_y + 0.52.
    junction_boxes: 2 tuples (x, y, z_above_ground) on the junction-flagged poles.
    crate_clusters: 6 tuples (x, y, yaw, kind, seed) tucked beside the existing bazaar stalls,
           inside y 60.8..69.2, outside the camera corridor |y-65|<1.8 for |x|<62 and outside the
           cross-lane x=+-55 corridors.

Blender entry: ``build(rng=None, lk=None, PM=None) -> {"poles", "wires", "crate_clusters", "objects"}``
(``wires`` counts wire strands, i.e. 3 per span; ``rng``/``lk`` are accepted for the setlib
contract and unused). Prefabs: ``utility_pole`` and ``crate_cluster`` merge into a ``sets.Batch``.
"""
import math
import os
import random
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_SETLIB = os.path.dirname(_HERE)
_RENDER = os.path.dirname(_SETLIB)
for _p in (_RENDER, _SETLIB):
    if _p not in sys.path:
        sys.path.insert(0, _p)

PREFIX = "town_props_"
GROUND_Z = 0.045
POLE_Y = 1.95
POLE_H = 7.30
POLE_XS = (-158.0, -126.0, -96.0, -66.0, -36.0, -6.0, 24.0, 60.0, 90.0, 120.0, 158.0)
TRANSFORMER_POLES = (2, 8)       # indices into POLE_XS
JUNCTION_POLES = (4, 6)
POLE_INS_X = (-0.52, 0.0, 0.52)  # crossarm insulator offsets (world y offsets at yaw=90)
POLE_ATTACH_Z = 6.90
WIRE_SAG = (0.62, 0.78)
WIRE_SEGS = 8
WIRE_W = 0.045

LANES = (-110.0, -55.0, 0.0, 55.0, 110.0)
LANE_CLEAR = 4.5
BUS_SHELTER = (-87.0, 1.8, -81.0, 4.2)
BAZAAR_Y = (60.8, 69.2)
STALLS = ((-150.0, 63.6), (-100.0, 66.4), (-70.0, 64.0), (26.0, 63.1),
          (95.0, 66.4), (145.0, 63.6))
# base (x, y, yaw, kind) beside each stall; yaw is jittered +-3.5 deg by layout(seed)
CRATE_BASE = (
    (-153.10, 63.75, 6.0, "produce"),
    (-96.60, 66.60, -10.0, "grain"),
    (-66.85, 64.35, 4.0, "produce"),
    (22.75, 62.15, -6.0, "mixed"),
    (98.15, 66.65, -8.0, "grain"),
    (148.15, 63.90, 5.0, "produce"),
)
CRATE_KINDS = ("produce", "grain", "mixed")


def layout(seed=0):
    """Deterministic placement of utility poles, junction boxes and crate clusters (pure Python)."""
    seed = int(seed)
    rng = random.Random(seed)
    poles = []
    for i, x in enumerate(POLE_XS):
        poles.append({
            "x": float(x),
            "y": POLE_Y,
            "yaw": 90.0,
            "height": POLE_H,
            "seed": seed * 131 + i * 17,
            "transformer": i in TRANSFORMER_POLES,
            "junction": i in JUNCTION_POLES,
        })
    junction_boxes = []
    for i in JUNCTION_POLES:
        # prefab junction box sits at local (0, -0.30, 1.55); yaw 90 maps -Y to +X
        junction_boxes.append((POLE_XS[i] + 0.30, POLE_Y, 1.55))
    crates = []
    for k, (cx, cy, cyaw, kind) in enumerate(CRATE_BASE):
        yaw = cyaw + rng.uniform(-3.5, 3.5)
        cseed = seed * 1000 + k * 37 + 11
        crates.append((cx, cy, round(yaw, 3), kind, cseed))
    return {
        "seed": seed,
        "poles": poles,
        "junction_boxes": junction_boxes,
        "crate_clusters": crates,
    }


# ------------------------------------------------------------------ geometry helpers

def _rot(lx, ly, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return lx * c - ly * s, lx * s + ly * c


def _lbox(B, x, y, z, yaw, lx, ly, lz, sx, sy, sz, mat, lyaw=0.0):
    dx, dy = _rot(lx, ly, yaw)
    B.box((x + dx, y + dy, z + lz), (sx, sy, sz), mat, yaw=yaw + lyaw)


def _rod(B, mat, p0, p1, w):
    """World-space rectangular rod between two points (same convention as pokhara_town._rod)."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    ln = math.sqrt(dx * dx + dy * dy + dz * dz)
    if ln < 1e-6:
        return
    dx, dy, dz = dx / ln, dy / ln, dz / ln
    pad = min(0.03, ln * 0.1)
    a0 = (p0[0] - dx * pad, p0[1] - dy * pad, p0[2] - dz * pad)
    a1 = (p1[0] + dx * pad, p1[1] + dy * pad, p1[2] + dz * pad)
    sl = math.hypot(dx, dy)
    if sl < 1e-5:
        sx, sy, sz = 1.0, 0.0, 0.0
    else:
        sx, sy, sz = dy / sl, -dx / sl, 0.0
    ux = dy * sz - dz * sy
    uy = dz * sx - dx * sz
    uz = dx * sy - dy * sx
    hw = w * 0.5
    vs, fs = B.parts.setdefault(mat, ([], []))
    o = len(vs)
    for (px, py, pz) in (a0, a1):
        for (a, c) in ((-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw)):
            vs.append((px + sx * a + ux * c, py + sy * a + uy * c, pz + sz * a + uz * c))
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        fs.append(tuple(o + i for i in f))


# ------------------------------------------------------------------ prefabs

def utility_pole(B, PM, x, y, z=0.0, yaw=90.0, seed=0, transformer=False, junction=False):
    """Timber utility pole with concrete foot, crossarm, braces, 3 insulators and optional gear.

    Local: crossarm along X (world Y at yaw=90), wires attach at (POLE_INS_X, 0, POLE_ATTACH_Z).
    Footprint 0.46 x 0.46 m, height 7.30 m; optional transformer drum (y +0.42, z 5.05..6.13) and
    junction box (y -0.30, z 1.26..1.84). Pivot: ground centre. Merges into B.
    """
    wood, dwood, stone = PM["wood"], PM["darkwood"], PM["moss_stone"]
    light, tin, metal = PM["lightstone"], PM["tin"], PM["metal_dark"]
    rot = (int(seed) % 3) * 0.4
    _lbox(B, x, y, z, yaw, 0.0, 0.0, 0.11, 0.46, 0.46, 0.22, stone)
    _lbox(B, x, y, z, yaw, 0.0, 0.0, 0.25, 0.34, 0.34, 0.08, light)
    dx, dy = _rot(0.0, 0.0, yaw)
    B.cone((x + dx, y + dy, z + 0.22), 0.14, 0.095, POLE_H - 0.22, dwood, sides=6, rot=rot)
    # crossarm + diagonal braces
    _lbox(B, x, y, z, yaw, 0.0, 0.0, 6.72, 1.48, 0.12, 0.12, dwood)
    for sgn in (-1.0, 1.0):
        p0 = _lpt(x, y, z, yaw, 0.0, 0.0, 6.32)
        p1 = _lpt(x, y, z, yaw, sgn * 0.48, 0.0, 6.69)
        _rod(B, dwood, p0, p1, 0.045)
    # ceramic insulators on the crossarm
    for ix in POLE_INS_X:
        dx, dy = _rot(ix, 0.0, yaw)
        B.cone((x + dx, y + dy, z + 6.78), 0.062, 0.035, 0.11, light, sides=6)
    if transformer:
        dx, dy = _rot(0.0, 0.42, yaw)
        B.cone((x + dx, y + dy, z + 5.05), 0.28, 0.28, 0.88, tin, sides=8)
        B.cone((x + dx, y + dy, z + 5.93), 0.30, 0.21, 0.10, metal, sides=8)
        for bz in (5.30, 5.72):
            _lbox(B, x, y, z, yaw, 0.0, 0.19, bz, 0.10, 0.34, 0.10, metal)
        for bx in (-0.10, 0.10):
            dx, dy = _rot(bx, 0.42, yaw)
            B.cone((x + dx, y + dy, z + 6.03), 0.04, 0.02, 0.10, light, sides=5)
    if junction:
        _lbox(B, x, y, z, yaw, 0.0, -0.30, 1.55, 0.42, 0.26, 0.58, tin)
        _lbox(B, x, y, z, yaw, 0.0, -0.44, 1.55, 0.32, 0.03, 0.44, metal)
        _lbox(B, x, y, z, yaw, 0.0, -0.15, 1.55, 0.10, 0.14, 0.34, metal)


def _lpt(x, y, z, yaw, lx, ly, lz):
    dx, dy = _rot(lx, ly, yaw)
    return (x + dx, y + dy, z + lz)


def _crate(B, PM, x, y, z, yaw, cx, cy, cz_bot, size, lyaw, top_mat=None):
    h = size * 0.62
    _lbox(B, x, y, z, yaw, cx, cy, cz_bot + h * 0.5, size, size, h, PM["wood"], lyaw)
    for bz in (cz_bot + 0.055, cz_bot + h - 0.055):
        _lbox(B, x, y, z, yaw, cx, cy, bz, size + 0.03, size + 0.03, 0.055,
              PM["darkwood"], lyaw)
    if top_mat is not None:
        _lbox(B, x, y, z, yaw, cx, cy, cz_bot + h + 0.035, size * 0.80, size * 0.80, 0.09,
              top_mat, lyaw)
    return h


def _sack(B, PM, x, y, z, yaw, cx, cy, cz_bot, s, lyaw, mat):
    dx, dy = _rot(cx, cy, yaw)
    B.cone((x + dx, y + dy, z + cz_bot), 0.21 * s, 0.115 * s, 0.46 * s, mat,
           sides=6, rot=math.radians(yaw + lyaw))
    _lbox(B, x, y, z, yaw, cx, cy, cz_bot + 0.46 * s + 0.035 * s, 0.13 * s, 0.13 * s,
          0.11 * s, PM["rope"], lyaw)


def crate_cluster(B, PM, x, y, z=0.0, yaw=0.0, kind="produce", seed=0):
    """Vendor supply cluster on a low timber pallet: crates, produce tops and burlap sacks.

    kind: "produce" (2 crates + 1 stacked + sack), "grain" (2 sacks + grain crate),
    "mixed" (2 crates + tarp-topped stacked crate + sack). Footprint 1.32 x 0.88 m, height <= 0.76 m.
    Pivot: ground centre. Merges into B.
    """
    rng = random.Random(int(seed))
    wood, dwood = PM["wood"], PM["darkwood"]
    burlap = PM["canvas_cream"]
    produce = (PM["marigold"], PM["leaf_mid"], PM["terracotta"])
    z0 = z + 0.0
    _lbox(B, x, y, z0, yaw, 0.0, 0.0, 0.035, 1.32, 0.88, 0.07, dwood)
    _lbox(B, x, y, z0, yaw, 0.0, 0.0, 0.095, 1.16, 0.78, 0.05, wood)
    base = 0.11
    if kind == "grain":
        _sack(B, PM, x, y, z0, yaw, -0.38 + rng.uniform(-0.02, 0.02), -0.06, base, 1.04,
              rng.uniform(-20.0, 20.0), burlap)
        _sack(B, PM, x, y, z0, yaw, 0.02, 0.13, base, 0.96,
              rng.uniform(-20.0, 20.0), burlap)
        _crate(B, PM, x, y, z0, yaw, 0.36, -0.10, base, 0.48, rng.uniform(-8.0, 8.0),
               PM["rope"])
        return
    ta = produce[rng.randrange(len(produce))]
    tb = produce[rng.randrange(len(produce))]
    _crate(B, PM, x, y, z0, yaw, -0.36, -0.05, base, 0.50, rng.uniform(-7.0, 7.0), ta)
    h2 = _crate(B, PM, x, y, z0, yaw, 0.20, 0.14, base, 0.46, rng.uniform(-10.0, 10.0))
    top = PM["canvas_teal"] if kind == "mixed" else tb
    _crate(B, PM, x, y, z0, yaw, 0.20, 0.14, base + h2, 0.40, rng.uniform(-20.0, 20.0), top)
    _sack(B, PM, x, y, z0, yaw, 0.42, -0.25, base, 0.88, 0.0, burlap)


# ------------------------------------------------------------------ assembly + Blender build

def _assemble(Bu, Bc, M, lay, wr):
    """Fill the utility and crate batches from ``lay`` (pure geometry; returns wire strand count)."""
    for p in lay["poles"]:
        utility_pole(Bu, M, p["x"], p["y"], GROUND_Z, p["yaw"], p["seed"],
                     transformer=p.get("transformer", False),
                     junction=p.get("junction", False))
    attach = []
    for p in lay["poles"]:
        attach.append([_lpt(p["x"], p["y"], GROUND_Z, p["yaw"], ix, 0.0, POLE_ATTACH_Z)
                       for ix in POLE_INS_X])
    wires = 0
    for a, b in zip(attach, attach[1:]):
        for k in range(len(POLE_INS_X)):
            p0, p1 = a[k], b[k]
            sag = wr.uniform(*WIRE_SAG)
            prev = p0
            for s in range(1, WIRE_SEGS + 1):
                t = s / float(WIRE_SEGS)
                cur = (p0[0] + (p1[0] - p0[0]) * t,
                       p0[1] + (p1[1] - p0[1]) * t,
                       p0[2] + (p1[2] - p0[2]) * t - sag * math.sin(math.pi * t))
                _rod(Bu, M["rubber_dark"], prev, cur, WIRE_W)
                prev = cur
            wires += 1
    for cx, cy, cyaw, kind, cseed in lay["crate_clusters"]:
        crate_cluster(Bc, M, cx, cy, GROUND_Z, cyaw, kind, cseed)
    return wires


def _cleanup():
    import bpy
    for ob in list(bpy.data.objects):
        if ob.name.startswith(PREFIX):
            bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0 and me.name.startswith(PREFIX):
            bpy.data.meshes.remove(me)


def build(rng=None, lk=None, PM=None, seed=0):
    """Create the street utility line + bazaar crate clusters (idempotent; returns stats dict)."""
    from sets import Batch
    if PM is None:
        import pokhara_props
        PM = pokhara_props.props_materials("town_pkp")
    _cleanup()
    lay = layout(seed)
    Bu = Batch(PREFIX + "utility")
    Bc = Batch(PREFIX + "crates")
    wires = _assemble(Bu, Bc, PM, lay, random.Random(9001 + int(seed)))
    obs = Bu.build() + Bc.build()
    for ob in obs:
        ob["craft_props"] = True
    return {
        "poles": len(lay["poles"]),
        "wires": wires,
        "crate_clusters": len(lay["crate_clusters"]),
        "objects": len(obs),
    }

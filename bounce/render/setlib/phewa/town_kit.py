"""town_kit: modular prefab kit for the pokhara_town set (planters, dhunge-dharas, benches).

Pure layout() is stdlib-only and importable without bpy. build() and the prefab
writers use Blender's sets.Batch + pokhara_props materials (props_materials("town_pkp")).

    layout(seed=0) -> {"planters": [...], "dharas": [...], "benches": [...]}
        Each placement: {x, y, yaw, w, d, zone, style, seed} (yaw degrees; w/d footprint metres).
    build(rng=None, lk=None, PM=None) -> {"planters": n, "dharas": n, "benches": n, "objects": n}
        Idempotent: removes existing town_mod_* objects (and orphan meshes) before rebuilding.
"""
import math
import random

try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

try:
    from sets import Batch
except ImportError:  # sets needs bpy; build() retries after Blender paths exist
    Batch = None

GROUND_Z = 0.045
PREFIX = "town_mod_"

X_MIN, X_MAX = -176.0, 176.0

PROMENADE_BENCH_XS = (-125.0, -90.0, -60.0, -34.0, 34.0, 60.0, 90.0, 125.0)
PROMENADE_BOLLARD_XS = (-146.0, -115.0, -84.0, -52.0, -26.0, 25.0, 48.0, 72.0, 108.0, 145.0)
TRASH_BINS = (
    (-123.0, -6.35), (-62.2, -6.35), (86.0, -6.35), (122.0, -6.35),
    (-98.4, 60.15), (-34.0, 60.15), (18.0, 60.15), (62.0, 60.15),
)
LANE_BOLLARDS = tuple((lx + dx, dy) for lx in (-110.0, -55.0, 0.0, 55.0, 110.0)
                      for dx in (-3.4, 3.4) for dy in (61.2, 68.8))
# fixed, pre-verified against the town's promenade props, willows, stalls and house rows
_PLANTER_SPECS = (
    # (x, y, yaw, zone, style)
    (-136.0, -10.95, 0.0, "promenade", "stone"),
    (-92.0, -10.95, 0.0, "promenade", "terracotta"),
    (-71.5, -10.95, 0.0, "promenade", "stone"),
    (-40.0, -10.95, 0.0, "promenade", "terracotta"),
    (41.0, -10.95, 0.0, "promenade", "stone"),
    (71.0, -10.95, 0.0, "promenade", "terracotta"),
    (105.0, -10.95, 0.0, "promenade", "stone"),
    (-78.0, 61.75, 180.0, "bazaar", "terracotta"),
    (124.0, 68.25, 0.0, "bazaar", "stone"),
    (-19.5, 5.3, 180.0, "verge", "stone"),
    (73.0, 5.3, 180.0, "verge", "terracotta"),
)

_DHARA_SPECS = (
    # (x, y, yaw, zone): yaw 0 fronts the spout to -Y
    (-160.0, 61.95, 180.0, "bazaar"),
    (160.0, 68.05, 0.0, "bazaar"),
    (15.0, 5.3, 0.0, "verge"),
)

_BENCH_SPECS = (
    # (x, y, yaw, zone): yaw 0 faces the seat to -Y
    (-72.0, 61.85, 180.0, "bazaar"),
    (130.0, 68.15, 0.0, "bazaar"),
    (-49.8, 24.0, -90.0, "lane"),
    (49.8, 104.0, 90.0, "lane"),
)

PLANTER_W, PLANTER_D = 1.16, 0.56
DHARA_W, DHARA_D = 1.60, 0.94
BENCH_W, BENCH_D = 1.72, 0.64


def layout(seed=0):
    """Deterministic placement lists for planters, dharas and benches (no bpy)."""
    rng = random.Random(20261231 + int(seed) * 7919)
    planters = []
    for x, y, yaw, zone, style in _PLANTER_SPECS:
        # parity drives builder style; rng only varies foliage/flower seeds
        s = rng.randrange(50000) * 2 + (0 if style == "stone" else 1)
        planters.append({"x": float(x), "y": float(y), "yaw": float(yaw),
                         "w": PLANTER_W, "d": PLANTER_D, "zone": zone, "style": style, "seed": s})
    dharas = []
    for x, y, yaw, zone in _DHARA_SPECS:
        dharas.append({"x": float(x), "y": float(y), "yaw": float(yaw),
                       "w": DHARA_W, "d": DHARA_D, "zone": zone, "style": "dhara",
                       "seed": rng.randrange(100000)})
    benches = []
    for x, y, yaw, zone in _BENCH_SPECS:
        benches.append({"x": float(x), "y": float(y), "yaw": float(yaw),
                        "w": BENCH_W, "d": BENCH_D, "zone": zone, "style": "timber",
                        "seed": rng.randrange(100000)})
    return {"planters": planters, "dharas": dharas, "benches": benches}


# ------------------------------------------------------------------ Blender builders
def _xf(x, y, yaw, lx, ly):
    a = math.radians(yaw)
    c, s = math.cos(a), math.sin(a)
    return x + lx * c - ly * s, y + lx * s + ly * c


def _box(B, PM, x, y, z, yaw, lx, ly, lz, sx, sy, sz, key, lyaw=0.0):
    wx, wy = _xf(x, y, yaw, lx, ly)
    B.box((wx, wy, z + lz), (sx, sy, sz), PM[key], yaw=yaw + lyaw)


def _cone(B, PM, x, y, z, yaw, lx, ly, lz, r0, r1, h, key, sides=7, lrot=0.0):
    wx, wy = _xf(x, y, yaw, lx, ly)
    B.cone((wx, wy, z + lz), r0, r1, h, PM[key], sides=sides, rot=math.radians(yaw) + lrot)


def planter(B, PM, x, y, z=0.0, yaw=0.0, seed=0):
    """Stone or terracotta flower planter box. Local footprint 1.16 x 0.56 m, height ~0.9 m."""
    seed = int(seed)
    rng = random.Random((seed // 2) * 37 + 3)
    stone = (seed % 2) == 0
    if stone:
        _b = lambda lx, ly, lz, sx, sy, sz, key: _box(B, PM, x, y, z, yaw, lx, ly, lz, sx, sy, sz, key)
        _b(0.0, 0.00, 0.07, 1.14, 0.52, 0.14, "moss_stone")
        _b(0.0, -0.20, 0.27, 1.04, 0.09, 0.32, "lightstone")
        _b(0.0, 0.20, 0.27, 1.04, 0.09, 0.32, "lightstone")
        _b(-0.475, 0.0, 0.27, 0.10, 0.40, 0.30, "lightstone")
        _b(0.475, 0.0, 0.27, 0.10, 0.40, 0.30, "lightstone")
        _b(0.0, -0.225, 0.45, 1.12, 0.09, 0.07, "lightstone")
        _b(0.0, 0.225, 0.45, 1.12, 0.09, 0.07, "lightstone")
        _b(-0.515, 0.0, 0.45, 0.09, 0.36, 0.07, "lightstone")
        _b(0.515, 0.0, 0.45, 0.09, 0.36, 0.07, "lightstone")
        _b(0.0, 0.0, 0.375, 0.94, 0.34, 0.08, "bark")
        base_top = 0.43
    else:
        _b = lambda lx, ly, lz, sx, sy, sz, key: _box(B, PM, x, y, z, yaw, lx, ly, lz, sx, sy, sz, key)
        for sx in (-0.40, 0.40):
            _b(sx, 0.0, 0.04, 0.22, 0.44, 0.08, "moss_stone")
        _b(0.0, 0.0, 0.26, 1.08, 0.50, 0.36, "terracotta")
        _b(0.0, 0.0, 0.44, 1.14, 0.56, 0.08, "terracotta")
        _b(0.0, 0.0, 0.49, 0.98, 0.40, 0.05, "bark")
        _b(0.0, 0.0, 0.455, 1.14, 0.56, 0.025, "lightstone")
        base_top = 0.50
    # foliage clumps + flower heads (seeded jitter, marigolds dominant)
    heights = []
    for i, lx in enumerate((-0.38, -0.13, 0.14, 0.37)):
        lh = rng.uniform(0.18, 0.25)
        heights.append(lh)
        ly = rng.uniform(-0.05, 0.05)
        _box(B, PM, x, y, z, yaw, lx, ly, base_top + lh * 0.5,
             0.30 + rng.uniform(-0.02, 0.04), 0.30, lh, "leaf_mid" if (i + seed) % 2 else "leaf_sun")
    colors = ("marigold", "flower_y", "flower_p", "flower_w")
    for i in range(8):
        lx = -0.42 + i * 0.12 + rng.uniform(-0.025, 0.025)
        ly = rng.uniform(-0.11, 0.11)
        lz = base_top + 0.25 + rng.uniform(-0.02, 0.04)
        key = "marigold" if i % 2 == 0 else colors[1 + (i // 2 + seed) % 3]
        _box(B, PM, x, y, z, yaw, lx, ly, lz, 0.14, 0.14, 0.14, key)
    for lx in (-0.29, 0.31):
        _box(B, PM, x, y, z, yaw, lx, rng.uniform(-0.06, 0.06), base_top + 0.34,
             0.12, 0.12, 0.20, "marigold")


def dhara(B, PM, x, y, z=0.0, yaw=0.0, seed=0):
    """Stone dhunge-dhara water spout with brass spout, basin, lota and marigold garland.

    Local footprint ~1.60 x 0.90 m, height ~1.94 m. Spout front = -Y at yaw 0.
    """
    rng = random.Random(int(seed) * 53 + 11)
    _box(B, PM, x, y, z, yaw, 0.0, 0.02, 0.08, 1.56, 0.90, 0.16, "moss_stone")
    _box(B, PM, x, y, z, yaw, 0.0, 0.04, 0.20, 1.36, 0.72, 0.10, "lightstone")
    # carved back wall + recessed niche + brass ornament
    _box(B, PM, x, y, z, yaw, 0.0, 0.36, 0.95, 1.30, 0.16, 1.44, "lightstone")
    _box(B, PM, x, y, z, yaw, 0.0, 0.275, 1.10, 0.78, 0.03, 0.80, "slate")
    _box(B, PM, x, y, z, yaw, 0.0, 0.255, 1.10, 0.22, 0.04, 0.30, "brass")
    _box(B, PM, x, y, z, yaw, 0.0, 0.255, 1.36, 0.30, 0.04, 0.06, "gold")
    # wall cap + finial
    _box(B, PM, x, y, z, yaw, 0.0, 0.36, 1.71, 1.42, 0.22, 0.10, "moss_stone")
    _box(B, PM, x, y, z, yaw, 0.0, 0.36, 1.79, 1.16, 0.16, 0.06, "lightstone")
    _cone(B, PM, x, y, z, yaw, 0.0, 0.36, 1.82, 0.11, 0.02, 0.12, "slate", sides=6)
    # flanking stone cheeks
    for sx in (-0.58, 0.58):
        _box(B, PM, x, y, z, yaw, sx, 0.12, 0.66, 0.22, 0.42, 0.92, "moss_stone")
        _box(B, PM, x, y, z, yaw, sx, 0.12, 1.16, 0.28, 0.48, 0.09, "lightstone")
    # brass spout, falling water, basin trough
    _box(B, PM, x, y, z, yaw, 0.0, 0.03, 1.06, 0.13, 0.48, 0.11, "brass")
    _box(B, PM, x, y, z, yaw, 0.0, -0.235, 1.01, 0.10, 0.10, 0.10, "brass")
    _box(B, PM, x, y, z, yaw, 0.0, -0.25, 0.69, 0.03, 0.03, 0.62, "canvas_teal")
    _box(B, PM, x, y, z, yaw, 0.0, -0.05, 0.33, 1.04, 0.52, 0.22, "moss_stone")
    _box(B, PM, x, y, z, yaw, 0.0, -0.05, 0.435, 0.90, 0.36, 0.03, "canvas_teal")
    _box(B, PM, x, y, z, yaw, 0.0, -0.325, 0.47, 1.08, 0.07, 0.10, "lightstone")
    _box(B, PM, x, y, z, yaw, 0.0, 0.215, 0.47, 1.08, 0.07, 0.10, "lightstone")
    for sx in (-0.52, 0.52):
        _box(B, PM, x, y, z, yaw, sx, -0.05, 0.47, 0.07, 0.46, 0.10, "lightstone")
    # brass lota resting on the basin rim
    lx, ly = -0.38 + rng.uniform(-0.015, 0.015), -0.28 + rng.uniform(-0.015, 0.015)
    _cone(B, PM, x, y, z, yaw, lx, ly, 0.52, 0.10, 0.12, 0.18, "brass", sides=8)
    _cone(B, PM, x, y, z, yaw, lx, ly, 0.70, 0.06, 0.085, 0.06, "brass", sides=8)
    # marigold garland swag on rope along the wall top
    _box(B, PM, x, y, z, yaw, 0.0, 0.265, 1.53, 1.0, 0.03, 0.03, "rope")
    for i in range(7):
        gx = -0.42 + i * 0.14
        gz = 1.50 - 0.06 * math.sin(math.pi * i / 6.0)
        _box(B, PM, x, y, z, yaw, gx, 0.25, gz, 0.11, 0.07, 0.11,
             "marigold" if i % 2 == 0 else "flower_y")


def bench(B, PM, x, y, z=0.0, yaw=0.0, seed=0):
    """Simple stone-and-timber bench. Local footprint 1.72 x 0.64 m, height ~1.05 m. Seat faces -Y at yaw 0."""
    stone_feet = "moss_stone" if int(seed) % 2 == 0 else "lightstone"
    for sx in (-0.62, 0.62):
        _box(B, PM, x, y, z, yaw, sx, 0.0, 0.22, 0.24, 0.46, 0.44, stone_feet)
        _box(B, PM, x, y, z, yaw, sx, 0.0, 0.48, 0.30, 0.54, 0.08, "lightstone")
    for sy in (-0.17, 0.0, 0.17):
        _box(B, PM, x, y, z, yaw, 0.0, sy, 0.57, 1.68, 0.14, 0.07,
             "wood" if abs(sy) > 0.01 else "darkwood")
    for sx in (-0.60, 0.60):
        _box(B, PM, x, y, z, yaw, sx, 0.25, 0.76, 0.10, 0.10, 0.52, "darkwood")
    _box(B, PM, x, y, z, yaw, 0.0, 0.285, 0.80, 1.68, 0.06, 0.16, "wood")
    _box(B, PM, x, y, z, yaw, 0.0, 0.285, 0.98, 1.68, 0.06, 0.14, "wood")


def _clear_previous():
    """Remove prior town_mod_* objects and their now-orphan meshes (idempotent rebuild)."""
    if bpy is None:
        return 0
    removed = 0
    for ob in list(bpy.data.objects):
        if ob.name.startswith(PREFIX):
            me = ob.data if ob.type == "MESH" else None
            bpy.data.objects.remove(ob, do_unlink=True)
            removed += 1
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
    for me in list(bpy.data.meshes):
        if me.name.startswith(PREFIX) and me.users == 0:
            bpy.data.meshes.remove(me)
    return removed


def build(rng=None, lk=None, PM=None, seed=None):
    """Build planters, dharas and benches into the current scene and return stats.

    rng/lk follow setlib convention (lk unused). PM defaults to
    pokhara_props.props_materials("town_pkp"). seed (optional) overrides rng for layout.
    """
    if bpy is None:
        raise RuntimeError("town_kit.build requires Blender (bpy not available)")
    Bcls = Batch
    if Bcls is None:
        from sets import Batch as Bcls
    if PM is None:
        try:
            from . import pokhara_props
        except ImportError:
            import pokhara_props
        PM = pokhara_props.props_materials("town_pkp")
    _clear_previous()
    if seed is None:
        seed = 0 if rng is None else int(rng.randrange(1 << 16))
    data = layout(seed)
    Bp = Bcls(PREFIX + "planters")
    Bd = Bcls(PREFIX + "dharas")
    Bb = Bcls(PREFIX + "benches")
    for p in data["planters"]:
        planter(Bp, PM, p["x"], p["y"], GROUND_Z, p["yaw"], p["seed"])
    for p in data["dharas"]:
        dhara(Bd, PM, p["x"], p["y"], GROUND_Z, p["yaw"], p["seed"])
    for p in data["benches"]:
        bench(Bb, PM, p["x"], p["y"], GROUND_Z, p["yaw"], p["seed"])
    obs = []
    for B in (Bp, Bd, Bb):
        obs.extend(B.build())
    for ob in obs:
        ob["craft_kit"] = True
    return {"planters": len(data["planters"]), "dharas": len(data["dharas"]),
            "benches": len(data["benches"]), "objects": len(obs)}

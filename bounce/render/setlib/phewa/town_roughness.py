"""phewa.town_roughness: procedural roughness breakup for town surface materials (ITEM 4).

Pure helpers (importable without bpy):
    roughness_material_class(name) -> str | None
        class in {"stone", "masonry", "wood", "metal", "ground", "roof"} or None.
        Skips None/empty, pbr.SKIP_NAMES (town_lake, town_shore_foam), phewa_*, town_glint*,
        emissive/card/glass (window/win/nwin/winlit/winnight, lamp, glow, bulb, steam, sign,
        poster/post, population, flame, diya, glass, moon, far_lights, junkiri, puddle,
        marigold), foliage (leaf, pine, grass, moss, reed, lotus, willow, shrub, flower,
        canopy, hedge, ivy) and accents (shut, tactile, paintline, damp).
    roughness_factor(noise_val, amp=0.16) -> float
        Monotonic map of noise 0..1 to [1-amp/2, 1+amp] (amp clamped 0..0.8, factor >= 0.6).

Blender:
    apply(lk=None) -> {"materials": n, "classes": {class: n}, "nodes": n}
        For every used material (users > 0) with a Principled BSDF, not skipped and not already
        marked craft_roughness: Texture Coordinate (Object) -> Noise -> MapRange (factor around 1)
        -> Math MULTIPLY (clamped 0..1) -> Math MAXIMUM (0.02) -> Principled Roughness.
        Wraps any existing linked/default Roughness (chains after existing texture maps) and sets
        m["craft_roughness"] = True. 5 nodes per material; idempotent.
"""
try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

try:
    from . import pbr
except ImportError:
    import pbr

CLASSES = ("stone", "masonry", "wood", "metal", "ground", "roof")

# Per class: (object-space noise scale, roughness multiplier amplitude).
ROUGH_PARAMS = {
    "stone": (1.7, 0.16),
    "masonry": (1.5, 0.12),
    "wood": (2.6, 0.14),
    "metal": (0.9, 0.12),
    "ground": (0.8, 0.16),
    "roof": (1.8, 0.16),
}

ROUGH_NOISE_RANGE = (0.30, 0.70)   # noise < 0.30 = damp/glossy patch, > 0.70 = dry/matte patch
ROUGH_MIN = 0.02
ROUGH_MAX = 1.0
ROUGH_NODES_PER_MATERIAL = 5

_SKIP_TOKENS = (
    "win", "window", "winlit", "winnight", "lamp", "glow", "bulb", "steam", "population",
    "sign", "poster", "post", "glass", "flame", "diya", "moon", "far_lights", "junkiri",
    "puddle", "mari", "marigold", "tactile", "paintline", "damp", "shut",
    "leaf", "pine", "grass", "moss", "reed", "lotus", "willow", "shrub", "flower",
    "canopy", "hedge", "ivy",
)

# Checked in order; first matching class wins. Tokens are matched as substrings of underscore tokens.
_CLASS_TOKENS = (
    ("roof", ("roof", "slate", "tile", "terracotta", "shingle", "thatch")),
    ("wood", ("wood", "timber", "darkwood", "trunk", "plank", "ntimber", "nwood", "ndark",
              "bark", "oak", "teak")),
    ("metal", ("metal", "tin", "iron", "gold", "brass", "steel", "copper", "kettle", "wire")),
    ("masonry", ("brick", "plaster", "nwhite", "nochre", "nteal", "nrose", "nsand", "stucco",
                 "masonry", "white", "ochre", "teal", "rose")),
    ("stone", ("stone", "pave", "kerb", "concrete", "cobble", "marble", "granite")),
    ("ground", ("road", "asphalt", "gravel", "sand", "soil", "ground", "dirt", "track")),
)


def _tokens(name):
    return [t for t in str(name).lower().replace("-", "_").replace(" ", "_").split("_") if t]


def roughness_material_class(name):
    """Town roughness class for a material name, or None when it must be left alone."""
    if not name:
        return None
    ln = str(name).strip().lower()
    if not ln:
        return None
    if pbr.is_skipped(ln) or ln.startswith("town_glint"):
        return None
    toks = _tokens(ln)
    for tok in toks:
        for bad in _SKIP_TOKENS:
            if bad in tok:
                return None
    for cls, words in _CLASS_TOKENS:
        for tok in toks:
            for w in words:
                if w in tok:
                    return cls
    return None


def roughness_factor(noise_val, amp=0.16):
    """Monotonic roughness multiplier for noise 0..1: 1-amp/2 at 0, 1+amp at 1 (clamped safe)."""
    n = pbr.clamp(float(noise_val))
    a = pbr.clamp(float(amp), 0.0, 0.8)
    return 1.0 + a * (1.5 * n - 0.5)


def apply(lk=None):
    """Add procedural roughness breakup to used town materials (idempotent)."""
    if bpy is None:
        raise RuntimeError("phewa.town_roughness.apply needs Blender's bpy")
    stats = {"materials": 0, "classes": {}, "nodes": 0}
    fmin_lo, fmax_hi = ROUGH_NOISE_RANGE
    for m in list(bpy.data.materials):
        if m.users <= 0 or not m.use_nodes or m.node_tree is None:
            continue
        if m.get("craft_roughness"):
            continue
        cls = roughness_material_class(m.name)
        if cls is None:
            continue
        nt = m.node_tree
        bsdf = pbr._bsdf(nt)
        if bsdf is None:
            continue
        rs = pbr._sock(bsdf, "Roughness")
        if rs is None:
            continue
        scale, amp = ROUGH_PARAMS[cls]
        before = len(nt.nodes)
        noise_fac = pbr._noise(nt, scale, detail=3.0, rough=0.55)
        factor = pbr._mrange(nt, noise_fac, fmin_lo, fmax_hi,
                             roughness_factor(0.0, amp), roughness_factor(1.0, amp))
        old = pbr._in_link(nt, rs)
        mul = pbr._math(nt, "MULTIPLY", old if old is not None else float(rs.default_value),
                        factor, clamp_=True)
        out = pbr._math(nt, "MAXIMUM", mul, ROUGH_MIN, clamp_=True)
        pbr._feed(nt, rs, out)
        m["craft_roughness"] = True
        stats["materials"] += 1
        stats["classes"][cls] = stats["classes"].get(cls, 0) + 1
        stats["nodes"] += len(nt.nodes) - before
    return stats

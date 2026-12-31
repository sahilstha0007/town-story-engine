"""phewa.town_variation: per-object procedural colour variation for the Pokhara town set.

Shared house/prop meshes reuse one material across hundreds of instances, so every copy reads
identical. `apply()` inserts a tiny per-object variation chain into each used building/prop
material Base Color, driven by ShaderNodeObjectInfo.Random (one value per object in Blender),
so all shared instances get distinct subtle brightness + warm/cool tint without new materials,
meshes, or layout changes.

Public API:
    hash01(i, salt=0) -> float in [0, 1)
    pick(seed, options) -> one option, deterministic
    tint_rgb(seed, warm=0.04, bright=0.08) -> (r, g, b) multipliers around 1.0
    is_variation_material(name) -> bool
    variation_role(name) -> role string or None
    apply(lk=None, rng=None) -> {"materials": n, "nodes": n, "roles": {...}}

Idempotent: material["craft_variation"] is set once and subsequent apply() calls skip it.
Pure helpers need no bpy; tests run outside Blender.
"""
try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

try:
    from . import pbr
except ImportError:
    import pbr

# Material name substrings -> role. Order matters only for first match.
VARIATION_ROLES = (
    ("masonry", ("nbrick", "nstone", "town_stone", "town_lightstone", "town_darkstone",
                 "town_pave", "town_kerb", "pkp_brick", "pkp_moss_stone", "pkp_lightstone")),
    ("plaster", ("nwhite", "nochre", "nteal", "nrose", "nsand")),
    ("roof", ("nslate", "ntile", "town_tin", "pkp_slate", "pkp_tin")),
    ("timber", ("ntimber", "ndark", "nwood", "town_wood", "town_darkwood", "town_trunk",
                "pkp_wood", "pkp_darkwood")),
    ("prop", ("town_pot", "town_ghat_pot", "pkp_terracotta", "pkp_metal_dark")),
)

# Never vary these (loaded effects, glints, emissive cards, text/signage, population proxies).
SKIP_SUBSTR = ("phewa_", "town_glint", "glint", "sign", "post", "poster", "window",
               "winlit", "lamp", "steam", "population")
SKIP_EXACT = ("town_lake", "town_shore_foam", "town_waterfront")

BRIGHT_MIN, BRIGHT_MAX = 0.92, 1.08
WARM_TINT = 0.04            # default channel skew for tint_rgb


# ------------------------------------------------------------------ pure helpers
def hash01(i, salt=0):
    """Deterministic 32-bit integer hash mapped to [0, 1); stable across runs/platforms."""
    x = (int(i) * 0x9E3779B1 + int(salt) * 0x85EBCA77 + 0x165667B1) & 0xFFFFFFFF
    x ^= x >> 15
    x = (x * 0x2C1B3C6D) & 0xFFFFFFFF
    x ^= x >> 12
    x = (x * 0x297A2D39) & 0xFFFFFFFF
    x ^= x >> 15
    return x / 4294967296.0


def pick(seed, options):
    """Deterministically pick one item from options for seed (None if options is empty)."""
    opts = tuple(options)
    if not opts:
        return None
    return opts[int(hash01(seed, 17) * len(opts)) % len(opts)]


def tint_rgb(seed, warm=0.04, bright=0.08):
    """Subtle deterministic RGB multipliers around 1.0: brightness + warm/cool channel skew."""
    t = 2.0 * hash01(seed, 23) - 1.0          # -1 cool .. +1 warm
    b = 1.0 + (2.0 * hash01(seed, 37) - 1.0) * float(bright)
    w = float(warm) * t
    return (b * (1.0 + w), b, b * (1.0 - w))


def is_variation_material(name):
    """True when a material name is a house/building/prop surface eligible for variation."""
    if not name:
        return False
    ln = str(name).lower()
    if ln in SKIP_EXACT or ln in pbr.SKIP_NAMES:
        return False
    if any(tok in ln for tok in SKIP_SUBSTR):
        return False
    return variation_role(ln) is not None


def variation_role(name):
    """Role bucket for a variated material (masonry/plaster/roof/timber/prop) or None."""
    if not name:
        return None
    ln = str(name).lower()
    for role, toks in VARIATION_ROLES:
        if any(t in ln for t in toks):
            return role
    return None


# ------------------------------------------------------------------ blender chain
def _bsdf(nt):
    return next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _base_socket(bsdf):
    try:
        return bsdf.inputs["Base Color"]
    except (KeyError, TypeError):
        return None


def _add_variation(m, bsdf, base):
    """Wrap Base Color with 5 nodes: ObjectInfo -> MapRange/Mix tint/Multiply -> HueSat Value."""
    nt = m.node_tree
    old = base.links[0].from_socket if base.is_linked else None
    old_col = tuple(base.default_value) if old is None else None

    info = nt.nodes.new("ShaderNodeObjectInfo")
    try:
        rand = info.outputs["Random"]
    except (KeyError, TypeError):
        rand = info.outputs[-1]

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    nt.links.new(rand, mr.inputs["Value"])
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = BRIGHT_MIN
    mr.inputs["To Max"].default_value = BRIGHT_MAX

    tint = nt.nodes.new("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.blend_type = "MIX"
    nt.links.new(rand, tint.inputs[0])
    tint.inputs[6].default_value = (1.0 - WARM_TINT, 1.0, 1.0 + WARM_TINT, 1.0)
    tint.inputs[7].default_value = (1.0 + WARM_TINT, 1.0, 1.0 - WARM_TINT, 1.0)

    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    if old is not None:
        nt.links.new(old, mul.inputs[6])
    else:
        mul.inputs[6].default_value = old_col if len(old_col) == 4 else (*old_col[:3], 1.0)
    nt.links.new(tint.outputs[2], mul.inputs[7])

    hs = nt.nodes.new("ShaderNodeHueSaturation")
    hs.inputs["Fac"].default_value = 1.0
    nt.links.new(mul.outputs[2], hs.inputs["Color"])
    nt.links.new(mr.outputs["Result"], hs.inputs["Value"])
    for lk in list(base.links):
        nt.links.remove(lk)
    nt.links.new(hs.outputs["Color"], base)
    return 5


def apply(lk=None, rng=None):
    """Insert per-object colour variation into eligible used materials. Idempotent."""
    if bpy is None:
        raise RuntimeError("phewa.town_variation.apply needs Blender's bpy")
    stats = {"materials": 0, "nodes": 0, "roles": {}}
    for m in list(bpy.data.materials):
        try:
            if m.get("craft_variation"):
                continue
            if m.users <= 0:
                continue
            if not m.use_nodes or m.node_tree is None:
                continue
            if not is_variation_material(m.name):
                continue
            bsdf = _bsdf(m.node_tree)
            if bsdf is None:
                continue
            base = _base_socket(bsdf)
            if base is None:
                continue
            added = _add_variation(m, bsdf, base)
            m["craft_variation"] = True
            role = variation_role(m.name) or "other"
            stats["materials"] += 1
            stats["nodes"] += added
            stats["roles"][role] = stats["roles"].get(role, 0) + 1
        except Exception:       # keep the town build alive if one odd material fails
            pass
    return stats

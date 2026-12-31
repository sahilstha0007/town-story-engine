"""town_ao: cheap contact ambient occlusion for the pokhara_town Blender set.

Two independent layers, both deterministic and idempotent:
    apply(lk=None) -> {"materials": n, "nodes": n}
        Material-level base AO for used Principled materials: Object coordinate Z -> clamped
        smoothstep MapRange(0..height -> 1-strength..1) -> Hue/Saturation/Value multiply on
        Base Color (wraps the existing chain, never discards it). Marks m["craft_ao"] = True.
    apply_eevee(scene) -> dict of applied settings
        Version-safe EEVEE Next raytracing / fast GI / shadow settings; silently skips
        attributes or enum values this Blender build does not accept.

Pure helpers (no bpy needed): ao_factor, is_ao_material.
"""
try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

try:
    from . import pbr
except ImportError:
    import pbr

AO_HEIGHT_WALL = 0.55
AO_HEIGHT_PROP = 0.45
AO_STRENGTH = 0.32

# Materials that are ground planes / decals, not upright surfaces with a base crease.
GROUND_NAMES = frozenset((
    "town_ground", "town_prom", "town_road", "town_foot", "town_bazaar", "town_lane",
    "town_kerb", "town_pave", "town_grass", "town_sand", "town_wetsand", "town_tactile",
    "town_paintline", "town_drain", "town_puddle", "town_soil", "baseplate",
))
TERRAIN_PREFIXES = ("him_", "town_hill", "town_valley", "town_bank", "town_ridge",
                    "town_slope", "town_meadow")

EXCLUDE_TOKENS = (
    "leaf", "grass", "pine", "reed", "lotus", "willow", "water", "foam", "lake",
    "win", "lamp", "glow", "glint", "steam", "population", "pop", "sign", "poster",
    "post", "glass", "flower", "marigold", "mari", "moss", "bark", "canopy", "bush",
    "shrub", "cow", "dog", "bird", "rubber", "bulb",
)

# Building/prop surface tokens (whitelist for non-pkp_* materials).
SURFACE_TOKENS = (
    "nbrick", "nstone", "nslate", "ntile", "nwhite", "nochre", "nteal", "nrose", "nsand",
    "ntimber", "ndark", "nwood", "nmetal", "nshut_", "ndamp", "nrust",
    "town_wood", "town_darkwood", "town_stone", "town_lightstone", "town_tin", "town_pot",
    "_pot", "terracotta", "town_trunk", "town_darkstone", "town_kettle",
)


# ------------------------------------------------------------------ pure helpers
def ao_factor(z, height=AO_HEIGHT_WALL, strength=AO_STRENGTH):
    """Contact darkening multiplier: 1 at z >= height, 1-strength at z <= 0, smoothstep between."""
    s = min(1.0, max(0.0, float(strength)))
    h = float(height)
    if s <= 0.0 or h <= 0.0:
        return 1.0
    t = float(z) / h
    if t <= 0.0:
        return 1.0 - s
    if t >= 1.0:
        return 1.0
    return 1.0 - s * (1.0 - t * t * (3.0 - 2.0 * t))


def is_ao_material(name):
    """True for building/prop surface materials that should get base contact AO."""
    if not name:
        return False
    ln = str(name).strip().lower()
    if not ln or pbr.is_skipped(ln):
        return False
    if ln in GROUND_NAMES or ln.startswith(TERRAIN_PREFIXES):
        return False
    # Painted cream boards and mossy boulders are solid surfaces despite the tokens below.
    if "sign_cream" in ln or ln.endswith("moss_stone"):
        return True
    if any(tok in ln for tok in EXCLUDE_TOKENS):
        return False
    if "_pkp_" in ln or ln.startswith("pkp_"):
        return True
    return any(tok in ln for tok in SURFACE_TOKENS)


def _ao_height(name):
    ln = str(name).lower()
    if "_pkp_" in ln or ln.startswith("pkp_"):
        return AO_HEIGHT_PROP
    return AO_HEIGHT_WALL


# ------------------------------------------------------------------ material AO
def apply(lk=None):
    """Insert base contact AO into used Principled materials; idempotent via m['craft_ao']."""
    if bpy is None:
        raise RuntimeError("phewa.town_ao.apply needs Blender's bpy")
    stats = {"materials": 0, "nodes": 0}
    for m in list(bpy.data.materials):
        if not getattr(m, "use_nodes", False) or m.node_tree is None:
            continue
        if getattr(m, "users", 0) <= 0:
            continue
        if m.get("craft_ao") or not is_ao_material(m.name):
            continue
        nt = m.node_tree
        bsdf = pbr._bsdf(nt)
        base = pbr._sock(bsdf, "Base Color") if bsdf is not None else None
        if base is None:
            continue

        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.name = "CraftAO_Coord"
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        sep.name = "CraftAO_Sep"
        nt.links.new(tc.outputs["Object"], sep.inputs[0])

        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.name = "CraftAO_Range"
        mr.clamp = True
        try:
            mr.interpolation_type = "SMOOTHSTEP"
        except Exception:
            pass
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = _ao_height(m.name)
        mr.inputs["To Min"].default_value = 1.0 - AO_STRENGTH
        mr.inputs["To Max"].default_value = 1.0

        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.name = "CraftAO_Mul"
        hsv.inputs["Fac"].default_value = 1.0
        hsv.inputs["Saturation"].default_value = 1.0
        nt.links.new(mr.outputs["Result"], hsv.inputs["Value"])
        if base.is_linked:
            src = base.links[0].from_socket
            nt.links.new(src, hsv.inputs["Color"])
        else:
            col = base.default_value
            hsv.inputs["Color"].default_value = (col[0], col[1], col[2], col[3] if len(col) > 3 else 1.0)
        for lnk in list(base.links):
            nt.links.remove(lnk)
        nt.links.new(hsv.outputs["Color"], base)

        m["craft_ao"] = True
        stats["materials"] += 1
        stats["nodes"] += 4
    return stats


# ------------------------------------------------------------------ EEVEE AO/GI
_EEVEE_SETTINGS = (
    ("use_raytracing", True),
    ("use_fast_gi", True),
    ("fast_gi_method", "GLOBAL_ILLUMINATION"),
    ("fast_gi_distance", 4.0),
    ("fast_gi_resolution", "2"),
    ("fast_gi_step_count", 8),
    ("fast_gi_ray_count", 2),
    ("use_shadows", True),
    ("shadow_ray_count", 2),
    ("shadow_step_count", 6),
    ("shadow_resolution_scale", 1.0),
    ("gi_diffuse_bounces", 1),
)


def apply_eevee(scene):
    """Apply EEVEE Next AO/GI settings that this Blender version supports; returns applied dict."""
    ee = getattr(scene, "eevee", None) if scene is not None else None
    if ee is None:
        return {}
    applied = {}
    for attr, val in _EEVEE_SETTINGS:
        if not hasattr(ee, attr):
            continue
        try:
            setattr(ee, attr, val)
        except (AttributeError, TypeError, ValueError):
            continue
        cur = getattr(ee, attr, None)
        applied[attr] = cur if cur is not None else val
    return applied

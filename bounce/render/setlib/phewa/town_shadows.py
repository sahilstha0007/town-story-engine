"""phewa.town_shadows: soft shadows for the Pokhara town set (pure helpers + Blender apply).

Pure helpers (no bpy): soften_sun_angle clamps the sun's angular diameter into a soft 3-6 degree
penumbra band; soften_point_size widens practical-light shadow softness with a clamp; shadow_settings
returns version-safe EEVEE shadow attributes for the rt/non-rt looks.

apply(lk=None) softens existing lights in place (sun angle, practical shadow_soft_size, use_shadow on
for lit lights, skipping phewa_lightning* effect lights) and is idempotent. apply_eevee(scene, rt=True)
sets only the shadow keys it can on the current Blender build and never touches raytracing / fast GI.
"""
import math

try:
    import bpy
except ImportError:  # pure-Python tests / tools
    bpy = None

SUN_ANGLE_MIN_DEG = 3.0
SUN_ANGLE_MAX_DEG = 6.0
POINT_GAIN = 1.18
POINT_LO = 0.45
POINT_HI = 0.95
SKIP_PREFIX = "phewa_lightning"
_TAG = "towncraft_shadows"


def soften_sun_angle(angle_rad, min_deg=SUN_ANGLE_MIN_DEG, max_deg=SUN_ANGLE_MAX_DEG):
    """Clamp sun angular diameter (radians) into [radians(min_deg), radians(max_deg)]."""
    lo = math.radians(min_deg)
    hi = math.radians(max_deg)
    a = float(angle_rad)
    if not a > lo:  # also catches NaN
        return lo
    if a > hi:
        return hi
    return a


def soften_point_size(soft_size, gain=POINT_GAIN, lo=POINT_LO, hi=POINT_HI):
    """Widen practical shadow softness: clamp(soft_size * gain, lo, hi); zero/negative -> lo."""
    s = float(soft_size)
    if not s > 0.0:
        return float(lo)
    v = s * float(gain)
    if v < lo:
        return float(lo)
    if v > hi:
        return float(hi)
    return v


def shadow_settings(rt=True):
    """EEVEE shadow attributes for the town set; richer on rt (raytraced) looks."""
    return {
        "use_shadows": True,
        "shadow_ray_count": 2 if rt else 1,
        "shadow_step_count": 6 if rt else 4,
        "shadow_resolution_scale": 1.0 if rt else 0.75,
        "use_volumetric_shadows": False,
        "light_threshold": 0.01,
    }


def _scene_light_data():
    """Unique light datablocks from bpy.data.lights plus lights linked in the active scene."""
    found = {}
    for ld in getattr(bpy.data, "lights", ()) or ():
        found[ld.name] = ld
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        for ob in getattr(scene, "objects", ()) or ():
            if getattr(ob, "type", None) == "LIGHT":
                ld = getattr(ob, "data", None)
                if ld is not None and ld.name not in found:
                    found[ld.name] = ld
    return [found[k] for k in sorted(found)]


def apply(lk=None):
    """Soften town lights in place. Returns stats; deterministic and idempotent."""
    if bpy is None:
        raise RuntimeError("town_shadows.apply requires bpy (run inside Blender)")
    sun_stats = None
    points = 0
    shadows_on = 0
    for ld in _scene_light_data():
        name = str(getattr(ld, "name", "") or "")
        if name.startswith(SKIP_PREFIX):
            continue
        ltype = getattr(ld, "type", "")
        energy = float(getattr(ld, "energy", 0.0) or 0.0)
        if ltype == "SUN":
            before = float(getattr(ld, "angle", 0.0) or 0.0)
            after = soften_sun_angle(before)
            try:
                ld.angle = after
            except Exception:
                pass
            if sun_stats is None:
                sun_stats = {"angle_before": math.degrees(before), "angle_after": math.degrees(after)}
        elif ltype in ("POINT", "SPOT", "AREA"):
            points += 1
            if not getattr(ld, _TAG, False):
                before = float(getattr(ld, "shadow_soft_size", 0.0) or 0.0)
                try:
                    ld.shadow_soft_size = soften_point_size(before)
                except Exception:
                    pass
                try:
                    setattr(ld, _TAG, True)
                except Exception:
                    pass
        if energy > 0.0:
            try:
                ld.use_shadow = True
            except Exception:
                pass
        if getattr(ld, "use_shadow", False):
            shadows_on += 1
    if sun_stats is None:
        sun_stats = {"angle_before": 0.0, "angle_after": 0.0}
    return {"sun": sun_stats, "points": points, "shadows_on": shadows_on}


def apply_eevee(scene, rt=True):
    """Apply shadow_settings to scene.eevee using only attributes this build supports."""
    applied = {}
    if scene is None:
        return applied
    ee = getattr(scene, "eevee", None)
    if ee is None:
        return applied
    for key, val in shadow_settings(rt=rt).items():
        if not hasattr(ee, key):
            continue
        try:
            setattr(ee, key, val)
            applied[key] = val
        except Exception:
            pass
    return applied

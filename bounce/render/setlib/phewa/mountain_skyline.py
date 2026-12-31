"""phewa.mountain_skyline: supporting Annapurna/Manaslu skyline behind the Machhapuchhre hero DEM.

Pure helpers (no bpy, unittest-able):
    skyline_points() -> [(bearing_offset_deg, apparent_elevation_ratio), ...]
    skyline_segs()   -> [(start_deg, end_deg, step_deg), ...]

Blender:
    build(rng=None, lk=None) -> [obj]
        Replaces `him_range` / `him_skyline_*` (and orphan meshes), then builds the polar wall via
        himalaya._skyline_layer with the him_range_far material. Idempotent.
"""
import os
import sys

try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

_HERE = os.path.dirname(os.path.abspath(__file__))
_SETLIB = os.path.abspath(os.path.join(_HERE, ".."))
_RENDER = os.path.abspath(os.path.join(_SETLIB, ".."))
for _p in (_RENDER, _SETLIB):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Negative = screen left (Dhaulagiri, Annapurna South, Hiunchuli), positive = screen right
# (Annapurna III / Gangapurna / Annapurna IV-II / Lamjung / Manaslu), receding to a low tail.
_SKYLINE_PTS = [
    (-30.0, 0.060), (-29.0, 0.180), (-28.0, 0.310), (-27.2, 0.400), (-26.6, 0.450),
    (-25.8, 0.370), (-25.0, 0.300), (-24.2, 0.360), (-23.4, 0.430), (-22.6, 0.350),
    (-21.8, 0.280), (-21.0, 0.330), (-20.2, 0.360), (-19.4, 0.410), (-18.6, 0.350),
    (-17.8, 0.295), (-17.0, 0.240), (-16.0, 0.300), (-15.2, 0.355), (-14.4, 0.400),
    (-13.6, 0.350), (-12.6, 0.290), (-11.2, 0.235), ( -9.6, 0.295), ( -8.2, 0.240),
    ( -6.6, 0.300), ( -5.2, 0.250), ( -3.6, 0.305), ( -2.2, 0.255), ( -0.8, 0.305),
    (  0.8, 0.250), (  2.4, 0.300), (  3.8, 0.245), (  5.4, 0.305), (  6.8, 0.245),
    (  8.2, 0.300), (  9.6, 0.240), ( 11.0, 0.295), ( 12.4, 0.240), ( 13.8, 0.300),
    ( 15.2, 0.245), ( 16.6, 0.305), ( 18.0, 0.250), ( 19.4, 0.300), ( 20.6, 0.350),
    ( 21.8, 0.410), ( 23.0, 0.455), ( 24.4, 0.390), ( 25.8, 0.325), ( 27.0, 0.280),
    ( 28.2, 0.340), ( 29.6, 0.395), ( 31.0, 0.445), ( 32.4, 0.390), ( 33.8, 0.330),
    ( 35.0, 0.280), ( 36.2, 0.335), ( 37.4, 0.385), ( 38.6, 0.435), ( 40.0, 0.380),
    ( 41.2, 0.325), ( 42.4, 0.280), ( 43.6, 0.335), ( 44.8, 0.385), ( 46.0, 0.330),
    ( 47.2, 0.280), ( 48.4, 0.330), ( 49.6, 0.375), ( 50.8, 0.325), ( 52.0, 0.280),
    ( 53.2, 0.335), ( 54.4, 0.370), ( 55.6, 0.315), ( 56.8, 0.265), ( 58.2, 0.320),
    ( 59.4, 0.265), ( 60.6, 0.315), ( 61.8, 0.265), ( 63.8, 0.210), ( 65.8, 0.155),
    ( 67.8, 0.105), ( 70.2, 0.055), ( 74.0, 0.045),
]

# Finer sampling on the peak group; coarser only on the fading right tail (> +56 deg).
_SKYLINE_SEGS = [
    (-30.0, -13.0, 0.18),
    (-13.0, 20.0, 0.14),
    (20.0, 38.0, 0.12),
    (38.0, 56.0, 0.12),
    (56.0, 74.0, 0.26),
]


def skyline_points():
    """Sorted (bearing offset deg, apparent elevation ratio vs Machhapuchhre) crest knots."""
    return list(_SKYLINE_PTS)


def skyline_segs():
    """Sorted (start deg, end deg, step deg) angular sampling segments covering the crest range."""
    return list(_SKYLINE_SEGS)


def _clear_ours():
    for ob in list(bpy.data.objects):
        name = getattr(ob, "name", "")
        if name == "him_range" or name.startswith("him_skyline_"):
            me = getattr(ob, "data", None)
            bpy.data.objects.remove(ob, do_unlink=True)
            if me is not None and getattr(me, "users", 0) == 0:
                try:
                    bpy.data.meshes.remove(me)
                except Exception:
                    pass


def build(rng=None, lk=None):
    """Create the supporting skyline mesh; idempotent. Returns the created objects."""
    if bpy is None:
        raise RuntimeError("mountain_skyline.build requires bpy")
    import himalaya

    _clear_ours()
    mat = himalaya._materials()["range"]
    ob = himalaya._skyline_layer(
        "him_range", skyline_segs(), skyline_points(), mat,
        seed=74, face_noise=0.14, crag=0.14, spur_amp=0.34, gully_amp=0.14,
    )
    return [ob] if ob is not None else []

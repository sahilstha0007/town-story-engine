"""mountain_far_ranges: 3 pale aerial-perspective ridge silhouettes behind the Himalayan skyline.

Pure layout (no bpy):
    ranges() -> list[dict]
        Each layer: name, radius, segs [(deg0, deg1, step), ...], points [(deg, ratio), ...] sorted,
        color (hex), haze, seed, face_noise, crag, spur_amp, gully_amp.
        Radius is the crest arc distance from the lakeside hero eye (himalaya._RANGE_EYE); ratios are
        apparent crest elevation as a fraction of Machhapuchhre's summit elevation, so far layers keep
        their intended height regardless of radius. `haze` (0..1) is the fraction the layer's rock/snow
        palette is washed toward the distant sky-haze tint (`SKY_WASH`); it increases with distance.

Blender:
    build(rng=None, lk=None) -> list[bpy.types.Object]
        Raises RuntimeError if bpy is unavailable. Idempotent: removes existing `him_far_range_*`
        objects, meshes and materials, then builds each layer with himalaya._skyline_layer and a
        pre-hazed Principled material (no_haze=True so sets.apply_haze does not double-haze it).
        rng/lk are accepted for the pokhara_town build-call convention and unused (fully deterministic).

Integration (pokhara_town): call after himalaya.build(), before the near skyline replacement, and
parent the returned objects to town_backdrop.
"""
import math

try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

PREFIX = "him_far_range_"
SKY_WASH = "#c9cde4"     # cool pale haze tint at the horizon behind these ranges
NEAR_RADIUS = 4300.0     # himalaya._RANGE_RADIUS; every far layer sits strictly behind it

_LAYOUT = (
    dict(
        name="him_far_range_a",
        radius=5900.0,
        segs=[(-42.0, 12.0, 1.5), (12.0, 78.0, 1.6)],
        points=[
            (-42.0, 0.05), (-33.0, 0.15), (-25.0, 0.23), (-18.0, 0.17), (-10.0, 0.31),
            (-2.0, 0.43), (6.0, 0.44), (15.0, 0.34), (24.0, 0.19), (33.0, 0.23),
            (43.0, 0.38), (51.0, 0.41), (60.0, 0.33), (69.0, 0.19), (78.0, 0.06),
        ],
        color="#bfaecd", haze=0.45, seed=101,
        face_noise=0.10, crag=0.06, spur_amp=0.16, gully_amp=0.06,
    ),
    dict(
        name="him_far_range_b",
        radius=7000.0,
        segs=[(-34.0, 24.0, 1.8), (24.0, 84.0, 1.8)],
        points=[
            (-34.0, 0.05), (-24.0, 0.17), (-15.0, 0.28), (-6.0, 0.18), (4.0, 0.29),
            (15.0, 0.38), (25.0, 0.30), (35.0, 0.20), (46.0, 0.30), (56.0, 0.39),
            (65.0, 0.27), (75.0, 0.14), (84.0, 0.05),
        ],
        color="#bfb9dc", haze=0.60, seed=202,
        face_noise=0.08, crag=0.04, spur_amp=0.12, gully_amp=0.04,
    ),
    dict(
        name="him_far_range_c",
        radius=8100.0,
        segs=[(-28.0, 24.0, 2.0), (24.0, 80.0, 2.0)],
        points=[
            (-28.0, 0.05), (-16.0, 0.15), (-4.0, 0.27), (8.0, 0.34), (20.0, 0.26),
            (30.0, 0.16), (42.0, 0.24), (54.0, 0.31), (66.0, 0.20), (80.0, 0.06),
        ],
        color="#c6c9e2", haze=0.75, seed=303,
        face_noise=0.06, crag=0.03, spur_amp=0.09, gully_amp=0.03,
    ),
)


def ranges():
    """Return fresh copies of the deterministic far-range layout (nearest to farthest)."""
    out = []
    for src in _LAYOUT:
        d = dict(src)
        d["segs"] = list(src["segs"])
        d["points"] = list(src["points"])
        out.append(d)
    return out


# ------------------------------------------------------------------ pure colour helpers


def hex_rgb(h):
    """'#rrggbb' -> (r, g, b) in 0..1 (sRGB values, no gamma transform)."""
    s = str(h).strip().lstrip("#")
    if len(s) != 6:
        raise ValueError(f"expected #rrggbb, got {h!r}")
    return tuple(int(s[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _clamp01(x):
    return 0.0 if x < 0.0 else 1.0 if x > 1.0 else x


def mix_rgb(a, b, t):
    t = _clamp01(t)
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def pale_palette(color, haze):
    """Pre-hazed rock/snow/base colours (RGB 0..1) for a far layer.

    rock is a slightly darker/cooler shadow tone, snow a lifted top tone; both are mixed toward
    SKY_WASH by `haze` so greater distance reads paler and lower-contrast."""
    base = hex_rgb(color)
    wash = hex_rgb(SKY_WASH)
    hz = _clamp01(haze)
    rock = mix_rgb(tuple(c * 0.88 for c in base), wash, 0.40 * hz)
    snow = mix_rgb(tuple(min(1.0, c * 1.10 + 0.03) for c in base), wash, 0.25)
    return {"base": base, "rock": rock, "snow": snow, "wash": wash}


# ------------------------------------------------------------------ Blender build


def _cleanup():
    for ob in list(bpy.data.objects):
        if ob.name.startswith(PREFIX):
            bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.name.startswith(PREFIX):
            bpy.data.meshes.remove(me)
    for m in list(bpy.data.materials):
        if m.name.startswith(PREFIX):
            bpy.data.materials.remove(m)


def _material(him, layer):
    """Pre-hazed pale alpine material: flat base + subtle world-space noise + top lightening."""
    name = layer["name"] + "_mat"
    pal = pale_palette(layer["color"], layer["haze"])
    rgba = lambda c: (c[0], c[1], c[2], 1.0)  # noqa: E731
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m["no_haze"] = True        # colour is pre-washed; sets.apply_haze would double-haze it
    m["far_haze"] = float(layer["haze"])
    nt = him._NT(m.node_tree)
    nt.t.nodes.clear()
    out = nt.node("ShaderNodeOutputMaterial")
    geo, _sp, sn, _lam = him._geo_inputs(nt)
    pos, nz = geo.outputs["Position"], sn.outputs["Z"]
    n = nt.noise(pos, 0.0045, 3.0, 0.55)
    col = nt.mixc(nt.maprange(n, 0.32, 0.70, 0.0, 1.0), rgba(pal["rock"]), rgba(pal["base"]))
    top = nt.math("MULTIPLY", nt.maprange(nz, 0.15, 0.85, 0.0, 1.0), 0.35)
    col = nt.mixc(top, col, rgba(pal["snow"]))
    col = nt.mixc(nt.math("MULTIPLY", layer["haze"], 0.35), col, rgba(pal["wash"]))
    him._finish_principled(nt, out, col, 0.34 + 0.16 * layer["haze"], base_mul=0.55)
    return m


def build(rng=None, lk=None):
    """Build the 3 far pale range layers. Returns the created mesh objects (nearest first)."""
    if bpy is None:
        raise RuntimeError("mountain_far_ranges.build requires bpy (run inside Blender)")
    import himalaya as him  # lazy: himalaya imports bpy at module load

    _cleanup()
    objs = []
    for layer in ranges():
        mat = _material(him, layer)
        ob = him._skyline_layer(
            layer["name"], layer["segs"], layer["points"], mat, layer["seed"],
            radius=layer["radius"], nv=21,
            face_noise=layer["face_noise"], crag=layer["crag"],
            spur_amp=layer["spur_amp"], gully_amp=layer["gully_amp"],
        )
        objs.append(ob)
    return objs

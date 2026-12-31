"""mountain_atmosphere: aerial-perspective / depth-colour grading for the Pokhara mountain + foothill materials.

Problem: `him_*` and `town_hills_*` materials carry their own baked haze, so layers read uniformly
milky/pale and lose separation by distance. This module adds one small world-space aperture mix per
material: distance from the lens-side reference eye (XY) -> aerial factor -> Base Color (and linked
Emission Color) mixed toward a per-material tint (warm peach when lit, cooler lavender for dark/near
layers, pulled toward the horizon airlight with distance).

Pure helpers (no bpy, deterministic, unittest-able):
    aerial_mix(distance, start=1500.0, scale=3800.0, max=0.55) -> float
        0 at/before `start`, exponential approach to `max` (same shape as sets.apply_haze /
        town_atmosphere.haze_factor). The shader MapRange is a linear approximation of this curve:
        0 at `start`, `max` at `start + 1.5*scale` (0.667 vs 0.632 of max at one scale).
    horizon_color(elev_deg) -> (r, g, b) linear
        Airlight by viewing elevation: warm horizon haze #dba98c at <=0 deg, cooling to blue-lavender
        #9ba7ce at >=45 deg so high snow faces pick up a cooler veil than the base.
    aerial_tint(distance, lit=0.5, elev_deg=0.0) -> (r, g, b) linear
        Blend of cool shadow tint #9ba7ce and warm peach haze #e8b99c by `lit` (0..1), then pulled
        toward horizon_color(elev_deg) by distance. Bounds clamped to 0..1.
        Used offline to compute the per-material constant tint written into each Mix node (baking the
        full helper into nodes would exceed the <=10 node budget). The chain itself uses the same
        constants: SHADOW_HEX, WARM_HEX, HAZE_HEX.
    is_target(name) -> bool
        True only for mountain/foothill materials: prefix `him_` or `town_hills_`, minus fog / cloud /
        card / terrain / sky / emission tokens (so town_hills_fog_* cards never match).
    grade_for(name) -> dict | None
        Per-material (start, scale, max, lit, elev, tint_distance) — see GRADES / _grade_key.

Blender:
    apply(lk=None) -> {"materials": n, "nodes": n, "no_haze": k}
        Idempotent. Targets used materials with a Principled BSDF not already tagged `craft_atmos`.
        Emission-only materials (him_dem) and fog/terrain cards are skipped. Each material gets 6
        nodes for the distance->factor chain + 1 Mix on Base Color (+1 more on Emission Color when
        that is linked and emission is on). Existing Base/Emission links are preserved as the A input.
        Tags `m["craft_atmos"] = True` and `m["no_haze"] = True`.

Interaction with sets.apply_haze: `him_*` and `town_hills_*` already carry `no_haze=True` from
their builders, and this grade replaces camera-distance haze for them (world-position based, per
material max), so `apply()` also sets `no_haze=True`. sets.finish()/apply_haze() skips them: no
double haze. `lk` is accepted for call-site symmetry and currently unused.

Call (main): after himalaya.build()/himalaya_hills.build() material setup, before sets.finish():
    import mountain_atmosphere
    stats = mountain_atmosphere.apply(lk)
"""
import math

try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

SHADOW_HEX = "#9ba7ce"      # cool blue-lavender shadow tint
WARM_HEX = "#e8b99c"        # warm pale peach haze
HAZE_HEX = "#dba98c"        # warm horizon haze (town_atmosphere default)
FALLBACK_EYE = (-14.0, -9.0, 3.6)

AERIAL_START = 1500.0
AERIAL_SCALE = 3800.0
AERIAL_MAX = 0.55
MAPRANGE_TAIL = 1.5         # linear ramp reaches max at start + 1.5*scale (matches 1-exp(-u) within ~0.07)
EYE_EPS = 1.0

TARGET_PREFIXES = ("him_", "town_hills_")
SKIP_TOKENS = ("fog", "cloud", "card", "terrain", "sky", "emission", "glow", "mist")

# Per-material grading: max aerial mix, lit weight for tint, reference elevation/distance.
# Mountain bands sit 1.4-5 km out; hills are nearer (0.8-2 km) so they use their own start/scale.
_MOUNTAIN = dict(start=1400.0, scale=3000.0, elev=10.0, tint_distance=6000.0)
_HILLS = dict(start=800.0, scale=1600.0, elev=4.0, tint_distance=2600.0)
GRADES = {
    "him_range_far": dict(_MOUNTAIN, max=0.34, lit=0.72),
    "him_range": dict(_MOUNTAIN, max=0.28, lit=0.66),
    "him_snow": dict(_MOUNTAIN, max=0.26, lit=0.70),
    "him_shoulder": dict(_MOUNTAIN, max=0.24, lit=0.68),
    "him_mid": dict(_MOUNTAIN, max=0.20, lit=0.52),
    "him_foothill": dict(_MOUNTAIN, max=0.12, lit=0.40),
    "him_dem": dict(_MOUNTAIN, max=0.34, lit=0.72),
    "town_hills_far": dict(_HILLS, max=0.40, lit=0.66),
    "town_hills_mid": dict(_HILLS, max=0.22, lit=0.48),
    "town_hills_near": dict(_HILLS, max=0.08, lit=0.34),
}
_DEFAULT_MOUNTAIN = dict(_MOUNTAIN, max=0.26, lit=0.55)
_DEFAULT_HILLS = dict(_HILLS, max=0.18, lit=0.42)


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def _clampf(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return 0.0
    if math.isnan(x):
        return 0.0
    return clamp(x)


def hex_to_linear(hexstr):
    """#rrggbb -> linear (r, g, b) tuple clamped to 0..1."""
    h = str(hexstr).strip().lstrip("#")
    if len(h) != 6:
        raise ValueError("hex colour must be #rrggbb: %r" % (hexstr,))
    out = []
    for i in (0, 2, 4):
        v = int(h[i:i + 2], 16) / 255.0
        out.append(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92)
    return tuple(clamp(c) for c in out)


def _lerp3(a, b, t):
    return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3))


SHADOW_TINT = hex_to_linear(SHADOW_HEX)
WARM_TINT = hex_to_linear(WARM_HEX)
HORIZON_TINT = hex_to_linear(HAZE_HEX)


def aerial_mix(distance, start=1500.0, scale=3800.0, max=0.55):
    """Aerial mix factor: 0 at/before `start`, exponential approach to `max` (monotonic, bounded)."""
    d = float(distance)
    s = float(start)
    m = float(max)
    if m <= 0.0:
        return 0.0
    if d <= s or math.isnan(d):
        return 0.0
    sc = float(scale)
    if sc <= 0.0:
        return m
    return clamp(m * (1.0 - math.exp(-(d - s) / sc)), 0.0, m)


def horizon_color(elev_deg):
    """Airlight colour (linear rgb) by elevation: warm #dba98c at horizon -> cool #9ba7ce at >=45 deg."""
    e = float(elev_deg)
    if math.isnan(e):
        e = 0.0
    t = clamp(e / 45.0)
    return _lerp3(HORIZON_TINT, SHADOW_TINT, t)


def aerial_tint(distance, lit=0.5, elev_deg=0.0):
    """Aerial tint colour (linear rgb, components in 0..1) for a layer seen at `distance`.

    Shadow/lit blend: SHADOW_TINT (cool lavender) -> WARM_TINT (warm peach) by clamp(lit).
    Distance: factor normalised against AERIAL_MAX and pulled 35% toward horizon_color(elev_deg),
    so far layers drift toward the sky's airlight while near layers keep their lit/shadow colour.
    """
    f = clamp(aerial_mix(distance, max=AERIAL_MAX) / AERIAL_MAX) if AERIAL_MAX > 0.0 else 0.0
    base = _lerp3(SHADOW_TINT, WARM_TINT, _clampf(lit))
    air = horizon_color(elev_deg)
    return _lerp3(base, air, 0.35 * f)


def is_target(name):
    """True for mountain/foothill materials only (him_*, town_hills_* minus fog/cloud/card/terrain)."""
    if not name:
        return False
    ln = str(name).lower()
    if not ln.startswith(TARGET_PREFIXES):
        return False
    return not any(tok in ln for tok in SKIP_TOKENS)


def _grade_key(name):
    ln = str(name).lower()
    if ln in GRADES:
        return ln
    if ln.startswith("town_hills_"):
        return "town_hills_" + ln.rsplit("_", 1)[-1]
    if ln.startswith("him_far_range") or "range_far" in ln:
        return "him_range_far"
    return None


def grade_for(name):
    """Return a copy of the grading params for a target material name (None if not a target)."""
    if not is_target(name):
        return None
    ln = str(name).lower()
    g = GRADES.get(_grade_key(name))
    if g is None:
        g = _DEFAULT_HILLS if ln.startswith("town_hills_") else _DEFAULT_MOUNTAIN
    return dict(g)


def material_tint(name):
    """Linear rgb tint baked into the Mix node for a target material (None if not a target)."""
    g = grade_for(name)
    if g is None:
        return None
    return aerial_tint(g["tint_distance"], g["lit"], g["elev"])


def _eye():
    """Lens-side reference eye: himalaya._RANGE_EYE when importable, else the documented fallback."""
    if bpy is not None:
        try:
            import himalaya
            e = getattr(himalaya, "_RANGE_EYE", None)
            if e is not None and len(e) == 3:
                return (float(e[0]), float(e[1]), float(e[2]))
        except Exception:
            pass
    return FALLBACK_EYE


# ------------------------------------------------------------------ fake-bpy-friendly node helpers
def _link(nt, src, dst):
    """Connect src->dst, dropping any existing links on dst first (real bpy replaces; fakes may append)."""
    try:
        for lk in list(dst.links):
            nt.links.remove(lk)
    except Exception:
        pass
    nt.links.new(src, dst)


def _mix_color(nt, fac_socket, src_socket, src_default, tint):
    """Mix RGBA node: fac=0 -> existing colour, fac=1 -> tint. Reuses factor/tint sockets."""
    n = nt.nodes.new("ShaderNodeMix")
    try:
        n.data_type = "RGBA"
        n.blend_type = "MIX"
    except Exception:
        pass
    nt.links.new(fac_socket, n.inputs[0])
    if src_socket is not None:
        nt.links.new(src_socket, n.inputs[6])
    else:
        n.inputs[6].default_value = _rgba(src_default)
    n.inputs[7].default_value = (tint[0], tint[1], tint[2], 1.0)
    return n.outputs[2]


def _rgba(v):
    try:
        if len(v) >= 3:
            return (float(v[0]), float(v[1]), float(v[2]), 1.0)
    except Exception:
        pass
    return (0.0, 0.0, 0.0, 1.0)


def _wrap_socket(nt, sock, fac, tint):
    """Mix an existing linked/default colour socket toward tint by fac; returns new node count."""
    src = sock.links[0].from_socket if sock.is_linked else None
    default = None if src is not None else sock.default_value
    out = _mix_color(nt, fac, src, default, tint)
    _link(nt, out, sock)
    return 1


def _make_chain(nt, principled, grade, tint, eye):
    """Insert the aerial-perspective chain feeding `principled`; returns number of new nodes."""
    n0 = len(nt.nodes)
    ex, ey, _ez = eye
    L = nt.links.new

    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    L(geo.outputs["Position"], sub.inputs[0])
    sub.inputs[1].default_value = (ex, ey, 0.0)
    flat = nt.nodes.new("ShaderNodeVectorMath")
    flat.operation = "MULTIPLY"
    L(sub.outputs["Vector"], flat.inputs[0])
    flat.inputs[1].default_value = (1.0, 1.0, 0.0)
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    L(flat.outputs["Vector"], ln.inputs[0])

    start = float(grade["start"])
    scale = max(1.0, float(grade["scale"]))
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.name = "MtnAtmos_Range"
    mr.clamp = True
    try:
        mr.interpolation_type = "LINEAR"
    except Exception:
        pass
    L(ln.outputs["Value"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value = start
    mr.inputs["From Max"].default_value = start + MAPRANGE_TAIL * scale
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = clamp(float(grade["max"]), 0.0, 1.0)
    fac = mr.outputs["Result"]

    _wrap_socket(nt, principled.inputs["Base Color"], fac, tint)

    # Emission carries most of these materials' visible colour: grade a linked Emission Color too.
    try:
        ec = principled.inputs["Emission Color"]
    except (KeyError, TypeError):
        ec = None
    if ec is not None and ec.is_linked:
        try:
            strength = float(principled.inputs["Emission Strength"].default_value)
        except Exception:
            strength = 1.0
        if strength > 0.0:
            _wrap_socket(nt, ec, fac, tint)

    return len(nt.nodes) - n0


def apply(lk=None):
    """Add aerial-perspective grading to used `him_*` / `town_hills_*` Principled materials (idempotent)."""
    if bpy is None:
        raise RuntimeError("mountain_atmosphere.apply requires bpy")
    del lk  # haze params stay owned by sets; the grade uses fixed per-material constants
    eye = _eye()
    stats = {"materials": 0, "nodes": 0, "no_haze": 0}
    for m in list(bpy.data.materials):
        try:
            if not m.use_nodes or m.node_tree is None or not is_target(m.name):
                continue
            if m.get("craft_atmos"):
                continue
            if getattr(m, "users", 1) == 0:
                continue
            nt = m.node_tree
            b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if b is None:
                continue  # emission-only (him_dem) or effect/card material
            grade = grade_for(m.name)
            tint = material_tint(m.name)
            added = _make_chain(nt, b, grade, tint, eye)
            m["craft_atmos"] = True
            m["no_haze"] = True
            stats["materials"] += 1
            stats["nodes"] += added
            stats["no_haze"] += 1
        except (KeyError, TypeError, AttributeError) as exc:
            # let genuinely unexpected bpy failures surface instead of silently skipping materials
            import sys
            print("mountain_atmosphere: skip %s: %s" % (getattr(m, "name", "?"), exc), file=sys.stderr)
            continue
    return stats

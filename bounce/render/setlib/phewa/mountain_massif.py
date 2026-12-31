"""phewa.mountain_massif: hero Machhapuchhre DEM massif look (ITEM M2).

Pure helpers (no bpy, deterministic):
    clamp01(x) -> float
    snowline_alt(z_frac, threshold=0.62, width=0.14) -> float
        Normalized altitude (0 base .. 1 summit) -> snow presence 0..1, smoothstep.
    shoulder_mask(steepness, lo=0.24, hi=0.62) -> float
        Steepness (0 flat .. 1 cliff) -> rock exposure mask 0..1, smoothstep.
    tone_contrast(v, amount=0.16) -> float
        Contrast around 0.5, clamped 0..1, monotonic.
    sun_tint(lam) -> (r, g, b)
        lam = dot(Normal, sun) in [-1,1] -> cool blue-violet shadow .. pale gold sun.
    snow_tint(z_frac, steepness=0.35) -> (r, g, b)
        Altitude + shoulder rock exposure -> base-colour multiplier (rock dark/cool low,
        clean bright snow high).

Blender:
    apply(lk=None) -> {"materials": 1, "nodes": <added>}
        Augments the `him_dem` material's Principled BSDF (creating one from the legacy
        Emission chain if himalaya still emits) with a <= 14-node layer: Bright/Contrast,
        altitude snowline ColorRamp, sun/shadow warm-cool ColorRamp, world-space Noise
        breakup + Bump into Normal (only if Normal unlinked) and sunlit-snow Roughness.
        Marks m["craft_massif"] = True; second call returns zero stats.
"""
import math

try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

MATERIAL_NAME = "him_dem"
MAX_NODES = 14

# Machhapuchhre DEM material constants (mirror himalaya._dem_material).
_DEM_SUN = (0.80, 0.42, 0.22)
SUN_DIR = tuple(v / math.sqrt(sum(c * c for c in _DEM_SUN)) for v in _DEM_SUN)
ALT_LO = 100.0
ALT_HI = 1000.0
SNOW_THRESHOLD = 0.62
SNOW_WIDTH = 0.14
BRIGHT = 0.02
CONTRAST = 0.16
NOISE_SCALE = 0.022
NOISE_DETAIL = 8.0
NOISE_ROUGH = 0.62
NOISE_DISTORT = 0.20
BUMP_STRENGTH = 0.24
BUMP_DISTANCE = 8.0
NOISE_BREAKUP = 0.12
SUN_MIX = 0.90
FALLBACK_EMISSION = 0.60
FALLBACK_ROUGHNESS = 0.50

COOL_SHADOW = (0.55, 0.62, 0.95)
NEUTRAL_TINT = (0.98, 0.98, 1.00)
SUN_WARM = (1.00, 0.88, 0.70)
ROCK_MUL = (0.72, 0.75, 0.88)
SNOW_MUL = (1.00, 1.00, 1.00)


# ------------------------------------------------------------------ pure helpers
def clamp01(x):
    """Clamp a scalar to 0..1 (non-finite -> 0)."""
    x = float(x)
    if not math.isfinite(x):
        return 0.0
    return 0.0 if x < 0.0 else 1.0 if x > 1.0 else x


def _smoothstep(t):
    t = clamp01(t)
    return t * t * (3.0 - 2.0 * t)


def snowline_alt(z_frac, threshold=SNOW_THRESHOLD, width=SNOW_WIDTH):
    """Snow presence 0..1 from normalized altitude (0 base, 1 summit).

    Smoothstep from threshold-width/2 (0) to threshold+width/2 (1); 0.5 at threshold.
    Monotonic non-decreasing in z_frac; width <= 0 degrades to a hard step.
    """
    zf = float(z_frac)
    th = float(threshold)
    w = max(0.0, float(width))
    if w == 0.0:
        return 0.0 if zf < th else 1.0
    return _smoothstep((zf - (th - 0.5 * w)) / w)


def shoulder_mask(steepness, lo=0.24, hi=0.62):
    """Rock exposure 0..1 from steepness (0 flat, 1 vertical cliff), smoothstep lo..hi."""
    s = float(steepness)
    lo, hi = float(lo), float(hi)
    if hi <= lo:
        return 0.0 if s < hi else 1.0
    return _smoothstep((s - lo) / (hi - lo))


def tone_contrast(v, amount=0.16):
    """Scalar contrast around 0.5, clamped 0..1; amount=0 is identity, monotonic in v."""
    c = (float(v) - 0.5) * (1.0 + float(amount)) + 0.5
    return clamp01(c)


def _mix_rgb(a, b, t):
    t = clamp01(t)
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def sun_tint(lam, cool=COOL_SHADOW, neutral=NEUTRAL_TINT, warm=SUN_WARM):
    """Cool blue-violet shadow -> neutral -> pale gold RGB multiplier from dot(N, sun) in [-1,1]."""
    x = clamp01((float(lam) + 0.35) / 1.15)
    f = tone_contrast(x, 0.30)
    if f <= 0.45:
        return _mix_rgb(cool, neutral, f / 0.45)
    return _mix_rgb(neutral, warm, (f - 0.45) / 0.55)


def snow_tint(z_frac, steepness=0.35, rock=ROCK_MUL, snow=SNOW_MUL):
    """Base-colour multiplier: exposed cool-dark rock below the snowline, clean bright snow above."""
    snow_amt = snowline_alt(z_frac)
    exposure = max(1.0 - snow_amt, shoulder_mask(steepness) * 0.25 * (1.0 - snow_amt))
    return _mix_rgb(snow, rock, exposure)


# Ramp stops derived from the pure helpers; used verbatim by the shader nodes.
SNOW_RAMP_POS = (0.0, SNOW_THRESHOLD - 0.5 * SNOW_WIDTH, SNOW_THRESHOLD + 0.5 * SNOW_WIDTH)
SNOW_STOPS = tuple((pos, snow_tint(pos, 0.35)) for pos in SNOW_RAMP_POS)
SUN_RAMP_POS = (0.0, 0.42, 0.88)
SUN_STOPS = tuple((pos, sun_tint(pos)) for pos in SUN_RAMP_POS)


# ------------------------------------------------------------------ node helpers
def _rgba(col, default=(0.5, 0.5, 0.5, 1.0)):
    try:
        vals = [float(c) for c in col]
    except (TypeError, ValueError):
        return tuple(default)
    if len(vals) >= 4:
        return (vals[0], vals[1], vals[2], vals[3])
    if len(vals) == 3:
        return (vals[0], vals[1], vals[2], 1.0)
    return tuple(default)


def _inp(node, *names):
    for nm in names:
        try:
            s = node.inputs[nm]
        except (KeyError, IndexError, TypeError):
            s = None
        if s is not None:
            return s
    return None


def _outp(node, *names):
    for nm in names:
        try:
            s = node.outputs[nm]
        except (KeyError, IndexError, TypeError):
            s = None
        if s is not None:
            return s
    return None


def _src(nt, sock):
    """Upstream socket feeding `sock` (or None). Works with real bpy and simple fakes."""
    if sock is None:
        return None
    try:
        if sock.is_linked:
            return sock.links[0].from_socket
    except (AttributeError, IndexError, TypeError):
        pass
    try:
        links = sock.links
        if links:
            return links[0].from_socket
    except (AttributeError, IndexError, TypeError):
        pass
    return None


def _feed(nt, sock, src):
    if sock is None:
        return
    try:
        for l in list(sock.links):
            nt.links.remove(l)
    except Exception:
        pass
    if isinstance(src, (int, float)):
        sock.default_value = float(src)
    elif isinstance(src, (tuple, list)):
        sock.default_value = _rgba(src)
    else:
        nt.links.new(src, sock)


class _Layer:
    """Counts every new node so callers can enforce MAX_NODES."""

    def __init__(self, nt):
        self.nt = nt
        self.added = 0

    def node(self, ntype, **attrs):
        n = self.nt.nodes.new(ntype)
        for k, v in attrs.items():
            try:
                setattr(n, k, v)
            except Exception:
                pass
        self.added += 1
        return n

    def link(self, src, dst):
        self.nt.links.new(src, dst)

    def set(self, node, name, value, *alts):
        s = _inp(node, name, *alts)
        if s is None:
            return None
        try:
            s.default_value = value
        except Exception:
            pass
        return s


def _map_range(L, val, fmin, fmax, tmin, tmax):
    n = L.node("ShaderNodeMapRange")
    n.clamp = True
    vs = _inp(n, "Value", 0)
    if isinstance(val, (int, float)):
        vs.default_value = float(val)
    else:
        L.link(val, vs)
    for nm, v in (("From Min", fmin), ("From Max", fmax), ("To Min", tmin), ("To Max", tmax)):
        L.set(n, nm, float(v))
    return _outp(n, "Result", 0)


def _mix_rgba(L, blend, fac, a, b):
    n = L.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
    fs = n.inputs[0]
    if isinstance(fac, (int, float)):
        fs.default_value = float(fac)
    else:
        L.link(fac, fs)
    ia, ib = n.inputs[6], n.inputs[7]
    for sock, src in ((ia, a), (ib, b)):
        if isinstance(src, (tuple, list)):
            sock.default_value = _rgba(src)
        else:
            L.link(src, sock)
    return n.outputs[2]


def _color_ramp(L, fac, stops):
    n = L.node("ShaderNodeValToRGB")
    fs = _inp(n, "Fac", 0)
    if isinstance(fac, (int, float)):
        fs.default_value = float(fac)
    else:
        L.link(fac, fs)
    cr = n.color_ramp
    try:
        cr.interpolation = "LINEAR"
    except Exception:
        pass
    els = cr.elements
    for i, (pos, col) in enumerate(stops):
        if i < 2:
            e = els[i]
        else:
            e = els.new(float(pos))
        e.position = float(pos)
        e.color = _rgba(col)
    return _outp(n, "Color", 0)


def _find(nt, ntype):
    return next((n for n in nt.nodes if n.type == ntype), None)


def _build_layer(nt, bsdf, old_src, old_col):
    """Insert the massif layer between the old base source and the Principled BSDF."""
    L = _Layer(nt)
    geo = L.node("ShaderNodeNewGeometry")
    sep = L.node("ShaderNodeSeparateXYZ")
    L.link(_outp(geo, "Position"), _inp(sep, "Vector", 0))
    alt01 = _map_range(L, sep.outputs["Z"], ALT_LO, ALT_HI, 0.0, 1.0)

    dot = L.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    L.link(_outp(geo, "Normal"), dot.inputs[0])
    dot.inputs[1].default_value = SUN_DIR
    lam = _outp(dot, "Value", 1)

    snow_ramp = _color_ramp(L, alt01, SNOW_STOPS)

    bc = L.node("ShaderNodeBrightContrast")
    bc_col = _inp(bc, "Color", 0)
    if old_src is not None:
        L.link(old_src, bc_col)
    else:
        bc_col.default_value = _rgba(old_col)
    L.set(bc, "Bright", BRIGHT)
    L.set(bc, "Contrast", CONTRAST)
    bc_out = _outp(bc, "Color", 0)

    col1 = _mix_rgba(L, "MULTIPLY", 1.0, bc_out, snow_ramp)
    sun_ramp = _color_ramp(L, lam, SUN_STOPS)
    col2 = _mix_rgba(L, "MULTIPLY", SUN_MIX, col1, sun_ramp)

    noise = L.node("ShaderNodeTexNoise", noise_dimensions="3D")
    L.link(_outp(geo, "Position"), _inp(noise, "Vector", 0))
    L.set(noise, "Scale", NOISE_SCALE)
    L.set(noise, "Detail", NOISE_DETAIL)
    L.set(noise, "Roughness", NOISE_ROUGH)
    L.set(noise, "Distortion", NOISE_DISTORT)
    noise_fac = _outp(noise, "Fac", 0)
    final = _mix_rgba(L, "ADD", NOISE_BREAKUP, col2, noise_fac)

    normal_sock = _inp(bsdf, "Normal")
    if normal_sock is not None and _src(nt, normal_sock) is None and L.added + 1 <= MAX_NODES:
        bump = L.node("ShaderNodeBump")
        L.set(bump, "Strength", BUMP_STRENGTH)
        L.set(bump, "Distance", BUMP_DISTANCE)
        L.link(noise_fac, _inp(bump, "Height"))
        L.link(_outp(bump, "Normal", 0), normal_sock)

    base_sock = _inp(bsdf, "Base Color")
    _feed(nt, base_sock, final)

    rough_sock = _inp(bsdf, "Roughness")
    if rough_sock is not None and _src(nt, rough_sock) is None and L.added + 1 <= MAX_NODES:
        try:
            r0 = float(rough_sock.default_value)
        except (TypeError, ValueError):
            r0 = 0.5
        r0 = min(0.95, max(0.05, r0))
        r_shadow = min(0.95, r0 + 0.10)
        r_sun = max(0.28, r0 - 0.16)
        mr = _map_range(L, lam, -0.2, 0.8, r_shadow, r_sun)
        _feed(nt, rough_sock, mr)
    return L.added, final


def _build_emission_layer(nt, em, old_src, old_col):
    """Legacy camera-only Emission graph: wrap the Emission Color chain (keep output emissive)."""
    L = _Layer(nt)
    geo = L.node("ShaderNodeNewGeometry")
    sep = L.node("ShaderNodeSeparateXYZ")
    L.link(_outp(geo, "Position"), _inp(sep, "Vector", 0))
    alt01 = _map_range(L, sep.outputs["Z"], ALT_LO, ALT_HI, 0.0, 1.0)
    snow_ramp = _color_ramp(L, alt01, SNOW_STOPS)

    bc = L.node("ShaderNodeBrightContrast")
    bc_col = _inp(bc, "Color", 0)
    if old_src is not None:
        L.link(old_src, bc_col)
    else:
        bc_col.default_value = _rgba(old_col)
    L.set(bc, "Bright", -0.05)
    L.set(bc, "Contrast", 0.22)
    col1 = _mix_rgba(L, "MULTIPLY", 1.0, _outp(bc, "Color", 0), snow_ramp)

    dot = L.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    L.link(_outp(geo, "Normal"), dot.inputs[0])
    dot.inputs[1].default_value = SUN_DIR
    sun_ramp = _color_ramp(L, _outp(dot, "Value", 1), SUN_STOPS)
    final = _mix_rgba(L, "MULTIPLY", 0.45, col1, sun_ramp)
    _feed(nt, _inp(em, "Color"), final)
    return L.added


def _zero(nodes=0, skipped=None):
    out = {"materials": 0, "nodes": nodes}
    if skipped is not None:
        out["skipped"] = skipped
    return out


def apply(lk=None):
    """Upgrade the hero Machhapuchhre DEM material look. Idempotent via m["craft_massif"]."""
    if bpy is None:
        raise RuntimeError("phewa.mountain_massif.apply needs Blender's bpy")
    mats = bpy.data.materials
    try:
        m = mats.get(MATERIAL_NAME)
    except AttributeError:
        m = next((x for x in mats if getattr(x, "name", None) == MATERIAL_NAME), None)
    if m is None:
        return _zero(skipped="missing")
    try:
        if m.get("craft_massif"):
            return _zero()
    except AttributeError:
        return _zero(skipped="no_nodes")
    if not getattr(m, "use_nodes", False) or getattr(m, "node_tree", None) is None:
        return _zero(skipped="no_nodes")
    nt = m.node_tree
    bsdf = _find(nt, "BSDF_PRINCIPLED")
    created = False
    if bsdf is not None:
        base_sock = _inp(bsdf, "Base Color")
        if base_sock is None:
            return _zero(skipped="no_base")
        old_src = _src(nt, base_sock)
        old_col = _rgba(getattr(base_sock, "default_value", (0.5, 0.5, 0.5, 1.0)))
    else:
        # Legacy him_dem is a camera-only Emission graph: keep it emissive (lighting it as a
        # Principled surface blew the snow out to white) and grade its Emission Color chain.
        em = _find(nt, "EMISSION")
        out = _find(nt, "OUTPUT_MATERIAL")
        if em is None or out is None:
            return _zero(skipped="no_shader")
        em_col = _inp(em, "Color")
        old_src = _src(nt, em_col)
        old_col = _rgba(getattr(em_col, "default_value", (0.5, 0.5, 0.5, 1.0)))
        added = _build_emission_layer(nt, em, old_src, old_col)
        if added > MAX_NODES:
            raise RuntimeError("mountain_massif exceeded node budget")
        try:
            m["craft_massif"] = True
        except Exception:
            pass
        return {"materials": 1, "nodes": int(added)}

    # Count the fallback Principled as part of the added-node budget.
    budget_left = MAX_NODES - (1 if created else 0)
    added, final = _build_layer(nt, bsdf, old_src, old_col)
    if added > budget_left:
        # Should be unreachable with the constants above; keep the invariant explicit.
        raise RuntimeError("mountain_massif exceeded node budget")
    total_added = added + (1 if created else 0)

    if created:
        out = _find(nt, "OUTPUT_MATERIAL")
        if out is not None:
            _feed(nt, _inp(out, "Surface"), _outp(bsdf, "BSDF", 0))
        em_sock = _inp(bsdf, "Emission Color", "Emission")
        if em_sock is not None:
            _feed(nt, em_sock, final)
        L_strength = _inp(bsdf, "Emission Strength")
        if L_strength is not None and _src(nt, L_strength) is None:
            L_strength.default_value = FALLBACK_EMISSION
        r_sock = _inp(bsdf, "Roughness")
        if r_sock is not None and _src(nt, r_sock) is None:
            try:
                r_sock.default_value = FALLBACK_ROUGHNESS
            except Exception:
                pass

    try:
        m["craft_massif"] = True
    except Exception:
        pass
    return {"materials": 1, "nodes": int(total_added)}

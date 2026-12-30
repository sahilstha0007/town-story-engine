"""phewa.sky: raymarched-look cloud deck + storm mood on the pokhara_town camera-ray sky (no bpy at import).

build(rng, lk) is called right after pokhara_town._sky_world(lk) has written the camera-only Background
node. It rewires that Background's Color into a two-layer perspective cloud deck (a low stretched shelf
near the horizon + a higher broken cumulus deck on ray-plane projections), with directional sun shading
(warm lit tops, cool purple bases), a warm sun-side glow, and storm cooling/thickening. The lighting
Background (HDRI fill) is left untouched structurally; only its Strength and the sun energy are modulated.

Animated from lifelib.update(t) through one registered tick: Value nodes PHEWA_STORM (raw 0..1),
PHEWA_FLASH (weather.flash_at) and PHEWA_TIME (seconds) plus bg strength / sun energy factors.
Default weather (storm_at <= 0.3) maps to storm_effective = 0, so the warm dusk palette is untouched.
"""
import math

try:
    from . import weather as _weather
except ImportError:  # direct sys.path import of the phewa folder
    import weather as _weather

# storm response: raw weather storm_at(t) 0..1 -> visual storm 0..1 (default weather <= 0.3 stays warm dusk)
STORM_LO, STORM_HI = 0.30, 0.90
# cloud plane drift per second (x, y) and the dusk sun azimuth on the cloud plane (west-south-west)
DRIFT = (0.018, 0.007)
SUN_XY = (-0.728, -0.686)

# light modulation: rest * (1 + a * storm + b * flash)
SUN_REST = (0.35, 0.90)      # sun energy = rest * (1 - 0.35*storm + 0.9*flash)
LIGHT_REST = (0.30, 0.14)    # world lighting bg strength
CAM_REST = (0.18, 0.06)      # camera bg strength

# palette stops copied from pokhara_town._SKY_PALETTES (horizon, low, mid, upper, zenith)
_BASE_RAMPS = {
    "dusk": ("#e6aa90", "#dfa092", "#a68598", "#636283", "#2f3557"),
    "morning": ("#ffd6b0", "#ffc0a4", "#e2a8b2", "#a99ac9", "#6279ae"),
    "day": ("#d6ecfa", "#b6dcf6", "#83baec", "#4a8edc", "#255fae"),
    "night": ("#1a2c4c", "#12223e", "#0b1830", "#081324", "#040b18"),
}
_STORM_RAMP = ("#a8a6ba", "#9394a8", "#71788e", "#485067", "#262d40")

# cloud colours: shadow base, mid body, sun-lit top, sun-side warm rim
_CLOUD_COLS = {
    "dusk": ("#4a436c", "#7d6392", "#ffd2a8", "#ffb583"),
    "morning": ("#6a5a86", "#a07898", "#ffe2c6", "#ffc9a0"),
    "day": ("#8fa0bd", "#b9c6da", "#ffffff", "#fff3df"),
    "night": ("#0c1428", "#18233c", "#3c4d70", "#556a92"),
}
_STORM_CLOUD = ("#1c2230", "#2f3749", "#7c88a0", "#a9b4c9")
_FLASH_COL = "#c9b8ff"


def _hex(h, a=1.0):
    """sRGB hex -> linear RGBA tuple (same conversion as sets.hexcol; kept bpy-free for tests)."""
    if not isinstance(h, str):
        return tuple(h) if len(h) == 4 else (h[0], h[1], h[2], a)
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
    return (c[0], c[1], c[2], a)


def _clamp01(v):
    return max(0.0, min(1.0, float(v)))


def storm_effective(storm):
    """Raw weather storm -> visual storm (smoothstep 0.30..0.90); default weather stays at 0 (warm dusk)."""
    if float(storm) <= STORM_LO + 1e-6:
        return 0.0
    u = _clamp01((float(storm) - STORM_LO) / (STORM_HI - STORM_LO))
    return u * u * (3.0 - 2.0 * u)


def drift_offset(t):
    """Slow deterministic cloud-plane drift offset (x, y) at time t seconds."""
    t = float(t)
    return (DRIFT[0] * t, DRIFT[1] * t)


def sky_state(t, storm=None):
    """Pure sky/light state at time t: raw storm, visual storm, flash, drift and light factors."""
    storm = _weather.storm_at(t) if storm is None else _clamp01(storm)
    flash = _weather.flash_at(t, storm)
    s = storm_effective(storm)
    return dict(
        time=float(t), storm=storm, storm_eff=s, flash=flash, drift=drift_offset(t),
        sun_factor=1.0 - SUN_REST[0] * storm + SUN_REST[1] * flash,
        light_factor=1.0 - LIGHT_REST[0] * storm + LIGHT_REST[1] * flash,
        cam_factor=1.0 - CAM_REST[0] * storm + CAM_REST[1] * flash,
    )


def build(rng, lk):
    """Upgrade the camera-ray world background written by _sky_world(lk). Returns the world or None."""
    import bpy
    try:
        import lifelib
    except ImportError:
        from ... import lifelib  # type: ignore

    w = bpy.context.scene.world
    if w is None or not w.use_nodes:
        return None
    nt = w.node_tree
    L = nt.links.new
    mix = None
    for n in nt.nodes:
        if n.type == "MIX_SHADER" and n.inputs[2].links and n.inputs[2].links[0].from_node.type == "BACKGROUND":
            mix = n
            break
    if mix is None:
        return None
    bg = mix.inputs[2].links[0].from_node
    light_bg = None
    if mix.inputs[1].links and mix.inputs[1].links[0].from_node.type == "BACKGROUND":
        light_bg = mix.inputs[1].links[0].from_node

    # idempotent: drop nodes from a previous sky.build on this world
    for n in list(nt.nodes):
        if n.name.startswith("PHEWA_"):
            nt.nodes.remove(n)
    for ln in list(bg.inputs["Color"].links):
        nt.links.remove(ln)

    look = str(lk.get("name", "dusk")) if isinstance(lk, dict) else "dusk"
    night = look == "night"
    pal = _BASE_RAMPS.get(look, _BASE_RAMPS["dusk"])
    ccols = _CLOUD_COLS.get(look, _CLOUD_COLS["dusk"])

    def node(kind, **kw):
        n = nt.nodes.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def math(op, a=None, b=None, c=None, clamp=False):
        n = node("ShaderNodeMath", operation=op)
        n.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    def maprange(v, fmin, fmax, tmin, tmax, interp="SMOOTHSTEP"):
        n = node("ShaderNodeMapRange", interpolation_type=interp, clamp=True)
        L(v, n.inputs["Value"])
        for name, x in (("From Min", fmin), ("From Max", fmax), ("To Min", tmin), ("To Max", tmax)):
            if isinstance(x, (int, float)):
                n.inputs[name].default_value = x
            else:
                L(x, n.inputs[name])
        return n.outputs["Result"]

    def mixc(fac, a, b):
        n = node("ShaderNodeMix", data_type="RGBA", blend_type="MIX")
        for i, x in ((0, fac), (6, a), (7, b)):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            elif isinstance(x, str):
                n.inputs[i].default_value = _hex(x)
            elif isinstance(x, tuple):
                n.inputs[i].default_value = x
            else:
                L(x, n.inputs[i])
        return n.outputs[2]

    def comb(xs, ys):
        n = node("ShaderNodeCombineXYZ")
        for i, s in enumerate((xs, ys)):
            if isinstance(s, (int, float)):
                n.inputs[i].default_value = s
            else:
                L(s, n.inputs[i])
        return n.outputs[0]

    def noise2(vx, vy, sx, detail, rough, dist=0.0, sy=None):
        n = node("ShaderNodeTexNoise", noise_dimensions="2D")
        L(comb(math("MULTIPLY", vx, sx), math("MULTIPLY", vy, sx if sy is None else sy)), n.inputs["Vector"])
        n.inputs["Scale"].default_value = 1.0
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = dist
        return n.outputs["Fac"]

    def ramp5(fac, cols):
        r = node("ShaderNodeValToRGB")
        els = r.color_ramp.elements
        els[0].position, els[0].color = 0.00, _hex(cols[0])
        els[1].position, els[1].color = 0.52, _hex(cols[4])
        for pos, col in ((0.055, cols[1]), (0.14, cols[2]), (0.28, cols[3])):
            e = els.new(pos)
            e.color = _hex(col)
        L(fac, r.inputs[0])
        return r.outputs["Color"]

    # ---- driver Value nodes (written by tick from lifelib.update(t))
    def value(name):
        n = node("ShaderNodeValue")
        n.name = n.label = name
        n.outputs[0].default_value = 0.0
        return n

    v_storm = value("PHEWA_STORM")
    v_flash = value("PHEWA_FLASH")
    v_time = value("PHEWA_TIME")

    # ---- camera ray basis
    tc = node("ShaderNodeTexCoord")
    nrm = node("ShaderNodeVectorMath", operation="NORMALIZE")
    L(tc.outputs["Generated"], nrm.inputs[0])
    sep = node("ShaderNodeSeparateXYZ")
    L(nrm.outputs[0], sep.inputs[0])
    x, y, z = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]

    s_eff = maprange(v_storm.outputs[0], STORM_LO, STORM_HI, 0.0, 1.0)
    flash = v_flash.outputs[0]

    # ---- base gradient (same stops as _sky_world) cooled toward grey-violet in storm
    mr = maprange(z, -0.02, 0.58, 0.0, 0.55, "LINEAR")
    base = ramp5(mr, pal)
    if not night:
        base_cool = ramp5(mr, _STORM_RAMP)
        base = mixc(s_eff, base, base_cool)
        # soft warm sun-side glow low on the horizon (dusk side SW, frame-right in hero/pan)
        sd = node("ShaderNodeCombineXYZ")
        sv = _norm3((-0.70, -0.66, 0.05))
        sd.inputs["X"].default_value, sd.inputs["Y"].default_value, sd.inputs["Z"].default_value = sv
        dg = node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        L(nrm.outputs[0], dg.inputs[0])
        L(sd.outputs[0], dg.inputs[1])
        gl = math("MAXIMUM", dg.outputs["Value"], 0.0)
        glow = math("MULTIPLY", math("MULTIPLY", math("POWER", gl, 3.0),
                                     maprange(z, 0.04, 0.46, 1.0, 0.0)), 0.62, clamp=True)
        glow_col = mixc(s_eff, _hex("#ffc58c"), _hex("#c4c0ce"))
        base = mixc(glow, base, glow_col)

    # ---- cloud deck coordinates: ray-plane projection at two altitudes + slow drift
    zc = math("MAXIMUM", z, 0.02)
    u = math("DIVIDE", x, zc)
    v = math("DIVIDE", y, zc)
    t = v_time.outputs[0]
    dx = math("MULTIPLY", t, DRIFT[0])
    dy = math("MULTIPLY", t, DRIFT[1])

    def deck(h, sx, sy, warp_scale, warp_amt, detail, rough, dist, seed, sun_off):
        px = math("ADD", math("ADD", math("MULTIPLY", u, h), dx), seed)
        py = math("ADD", math("ADD", math("MULTIPLY", v, h), dy), seed * 0.37)
        wn = noise2(px, py, warp_scale, 2.0, 0.5)
        w = math("MULTIPLY", math("SUBTRACT", wn, 0.5), 2.0 * warp_amt)
        wx = math("ADD", px, math("MULTIPLY", w, 1.1))
        wy = math("ADD", py, math("MULTIPLY", w, 0.65))
        n = noise2(wx, wy, sx, detail, rough, dist, sy=sy)
        n_sun = noise2(math("ADD", wx, SUN_XY[0] * sun_off), math("ADD", wy, SUN_XY[1] * sun_off),
                       sx, 2.0, 0.5, sy=sy)
        return n, n_sun

    # higher broken cumulus deck (denser toward the top; storm lowers its base and thickens it)
    n_hi, ns_hi = deck(1.75, 1.25, 1.05, 0.50, 0.55, 5.0, 0.58, 0.18, 3.7, 0.28)
    edge_hi = math("SUBTRACT", math("SUBTRACT", 0.575, math("MULTIPLY", maprange(z, 0.06, 0.44, 0.0, 0.10), 1.0)),
                   math("MULTIPLY", s_eff, 0.16))
    band_lo = math("MULTIPLY_ADD", s_eff, -0.075, 0.10)
    band_hi = math("MULTIPLY_ADD", s_eff, -0.10, 0.23)
    d_hi = math("MULTIPLY", maprange(n_hi, edge_hi, math("ADD", edge_hi, 0.15), 0.0, 1.0),
                maprange(z, band_lo, band_hi, 0.0, 1.0))

    # low stretched cloud shelf hugging the horizon (leaves a rose/blue gap above it before the deck)
    n_sh, ns_sh = deck(0.85, 0.55, 1.45, 0.60, 0.40, 4.0, 0.55, 0.10, 11.3, 0.18)
    edge_sh = math("SUBTRACT", 0.55, math("MULTIPLY", s_eff, 0.11))
    d_shelf = math("MULTIPLY", maprange(n_sh, edge_sh, math("ADD", edge_sh, 0.14), 0.0, 1.0),
                   math("MULTIPLY", maprange(z, 0.012, 0.040, 0.0, 1.0),
                        maprange(z, math("MULTIPLY_ADD", s_eff, 0.06, 0.075),
                                 math("MULTIPLY_ADD", s_eff, 0.16, 0.125), 1.0, 0.0)))
    cloud_mask = math("MAXIMUM", d_shelf, d_hi)

    # ---- night stars (only night look; hidden behind clouds, faded in storm)
    if night:
        zd = math("MAXIMUM", math("ADD", z, 0.12), 0.02)
        dome = comb(math("DIVIDE", x, zd), math("DIVIDE", y, zd))
        vor = node("ShaderNodeTexVoronoi", voronoi_dimensions="2D")
        L(dome, vor.inputs["Vector"])
        vor.inputs["Scale"].default_value = 2.6
        vor.inputs["Randomness"].default_value = 0.85
        cs = node("ShaderNodeSeparateColor")
        L(vor.outputs["Color"], cs.inputs[0])
        star = math("MULTIPLY", math("LESS_THAN", vor.outputs["Distance"], 0.032),
                    math("GREATER_THAN", cs.outputs[0], 0.80))
        star = math("MULTIPLY", star, math("GREATER_THAN", z, 0.05))
        star = math("MULTIPLY", star, math("SUBTRACT", 1.0, cloud_mask, clamp=True))
        star = math("MULTIPLY", star, math("MULTIPLY_ADD", s_eff, -0.7, 1.0), clamp=True)
        base = mixc(star, base, _hex("#cfd8ff"))

    # ---- cloud shading: directional sun sample + crest/body + sun-side warm rim
    sd2 = node("ShaderNodeCombineXYZ")
    sv2 = _norm3((SUN_XY[0], SUN_XY[1], 0.14))
    sd2.inputs["X"].default_value, sd2.inputs["Y"].default_value, sd2.inputs["Z"].default_value = sv2
    dg2 = node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    L(nrm.outputs[0], dg2.inputs[0])
    L(sd2.outputs[0], dg2.inputs[1])
    sunside = math("MAXIMUM", dg2.outputs["Value"], 0.0, clamp=True)

    def shade(n, ns, edge):
        lit = math("ADD", math("MULTIPLY", math("SUBTRACT", n, ns), 4.5), 0.5, clamp=True)
        core = maprange(n, math("ADD", edge, 0.04), math("ADD", edge, 0.30), 0.0, 1.0)
        # thin lit edges + sun-facing side glow warm; dense bodies fall to cool purple shadow
        f = math("ADD", math("MULTIPLY", lit, math("MULTIPLY_ADD", core, -0.45, 1.0)),
                 math("MULTIPLY", sunside, 0.22), clamp=True)
        sh_d, mid_d, li_d, su_d = ccols
        sh_s, mid_s, li_s, su_s = _STORM_CLOUD
        col = mixc(s_eff, mixc(s_eff, _hex(sh_d), _hex(sh_s)), mixc(s_eff, _hex(mid_d), _hex(mid_s)))
        hi = mixc(s_eff, _hex(li_d), _hex(li_s))
        col = mixc(math("POWER", f, 1.35), col, hi)
        su = mixc(s_eff, _hex(su_d), _hex(su_s))
        col = mixc(math("MULTIPLY", math("MULTIPLY", sunside, f), 0.45, clamp=True), col, su)
        return col, f

    col_shelf, f_shelf = shade(n_sh, ns_sh, edge_sh)
    col_hi, f_hi = shade(n_hi, ns_hi, edge_hi)
    nf = 0.55 if night else 1.0
    op_shelf = math("MULTIPLY_ADD", s_eff, 0.28, 0.64 * nf)
    op_hi = math("MULTIPLY_ADD", s_eff, 0.10, 0.86 * nf)
    col = mixc(math("MULTIPLY", d_shelf, op_shelf, clamp=True), base, col_shelf)
    col = mixc(math("MULTIPLY", d_hi, op_hi, clamp=True), col, col_hi)

    # lightning flash: lit cloud crests flash violet-white while bases stay dark (structure survives)
    f_cloud = math("ADD", math("MULTIPLY", d_hi, f_hi), math("MULTIPLY", d_shelf, f_shelf), clamp=True)
    fl_body = math("MULTIPLY", cloud_mask, math("MULTIPLY_ADD", math("POWER", f_cloud, 2.0), 0.60, 0.06))
    fl_w = math("MULTIPLY", flash, math("ADD", fl_body, 0.02), clamp=True)
    col = mixc(fl_w, col, _hex(_FLASH_COL))
    L(col, bg.inputs["Color"])

    # ---- rest values + tick (world shader values, camera/lighting bg strength, sun energy)
    cam_rest = float(bg.inputs["Strength"].default_value)
    light_rest = float(light_bg.inputs["Strength"].default_value) if light_bg is not None else None
    sun = bpy.data.objects.get("sun")
    if sun is None or sun.type != "LIGHT" or sun.data.type != "SUN":
        sun = next((o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN"), None)
    sun_rest = float(sun.data.energy) if sun is not None else None
    w["phewa_sky"] = True

    def tick(ts):
        st = sky_state(ts)
        v_storm.outputs[0].default_value = st["storm"]
        v_flash.outputs[0].default_value = st["flash"]
        v_time.outputs[0].default_value = st["time"]
        bg.inputs["Strength"].default_value = cam_rest * st["cam_factor"]
        if light_bg is not None and light_rest is not None:
            light_bg.inputs["Strength"].default_value = light_rest * st["light_factor"]
        if sun is not None and sun_rest is not None:
            sun.data.energy = sun_rest * st["sun_factor"]

    lifelib.register_tick(tick)
    tick(0.0)
    return w


def _norm3(v):
    n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / n, v[1] / n, v[2] / n)

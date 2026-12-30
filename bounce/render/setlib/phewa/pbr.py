"""phewa.pbr: procedural PBR polish for the Phewa town set + storm wetness tick.

Public API:
    upgrade_materials(lk, rng=None) -> info dict
        Scans bpy.data.materials (and rowboat* object materials / prop_role) and inserts small
        node chains into existing Principled graphs without breaking their current base-colour /
        roughness wiring. Never touches `town_lake` or `phewa_*` effect materials.

Role targets (see material_role):
    light   : window_warm / winlit / bulb_warm / lampglow / town_lamp / winnight -> subtle warm boost
    oak     : boat dark/trim/wood -> wet dark oak with object-space z gradient near the waterline + coat
    paint   : boat hull/stripe -> clearcoat + storm darkening/gloss
    brass   : boat metal fittings -> noise patina (verdigris tint + rougher/metal mask)
    iron    : dark desaturated boat fittings -> metallic + rust noise (when present)
    rope    : fibrous bump + sheen
    stone   : cavity darkening / edge lightening (Pointiness) + noise tonal breakup
    foliage : stronger green tonal variation + sheen
    shore   : wet sand/stone pebbles lower roughness at the waterline (object-space y gradient)

Storm adaptation:
    Every wet material owns ONE Value node named "PhewaWet" (plus 2 Math nodes per socket chain).
    `_tick(t)` only writes that value from `wetness(weather.storm_at(t))`; no graph is rebuilt.
    Default dusk (storm <= 0.30) gets a subtle wet polish; storm 1 darkens/glosses visibly.

Pure helpers (no bpy) are importable for tests: wetness, is_skipped, material_role,
prop_role_role, boat_color_role.
"""
import math

try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

try:
    from . import weather
except ImportError:
    import weather


# ------------------------------------------------------------------ pure helpers (tested)
LIGHT_TOKENS = ("window_warm", "winlit", "bulb_warm", "lampglow", "winnight", "town_lamp")
STONE_TOKENS = ("stone", "pave")
FOLIAGE_TOKENS = ("leaf", "moss", "grass", "willow", "pine", "reed", "lotus", "shrub", "flower")
SHORE_NAMES = ("town_wetsand", "town_sand")
SKIP_NAMES = ("town_lake", "town_shore_foam")

PROP_ROLE_MAP = {
    "metal": "brass", "rope": "rope",
    "dark": "oak", "wood": "oak", "trim": "oak",
    "hull": "paint", "stripe": "paint",
}

# proplib._rowboat palette -> material role
BOAT_COLORS = {
    "#9c7a38": "brass",
    "#c4ad86": "rope",
    "#472f1d": "oak", "#744e30": "oak", "#8a5a32": "oak", "#6b4423": "oak",
    "#2f6f8f": "paint", "#a5372c": "paint", "#d39a2c": "paint", "#2f4f8f": "paint",
    "#8e2f24": "paint", "#efe6d4": "paint",
}


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def wetness(storm):
    """Clamped monotonic storm wetness 0..0.85 (default dusk 0.18..0.35, full storm 0.73)."""
    s = clamp(float(storm))
    return clamp(0.18 + 0.55 * s, 0.0, 0.85)


def is_skipped(name):
    """True for materials pbr must never touch (water, effect materials)."""
    if not name:
        return True
    ln = str(name).lower()
    return ln in SKIP_NAMES or ln.startswith("phewa_")


def prop_role_role(prop_role):
    """Map a proplib object prop_role (rowboat parts) to a pbr role."""
    if not prop_role:
        return None
    return PROP_ROLE_MAP.get(str(prop_role).lower())


def boat_color_role(hexstr):
    """Classify a material base colour (hex) as a boat material role."""
    if not hexstr:
        return None
    h = str(hexstr).lower().lstrip("#")
    if len(h) != 6:
        return None
    key = "#" + h
    if key in BOAT_COLORS:
        return BOAT_COLORS[key]
    try:
        r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    except ValueError:
        return None
    mx, mn = max(r, g, b), min(r, g, b)
    sat = (mx - mn) / mx if mx > 0.0 else 0.0
    if sat < 0.22:
        return "iron" if mx < 0.30 else None
    if r >= g >= b:
        if (r - b) > 0.15 and (g - b) > 0.04 and sat > 0.25 and mx < 0.72 and (r - g) < 0.22:
            return "brass"
        if mx < 0.62:
            return "oak"
    return "paint"


def material_role(name, prop_role=None, color_hex=None):
    """Choose the pbr upgrade role for a material (None = leave untouched)."""
    if is_skipped(name):
        return None
    ln = str(name).lower()
    if prop_role:
        r = prop_role_role(prop_role)
        if r:
            return r
        if str(prop_role).lower() in ("cloth", "skin"):
            return None
    if color_hex:
        r = boat_color_role(color_hex)
        if r:
            return r
    for tok in LIGHT_TOKENS:
        if tok in ln:
            return "light"
    if ln in SHORE_NAMES or "wetsand" in ln:
        return "shore"
    for tok in FOLIAGE_TOKENS:
        if tok in ln:
            return "foliage"
    for tok in STONE_TOKENS:
        if tok in ln:
            return "stone"
    return None


# ------------------------------------------------------------------ node helpers
def _bsdf(nt):
    return next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _sock(bsdf, *names):
    for nm in names:
        try:
            return bsdf.inputs[nm]
        except KeyError:
            continue
    return None


def _in_link(nt, sock):
    return sock.links[0].from_socket if sock.is_linked else None


def _feed(nt, sock, src_or_val):
    for l in list(sock.links):
        nt.links.remove(l)
    if isinstance(src_or_val, (int, float)):
        sock.default_value = float(src_or_val)
    elif isinstance(src_or_val, (tuple, list)):
        if len(src_or_val) == 3 and hasattr(sock.default_value, "__len__"):
            sock.default_value = (src_or_val[0], src_or_val[1], src_or_val[2], 1.0)
        else:
            sock.default_value = tuple(src_or_val)
    else:
        nt.links.new(src_or_val, sock)


def _value(nt, name, val):
    n = nt.nodes.new("ShaderNodeValue")
    n.name = name
    n.label = name
    n.outputs[0].default_value = float(val)
    return n


def _math(nt, op, a=None, b=None, c=None, clamp_=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp_
    for idx, val in ((0, a), (1, b), (2, c)):
        if val is None:
            continue
        if isinstance(val, (int, float)):
            n.inputs[idx].default_value = float(val)
        else:
            nt.links.new(val, n.inputs[idx])
    return n.outputs[0]


def _mrange(nt, val, fmin, fmax, tmin, tmax):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.clamp = True
    if isinstance(val, (int, float)):
        n.inputs["Value"].default_value = float(val)
    else:
        nt.links.new(val, n.inputs["Value"])
    n.inputs["From Min"].default_value = fmin
    n.inputs["From Max"].default_value = fmax
    n.inputs["To Min"].default_value = tmin
    n.inputs["To Max"].default_value = tmax
    return n.outputs["Result"]


def _noise(nt, scale, detail=3.0, rough=0.55, distortion=0.0):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    nz.inputs["Roughness"].default_value = rough
    try:
        nz.inputs["Distortion"].default_value = distortion
    except KeyError:
        pass
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    return nz.outputs["Fac"]


def _obj_sep(nt):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    return sep


def _mul_add(nt, a_sock, mul, add):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = "MULTIPLY_ADD"
    n.use_clamp = True
    if isinstance(a_sock, (int, float)):
        n.inputs[0].default_value = float(a_sock)
    else:
        nt.links.new(a_sock, n.inputs[0])
    n.inputs[1].default_value = mul
    n.inputs[2].default_value = add
    return n.outputs[0]


def _insert_rough_mul(nt, bsdf, factor_src):
    """Roughness = old_roughness * factor_src (inserted after any linked roughness map)."""
    rs = _sock(bsdf, "Roughness")
    if rs is None:
        return
    old = _in_link(nt, rs)
    old_v = float(rs.default_value) if old is None else None
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = "MULTIPLY"
    m.use_clamp = True
    if old is not None:
        nt.links.new(old, m.inputs[0])
    else:
        m.inputs[0].default_value = old_v
    nt.links.new(factor_src, m.inputs[1])
    _feed(nt, rs, m.outputs[0])


def _base_hue(nt, bsdf, value_src=None, value=1.0, sat=1.0, color_src=None, color_const=None):
    """Wrap Base Color in a Hue/Saturation node (Value = darken/lighten, Saturation = tint strength)."""
    sock = _sock(bsdf, "Base Color")
    if sock is None:
        return
    old = _in_link(nt, sock)
    hs = nt.nodes.new("ShaderNodeHueSaturation")
    hs.inputs["Fac"].default_value = 1.0
    hs.inputs["Saturation"].default_value = sat
    if value_src is not None:
        nt.links.new(value_src, hs.inputs["Value"])
    else:
        hs.inputs["Value"].default_value = value
    if color_src is not None:
        nt.links.new(color_src, hs.inputs["Color"])
    elif old is not None:
        nt.links.new(old, hs.inputs["Color"])
    elif color_const is not None:
        hs.inputs["Color"].default_value = tuple(color_const)
    else:
        hs.inputs["Color"].default_value = tuple(sock.default_value)
    _feed(nt, sock, hs.outputs["Color"])


def _try_set(bsdf, value, *names):
    for nm in names:
        try:
            s = bsdf.inputs[nm]
        except KeyError:
            continue
        if not s.is_linked:
            s.default_value = value
        return True
    return False


def _hex_linear(hexstr):
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        v = int(h[i:i + 2], 16) / 255.0
        out.append((v + 0.055) / 1.055 ** 1 if False else (((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92))
    return (out[0], out[1], out[2], 1.0)


def _base_rgb(m, bsdf, nt=None):
    if bsdf is not None:
        sock = _sock(bsdf, "Base Color")
        if sock is not None:
            if not sock.is_linked:
                return tuple(sock.default_value)[:3]
            fn = sock.links[0].from_node
            if fn.type == "VALTORGB" and len(fn.color_ramp.elements) > 1:
                return tuple(fn.color_ramp.elements[1].color)[:3]
    try:
        return tuple(m.diffuse_color)[:3]
    except Exception:
        return (0.5, 0.5, 0.5)


def _rgb_hex(rgb):
    def srgb(v):
        v = clamp(float(v))
        return 12.92 * v if v <= 0.0031308 else 1.055 * (v ** (1.0 / 2.4)) - 0.055
    r, g, b = (int(round(srgb(c) * 255.0)) for c in rgb[:3])
    return "#%02x%02x%02x" % (r, g, b)


# ------------------------------------------------------------------ role upgrades
def _upgrade_light(nt, bsdf):
    if bsdf is not None:
        s = _sock(bsdf, "Emission Strength")
        if s is not None and not s.is_linked:
            s.default_value = float(s.default_value) * 1.14
            return True
        return False
    em = next((n for n in nt.nodes if n.type == "EMISSION"), None)
    if em is not None:
        st = em.inputs.get("Strength")
        if st is not None and not st.is_linked:
            st.default_value = float(st.default_value) * 1.08
            return True
    return False


def _upgrade_standard(nt, bsdf, wet, k_rough, k_dark, sat=1.0, sheen=0.0):
    wet_rough = _mul_add(nt, wet, -k_rough, 1.0)
    _insert_rough_mul(nt, bsdf, wet_rough)
    wet_dark = _mul_add(nt, wet, -k_dark, 1.0)
    _base_hue(nt, bsdf, value_src=wet_dark, sat=sat)
    if sheen > 0.0:
        _try_set(bsdf, sheen, "Sheen Weight")
        _try_set(bsdf, 0.5, "Sheen Roughness")
        _try_set(bsdf, (0.80, 0.92, 0.72, 1.0), "Sheen Tint")


def _upgrade_oak(nt, bsdf, wet):
    sep = _obj_sep(nt)
    zgrad = _mrange(nt, sep.outputs[2], 0.02, 0.60, 1.0, 0.0)   # 1 at waterline -> 0 on deck
    local = _math(nt, "MAXIMUM", zgrad, wet, clamp_=True)
    _insert_rough_mul(nt, bsdf, _mul_add(nt, local, -0.55, 1.0))
    _base_hue(nt, bsdf, value_src=_mul_add(nt, local, -0.20, 1.0))
    coat = _sock(bsdf, "Coat Weight", "Clearcoat")
    if coat is not None:
        add = _mul_add(nt, local, 0.55, 0.0)
        old = _in_link(nt, coat)
        if old is not None:
            add = _math(nt, "ADD", old, add, clamp_=True)
        _feed(nt, coat, add)
        _try_set(bsdf, 0.10, "Coat Roughness", "Clearcoat Roughness")


def _upgrade_paint(nt, bsdf, wet):
    _insert_rough_mul(nt, bsdf, _mul_add(nt, wet, -0.30, 1.0))
    _base_hue(nt, bsdf, value_src=_mul_add(nt, wet, -0.10, 1.0))
    coat = _sock(bsdf, "Coat Weight", "Clearcoat")
    if coat is not None:
        old_src = _in_link(nt, coat)
        old_v = 0.0 if old_src is not None else float(coat.default_value)
        add = _mul_add(nt, wet, 0.35, old_v)
        if old_src is not None:
            add = _math(nt, "ADD", old_src, add, clamp_=True)
        _feed(nt, coat, add)


def _upgrade_rope(nt, bsdf, wet):
    fac = _noise(nt, 34.0, detail=2.0, rough=0.6)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.018
    nt.links.new(fac, bump.inputs["Height"])
    normal = _sock(bsdf, "Normal")
    if normal is not None and not normal.is_linked:
        _feed(nt, normal, bump.outputs["Normal"])
    _insert_rough_mul(nt, bsdf, _mul_add(nt, wet, -0.32, 1.0))
    _base_hue(nt, bsdf, value_src=_mul_add(nt, wet, -0.14, 1.0))
    _try_set(bsdf, 0.16, "Sheen Weight")
    _try_set(bsdf, 0.6, "Sheen Roughness")
    _try_set(bsdf, (0.82, 0.76, 0.62, 1.0), "Sheen Tint")


def _upgrade_brass(nt, bsdf, wet):
    nz = _noise(nt, 5.5, detail=3.0, rough=0.65, distortion=0.6)
    pat = _mrange(nt, nz, 0.46, 0.68, 0.0, 1.0)
    patfac = _math(nt, "MULTIPLY", pat, 0.45, clamp_=True)
    base = _sock(bsdf, "Base Color")
    old = _in_link(nt, base) if base is not None else None
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MIX"
    nt.links.new(patfac, mix.inputs[0])
    if old is not None:
        nt.links.new(old, mix.inputs[6])
    elif base is not None:
        mix.inputs[6].default_value = tuple(base.default_value)
    mix.inputs[7].default_value = _hex_linear("#4f7a63")
    wet_dark = _mul_add(nt, wet, -0.12, 1.0)
    _base_hue(nt, bsdf, value_src=wet_dark, color_src=mix.outputs[2])
    rs = _sock(bsdf, "Roughness")
    if rs is not None:
        r_old = _in_link(nt, rs)
        r_add = _math(nt, "ADD", r_old if r_old is not None else float(rs.default_value),
                      _math(nt, "MULTIPLY", pat, 0.32), clamp_=True)
        _feed(nt, rs, _math(nt, "MULTIPLY", r_add, _mul_add(nt, wet, -0.22, 1.0), clamp_=True))
    ms = _sock(bsdf, "Metallic")
    if ms is not None and not ms.is_linked:
        _feed(nt, ms, _math(nt, "SUBTRACT", float(ms.default_value),
                            _math(nt, "MULTIPLY", pat, 0.35), clamp_=True))


def _upgrade_iron(nt, bsdf, wet):
    nz = _noise(nt, 9.0, detail=4.0, rough=0.6)
    rust = _mrange(nt, nz, 0.48, 0.70, 0.0, 1.0)
    base = _sock(bsdf, "Base Color")
    old = _in_link(nt, base) if base is not None else None
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MIX"
    nt.links.new(_math(nt, "MULTIPLY", rust, 0.55, clamp_=True), mix.inputs[0])
    if old is not None:
        nt.links.new(old, mix.inputs[6])
    elif base is not None:
        mix.inputs[6].default_value = tuple(base.default_value)
    mix.inputs[7].default_value = _hex_linear("#7a4526")
    _base_hue(nt, bsdf, value_src=_mul_add(nt, wet, -0.12, 1.0), color_src=mix.outputs[2])
    rs = _sock(bsdf, "Roughness")
    if rs is not None:
        r_old = _in_link(nt, rs)
        r_add = _math(nt, "ADD", r_old if r_old is not None else float(rs.default_value),
                      _math(nt, "MULTIPLY", rust, 0.35), clamp_=True)
        _feed(nt, rs, _math(nt, "MULTIPLY", r_add, _mul_add(nt, wet, -0.25, 1.0), clamp_=True))
    ms = _sock(bsdf, "Metallic")
    if ms is not None and not ms.is_linked:
        ms.default_value = max(0.85, float(ms.default_value))


def _upgrade_stone(nt, bsdf, wet):
    cav = None
    try:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        pt = geo.outputs["Pointiness"]
        cav = _mrange(nt, pt, 0.40, 0.60, 0.80, 1.20)     # dark cavities, light edges (Constant 1.0 in EEVEE)
    except (KeyError, AttributeError):
        cav = None
    nvar = _mrange(nt, _noise(nt, 1.1, detail=3.0, rough=0.55), 0.30, 0.70, 0.90, 1.08)
    base_val = _math(nt, "MULTIPLY", cav, nvar, clamp_=True) if cav is not None else nvar
    val = _math(nt, "MULTIPLY", base_val, _mul_add(nt, wet, -0.10, 1.0), clamp_=True)
    _base_hue(nt, bsdf, value_src=val, sat=1.0)
    _insert_rough_mul(nt, bsdf, _mul_add(nt, wet, -0.32, 1.0))


def _upgrade_foliage(nt, bsdf, wet):
    nvar = _mrange(nt, _noise(nt, 1.5, detail=3.0, rough=0.55), 0.28, 0.72, 0.80, 1.20)
    val = _math(nt, "MULTIPLY", nvar, _mul_add(nt, wet, -0.08, 1.0), clamp_=True)
    _base_hue(nt, bsdf, value_src=val, sat=1.12)
    _insert_rough_mul(nt, bsdf, _mul_add(nt, wet, -0.25, 1.0))
    _try_set(bsdf, 0.22, "Sheen Weight")
    _try_set(bsdf, 0.5, "Sheen Roughness")
    _try_set(bsdf, (0.62, 0.82, 0.55, 1.0), "Sheen Tint")


def _upgrade_shore(nt, bsdf, wet):
    sep = _obj_sep(nt)
    ygrad = _mrange(nt, sep.outputs[1], -13.2, -10.2, 1.0, 0.0)   # 1 at the shore -> 0 inland
    local = _math(nt, "MAXIMUM", ygrad, wet, clamp_=True)
    _insert_rough_mul(nt, bsdf, _mul_add(nt, local, -0.55, 1.0))
    _base_hue(nt, bsdf, value_src=_mul_add(nt, local, -0.12, 1.0), sat=1.0)


def _upgrade_material(m, role, storm0):
    nt = m.node_tree
    bsdf = _bsdf(nt)
    if role == "light":
        return _upgrade_light(nt, bsdf)
    if bsdf is None:
        return False
    if role in ("oak", "paint", "rope", "brass", "iron", "stone", "foliage", "shore"):
        wet_node = _value(nt, "PhewaWet", wetness(storm0))
        wet = wet_node.outputs[0]
    else:
        return False
    if role == "oak":
        _upgrade_oak(nt, bsdf, wet)
    elif role == "paint":
        _upgrade_paint(nt, bsdf, wet)
    elif role == "rope":
        _upgrade_rope(nt, bsdf, wet)
    elif role == "brass":
        _upgrade_brass(nt, bsdf, wet)
    elif role == "iron":
        _upgrade_iron(nt, bsdf, wet)
    elif role == "stone":
        _upgrade_stone(nt, bsdf, wet)
    elif role == "foliage":
        _upgrade_foliage(nt, bsdf, wet)
    elif role == "shore":
        _upgrade_shore(nt, bsdf, wet)
    return True


# ------------------------------------------------------------------ shared tick
_WET_NODES = []


def _tick(t):
    if not _WET_NODES:
        return
    w = wetness(weather.storm_at(t))
    for node in _WET_NODES:
        try:
            node.outputs[0].default_value = w
        except ReferenceError:
            pass


def upgrade_materials(lk, rng=None):
    """Insert procedural PBR polish into the set materials and register the storm-wetness tick."""
    if bpy is None:
        raise RuntimeError("phewa.pbr.upgrade_materials needs Blender's bpy")
    import lifelib
    info = {"materials": {}, "roles": {}, "errors": [], "wet_nodes": 0, "skipped": []}
    try:
        storm0 = weather.storm_at(0.0)
    except Exception:
        storm0 = 0.0
    # materials used by rowboat parts carry prop_role (hull / trim / dark / metal / rope / stripe ...)
    boat_roles = {}
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        root = ob
        while root.parent is not None:
            root = root.parent
        if "rowboat" not in ob.name.lower() and "rowboat" not in root.name.lower():
            continue
        pr = ob.get("prop_role")
        if not pr:
            continue
        for slot in ob.material_slots:
            mm = slot.material
            if mm is not None and mm.name not in boat_roles:
                boat_roles[mm.name] = pr
    for m in list(bpy.data.materials):
        try:
            if m.get("phewa_pbr"):
                continue
            if not m.use_nodes or m.node_tree is None:
                continue
            if is_skipped(m.name):
                info["skipped"].append(m.name)
                continue
            if m.users == 0 and m.name not in boat_roles:
                continue
            pr = boat_roles.get(m.name)
            role = material_role(m.name, pr)
            if role is None and pr is not None:
                bsdf = _bsdf(m.node_tree)
                role = material_role(m.name, None, _rgb_hex(_base_rgb(m, bsdf)))
            if role is None:
                continue
            if not _upgrade_material(m, role, storm0):
                continue
            m["phewa_pbr"] = role
            info["materials"][m.name] = role
            info["roles"][role] = info["roles"].get(role, 0) + 1
        except Exception as exc:       # keep the town build alive if one odd material fails
            info["errors"].append((m.name, repr(exc)))
    # rebuild wet-value registry from all upgraded materials (robust across repeated builds)
    _WET_NODES.clear()
    for m in bpy.data.materials:
        try:
            if m.get("phewa_pbr") and m.node_tree is not None:
                n = m.node_tree.nodes.get("PhewaWet")
                if n is not None:
                    _WET_NODES.append(n)
        except Exception:
            pass
    info["wet_nodes"] = len(_WET_NODES)
    lifelib.register_tick(_tick)
    _tick(0.0)
    return info

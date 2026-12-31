"""phewa.mountain_finish: snowy surface finish for the Himalayan range materials (ITEM M8).

Pure helpers (importable without bpy):
    mountain_target(name) -> bool
        True for `him_dem`, `him_range_far` and `him_far_range_*` (never hills/forest/cloud/fog).
    rim_factor(fresnel, power=2.4, strength=0.22) -> float
        Monotonic grazing-angle rim weight in [0, strength] (strength capped at RIM_MAX 0.35).
    glint_roughness(base_rough, amount=0.12, floor=0.28) -> float
        Slightly glossier roughness for snow sheen, clamped [floor, 0.95].
    shadow_fill(lit, cool=(0.78, 0.84, 1.0), amount=0.18) -> (r, g, b)
        Multiplicative cool fill tint: (1,1,1) when lit, cool tint in full shadow.

Blender:
    apply(lk=None) -> {"materials": n, "nodes": n}
        Raises RuntimeError if bpy is unavailable. For each used target material that has a
        Principled BSDF and is not already tagged `craft_finish`, adds an 8-node chain:
          * warm pale-gold (#ffd8b0) grazing rim: LayerWeight Facing -> Math POWER (2.4)
            -> Math MULTIPLY (0.22) -> Mix ADD (gold) into Emission Color (existing emission link
            preserved/wrapped, Emission Strength untouched), and
          * cool shadow fill: Geometry Normal -> Separate XYZ Z -> MapRange -> Mix MULTIPLY into
            Base Color (existing Base Color link preserved/wrapped).
        Unlinked Roughness is lowered once via glint_roughness (constant, 0 nodes); linked
        Roughness is left alone. Sets m["craft_finish"] = True. Idempotent.
"""
try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

TARGET_EXACT = ("him_dem", "him_range_far")
TARGET_PREFIX = "him_far_range_"
SKIP_TOKENS = ("hill", "forest", "cloud", "fog", "sky", "lake", "water")

RIM_POWER = 2.4
RIM_STRENGTH = 0.22
RIM_MAX = 0.35
RIM_COLOR = "#ffd8b0"          # warm pale gold
GLINT_AMOUNT = 0.12
GLINT_FLOOR = 0.28
GLINT_MAX = 0.95
COOL_FILL = (0.78, 0.84, 1.0)
SHADOW_AMOUNT = 0.18
MAX_NODES = 10


def _clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def mountain_target(name):
    """True when `name` is a snowy mountain material this module may finish."""
    if not name:
        return False
    ln = str(name).strip().lower()
    if not ln:
        return False
    if any(tok in ln for tok in SKIP_TOKENS):
        return False
    return ln in TARGET_EXACT or ln.startswith(TARGET_PREFIX)


def rim_factor(fresnel, power=RIM_POWER, strength=RIM_STRENGTH):
    """Bounded monotonic grazing rim weight in [0, min(strength, RIM_MAX)]."""
    f = _clamp(float(fresnel))
    p = max(float(power), 1e-3)
    s = _clamp(float(strength), 0.0, RIM_MAX)
    if s <= 0.0:
        return 0.0
    return s * (f ** p)


def glint_roughness(base_rough, amount=GLINT_AMOUNT, floor=GLINT_FLOOR):
    """Glossier snow roughness: base * (1 - amount), clamped [floor, 0.95]."""
    b = _clamp(float(base_rough))
    a = _clamp(float(amount), 0.0, 0.5)
    fl = _clamp(float(floor), 0.0, GLINT_MAX)
    r = b * (1.0 - a)
    return _clamp(r, fl, GLINT_MAX)


def shadow_fill(lit, cool=COOL_FILL, amount=SHADOW_AMOUNT):
    """Cool multiplicative fill tint: white on lit faces, cool-tinted on shadow faces."""
    lt = _clamp(float(lit))
    a = _clamp(float(amount))
    shadow = 1.0 - lt
    return tuple(1.0 - a * shadow * (1.0 - _clamp(float(c))) for c in cool)


def _hex_lin(h):
    s = str(h).strip().lstrip("#")
    rgb = [int(s[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in rgb]
    return (lin[0], lin[1], lin[2], 1.0)


def _sock(bsdf, *names):
    for nm in names:
        try:
            return bsdf.inputs[nm]
        except (KeyError, TypeError):
            continue
    return None


def _bsdf(nt):
    return next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _math(nt, op, a, b=None, clamp_=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp_
    for idx, val in ((0, a), (1, b)):
        if val is None:
            continue
        if isinstance(val, (int, float)):
            n.inputs[idx].default_value = float(val)
        else:
            nt.links.new(val, n.inputs[idx])
    return n.outputs[0]


def _replace_with_old(nt, sock):
    """Detach sock and return (is_linked_source, source_socket_or_default_value)."""
    if sock.is_linked:
        src = sock.links[0].from_socket
        for lk in list(sock.links):
            nt.links.remove(lk)
        return True, src
    return False, sock.default_value


def _feed_color(nt, mix_sock, linked, old):
    if linked:
        nt.links.new(old, mix_sock)
    else:
        if isinstance(old, (int, float)):
            old = (float(old), float(old), float(old), 1.0)
        old = tuple(old)
        mix_sock.default_value = old if len(old) == 4 else (old[0], old[1], old[2], 1.0)


def _finish_material(nt, bsdf):
    # (a) warm pale-gold grazing rim added into Emission Color (keeps existing emission link)
    em_col = _sock(bsdf, "Emission Color", "Emission")
    em_str = _sock(bsdf, "Emission Strength")
    if em_col is not None and em_str is not None:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.5
        facing = lw.outputs["Facing"] if "Facing" in lw.outputs else lw.outputs[1]
        pw = _math(nt, "POWER", facing, RIM_POWER, clamp_=True)
        rim = _math(nt, "MULTIPLY", pw, RIM_STRENGTH, clamp_=True)
        linked, old = _replace_with_old(nt, em_col)
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "ADD"
        nt.links.new(rim, mx.inputs[0])
        _feed_color(nt, mx.inputs[6], linked, old)
        mx.inputs[7].default_value = _hex_lin(RIM_COLOR)
        nt.links.new(mx.outputs[2], em_col)

    # (b) subtle snow sheen: lower unlinked default roughness only (linked roughness untouched)
    rough = _sock(bsdf, "Roughness")
    if rough is not None and not rough.is_linked:
        rough.default_value = glint_roughness(rough.default_value, GLINT_AMOUNT, GLINT_FLOOR)

    # (c) cool fill on shadow faces multiplied into Base Color (keeps existing Base Color link)
    base = _sock(bsdf, "Base Color")
    if base is not None:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Normal"], sep.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value = 0.15
        mr.inputs["From Max"].default_value = 0.75
        mr.inputs["To Min"].default_value = 1.0
        mr.inputs["To Max"].default_value = 0.0
        linked, old = _replace_with_old(nt, base)
        tint = shadow_fill(0.0, COOL_FILL, SHADOW_AMOUNT)
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        nt.links.new(mr.outputs["Result"] if "Result" in mr.outputs else mr.outputs[0], mx.inputs[0])
        _feed_color(nt, mx.inputs[6], linked, old)
        mx.inputs[7].default_value = (tint[0], tint[1], tint[2], 1.0)
        nt.links.new(mx.outputs[2], base)


def apply(lk=None):
    """Apply snowy rim/glint/cool-shadow finish to target mountain materials (idempotent)."""
    if bpy is None:
        raise RuntimeError("phewa.mountain_finish.apply needs Blender's bpy")
    stats = {"materials": 0, "nodes": 0}
    for m in list(bpy.data.materials):
        if not mountain_target(getattr(m, "name", "")):
            continue
        if getattr(m, "users", 0) <= 0:
            continue
        if not getattr(m, "use_nodes", False) or getattr(m, "node_tree", None) is None:
            continue
        try:
            if m.get("craft_finish"):
                continue
        except Exception:
            pass
        nt = m.node_tree
        bsdf = _bsdf(nt)
        if bsdf is None:
            continue
        before = len(nt.nodes)
        _finish_material(nt, bsdf)
        m["craft_finish"] = True
        stats["materials"] += 1
        stats["nodes"] += len(nt.nodes) - before
    return stats

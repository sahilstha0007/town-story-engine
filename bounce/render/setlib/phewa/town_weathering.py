"""phewa.town_weathering: cheap procedural weathering for walls/roofs + ground stain decals.

Keeps the base `box_tex_mat` grime untouched and layers a second, subtle pass on top of the
pbr upgrade:
    apply(lk=None)               -> {"materials": n, "nodes": n}   (Blender only)
    build_decals(rng=None, lk=None) -> {"decals": n, "materials": n} (Blender only)
Pure helpers (no bpy) importable for tests:
    weather_strength(name) -> float in [0, 1] | None
    decal_layout(seed=0)   -> list of flat ground stain dicts
"""
import math
import random

try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

try:
    from . import pbr
except ImportError:
    import pbr


SHORE_Y = -12.0
DECAL_LIFT = 0.014
DECAL_KINDS = ("damp", "oil", "moss", "dust")
DECAL_ALPHA = {"damp": 0.52, "oil": 0.46, "moss": 0.50, "dust": 0.40}
DECAL_STYLE = {                    # (base colour, Principled roughness)
    "damp": ("#2e2b22", 0.75),
    "oil": ("#141312", 0.25),
    "moss": ("#35401f", 0.90),
    "dust": ("#4a3d2e", 0.90),
}

# promenade/road/footpath/bazaar rects match townplan; lanes are per-centre strips.
SURFACES = {
    "promenade": {"z": 0.040, "quad_z": 0.040 + DECAL_LIFT, "rect": (-150.0, -11.4, 150.0, -6.0)},
    "road": {"z": 0.045, "quad_z": 0.045 + DECAL_LIFT, "rect": (-180.0, -6.0, 180.0, 1.0)},
    "footpath": {"z": 0.042, "quad_z": 0.042 + DECAL_LIFT, "rect": (-180.0, 1.0, 180.0, 4.0)},
    "bazaar": {"z": 0.043, "quad_z": 0.043 + DECAL_LIFT, "rect": (-180.0, 61.0, 180.0, 69.0)},
    "lanes": {"z": 0.038, "quad_z": 0.038 + DECAL_LIFT,
              "centers": (-110.0, -55.0, 0.0, 55.0, 110.0), "half_width": 3.3, "y0": 4.0, "y1": 140.0},
}


# ------------------------------------------------------------------ pure helpers
_SKIP_EXACT = {"town_sand", "town_wetsand", "town_grass", "town_puddle", "town_trunk",
               "town_leaf", "town_leaf2", "town_hill"}
_SKIP_TOKENS = (
    "glint", "leaf", "leaves", "pine", "grass", "moss", "reed", "lotus", "willow", "shrub",
    "flower", "foliage", "water", "foam", "lake", "window", "winlit", "winnight", "win",
    "lamp", "glow", "steam", "population", "sign", "poster", "post", "glass",
    "sky", "cloud", "bird", "falcon", "paraglider", "flag", "cloth", "boat", "hull", "sail",
    "rope", "gold", "bark", "trunk", "wetsand", "shore", "puddle", "person", "people",
    "tourist", "skin", "hair", "eye", "mountain", "hill", "ridge", "snow",
)
_GROUND_TOKENS = (
    "road", "pave", "asphalt", "concrete", "kerb", "curb", "drain", "tactile", "paintline",
    "ground", "floor", "lane", "prom", "foot", "bazaar", "cobble",
)
_WOOD_TOKENS = ("wood", "timber", "plank")
_METAL_TOKENS = ("tin", "metal", "iron", "steel")
_ROOF_TOKENS = ("roof", "tile", "slate", "terracotta", "shingle")
_PLASTER_TOKENS = ("plaster", "stucco", "white", "ochre", "teal", "rose")

# material name -> class; ground/road/pave are low-strength damp/oil targets.
_CLASS_STRENGTH = {
    "ground": 0.35,
    "brick": 0.90,
    "stone": 0.85,
    "plaster": 0.78,
    "wood": 0.72,
    "metal": 0.62,
    "roof": 0.68,
    "rust": 0.70,
}


def _weather_class(name):
    if not name:
        return None
    if pbr.is_skipped(name):
        return None
    ln = str(name).lower()
    if ln in _SKIP_EXACT or any(tok in ln for tok in _SKIP_TOKENS):
        return None
    if any(tok in ln for tok in _GROUND_TOKENS):
        return "ground"
    if any(tok in ln for tok in _WOOD_TOKENS) or "dark" in ln:
        return "wood"
    if any(tok in ln for tok in _METAL_TOKENS):
        return "metal"
    if any(tok in ln for tok in _ROOF_TOKENS):
        return "roof"
    if "brick" in ln:
        return "brick"
    if "stone" in ln:
        return "stone"
    if any(tok in ln for tok in _PLASTER_TOKENS):
        return "plaster"
    if "rust" in ln or "damp" in ln:
        return "rust"
    return None


def weather_strength(name):
    """Deterministic weathering strength 0..1 for a material name, or None if not a target."""
    cls = _weather_class(name)
    if cls is None:
        return None
    return _CLASS_STRENGTH[cls]


def _is_flat_ground_material(name):
    """Ground planes that share a wall-ish material name (town_stone is the bazaar floor here)."""
    cls = _weather_class(name)
    if cls == "ground":
        return True
    return str(name).lower() in ("town_stone",)


def _r(v, nd=4):
    return round(float(v), nd)


def decal_layout(seed=0):
    """10-14 deterministic flat ground stain/damp/oil/moss/dust patches on the paved surfaces.

    Each dict: x, y, z (surface plane z), rx, ry (half-extents in m), yaw (rad), kind, alpha.
    """
    rng = random.Random(int(seed))
    kinds = ["damp", "damp", "oil", "oil", "moss", "moss", "dust", "damp", "oil", "moss", "damp", "dust"]
    rng.shuffle(kinds)
    kit = iter(kinds)
    out = []

    def radii():
        return rng.uniform(0.35, 1.1), rng.uniform(0.35, 1.1)

    def emit(surface, x, y, rx, ry):
        kind = next(kit)
        out.append({
            "x": _r(x), "y": _r(y), "z": SURFACES[surface]["z"],
            "rx": _r(min(1.1, max(0.35, rx))), "ry": _r(min(1.1, max(0.35, ry))),
            "yaw": _r(rng.uniform(-math.pi, math.pi)),
            "kind": kind,
            "alpha": _r(min(0.95, max(0.05, DECAL_ALPHA[kind] * rng.uniform(0.85, 1.0)))),
        })

    # 3 promenade patches, kept clear of the ghat/jetty apron and waterline
    for i in range(3):
        rx, ry = radii()
        side = -1.0 if i % 2 == 0 else 1.0
        x = side * rng.uniform(28.0 + rx, 142.0 - rx)
        y = rng.uniform(-11.4 + ry, -6.0 - ry)
        emit("promenade", x, y, rx, ry)

    # 2 road patches, east/west of the ghat
    for i in range(2):
        rx, ry = radii()
        side = -1.0 if i == 0 else 1.0
        x = side * rng.uniform(25.0 + rx, 174.0 - rx)
        y = rng.uniform(-6.0 + ry, 1.0 - ry)
        emit("road", x, y, rx, ry)

    # 2 footpath patches, clear of the Harley bay
    for _ in range(2):
        rx, ry = radii()
        x = 0.0
        for _try in range(80):
            x = rng.uniform(-174.0 + rx, 174.0 - rx)
            if not (-79.0 - rx <= x <= -65.0 + rx):
                break
        y = rng.uniform(1.0 + ry, 4.0 - ry)
        emit("footpath", x, y, rx, ry)

    # 2 bazaar patches, kept out of the cross-lane strips
    for _ in range(2):
        rx, ry = radii()
        x = -25.0
        for _try in range(200):
            cand = rng.uniform(-174.0 + rx, 174.0 - rx)
            if all(abs(cand - cx) > 3.3 + rx for cx in SURFACES["lanes"]["centers"]):
                x = cand
                break
        y = rng.uniform(61.0 + ry, 69.0 - ry)
        emit("bazaar", x, y, rx, ry)

    # 3 lane patches on distinct cross lanes, stopping before the bazaar and hill
    for cx in rng.sample(list(SURFACES["lanes"]["centers"]), 3):
        rx, ry = radii()
        x = cx + rng.uniform(-(3.3 - rx), 3.3 - rx)
        if rng.random() < 0.5:
            y = rng.uniform(8.0 + ry, 58.0)
        else:
            y = rng.uniform(72.0 + ry, 135.0 - ry)
        emit("lanes", x, y, rx, ry)

    return out


# ------------------------------------------------------------------ Blender helpers
def _hex_linear(hexstr):
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        v = int(h[i:i + 2], 16) / 255.0
        out.append(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92)
    return (out[0], out[1], out[2], 1.0)


def _bsdf(nt):
    return next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)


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


def _maprange(nt, inp, fmin, fmax, tmin, tmax, smooth=False):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.clamp = True
    if smooth:
        try:
            n.interpolation_type = "SMOOTHSTEP"
        except Exception:
            pass
    if isinstance(inp, (int, float)):
        n.inputs["Value"].default_value = float(inp)
    else:
        nt.links.new(inp, n.inputs["Value"])
    n.inputs["From Min"].default_value = fmin
    n.inputs["From Max"].default_value = fmax
    n.inputs["To Min"].default_value = tmin
    n.inputs["To Max"].default_value = tmax
    return n.outputs["Result"]


def _weather_material(m, ws):
    """Add <=10 nodes: vertical rain streaks + (non-ground) damp/moss base band."""
    nt = m.node_tree
    bsdf = _bsdf(nt)
    if bsdf is None:
        return False
    base = bsdf.inputs.get("Base Color")
    if base is None:
        return False
    cls = _weather_class(m.name)
    damp = cls not in (None, "ground") and not _is_flat_ground_material(m.name)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # (a) vertical rain streaks: stretched object coords -> noise -> multiply darkening
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.5, 2.5, 0.25)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    try:
        nz.inputs["Scale"].default_value = 3.0
        nz.inputs["Detail"].default_value = 3.0
        nz.inputs["Roughness"].default_value = 0.6
    except KeyError:
        pass
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    streak = _maprange(nt, nz.outputs["Fac"], 0.46, 0.72, 0.0, ws * 0.20)
    mx1 = nt.nodes.new("ShaderNodeMix")
    mx1.data_type = "RGBA"
    mx1.blend_type = "MULTIPLY"
    nt.links.new(streak, mx1.inputs[0])
    old = _in_link(nt, base)
    if old is not None:
        nt.links.new(old, mx1.inputs[6])
    else:
        mx1.inputs[6].default_value = tuple(base.default_value)
    mx1.inputs[7].default_value = (0.42, 0.40, 0.36, 1.0)
    current = mx1.outputs[2]

    if damp:
        # (b) ground damp/moss band: object z 0..0.9 -> slight tint + lower roughness near base
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        band_max = ws * 0.18
        band = _maprange(nt, sep.outputs[2], 0.02, 0.90, band_max, 0.0)
        mx2 = nt.nodes.new("ShaderNodeMix")
        mx2.data_type = "RGBA"
        mx2.blend_type = "MIX"
        nt.links.new(band, mx2.inputs[0])
        nt.links.new(current, mx2.inputs[6])
        if cls == "stone":
            mx2.inputs[7].default_value = (0.10, 0.15, 0.07, 1.0)      # moss olive
        else:
            mx2.inputs[7].default_value = (0.14, 0.13, 0.07, 1.0)      # damp brown
        current = mx2.outputs[2]
        rf = nt.nodes.new("ShaderNodeMath")                         # 1 - 1.2 * band
        rf.operation = "MULTIPLY_ADD"
        rf.use_clamp = True
        nt.links.new(band, rf.inputs[0])
        rf.inputs[1].default_value = -1.2
        rf.inputs[2].default_value = 1.0
        rs = bsdf.inputs.get("Roughness")
        if rs is not None:
            rm = nt.nodes.new("ShaderNodeMath")
            rm.operation = "MULTIPLY"
            rm.use_clamp = True
            r_old = _in_link(nt, rs)
            if r_old is not None:
                nt.links.new(r_old, rm.inputs[0])
            else:
                rm.inputs[0].default_value = float(rs.default_value)
            nt.links.new(rf.outputs[0], rm.inputs[1])
            _feed(nt, rs, rm.outputs[0])

    _feed(nt, base, current)
    return True


def apply(lk=None):
    """Layer procedural weathering onto already-built set materials (idempotent)."""
    if bpy is None:
        raise RuntimeError("phewa.town_weathering.apply needs Blender's bpy")
    info = {"materials": 0, "nodes": 0}
    for m in list(bpy.data.materials):
        try:
            if not getattr(m, "users", 0) or m.users <= 0:
                continue
            if not getattr(m, "use_nodes", False) or m.node_tree is None:
                continue
            if m.get("craft_weathering"):
                continue
            ws = weather_strength(m.name)
            if ws is None:
                continue
            n0 = len(m.node_tree.nodes)
            if not _weather_material(m, ws):
                continue
            m["craft_weathering"] = True
            info["materials"] += 1
            info["nodes"] += len(m.node_tree.nodes) - n0
        except Exception:
            continue
    return info


def _make_decal_material(kind):
    name = "town_decal_%s" % kind
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    color_hex, rough = DECAL_STYLE[kind]
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = _hex_linear(color_hex)
    bsdf.inputs["Roughness"].default_value = rough
    for nm, val in (("Specular IOR Level", 0.35), ("Metallic", 0.0)):
        try:
            bsdf.inputs[nm].default_value = val
        except KeyError:
            pass

    # radial UV edge fade * object-space noise breakup * per-kind alpha
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = "SUBTRACT"
    nt.links.new(tc.outputs["UV"], vm.inputs[0])
    vm.inputs[1].default_value = (0.5, 0.5, 0.0)
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(vm.outputs["Vector"], ln.inputs[0])
    rad = _maprange(nt, ln.outputs["Value"], 0.12, 0.50, 1.0, 0.0, smooth=True)

    nz = nt.nodes.new("ShaderNodeTexNoise")
    try:
        nz.inputs["Scale"].default_value = 2.4
        nz.inputs["Detail"].default_value = 2.5
        nz.inputs["Roughness"].default_value = 0.55
    except KeyError:
        pass
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nmask = _maprange(nt, nz.outputs["Fac"], 0.30, 0.68, 0.12, 1.0)

    am = nt.nodes.new("ShaderNodeMath")
    am.operation = "MULTIPLY"
    am.use_clamp = True
    nt.links.new(rad, am.inputs[0])
    nt.links.new(nmask, am.inputs[1])
    aa = nt.nodes.new("ShaderNodeMath")
    aa.operation = "MULTIPLY"
    aa.use_clamp = True
    nt.links.new(am.outputs[0], aa.inputs[0])
    aa.inputs[1].default_value = DECAL_ALPHA[kind]
    nt.links.new(aa.outputs[0], bsdf.inputs["Alpha"])

    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    try:
        m.blend_method = "BLEND"
    except Exception:
        pass
    try:
        m.use_backface_culling = False
    except Exception:
        pass
    m["no_haze"] = True
    m["craft_decal"] = kind
    return m


def build_decals(rng=None, lk=None):
    """Create flat blended stain quads named town_decal_* (removes previous ones first)."""
    if bpy is None:
        raise RuntimeError("phewa.town_weathering.build_decals needs Blender's bpy")
    for ob in list(bpy.data.objects):
        if ob.name.startswith("town_decal_"):
            bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.name.startswith("town_decal_") and me.users == 0:
            bpy.data.meshes.remove(me)

    layout = decal_layout(0)
    mats = {}
    coll = bpy.context.scene.collection
    for i, d in enumerate(layout):
        kind = d["kind"]
        mm = mats.get(kind)
        if mm is None:
            mm = _make_decal_material(kind)
            mats[kind] = mm
        rx, ry = d["rx"], d["ry"]
        name = "town_decal_%s_%02d" % (kind, i)
        me = bpy.data.meshes.new(name)
        me.from_pydata([(-rx, -ry, 0.0), (rx, -ry, 0.0), (rx, ry, 0.0), (-rx, ry, 0.0)],
                       [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name="UVMap")
        uv.data.foreach_set("uv", (0.0, 0.0, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0))
        me.update()
        me.materials.append(mm)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        ob.location = (d["x"], d["y"], d["z"] + DECAL_LIFT)
        ob.rotation_euler = (0.0, 0.0, d["yaw"])
        for attr in ("visible_shadow", "visible_diffuse", "visible_glossy"):
            try:
                setattr(ob, attr, False)
            except Exception:
                pass
    return {"decals": len(layout), "materials": len(mats)}

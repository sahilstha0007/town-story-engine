"""phewa.town_normal: procedural micro-bump for town surface materials (ITEM 5).

Pure helper (no bpy):
    bump_spec(name) -> dict | None
        None for skipped / unrelated material names; else
        {"kind", "scale", "strength", "distance", "detail", "texture", "stretch"(wood/metal)}.

Blender:
    apply(lk=None) -> {"materials": n, "kinds": {...}, "nodes": n}
        Adds one object-space Texture Coordinate -> [Mapping] -> Noise/Voronoi -> Bump ->
        Principled Normal chain to used town materials that have no Normal link yet.
        Marks m["craft_bump"] = True so a second call is a no-op.
"""
try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

try:
    from . import pbr
except ImportError:
    import pbr


# Skip if any underscore token of the lowercase name contains one of these.
_SKIP_TOKENS = (
    "window", "winlit", "winnight", "win", "lamp", "glow", "bulb", "steam", "population",
    "sign", "poster", "post", "glass", "leaf", "pine", "water", "foam", "lake", "puddle",
    "emission", "emit", "glint", "sky", "cloud", "lightning", "rain", "firefly", "mist",
    "spark", "tactile", "grass", "hill", "shut", "mari", "damp", "paintline", "drain",
)
_SKIP_EXACT = ("town_lake", "town_shore_foam")

# (kind, tokens, texture, scale, strength, distance, detail, stretch)
_KINDS = (
    ("brick", ("brick", "nbrick"), "NOISE", 13.0, 0.30, 0.030, 3.0, None),
    ("plaster", ("plaster", "nwhite", "nochre", "nteal", "nrose", "nsand"), "NOISE", 7.0, 0.16, 0.015, 4.0, None),
    ("stone", ("stone", "pave", "kerb", "concrete", "lightstone", "moss_stone"), "VORONOI", 9.0, 0.32, 0.035, 2.0, None),
    ("wood", ("wood", "timber", "darkwood", "trunk", "woodplank"), "NOISE", 6.0, 0.26, 0.025, 4.0, (1.0, 1.0, 0.16)),
    ("metal", ("tin", "metal", "iron", "gold", "rust", "brass"), "NOISE", 16.0, 0.22, 0.020, 2.0, (1.0, 1.0, 0.25)),
    ("roof", ("slate", "tile", "roof", "terracotta"), "NOISE", 8.0, 0.28, 0.030, 3.0, None),
    ("ground", ("road", "asphalt", "ground", "gravel", "soil"), "NOISE", 18.0, 0.20, 0.020, 5.0, None),
)


def _tokens(name):
    return [t for t in str(name).lower().replace("-", "_").replace(" ", "_").split("_") if t]


def _is_skipped(name):
    if not name:
        return True
    ln = str(name).lower()
    if ln in _SKIP_EXACT or pbr.is_skipped(ln):
        return True
    for t in _tokens(ln):
        for bad in _SKIP_TOKENS:
            if bad in t:
                return True
    return False


def bump_spec(name):
    """Deterministic micro-bump recipe for a town material name, or None to leave it alone."""
    if not name or _is_skipped(name):
        return None
    toks = _tokens(name)
    for kind, words, tex, scale, strength, dist, detail, stretch in _KINDS:
        for w in words:
            if any(w in t for t in toks):
                spec = {
                    "kind": kind,
                    "scale": float(scale),
                    "strength": float(strength),
                    "distance": float(dist),
                    "detail": float(detail),
                    "texture": "VORONOI" if tex == "VORONOI" else "NOISE",
                }
                if stretch:
                    spec["stretch"] = tuple(float(v) for v in stretch)
                return spec
    return None


# ------------------------------------------------------------------ Blender wiring
def _input(node, *names):
    for nm in names:
        try:
            return node.inputs[nm]
        except (KeyError, IndexError, TypeError):
            continue
    return None


def _bsdf(nt):
    return next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _has_normal_link(bsdf):
    s = _input(bsdf, "Normal")
    if s is None:
        return False
    try:
        return bool(s.is_linked)
    except AttributeError:
        return bool(s.links)


def _build(nt, bsdf, spec):
    """Insert TexCoord -> [Mapping] -> Noise/Voronoi -> Bump -> Normal. Returns created node count."""
    made = []
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.name = "CraftBumpTC"
    made.append(tc)
    vec = tc.outputs["Object"]
    stretch = spec.get("stretch")
    if stretch:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.name = "CraftBumpMap"
        mp.inputs["Scale"].default_value = tuple(stretch)
        nt.links.new(vec, mp.inputs["Vector"])
        vec = mp.outputs["Vector"]
        made.append(mp)
    if spec["texture"] == "VORONOI":
        tex = nt.nodes.new("ShaderNodeTexVoronoi")
        tex.name = "CraftBumpTex"
        nz_scale = _input(tex, "Scale")
        if nz_scale is not None:
            nz_scale.default_value = spec["scale"]
        nz_detail = _input(tex, "Detail")
        if nz_detail is not None:
            nz_detail.default_value = min(4.0, spec["detail"])
        nt.links.new(vec, tex.inputs["Vector"])
        height = tex.outputs["Distance"]
    else:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.name = "CraftBumpTex"
        nz_scale = _input(tex, "Scale")
        if nz_scale is not None:
            nz_scale.default_value = spec["scale"]
        nz_detail = _input(tex, "Detail")
        if nz_detail is not None:
            nz_detail.default_value = spec["detail"]
        nz_rough = _input(tex, "Roughness")
        if nz_rough is not None:
            nz_rough.default_value = 0.55
        nt.links.new(vec, tex.inputs["Vector"])
        height = tex.outputs["Fac"]
    made.append(tex)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.name = "CraftBump"
    bs = _input(bump, "Strength")
    if bs is not None:
        bs.default_value = spec["strength"]
    bd = _input(bump, "Distance")
    if bd is not None:
        bd.default_value = spec["distance"]
    nt.links.new(height, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], _input(bsdf, "Normal"))
    made.append(bump)
    return len(made)


def apply(lk=None):
    """Add procedural micro-bump to used town materials lacking a Normal link. Idempotent."""
    if bpy is None:
        raise RuntimeError("phewa.town_normal.apply needs Blender's bpy")
    stats = {"materials": 0, "kinds": {}, "nodes": 0}
    for m in list(bpy.data.materials):
        try:
            if m.users <= 0 or m.get("craft_bump"):
                continue
            if not m.use_nodes or m.node_tree is None:
                continue
            spec = bump_spec(m.name)
            if spec is None:
                continue
            nt = m.node_tree
            bsdf = _bsdf(nt)
            if bsdf is None or _has_normal_link(bsdf):
                continue
            stats["nodes"] += _build(nt, bsdf, spec)
            m["craft_bump"] = True
            stats["materials"] += 1
            stats["kinds"][spec["kind"]] = stats["kinds"].get(spec["kind"], 0) + 1
        except Exception:
            continue
    return stats

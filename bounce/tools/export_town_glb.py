"""Headless Blender exporter for the Pokhara town cross-platform kits (Track H / T22).

    blender -b --factory-startup --python-exit-code 1 --python bounce/tools/export_town_glb.py

Writes to pokhara/viewer/public/:
  models/<kit>.glb            UV-mapped, realised, two nodes: <kit>_LOD0 and <kit>_LOD1 (decimate 0.42)
  models/manifest.json        builder mapping, tri/vert counts, bounds, materials
  textures/pokhara_heightmap16.png   16-bit grayscale terrain height (x -256..256, y -16..272, 2 studs/px)
  textures/pokhara_splat.png         RGB biome splat (R settlement, G hillside meadow, B hill path)
  textures/terrain.json              heightmap/splat metadata shared with export_town_web.py + viewer

Units: 1 Blender unit = 1 stud, +Z up in Blender; glTF export converts to +Y up. Deterministic.
"""
import json
import math
import os
import struct
import sys
import zlib

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RENDER = os.path.join(ROOT, "bounce", "render")
SETLIB = os.path.join(RENDER, "setlib")
for p in (RENDER, SETLIB):
    if p not in sys.path:
        sys.path.insert(0, p)

import townplan  # noqa: E402
import townkit  # noqa: E402
import nepalikit  # noqa: E402
import proplib  # noqa: E402
import pokhara_props  # noqa: E402
import tal_barahi  # noqa: E402
import sets  # noqa: E402

PUBLIC = os.path.join(ROOT, "pokhara", "viewer", "public")
MODELS = os.path.join(PUBLIC, "models")
TEXTURES = os.path.join(PUBLIC, "textures")

LOD1_RATIO = 0.42

# kit name -> (kind, builder label, builder fn)
# kind: "house_template" | "hill_house" | "prop"
KIT_SPECS = [
    ("newari_tall", "house_template", "nepalikit.ghar(kind=newari, TEMPLATES['newari_tall'])"),
    ("newari_wide", "house_template", "nepalikit.ghar(kind=newari, TEMPLATES['newari_wide'])"),
    ("ghar_hill", "house_template", "nepalikit.ghar(kind=ghar, TEMPLATES['ghar_hill'])"),
    ("ghar_slate", "house_template", "nepalikit.ghar(kind=ghar, TEMPLATES['ghar_slate'])"),
    ("shop_lakeside", "house_template", "nepalikit.ghar(kind=shop, TEMPLATES['shop_lakeside'])"),
    ("shop_small", "house_template", "nepalikit.ghar(kind=shop, TEMPLATES['shop_small'])"),
    ("hill_a", "hill_house", "nepalikit.far_house(white, slate, detail=False)"),
    ("hill_b", "hill_house", "nepalikit.far_house(ochre, tile, detail=False)"),
    ("hill_c", "hill_house", "nepalikit.far_house(sand, slate, detail=True)"),
    ("hill_d", "hill_house", "nepalikit.far_house(teal, tile, detail=True)"),
    ("hill_e", "hill_house", "nepalikit.far_house(rose, tin, detail=True)"),
    ("tal_barahi", "prop", "tal_barahi.build(0, 0)"),
    ("rowboat", "prop", "proplib.build('rowboat')"),
    ("harley", "prop", "proplib.build('harley')"),
    ("harley_touring", "prop", "proplib.build('harley_touring')"),
    ("tea_stall", "prop", "pokhara_props.street_cart(0, 0)"),
    ("ticket_kiosk", "prop", "pokhara_props.ticket_kiosk(0, 0)"),
    ("lamp_post", "prop", "pokhara_props.lantern_bollard(0, 0)"),
    ("chautari", "prop", "pokhara_props.chautari_platform(0, 0, size=4.6, seed=101)"),
    ("broadleaf_tree", "prop", "pokhara_props.broadleaf_tree(0, 0, 0, scale=1.0, seed=31)"),
    ("pine_tree", "prop", "pokhara_props.pine_tree(0, 0, 0, scale=1.0, seed=32)"),
    ("bazaar_arch", "prop", "pokhara_props.bazaar_arch(0, 0, seed=0)"),
    ("bus", "prop", "pokhara_props.parked_bus(0, 0, seed=0)"),
]

# Terrain grid shared with the viewer + heightmap PNG (2 studs per pixel).
TERRAIN = {
    "x0": -256.0, "x1": 256.0, "y0": -16.0, "y1": 272.0,
    "zmin": -2.0, "zmax": 40.0,
    "width": 257, "height": 145,
    "heightmap": "textures/pokhara_heightmap16.png",
    "splat": "textures/pokhara_splat.png",
    "splat_channels": {"r": "settlement (town ground, y <= 132)", "g": "hillside meadow (y > 128)",
                       "b": "hill footpath corridor"},
    "encoding": "16-bit grayscale height PNG, normalised to [zmin, zmax]; row 0 = y1 (north), col 0 = x0 (west)",
}


# ------------------------------------------------------------------ materials


def _principled(m):
    if not m or not m.use_nodes or not m.node_tree:
        return None
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            return n
    return None


def _plug_color(bsdf, name, default):
    inp = bsdf.inputs.get(name) if bsdf else None
    if inp is None:
        return default
    if not inp.is_linked:
        v = inp.default_value
        try:
            return (float(v[0]), float(v[1]), float(v[2]))
        except TypeError:
            return (float(v), float(v), float(v))
    seen, queue = set(), [l.from_node for l in inp.links]
    while queue:
        n = queue.pop(0)
        if n in seen:
            continue
        seen.add(n)
        if n.type == "RGB":
            v = n.outputs[0].default_value
            return (float(v[0]), float(v[1]), float(v[2]))
        if n.type == "VALTORGB":
            v = n.color_ramp.evaluate(0.5)
            return (float(v[0]), float(v[1]), float(v[2]))
        if n.type == "MIX" and getattr(n, "data_type", "") == "RGBA":
            # box_tex_mat() bakes its tint into Mix.B as an unlinked default value
            try:
                if not n.inputs[7].is_linked:
                    v = n.inputs[7].default_value
                    return (float(v[0]), float(v[1]), float(v[2]))
            except Exception:
                pass
        for i in n.inputs:
            for l in i.links:
                queue.append(l.from_node)
    return default


def _plug_scalar(bsdf, name, default):
    inp = bsdf.inputs.get(name) if bsdf else None
    if inp is None or inp.is_linked:
        return default
    try:
        return float(inp.default_value)
    except TypeError:
        return default


_MAT_CACHE = {}


def export_material(src):
    """Simplify a Blender material to a clean Principled material with a solid PBR colour + emission."""
    if src is None:
        return None
    key = src.name_full
    if key in _MAT_CACHE:
        return _MAT_CACHE[key]
    bsdf = _principled(src)
    fallback = (0.55, 0.55, 0.55)
    col = _plug_color(bsdf, "Base Color", fallback)
    if col == (0.8, 0.8, 0.8) or col == (0.800000011920929, 0.800000011920929, 0.800000011920929):
        try:
            dc = tuple(src.diffuse_color)[:3]
            if abs(dc[0] - 0.8) + abs(dc[1] - 0.8) + abs(dc[2] - 0.8) > 0.08:
                col = dc
        except Exception:
            pass
    rough = max(0.05, min(1.0, _plug_scalar(bsdf, "Roughness", 0.8)))
    metal = max(0.0, min(1.0, _plug_scalar(bsdf, "Metallic", 0.0)))
    emit_s = _plug_scalar(bsdf, "Emission Strength", 0.0)
    emit_c = _plug_color(bsdf, "Emission Color", (0.0, 0.0, 0.0)) if "Emission Color" in (
        bsdf.inputs if bsdf else {}) else _plug_color(bsdf, "Emission", (0.0, 0.0, 0.0))
    if emit_s <= 0.05 or max(emit_c) < 1e-4:
        emit_s, emit_c = 0.0, (0.0, 0.0, 0.0)
    name = "eb_" + key
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = (*col, 1.0)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        if emit_s > 0.0:
            for en in ("Emission Color", "Emission"):
                if en in b.inputs:
                    b.inputs[en].default_value = (*emit_c, 1.0)
                    break
            if "Emission Strength" in b.inputs:
                b.inputs["Emission Strength"].default_value = min(emit_s, 6.0)
        m.diffuse_color = (*col, 1.0)
    _MAT_CACHE[key] = m
    return m


# ------------------------------------------------------------------ geometry merge


def _box_uv(p, n):
    ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
    if az >= ax and az >= ay:
        return (p.x, p.y)
    if ay >= ax:
        return (p.x, p.z)
    return (p.y, p.z)


def merge_meshes(name, objs):
    """Join evaluated meshes (modifiers applied) into one mesh with box-projected UVs + simplified materials."""
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    verts, faces, fmat, fsmooth, fuvs = [], [], [], [], []
    mats, mat_idx = [], {}
    for ob in objs:
        if ob.type != "MESH" or ob.name not in bpy.data.objects:
            continue
        eob = ob.evaluated_get(deps)
        try:
            me = eob.to_mesh()
        except Exception:
            continue
        if me is None or len(me.polygons) == 0:
            eob.to_mesh_clear()
            continue
        mw = ob.matrix_world.copy()
        base = len(verts)
        wverts = [mw @ v.co for v in me.vertices]
        verts.extend((v.x, v.y, v.z) for v in wverts)
        nmat = mw.to_3x3()
        for poly in me.polygons:
            src_m = me.materials[poly.material_index] if me.materials else None
            em = export_material(src_m)
            if em is None:
                continue
            if em.name not in mat_idx:
                mat_idx[em.name] = len(mats)
                mats.append(em)
            mi = mat_idx[em.name]
            faces.append([base + vi for vi in poly.vertices])
            fmat.append(mi)
            fsmooth.append(bool(poly.use_smooth))
            wn = (nmat @ poly.normal).normalized()
            fuvs.append([_box_uv(wverts[vi], wn) for vi in poly.vertices])
        eob.to_mesh_clear()

    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    uvl = me.uv_layers.new(name="UVMap")
    for i, poly in enumerate(me.polygons):
        poly.material_index = fmat[i]
        poly.use_smooth = fsmooth[i]
        for li, uv in zip(poly.loop_indices, fuvs[i]):
            uvl.data[li].uv = uv
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def tri_count(me):
    return sum(max(0, len(p.vertices) - 2) for p in me.polygons)


def bounds_of(me):
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    return {"min": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
            "max": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]}


def make_lod1(name, lod0, ratio):
    lod1 = lod0.copy()
    lod1.data = lod0.data.copy()
    lod1.name = name
    lod1.data.name = name
    bpy.context.scene.collection.objects.link(lod1)
    mod = lod1.modifiers.new("lod1", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    new_me = bpy.data.meshes.new_from_object(lod1.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
    lod1.modifiers.clear()
    old = lod1.data
    lod1.data = new_me
    bpy.data.meshes.remove(old)
    new_me.name = name
    return lod1


def export_glb(path, objs, vertex_color="NONE"):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    desired = dict(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True,
        export_apply=False, export_texcoords=True, export_normals=True, export_tangents=False,
        export_materials="EXPORT", export_image_format="NONE", export_cameras=False, export_lights=False,
        export_animations=False, export_skins=False, export_morph=False, export_extras=False,
        export_attributes=False, export_vertex_color=vertex_color, export_all_influences=False,
    )
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    kwargs = {k: v for k, v in desired.items() if k in props}
    res = bpy.ops.export_scene.gltf(**kwargs)
    if "FINISHED" not in res:
        raise RuntimeError("glTF export failed for %s: %r" % (path, res))


# ------------------------------------------------------------------ GLB validation


def validate_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < 20 or data[:4] != b"glTF":
        raise RuntimeError("not a GLB: " + path)
    magic, ver, length = struct.unpack("<4sII", data[:12])
    if ver != 2 or length != len(data):
        raise RuntimeError("bad GLB header: %s" % path)
    jlen, jtype = struct.unpack("<II", data[12:20])
    if jtype != 0x4E4F534A:
        raise RuntimeError("missing JSON chunk: " + path)
    doc = json.loads(data[20:20 + jlen].decode("utf8"))
    tris = 0
    has_uv = True
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            attrs = prim.get("attributes", {})
            has_uv = has_uv and "TEXCOORD_0" in attrs and "NORMAL" in attrs and "POSITION" in attrs
            if "indices" in prim:
                tris += doc["accessors"][prim["indices"]]["count"] // 3
            else:
                tris += doc["accessors"][attrs["POSITION"]]["count"] // 3
    nodes = sorted(n.get("name", "") for n in doc.get("nodes", []))
    return {"bytes": len(data), "nodes": nodes, "tris": tris, "materials": len(doc.get("materials", [])),
            "meshes": len(doc.get("meshes", [])), "has_uv_normal": has_uv}


# ------------------------------------------------------------------ PNG writer (stdlib only)


def _png_chunk(tag, payload):
    return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)


def write_png_gray16(path, w, h, rows):
    raw = bytearray()
    for row in rows:
        raw.append(0)
        raw.extend(struct.pack(">%dH" % w, *row))
    png = b"\x89PNG\r\n\x1a\n"
    png += _png_chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 16, 0, 0, 0, 0))
    png += _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _png_chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def write_png_rgb8(path, w, h, rows):
    raw = bytearray()
    for row in rows:
        raw.append(0)
        for r, g, b in row:
            raw.extend((r, g, b))
    png = b"\x89PNG\r\n\x1a\n"
    png += _png_chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _png_chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# ------------------------------------------------------------------ terrain heightmap + splat


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    t = 0.0 if l2 <= 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def terrain_z(x, y):
    if y < townplan.SHORE_Y:
        return -1.5
    return townplan.hill_z(x, y)


def export_terrain():
    W, H = TERRAIN["width"], TERRAIN["height"]
    x0, x1, y0, y1 = TERRAIN["x0"], TERRAIN["x1"], TERRAIN["y0"], TERRAIN["y1"]
    zmin, zmax = TERRAIN["zmin"], TERRAIN["zmax"]
    path = townplan.hill_path_points()
    os.makedirs(TEXTURES, exist_ok=True)
    hrows, srows = [], []
    for j in range(H):
        y = y1 + (y0 - y1) * (j / (H - 1))
        hrow, srow = [], []
        for i in range(W):
            x = x0 + (x1 - x0) * (i / (W - 1))
            z = max(zmin, min(zmax, terrain_z(x, y)))
            hrow.append(int(round((z - zmin) / (zmax - zmin) * 65535.0)))
            # splat: R settlement, G hillside meadow, B hill path
            r = g = b = 0
            if townplan.SHORE_Y <= y <= 134.0:
                r = int(max(0.0, min(1.0, (134.0 - y) / 6.0)) * 255)
            if y >= townplan.HILL_Y0:
                g = int(max(0.0, min(1.0, (y - townplan.HILL_Y0) / 10.0)) * 255)
            dmin = 1e9
            for (ax, ay), (bx, by) in zip(path, path[1:]):
                dmin = min(dmin, _seg_dist(x, y, ax, ay, bx, by))
            if dmin <= townplan.HILL_PATH_WIDTH * 0.5 + 1.0:
                b = int(max(0.0, min(1.0, (townplan.HILL_PATH_WIDTH * 0.5 + 1.0 - dmin) / 1.2)) * 255)
            srow.append((r, g, b))
        hrows.append(hrow)
        srows.append(srow)
    write_png_gray16(os.path.join(PUBLIC, TERRAIN["heightmap"]), W, H, hrows)
    write_png_rgb8(os.path.join(PUBLIC, TERRAIN["splat"]), W, H, srows)
    meta = dict(TERRAIN)
    meta["pixel_size"] = [round((x1 - x0) / (W - 1), 4), round((y1 - y0) / (H - 1), 4)]
    with open(os.path.join(TEXTURES, "terrain.json"), "w", encoding="utf8") as f:
        json.dump(meta, f, indent=2, sort_keys=True)
    return meta


# ------------------------------------------------------------------ kit builders


def _house_template_builder(name, NM, wallmap):
    spec = townplan.TEMPLATES[name]
    idx = list(townplan.TEMPLATES).index(name)

    def build():
        T = townkit.Template("kit_" + name)
        nepalikit.ghar(T, NM, 0.0, 0.0, w=spec["w"], d=spec["d"], floors=spec["floors"],
                       kind=spec["kind"], face=-1, lit=False, wall=wallmap[spec["wall"]],
                       roof=wallmap[spec["roof"]], seed=idx, side_windows=True)
        ob = bpy.data.objects.new("kit_" + name, T.mesh())
        bpy.context.scene.collection.objects.link(ob)
    return build


def _hill_builder(name, NM):
    cfg = {
        "hill_a": (NM["white"], NM["slate"], False),
        "hill_b": (NM["ochre"], NM["tile"], False),
        "hill_c": (NM["sand"], NM["slate"], True),
        "hill_d": (NM["teal"], NM["tile"], True),
        "hill_e": (NM["rose"], NM["slate"], True),
    }[name]

    def build():
        B = sets.Batch("kit_" + name)
        nepalikit.far_house(B, cfg[0], cfg[1], 0.0, 0.0, lit=NM["winlit"], detail=cfg[2])
        B.build()
    return build


def _batch_builder(label, fn, PM):
    def build():
        B = sets.Batch("kit_" + label)
        fn(B, PM, 0.0, 0.0)
        B.build()
    return build


def _kit_builder(name, kind, builder, NM, wallmap, PM):
    if kind == "house_template":
        return _house_template_builder(name, NM, wallmap)
    if kind == "hill_house":
        return _hill_builder(name, NM)
    if name == "tal_barahi":
        return lambda: tal_barahi.build(0.0, 0.0)
    if name in ("rowboat", "harley", "harley_touring"):
        return lambda: proplib.build(name)
    fn = getattr(pokhara_props, {
        "tea_stall": "street_cart",
        "ticket_kiosk": "ticket_kiosk",
        "lamp_post": "lantern_bollard",
        "chautari": "chautari_platform",
        "broadleaf_tree": "broadleaf_tree",
        "pine_tree": "pine_tree",
        "bazaar_arch": "bazaar_arch",
        "bus": "parked_bus",
    }[name])
    if name == "chautari":
        def build():
            B = sets.Batch("kit_chautari")
            fn(B, PM, 0.0, 0.0, size=4.6, seed=101)
            B.build()
        return build
    if name == "broadleaf_tree":
        def build():
            B = sets.Batch("kit_broadleaf_tree")
            fn(B, PM, 0.0, 0.0, 0.0, scale=1.0, seed=31)
            B.build()
        return build
    if name == "pine_tree":
        def build():
            B = sets.Batch("kit_pine_tree")
            fn(B, PM, 0.0, 0.0, 0.0, scale=1.0, seed=32)
            B.build()
        return build
    return _batch_builder(name, fn, PM)


# ------------------------------------------------------------------ 3D Himalaya


def _hx(h):
    """sRGB hex -> linear RGB (matches sets.hexcol used by the Blender layers)."""
    import numpy as np
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return np.array([((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c])


def _mx(a, b, t):
    import numpy as np
    t = np.asarray(t, dtype=np.float64)
    if t.ndim == 1:
        t = t[:, None]
    return a * (1.0 - t) + b * t


def _sm(e0, e1, x):
    import numpy as np
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _bn_hash(ix, iy, iz, seed):
    import numpy as np
    n = (ix * 374761393 + iy * 668265263 + iz * 1274126177 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return n.astype(np.float64) / 4294967295.0


def _bn_noise(P, seed):
    import numpy as np
    f = np.floor(P)
    i = f.astype(np.int64)
    t = P - f
    t = t * t * (3.0 - 2.0 * t)
    out = None
    for dx in (0, 1):
        wx = t[:, 0] if dx else 1.0 - t[:, 0]
        for dy in (0, 1):
            wy = t[:, 1] if dy else 1.0 - t[:, 1]
            for dz in (0, 1):
                wz = t[:, 2] if dz else 1.0 - t[:, 2]
                v = wx * wy * wz * _bn_hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
                out = v if out is None else out + v
    return out


def _bn_fbm(P, seed, octaves=3, rough=0.62):
    import numpy as np
    s, amp, tot, f = 0.0, 1.0, 0.0, 1.0
    for k in range(octaves):
        s = s + amp * _bn_noise(P * f + seed * 0.731, seed + k * 31)
        tot += amp
        amp *= rough
        f *= 2.03
    return s / tot + np.zeros(len(P))


def _bake_himalaya_color(name, P, N):
    """Per-vertex albedo (linear RGB) approximating each Blender layer's procedural shader.

    The Blender materials are mostly self-coloured emission built from world-space noise, so the
    same recipes are evaluated here at the mesh vertices and the viewer applies TOD tint/haze.
    """
    import numpy as np
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    nz = np.clip(N[:, 2], -1.0, 1.0)
    if name == "him_machhapuchhre":
        alt01 = _sm(40.0, 430.0, z)
        streak = _bn_fbm(P * np.array([0.085, 0.010, 0.006]), 17, 3, 0.66)
        big = _bn_fbm(P * 0.011, 3, 3, 0.62)
        fine = _bn_fbm(P * 0.065, 9, 3, 0.65)
        sm = alt01 * 0.62 + (streak - 0.5) * 1.05 + (big - 0.5) * 0.34 + (fine - 0.5) * 0.30 - 0.36
        snow = _sm(0.34, 0.50, sm) * _sm(28.0, 120.0, z)
        rock = _mx(_hx("#232842"), _hx("#4c4658"), _sm(0.30, 0.70, big))
        rock = _mx(rock, _hx("#6a5348"), 0.35 * alt01)
        snow_col = _mx(_hx("#9ba6d4"), _hx("#f6f1ea"), alt01)
        snow_col = _mx(snow_col, _hx("#7f8ac0"), 0.35 * _sm(0.56, 0.30, streak))
        col = _mx(rock, snow_col, snow)
        return _mx(col, _hx("#8790b4"), 0.30 * (1.0 - alt01))
    if name == "him_range":
        alt01 = _sm(90.0, 700.0, z)
        steep = _sm(0.72, 0.30, nz)
        streak = _bn_fbm(P * np.array([0.020, 0.014, 0.032]), 4, 3, 0.62)
        big = _bn_fbm(P * 0.012, 5, 3, 0.64)
        fine = _bn_fbm(P * np.array([0.075, 0.045, 0.075]), 6, 2, 0.62)
        sm = alt01 * 0.42 + (streak - 0.5) * 0.55 + (big - 0.5) * 0.45 + 0.31 - steep * 0.10 + (fine - 0.5) * 0.32
        snow = _sm(0.36, 0.56, sm)
        rock = _mx(_hx("#5d6694"), _hx("#9aa0c0"), alt01)
        snow_col = _mx(_hx("#9aa6d2"), _hx("#f5eef0"), alt01)
        col = _mx(rock, snow_col, snow)
        return _mx(col, _hx("#8d92b4"), 0.34 + 0.20 * (1.0 - alt01))
    if name == "him_east_ridge":
        alt01 = _sm(60.0, 240.0, z)
        gentle = _sm(0.26, 0.62, nz)
        streak = _bn_fbm(P * np.array([0.032, 0.022, 0.038]), 7, 3, 0.62)
        big = _bn_fbm(P * 0.020, 8, 3, 0.62)
        sm = gentle * 0.55 + alt01 * 0.50 + (streak - 0.5) * 0.50 - 0.14
        snow = _sm(0.28, 0.44, sm)
        rock = _mx(_hx("#3a415c"), _hx("#625d78"), _sm(0.32, 0.68, big))
        snow_col = _mx(_hx("#95a2cc"), _hx("#f8e6d4"), alt01)
        col = _mx(rock, snow_col, snow)
        return _mx(col, _hx("#949bc0"), 0.40 - 0.30 * _sm(0.0, 420.0, z))
    if name == "him_mid":
        alt01 = _sm(20.0, 150.0, z)
        big = _bn_fbm(P * 0.030, 11, 3, 0.65)
        streak = _bn_fbm(P * np.array([0.09, 0.03, 0.02]), 12, 2, 0.62)
        col = _mx(_hx("#363754"), _hx("#5f4b63"), _sm(0.30, 0.70, big))
        col = _mx(col, _hx("#8e6052"), 0.50 * alt01)
        col = _mx(col, _hx("#463f62"), 0.50 * _sm(0.50, 0.25, streak))
        return _mx(col, _hx("#8a7b96"), 0.26 - 0.23 * alt01)
    if name == "him_foothills":
        alt01 = _sm(5.0, 80.0, z)
        big = _bn_fbm(P * 0.060, 13, 3, 0.68)
        fine = _bn_fbm(P * 0.25, 14, 3, 0.70)
        col = _mx(_hx("#24314a"), _hx("#3a3748"), _sm(0.34, 0.68, big))
        col = _mx(col, _hx("#1d3830"), 0.62 * _sm(0.45, 0.72, fine))
        col = _mx(col, _hx("#5a493e"), 0.42 * alt01)
        return _mx(col, _hx("#40425e"), 0.20 - 0.16 * alt01)
    if name.startswith("him_hills_"):
        key = name[len("him_hills_"):]
        pal = {
            "near": ("#051318", "#0c2420", "#183a32", "#030c0c", "#5a4638", "#8e9ab2", 0.10, 1.30),
            "mid": ("#08121f", "#12283a", "#1a3340", "#050d18", "#5c4a52", "#8f91b0", 0.18, 1.50),
            "far": ("#3d3550", "#8f6a5c", "#83645a", "#3a2f4c", "#a87a62", "#bda6b4", 0.24, 1.15),
        }[key]
        low, high, meadow, dark, warm, hzc, hz0, con = [_hx(c_) for c_ in pal[:6]] + [pal[6], pal[7]]
        alt01 = _sm(0.0, 100.0, z)
        col = _mx(low, high, alt01)
        med = _bn_fbm(P * np.array([0.024, 0.024, 0.008]), 21, 3, 0.60)
        col = col * (1.0 - 0.30 * con + 0.52 * con * _sm(0.36, 0.66, med))[:, None]
        if key != "far":
            clump = _bn_fbm(P * np.array([0.10, 0.10, 0.10]), 22, 3, 0.72)
            col = col * (1.0 - 0.34 * con + 0.60 * con * _sm(0.36, 0.68, clump))[:, None]
            col = _mx(col, dark, 0.45 * _sm(0.44, 0.28, clump))
            wm = _sm(0.50, 0.72, _bn_fbm(P * 0.013, 24, 3, 0.65)) * _sm(18.0, 70.0, z)
            col = _mx(col, warm, 0.40 * wm)
        else:
            warp = _bn_fbm(P * 0.011, 25, 3, 0.55)
            ph = z * 0.20 + x * 0.050 + warp * 7.5
            bed = np.sin(ph) * 0.5 + 0.5
            col = _mx(col, _hx("#c49a7c"), 0.30 * bed)
            col = _mx(col, dark, 0.22 * _sm(0.45, 0.10, bed))
        tint = _sm(0.40, 0.66, _bn_fbm(P * 0.055, 23, 3, 0.65))
        col = _mx(col, meadow, 0.26 * tint)
        lam = N @ np.array([0.55, 0.62, 0.56])
        col = col * (0.74 + 0.50 * _sm(-0.15, 0.85, lam))[:, None]
        yf = _sm(-760.0, -460.0, y)
        return _mx(col, hzc, hz0 + 0.16 * yf)
    return np.tile(_hx("#606878"), (len(P), 1))


def _him_material(name):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    b.inputs["Roughness"].default_value = 0.95
    try:
        b.inputs["Specular IOR Level"].default_value = 0.1
    except Exception:
        pass
    ca = nt.nodes.new("ShaderNodeVertexColor")
    ca.layer_name = "Col"
    nt.links.new(ca.outputs["Color"], b.inputs["Base Color"])
    return m


HIMALAYA_LAYERS = {
    # node name -> (viewer material group, decimate ratio)
    "him_machhapuchhre": ("him_snow", 0.040),
    "him_range": ("him_snow", 0.35),
    "him_east_ridge": ("him_snow", 0.70),
    "him_mid": ("him_rock", 0.40),
    "him_foothills": ("him_rock", 0.50),
    "him_hills_near": ("him_forest", 0.32),
    "him_hills_mid": ("him_forest", 0.32),
    "him_hills_far": ("him_forest", 0.32),
}


def export_himalaya():
    """Build the 3D Himalaya layers (default args) and export one vertex-coloured himalaya.glb."""
    import numpy as np
    import himalaya
    import himalaya_hills

    before = set(bpy.data.objects)
    himalaya.build()
    himalaya_hills.build()
    new_objs = {o.name: o for o in bpy.data.objects if o not in before and o.type == "MESH"}
    deps = bpy.context.evaluated_depsgraph_get()
    out_objs, info = [], {}
    for name, (group, ratio) in HIMALAYA_LAYERS.items():
        ob = new_objs.get(name)
        if ob is None:
            print("HIMALAYA skip missing layer", name)
            continue
        mod = ob.modifiers.new("dec", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(deps), depsgraph=deps)
        me.name = name
        nv = len(me.vertices)
        P = np.empty(nv * 3, dtype=np.float32)
        me.vertices.foreach_get("co", P)
        P = P.reshape(-1, 3).astype(np.float64)
        mw = np.array(ob.matrix_world, dtype=np.float64)
        P = P @ mw[:3, :3].T + mw[:3, 3]
        # apply world transform (identity for all layers) directly into the mesh
        me.vertices.foreach_set("co", P.astype(np.float32).ravel())
        try:
            me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
        except Exception:
            pass
        me.update()
        try:
            N = np.empty(nv * 3, dtype=np.float32)
            me.vertex_normals.foreach_get("vector", N)
            N = N.reshape(-1, 3).astype(np.float64)
        except Exception:
            N = np.zeros((nv, 3), dtype=np.float64)
            N[:, 2] = 1.0
        col = _bake_himalaya_color(name, P, N)
        col = np.clip(col, 0.0, 1.0)
        me.materials.clear()
        me.materials.append(_him_material(group))
        ca = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="POINT")
        ca.data.foreach_set("color", np.column_stack([col, np.ones(nv)]).astype(np.float32).ravel())
        try:
            me.color_attributes.active_color = ca
            me.color_attributes.render_color_index = 0
        except Exception:
            pass
        nob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(nob)
        out_objs.append(nob)
        tris = tri_count(me)
        info[name] = {"material": group, "tris": tris, "verts": nv, "bounds": bounds_of(me)}
        print("HIMALAYA %-18s tris %6d  verts %6d  mat %s" % (name, tris, nv, group))
    for o in new_objs.values():
        try:
            bpy.data.objects.remove(o, do_unlink=True)
        except Exception:
            pass
    rel = "models/himalaya.glb"
    path = os.path.join(PUBLIC, rel)
    export_glb(path, out_objs, vertex_color="MATERIAL")
    v = validate_glb(path)
    doc = json.loads(open(path, "rb").read()[20:20 + struct.unpack("<I", open(path, "rb").read()[12:16])[0]])
    has_col = all("COLOR_0" in p.get("attributes", {}) for m in doc.get("meshes", []) for p in m.get("primitives", []))
    entry = {
        "file": rel,
        "builder": "himalaya.build() + himalaya_hills.build() (default args), fog cards skipped",
        "dem": bool(himalaya._find_glb()),
        "nodes": {k: v_["material"] for k, v_ in info.items()},
        "layers": info,
        "tris": v["tris"],
        "bytes": v["bytes"],
        "materials": sorted({v_["material"] for v_ in info.values()}),
        "has_color": bool(has_col),
        "compromise": "procedural/emission shaders baked to per-vertex linear RGB (COLOR_0); no textures; "
                      "collapse-decimated; 4 alpha fog quads skipped; DEM source: CC-BY 4.0 CMPLab/secad machapuchare-secad.glb",
    }
    assert entry["has_color"], "himalaya.glb missing COLOR_0"
    print("HIMALAYA FILE %s tris=%d bytes=%d nodes=%d dem=%s color=%s" % (
        rel, v["tris"], v["bytes"], len(out_objs), entry["dem"], entry["has_color"]))
    return entry


def main():
    os.makedirs(MODELS, exist_ok=True)
    os.makedirs(TEXTURES, exist_ok=True)
    if "--himalaya-only" in sys.argv:
        with open(os.path.join(MODELS, "manifest.json"), encoding="utf8") as f:
            manifest = json.load(f)
        manifest["himalaya"] = export_himalaya()
        with open(os.path.join(MODELS, "manifest.json"), "w", encoding="utf8") as f:
            json.dump(manifest, f, indent=2, sort_keys=True)
        return
    terrain = export_terrain()

    NM = nepalikit.materials("glb_town", real=False)
    wallmap = {"brick": NM["brick"], "slate": NM["slate"], "ochre": NM["ochre"], "tile": NM["tile"],
               "white": NM["white"], "tin": NM["tile"]}
    PM = pokhara_props.props_materials("glb_pkp")

    kits = {}
    for name, kind, builder_label in KIT_SPECS:
        before = set(bpy.data.objects)
        build = _kit_builder(name, kind, builder_label, NM, wallmap, PM)
        build()
        new_objs = [o for o in bpy.data.objects if o not in before]
        mesh_objs = [o for o in new_objs if o.type == "MESH"]
        if not mesh_objs:
            raise RuntimeError("kit %s produced no mesh" % name)
        lod0 = merge_meshes(name + "_LOD0", mesh_objs)
        for o in new_objs:
            if o.name in bpy.data.objects and o is not lod0:
                try:
                    bpy.data.objects.remove(o, do_unlink=True)
                except Exception:
                    pass
        t0 = tri_count(lod0.data)
        ratio = 0.28 if t0 > 8000 else (LOD1_RATIO if t0 > 300 else 0.65)
        lod1 = make_lod1(name + "_LOD1", lod0, ratio)
        rel = "models/%s.glb" % name
        path = os.path.join(PUBLIC, rel)
        export_glb(path, [lod0, lod1])
        v = validate_glb(path)
        kits[name] = {
            "file": rel, "kind": kind, "builder": builder_label,
            "lod0_tris": t0, "lod1_tris": tri_count(lod1.data),
            "lod1_ratio": ratio,
            "verts": [len(lod0.data.vertices), len(lod1.data.vertices)],
            "bounds": bounds_of(lod0.data),
            "materials": [m.name[3:] if m.name.startswith("eb_") else m.name for m in lod0.data.materials],
            "glb_bytes": v["bytes"], "glb_nodes": v["nodes"], "glb_tris": v["tris"],
            "has_uv_normal": v["has_uv_normal"],
        }
        assert v["has_uv_normal"], "kit %s missing UV/normal" % name
        expected = t0 + tri_count(lod1.data)
        assert v["tris"] <= expected and abs(v["tris"] - expected) <= max(8, int(expected * 0.02)), \
            "kit %s tri mismatch glb=%d mesh=%d" % (name, v["tris"], expected)
        print("KIT %-16s LOD0 %5d  LOD1 %5d  %6d bytes  mats %2d" % (
            name, t0, tri_count(lod1.data), v["bytes"], len(lod0.data.materials)))
        for o in (lod0, lod1):
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if me.users == 0:
                bpy.data.meshes.remove(me)

    himalaya_entry = export_himalaya()

    manifest = {
        "version": 1,
        "units": "1 unit = 1 stud (Blender unit)",
        "axes": "Blender +Z up, house front -Y -> glTF +Y up, front +Z",
        "pivot": "ground centre (x=0, y=0, z=0); tal_barahi island centre at lake surface z=0",
        "lod": {"nodes": ["<kit>_LOD0", "<kit>_LOD1"], "method": "Decimate COLLAPSE",
                "ratio": LOD1_RATIO},
        "uv": "box-projected, 1 UV unit = 1 stud, UVMap -> TEXCOORD_0",
        "materials": "simplified solid-colour Principled PBR (base colour / roughness / metal / emission), no textures",
        "mappings": {
            "tea_stall": "no exact tea_stall builder in repo -> pokhara_props.street_cart (recorded)",
            "lamp_post": "no exact lamp_post builder (town lamps are inline boxes in pokhara_town.py) -> pokhara_props.lantern_bollard (1.45 m, recorded)",
            "hill_c/d/e": "new nepalikit.far_house variants (sand/slate, teal/tile, rose/slate, detail=True)",
            "tree_instances": "base kit built with scale=1, seed=31/32; viewer instances at per-spot scale",
            "trees": "broadleaf_tree / pine_tree",
        },
        "kits": kits,
        "himalaya": himalaya_entry,
        "terrain": terrain,
    }
    with open(os.path.join(MODELS, "manifest.json"), "w", encoding="utf8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    print("MANIFEST kits=%d total_lod0_tris=%d total_lod1_tris=%d" % (
        len(kits), sum(k["lod0_tris"] for k in kits.values()), sum(k["lod1_tris"] for k in kits.values())))


if __name__ == "__main__":
    main()

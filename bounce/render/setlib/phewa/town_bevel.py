"""phewa.town_bevel: baked edge bevels (craft upgrade) for the Pokhara town meshes.

Public API:
    should_bevel(mesh_name, nverts, max_verts=12000) -> bool
        Pure helper: only town house templates and standalone prefab batches are beveled;
        lake / water / foam / glint / phewa / ground / vegetation / terrain and oversized or
        empty meshes are skipped.
    bake_bevels(width=0.028, angle_deg=32.0, max_verts=12000) -> dict
        Context-free bmesh pass over bpy.data.meshes: bevels manifold edges whose face angle is
        >= angle_deg, preserves materials, stamps mesh["craft_bevel"] = True (idempotent),
        and returns {"meshes", "edges", "verts_before", "verts_after", "skipped", "errors"}.
        Per-mesh failures are recorded in stats["errors"] instead of raising.
"""
import math

try:
    import bpy
except ImportError:  # pure-python tests
    bpy = None

try:
    import bmesh
except ImportError:
    bmesh = None

# Template("town_<name>") meshes (townplan.TEMPLATES) + hill house templates share ONE datablock each.
TEMPLATE_MESHES = frozenset((
    "town_newari_tall", "town_newari_wide", "town_ghar_hill", "town_ghar_slate",
    "town_shop_lakeside", "town_shop_small", "town_hill_a", "town_hill_b",
))

# Batch("<name>") meshes are one mesh per material -> Blender suffixes them name, name.001, ...
PREFAB_PREFIXES = (
    "town_stall", "town_waterfront", "town_street_life", "town_aarati_pavilion",
    "town_mod_", "town_props_",
)

# Checked on the part AFTER the prefab prefix, so "town_waterfront" itself is not blocked by "water".
BLOCKED_TOKENS = ("lake", "water", "foam", "glint", "phewa", "ground", "vegetation", "terrain")

CRAFT_KEY = "craft_bevel"


def _base_name(mesh_name):
    name = str(mesh_name).strip()
    root, dot, tail = name.rpartition(".")
    if dot and tail.isdigit():
        name = root
    return name.lower()


def should_bevel(mesh_name, nverts, max_verts=12000):
    """True if a mesh datablock should receive baked bevels."""
    if not mesh_name:
        return False
    if not nverts or nverts <= 0 or nverts > max_verts:
        return False
    base = _base_name(mesh_name)
    if base in TEMPLATE_MESHES:
        return True
    for prefix in PREFAB_PREFIXES:
        if base.startswith(prefix):
            rest = base[len(prefix):]
            return not any(tok in rest for tok in BLOCKED_TOKENS)
    return False


def _bevel(bm, edges, width):
    """bmesh.ops.bevel across Blender API versions (5.x affect='EDGES', older vertex_only=False)."""
    kwargs = dict(geom=edges, offset=width, offset_type="OFFSET", segments=1,
                  profile=0.5, clamp_overlap=True)
    try:
        return bmesh.ops.bevel(bm, affect="EDGES", **kwargs)
    except TypeError:
        pass
    try:
        return bmesh.ops.bevel(bm, vertex_only=False, **kwargs)
    except TypeError:
        return bmesh.ops.bevel(bm, **kwargs)


def bake_bevels(width=0.028, angle_deg=32.0, max_verts=12000):
    """Bake angle-limited bevels into selected town meshes in place."""
    if bpy is None or bmesh is None:
        raise RuntimeError("phewa.town_bevel.bake_bevels needs Blender's bpy/bmesh")
    stats = {"meshes": 0, "edges": 0, "verts_before": 0, "verts_after": 0, "skipped": 0, "errors": []}
    width = float(width)
    if width <= 0.0:
        stats["skipped"] = len(bpy.data.meshes)
        return stats
    min_angle = math.radians(float(angle_deg))
    for me in list(bpy.data.meshes):
        try:
            if me.get(CRAFT_KEY):
                stats["skipped"] += 1
                continue
            if not should_bevel(me.name, len(me.vertices), max_verts):
                stats["skipped"] += 1
                continue
            bm = bmesh.new()
            try:
                bm.from_mesh(me)
                edges = []
                for e in bm.edges:
                    if len(e.link_faces) != 2:
                        continue
                    try:
                        ang = e.calc_face_angle(0.0)
                    except TypeError:
                        ang = e.calc_face_angle()
                    if ang >= min_angle:
                        edges.append(e)
                if not edges:
                    me[CRAFT_KEY] = True
                    stats["skipped"] += 1
                    continue
                before = len(bm.verts)
                _bevel(bm, edges, width)
                after = len(bm.verts)
                bm.to_mesh(me)
                me[CRAFT_KEY] = True          # stamp only after to_mesh succeeded
                me.update()
                stats["meshes"] += 1
                stats["edges"] += len(edges)
                stats["verts_before"] += before
                stats["verts_after"] += after
            finally:
                bm.free()
        except Exception as exc:              # keep the town build alive if one mesh fails
            stats["errors"].append((getattr(me, "name", "?"), repr(exc)))
    return stats

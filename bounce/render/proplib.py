"""Prop library (Blender side): chunky, bevelled, Roblox-style props built from code. Sizes and hand grips:
core/propinfo.py. Every builder makes its parts around a root empty: base at z = 0, front facing +y, 1 unit = 1 stud.

    root = build("cookie_jar")            # -> empty with the parts parented to it
"""
import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import sets as S

_MATS = {}


def _m(color, rough=0.5, emit=0.0, spec=0.35, metal=0.0, coat=0.0):
    if color == "glass_windshield":
        return _glass_mat()
    if metal == 0.0 and coat == 0.0 and spec == 0.35:
        key = (color, rough, emit)
    else:
        key = (color, round(rough, 3), round(emit, 3), round(spec, 3), round(metal, 3), round(coat, 3))
    m = _MATS.get(key)
    if m is not None:
        try:
            if m.name in bpy.data.materials:
                return m
        except ReferenceError:
            pass
    mname = "prop_%s" % color.strip("#") if len(key) == 3 else "prop_%s_%d" % (color.strip("#"), len(_MATS))
    m = S.mat(mname, color, rough, emit, spec)
    if m.use_nodes and (metal > 0.0 or coat > 0.0):
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            if metal > 0.0:
                bsdf.inputs["Metallic"].default_value = metal
            if coat > 0.0:
                for cname in ("Coat Weight", "Clearcoat"):
                    if cname in bsdf.inputs:
                        bsdf.inputs[cname].default_value = coat
                        break
                for rname in ("Coat Roughness", "Clearcoat Roughness"):
                    if rname in bsdf.inputs:
                        bsdf.inputs[rname].default_value = 0.08
                        break
    _MATS[key] = m
    return m


def _glass_mat():
    """Shared translucent windshield material for touring cruisers."""
    m = bpy.data.materials.get("prop_windshield")
    if m is not None:
        return m
    m = S.mat("prop_windshield", "#cfe6f2", 0.05, 0.0, 0.9)
    if m.use_nodes:
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b is not None:
            if "Alpha" in b.inputs:
                b.inputs["Alpha"].default_value = 0.30
            for nm in ("Transmission Weight", "Transmission"):
                if nm in b.inputs:
                    b.inputs[nm].default_value = 0.5
                    break
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    try:
        m.blend_method = "BLEND"
    except Exception:
        pass
    m.use_backface_culling = False
    return m


class Kit:
    def __init__(self, name):
        self.root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.name = name

    def _ob(self, bm, color, loc, rot, rough, emit, bevel, smooth, spec=0.35, metal=0.0, coat=0.0, role=None):
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        me.materials.append(_m(color, rough, emit, spec=spec, metal=metal, coat=coat))
        ob = bpy.data.objects.new(self.name + "_part", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = self.root
        ob.location = loc
        ob.rotation_euler = tuple(math.radians(a) for a in rot)
        if role:
            ob["prop_role"] = role
        if bevel:
            md = ob.modifiers.new("bevel", "BEVEL")
            md.width = bevel
            md.segments = 2
            md.limit_method = "ANGLE"
        return ob

    def box(self, size, loc, color, rot=(0, 0, 0), rough=0.5, emit=0.0, bevel=0.05,
            spec=0.35, metal=0.0, coat=0.0, role=None):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        return self._ob(bm, color, loc, rot, rough, emit, min(bevel, min(size) * 0.3), False,
                        spec=spec, metal=metal, coat=coat, role=role)

    def cyl(self, r, h, loc, color, rot=(0, 0, 0), r2=None, sides=24, rough=0.5, emit=0.0, bevel=0.03,
            spec=0.35, metal=0.0, coat=0.0, role=None):
        """Cylinder / frustum centred on loc (axis = local z before rot)."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sides, radius1=r,
                              radius2=r if r2 is None else r2, depth=h)
        return self._ob(bm, color, loc, rot, rough, emit, min(bevel, h * 0.3, r * 0.3), True,
                        spec=spec, metal=metal, coat=coat, role=role)

    def torus(self, R, r, loc, color, rot=(0, 0, 0), seg=28, ring=10, rough=0.6, emit=0.0,
              spec=0.35, metal=0.0, coat=0.0, role=None):
        bm = bmesh.new()
        rows = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            row = []
            for j in range(ring):
                b = 2 * math.pi * j / ring
                x = (R + r * math.cos(b)) * math.cos(a)
                y = (R + r * math.cos(b)) * math.sin(a)
                z = r * math.sin(b)
                row.append(bm.verts.new((x, y, z)))
            rows.append(row)
        for i in range(seg):
            for j in range(ring):
                a, b = rows[i][j], rows[(i + 1) % seg][j]
                c, d = rows[(i + 1) % seg][(j + 1) % ring], rows[i][(j + 1) % ring]
                bm.faces.new((a, b, c, d))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._ob(bm, color, loc, rot, rough, emit, 0.0, True,
                        spec=spec, metal=metal, coat=coat, role=role)

    def sphere(self, r, loc, color, scale=(1, 1, 1), rough=0.5, emit=0.0,
               spec=0.35, metal=0.0, coat=0.0, role=None, u=20, v=12):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r)
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
        return self._ob(bm, color, loc, (0, 0, 0), rough, emit, 0.0, True,
                        spec=spec, metal=metal, coat=coat, role=role)

    def lathe(self, profile, color, loc=(0, 0, 0), rot=(0, 0, 0), segs=24, rough=0.5, emit=0.0,
              spec=0.35, metal=0.0, coat=0.0, smooth=True, cap_ends=True, role=None):
        """Revolve an (r, z) profile around local +z."""
        bm = bmesh.new()
        rings = []
        for (r, z) in profile:
            if r <= 1e-5:
                rings.append([bm.verts.new((0.0, 0.0, z))])
            else:
                rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / segs),
                                            r * math.sin(2 * math.pi * i / segs), z))
                              for i in range(segs)])
        for k in range(len(rings) - 1):
            r0, r1 = rings[k], rings[k + 1]
            if len(r0) == 1 and len(r1) == segs:
                for i in range(segs):
                    bm.faces.new((r0[0], r1[(i + 1) % segs], r1[i]))
            elif len(r0) == segs and len(r1) == 1:
                for i in range(segs):
                    bm.faces.new((r0[i], r0[(i + 1) % segs], r1[0]))
            elif len(r0) == segs and len(r1) == segs:
                for i in range(segs):
                    j = (i + 1) % segs
                    bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
        if cap_ends:
            if len(rings[0]) == segs:
                bm.faces.new(tuple(reversed(rings[0])))
            if len(rings[-1]) == segs:
                bm.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._ob(bm, color, loc, rot, rough, emit, 0.0, smooth,
                        spec=spec, metal=metal, coat=coat, role=role)

    def tube(self, points, radius, color, segs=8, closed=False, caps=True, rough=0.5, emit=0.0,
             spec=0.35, metal=0.0, coat=0.0, smooth=True, role=None):
        """Sweep a circular cross-section along a 3D polyline using parallel-transport frames."""
        pts = [Vector(p) for p in points]
        n = len(pts)
        if n < 2:
            return None
        rads = radius if isinstance(radius, (list, tuple)) else [radius] * n
        bm = bmesh.new()
        rings = []
        up_prev = None
        for i in range(n):
            if closed:
                t = (pts[(i + 1) % n] - pts[(i - 1) % n]).normalized()
            elif i == 0:
                t = (pts[1] - pts[0]).normalized()
            elif i == n - 1:
                t = (pts[-1] - pts[-2]).normalized()
            else:
                t0 = (pts[i] - pts[i - 1]).normalized()
                t1 = (pts[i + 1] - pts[i]).normalized()
                t = t0 + t1
                t = t.normalized() if t.length > 1e-5 else t1
            if up_prev is None:
                ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((1.0, 0.0, 0.0))
                u = (ref - t * ref.dot(t)).normalized()
            else:
                u = up_prev - t * up_prev.dot(t)
                if u.length < 1e-5:
                    ref = Vector((0.0, 1.0, 0.0)) if abs(t.y) < 0.92 else Vector((1.0, 0.0, 0.0))
                    u = (ref - t * ref.dot(t)).normalized()
                else:
                    u.normalize()
            v = t.cross(u).normalized()
            up_prev = u
            rr = rads[i]
            ring = []
            for j in range(segs):
                a = 2 * math.pi * j / segs
                ring.append(bm.verts.new(pts[i] + u * (rr * math.cos(a)) + v * (rr * math.sin(a))))
            rings.append(ring)
        cnt = n if closed else n - 1
        for i in range(cnt):
            r0, r1 = rings[i], rings[(i + 1) % n]
            for j in range(segs):
                j2 = (j + 1) % segs
                bm.faces.new((r0[j], r0[j2], r1[j2], r1[j]))
        if caps and not closed:
            bm.faces.new(tuple(reversed(rings[0])))
            bm.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._ob(bm, color, (0, 0, 0), (0, 0, 0), rough, emit, 0.0, smooth,
                        spec=spec, metal=metal, coat=coat, role=role)

    def loft(self, sections, color, loc=(0, 0, 0), rot=(0, 0, 0), closed_ring=True, cap_ends=True,
             rough=0.5, emit=0.0, spec=0.35, metal=0.0, coat=0.0, smooth=True, role=None):
        """Loft a sequence of equal-length 3D point rings into a quad mesh."""
        bm = bmesh.new()
        rings = [[bm.verts.new(p) for p in sec] for sec in sections]
        m = len(rings[0])
        for k in range(len(rings) - 1):
            r0, r1 = rings[k], rings[k + 1]
            lim = m if closed_ring else m - 1
            for j in range(lim):
                j2 = (j + 1) % m
                bm.faces.new((r0[j], r0[j2], r1[j2], r1[j]))
        if cap_ends and closed_ring:
            bm.faces.new(tuple(reversed(rings[0])))
            bm.faces.new(tuple(rings[-1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._ob(bm, color, loc, rot, rough, emit, 0.0, smooth,
                        spec=spec, metal=metal, coat=coat, role=role)

    def merge_by_material(self):
        """Merge child meshes under self.root sharing (material, prop_role) with no bevel modifiers."""
        groups = {}
        for ob in list(self.root.children):
            if ob.type != "MESH" or ob.modifiers or len(ob.data.materials) != 1:
                continue
            key = (ob.data.materials[0], ob.get("prop_role", ""))
            groups.setdefault(key, []).append(ob)
        for (m, role), obs in groups.items():
            if len(obs) <= 1:
                continue
            bm = bmesh.new()
            for ob in obs:
                tmp = bmesh.new()
                tmp.from_mesh(ob.data)
                xf = Matrix.Translation(ob.location) @ ob.rotation_euler.to_matrix().to_4x4()
                bmesh.ops.transform(tmp, matrix=xf, verts=tmp.verts)
                vmap = {v.index: bm.verts.new(v.co) for v in tmp.verts}
                for f in tmp.faces:
                    try:
                        nf = bm.faces.new([vmap[v.index] for v in f.verts])
                        nf.smooth = f.smooth
                    except ValueError:
                        pass
                tmp.free()
                old_me = ob.data
                bpy.data.objects.remove(ob, do_unlink=True)
                bpy.data.meshes.remove(old_me, do_unlink=True)
            me = bpy.data.meshes.new(self.name + ("_" + role if role else ""))
            bm.to_mesh(me)
            bm.free()
            me.materials.append(m)
            me.update()
            ob_new = bpy.data.objects.new(self.name + ("_" + role if role else "_part"), me)
            bpy.context.scene.collection.objects.link(ob_new)
            ob_new.parent = self.root
            if role:
                ob_new["prop_role"] = role


# ------------------------------------------------------------------ hand props

def controller(k):
    k.box((1.1, 0.55, 0.32), (0, 0, 0.16), "#2b2f3a", bevel=0.12)
    for sx in (-1, 1):
        k.box((0.36, 0.5, 0.36), (sx * 0.52, -0.15, 0.16), "#2b2f3a", rot=(0, 0, sx * 18), bevel=0.14)
    k.cyl(0.11, 0.12, (-0.28, 0.08, 0.36), "#111318")                           # sticks
    k.cyl(0.11, 0.12, (0.12, -0.1, 0.36), "#111318")
    for (x, y, c) in ((0.38, 0.14, "#ef4444"), (0.48, 0.04, "#3b82f6"), (0.28, 0.04, "#22c55e"), (0.38, -0.06, "#facc15")):
        k.cyl(0.05, 0.06, (x, y, 0.34), c, bevel=0.01)
    k.box((0.3, 0.12, 0.04), (0, 0.12, 0.33), "#60a5fa", emit=0.8, bevel=0.01)  # light bar


def mug(k):
    k.cyl(0.32, 0.8, (0, 0, 0.4), "#f8fafc", sides=24)
    k.cyl(0.27, 0.05, (0, 0, 0.78), "#5b3a1e", bevel=0.0)                       # coffee
    k.torus(0.2, 0.06, (0.36, 0, 0.42), "#f8fafc", rot=(90, 0, 0))
    k.cyl(0.325, 0.12, (0, 0, 0.5), "#ef4444", bevel=0.01)                      # stripe


def knife(k):
    k.box((0.16, 0.8, 0.12), (0, -0.55, 0.06), "#3a2416", bevel=0.05)            # handle
    k.box((0.2, 0.08, 0.16), (0, -0.13, 0.06), "#9ca3af", bevel=0.02)            # bolster
    k.box((0.22, 1.05, 0.03), (0, 0.45, 0.06), "#e5e7eb", rough=0.2, bevel=0.01)  # blade
    k.box((0.12, 0.25, 0.03), (0.04, 0.95, 0.06), "#e5e7eb", rot=(0, 0, 20), rough=0.2, bevel=0.01)


def soda(k):
    k.cyl(0.26, 0.95, (0, 0, 0.475), "#dc2626", sides=24, rough=0.3)
    k.cyl(0.2, 0.05, (0, 0, 0.97), "#d1d5db", rough=0.25)
    k.cyl(0.265, 0.25, (0, 0, 0.55), "#f8fafc", bevel=0.0)                       # label band


def toothbrush(k):
    k.box((0.12, 1.2, 0.1), (0, 0, 0.05), "#38bdf8", bevel=0.04)
    k.box((0.16, 0.32, 0.12), (0, 0.55, 0.15), "#f8fafc", bevel=0.03)            # bristles
    k.box((0.14, 0.2, 0.05), (0, 0.6, 0.24), "#7dd3fc", bevel=0.02)             # toothpaste


def ticket(k):
    k.box((1.0, 0.03, 0.5), (0, 0, 0.25), "#fbbf24", bevel=0.01)
    k.box((0.04, 0.035, 0.5), (0.3, 0, 0.25), "#b45309", bevel=0.0)
    k.box((0.5, 0.035, 0.12), (-0.15, 0, 0.32), "#7c2d12", bevel=0.0)


def remote(k):
    k.box((0.36, 1.2, 0.16), (0, 0, 0.08), "#1f2937", bevel=0.08)
    k.cyl(0.07, 0.04, (0, 0.42, 0.17), "#ef4444", bevel=0.01)
    for i in range(3):
        for j in range(2):
            k.box((0.08, 0.08, 0.03), (-0.07 + j * 0.14, 0.1 - i * 0.16, 0.17), "#9ca3af", bevel=0.01)


def remote_floor(k):
    remote(k)


def cookie(k):
    k.cyl(0.28, 0.12, (0, 0, 0.06), "#c98a4b", sides=20, bevel=0.04)
    rng = random.Random(3)
    for _ in range(5):
        k.box((0.06, 0.06, 0.04), (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0.13), "#3b2314", bevel=0.01)


def pizza_slice(k):
    me = bmesh.new()
    v = [me.verts.new(p) for p in ((-0.5, 0.7, 0), (0.5, 0.7, 0), (0, -0.7, 0))]
    me.faces.new(v)
    ret = bmesh.ops.extrude_face_region(me, geom=me.faces[:])
    for vv in [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]:
        vv.co.z = 0.08
    k._ob(me, "#f59e0b", (0, 0, 0), (0, 0, 0), 0.6, 0.0, 0.02, False)
    k.box((1.0, 0.18, 0.14), (0, 0.66, 0.07), "#d97706", bevel=0.06)             # crust
    for (x, y) in ((-0.15, 0.3), (0.15, 0.25), (0.0, -0.05), (0.05, 0.45)):
        k.cyl(0.09, 0.03, (x, y, 0.1), "#b91c1c", bevel=0.0)                     # pepperoni


def homework(k):
    k.box((1.3, 1.7, 0.08), (0, 0, 0.04), "#2563eb", bevel=0.03)                 # notebook cover
    k.box((1.2, 1.6, 0.04), (0.02, 0, 0.09), "#f8fafc", bevel=0.01)
    for i in range(6):
        k.box((1.0, 0.025, 0.005), (0.05, 0.6 - i * 0.22, 0.112), "#93c5fd", bevel=0.0)
    k.box((0.08, 0.9, 0.08), (0.3, -0.1, 0.16), "#facc15", rot=(0, 0, 30), bevel=0.02)  # pencil


def homework_desk(k):
    for i, (dx, dy, r) in enumerate(((0, 0, 0), (0.25, 0.1, 12), (-0.3, -0.05, -9))):
        k.box((1.2, 1.55, 0.02), (dx, dy, 0.012 + i * 0.022), "#f8fafc", rot=(0, 0, r), bevel=0.0)
    k.box((0.08, 0.9, 0.08), (0.5, 0.2, 0.1), "#facc15", rot=(0, 0, 30), bevel=0.02)


# ------------------------------------------------------------------ table / floor props

def lamp(k):
    k.cyl(0.55, 0.15, (0, 0, 0.075), "#374151", bevel=0.05)
    k.cyl(0.08, 2.2, (0, 0, 1.25), "#9ca3af")
    k.cyl(0.65, 0.8, (0, 0, 2.7), "#fde68a", r2=0.38, rough=0.8, emit=0.6)
    k.sphere(0.2, (0, 0, 2.45), "#fff7d6", emit=2.0)


def lamp_broken(k):
    k.cyl(0.55, 0.15, (-0.6, 0.2, 0.075), "#374151", bevel=0.05)                  # base on its side
    k.cyl(0.08, 2.0, (0.2, -0.1, 0.12), "#9ca3af", rot=(0, 90, 25))               # pole lying down
    k.cyl(0.65, 0.8, (1.2, -0.4, 0.45), "#fde68a", r2=0.38, rot=(80, 0, 40), rough=0.8)   # shade tipped over
    rng = random.Random(7)
    for _ in range(6):                                                             # bulb glass shards
        s = rng.uniform(0.1, 0.22)
        k.box((s, s * 0.7, 0.03), (rng.uniform(-1.2, 1.4), rng.uniform(-1.0, 1.0), 0.02), "#e0f2fe",
              rot=(0, 0, rng.uniform(0, 90)), rough=0.15, bevel=0.0)


def mud(k):
    k.cyl(1.4, 0.04, (0, 0, 0.02), "#5b3a1e", sides=14, rough=0.9, bevel=0.0)
    k.cyl(0.8, 0.045, (1.2, 0.6, 0.022), "#4a2e17", sides=11, rough=0.9, bevel=0.0)
    for i in range(4):                                                              # muddy footprints leading off
        side = 0.35 if i % 2 else -0.35
        k.box((0.45, 0.75, 0.02), (1.6 + i * 0.75, -0.6 + side * 0.3, 0.012), "#5b3a1e", rot=(0, 0, -70), rough=0.9,
              bevel=0.0)


def cookie_jar(k):
    k.cyl(0.6, 1.2, (0, 0, 0.6), "#bfe3f5", rough=0.15, sides=28)                  # glass
    k.cyl(0.66, 0.2, (0, 0, 1.3), "#b45309", sides=28)                             # lid
    k.sphere(0.16, (0, 0, 1.48), "#92400e")
    k.box((0.7, 0.04, 0.35), (0, 0.6, 0.65), "#fef3c7", bevel=0.02)                # label
    k.box((0.5, 0.045, 0.08), (0, 0.61, 0.7), "#b45309", bevel=0.0)


def plates_broken(k):
    rng = random.Random(11)
    for _ in range(9):
        s = rng.uniform(0.3, 0.7)
        x, y = rng.uniform(-1.4, 1.4), rng.uniform(-1.1, 1.1)
        k.box((s, s * 0.6, 0.05), (x, y, 0.03), "#f8fafc", rot=(rng.uniform(-8, 8), 0, rng.uniform(0, 180)), rough=0.7,
              bevel=0.01)
        k.box((s * 0.9, 0.04, 0.055), (x, y + s * 0.25, 0.035), "#2563eb", rot=(0, 0, rng.uniform(0, 180)), bevel=0.0)
    k.cyl(0.5, 0.06, (1.0, -0.8, 0.03), "#f8fafc", r2=0.4, rough=0.7)               # one plate still whole


def tray(k):
    k.box((1.8, 1.3, 0.1), (0, 0, 0.05), "#ff7a59", bevel=0.05)
    for sx in (-1, 1):
        k.box((0.08, 1.3, 0.16), (sx * 0.86, 0, 0.12), "#e8663f", bevel=0.03)
    k.cyl(0.35, 0.08, (-0.45, 0.15, 0.14), "#f8fafc", rough=0.6)                     # plate
    k.sphere(0.24, (-0.45, 0.15, 0.24), "#fbbf24", scale=(1, 1, 0.5))               # mac and cheese
    k.box((0.55, 0.4, 0.22), (0.35, 0.25, 0.21), "#7cb342", bevel=0.06)              # salad cup
    k.box((0.3, 0.3, 0.45), (0.45, -0.35, 0.32), "#f8fafc", bevel=0.05)              # milk carton
    k.box((0.31, 0.31, 0.12), (0.45, -0.35, 0.4), "#3b82f6", bevel=0.02)
    k.box((0.5, 0.35, 0.1), (-0.3, -0.35, 0.15), "#c98a4b", bevel=0.04)              # cookie


def plate_stack(k):
    for i in range(5):
        k.cyl(0.75, 0.08, (0, 0, 0.05 + i * 0.1), "#f8fafc", r2=0.65, rough=0.7)
        k.cyl(0.76, 0.02, (0, 0, 0.08 + i * 0.1), "#60a5fa", bevel=0.0)


def pizza_box(k):
    k.box((2.4, 2.4, 0.3), (0, 0, 0.15), "#d4a373", rough=0.8)
    k.box((2.4, 0.06, 2.4), (0, -1.2, 1.3), "#d4a373", rot=(-15, 0, 0), rough=0.8)  # open lid
    k.box((1.2, 0.07, 0.5), (0, -1.22, 1.6), "#dc2626", rot=(-15, 0, 0), rough=0.8)
    k.cyl(1.05, 0.08, (0, 0, 0.34), "#d97706")
    k.cyl(0.95, 0.06, (0, 0, 0.39), "#f59e0b")
    for a in range(8):
        r = 0.55 if a % 2 else 0.3
        k.cyl(0.13, 0.04, (r * math.cos(a), r * math.sin(a), 0.43), "#b91c1c", bevel=0.0)


def nest(k):
    for i in range(3):
        k.torus(0.7 - i * 0.05, 0.16, (0, 0, 0.18 + i * 0.13), ("#7a5230", "#8b6238", "#6b4423")[i])
    k.cyl(0.62, 0.12, (0, 0, 0.12), "#6b4423")
    for (x, y) in ((-0.18, 0.1), (0.15, 0.12), (0.0, -0.18)):
        k.sphere(0.17, (x, y, 0.32), "#bfdbfe", scale=(1, 1, 1.3))                   # eggs


def night_light(k):
    k.box((0.5, 0.15, 0.5), (0, 0, 0.25), "#f8fafc", bevel=0.06)
    k.sphere(0.2, (0, 0.1, 0.3), "#fff3a0", scale=(1, 0.6, 1), emit=4.0)


def console(k):
    k.box((3.0, 1.4, 1.2), (0, 0, 0.6), "#8b5a2b", rough=0.7)                    # TV stand
    k.box((2.8, 0.25, 1.6), (0, -0.2, 2.0), "#111318", rough=0.3, bevel=0.06)     # TV
    k.box((2.5, 0.05, 1.35), (0, -0.06, 2.0), "#38bdf8", emit=1.2, bevel=0.0)     # game on screen
    k.box((1.6, 0.06, 0.35), (0, -0.04, 2.25), "#22c55e", emit=1.4, bevel=0.0)
    k.box((0.9, 0.8, 0.25), (0.6, 0.1, 1.33), "#f8fafc", bevel=0.06)              # console


def skateboard(k):
    k.box((0.8, 2.6, 0.08), (0, 0, 0.36), "#7c3aed", bevel=0.04)
    k.box((0.78, 2.4, 0.01), (0, 0, 0.405), "#1f2937", bevel=0.0)                 # grip tape
    for y in (-0.85, 0.85):
        k.box((0.6, 0.12, 0.12), (0, y, 0.26), "#9ca3af", bevel=0.02)
        for x in (-0.33, 0.33):
            k.cyl(0.12, 0.12, (x, y, 0.13), "#facc15", rot=(0, 90, 0))


def bike(k):
    for y in (-1.6, 1.6):
        k.torus(0.8, 0.12, (0, y, 0.92), "#111318", rot=(0, 90, 0))
        k.cyl(0.08, 0.2, (0, y, 0.92), "#9ca3af", rot=(0, 90, 0))
        for a in range(0, 180, 45):                                                   # spokes
            k.box((0.03, 1.5, 0.03), (0, y, 0.92), "#d1d5db", rot=(a, 0, 0), bevel=0.0)
    col = "#ef4444"
    k.box((0.14, 2.1, 0.14), (0, 0.1, 1.75), col, rot=(-8, 0, 0), bevel=0.05)        # top tube
    k.box((0.14, 1.8, 0.14), (0, -0.6, 1.25), col, rot=(38, 0, 0), bevel=0.05)        # down tube
    k.box((0.14, 0.14, 1.3), (0, -0.55, 1.55), col, rot=(-15, 0, 0), bevel=0.05)      # seat tube
    k.box((0.14, 0.14, 1.2), (0, 1.35, 1.45), col, rot=(18, 0, 0), bevel=0.05)        # fork
    k.box((0.4, 0.8, 0.14), (0, -0.75, 2.27), "#1f2937", bevel=0.06)                   # seat
    k.box((1.4, 0.12, 0.12), (0, 1.15, 2.2), "#1f2937", bevel=0.04)                    # handlebar
    k.cyl(0.18, 0.2, (0, -0.1, 0.92), "#9ca3af", rot=(0, 90, 0))                        # pedals hub


def swing_set(k):
    wood, rope = "#8b5a2b", "#d6c4a8"
    for x in (-4.8, 4.8):
        for dy in (-1.6, 1.6):
            k.box((0.35, 0.35, 7.3), (x, dy * 0.5, 3.4), wood, rot=(math.degrees(math.atan2(dy, 7.0)) * -1, 0, 0),
                  bevel=0.06)
    k.box((10.0, 0.4, 0.4), (0, 0, 6.9), wood, bevel=0.06)
    for x in (-2.2, 2.2):
        for dx in (-0.55, 0.55):
            k.cyl(0.05, 5.2, (x + dx, 0, 4.25), rope, sides=8)
        k.box((1.4, 0.6, 0.12), (x, 0, 1.6), "#ef4444" if x < 0 else "#3b82f6", bevel=0.04)   # seats


def bleachers(k):
    for i in range(4):
        z = 0.9 + i * 1.0
        y = 2.0 - i * 1.3
        k.box((12.0, 1.0, 0.18), (0, y, z), "#cbd5e1", rough=0.3, bevel=0.03)              # bench plank
        k.box((12.0, 0.12, z - 0.1), (0, y + 0.55, (z - 0.1) / 2), "#64748b", bevel=0.0)      # riser
    for x in (-5.8, -2, 2, 5.8):
        k.box((0.2, 5.4, 0.2), (x, 0.0, 2.2), "#475569", rot=(-37, 0, 0), bevel=0.03)


def stairs(k):
    for i in range(6):
        k.box((5.0, 1.0, 0.5 * (i + 1)), (0, 2.5 - i * 1.0, 0.25 * (i + 1)), "#d6d3d1", rough=0.8, bevel=0.04)
    for x in (-2.6, 2.6):
        k.box((0.15, 6.4, 0.15), (x, 0, 3.4), "#9ca3af", rot=(-26, 0, 0), bevel=0.04)       # rails
        for i in range(4):
            k.box((0.12, 0.12, 1.2), (x, 2.2 - i * 1.6, 0.5 * (2 + i * 1.6) + 0.6), "#9ca3af", bevel=0.03)


# ------------------------------------------------------------------ cooties props (2026-11-19)

def marker(k):
    # chunky cartoon marker (about 1.7x real size, so it reads in a medium shot)
    k.cyl(0.24, 1.9, (0, 0, 0.95), "#f8fafc", sides=16, bevel=0.05)                    # barrel
    k.cyl(0.26, 0.7, (0, 0, 2.15), "#16a34a", sides=16, bevel=0.05)                     # cap
    k.cyl(0.25, 0.3, (0, 0, 0.6), "#16a34a", sides=16, bevel=0.03)                      # colour band
    k.cyl(0.11, 0.24, (0, 0, 2.62), "#16a34a", r2=0.04, sides=12, bevel=0.0)            # nib


def pool_noodle(k):
    k.cyl(0.32, 5.0, (0, 1.9, 0.32), "#f472b6", rot=(90, 0, 0), sides=10, rough=0.7, bevel=0.06)
    k.cyl(0.12, 5.02, (0, 1.9, 0.32), "#be185d", rot=(90, 0, 0), sides=10, bevel=0.0)   # hollow core


def oven_mitt(k):
    k.box((0.75, 0.6, 1.0), (0, 0, 0.5), "#ef4444", rough=0.9, bevel=0.22)
    k.box((0.3, 0.45, 0.55), (0.42, 0.05, 0.62), "#ef4444", rot=(0, 25, 0), rough=0.9, bevel=0.12)  # thumb
    k.box((0.8, 0.65, 0.25), (0, 0, 0.05), "#fde68a", rough=0.9, bevel=0.08)            # cuff


def mailbag(k):
    k.box((1.5, 0.6, 1.2), (0, 0, 0.6), "#1e3a8a", rough=0.8, bevel=0.15)
    k.box((1.52, 0.62, 0.45), (0, 0.02, 1.0), "#1e40af", rough=0.8, bevel=0.1)          # flap
    for i, c in enumerate(("#f8fafc", "#fde68a", "#f8fafc")):                            # letters poking out
        k.box((0.5, 0.06, 0.4), (-0.4 + i * 0.4, -0.1, 1.3), c, rot=(0, 0, 6 - i * 6), bevel=0.01)


def microphone(k):
    k.cyl(0.6, 0.12, (0, 0, 0.06), "#1f2937", sides=20)
    k.cyl(0.07, 4.2, (0, 0, 2.15), "#4b5563", sides=10, bevel=0.0)
    k.cyl(0.12, 0.6, (0, 0.1, 4.35), "#111827", rot=(-25, 0, 0), sides=12)
    k.sphere(0.2, (0, 0.25, 4.65), "#9ca3af", rough=0.3)


def guitar(k):
    """Chunky acoustic guitar held upright: body, sound hole, bridge, neck, headstock."""
    k.box((1.7, 0.5, 1.9), (0, 0, 1.05), "#b06a2e", bevel=0.12)          # body
    k.box((1.25, 0.45, 0.8), (0, 0, 2.05), "#b06a2e", bevel=0.1)          # upper bout
    k.cyl(0.42, 0.1, (0, 0.27, 1.35), "#241407", rot=(90, 0, 0), sides=20)  # sound hole
    k.box((0.95, 0.12, 0.25), (0, 0.3, 0.72), "#5b3a1a", bevel=0.02)      # bridge
    k.box((0.38, 0.3, 1.5), (0.42, 0, 2.75), "#6b4423", rot=(0, 0, -8), bevel=0.03)   # neck
    k.box((0.45, 0.25, 0.6), (0.62, 0, 3.4), "#6b4423", rot=(0, 0, -8), bevel=0.03)   # headstock
    k.box((0.07, 0.06, 2.3), (0.05, 0.3, 1.9), "#d9d9d9", bevel=0.0)      # strings


def soccer_ball(k):
    k.sphere(0.65, (0, 0, 0.65), "#f8fafc", rough=0.4)
    for i in range(12):                                   # small dark patches spread over the whole ball
        th = math.acos(1 - 2 * (i + 0.5) / 12)
        ph = math.pi * (1 + 5 ** 0.5) * i
        x, y, z = math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)
        k.sphere(0.13, (0.6 * x, 0.6 * y, 0.65 + 0.6 * z), "#111827", rough=0.4)


def cereal_bowl(k):
    k.cyl(0.65, 0.5, (0, 0, 0.25), "#60a5fa", r2=0.8, sides=24, bevel=0.04)
    k.cyl(0.72, 0.06, (0, 0, 0.47), "#fef3c7", sides=24, bevel=0.0)                     # milk
    for i in range(9):
        a = i * 0.7
        k.torus(0.1, 0.04, (math.cos(a) * 0.4 * (i % 3) / 2, math.sin(a) * 0.4 * (i % 3) / 2, 0.52),
                ("#f59e0b", "#ef4444", "#22c55e")[i % 3], seg=10, ring=6)
    k.box((0.12, 1.1, 0.06), (0.35, 0.2, 0.62), "#d1d5db", rot=(20, 0, 30), rough=0.25, bevel=0.02)  # spoon


def wedding_arch(k):
    for x in (-3.4, 3.4):
        k.box((0.4, 0.4, 6.0), (x, 0, 3.0), "#f8fafc", bevel=0.08)
    for i in range(9):                                                                   # arched top
        a = math.radians(180 * i / 8)
        k.box((0.5, 0.5, 0.9), (-3.4 * math.cos(a), 0, 6.0 + 1.6 * math.sin(a)), "#f8fafc", rot=(0, -90 + 180 * i / 8, 0), bevel=0.08)
    for i in range(14):                                                                  # flowers
        a = math.radians(180 * i / 13)
        k.sphere(0.32, (-3.4 * math.cos(a), 0.25, 6.0 + 1.6 * math.sin(a)), ("#f9a8d4", "#fde68a", "#f8fafc")[i % 3])
    for x in (-3.4, 3.4):
        for j in range(4):
            k.sphere(0.28, (x, 0.25, 1.2 + j * 1.3), ("#f9a8d4", "#86efac")[j % 2])


def rocking_chair(k):
    wood = "#92400e"
    for x in (-0.9, 0.9):
        k.box((0.2, 2.6, 0.2), (x, 0, 0.15), wood, rot=(0, 0, 0), bevel=0.06)           # rockers
        k.box((0.2, 0.2, 1.4), (x, 0.8, 0.85), wood, bevel=0.05)
        k.box((0.2, 0.2, 3.4), (x, -0.8, 1.9), wood, rot=(-8, 0, 0), bevel=0.05)
        k.box((0.18, 1.6, 0.18), (x, 0.05, 2.3), wood, bevel=0.05)                     # arms
    k.box((2.0, 1.8, 0.25), (0, 0, 1.55), wood, bevel=0.06)                             # seat
    k.box((1.6, 0.18, 2.0), (0, -0.85, 2.9), wood, rot=(-8, 0, 0), bevel=0.06)          # back
    k.box((1.7, 1.5, 0.2), (0, 0.05, 1.75), "#dc2626", rough=0.9, bevel=0.08)           # cushion


def shelf_photo(k):
    k.box((3.0, 0.9, 0.18), (0, 0, 0), "#a16207", bevel=0.04)
    k.box((1.0, 0.12, 1.2), (-0.6, 0.0, 0.7), "#78350f", rot=(-8, 0, 0), bevel=0.04)    # frame
    k.box((0.8, 0.04, 1.0), (-0.6, 0.07, 0.7), "#93c5fd", rot=(-8, 0, 0), bevel=0.0)    # photo
    k.box((0.3, 0.05, 0.45), (-0.6, 0.1, 0.6), "#ef4444", rot=(-8, 0, 0), bevel=0.0)    # kid in the photo
    k.box((0.22, 0.05, 0.22), (-0.6, 0.1, 0.92), "#facc15", rot=(-8, 0, 0), bevel=0.0)


def sandbox(k):
    for (sx, sy, x, y) in ((9.0, 0.6, 0, 3.9), (9.0, 0.6, 0, -3.9), (0.6, 8.4, 4.2, 0), (0.6, 8.4, -4.2, 0)):
        k.box((sx, sy, 0.9), (x, y, 0.45), "#a16207", rough=0.8, bevel=0.08)
    k.box((7.8, 7.2, 0.5), (0, 0, 0.3), "#f2d48a", rough=1.0, bevel=0.0)                # sand
    k.box((1.0, 1.0, 0.8), (-2.5, 1.5, 0.75), "#ef4444", rot=(0, 0, 20), bevel=0.12)    # toy bucket
    k.box((0.4, 1.2, 0.15), (2.0, -1.8, 0.6), "#3b82f6", rot=(10, 0, -30), bevel=0.05)  # spade
    for i in range(5):                                                                   # mounds
        k.sphere(0.9, (-2.6 + i * 1.3, -0.6 + (i % 2) * 1.4, 0.45), "#ebc877", scale=(1, 1, 0.45), rough=1.0)


def slide(k):
    k.box((3.0, 3.0, 0.3), (0, -3.0, 5.0), "#f59e0b", bevel=0.08)                       # deck
    for (x, y) in ((-1.4, -4.4), (1.4, -4.4), (-1.4, -1.6), (1.4, -1.6)):
        k.cyl(0.18, 5.0, (x, y, 2.5), "#2563eb", sides=12)
    for i in range(6):                                                                   # ladder
        k.box((2.0, 0.2, 0.2), (0, -4.6, 0.8 * (i + 1)), "#2563eb", bevel=0.05)
    k.box((2.4, 8.0, 0.25), (0, 2.4, 2.6), "#ef4444", rot=(-35, 0, 0), bevel=0.06)       # chute
    for x in (-1.25, 1.25):
        k.box((0.18, 8.0, 0.6), (x, 2.4, 2.9), "#dc2626", rot=(-35, 0, 0), bevel=0.05)
    for x in (-1.4, 1.4):
        k.box((0.15, 3.0, 0.15), (x, -3.0, 6.2), "#2563eb", bevel=0.04)                 # rails


def jungle_gym(k):
    blue, yel = "#2563eb", "#facc15"
    for x in (-3.0, 0.0, 3.0):
        for y in (-1.5, 1.5):
            k.cyl(0.14, 5.0, (x, y, 2.5), blue, sides=10)
    for z in (1.6, 3.2, 4.8):
        for y in (-1.5, 1.5):
            k.cyl(0.11, 6.0, (0, y, z), yel, rot=(0, 90, 0), sides=10)
        for x in (-3.0, 0.0, 3.0):
            k.cyl(0.11, 3.0, (x, 0, z), yel, rot=(90, 0, 0), sides=10)


def exam_bed(k):
    k.box((2.6, 6.0, 0.5), (0, 0, 2.6), "#93c5fd", rough=0.7, bevel=0.12)                # padded top
    k.box((2.7, 6.1, 0.2), (0, 0, 2.3), "#e5e7eb", bevel=0.05)
    for (x, y) in ((-1.1, -2.6), (1.1, -2.6), (-1.1, 2.6), (1.1, 2.6)):
        k.box((0.25, 0.25, 2.2), (x, y, 1.1), "#9ca3af", bevel=0.04)
    k.box((2.4, 1.6, 0.2), (0, -2.3, 3.1), "#bfdbfe", rot=(-20, 0, 0), bevel=0.08)       # pillow end
    k.box((2.5, 5.8, 0.04), (0, 0.3, 2.87), "#f8fafc", rough=0.9, bevel=0.0)           # paper sheet


def medical_cabinet(k):
    k.box((4.0, 1.6, 3.2), (0, 0, 1.6), "#f8fafc", bevel=0.06)
    k.box((4.1, 1.7, 0.15), (0, 0, 3.25), "#cbd5e1", bevel=0.04)
    for x in (-1.0, 1.0):
        k.box((1.85, 0.06, 2.8), (x, 0.82, 1.6), "#e2e8f0", bevel=0.02)
        k.box((0.12, 0.1, 0.6), (x * 0.2, 0.88, 1.8), "#94a3b8", bevel=0.02)
    k.box((1.2, 0.1, 1.2), (0, 0.85, 4.6), "#f8fafc", bevel=0.04)                       # red cross sign
    k.box((0.8, 0.12, 0.25), (0, 0.9, 4.6), "#ef4444", bevel=0.0)
    k.box((0.25, 0.12, 0.8), (0, 0.9, 4.6), "#ef4444", bevel=0.0)
    k.cyl(0.3, 0.7, (1.3, 0, 3.7), "#fbbf24", sides=12)                                  # jar of lollipops
    for i in range(4):
        k.sphere(0.13, (1.15 + i * 0.1, 0.1 * (i % 2), 4.25), ("#ef4444", "#22c55e", "#3b82f6", "#f472b6")[i])



# ------------------------------------------------------------------ the maze (2026-11-20)

STONE, STONE2, GROOVE, IVY = "#8a8e93", "#9da0a3", "#55595e", "#2f8f3a"


def maze_door(k):
    """One leaf of the great gate: a 36-stud stone slab with iron bands (slides sideways to shut)."""
    k.box((7.4, 2.0, 36.0), (0, 0, 18.0), STONE, rough=0.9, bevel=0.1)
    for z in range(3, 36, 3):
        k.box((7.5, 2.06, 0.18), (0, 0, z), GROOVE, rough=0.9, bevel=0.0)
    for z in (6.0, 18.0, 30.0):
        k.box((7.6, 2.3, 0.8), (0, 0, z), "#3a3f47", rough=0.45, bevel=0.06)
        for x in (-2.8, 0.0, 2.8):
            k.sphere(0.28, (x, 1.18, z), "#2b2f36", rough=0.4)
    k.box((1.2, 0.3, 14.0), (2.4, 1.05, 22.0), IVY, rough=0.9, bevel=0.05)


def maze_slab(k):
    """A moving maze wall segment, 16 long x 3 thick x 36 tall (slides across a hall at night)."""
    k.box((16.0, 3.0, 36.0), (0, 0, 18.0), STONE, rough=0.9, bevel=0.1)
    for z in range(3, 36, 3):
        k.box((16.1, 3.06, 0.18), (0, 0, z), GROOVE, rough=0.9, bevel=0.0)
    k.box((16.6, 3.6, 0.8), (0, 0, 36.4), "#b9bcbf", rough=0.85, bevel=0.05)
    k.box((16.5, 3.5, 1.2), (0, 0, 0.6), "#3f7d36", rough=0.95, bevel=0.05)
    for (x, L) in ((-5.0, 16.0), (3.5, 11.0)):
        k.box((2.2, 3.4, L), (x, 0, 36 - L / 2), IVY, rough=0.9, bevel=0.05)


def door_leaf(k):
    """The tiny door's wooden leaf, hinged at x = 0 and extending to +x (swing it with path yaw)."""
    k.box((3.5, 0.3, 5.5), (1.8, 0, 2.75), "#7c4a24", rough=0.7, bevel=0.06)
    for z in (1.0, 4.4):
        k.box((3.6, 0.42, 0.35), (1.8, 0, z), "#3a3f47", rough=0.45, bevel=0.04)
    k.sphere(0.2, (3.1, 0.28, 2.7), "#facc15", rough=0.3)


def statue_broken(k):
    """A broken stone statue on a pedestal: legs and half a torso standing, the head on the ground."""
    k.box((4.0, 4.0, 2.4), (0, 0, 1.2), STONE2, rough=0.9, bevel=0.15)
    k.box((4.4, 4.4, 0.4), (0, 0, 2.5), STONE, rough=0.9, bevel=0.1)
    for x in (-0.6, 0.6):
        k.box((1.0, 1.0, 3.0), (x, 0, 4.2), STONE2, rough=0.9, bevel=0.1)
    k.box((2.4, 1.2, 2.0), (0, 0, 6.6), STONE2, rough=0.9, bevel=0.1)
    k.box((1.2, 1.1, 0.8), (-0.4, 0.1, 7.9), STONE2, rot=(0, 25, 10), rough=0.9, bevel=0.1)
    k.box((1.0, 1.0, 1.0), (1.5, 0.2, 3.2), STONE2, rot=(30, 10, 0), rough=0.9, bevel=0.1)
    k.box((1.6, 1.6, 1.6), (2.6, 2.0, 0.8), STONE2, rot=(15, 0, 35), rough=0.9, bevel=0.2)
    for x in (2.3, 2.9):
        k.box((0.3, 0.1, 0.3), (x, 2.75, 1.05), "#3b3f45", rot=(15, 0, 35), rough=0.9, bevel=0.0)
    k.box((1.5, 0.35, 6.0), (-1.4, 2.0, 4.0), IVY, rough=0.9, bevel=0.05)


def puddle(k):
    """A dark, shiny puddle with two ripple rings (the stomps make it ripple)."""
    k.cyl(2.2, 0.05, (0, 0, 0.04), "#1e3a5f", rough=0.05, bevel=0.0, sides=28)
    k.cyl(1.4, 0.06, (0.4, -0.5, 0.045), "#27507d", rough=0.04, bevel=0.0, sides=24)
    k.torus(1.0, 0.05, (0.3, 0.2, 0.08), "#9cc3e6", rough=0.1)
    k.torus(1.6, 0.04, (0.3, 0.2, 0.08), "#7ea7cf", rough=0.1)


def fallen_slab(k):
    """A big wall slab fallen against the wall behind it (-y), leaving a low gap underneath to hide in."""
    k.box((9.0, 1.6, 9.5), (0, -1.8, 3.6), STONE, rot=(-48, 0, 0), rough=0.9, bevel=0.12)
    for (x, y, sz) in ((-4.0, 1.2, 1.2), (4.2, 0.8, 1.0), (3.4, 2.0, 0.7), (-3.0, 2.1, 0.6)):
        k.box((sz, sz, sz), (x, y, sz / 2), STONE2, rot=(0, 0, 25), rough=0.9, bevel=0.1)
    k.box((2.0, 0.4, 5.0), (-2.5, -0.2, 6.0), IVY, rot=(-48, 0, 0), rough=0.9, bevel=0.05)


def _maze_lines(k, w, h, y, z0, color="#3b2f2f", seed=3):
    r = random.Random(seed)
    for i in range(7):
        horiz = r.random() < 0.5
        L = r.uniform(0.25, 0.7) * (w if horiz else h)
        x, z = r.uniform(-w / 2 + 0.1, w / 2 - 0.1), r.uniform(z0 - h / 2 + 0.1, z0 + h / 2 - 0.1)
        sx, sz = (L, 0.05) if horiz else (0.05, L)
        x = max(-w / 2 + sx / 2, min(w / 2 - sx / 2, x))
        z = max(z0 - h / 2 + sz / 2, min(z0 + h / 2 - sz / 2, z))
        k.box((sx, 0.02, sz), (x, y, z), color, rough=0.8, bevel=0.0)


def map_paper(k):
    """A hand-drawn paper map of the maze (held up in the fist, face toward +y)."""
    k.box((1.5, 0.04, 1.15), (0, 0, 0.58), "#f3e3bf", rough=0.85, bevel=0.0)
    _maze_lines(k, 1.4, 1.05, 0.03, 0.58)


def map_stack(k):
    """A tall wobbly stack of paper maps (stack several to reach a ceiling)."""
    r = random.Random(9)
    z = 0.0
    while z < 9.6:
        t = r.uniform(0.25, 0.6)
        k.box((2.4, 1.8, t), (r.uniform(-0.15, 0.15), r.uniform(-0.12, 0.12), z + t / 2),
              r.choice(("#f3e3bf", "#efe0bb", "#f8ecd0", "#e9d6aa")), rot=(0, 0, r.uniform(-6, 6)), rough=0.9, bevel=0.0)
        z += t
    k.box((2.0, 0.02, 1.4), (0.1, 0.92, 9.0), "#f3e3bf", rot=(70, 0, 8), rough=0.9, bevel=0.0)


def map_pile(k):
    """Maps spread on a desk, the same corner circled in red on every one (top at z ~0.3)."""
    r = random.Random(4)
    for i in range(6):
        x, y = r.uniform(-1.1, 1.1), r.uniform(-0.6, 0.6)
        k.box((1.5, 1.15, 0.04), (x, y, 0.05 + i * 0.045), "#f3e3bf", rot=(0, 0, r.uniform(-20, 20)), rough=0.9, bevel=0.0)
        k.torus(0.18, 0.025, (x + 0.45, y - 0.3, 0.09 + i * 0.045), "#dc2626", rough=0.6)


def pizza_box_open(k):
    """An open pizza box, lid up, completely empty except crumbs."""
    k.box((2.4, 2.4, 0.3), (0, 0, 0.15), "#d4a373", rough=0.8)
    k.box((2.2, 2.2, 0.04), (0, 0, 0.31), "#c08a5a", rough=0.85, bevel=0.0)
    k.box((2.4, 0.06, 2.4), (0, -1.2, 1.3), "#d4a373", rot=(-15, 0, 0), rough=0.8)
    k.box((1.2, 0.07, 0.5), (0, -1.22, 1.6), "#dc2626", rot=(-15, 0, 0), rough=0.8)
    for (x, y) in ((0.3, 0.2), (-0.5, -0.1), (0.1, -0.6)):
        k.box((0.12, 0.12, 0.06), (x, y, 0.35), "#b45309", rough=0.9, bevel=0.0)


def present(k):
    k.box((1.3, 1.3, 1.3), (0, 0, 0.65), "#e0242c", bevel=0.06)
    k.box((0.32, 1.36, 0.1), (0, 0, 1.32), "#ffffff", bevel=0.01)
    k.box((1.36, 0.32, 0.1), (0, 0, 1.32), "#ffffff", bevel=0.01)
    k.box((0.3, 0.16, 0.22), (-0.22, 0, 1.42), "#ffd23f", rot=(0, 0, 25), bevel=0.03)
    k.box((0.3, 0.16, 0.22), (0.22, 0, 1.42), "#ffd23f", rot=(0, 0, -25), bevel=0.03)


def finish_ribbon(k):
    """Two posts with a finish banner on top and a ribbon across (race finish line)."""
    for x in (-4.0, 4.0):
        k.box((0.35, 0.35, 4.6), (x, 0, 2.3), "#f8fafc", rough=0.5, bevel=0.05)
    k.box((8.4, 0.2, 1.0), (0, 0, 4.3), "#16a34a", rough=0.6, bevel=0.05)
    k.box((8.0, 0.06, 0.14), (0, 0, 2.7), "#ef4444", rough=0.6, bevel=0.0)
    for x in range(-3, 4):
        k.box((0.45, 0.22, 0.45), (x * 1.1, 0.02, 4.3), "#111827" if x % 2 else "#ffffff", rough=0.6, bevel=0.0)


def doorway(k):
    """Free-standing wooden door in a frame (no house): posts, lintel, slab, knob, hinges."""
    wood, dark = "#8a5a33", "#6b4423"
    for sx in (-2.1, 2.1):
        k.box((0.6, 0.7, 7.8), (sx, 0, 3.9), wood, bevel=0.04)
    k.box((4.8, 0.7, 0.7), (0, 0, 7.55), wood, bevel=0.04)
    k.box((3.6, 0.25, 7.0), (0, 0, 3.5), "#7a4a26", bevel=0.03)
    for pz in (2.1, 4.9):
        k.box((2.6, 0.1, 2.3), (0, 0.18, pz), dark, bevel=0.02)
    k.sphere(0.32, (1.35, 0.35, 3.4), "#d4a017", rough=0.3)
    k.sphere(0.32, (1.35, -0.35, 3.4), "#d4a017", rough=0.3)
    for hz in (2.0, 5.5):
        k.box((0.3, 0.3, 0.5), (-1.75, 0, hz), "#374151", bevel=0.01)


def router(k):
    """Wi-Fi router: dark base, two antennas, green LED."""
    k.box((1.7, 1.1, 0.4), (0, 0, 0.2), "#22262e", bevel=0.05)
    k.box((1.5, 0.9, 0.15), (0, 0, 0.47), "#2f3642", bevel=0.03)
    for sx in (-0.6, 0.6):
        k.cyl(0.05, 1.6, (sx, -0.1, 1.15), "#9ca3af", rot=(-15, 0, 0), sides=8, bevel=0.0)
    k.box((0.22, 0.06, 0.22), (0.4, 0.57, 0.28), "#22ff88", emit=2.0, bevel=0.0)
    k.box((0.22, 0.06, 0.22), (-0.1, 0.57, 0.28), "#22ff88", emit=2.0, bevel=0.0)


def clipboard(k):
    """Clipboard: board, paper, metal clip."""
    k.box((1.3, 0.08, 1.9), (0, 0, 0.95), "#9a6a38", bevel=0.02)
    k.box((1.1, 0.05, 1.6), (0, 0.07, 0.9), "#f8fafc", bevel=0.0)
    k.box((0.5, 0.14, 0.3), (0, 0.05, 1.8), "#9ca3af", bevel=0.01)


def extinguisher(k):
    """Fire extinguisher: red cylinder, black top, hose."""
    k.cyl(0.34, 1.15, (0, 0, 0.65), "#d9262c", sides=16)
    k.cyl(0.1, 0.3, (0, 0, 1.35), "#374151", sides=10)
    k.box((0.5, 0.12, 0.12), (0.1, 0, 1.55), "#111827", bevel=0.01)
    k.torus(0.28, 0.05, (0.32, 0, 1.05), "#111827", rot=(0, 90, 0))


def fridge(k):
    """Tall fridge: body, freezer/fridge doors, handles, feet."""
    k.box((2.3, 1.7, 5.2), (0, 0, 2.65), "#cfe3ee", rough=0.35, bevel=0.06)
    k.box((2.1, 0.08, 1.5), (0, 0.88, 4.3), "#e6f2f8", bevel=0.02)
    k.box((2.1, 0.08, 3.2), (0, 0.88, 1.9), "#dcecf5", bevel=0.02)
    k.cyl(0.06, 1.4, (-0.85, 0.98, 2.6), "#7d8a96", sides=10, bevel=0.0)
    k.cyl(0.06, 1.0, (-0.85, 0.98, 4.1), "#7d8a96", sides=10, bevel=0.0)
    for sx in (-0.9, 0.9):
        k.box((0.3, 0.3, 0.25), (sx, 0.5, 0.12), "#374151", bevel=0.0)


def tangerine(k):
    """Jeju tangerine: orange sphere, brown stem, green leaf."""
    k.sphere(0.42, (0, 0, 0.42), "#f97316", scale=(1, 1, 0.88), rough=0.45)
    k.cyl(0.05, 0.22, (0, 0, 0.85), "#7c4a21", sides=8, bevel=0.0)
    k.box((0.5, 0.16, 0.05), (0.22, 0, 0.92), "#3f9e4d", rot=(0, 18, 25), bevel=0.02)


def cabbage(k):
    """Market cabbage: pale green layered sphere with two outer leaves."""
    k.sphere(0.52, (0, 0, 0.46), "#a8d08d", scale=(1, 1, 0.85), rough=0.6)
    k.sphere(0.38, (0.1, 0.08, 0.62), "#cdeac0", scale=(1, 1, 0.8), rough=0.6)
    k.box((0.7, 0.08, 0.4), (-0.35, -0.3, 0.3), "#7fb35a", rot=(12, 0, 30), bevel=0.03)
    k.box((0.7, 0.08, 0.4), (0.35, 0.3, 0.3), "#7fb35a", rot=(-12, 0, -150), bevel=0.03)


def default_cube(k):
    """Blender Default Cube: grey cube with darker edge beams (base at z=0, 2 units tall; scale up in plan)."""
    k.box((2.0, 2.0, 2.0), (0, 0, 1.0), "#8a8f98", rough=0.6, bevel=0.02)
    edge = "#4b5058"
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((0.22, 0.22, 2.16), (sx * 1.0, sy * 1.0, 1.0), edge, bevel=0.0)
    for sz in (0.0, 2.0):
        for sy in (-1, 1):
            k.box((2.16, 0.22, 0.22), (0, sy * 1.0, sz), edge, bevel=0.0)
        for sx in (-1, 1):
            k.box((0.22, 2.16, 0.22), (sx * 1.0, 0, sz), edge, bevel=0.0)


def xkey(k):
    """Giant floating keyboard X key: two crossed glowing bars on a base plate."""
    k.box((5.2, 0.7, 0.7), (0, 0, 2.6), "#ff4444", rot=(0, 0, 32), emit=0.6, bevel=0.08)
    k.box((5.2, 0.7, 0.7), (0, 0, 2.6), "#ff2222", rot=(0, 0, -32), emit=0.6, bevel=0.08)
    k.box((2.2, 1.4, 0.35), (0, 0, 0.18), "#7f1d1d", bevel=0.05)


# ---------------------------------------------------------------- Phewa lakeside vehicles (27 Dec 2026)

def _arc_fender(k, wy, wz, r_in, width, thick, a0_deg, a1_deg, color, segs=18,
                rough=0.22, spec=0.6, metal=0.22, coat=1.0, role="paint"):
    """Curved motorcycle mudguard hugging a wheel centered at (0, wy, wz). a=0 is +z, +a tilts to +y."""
    hw = width * 0.5
    # curved transverse profile: left lip -> crown -> right lip (outer then inner reversed)
    us = (-1.0, -0.68, -0.32, 0.0, 0.32, 0.68, 1.0)
    sections = []
    for i in range(segs + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * i / segs)
        sa, ca = math.sin(a), math.cos(a)
        end_t = 1.0 - abs(2.0 * i / segs - 1.0)
        lip_drop = 0.024 * (0.55 + 0.45 * end_t)
        outer, inner = [], []
        for u in us:
            x = hw * u
            arch = -0.055 * (u * u)
            r_o = r_in + thick + arch - (lip_drop if abs(u) > 0.99 else 0.0)
            r_i = r_in + arch
            outer.append((x, wy + r_o * sa, wz + r_o * ca))
            inner.append((x, wy + r_i * sa, wz + r_i * ca))
        sections.append(outer + list(reversed(inner)))
    k.loft(sections, color, closed_ring=True, cap_ends=True, rough=rough, spec=spec,
           metal=metal, coat=coat, smooth=True, role=role)


def _spoke_wheel(k, wy, wz=0.72, r_tyre=0.59, r_tube=0.13, r_rim=0.455, n_spokes=24, rear=False):
    """Classic spoked motorcycle wheel centered at (0, wy, wz), grounded at z = wz - (r_tyre + r_tube)."""
    tire, chrome, alloy, dark = "#15161a", "#dde1e7", "#9ba2ac", "#24272e"
    # Slightly flattened classic tread profile revolved around Z then rotated to X axis.
    tyre_prof = []
    for j in range(12):
        b = 2 * math.pi * j / 12
        rad = r_tyre + r_tube * (math.cos(b) if math.cos(b) < 0 else 0.92 * math.cos(b) + 0.08 * math.cos(b) ** 3)
        z = r_tube * 0.96 * math.sin(b)
        tyre_prof.append((rad, z))
    tyre_prof.append(tyre_prof[0])
    k.lathe(tyre_prof, tire, loc=(0, wy, wz), rot=(0, 90, 0), segs=24,
            rough=0.86, spec=0.25, smooth=True, cap_ends=False, role="rubber")
    # Stepped chrome rim hoop
    rim_prof = [
        (r_rim - 0.032, -0.072), (r_rim + 0.022, -0.072), (r_rim + 0.022, -0.056),
        (r_rim - 0.012, -0.044), (r_rim - 0.012, 0.044), (r_rim + 0.022, 0.056),
        (r_rim + 0.022, 0.072), (r_rim - 0.032, 0.072), (r_rim - 0.032, -0.072),
    ]
    k.lathe(rim_prof, chrome, loc=(0, wy, wz), rot=(0, 90, 0), segs=24,
            rough=0.14, spec=0.85, metal=1.0, smooth=True, cap_ends=False, role="chrome")
    # Hub, flanges, brake drum, axle nut
    k.cyl(0.115, 0.30, (0, wy, wz), alloy, rot=(0, 90, 0), sides=14, rough=0.34, metal=0.86, bevel=0.0, role="alloy")
    for sx in (-0.11, 0.11):
        k.cyl(0.155, 0.026, (sx, wy, wz), alloy, rot=(0, 90, 0), sides=14, rough=0.34, metal=0.86, bevel=0.0, role="alloy")
    drum_x = -0.145 if rear else 0.135
    k.cyl(0.215 if rear else 0.195, 0.095, (drum_x, wy, wz), alloy, rot=(0, 90, 0),
          sides=16, rough=0.34, metal=0.86, bevel=0.0, role="alloy")
    k.cyl(0.035, 0.42, (0, wy, wz), chrome, rot=(0, 90, 0), sides=8, rough=0.14, spec=0.85, metal=1.0, bevel=0.0, role="chrome")
    if rear:
        k.cyl(0.245, 0.022, (0.165, wy, wz), dark, rot=(0, 90, 0), sides=18, rough=0.38, metal=0.48, bevel=0.0, role="dark")
    # Valve stem
    k.cyl(0.012, 0.055, (0, wy, wz - r_rim + 0.04), chrome, sides=6, rough=0.14, spec=0.85, metal=1.0, bevel=0.0, role="chrome")
    # Alternating cross-laced spokes (merged into one mesh via role="chrome")
    bm = bmesh.new()
    for i in range(n_spokes):
        side = -1 if (i % 2 == 0) else 1
        cross = 1 if ((i // 2) % 2 == 0) else -1
        a_rim = 2 * math.pi * i / n_spokes
        a_hub = a_rim + cross * 0.44
        p0 = Vector((side * 0.105, wy + 0.145 * math.sin(a_hub), wz + 0.145 * math.cos(a_hub)))
        p1 = Vector((side * 0.016, wy + (r_rim - 0.026) * math.sin(a_rim), wz + (r_rim - 0.026) * math.cos(a_rim)))
        d = p1 - p0
        length = d.length
        if length < 1e-4:
            continue
        mid = (p0 + p1) * 0.5
        quat = Vector((0, 0, 1)).rotation_difference(d.normalized())
        tmp = bmesh.new()
        bmesh.ops.create_cone(tmp, cap_ends=False, segments=5, radius1=0.0095, radius2=0.0095, depth=length)
        xf = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
        bmesh.ops.transform(tmp, matrix=xf, verts=tmp.verts)
        vmap = {v.index: bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            nf = bm.faces.new([vmap[v.index] for v in f.verts])
            nf.smooth = True
        tmp.free()
    k._ob(bm, chrome, (0, 0, 0), (0, 0, 0), 0.14, 0.0, 0.0, True, spec=0.85, metal=1.0, role="chrome")


def _bullet(k, body, stripe="#c9a13a", rider=False, detail=2):
    """Royal Enfield Bullet-style classic motorbike. Front = +y, grounded at z = 0."""
    tire, chrome, dark, alloy = "#15161a", "#dde1e7", "#24272e", "#9ba2ac"
    leather, brass = "#2d1e15", "#c8a35a"
    n_spokes = 24 if detail >= 2 else 16
    # Shared material parameter tuples keep merged object count tight (~10-12 per bike).
    CR = dict(rough=0.14, spec=0.85, metal=1.0)
    AL = dict(rough=0.34, spec=0.35, metal=0.86)
    DK = dict(rough=0.38, spec=0.35, metal=0.48)
    PT = dict(rough=0.22, spec=0.62, metal=0.24, coat=1.0)
    RB = dict(rough=0.86, spec=0.25)

    # ---- Wheels (grounded at wz - (0.59 + 0.13) == 0.0)
    _spoke_wheel(k, 1.62, 0.72, r_tyre=0.59, r_tube=0.13, r_rim=0.455, n_spokes=n_spokes, rear=False)
    _spoke_wheel(k, -1.45, 0.72, r_tyre=0.59, r_tube=0.13, r_rim=0.455, n_spokes=n_spokes, rear=True)

    # ---- Curved mudguards + chrome stays
    _arc_fender(k, 1.62, 0.72, 0.755, 0.34, 0.044, -56, 44, body, segs=16, **PT)
    _arc_fender(k, -1.45, 0.72, 0.755, 0.37, 0.046, 16, 150, body, segs=18, **PT)
    for sx in (-1, 1):
        k.tube([(sx * 0.16, 1.62, 0.72), (sx * 0.18, 1.06, 1.15), (sx * 0.175, 0.99, 1.24)],
               0.015, chrome, segs=5, role="chrome", **CR)
        k.tube([(sx * 0.16, 1.62, 0.72), (sx * 0.18, 1.88, 1.46)],
               0.014, chrome, segs=5, role="chrome", **CR)
        k.tube([(sx * 0.18, -1.45, 0.72), (sx * 0.195, -2.14, 1.06)],
               0.015, chrome, segs=5, role="chrome", **CR)

    # ---- Double-cradle frame, swingarm, rear shocks, stand
    k.tube([(0, 1.12, 1.88), (0, 0.62, 1.54), (0, -0.18, 1.44), (0, -0.68, 1.38)],
           0.042, dark, segs=6, role="dark", **DK)
    k.tube([(0, 1.12, 1.84), (0, 0.76, 1.10), (0, 0.56, 0.56)],
           0.036, dark, segs=6, role="dark", **DK)
    for sx in (-0.17, 0.17):
        k.tube([(0, 0.56, 0.56), (sx, 0.34, 0.48), (sx, -0.45, 0.48), (sx, -0.68, 1.38)],
               0.028, dark, segs=5, role="dark", **DK)
        k.tube([(sx * 1.12, -0.46, 0.70), (sx * 1.15, -1.45, 0.72)],
               0.034, dark, segs=5, role="dark", **DK)
        k.tube([(sx * 1.24, -1.16, 1.48), (sx * 1.24, -1.42, 0.76)],
               0.024, chrome, segs=5, role="chrome", **CR)
        k.cyl(0.056, 0.24, (sx * 1.24, -1.21, 1.34), chrome, rot=(-19, 0, 0),
              sides=10, bevel=0.0, role="chrome", **CR)
        for ci in range(5):
            t = ci / 4.0
            k.torus(0.048, 0.013, (sx * 1.24, -1.26 - 0.13 * t, 1.18 - 0.34 * t),
                    chrome, rot=(-19, 0, 0), seg=10, ring=5, role="chrome", **CR)
    # Drive chain & half guard on right-rear
    k.box((0.035, 0.94, 0.15), (0.21, -0.95, 0.88), dark, rot=(-8, 0, 0), bevel=0.0, role="dark", **DK)
    k.box((0.025, 0.96, 0.04), (0.18, -0.95, 0.56), dark, rot=(10, 0, 0), bevel=0.0, role="dark", **DK)
    if not rider:
        # Parked side stand resting cleanly at z = 0.0
        k.tube([(-0.18, -0.05, 0.48), (-0.42, -0.18, 0.03), (-0.47, -0.21, 0.024)],
               0.019, dark, segs=5, role="dark", **DK)
        k.box((0.11, 0.14, 0.024), (-0.46, -0.20, 0.012), dark, bevel=0.0, role="dark", **DK)

    # ---- Front telescopic forks + triple clamps + gaiters
    for sx in (-0.175, 0.175):
        k.tube([(sx, 1.20, 2.04), (sx, 1.44, 1.26)], 0.044, chrome, segs=8, role="chrome", **CR)
        k.tube([(sx, 1.44, 1.26), (sx, 1.62, 0.72)], 0.054, dark, segs=8, role="dark", **DK)
        for gi in range(3):
            t = gi / 2.0
            k.torus(0.052, 0.016, (sx, 1.38 + 0.06 * t, 1.46 - 0.18 * t),
                    tire, rot=(18, 0, 0), seg=10, ring=5, role="rubber", **RB)
    k.box((0.46, 0.16, 0.07), (0, 1.22, 1.98), dark, rot=(18, 0, 0), bevel=0.0, role="dark", **DK)
    k.box((0.46, 0.16, 0.07), (0, 1.32, 1.64), dark, rot=(18, 0, 0), bevel=0.0, role="dark", **DK)

    # ---- Sculpted teardrop fuel tank (lofted cross-sections with knee-indent waist)
    tank_specs = [
        (-0.24, 0.11, 1.48, 1.62, 0.00),
        (-0.08, 0.21, 1.45, 1.72, 0.03),
        (0.14,  0.29, 1.45, 1.84, 0.045),
        (0.38,  0.34, 1.47, 1.91, 0.03),
        (0.62,  0.35, 1.50, 1.94, 0.00),
        (0.82,  0.30, 1.53, 1.90, 0.00),
        (0.96,  0.19, 1.58, 1.81, 0.00),
        (1.03,  0.07, 1.64, 1.74, 0.00),
    ]
    tank_secs = []
    for (ty, hw, zb, zt, ind) in tank_specs:
        zc = 0.5 * (zb + zt)
        hz = 0.5 * (zt - zb)
        sec = []
        for j in range(14):
            a = 2 * math.pi * j / 14
            sx, cz = math.sin(a), math.cos(a)
            w = hw * (1.0 - 0.18 * (max(0.0, -cz) ** 2))
            if abs(sx) > 0.72 and -0.35 < cz < 0.45:
                w -= ind * (1.0 - abs(cz) * 1.4)
            z = zc + hz * cz
            if cz < -0.55:
                z = max(z, zb)
            sec.append((sx * w, ty, z))
        tank_secs.append(sec)
    k.loft(tank_secs, body, closed_ring=True, cap_ends=True, smooth=True, role="paint", **PT)
    # Tank knee pads tucked cleanly into sculpted indents + smooth contoured pinstripes
    for sx in (-1, 1):
        k.box((0.036, 0.38, 0.19), (sx * 0.258, 0.21, 1.65), tire,
              rot=(6, 0, sx * -15), bevel=0.0, role="rubber", **RB)
        k.tube([(sx * 0.20, -0.06, 1.72), (sx * 0.275, 0.14, 1.77), (sx * 0.33, 0.38, 1.79),
                (sx * 0.34, 0.62, 1.79), (sx * 0.295, 0.82, 1.75), (sx * 0.19, 0.96, 1.71)],
               0.013, stripe, segs=5, rough=0.26, metal=0.65, role="stripe")
    k.tube([(0.0, -0.18, 1.66), (0.0, 0.20, 1.87), (0.0, 0.62, 1.945), (0.0, 0.92, 1.85)],
           0.015, stripe, segs=5, rough=0.26, metal=0.65, role="stripe")
    k.cyl(0.075, 0.055, (0.06, 0.58, 1.955), chrome, sides=12, bevel=0.0, role="chrome", **CR)

    # ---- Side tool/battery boxes tucked under rider triangle
    for sx in (-1, 1):
        k.box((0.15, 0.50, 0.34), (sx * 0.19, -0.58, 1.20), body,
              rot=(8, 0, 0), bevel=0.04, role="paint", **PT)

    # ---- Classic finned single-cylinder engine + primary case + carburettor + kick starter
    k.cyl(0.27, 0.34, (0, 0.04, 0.80), alloy, rot=(0, 90, 0), sides=16, bevel=0.0, role="alloy", **AL)
    k.sphere(0.24, (-0.19, -0.22, 0.79), alloy, scale=(0.45, 1.65, 0.90), role="alloy", u=12, v=8, **AL)
    k.sphere(0.20, (0.19, 0.12, 0.80), alloy, scale=(0.45, 1.25, 0.95), role="alloy", u=12, v=8, **AL)
    k.cyl(0.18, 0.56, (0, 0.22, 1.12), alloy, rot=(10, 0, 0), sides=14, bevel=0.0, role="alloy", **AL)
    for fi in range(9):
        t = fi / 8.0
        fw = 0.23 + 0.055 * (t ** 0.8)
        k.cyl(fw, 0.018, (0, 0.18 + 0.095 * t, 0.89 + 0.44 * t), chrome, rot=(10, 0, 0),
              sides=14, bevel=0.0, role="chrome", **CR)
    k.box((0.38, 0.40, 0.16), (0, 0.29, 1.40), alloy, rot=(10, 0, 0), bevel=0.03, role="alloy", **AL)
    for sx in (-0.11, 0.11):
        k.cyl(0.08, 0.075, (sx, 0.30, 1.49), chrome, rot=(10, 0, 0), sides=10, bevel=0.0, role="chrome", **CR)
    k.cyl(0.095, 0.20, (0, -0.05, 1.16), alloy, rot=(82, 0, 0), sides=10, bevel=0.0, role="alloy", **AL)
    k.cyl(0.12, 0.14, (0, -0.22, 1.16), dark, rot=(0, 90, 0), sides=10, bevel=0.0, role="dark", **DK)
    k.tube([(0.24, -0.22, 0.72), (0.35, -0.30, 0.70), (0.36, -0.58, 0.86), (0.48, -0.58, 0.86)],
           0.018, chrome, segs=5, role="chrome", **CR)
    for sx in (-1, 1):
        k.cyl(0.036, 0.28, (sx * 0.34, -0.02, 0.45), tire, rot=(0, 90, 0), sides=8, bevel=0.0, role="rubber", **RB)
        k.cyl(0.030, 0.20, (sx * 0.34, -1.08, 0.56), tire, rot=(0, 90, 0), sides=8, bevel=0.0, role="rubber", **RB)

    # ---- Smooth mandrel-bent chrome header pipe + lathed cigar muffler + heat-tint collar
    k.tube([(0.10, 0.45, 1.33), (0.20, 0.64, 1.24), (0.29, 0.75, 1.08),
            (0.34, 0.78, 0.86), (0.34, 0.70, 0.64), (0.35, 0.52, 0.50),
            (0.36, 0.24, 0.455), (0.365, -0.06, 0.45), (0.37, -0.26, 0.47)],
           0.044, chrome, segs=8, role="chrome", **CR)
    k.cyl(0.056, 0.10, (0.36, -0.18, 0.46), brass, rot=(88, 0, 0), sides=10,
          rough=0.22, metal=0.92, bevel=0.0, role="chrome")
    muffler_prof = [
        (0.046, 0.00), (0.068, 0.10), (0.098, 0.34), (0.118, 0.78),
        (0.118, 1.16), (0.092, 1.44), (0.052, 1.56), (0.038, 1.56), (0.038, 1.48),
    ]
    k.lathe(muffler_prof, chrome, loc=(0.37, -0.22, 0.46), rot=(94, 0, 0), segs=16,
            smooth=True, cap_ends=False, role="chrome", **CR)
    k.cyl(0.038, 0.16, (0.37, -1.72, 0.56), dark, rot=(94, 0, 0), sides=10,
          bevel=0.0, role="dark", **DK)

    # ---- Round headlamp nacelle/bezel/lens + speedometer + amber indicators
    lamp_prof = [
        (0.0, -0.24), (0.15, -0.22), (0.24, -0.12), (0.275, 0.02),
        (0.285, 0.10), (0.255, 0.13), (0.235, 0.09),
    ]
    k.lathe(lamp_prof, body, loc=(0, 1.38, 1.88), rot=(-90, 0, 0), segs=18,
            smooth=True, cap_ends=False, role="paint", **PT)
    k.torus(0.262, 0.032, (0, 1.48, 1.88), chrome, rot=(90, 0, 0), seg=20, ring=6, role="chrome", **CR)
    k.sphere(0.242, (0, 1.46, 1.88), "#fff0c4", scale=(1.0, 0.34, 1.0),
             rough=0.16, emit=1.15, role="lamp", u=14, v=8)
    k.sphere(0.045, (0, 1.43, 2.13), "#fff0c4", scale=(1.0, 0.8, 0.6),
             rough=0.16, emit=1.15, role="lamp", u=8, v=6)
    k.cyl(0.11, 0.09, (0, 1.24, 2.22), chrome, rot=(-32, 0, 0), sides=14, bevel=0.0, role="chrome", **CR)
    k.cyl(0.09, 0.02, (0, 1.21, 2.255), "#e8ecf0", rot=(-32, 0, 0), sides=12, rough=0.3, bevel=0.0, role="stripe")
    for sx in (-1, 1):
        k.cyl(0.016, 0.16, (sx * 0.28, 1.32, 1.72), chrome, rot=(0, 90, 0), sides=6, bevel=0.0, role="chrome", **CR)
        k.sphere(0.068, (sx * 0.37, 1.32, 1.72), "#ff9a2e", scale=(0.9, 1.25, 0.9),
                 rough=0.26, emit=0.8, role="amber", u=10, v=6)

    # ---- Wider classic swept handlebars + grips + levers + mirrors + cables
    bar_pts = [
        (-0.66, 0.94, 2.28), (-0.48, 1.05, 2.29), (-0.28, 1.15, 2.24), (-0.12, 1.17, 2.18),
        (0.12, 1.17, 2.18), (0.28, 1.15, 2.24), (0.48, 1.05, 2.29), (0.66, 0.94, 2.28),
    ]
    k.tube(bar_pts, 0.032, chrome, segs=8, role="chrome", **CR)
    for sx in (-1, 1):
        k.tube([(sx * 0.49, 1.045, 2.29), (sx * 0.69, 0.925, 2.28)], 0.048, tire, segs=8, role="rubber", **RB)
        k.tube([(sx * 0.45, 1.12, 2.275), (sx * 0.63, 1.01, 2.265)], 0.014, chrome, segs=5, role="chrome", **CR)
        k.tube([(sx * 0.46, 1.05, 2.31), (sx * 0.56, 0.99, 2.52), (sx * 0.62, 0.98, 2.62)],
               0.014, chrome, segs=5, role="chrome", **CR)
        k.sphere(0.105, (sx * 0.65, 0.97, 2.65), chrome, scale=(1.25, 0.32, 0.86),
                 role="chrome", u=10, v=6, **CR)
        if detail >= 2:
            k.tube([(sx * 0.44, 1.08, 2.26), (sx * 0.24, 1.32, 2.02), (sx * 0.08, 1.24, 1.66)],
                   0.010, dark, segs=5, role="dark", **DK)

    # ---- Contoured saddle + pillion + chrome grab rail
    seat_specs = [
        (-0.08, 0.14, 1.54, 1.72),
        (-0.26, 0.26, 1.52, 1.78),
        (-0.52, 0.30, 1.52, 1.81),
        (-0.78, 0.27, 1.56, 1.84),
        (-1.02, 0.25, 1.62, 1.88),
        (-1.30, 0.25, 1.64, 1.89),
        (-1.50, 0.18, 1.66, 1.84),
    ]
    seat_secs = []
    for (sy, hw, zb, zt) in seat_specs:
        zc = 0.5 * (zb + zt)
        hz = 0.5 * (zt - zb)
        sec = []
        for j in range(12):
            a = 2 * math.pi * j / 12
            cx, cz = math.sin(a), math.cos(a)
            z = zc + hz * (cz if cz < 0 else (cz ** 0.72))
            sec.append((cx * hw, sy, z))
        seat_secs.append(sec)
    k.loft(seat_secs, leather, closed_ring=True, cap_ends=True, rough=0.56, spec=0.35, smooth=True, role="leather")
    k.tube([(-0.26, -0.78, 1.62), (-0.28, -1.46, 1.72), (0.0, -1.66, 1.78), (0.28, -1.46, 1.72), (0.26, -0.78, 1.62)],
           0.022, chrome, segs=6, role="chrome", **CR)

    # ---- Rear tail lamp, indicators & number plate
    k.box((0.28, 0.14, 0.18), (0, -2.14, 1.18), chrome, rot=(-28, 0, 0), bevel=0.0, role="chrome", **CR)
    k.sphere(0.095, (0, -2.21, 1.15), "#cc2222", scale=(1.15, 0.55, 0.72), rough=0.22, emit=1.05, role="red_lamp", u=10, v=6)
    for sx in (-1, 1):
        k.cyl(0.015, 0.12, (sx * 0.24, -2.08, 1.12), chrome, rot=(0, 90, 0), sides=6, bevel=0.0, role="chrome", **CR)
        k.sphere(0.056, (sx * 0.32, -2.08, 1.12), "#ff9a2e", scale=(0.9, 1.2, 0.9),
                 rough=0.26, emit=0.8, role="amber", u=8, v=6)
    k.box((0.46, 0.035, 0.25), (0, -2.19, 0.88), "#ebe5cf", rot=(-22, 0, 0), rough=0.55, bevel=0.0, role="plate")
    for dx in (-0.13, 0.0, 0.13):
        k.box((0.06, 0.01, 0.05), (dx, -2.215, 0.92), dark, rot=(-22, 0, 0), bevel=0.0, role="dark", **DK)
    k.box((0.30, 0.01, 0.05), (0.0, -2.205, 0.84), dark, rot=(-22, 0, 0), bevel=0.0, role="dark", **DK)

    if rider:
        jacket, jeans, skin, helmet = "#33506e", "#39485e", "#b9794f", "#e6e1d6"
        k.box((0.62, 0.44, 0.46), (0, -0.66, 2.00), jeans, bevel=0.10, role="rider")
        k.box((0.66, 0.38, 0.88), (0, -0.48, 2.38), jacket, rot=(-16, 0, 0), bevel=0.10, role="rider")
        k.sphere(0.30, (0, -0.32, 3.02), skin, scale=(1.0, 1.0, 1.08), rough=0.7, role="rider")
        k.sphere(0.33, (0, -0.35, 3.11), helmet, scale=(1.0, 1.06, 0.95), rough=0.35, role="rider")
        k.box((0.44, 0.14, 0.12), (0, -0.05, 3.05), "#20242c", bevel=0.04, role="rider")
        for sx in (-0.20, 0.20):
            k.box((0.22, 0.24, 0.86), (sx, -0.32, 1.84), jeans, rot=(68, 0, 0), bevel=0.08, role="rider")
            k.box((0.18, 0.18, 1.05), (sx * 1.18, 0.20, 1.18), jeans, rot=(14, 0, 0), bevel=0.06, role="rider")
            k.box((0.20, 0.46, 0.16), (sx * 1.28, 0.12, 0.54), "#2a2320", rot=(-6, 0, 0), bevel=0.05, role="rider")
        for sw in (-1, 1):
            k.box((0.16, 0.16, 0.72), (sw * 0.40, -0.08, 2.56), jacket, rot=(68, 0, sw * -10), bevel=0.06, role="rider")
            k.box((0.14, 0.14, 0.88), (sw * 0.54, 0.56, 2.34), jacket, rot=(78, 0, sw * -14), bevel=0.05, role="rider")
            k.sphere(0.11, (sw * 0.58, 0.98, 2.28), skin, rough=0.6, role="rider")

    k.merge_by_material()


def bullet(k):
    _bullet(k, "#14151a")


def bullet_red(k):
    _bullet(k, "#7b1e1c")


def bullet_olive(k):
    _bullet(k, "#4b5a2b")


def bullet_blue(k):
    _bullet(k, "#1d3a6b")


def bullet_rider(k):
    _bullet(k, "#14151a", rider=True)


def bullet_rider_red(k):
    _bullet(k, "#7b1e1c", rider=True)


def bullet_rider_olive(k):
    _bullet(k, "#4b5a2b", rider=True)


def bullet_rider_blue(k):
    _bullet(k, "#1d3a6b", rider=True)


def _harley(k, body=None, accent=None, stripe=None, rider=False, touring=False, detail=2):
    """Full-black Harley-Davidson cruiser, assembled from the harley package (one module per part)."""
    import harley
    harley.build(k, paint=body, accent=accent, stripe=stripe, rider=rider, touring=touring, detail=detail)


def harley(k):
    _harley(k)


def harley_red(k):
    _harley(k, "#6d1418", "#d8b25a")


def harley_orange(k):
    _harley(k, "#c84b11", "#14151a")


def harley_chrome(k):
    _harley(k, "#6f7782", "#14151a")


def harley_blue(k):
    _harley(k, "#162f59", "#e2e5ea")


def harley_olive(k):
    _harley(k, "#3e4b2b", "#e06518")


def harley_touring(k):
    _harley(k, touring=True)


def harley_rider(k):
    _harley(k, rider=True)


def harley_rider_red(k):
    _harley(k, "#6d1418", "#d8b25a", rider=True)


def harley_rider_orange(k):
    _harley(k, "#c84b11", "#14151a", rider=True)


def harley_rider_blue(k):
    _harley(k, "#162f59", "#e2e5ea", rider=True)


def harley_rider_olive(k):
    _harley(k, "#3e4b2b", "#e06518", rider=True)


def _boat_station(y):
    """Half-beam, keel z, sheer z for the curved Phewa Tal rowboat hull (bow=+y, waterline z=0)."""
    # y in [-1.85, 2.32]
    stations = (
        (-1.85, 0.38, -0.03, 0.72),
        (-1.55, 0.56, -0.07, 0.68),
        (-1.12, 0.70, -0.11, 0.65),
        (-0.60, 0.77, -0.14, 0.63),
        (-0.05, 0.78, -0.14, 0.62),
        (0.50,  0.75, -0.13, 0.64),
        (1.02,  0.65, -0.11, 0.68),
        (1.48,  0.50, -0.07, 0.74),
        (1.88,  0.31, -0.02, 0.81),
        (2.16,  0.14,  0.03, 0.88),
        (2.34,  0.035, 0.08, 0.94),
    )
    if y <= stations[0][0]:
        return stations[0][1:]
    if y >= stations[-1][0]:
        return stations[-1][1:]
    for a, b in zip(stations, stations[1:]):
        if a[0] <= y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0])
            return (a[1] + (b[1] - a[1]) * t,
                    a[2] + (b[2] - a[2]) * t,
                    a[3] + (b[3] - a[3]) * t)
    return stations[-1][1:]


def _oar(k, p_grip, p_blade, blade_roll_deg=0.0, wood="#8f633a", collar="#4e2e19", role="wood"):
    """Build a realistic rowboat oar: tapered shaft, leather collar, rounded flat paddle blade."""
    p0 = Vector(p_grip)
    p1 = Vector(p_blade)
    d = p1 - p0
    L = d.length
    if L < 0.2:
        return
    u = d.normalized()
    p_neck = p0 + u * (L * 0.72)
    p_col0 = p0 + u * (L * 0.24)
    p_col1 = p0 + u * (L * 0.34)
    k.tube([p0, p_neck], [0.026, 0.022], wood, segs=8, rough=0.62, role=role)
    k.tube([p_col0, p_col1], [0.034, 0.034], collar, segs=8, rough=0.80, role="dark")
    up = Vector((0, 0, 1)) if abs(u.z) < 0.92 else Vector((1, 0, 0))
    right = u.cross(up).normalized()
    normal = right.cross(u).normalized()
    cr, sr = math.cos(math.radians(blade_roll_deg)), math.sin(math.radians(blade_roll_deg))
    rx = right * cr + normal * sr
    nx = -right * sr + normal * cr
    b_len = L * 0.30
    secs = []
    for (t, hw, ht) in ((0.0, 0.026, 0.020), (0.18, 0.078, 0.017), (0.55, 0.135, 0.015),
                        (0.86, 0.140, 0.013), (1.0, 0.088, 0.011)):
        c = p_neck + u * (b_len * t)
        sec = []
        for j in range(10):
            a = 2 * math.pi * j / 10
            sec.append(tuple(c + rx * (hw * math.cos(a)) + nx * (ht * math.sin(a))))
        secs.append(sec)
    k.loft(secs, wood, closed_ring=True, cap_ends=True, rough=0.62, smooth=True, role=role)


def _rowboat(k, hull, trim, man=False):
    """Hero Phewa Tal wooden rowboat, bow = +y, origin at waterline z = 0. ~4.3 long, 1.56 beam."""
    wood_in = "#744e30"
    dark = "#472f1d"
    stripe = "#efe6d4" if hull.lower() != "#d39a2c" else "#8e2f24"
    rope = "#c4ad86"
    brass = "#9c7a38"
    HL = dict(rough=0.46, spec=0.45, coat=0.32)
    TR = dict(rough=0.62, spec=0.35)
    BR = dict(rough=0.34, spec=0.75, metal=0.82)

    ys = [-1.85, -1.55, -1.12, -0.60, -0.05, 0.50, 1.02, 1.48, 1.88, 2.16, 2.34]
    thick = 0.055
    prof_u = (-1.0, -0.94, -0.78, -0.45, 0.0, 0.45, 0.78, 0.94, 1.0)

    def _ring(y, inset=0.0, dz=0.0):
        hw, zk, zs = _boat_station(y)
        hw = max(0.012, hw - inset)
        zk = zk + inset * 0.85 + dz
        pts = []
        for u in prof_u:
            au = abs(u)
            if au >= 0.99:
                x, z = u * hw, zs + dz
            else:
                flare = 0.82 + 0.18 * (au ** 0.7)
                x = u * hw * flare
                z = zk + (zs - zk) * (au ** 2.35) + dz
            pts.append((x, y, z))
        return pts

    # Outer painted hull shell + inner timber cavity shell
    outer_secs = [_ring(y, 0.0, 0.0) for y in ys]
    k.loft(outer_secs, hull, closed_ring=False, cap_ends=False, smooth=True, role="hull", **HL)
    inner_secs = [list(reversed(_ring(y, thick, 0.025))) for y in ys]
    k.loft(inner_secs, wood_in, closed_ring=False, cap_ends=False, rough=0.72, spec=0.25,
           smooth=True, role="wood")

    # Double-faced stern transom
    r_out0 = _ring(ys[0], 0.0, 0.0)
    r_in0 = _ring(ys[0], thick, 0.025)
    bm_t = bmesh.new()
    vo = [bm_t.verts.new(p) for p in r_out0]
    vi = [bm_t.verts.new(p) for p in r_in0]
    bm_t.faces.new(tuple(reversed(vo)))
    bm_t.faces.new(tuple(vi))
    for j in range(len(vo) - 1):
        bm_t.faces.new((vo[j], vo[j + 1], vi[j + 1], vi[j]))
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    k._ob(bm_t, hull, (0, 0, 0), (0, 0, 0), bevel=0.0, emit=0.0, smooth=False, role="hull", **HL)

    # Gunwale rails, smooth painted sheer stripe hugging hull flare, and curved stem post/prow cap
    ys_fine = [-1.85 + (2.34 + 1.85) * i / 18.0 for i in range(19)]
    ys_stripe = [-1.882, -1.85] + ys_fine[1:]      # wraps cleanly around the stern transom plane
    for sgn in (-1, 1):
        gun_pts = []
        str_pts = []
        for y in ys_stripe:
            hw, zk, zs = _boat_station(y)
            gun_pts.append((sgn * max(0.012, hw - 0.022), y, zs + 0.024))
            # Match hull outer flare at z = zs - 0.095 so the stripe sits flush on the painted skin
            dz = max(0.0, zs - 0.095 - zk)
            frac = min(1.0, dz / max(1e-4, zs - zk))
            au = frac ** (1.0 / 2.35)
            flare = 0.82 + 0.18 * (au ** 0.7)
            sx_hull = sgn * (hw * au * flare + 0.010)
            str_pts.append((sx_hull, y, zs - 0.095))
        k.tube(gun_pts[1:], 0.044, trim, segs=8, role="trim", **TR)
        k.tube(str_pts, 0.024, stripe, segs=6, rough=0.42, coat=0.25, role="stripe")
    hw0, _, zs0 = _boat_station(ys[0])
    k.tube([(-hw0, ys[0], zs0 + 0.028), (0.0, ys[0], zs0 + 0.040), (hw0, ys[0], zs0 + 0.028)],
           0.046, trim, segs=8, role="trim", **TR)
    stem_pts = [(0.0, 2.18, 0.09), (0.0, 2.28, 0.36), (0.0, 2.34, 0.68), (0.0, 2.37, 0.91), (0.0, 2.40, 1.00)]
    k.tube(stem_pts, [0.036, 0.040, 0.044, 0.048, 0.038], trim, segs=8, role="trim", **TR)
    k.sphere(0.064, (0.0, 2.40, 1.01), trim, scale=(0.95, 1.15, 0.65), role="trim", u=12, v=8, **TR)

    # Interior ribs (7 bent-wood U-ribs following inner hull curve)
    for ry in (-1.34, -0.88, -0.40, 0.08, 0.56, 1.04, 1.48):
        rib = _ring(ry, thick + 0.016, 0.038)
        k.tube(rib, 0.023, dark, segs=6, rough=0.80, role="dark")

    # Floorboards (slatted duckboards sitting cleanly above z = 0 waterline & well inside curved bilge)
    for bx in (-0.24, -0.12, 0.0, 0.12, 0.24):
        plen = 2.75 if abs(bx) < 0.18 else 2.25
        k.box((0.10, plen, 0.034), (bx, -0.05, 0.090), dark, rough=0.80, bevel=0.0, role="dark")
    for by in (-0.82, -0.05, 0.72):
        hw_b, zk_b, zs_b = _boat_station(by)
        u_b = min(0.75, (max(0.0, 0.062 - zk_b) / max(1e-4, zs_b - zk_b)) ** (1.0 / 2.35))
        b_span = max(0.32, min(0.56, 2.0 * (hw_b - thick - 0.06) * u_b * 0.85))
        k.box((b_span, 0.075, 0.026), (0.0, by, 0.062), dark, rough=0.80, bevel=0.0, role="dark")

    # Thwarts (3 bench planks spanning cleanly inside the hull, knees tucked strictly inward)
    for (ty, td, tz) in ((-1.18, 0.36, 0.49), (-0.05, 0.34, 0.45), (1.05, 0.30, 0.49)):
        hw, zk, zs = _boat_station(ty)
        frac = min(1.0, max(0.0, (tz - zk - 0.025) / max(1e-4, zs - zk)))
        u_t = frac ** (1.0 / 2.35)
        flare_t = 0.82 + 0.18 * (u_t ** 0.7)
        in_hw = max(0.18, (hw - thick - 0.03) * u_t * flare_t)
        span = 2.0 * in_hw
        k.box((span, td, 0.058), (0.0, ty, tz), trim, bevel=0.0, role="trim", **TR)
        for sx in (-1, 1):
            k.box((0.055, 0.12, 0.060), (sx * max(0.10, in_hw - 0.095), ty, tz - 0.052),
                  dark, rough=0.80, bevel=0.0, role="dark")

    # Triangular foredeck at bow
    deck_z = 0.72
    bm_d = bmesh.new()
    d_pts = [(-0.40, 1.56, deck_z), (0.40, 1.56, deck_z), (0.28, 1.88, deck_z + 0.04),
             (0.0, 2.24, deck_z + 0.11), (-0.28, 1.88, deck_z + 0.04)]
    vt = [bm_d.verts.new(p) for p in d_pts]
    vb = [bm_d.verts.new((p[0], p[1], p[2] - 0.055)) for p in d_pts]
    bm_d.faces.new(tuple(vt))
    bm_d.faces.new(tuple(reversed(vb)))
    for i in range(len(vt)):
        j = (i + 1) % len(vt)
        bm_d.faces.new((vt[i], vb[i], vb[j], vt[j]))
    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    k._ob(bm_d, trim, (0, 0, 0), (0, 0, 0), emit=0.0, bevel=0.0, smooth=False, role="trim", **TR)

    # Brass/iron mooring cleat on foredeck + bow ring + coiled bow rope
    cz = deck_z + 0.068
    k.box((0.18, 0.075, 0.022), (0.0, 1.94, cz), brass, bevel=0.0, role="metal", **BR)
    for sx in (-0.045, 0.045):
        k.cyl(0.015, 0.058, (sx, 1.94, cz + 0.032), brass, sides=8, bevel=0.0, role="metal", **BR)
    k.tube([(-0.15, 1.94, cz + 0.058), (0.0, 1.94, cz + 0.064), (0.15, 1.94, cz + 0.058)],
           0.018, brass, segs=6, role="metal", **BR)
    k.torus(0.042, 0.011, (0.0, 2.38, 0.78), brass, rot=(0, 90, 0), seg=12, ring=6, role="metal", **BR)
    coil_pts = []
    for i in range(30):
        t = i / 29.0
        ang = t * 3.4 * 2 * math.pi
        rad = 0.065 + 0.115 * t
        coil_pts.append((rad * math.cos(ang), 1.72 + rad * math.sin(ang), deck_z + 0.042 + 0.018 * (1.0 - t)))
    coil_pts.extend([(0.12, 1.84, deck_z + 0.062), (0.03, 1.94, cz + 0.046)])
    k.tube(coil_pts, 0.019, rope, segs=6, rough=0.94, spec=0.18, role="rope")

    # Metal oarlock sockets on both gunwales
    for sx in (-1, 1):
        hw, _, zs = _boat_station(-0.15)
        ox = sx * (hw - 0.018)
        k.cyl(0.016, 0.08, (ox, -0.15, zs + 0.075), brass, sides=6, bevel=0.0, role="metal", **BR)
        k.torus(0.034, 0.010, (ox, -0.15, zs + 0.12), brass, rot=(90, 0, 0), seg=10, ring=6, role="metal", **BR)

    if man:
        k.box((0.62, 0.42, 0.82), (0, -1.16, 1.08), "#e8e2d4", bevel=0.06, role="cloth")
        k.box((0.58, 0.40, 0.48), (0, -1.16, 0.64), "#c9b18a", bevel=0.06, role="cloth")
        k.sphere(0.26, (0, -1.16, 1.72), "#b9794f", scale=(1.0, 1.0, 1.08), rough=0.7, role="skin")
        k.cyl(0.28, 0.14, (0, -1.16, 1.92), "#8a5a32", sides=14, rough=0.8, bevel=0.0, role="wood")
        k.box((0.14, 0.14, 0.80), (0.40, -1.06, 1.28), "#b9794f", rot=(18, -28, 0), bevel=0.04, role="skin")
        k.box((0.14, 0.14, 0.80), (-0.40, -1.06, 1.28), "#b9794f", rot=(18, 28, 0), bevel=0.04, role="skin")
        _oar(k, (0.36, -0.78, 1.12), (1.18, -0.05, 0.04), blade_roll_deg=35.0, wood=trim, role="wood")
        _oar(k, (-0.36, -1.15, 0.54), (-0.44, 1.28, 0.54), blade_roll_deg=8.0, wood=trim, role="wood")
    else:
        _oar(k, (-0.34, 1.32, 0.54), (-0.46, -1.48, 0.54), blade_roll_deg=6.0, wood=trim, role="wood")
        _oar(k, (0.34, 1.32, 0.54), (0.46, -1.48, 0.54), blade_roll_deg=-6.0, wood=trim, role="wood")

    k.merge_by_material()


def rowboat(k):
    _rowboat(k, "#2f6f8f", "#8a5a32")


def rowboat_red(k):
    _rowboat(k, "#a5372c", "#8a5a32")


def rowboat_yellow(k):
    _rowboat(k, "#d39a2c", "#6b4423")


def rowboat_blue(k):
    _rowboat(k, "#2f4f8f", "#8a5a32")


def rowboat_man(k):
    _rowboat(k, "#2f6f8f", "#8a5a32", man=True)


def rowboat_man_red(k):
    _rowboat(k, "#a5372c", "#8a5a32", man=True)


BUILDERS = {name: fn for name, fn in globals().items() if callable(fn) and name in (
    "controller mug knife soda toothbrush ticket remote remote_floor cookie pizza_slice homework homework_desk lamp "
    "lamp_broken mud cookie_jar plates_broken plate_stack tray pizza_box nest night_light console skateboard bike "
    "swing_set bleachers stairs marker pool_noodle oven_mitt mailbag microphone guitar soccer_ball cereal_bowl wedding_arch "
    "present rocking_chair shelf_photo sandbox slide jungle_gym exam_bed medical_cabinet maze_door maze_slab door_leaf "
    "statue_broken puddle fallen_slab map_paper map_stack map_pile pizza_box_open finish_ribbon "
    "bullet bullet_red bullet_olive bullet_blue bullet_rider bullet_rider_red bullet_rider_olive "
    "bullet_rider_blue rowboat rowboat_red rowboat_yellow rowboat_blue rowboat_man rowboat_man_red "
    "harley harley_red harley_orange harley_chrome harley_blue harley_olive harley_touring "
    "harley_rider harley_rider_red harley_rider_orange harley_rider_blue harley_rider_olive "
    "doorway router clipboard extinguisher fridge default_cube xkey tangerine cabbage").split()}


def build(name, parent=None):
    k = Kit("prop_" + name)
    BUILDERS[name](k)
    if parent is not None:
        k.root.parent = parent
    return k.root

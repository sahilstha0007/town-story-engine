"""Whole-place audit: build every Pokhara set headlessly in Blender and measure what is actually there.

For each set: object / triangle / vertex counts, world bounding box, every material's surface area + tri count,
textured vs flat-colour area, and the horizontal footprint of water / grass / roofs.
Writes JSON to the path after `--`. Throwaway measurement tool, not part of the engine.

    blender -b --python s_audit.py -- /tmp/pokhara_audit.json
"""
import json
import math
import os
import sys

import bpy

ROOT = os.path.expanduser("~/town-story-engine")
HERE = os.path.join(ROOT, "bounce", "render")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "bounce", "core"))

import sets as bsets  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1]
SETS = ["pokhara_ambience", "pokhara_bench", "pokhara_city", "pokhara_lakeside", "pokhara_maidan",
        "pokhara_pagoda", "pokhara_rooftop", "pokhara_sarangkot", "pokhara_seti", "pokhara_stall",
        "pokhara_village"]


def mat_kind(m):
    """'textured' (image texture), 'shader' (procedural node setup, e.g. lake_mat), else 'flat' colour."""
    if not m.use_nodes or not m.node_tree:
        return "flat"
    for n in m.node_tree.nodes:
        if n.type == "TEX_IMAGE" and n.image is not None:
            return "textured"
    return "shader" if len(m.node_tree.nodes) > 2 else "flat"


res = {}
for name in SETS:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    lk = bsets.look_for(name, None)
    err = None
    try:
        bsets.build(name, scene, lk)
        bpy.context.view_layer.update()
    except Exception as e:  # report, keep going
        import traceback
        err = "".join(traceback.format_exception_only(type(e), e)).strip()
        res[name] = dict(error=err, traceback=traceback.format_exc()[-1200:])
        print("AUDIT-ERR", name, err)
        continue

    mats = {}
    objs = [o for o in scene.objects if o.type == "MESH"]
    tot_tris = tot_verts = 0
    lo = [1e9, 1e9, 1e9]
    hi = [-1e9, -1e9, -1e9]
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        M = o.matrix_world
        sc = M.to_3x3()
        s = (sc.col[0].length + sc.col[1].length + sc.col[2].length) / 3.0
        s2 = s * s
        tot_tris += len(me.loop_triangles)
        tot_verts += len(me.vertices)
        vs = [M @ v.co for v in me.vertices]
        if vs:
            xs = [v.x for v in vs]; ys = [v.y for v in vs]; zs = [v.z for v in vs]
            lo = [min(lo[0], min(xs)), min(lo[1], min(ys)), min(lo[2], min(zs))]
            hi = [max(hi[0], max(xs)), max(hi[1], max(ys)), max(hi[2], max(zs))]
        slots = [sl.material for sl in o.material_slots]
        for t in me.loop_triangles:
            a = t.area * s2
            slot = t.material_index
            m = slots[slot] if slot < len(slots) else None
            key = m.name if m else "(none)"
            d = mats.setdefault(key, dict(area=0.0, tris=0, kind=mat_kind(m) if m else "flat"))
            d["area"] += a
            d["tris"] += 1
    # big horizontal patches: per object+material, upward-facing area > 60 m2 (floor / roof / water planes)
    planes = []
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        M = o.matrix_world
        sc = M.to_3x3()
        s = (sc.col[0].length + sc.col[1].length + sc.col[2].length) / 3.0
        s2 = s * s
        slots = [sl.material for sl in o.material_slots]
        per = {}
        for t in me.loop_triangles:
            m = slots[t.material_index] if t.material_index < len(slots) else None
            if not m:
                continue
            n = sc @ t.normal
            if n.z > 0.985 * max(1e-6, n.length):
                key = m.name
                a = t.area * s2
                d = per.setdefault(key, dict(area=0.0, lo=[1e9, 1e9, 1e9], hi=[-1e9, -1e9, -1e9]))
                d["area"] += a
                for i in t.vertices:
                    w = M @ me.vertices[i].co
                    for k in range(3):
                        d["lo"][k] = min(d["lo"][k], w[k]); d["hi"][k] = max(d["hi"][k], w[k])
        for key, d in per.items():
            if d["area"] > 60.0:
                planes.append(dict(object=o.name, material=key, area=round(d["area"], 1),
                                   x=[round(d["lo"][0], 1), round(d["hi"][0], 1)],
                                   y=[round(d["lo"][1], 1), round(d["hi"][1], 1)],
                                   z=round((d["lo"][2] + d["hi"][2]) / 2, 2)))
    planes.sort(key=lambda p: -p["area"])
    total_area = sum(d["area"] for d in mats.values())
    tex_area = sum(d["area"] for d in mats.values() if d["kind"] == "textured")
    sh_area = sum(d["area"] for d in mats.values() if d["kind"] == "shader")
    flat_area = sum(d["area"] for d in mats.values() if d["kind"] == "flat")
    res[name] = dict(
        look=lk.get("name"), objects=len(objs), tris=tot_tris, verts=tot_verts,
        bbox=dict(lo=[round(v, 1) for v in lo], hi=[round(v, 1) for v in hi],
                  size=[round(hi[i] - lo[i], 1) for i in range(3)]),
        total_area=round(total_area, 1), textured_area=round(tex_area, 1), shader_area=round(sh_area, 1),
        flat_area=round(flat_area, 1),
        textured_pct=round(100.0 * tex_area / max(1e-6, total_area), 1),
        flat_pct=round(100.0 * flat_area / max(1e-6, total_area), 1),
        materials=dict(sorted(mats.items(), key=lambda kv: -kv[1]["area"])),
        planes=planes[:28],
    )
    print("AUDIT-OK", name, "objs", len(objs), "tris", tot_tris, "area", round(total_area, 1),
          "tex%", res[name]["textured_pct"], "shader", round(sh_area, 1), "flat%", res[name]["flat_pct"])

json.dump(res, open(OUT, "w"), indent=1)
print("AUDIT-DONE", OUT)

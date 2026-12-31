"""Smoke test: pokhara_city builds with expected key objects.
blender -b --factory-startup --python-exit-code 1 --python tests/test_pokhara_city.py"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
import bpy, sets
bpy.ops.wm.read_factory_settings(use_empty=True)
LOOK = sets.apply_tod_style(sets.look_for("pokhara_city", "dusk"), tod=None, style="cinematic_real")
sets.build("pokhara_city", bpy.context.scene, LOOK)
obs = list(bpy.context.scene.objects)
names = [o.name for o in obs]
for prefix in ("pct_road", "pct_people", "pct_veg", "pct_kit", "pct_ground"):
    assert any(n.startswith(prefix) for n in names), "missing " + prefix
meshes = [o for o in obs if o.type == "MESH"]
assert len(meshes) >= 120, "too few meshes: %d" % len(meshes)
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
print("pokhara_city smoke OK: %d objects, %d meshes, %d materials, %d tris" % (
    len(obs), len(meshes), len(bpy.data.materials), tris))

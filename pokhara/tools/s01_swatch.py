"""S01 swatch render: every new PBR family + Flow slot on a 2-row wall under the dusk_real light recipe.
Throwaway proof script (not part of the engine): blender -b --python s01_swatch.py -- <out.png>"""
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.expanduser("~/town-story-engine")
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
import nepalikit  # noqa: E402
from sets import box_tex_mat, tex_pick, has_tex  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/s01_swatch.png"

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try:
        sc.render.engine = eng
        break
    except TypeError:
        pass
sc.render.resolution_x, sc.render.resolution_y = 1600, 520
sc.render.image_settings.file_format = "PNG"
sc.eevee.taa_render_samples = 16
try:
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
except TypeError as e:
    print("view settings:", e)
sc.view_settings.exposure = 0.68

NM = nepalikit.materials("sw", real=True)
sl_k, sl_m = tex_pick("flow/64_slateroof", "rooftile", 0.12, 0.26)
st_k, st_m = tex_pick("flow/65_stonepave", "stone", 0.12, 0.22)
ls_k, ls_m = tex_pick("flow/65_stonepave", "stone", 0.42, 0.42)
tn_k, tn_m = tex_pick("flow/62_tin_rust", "tin", 0.08, 0.50)
amb_tin = box_tex_mat("sw_amtin", tn_k, tile=2.0, tint="#7c8896", tint_mix=tn_m, bright=0.82, rough=0.5,
                      normal=0.5, metal=0.3, spec=0.55, rough_tex=True)

rows = [
    [("plaster ochre", NM["ochre"]), ("plaster teal", NM["teal"]), ("plaster white", NM["white"]),
     ("plaster rose", NM["rose"]), ("brick", NM["brick"]), ("slate (rooftile)", NM["slate"]),
     ("tile (terracotta)", NM["tile"]), ("tin (corrugated)", amb_tin)],
    [("woodplank timber", NM["timber"]), ("woodplank dark", NM["dark"]), ("woodplank wood", NM["wood"]),
     ("stone", box_tex_mat("sw_stone", st_k, tile=3.6, tint="#a39c90", tint_mix=st_m, rough=0.88, normal=0.6,
                           grime=0.35, grime_height=1.2, rough_tex=True)),
     ("lightstone", box_tex_mat("sw_lstone", ls_k, tile=2.8, tint="#c7bda9", tint_mix=ls_m, bright=1.08,
                                rough=0.86, normal=0.5, rough_tex=True)),
     ("pebbles (shore)", box_tex_mat("sw_peb", "pebbles", tile=4.5, tint="#d6bf96", tint_mix=0.38, bright=1.08,
                                     rough=0.9, normal=0.35, rough_tex=True)),
     ("moss_stone", box_tex_mat("sw_moss", "moss_stone", tile=3.2, tint="#9aa08a", tint_mix=0.25, rough=0.9,
                                normal=0.6, rough_tex=True)),
     ("plaster wall", box_tex_mat("sw_plaster", "plaster", tile=3.0, tint="#e6dcc4", tint_mix=0.58, bright=1.02,
                                  rough=0.86, normal=0.22, grime=0.26, grime_height=1.5, rough_tex=True))],
]
print("flow tiles present:", {k: has_tex(k) for k in ("flow/60_plaster_ochre", "flow/61_plaster_teal",
                                                       "flow/62_tin_rust", "flow/63_boatwood",
                                                       "flow/64_slateroof", "flow/65_stonepave")})

PW, PH, GAP, BASE = 3.1, 2.3, 0.14, 0.18
for r, row in enumerate(rows):
    for c, (name, mat) in enumerate(row):
        x = -(c - (len(row) - 1) / 2.0) * (PW + GAP)   # camera looks -Y: negate X so column 0 is leftmost
        z = BASE + PH / 2 + (1 - r) * (PH + GAP)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, 0, z))
        o = bpy.context.object
        o.scale = (PW, 0.16, PH)
        o.data.materials.clear()
        o.data.materials.append(mat)

bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 1.0, BASE))
g = bpy.context.object
gm = bpy.data.materials.new("sw_ground")
gm.use_nodes = True
gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.10, 0.10, 0.09, 1.0)
gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
g.data.materials.append(gm)


def sun(name, energy, color, direction, angle_deg=2.4):
    li = bpy.data.lights.new(name, "SUN")
    li.energy = energy
    li.color = color
    li.angle = math.radians(angle_deg)
    ob = bpy.data.objects.new(name, li)
    sc.collection.objects.link(ob)
    ob.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()
    return ob


# dusk key from the south-west, low (LOOPS dusk_real sun: 5.6, elev 6, #ffb36e) + cool sky fill
sun("key", 5.6, (1.0, 0.63, 0.36), (-0.35, -1.0, -0.105))
sun("fill", 1.0, (0.56, 0.60, 0.88), (0.3, -1.0, -0.55))
world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.20, 0.24, 0.36, 1.0)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
sc.world = world

cam = bpy.data.cameras.new("cam")
cam.type = "ORTHO"
cam.ortho_scale = 27.2
co = bpy.data.objects.new("cam", cam)
sc.collection.objects.link(co)
co.location = (0.0, 14.0, 2.72)
co.rotation_euler = Vector((0.0, -14.0, -0.25)).to_track_quat("-Z", "Y").to_euler()
sc.camera = co

sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("SWATCH-DONE", OUT)

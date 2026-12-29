"""Pokhara 2.5D town-story set builder (Blender 5.3, headless or GUI).

Phase 1 (this file): whole-set greybox. Every town-story location is a
layer stack with a locked vertical camera:
  L0 sky slot (pink plane, image later) -> L1 far silhouette card
  -> L2 mid silhouette card -> L3 stage ground (characters stand here,
  real contact) -> L4 foreground props (near camera).
Phase 2 (later): fill obj["slot_image"] paths (archived 3D renders are
the plate source) and wire image textures onto the slot cards.

Usage (Blender python):
  blender -b --factory-startup -noaudio --python set.py -- --set bench --render proofs/test-25d-bench.png
  blender -b --factory-startup -noaudio --python set.py -- --all --save pokhara-25d.blend
Sets: bench lakeside stall village city school park home
"""
import bpy, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SETS = ["bench", "lakeside", "stall", "village", "city", "school", "park", "home"]

# ---------- helpers ----------
_mats = {}
def mat(name, rgb, rough=1.0):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    _mats[name] = m
    return m

def link(obj, coll):
    coll.objects.link(obj)
    return obj

def quad(name, coll, cx, cy, cz, w, h, material, role=""):
    """Vertical card facing -Y (toward camera at y<0)."""
    hw, hh = w / 2, h / 2
    verts = [(-hw, 0, -hh), (hw, 0, -hh), (hw, 0, hh), (-hw, 0, hh)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [(0, 1, 2, 3)])
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.location = (cx, cy, cz)
    if material:
        me.materials.append(material)
    if role:
        ob["slot_role"] = role
        ob["slot_image"] = ""
    return link(ob, coll)

def silhouette(name, coll, cx, cy, base_z, material, profile, role="far"):
    """Card with a shaped top edge. profile = [(x,z)...] left->right, closed at base."""
    xs = [p[0] for p in profile]
    verts = [(x, 0, z - base_z) for x, z in profile]
    verts += [(xs[-1], 0, 0), (xs[0], 0, 0)]
    faces = [tuple(reversed(range(len(verts))))]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.location = (cx, cy, base_z)
    if material:
        me.materials.append(material)
    if role:
        ob["slot_role"] = role
        ob["slot_image"] = ""
    return link(ob, coll)

def box(name, coll, cx, cy, cz, sx, sy, sz, material):
    me = bpy.data.meshes.new(name)
    x0, x1, y0, y1, z0, z1 = -sx/2, sx/2, -sy/2, sy/2, -sz/2, sz/2
    v = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    me.from_pydata(v, [], f); me.update()
    ob = bpy.data.objects.new(name, me)
    ob.location = (cx, cy, cz)
    if material:
        me.materials.append(material)
    return link(ob, coll)

def ground_z(y):
    """Stage slope: z=0 at y=-15 rising to 1.2 at y=30 (meets mid card base)."""
    return max(0.0, (y + 15) / 45.0) * 1.2

def stage(name, coll, xo):
    """Sloped ground strip the characters stand on; runs under the camera
    front edge and back to the mid card so no slot leaks show."""
    verts = [(-16, -15, ground_z(-15)), (16, -15, ground_z(-15)),
             (16, 30, ground_z(30)), (-16, 30, ground_z(30))]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [(0, 1, 2, 3)]); me.update()
    ob = bpy.data.objects.new(name, me)
    ob.location = (xo, 0, 0)
    me.materials.append(M["ground"])
    return link(ob, coll)

def char_mark(name, coll, xo, x, y, h, material):
    """Capsule stand-in at story scale (h in metres, feet on stage)."""
    gz = ground_z(y)
    body_h = h * 0.62
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=h*0.16, radius2=h*0.10,
                                    depth=body_h, location=(xo+x, y, gz+body_h/2))
    body = bpy.context.object; body.name = name + "_body"
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=h*0.11,
                                         location=(xo+x, y, gz+body_h+h*0.11))
    head = bpy.context.object; head.name = name + "_head"
    for ob in (body, head):
        ob.data.materials.append(material)
        coll.objects.link(ob)
        bpy.context.collection.objects.unlink(ob)
    return body

M = {}
def mats():
    M["slot"]  = mat("SLOT_pink", (0.90, 0.20, 0.75), 1.0)
    M["far"]   = mat("far_bluegrey", (0.42, 0.50, 0.62), 1.0)
    M["mid"]   = mat("mid_greengrey", (0.35, 0.45, 0.35), 1.0)
    M["ground"]= mat("stage_ground", (0.52, 0.44, 0.34), 1.0)
    M["fg"]    = mat("fg_dark", (0.25, 0.22, 0.20), 1.0)
    M["fg2"]   = mat("fg_mid", (0.45, 0.38, 0.30), 1.0)
    M["markA"] = mat("mark_A", (0.85, 0.35, 0.20), 0.9)
    M["markB"] = mat("mark_B", (0.20, 0.55, 0.85), 0.9)
    M["markC"] = mat("mark_C", (0.30, 0.70, 0.35), 0.9)
    M["white"] = mat("block_white", (0.80, 0.78, 0.72), 1.0)

# Fishtail peak profile (x,z), left->right; fork notch at x=-4..0
PEAK = [(-60,14),(-42,20),(-26,27),(-14,33),(-7,37),(-4,35),(-1.5,38.5),(0,37.2),
        (2.5,38.2),(6,34),(12,28),(22,22),(34,18),(48,15),(60,13)]
HILLS = [(-45,10),(-30,14),(-15,11),(0,15),(15,12),(30,16),(45,11)]
ROOFS = [(-45,9),(-28,13),(-10,10),(8,14),(26,11),(45,9)]  # city/stall skyline card

FAR_FOR = {"bench": PEAK, "lakeside": PEAK, "village": PEAK, "stall": PEAK,
           "city": ROOFS, "school": HILLS, "park": HILLS, "home": None}
MID_FOR = {"bench": HILLS, "lakeside": HILLS, "village": HILLS, "stall": ROOFS,
           "city": ROOFS, "school": ROOFS, "park": HILLS, "home": None}

# Foreground blocks per set: (kind, x,y, zbase, sx,sy,sz, matkey)
FG = {
 "bench":    [("box",-3.4,-2.5,0, 2.2,0.7,0.5,"fg"), ("box",-3.4,-2.5,0.45, 2.2,0.25,0.4,"fg2"),
              ("cyl", 3.6,-3.0,0, 0.5,0.5,6.0,"fg")],
 "lakeside": [("box",-3.0,-2.5,0, 3.0,0.8,0.9,"fg2"), ("cyl",-4.2,-3.0,0, 0.4,0.4,4.0,"fg")],
 "stall":    [("box", 0.0,-2.2,0, 4.6,1.0,1.1,"fg2"), ("box", 0.0,-2.6,2.6, 5.2,1.6,0.18,"fg"),
              ("cyl",-2.4,-2.6,0, 0.35,0.35,3.0,"fg"), ("cyl",2.4,-2.6,0, 0.35,0.35,3.0,"fg")],
 "village":  [("box",-3.2,-2.5,0, 2.6,1.2,2.2,"white"), ("box",-3.2,-2.5,2.3, 3.0,1.5,0.5,"fg")],
 "city":     [("box",-3.4,-2.5,0, 2.4,1.2,3.4,"white"), ("box",3.4,-2.5,0, 2.4,1.2,2.6,"fg2")],
 "school":   [("box", 0.0, 8.0,0, 16.0,1.0,5.0,"white"), ("box", 0.0, 7.4,1.6, 1.6,0.3,3.2,"fg"),
              ("box",-4.5, 7.4,2.6, 2.2,0.3,1.6,"fg2"), ("box",4.5, 7.4,2.6, 2.2,0.3,1.6,"fg2")],
 "park":     [("box",-3.0,-2.5,0, 2.2,0.7,0.5,"fg"), ("cyl", 3.8,-3.0,0, 0.5,0.5,6.0,"fg"),
              ("cyl",-4.4,-3.2,0, 0.45,0.45,5.0,"fg")],
 "home":     [("box", 0.0, 9.0,0, 16.0,0.8,5.0,"white"), ("box",-3.0, 6.0,0, 1.8,1.0,0.9,"fg2"),
              ("box", 3.6, 4.0,0, 1.2,0.8,1.8,"fg")],
}
MARKS = {  # (x, y, h) per story mark A/B/C; close to camera so they read in frame
 "bench":    [(-1.2,-2,1.6),(1.4,0,1.5)],
 "lakeside": [(-1.6,-1,1.6),(1.2,1,1.8)],
 "stall":    [(-1.4,-3.5,1.6),(0.6,-4.5,1.5),(2.2,-2.5,1.8)],
 "village":  [(-1.0,-1,1.6),(1.6,0.5,1.5)],
 "city":     [(-1.8,-2,1.6),(0.4,-0.5,1.5),(2.4,-1.5,1.8)],
 "school":   [(-1.6,-3,1.6),(0.8,-2,1.5),(0.2,0.5,1.8)],
 "park":     [(-2.0,-2,1.6),(0.2,-1,1.5),(2.2,-2.5,1.8)],
 "home":     [(-1.4,-3,1.6),(1.0,-2,1.5)],
}

def build_set(name, xo):
    coll = bpy.data.collections.new("SET_" + name)
    bpy.context.scene.collection.children.link(coll)
    # L0 sky slot (image phase 2) + L1 far + L2 mid silhouettes (interior "home" has none)
    # Depths/heights sized to the 28mm portrait frustum: peak top ~26deg up, mid ~12deg.
    quad(f"{name}_sky", coll, xo, 70, 22, 280, 160, M["slot"], role="sky")
    if FAR_FOR[name]:
        prof = [(x, 2 + z * 0.78) for x, z in FAR_FOR[name]]
        silhouette(f"{name}_far", coll, xo, 48, 2, M["far"], prof)
    if MID_FOR[name]:
        prof = [(x, 1.2 + z * 0.8) for x, z in MID_FOR[name]]
        silhouette(f"{name}_mid", coll, xo, 30, 1.2, M["mid"], prof, role="mid")
    # L3 stage ground
    stage(f"{name}_stage", coll, xo)
    # L4 foreground blocks
    for i, (kind, x, y, zb, sx, sy, sz, mk) in enumerate(FG[name]):
        if kind == "box":
            box(f"{name}_fg{i}", coll, xo+x, y, zb+sz/2, sx, sy, sz, M[mk])
        else:
            bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=sx/2, radius2=sx/2,
                                            depth=sz, location=(xo+x, y, zb+ground_z(y)+sz/2))
            ob = bpy.context.object; ob.name = f"{name}_fg{i}"
            ob.data.materials.append(M[mk])
            coll.objects.link(ob); bpy.context.collection.objects.unlink(ob)
    # story marks (stand-ins; real R6 cast swapped in at engine phase)
    for tag, (x, y, h) in zip("ABC", MARKS[name]):
        char_mark(f"{name}_mark{tag}", coll, xo, x, y, h, M[f"mark{tag}"])
    # locked vertical camera
    cam = bpy.data.cameras.new(f"CAM_{name}")
    cam.lens = 28
    ob = bpy.data.objects.new(f"CAM_{name}", cam)
    ob.location = (xo, -16, 2.4)
    ob.rotation_euler = (math.radians(85), 0, 0)  # looking +Y, tilted up 5deg
    coll.objects.link(ob)
    return ob

def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    world = bpy.data.worlds.new("W")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.38, 0.45, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.5
    sun_d = bpy.data.lights.new("Sun", "SUN")
    sun_d.energy = 3.0
    sun_d.angle = math.radians(5)
    sun = bpy.data.objects.new("Sun", sun_d)
    sun.rotation_euler = (math.radians(55), 0, math.radians(20))
    sc.collection.objects.link(sun)

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    def arg(flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv else default
    setup()
    res = arg("--res", "1080x1920")
    rx, ry = (int(v) for v in res.lower().split("x"))
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = rx, ry
    bpy.context.scene.cycles.samples = int(arg("--samples", "16"))
    if "--all" in argv:
        for i, name in enumerate(SETS):
            build_set(name, i * 220)
        if "--save" in argv:
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, arg("--save")))
        print("BUILT_ALL", *SETS)
        return
    name = arg("--set", "bench")
    cam = build_set(name, 0)
    bpy.context.scene.camera = cam
    if "--save" in argv:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, arg("--save")))
    if "--render" in argv:
        out = arg("--render")
        if not os.path.isabs(out):
            out = os.path.join(HERE, out)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        bpy.context.scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print("RENDERED", name, out)

main()

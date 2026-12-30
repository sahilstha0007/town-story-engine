"""pokhara_ambience: whole Phewa Tal postcard set (dusk).

One place that carries the whole lakeside ambience: Tal Barahi island temple,
jetty, moored rowboats and gliding boats on the lake, the Lakeside shore road
with Harley-Davidson V-twin cruisers, a Newari/shop house row and a tea stall,
and the Machhapuchhre dusk backdrop.

Coords: x east, y north. Camera side is +y (inland); the lake is at -y.
"""
import math
import os

import bpy
from sets import (Batch, mat, emit_mat, plane, point, grass_mat, concrete_mat, asphalt_mat,
                  lowpoly_pine, tex_mat, pic_mat, pic_plane, backdrop_mat, box_tex_mat, lake_mat, tex_pick,
                  hexcol, _drive_socket)
from nepalikit import materials as nep_mats, ghar, hamlet
import proplib

ROAD_Y0, ROAD_Y1 = -3.8, 3.4
JETTY_X = -15.0
JETTY_END = -30.0
TEMPLE = (-12.0, -52.0)
SHORE_Y = -10.5
FAR_SHORE_Y = -128.0
BACKDROP_Y = -142.0


def _boat(name, x, y, yaw, z=-0.02):
    r = proplib.build(name)
    r.location = (x, y, z)
    r.rotation_euler = (0, 0, math.radians(yaw))
    return r


def _off(x, y, yaw, u, v=0.0):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return x + u * c - v * s, y + u * s + v * c


def _cow(B, x, y, yaw, sc, coat, dark, lying=False):
    """Simple street cow. Local +x is forward (head)."""
    def bx(u, v, z, sx, sy, sz, m):
        px, py = _off(x, y, yaw, u * sc, v * sc)
        B.box((px, py, z * sc), (sx * sc, sy * sc, sz * sc), m, yaw)

    if lying:
        bx(0, 0, 0.42, 1.85, 0.86, 0.78, coat)
        bx(1.02, 0, 0.68, 0.44, 0.36, 0.42, coat)
        bx(1.28, 0, 0.6, 0.2, 0.28, 0.24, dark)
        bx(0.98, 0.2, 0.96, 0.09, 0.09, 0.28, dark)
        bx(0.98, -0.2, 0.96, 0.09, 0.09, 0.28, dark)
        bx(-0.9, 0.16, 0.5, 0.36, 0.14, 0.14, coat)
        bx(-0.15, 0, 0.84, 0.62, 0.52, 0.07, dark)
    else:
        bx(0, 0, 0.88, 1.9, 0.82, 0.86, coat)
        for lu in (-0.62, 0.6):
            for lv in (-0.27, 0.27):
                bx(lu, lv, 0.28, 0.17, 0.17, 0.56, coat)
        bx(0.86, 0, 1.1, 0.42, 0.4, 0.48, coat)
        bx(1.16, 0, 1.12, 0.3, 0.3, 0.28, coat)
        bx(1.36, 0, 1.06, 0.16, 0.26, 0.22, dark)
        bx(0.9, 0.2, 1.44, 0.09, 0.09, 0.3, dark)
        bx(0.9, -0.2, 1.44, 0.09, 0.09, 0.3, dark)
        bx(-0.99, 0, 0.72, 0.08, 0.08, 0.64, coat)
        bx(-0.99, 0, 0.36, 0.14, 0.14, 0.2, dark)
        bx(0.1, 0, 1.33, 0.5, 0.3, 0.06, dark)


def _paraglider(B, x, y, z, sc, yaw, cols, harness):
    """Dusk paraglider: striped arc canopy, riser lines and a pilot in harness."""
    def px(u):
        p = _off(x, y, yaw, u * sc, 0.0)
        return p[0], p[1]

    for i in range(7):
        u = (i - 3) * 0.74
        cx, cy = px(u)
        B.box((cx, cy, z + (0.5 - 0.075 * u * u) * sc), (0.78 * sc, 0.36 * sc, 0.11 * sc),
              cols[i % len(cols)], yaw)
    for u in (-0.35, 0.55):
        cx, cy = px(u)
        B.box((cx, cy, z - 0.55 * sc), (0.04 * sc, 0.04 * sc, 2.2 * sc), harness, yaw)
    cx, cy = px(0.1)
    B.box((cx, cy, z - 2.0 * sc), (0.3 * sc, 0.28 * sc, 0.56 * sc), harness, yaw)
    B.box((cx, cy, z - 1.42 * sc), (0.7 * sc, 0.24 * sc, 0.07 * sc), harness, yaw)


def _glint_material(name, rel="flow/15_glint_strip.jpg", strength=1.0, alpha=0.30):
    """S04 sun-glitter card: keeps only the bright gold glint pixels of the Flow strip, fades all four
    UV edges so the card never reads as a decal, and shimmers with a frame-driven noise. Never hazed."""
    root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
    path = os.path.join(root, "assets", "textures", rel)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links.new
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hexcol("#ffd79a")
    em.inputs["Strength"].default_value = strength * 1.4
    _drive_socket(em.inputs["Strength"], None, "%g*(1+0.10*sin(frame*0.10))" % (strength * 1.4))
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    L(tc.outputs["UV"], tex.inputs["Vector"])
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    L(tex.outputs["Color"], bw.inputs[0])
    mask = nt.nodes.new("ShaderNodeMapRange")
    mask.interpolation_type = "SMOOTHSTEP"
    L(bw.outputs["Val"], mask.inputs["Value"])
    mask.inputs["From Min"].default_value = 0.16
    mask.inputs["From Max"].default_value = 0.55
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["UV"], sep.inputs[0])

    def fade(val_sock, a, b, flip=False):
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.interpolation_type = "SMOOTHSTEP"
        L(val_sock, mr.inputs["Value"])
        mr.inputs["From Min"].default_value = a
        mr.inputs["From Max"].default_value = b
        if flip:
            mr.inputs["To Min"].default_value = 1.0
            mr.inputs["To Max"].default_value = 0.0
        return mr

    f = mask.outputs["Result"]
    for mr in (fade(sep.outputs[0], 0.0, 0.14), fade(sep.outputs[0], 0.86, 1.0, True),
               fade(sep.outputs[1], 0.0, 0.18), fade(sep.outputs[1], 0.82, 1.0, True)):
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        L(f, mul.inputs[0])
        L(mr.outputs["Result"], mul.inputs[1])
        f = mul.outputs[0]
    mp = nt.nodes.new("ShaderNodeMapping")
    L(tc.outputs["UV"], mp.inputs["Vector"])
    _drive_socket(mp.inputs["Location"], 0, "frame*0.012")
    _drive_socket(mp.inputs["Location"], 1, "-frame*0.005")
    shim = nt.nodes.new("ShaderNodeTexNoise")
    shim.inputs["Scale"].default_value = 5.0
    shim.inputs["Detail"].default_value = 2.0
    L(mp.outputs["Vector"], shim.inputs["Vector"])
    smr = nt.nodes.new("ShaderNodeMapRange")
    L(shim.outputs["Fac"], smr.inputs["Value"])
    smr.inputs["From Min"].default_value = 0.35
    smr.inputs["From Max"].default_value = 0.65
    smr.inputs["To Min"].default_value = 0.55
    smr.inputs["To Max"].default_value = 1.0
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    L(f, mul.inputs[0])
    L(smr.outputs["Result"], mul.inputs[1])
    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    L(mul.outputs[0], mul2.inputs[0])
    mul2.inputs[1].default_value = alpha
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    L(mul2.outputs[0], mix.inputs[0])
    L(tr.outputs[0], mix.inputs[1])
    L(em.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    m["no_haze"] = True
    return m


def _foam_material(name="amb_shore_foam", strength=0.42, alpha=0.34):
    """Thin noise-alpha waterline shimmer band along the shore (never hazed)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links.new
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hexcol("#d5e6e2")
    em.inputs["Strength"].default_value = strength
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    L(geo.outputs["Position"], mp.inputs["Vector"])
    _drive_socket(mp.inputs["Location"], 0, "frame*0.008")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 3.2
    n.inputs["Detail"].default_value = 3.0
    n.inputs["Roughness"].default_value = 0.6
    L(mp.outputs["Vector"], n.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    L(n.outputs["Fac"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value = 0.42
    mr.inputs["From Max"].default_value = 0.64
    mr.inputs["To Max"].default_value = alpha
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    L(mr.outputs["Result"], mix.inputs[0])
    L(tr.outputs[0], mix.inputs[1])
    L(em.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    m["no_haze"] = True
    return m


def _water_card(name, cx, cy, hw, hl, yaw_deg, material, z=0.045):
    """Flat card on the water surface (half-extents hw x hl, rotated about z). Never shadows or reflects."""
    bpy.ops.mesh.primitive_plane_add(size=2, location=(cx, cy, z))
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(material)
    ob.scale = (hw, hl, 1)
    ob.rotation_euler = (0, 0, math.radians(yaw_deg))
    for a in ("visible_shadow", "visible_diffuse", "visible_glossy"):
        try:
            setattr(ob, a, False)
        except Exception:
            pass
    return ob


def build(rng, lk):
    lit = lk.get("name") in ("dusk", "night")
    NM = nep_mats("amb", real=True)
    grass = tex_mat("amb_grass", "grass", tile=8.0, tint="#7c8f5e", tint_mix=0.38, bright=1.0, rough=0.95, normal=0.5)
    sand = box_tex_mat("amb_sand", "pebbles", tile=4.5, tint="#d6bf96", tint_mix=0.38, bright=1.08, rough=0.9,
                       normal=0.35, rough_tex=True)
    wetsand = box_tex_mat("amb_wetsand", "pebbles", tile=4.5, tint="#7b6a55", tint_mix=0.50, bright=0.82, rough=0.32,
                          normal=0.22, rough_tex=True)
    # S14 day/night can override any of these via look["water"] = {...}
    w = lk.get("water", {})
    water = lake_mat("amb_lake", deep=w.get("deep", "#0c2f3c"), shallow=w.get("shallow", "#1f5c66"),
                     rough_far=w.get("rough_far", 0.05), rough_near=w.get("rough_near", 0.24),
                     shore_y=SHORE_Y, bump=w.get("bump", 0.10), wind=w.get("wind", 1.0),
                     breeze=w.get("breeze", "#3f838a"), breeze_rough=w.get("breeze_rough", (0.16, 0.30)),
                     fine=w.get("fine", 0.30), animate=w.get("animate", True))
    st_k, st_m = tex_pick("flow/65_stonepave", "stone", 0.12, 0.22)
    stone = box_tex_mat("amb_stone", st_k, tile=3.6, tint="#a39c90", tint_mix=st_m, rough=0.88, normal=0.6,
                        grime=0.35, grime_height=1.2, rough_tex=True)
    ls_k, ls_m = tex_pick("flow/65_stonepave", "stone", 0.42, 0.42)
    lightstone = box_tex_mat("amb_lightstone", ls_k, tile=2.8, tint="#c7bda9", tint_mix=ls_m, bright=1.08,
                             rough=0.86, normal=0.5, rough_tex=True)
    wood = box_tex_mat("amb_wood", "wood", tile=2.4, tint="#77502e", tint_mix=0.45, rough=0.72, normal=0.45,
                       grime=0.18, grime_height=0.8)
    darkwood = box_tex_mat("amb_darkwood", "wood", tile=2.2, tint="#3c2716", tint_mix=0.68, rough=0.68, normal=0.45)
    white = box_tex_mat("amb_white", "plaster", tile=3.0, tint="#e8dfcc", tint_mix=0.46, bright=1.02, rough=0.86,
                        normal=0.22, grime=0.28, grime_height=1.6, rough_tex=True)
    ro_k, ro_m = tex_pick("flow/64_slateroof", "rooftile", 0.10, 0.34)
    slate = box_tex_mat("amb_slate", ro_k, tile=3.2, tint="#8196b0", tint_mix=ro_m, bright=0.88, rough=0.74,
                        normal=0.8, grime=0.14, grime_height=0.9, rough_tex=True)
    tn_k, tn_m = tex_pick("flow/62_tin_rust", "tin", 0.08, 0.50)
    tin = box_tex_mat("amb_tin", tn_k, tile=2.0, tint="#7c8896", tint_mix=tn_m, bright=0.82, rough=0.5,
                      normal=0.5, metal=0.3, spec=0.55, rough_tex=True)
    gold = mat("amb_gold", "#dfb040", 0.24, spec=0.85)
    leaf = mat("amb_leaf", "#325c2c", 0.88)
    trunkm = box_tex_mat("amb_trunk", "wood", tile=1.2, tint="#4c3524", tint_mix=0.72, rough=0.9, normal=0.45)
    road = asphalt_mat("amb_road")
    pave = concrete_mat("amb_pave", tint="#cfc6b4")
    kerb = concrete_mat("amb_kerb", tint="#d8d2c6")
    paint = mat("amb_paintline", "#e8e2d2", 0.8)
    lampglow = emit_mat("amb_lamp", "#ffc27a", 3.0)
    kettle = mat("amb_kettle", "#3a3d44", 0.4, spec=0.6)
    glassm = mat("amb_glass", "#d8e4e6", 0.2, spec=0.6)
    mari1, mari2 = NM["mari1"], NM["mari2"]

    # ---- lake + shores
    plane("amb_lake", -140, -170, 140, SHORE_Y, 0.02, water)
    plane("amb_sand", -90, SHORE_Y, 90, -8.6, 0.03, sand)
    plane("amb_wetsand", -90, SHORE_Y - 0.3, 90, SHORE_Y + 0.9, 0.032, wetsand)
    _water_card("amb_shore_foam", 0, SHORE_Y + 0.12, 88, 0.45, 0, _foam_material(), z=0.05)
    # S04 sun-glitter path: 3 soft cards narrow with distance, toward the bright left horizon
    glint = _glint_material("amb_glint", strength=1.15, alpha=0.34)
    for gi, (gx, gy, hw, hl, gyaw) in enumerate(((3.0, -27.0, 7.5, 10.0, 5.0),
                                                 (5.0, -50.0, 5.5, 12.0, 4.0),
                                                 (6.5, -82.0, 4.0, 19.0, 3.0))):
        _water_card("amb_glint_%d" % gi, gx, gy, hw, hl, gyaw, glint, z=0.045 + 0.002 * gi)
    plane("amb_prom", -75, -8.6, 75, -4.3, 0.035, pave)
    plane("amb_road", -75, ROAD_Y0, 75, ROAD_Y1, 0.04, road)
    plane("amb_foot", -75, ROAD_Y1 + 0.4, 75, 5.8, 0.035, pave)
    plane("amb_ground", -75, 5.8, 75, 48, 0.0, grass)

    # ---- Machhapuchhre dusk plate far north (emission, never hazed)
    root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
    img_path = os.path.join(root, "assets", "textures", "flow", "01_peak_dusk.jpg")
    if not os.path.exists(img_path):
        img_path = os.path.join(root, "assets", "textures", "pokhara-backdrop.jpg")
    if os.path.exists(img_path):
        bm = backdrop_mat("amb_backdrop", img_path, strength=1.15, sky_key=(0.16, 0.36), sky_tint=[
            (0.00, (1.00, 1.00, 1.00)), (0.55, (1.00, 1.00, 1.00)), (0.70, (1.00, 0.97, 0.96)),
            (0.78, (0.86, 1.00, 1.05)), (0.85, (0.60, 1.05, 1.12)), (0.92, (0.44, 1.02, 1.00)),
            (1.00, (0.38, 1.00, 0.97))])
        # placeholder until S10 swaps the portrait plate: scaled about the old camera band (y~12, z~6)
        # by 1.71 so the peak keeps its apparent size 64 m further back (y -78 -> -142).
        bpy.ops.mesh.primitive_plane_add(size=2, location=(0, BACKDROP_Y, 47))
        pl = bpy.context.object
        pl.name = "amb_backdrop"
        pl.data.materials.append(bm)
        pl.scale = (188, 82, 1)
        pl.rotation_euler = (math.radians(90), 0, 0)
        for a in ("visible_shadow", "visible_diffuse", "visible_glossy"):
            try:
                setattr(pl, a, False)
            except Exception:
                pass
        # side extensions: sample the plate's outer 3 % columns, stretched outward. Oblique views
        # (house row / road shots) then see a seamless horizon instead of the plate edge.
        for sgn in (-1, 1):
            bpy.ops.mesh.primitive_plane_add(size=2, location=(sgn * 375.5, BACKDROP_Y - 1.4, 47))
            ex = bpy.context.object
            ex.name = "amb_backdrop_side"
            ex.data.materials.append(bm)
            ex.scale = (188, 82, 1)
            ex.rotation_euler = (math.radians(90), 0, 0)
            me = ex.data
            for poly in me.polygons:
                for li in poly.loop_indices:
                    lx = me.vertices[me.loops[li].vertex_index].co.x
                    if sgn < 0:
                        u = 0.015 * (1.0 - lx)
                    else:
                        u = 1.0 - 0.015 * (lx + 1.0)
                    me.uv_layers.active.data[li].uv = (u, me.uv_layers.active.data[li].uv[1])
            for a in ("visible_shadow", "visible_diffuse", "visible_glossy"):
                try:
                    setattr(ex, a, False)
                except Exception:
                    pass

    B = Batch("amb_set")

    # ---- road paint, kerbs, promenade parapet
    for x in range(-72, 73, 5):
        B.box((x, -0.2, 0.052), (2.4, 0.14, 0.02), paint)
    for ly in (ROAD_Y0 + 0.45, ROAD_Y1 - 0.45):
        B.box((0, ly, 0.052), (150, 0.13, 0.02), paint)
    B.box((0, ROAD_Y0 - 0.25, 0.08), (150, 0.5, 0.16), kerb)
    B.box((0, ROAD_Y1 + 0.2, 0.08), (150, 0.5, 0.16), kerb)
    B.box((0, -8.85, 0.2), (150, 0.28, 0.4), stone)
    for px in range(-35, 36, 5):
        if abs(px - JETTY_X) < 2.0:
            continue
        B.box((px, -8.85, 0.55), (0.34, 0.34, 1.1), stone)

    # ---- jetty west (leading line onto the lake, ends ~y -30)
    for i in range(10):
        B.box((JETTY_X, -12.0 - i * 1.85, 0.5), (2.3, 1.95, 0.18), wood)
    for py in (-12.6, -16.5, -20.4, -24.4, -28.4):
        for px in (JETTY_X - 1.05, JETTY_X + 1.05):
            B.box((px, py, 0.25), (0.26, 0.26, 1.25), darkwood)
    B.box((JETTY_X + 1.0, -29.4, 1.75), (0.16, 0.16, 3.5), darkwood)
    B.box((JETTY_X + 0.7, -29.4, 3.42), (0.75, 0.08, 0.08), darkwood)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(JETTY_X + 0.32, -29.4, 3.3))
    bulb = bpy.context.object
    bulb.name = "amb_jetty_bulb"
    bulb.data.materials.append(lampglow)
    point((JETTY_X + 0.32, -29.4, 3.3), "#ffc27a", 40, 0.5)

    # ---- Tal Barahi island temple
    IX, IY = TEMPLE
    B.box((IX, IY, 0.42), (7.2, 6.4, 0.84), stone)
    B.box((IX, IY, 0.92), (5.6, 4.8, 0.2), lightstone)
    B.box((IX, IY, 2.12), (3.2, 2.9, 2.4), white)
    B.box((IX, IY, 3.44), (4.5, 4.2, 0.26), slate)
    B.box((IX, IY, 4.34), (2.1, 2.0, 1.6), white)
    B.box((IX, IY, 5.24), (3.1, 3.0, 0.22), slate)
    B.cone((IX, IY, 5.36), 0.32, 0.0, 1.55, gold, 6, 0)
    for sx in (-1.3, 1.3):
        B.box((IX + sx, IY + 1.2, 2.0), (0.3, 0.3, 2.0), wood)
    for si in range(3):
        B.box((IX + 1.9, IY + 3.5 + si * 0.42, 0.44 - si * 0.16), (2.4, 0.46, 0.28), lightstone)
    point((IX, IY + 2.6, 2.0), "#ffc27a", 45, 0.5)

    # ---- far shore strip + small distant hamlet across the lake
    Bfar = Batch("amb_farshore")
    Bfar.box((0, FAR_SHORE_Y, 0.14), (240, 7.0, 0.30), mat("amb_shorem", "#2c5a3a", 0.95))
    hamlet(Bfar, [NM["ochre"], NM["white"], NM["rose"], NM["sand"]], [NM["slate"], NM["tile"]],
           NM["winlit"] if lit else None, rng, -42, 42, FAR_SHORE_Y - 1.2, 0.3, 14, w=(1.6, 2.4), gap=2.6,
           lit_prob=0.7, face=1)
    Bfar.build()

    # ---- house row along the inland side of the road (fronts toward the camera)
    houses = [
        (-10.6, 9.0, 6.2, 3.9, 2, 2.35, "shop", NM["teal"], NM["red"], 1, False),
        (10.5, 9.0, 6.0, 3.8, 3, 2.30, "newari", None, None, 2, False),
        (-18.6, 9.4, 5.6, 3.8, 2, 2.30, "ghar", NM["ochre"], None, 3, True),
        (18.2, 9.6, 5.4, 3.8, 2, 2.30, "shop", NM["rose"], NM["green"], 4, False),
        (-26.6, 9.6, 5.2, 3.6, 2, 2.25, "newari", None, None, 5, False),
        (26.2, 9.4, 5.2, 3.6, 2, 2.25, "ghar", NM["white"], None, 6, True),
    ]
    for hx, hy, w, d, fl, fh, kind, wall, sign, seed, chim in houses:
        ghar(B, NM, hx, hy, w=w, d=d, floors=fl, fh=fh, kind=kind, wall=wall, sign=sign,
             face=1, lit=lit, seed=seed, chimney=chim)
    pic_plane("amb_sign_food", (18.2, 11.98, 2.45), 3.0, 0.75,
              pic_mat("amb_sign_foodm", "flow/24_sign_food.jpg", 1.0), flip=True)
    pic_plane("amb_sign_momo", (10.5, 10.98, 2.45), 2.8, 0.7,
              pic_mat("amb_sign_momom", "flow/25_sign_momo.jpg", 1.0), flip=True)
    pic_plane("amb_sign_lodge", (-10.6, 11.06, 2.45), 2.7, 0.68,
              pic_mat("amb_sign_lodgem", "flow/26_sign_lodge.jpg", 1.0), flip=True)
    # marigold pots by the doors
    terracotta = mat("amb_pot", "#96512f", 0.82)
    for hx, hy, w, d, fl, fh, kind, wall, sign, seed, chim in houses:
        fy = hy + d / 2.0 + 0.42
        for px_ in (-(w * 0.30), w * 0.30):
            B.box((hx + px_, fy, 0.17), (0.3, 0.3, 0.34), terracotta)
            B.box((hx + px_, fy, 0.46), (0.42, 0.42, 0.26), leaf)
            B.box((hx + px_, fy, 0.66), (0.34, 0.34, 0.18), mari1 if (seed % 2) else mari2)

    # ---- tea stall on the inland footpath, front toward the camera
    STX, STY = 3.5, 6.1
    B.box((STX, STY, 0.55), (3.6, 1.25, 1.1), wood)
    B.box((STX, STY, 1.16), (3.95, 1.5, 0.12), darkwood)
    B.box((STX, STY + 0.66, 0.42), (3.3, 0.08, 0.72), darkwood)
    for sx in (-1.78, 1.78):
        B.box((STX + sx, STY - 0.4, 1.98), (0.14, 0.14, 3.96), darkwood)
        B.box((STX + sx, STY + 0.42, 1.70), (0.11, 0.11, 3.4), darkwood)
    B.box((STX, STY, 3.6), (4.2, 2.5, 0.14), tin)
    B.box((STX, STY + 1.28, 3.42), (4.2, 0.6, 0.12), slate)
    B.box((STX, STY + 0.72, 2.58), (3.15, 0.09, 0.92), darkwood)
    pic_plane("amb_stall_sign", (STX, STY + 0.79, 2.58), 2.95, 0.74,
              pic_mat("amb_stall_signm", "flow/23_sign_tea.jpg", 1.05), flip=True)
    # back (promenade-side) face of the stall: same board so the sign reads from the lake side too
    B.box((STX, STY - 0.66, 2.58), (3.15, 0.09, 0.92), darkwood)
    pic_plane("amb_stall_sign_n", (STX, STY - 0.735, 2.58), 2.95, 0.74,
              pic_mat("amb_stall_sign_nm", "flow/23_sign_tea.jpg", 1.05), flip=False)
    B.box((STX - 0.95, STY + 0.1, 1.44), (0.36, 0.36, 0.42), kettle)
    B.box((STX - 0.68, STY + 0.1, 1.5), (0.26, 0.10, 0.10), kettle)
    B.box((STX - 0.95, STY + 0.1, 1.68), (0.30, 0.10, 0.06), darkwood)
    for gi in range(4):
        B.box((STX - 0.15 + gi * 0.36, STY + 0.28, 1.32), (0.13, 0.13, 0.22), glassm)
    B.box((STX + 0.9, STY + 0.05, 1.36), (0.5, 0.34, 0.28), stone)
    for i in range(13):
        t = i / 12.0
        B.box((STX - 1.62 + 3.24 * t, STY + 0.73, 1.14 - 0.16 * (1 - (2 * t - 1) ** 2)),
              (0.2, 0.14, 0.2), mari1 if i % 2 else mari2)
    steam = emit_mat("amb_steam", "#fff0dc", 1.1)
    B.box((STX - 0.95, STY + 0.1, 1.92), (0.10, 0.10, 0.10), steam)
    B.box((STX - 0.86, STY + 0.12, 2.17), (0.13, 0.13, 0.13), steam)
    B.box((STX - 0.98, STY + 0.08, 2.45), (0.16, 0.16, 0.16), steam)
    point((STX, STY + 0.5, 2.3), "#ffc27a", 30, 0.5)

    # ---- street lamps + warm bulbs (5 promenade, 4 footpath)
    for lx in (-28, -14, 0, 14, 28):
        B.box((lx, -8.05, 1.7), (0.12, 0.12, 3.4), darkwood)
        B.box((lx + 0.32, -8.05, 3.36), (0.72, 0.08, 0.08), darkwood)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.19, location=(lx + 0.62, -8.05, 3.22))
        bl = bpy.context.object
        bl.name = "amb_lampbulb"
        bl.data.materials.append(lampglow)
    for lx in (-24, -8, 8, 24):
        B.box((lx, 4.2, 1.7), (0.12, 0.12, 3.4), darkwood)
        B.box((lx - 0.32, 4.2, 3.36), (0.72, 0.08, 0.08), darkwood)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.19, location=(lx - 0.62, 4.2, 3.22))
        bl = bpy.context.object
        bl.name = "amb_lampbulb"
        bl.data.materials.append(lampglow)
    for lx, ly in ((-14, -8.0), (0, -8.0), (14, -8.0), (-8, 4.2), (8, 4.2)):
        point((lx, ly, 3.1), "#ffc27a", 38, 0.55)

    # ---- benches on the promenade facing the lake
    for bx in (-6.0, 7.5, 18.5, 24.5):
        B.box((bx, -7.35, 0.56), (3.8, 0.55, 0.16), wood)
        for zz in (0.98, 1.28):
            B.box((bx, -7.05, zz), (3.8, 0.11, 0.32), wood)
        for sx in (-1.55, 1.55):
            B.box((bx + sx, -7.35, 0.28), (0.18, 0.5, 0.56), darkwood)

    # ---- prayer flags: one jetty pole -> promenade lamp string + one across-road string
    flagm = [NM["blue"], NM["white"], NM["red"], NM["green"], NM["gold"]]
    for i in range(20):
        t = i / 19.0
        fx = (JETTY_X + 0.7) + (-14.3 - (JETTY_X + 0.7)) * t
        fy = -29.4 + (-8.05 + 29.4) * t
        fz = 3.42 + (3.5 - 3.42) * t - 1.0 * (1 - (2 * t - 1) ** 2)
        B.box((fx, fy, fz), (0.26, 0.26, 0.22), flagm[i % 5])
    for (ax, ay, az), (bx_, by_, bz_) in (((-11.0, 11.0, 6.2), (-14.3, -8.05, 3.5)),):
        for i in range(22):
            t = i / 21.0
            fx = ax + (bx_ - ax) * t
            fy = ay + (by_ - ay) * t
            fz = az + (bz_ - az) * t - 1.0 * (1 - (2 * t - 1) ** 2)
            B.box((fx, fy, fz), (0.22, 0.22, 0.24), flagm[i % 5])

    # ---- pines on the flanks + temple island
    Bt = Batch("amb_trees")
    lowpoly_pine(Bt, -33.5, 9.0, 1.5, leaf, trunkm, 0.4)
    lowpoly_pine(Bt, 33.5, 8.6, 1.4, leaf, trunkm, 1.1)
    lowpoly_pine(Bt, -31.0, -6.2, 1.15, leaf, trunkm, 2.0)
    lowpoly_pine(Bt, 31.5, -6.6, 1.2, leaf, trunkm, 0.8)
    lowpoly_pine(Bt, IX - 2.8, IY - 1.2, 0.95, leaf, trunkm, 0.3)
    lowpoly_pine(Bt, IX + 2.7, IY - 1.5, 0.8, leaf, trunkm, 1.5)
    for tx_, ty_, ts_ in ((18.5, 16.5, 1.8), (21.5, 15.4, 1.95), (24.5, 17.0, 1.7)):
        lowpoly_pine(Bt, tx_, ty_, ts_, leaf, trunkm, (tx_ * 0.37) % 3.0)
    Bt.build()
    B.build()

    # ---- boats: 2 mooring clusters (4 by the jetty + 3 on the east shore) and 1 pulled onto the sand
    kinds = ("rowboat", "rowboat_red", "rowboat_yellow", "rowboat_blue")
    for k, (bx, by, yaw) in enumerate((
            (JETTY_X - 2.1, -19.0, 8), (JETTY_X + 2.2, -22.4, 188),
            (JETTY_X - 2.2, -25.6, 174), (JETTY_X + 2.2, -27.6, 8),
            (-4.2, -13.9, 168), (-1.4, -13.5, 6), (1.4, -14.1, 76))):
        _boat(kinds[k % 4], bx, by, yaw)
    _boat("rowboat_red", 5.6, -9.65, 68, z=0.14)

    # ---- parked Harley-Davidson cruisers on the inland footpath (static)
    for nm, bx, by, byaw in (("harley", -4.2, 4.72, -72), ("harley_red", -7.6, 5.02, -108),
                             ("harley_orange", -0.8, 5.08, -82), ("harley_blue", 11.4, 5.15, -84)):
        r = proplib.build(nm)
        r.location = (bx, by, 0.06)
        r.rotation_euler = (0, 0, math.radians(byaw))

    # ---- wildflowers: 3 tight clusters in the lane between the teal shop and the newari house
    flowerpink = mat("amb_flowerpink", "#f28bb4", 0.7)
    fcols = (white, gold, flowerpink)
    for ci, (cx, cy) in enumerate(((-5.0, 8.4), (5.6, 10.2), (-1.8, 12.2))):
        for j in range(5):
            x, y = cx + rng.uniform(-0.6, 0.6), cy + rng.uniform(-0.6, 0.6)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(x, y, 0.12))
            ob = bpy.context.object
            ob.name = "amb_flower"
            ob.data.materials.append(fcols[(ci + j) % 3])

    # ---- cows on the green flanks, clear of the road, promenade and Harley hero lane
    Bc = Batch("amb_cows")
    coat_w = mat("amb_coww", "#e6ddca", 0.9)
    coat_b = mat("amb_cowb", "#8a5a3a", 0.9)
    coat_d = mat("amb_cowd", "#3a2c22", 0.85)
    _cow(Bc, 16.8, 7.2, 200, 1.0, coat_b, coat_d)
    _cow(Bc, -23.0, 7.4, 22, 0.95, coat_w, coat_d)
    Bc.build()

    # ---- paragliders: 2 far apart, one in the open sky upper-right, one low over the far lake
    Bp = Batch("amb_paragliders")
    harness = mat("amb_harness", "#23252c", 0.8)
    _paraglider(Bp, -20.0, -72.0, 31.0, 1.25, 12, [NM["red"], NM["gold"]], harness)
    _paraglider(Bp, 20.0, -82.0, 17.0, 1.2, -8, [NM["blue"], NM["white"]], harness)
    Bp.build()

    # ---- dusk motes removed (declutter); a few birds over the far water
    birdm = mat("amb_bird", "#2a2a33", 0.9)
    Bb = Batch("amb_birds")
    for bx, by, bz, sc in ((-7.0, -84, 25.0, 0.55), (-5.0, -85, 26.0, 0.45), (9.0, -86, 27.0, 0.5),
                           (10.8, -85.4, 26.4, 0.42)):
        Bb.box((bx - sc, by, bz + 0.22 * sc), (0.85 * sc, 0.08, 0.08), birdm, yaw=18)
        Bb.box((bx + sc, by, bz + 0.22 * sc), (0.85 * sc, 0.08, 0.08), birdm, yaw=-18)
    Bb.build()

"""Backdrop sky, far ground and layered 3D Himalaya (haze ridges + snowy range)."""
import math
import bpy
from sets import plane, tex_mat, hexcol
from pokhara_stall import _all3d_backdrop, _SKY_PALETTES
from . import palette


# Dusk aerial-perspective palette (local to sky so palette.py stays untouched).
_SKY_SNOW = ("#8f88a8", "#9d98b8", "#b9b3cb", "#d6c8d5", "#e6d2d2")
_SKY_MID = ("#8b809f", "#a08fa9", "#b89aab")
_SKY_FRONT = ("#9287a6", "#a892a4", "#bd9ea4")
_SKY_HAZE = "#a596b5"


def _c01(v):
    return max(0.0, min(1.0, v))


def _elev_crest(peaks, detail, az0, az1, radius, freqs=(1.5, 3.3, 6.1), eye_z=1.6):
    """Return crest fn(az) in world z for a polar ridge of given radius."""
    def fn(az):
        el = 0.0
        for a, h, w in peaks:
            d = (az - a) / w
            el += h * math.exp(-d * d)
        t = (0.55 * math.sin(az * freqs[0] + 0.4)
             + 0.28 * math.sin(az * freqs[1] + 1.7)
             + 0.17 * math.sin(az * freqs[2] + 2.5))
        el = max(0.5, el + detail * t * min(1.0, el / 12.0))
        env = _c01(min(az - az0, az1 - az) / 3.0)
        el *= env * env * (3.0 - 2.0 * env)
        return eye_z + math.tan(math.radians(el)) * radius
    return fn


def _ridge_obj(name, mat, az0, az1, radius, crest_fn, depth, nseg=132):
    """Polar ridge wall with a jagged crest and sloping front/back faces."""
    rows = (-0.32, -0.15, 0.0, 0.17, 0.36)
    cx, cy, base_z = 4.0, 7.0, -2.0
    azs = [az0 + (az1 - az0) * i / (nseg - 1) for i in range(nseg)]
    verts = []
    for w in rows:
        for i, az in enumerate(azs):
            a = math.radians(az)
            rad = radius + w * depth
            x = cx + rad * math.cos(a)
            y = cy + rad * math.sin(a)
            c = crest_fn(az)
            if w == 0.0 or i in (0, nseg - 1):
                z = c if w == 0.0 and 0 < i < nseg - 1 else base_z
            else:
                drop = 1.0 - abs(w) ** 1.25
                bump = 0.9 + 0.1 * (0.5 * math.sin(az * 2.3 + w * 9.0 + 1.1)
                                    + 0.5 * math.sin(az * 5.1 - w * 7.0))
                z = base_z + (c - base_z) * drop * bump
            verts.append((x, y, max(base_z, z)))
    faces = []
    for j in range(len(rows) - 1):
        a0, b0 = j * nseg, (j + 1) * nseg
        for i in range(nseg - 1):
            faces.append((a0 + i, a0 + i + 1, b0 + i + 1, b0 + i))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    me.update()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy"):
        try:
            setattr(ob, attr, False)
        except Exception:
            pass
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _ridge_mat(name, stops, zmin, zmax, noise_amt, noise_scale, haze_amt, emis):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m["no_haze"] = True
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links.new
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(geo.outputs["Position"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = zmin
    mr.inputs["From Max"].default_value = zmax
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    L(sep.outputs["Z"], mr.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    while len(els) < len(stops):
        els.new(0.5)
    for e, (pos, col) in zip(els, stops):
        e.position = pos
        e.color = hexcol(col)
    L(mr.outputs["Result"], ramp.inputs[0])
    col = ramp.outputs["Color"]
    if noise_amt > 0.0:
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.noise_dimensions = "3D"
        nz.inputs["Scale"].default_value = noise_scale
        nz.inputs["Detail"].default_value = 4.0
        nz.inputs["Roughness"].default_value = 0.6
        L(geo.outputs["Position"], nz.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeMapRange")
        nm.interpolation_type = "SMOOTHSTEP"
        nm.clamp = True
        nm.inputs["From Min"].default_value = 0.45
        nm.inputs["From Max"].default_value = 0.72
        nm.inputs["To Min"].default_value = 0.0
        nm.inputs["To Max"].default_value = noise_amt
        L(nz.outputs["Fac"], nm.inputs["Value"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        L(nm.outputs["Result"], mix.inputs[0])
        L(col, mix.inputs[6])
        mix.inputs[7].default_value = (0.62, 0.60, 0.72, 1.0)
        col = mix.outputs[2]
    if haze_amt > 0.0:
        hm = nt.nodes.new("ShaderNodeMix")
        hm.data_type, hm.blend_type = "RGBA", "MIX"
        hm.inputs[0].default_value = haze_amt
        L(col, hm.inputs[6])
        hm.inputs[7].default_value = hexcol(_SKY_HAZE)
        col = hm.outputs[2]
    em = nt.nodes.new("ShaderNodeEmission")
    L(col, em.inputs["Color"])
    em.inputs["Strength"].default_value = emis
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    L(em.outputs[0], out.inputs["Surface"])
    return m


def build(k):
    plane("pct_ground_far", -500, -1200, 500, -50, -0.06,
          tex_mat("pct_far_grass", "grass", tile=16.0, tint=palette.FAR_GRASS_TINT, tint_mix=0.5,
                  rough=0.95, normal=0.3))
    # Shared Machhapuchhre backdrop: keep lane's hero framing untouched.
    # Wire palette.SKY_UPPER_TINT into the shared dusk sky gradient just for this set build.
    old_dusk = _SKY_PALETTES.get("dusk")
    if old_dusk:
        _SKY_PALETTES["dusk"] = old_dusk[:3] + (palette.SKY_UPPER_TINT,) + old_dusk[4:]
    try:
        _all3d_backdrop(k["lk"], loc=(60.0, -520.0, -15.0), scale=0.80)
    finally:
        if old_dusk:
            _SKY_PALETTES["dusk"] = old_dusk

    # Layered range for the street/shop viewing arc (az -148..-102): dusty-rose haze
    # hill in front, rose-lavender mid ridge, then the snow range behind.
    snow_mat = _ridge_mat(
        "pct_sky_snow_mat",
        [(0.0, _SKY_SNOW[0]), (0.30, _SKY_SNOW[1]), (0.58, _SKY_SNOW[2]),
         (0.82, _SKY_SNOW[3]), (1.0, _SKY_SNOW[4])],
        zmin=0.0, zmax=520.0, noise_amt=0.45, noise_scale=0.008, haze_amt=0.30, emis=0.84)
    mid_mat = _ridge_mat(
        "pct_sky_mid_mat",
        [(0.0, _SKY_MID[0]), (0.55, _SKY_MID[1]), (1.0, _SKY_MID[2])],
        zmin=0.0, zmax=290.0, noise_amt=0.25, noise_scale=0.011, haze_amt=0.36, emis=0.78)
    front_mat = _ridge_mat(
        "pct_sky_haze_mat",
        [(0.0, _SKY_FRONT[0]), (0.55, _SKY_FRONT[1]), (1.0, _SKY_FRONT[2])],
        zmin=0.0, zmax=155.0, noise_amt=0.18, noise_scale=0.014, haze_amt=0.42, emis=0.74)

    snow_peaks = [(-145.0, 11.0, 2.4), (-140.0, 21.5, 3.0), (-133.5, 23.5, 3.2),
                  (-127.0, 20.5, 3.2), (-120.5, 19.0, 3.1), (-114.5, 16.5, 3.0),
                  (-108.5, 13.0, 2.8), (-104.5, 7.0, 2.4)]
    mid_peaks = [(-144.0, 11.0, 3.5), (-137.0, 16.5, 4.8), (-128.0, 15.6, 5.0),
                 (-119.0, 14.8, 4.8), (-111.0, 12.6, 4.5), (-103.0, 7.0, 3.5)]
    front_peaks = [(-146.0, 8.0, 4.0), (-137.0, 11.8, 5.5), (-127.0, 11.2, 5.5),
                   (-117.0, 10.4, 5.3), (-108.0, 8.6, 4.5), (-101.0, 5.5, 3.5)]

    snow_r, mid_r, front_r = 1150.0, 900.0, 700.0
    _ridge_obj("pct_sky_himalaya_snow", snow_mat, -148.0, -104.0, snow_r,
               _elev_crest(snow_peaks, 1.4, -148.0, -104.0, snow_r), depth=420.0)
    _ridge_obj("pct_sky_ridge_mid", mid_mat, -148.0, -102.0, mid_r,
               _elev_crest(mid_peaks, 1.0, -148.0, -102.0, mid_r, freqs=(1.1, 2.4, 4.6)), depth=340.0)
    _ridge_obj("pct_sky_haze_hill", front_mat, -149.0, -100.0, front_r,
               _elev_crest(front_peaks, 0.6, -149.0, -100.0, front_r, freqs=(0.8, 1.9, 3.8)), depth=260.0)

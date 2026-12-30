"""pokhara_props: reusable deterministic vegetation & Nepali street-pocket props for Pokhara sets.

All builders merge geometry into caller-supplied ``sets.Batch`` instances so scene
object count stays low (one mesh per material per batch). Colours are muted olive,
straw, and cool deep forest greens tuned for warm AgX dusk light — no neon tints,
no stacked uniform cones, and no alpha billboard cards.

Public API:
    props_materials(pfx="pkp") -> dict[str, Material]
    broadleaf_tree(B, M, x, y, z, scale=1.0, seed=0)
    pine_tree(B, M, x, y, z, scale=1.0, seed=0)
    shrub(B, M, x, y, z, scale=1.0, seed=0)
    grass_clump(B, M, x, y, z=0.0, radius=0.45, count=14, height=0.48, seed=0)
    grass_field(B, M, rect, z_fn=None, density=0.35, min_dist=0.9, keep_clear_fn=None, seed=0) -> int
    reeds(B, M, x, y, z=-0.08, count=18, height=1.25, seed=0)
    wildflower_patch(B, M, x, y, z=0.0, radius=0.9, count=8, seed=0)
    chautari_platform(B, M, x, y, z=0.0, size=5.2, seed=0)
"""
import math
import os
import random
import sys

import bpy

_HERE = os.path.dirname(os.path.abspath(__file__))
_RENDER = os.path.abspath(os.path.join(_HERE, ".."))
if _RENDER not in sys.path:
    sys.path.insert(0, _RENDER)
from sets import hexcol  # noqa: E402


# ------------------------------------------------------------------ materials

# Cool deep forest greens keep hillside pines and canopies from washing into
# flat tan-brown under warm AgX dusk haze; grass/reed stay olive/straw.
PALETTE = {
    "bark": ("#5a4636", 0.90, 0.18, 0.15, 2.8, False),
    "leaf_dark": ("#153023", 0.88, 0.16, 0.14, 1.4, True),
    "leaf_mid": ("#264c34", 0.84, 0.19, 0.15, 1.3, True),
    "leaf_sun": ("#3d6338", 0.80, 0.21, 0.14, 1.2, True),
    "pine_a": ("#0d261c", 0.90, 0.14, 0.14, 1.1, True),
    "pine_b": ("#173828", 0.86, 0.17, 0.15, 1.1, True),
    "grass_root": ("#394728", 0.82, 0.18, 0.12, 2.2, True),
    "grass_tip": ("#6d7f44", 0.74, 0.22, 0.15, 1.9, True),
    "grass_straw": ("#92844b", 0.76, 0.20, 0.16, 2.0, True),
    "reed": ("#4b5c36", 0.78, 0.19, 0.14, 1.7, True),
    "flower_w": ("#ded7c4", 0.72, 0.24, 0.08, 3.0, True),
    "flower_y": ("#c9892a", 0.70, 0.25, 0.10, 3.0, True),
    "flower_p": ("#b56b77", 0.72, 0.24, 0.10, 3.0, True),
    "moss_stone": ("#59614c", 0.92, 0.20, 0.22, 1.6, False),
    "lightstone": ("#9b9384", 0.86, 0.25, 0.18, 1.8, False),
}


def _scale_rgba(rgba, k):
    return (min(1.0, rgba[0] * k), min(1.0, rgba[1] * k), min(1.0, rgba[2] * k), 1.0)


def _cached_mat(name, color, rough=0.85, spec=0.2, noise_var=0.14, noise_scale=1.6, two_sided=False):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not two_sided
    base = hexcol(color)
    m.diffuse_color = base
    nt = m.node_tree
    L = nt.links.new
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = spec
    except KeyError:
        pass
    if noise_var > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = noise_scale
        nz.inputs["Detail"].default_value = 3.0
        nz.inputs["Roughness"].default_value = 0.60
        L(tc.outputs["Object"], nz.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.28
        ramp.color_ramp.elements[1].position = 0.74
        ramp.color_ramp.elements[0].color = _scale_rgba(base, 1.0 - noise_var)
        ramp.color_ramp.elements[1].color = _scale_rgba(base, 1.0 + noise_var)
        L(nz.outputs["Fac"], ramp.inputs[0])
        L(ramp.outputs["Color"], b.inputs["Base Color"])
        if not two_sided:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.16
            bump.inputs["Distance"].default_value = 0.03
            L(nz.outputs["Fac"], bump.inputs["Height"])
            L(bump.outputs["Normal"], b.inputs["Normal"])
    else:
        b.inputs["Base Color"].default_value = base
    return m


def props_materials(pfx="pkp"):
    """Return a cached dict of vegetation/chautari materials prefixed with ``pfx``."""
    out = {}
    for key, (col, rough, spec, nvar, nscale, two_sided) in PALETTE.items():
        out[key] = _cached_mat(f"{pfx}_{key}", col, rough, spec, nvar, nscale, two_sided)
    return out


# ------------------------------------------------------------------ geometry primitives

def _add(B, mat, verts, faces):
    vs, fs = B.parts.setdefault(mat, ([], []))
    o = len(vs)
    vs.extend(verts)
    fs.extend(tuple(o + i for i in f) for f in faces)


def _norm(v):
    ln = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if ln < 1e-8:
        return (0.0, 0.0, 1.0)
    return (v[0] / ln, v[1] / ln, v[2] / ln)


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _make_ico(subdiv=0):
    t = (1.0 + 5.0 ** 0.5) / 2.0
    vs = [
        _norm((-1, t, 0)), _norm((1, t, 0)), _norm((-1, -t, 0)), _norm((1, -t, 0)),
        _norm((0, -1, t)), _norm((0, 1, t)), _norm((0, -1, -t)), _norm((0, 1, -t)),
        _norm((t, 0, -1)), _norm((t, 0, 1)), _norm((-t, 0, -1)), _norm((-t, 0, 1)),
    ]
    fs = [
        (0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
        (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
        (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
        (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1),
    ]
    for _ in range(subdiv):
        mid = {}
        new_fs = []

        def midpoint(i, j):
            key = (i, j) if i < j else (j, i)
            idx = mid.get(key)
            if idx is None:
                a, b = vs[i], vs[j]
                vs.append(_norm(((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, (a[2] + b[2]) * 0.5)))
                idx = len(vs) - 1
                mid[key] = idx
            return idx

        for a, b, c in fs:
            ab = midpoint(a, b)
            bc = midpoint(b, c)
            ca = midpoint(c, a)
            new_fs.extend(((a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)))
        fs = new_fs

    # Ensure every face winds outward.
    clean_fs = []
    for a, b, c in fs:
        va, vb, vc = vs[a], vs[b], vs[c]
        n = _cross(_sub(vb, va), _sub(vc, va))
        ctr = (va[0] + vb[0] + vc[0], va[1] + vb[1] + vc[1], va[2] + vb[2] + vc[2])
        clean_fs.append((a, b, c) if _dot(n, ctr) >= 0.0 else (a, c, b))
    return vs, clean_fs


_ICO0_V, _ICO0_F = _make_ico(0)
_ICO1_V, _ICO1_F = _make_ico(1)


def _add_tube(B, mat, pts, radii, sides=6, cap_bot=False, cap_top=True):
    """Tapered multi-segment tube following ``pts`` with parallel-transport rings."""
    if len(pts) < 2:
        return
    t0 = _norm(_sub(pts[1], pts[0]))
    ref = (1.0, 0.0, 0.0) if abs(t0[0]) < 0.85 else (0.0, 1.0, 0.0)
    u = _norm(_cross(t0, ref))
    v = _norm(_cross(t0, u))
    prev_t = t0

    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            tan = t0
        elif i == len(pts) - 1:
            tan = _norm(_sub(pts[i], pts[i - 1]))
        else:
            tan = _norm(_sub(pts[i + 1], pts[i - 1]))
        # Project previous u onto the plane orthogonal to the new tangent.
        d = _dot(u, tan)
        u_proj = (u[0] - d * tan[0], u[1] - d * tan[1], u[2] - d * tan[2])
        if math.sqrt(_dot(u_proj, u_proj)) < 1e-5:
            alt = (1.0, 0.0, 0.0) if abs(tan[0]) < 0.85 else (0.0, 1.0, 0.0)
            u = _norm(_cross(tan, alt))
        else:
            u = _norm(u_proj)
        v = _norm(_cross(tan, u))
        prev_t = tan
        r = radii[i]
        ring = []
        for k in range(sides):
            a = 2.0 * math.pi * k / sides
            ca, sa = math.cos(a), math.sin(a)
            ring.append((
                p[0] + (u[0] * ca + v[0] * sa) * r,
                p[1] + (u[1] * ca + v[1] * sa) * r,
                p[2] + (u[2] * ca + v[2] * sa) * r,
            ))
        rings.append(ring)
    _ = prev_t

    vs = [q for ring in rings for q in ring]
    fs = []
    for i in range(len(rings) - 1):
        b0 = i * sides
        b1 = (i + 1) * sides
        for k in range(sides):
            k2 = (k + 1) % sides
            fs.append((b0 + k, b0 + k2, b1 + k2, b1 + k))
    if cap_bot:
        fs.append(tuple(range(sides - 1, -1, -1)))
    if cap_top:
        top = (len(rings) - 1) * sides
        fs.append(tuple(top + k for k in range(sides)))
    _add(B, mat, vs, fs)


def _organic_clump(B, mat, center, rx, ry, rz, rng, subdiv=1, lobe_amp=0.20, flatten_bot=0.78):
    """Smoothly lobe-displaced organic icosahedron clump (foliage cloud / shrub)."""
    base_v, base_f = (_ICO1_V, _ICO1_F) if subdiv >= 1 else (_ICO0_V, _ICO0_F)
    cx, cy, cz = center
    yaw = rng.uniform(0.0, 2.0 * math.pi)
    pitch = rng.uniform(-0.22, 0.22)
    cyaw, syaw = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    p1 = rng.uniform(0.0, 6.28)
    p2 = rng.uniform(0.0, 6.28)
    p3 = rng.uniform(0.0, 6.28)
    f1 = rng.uniform(2.2, 3.4)
    f2 = rng.uniform(2.6, 4.1)

    vs = []
    for vx, vy, vz in base_v:
        lobe = (
            math.sin(vx * f1 + p1) * math.cos(vy * f2 + p2)
            + 0.55 * math.sin(vz * 3.1 + vx * 1.9 + p3)
        )
        k = 1.0 + lobe_amp * 0.65 * lobe + rng.uniform(-0.045, 0.045)
        sx = vx * rx * k
        sy = vy * ry * k
        sz = vz * rz * k * (flatten_bot if vz < 0.0 else 1.0)
        # Apply gentle pitch then yaw.
        py = sy * cp - sz * sp
        pz = sy * sp + sz * cp
        wx = sx * cyaw - py * syaw
        wy = sx * syaw + py * cyaw
        vs.append((cx + wx, cy + wy, cz + pz))
    _add(B, mat, vs, base_f)


def _pine_skirt(B, mat, center, radius, drop, thickness, tilt_x, tilt_y, rng, n_boughs=8):
    """Irregular scalloped drooping Himalayan pine canopy whorl (not a crisp cone)."""
    cx, cy, cz = center
    yaw0 = rng.uniform(0.0, 2.0 * math.pi)
    steps = n_boughs * 2
    apex = (cx + tilt_x * 0.05 * radius, cy + tilt_y * 0.05 * radius, cz + drop * 0.68)

    mid_r_ring = []
    out_r_ring = []
    bot_r_ring = []
    for i in range(steps):
        a = yaw0 + 2.0 * math.pi * i / steps + rng.uniform(-0.09, 0.09)
        ca, sa = math.cos(a), math.sin(a)
        is_tip = (i % 2 == 0)
        rmod = rng.uniform(0.95, 1.24) if is_tip else rng.uniform(0.58, 0.78)
        r_out = radius * rmod
        r_mid = radius * (rng.uniform(0.46, 0.58) if is_tip else rng.uniform(0.32, 0.44))
        z_droop = drop * (rng.uniform(0.84, 1.16) if is_tip else rng.uniform(0.40, 0.64))
        z_mid = drop * (rng.uniform(0.16, 0.30) if is_tip else rng.uniform(0.06, 0.18))
        tilt_off_mid = r_mid * (ca * tilt_x + sa * tilt_y)
        tilt_off_out = r_out * (ca * tilt_x + sa * tilt_y)
        mid_r_ring.append((cx + ca * r_mid, cy + sa * r_mid, cz - z_mid + tilt_off_mid))
        out_r_ring.append((cx + ca * r_out, cy + sa * r_out, cz - z_droop + tilt_off_out))
        bot_r_ring.append((
            cx + ca * r_out * 0.74,
            cy + sa * r_out * 0.74,
            cz - z_droop - thickness * (0.65 if is_tip else 0.90) + tilt_off_out * 0.75,
        ))
    bot_center = (cx, cy, cz - drop * 0.42 - thickness)

    vs = [apex] + mid_r_ring + out_r_ring + bot_r_ring + [bot_center]
    i_mid = 1
    i_out = 1 + steps
    i_bot = 1 + 2 * steps
    i_bc = 1 + 3 * steps
    fs = []
    for i in range(steps):
        j = (i + 1) % steps
        # Upper crown cone-to-shoulder & shoulder-to-drooping boughs.
        fs.append((0, i_mid + i, i_mid + j))
        fs.append((i_mid + i, i_out + i, i_out + j, i_mid + j))
        # Outer edge lip and shaded underside closure.
        fs.append((i_out + i, i_bot + i, i_bot + j, i_out + j))
        fs.append((i_bot + i, i_bc, i_bot + j))
    _add(B, mat, vs, fs)


def _blade_strip(B, mat_root, mat_tip, base, yaw, lean, curl, height, width, segs=3, root_segs=1):
    """Curved tapered ribbon blade with darker lower segment(s) and lighter upper/tip segment(s)."""
    bx, by, bz = base
    dx, dy = math.cos(yaw), math.sin(yaw)
    ds = height / segs
    rows = []
    cx, cy, cz = bx, by, bz
    for i in range(segs + 1):
        t = i / segs
        w = width * (0.76 + 0.30 * math.sin(math.pi * min(1.0, t * 2.0))) * (1.0 - 0.95 * (t ** 1.65))
        if i == segs:
            rows.append(((cx, cy, cz),))
        else:
            twist = (0.30 * lean + 0.70 * curl * t) * 0.40
            ct, st = math.cos(twist), math.sin(twist)
            sx, sy, sz = -dy * ct, dx * ct, st * 0.85
            hw = 0.5 * max(w, 0.004)
            rows.append((
                (cx + sx * hw, cy + sy * hw, cz + sz * hw),
                (cx - sx * hw, cy - sy * hw, cz - sz * hw),
            ))
        if i < segs:
            th = lean + curl * ((i + 0.5) / segs)
            cx += ds * math.sin(th) * dx
            cy += ds * math.sin(th) * dy
            cz += ds * math.cos(th)

    for i in range(segs):
        m = mat_root if i < root_segs else mat_tip
        r0 = rows[i]
        r1 = rows[i + 1]
        if len(r1) == 1:
            _add(B, m, [r0[0], r0[1], r1[0]], [(0, 1, 2)])
        else:
            _add(B, m, [r0[0], r0[1], r1[1], r1[0]], [(0, 1, 2, 3)])


# ------------------------------------------------------------------ public builders

def broadleaf_tree(B, M, x, y, z, scale=1.0, seed=0):
    """Pipal/banyan-style broadleaf tree: bent tapered trunk, 3-5 branches, 10-16 organic clumps."""
    rng = random.Random(seed)
    s = float(scale)
    bark = M["bark"]
    l_dark, l_mid, l_sun = M["leaf_dark"], M["leaf_mid"], M["leaf_sun"]

    trunk_h = s * rng.uniform(3.2, 3.8)
    lean_a = rng.uniform(0.0, 2.0 * math.pi)
    lean_m = s * rng.uniform(0.22, 0.52)
    dx, dy = math.cos(lean_a), math.sin(lean_a)

    # Tapered slightly curved trunk rooted just below z for slope tolerance.
    trunk_pts = [
        (x, y, z - 0.05 * s),
        (x + dx * lean_m * 0.12, y + dy * lean_m * 0.12, z + trunk_h * 0.24),
        (x + dx * lean_m * 0.55, y + dy * lean_m * 0.55, z + trunk_h * 0.54),
        (x + dx * lean_m * 0.88 + dy * 0.08 * s, y + dy * lean_m * 0.88 - dx * 0.08 * s, z + trunk_h * 0.82),
        (x + dx * lean_m, y + dy * lean_m, z + trunk_h),
    ]
    trunk_r = [0.44 * s, 0.31 * s, 0.26 * s, 0.22 * s, 0.17 * s]
    _add_tube(B, bark, trunk_pts, trunk_r, sides=7, cap_bot=True, cap_top=True)

    # Short flared root buttresses around base collar (iconic pipal/banyan feel).
    n_roots = rng.randint(3, 4)
    r0_ang = rng.uniform(0.0, 2.0 * math.pi)
    for k in range(n_roots):
        a = r0_ang + 2.0 * math.pi * k / n_roots + rng.uniform(-0.32, 0.32)
        ca, sa = math.cos(a), math.sin(a)
        _add_tube(
            B, bark,
            [
                (x + ca * 0.22 * s, y + sa * 0.22 * s, z + rng.uniform(0.60, 0.95) * s),
                (x + ca * 0.52 * s, y + sa * 0.52 * s, z + 0.22 * s),
                (x + ca * rng.uniform(0.72, 0.96) * s, y + sa * rng.uniform(0.72, 0.96) * s, z - 0.04 * s),
            ],
            [0.14 * s, 0.12 * s, 0.07 * s], sides=5, cap_bot=True, cap_top=True,
        )

    # 3-5 angled spreading primary limbs carrying canopy anchor points.
    n_br = rng.randint(3, 5)
    b0_ang = rng.uniform(0.0, 2.0 * math.pi)
    canopy_anchors = [(trunk_pts[-1][0], trunk_pts[-1][1], trunk_pts[-1][2] + 1.35 * s)]
    for k in range(n_br):
        a = b0_ang + 2.0 * math.pi * k / n_br + rng.uniform(-0.35, 0.35)
        ca, sa = math.cos(a), math.sin(a)
        t_idx = 2 if (k % 3 == 0) else 3
        p_start = trunk_pts[t_idx]
        reach = s * rng.uniform(1.85, 2.75)
        rise = s * rng.uniform(1.25, 2.15)
        p_mid = (p_start[0] + ca * reach * 0.52, p_start[1] + sa * reach * 0.52, p_start[2] + rise * 0.60)
        p_end = (p_start[0] + ca * reach, p_start[1] + sa * reach, p_start[2] + rise)
        _add_tube(B, bark, [p_start, p_mid, p_end], [0.16 * s, 0.11 * s, 0.06 * s], sides=5, cap_top=True)
        canopy_anchors.append(p_end)

    # 10-16 overlapping displaced organic canopy clumps in 3 cool forest greens.
    crown_cx, crown_cy, crown_cz = trunk_pts[-1][0], trunk_pts[-1][1], z + trunk_h + 1.55 * s
    n_clumps = rng.randint(12, 15)
    # Place lower shaded anchor clumps on branches first so the canopy connects organically.
    for i, anc in enumerate(canopy_anchors):
        if i == 0:
            _organic_clump(
                B, l_mid, (anc[0], anc[1], anc[2] + 0.35 * s),
                1.95 * s, 1.85 * s, 1.35 * s, rng, subdiv=1, lobe_amp=0.22,
            )
        else:
            _organic_clump(
                B, l_dark if (i % 2 == 0) else l_mid,
                (anc[0], anc[1], anc[2] + rng.uniform(0.15, 0.55) * s),
                s * rng.uniform(1.30, 1.75), s * rng.uniform(1.20, 1.65), s * rng.uniform(0.88, 1.20),
                rng, subdiv=1, lobe_amp=0.22,
            )
    rem = max(0, n_clumps - len(canopy_anchors))
    for k in range(rem):
        a = rng.uniform(0.0, 2.0 * math.pi)
        ring_r = s * rng.uniform(0.35, 2.65)
        ox, oy = math.cos(a) * ring_r, math.sin(a) * ring_r
        z_off = s * rng.uniform(-0.35, 1.65)
        # Upper sunlit crown clumps in leaf_sun; lower rim in leaf_dark; body in leaf_mid.
        if z_off > 0.72 * s:
            cm = l_sun
        elif z_off < 0.05 * s and ring_r > 1.3 * s:
            cm = l_dark
        else:
            cm = l_mid if rng.random() < 0.65 else l_sun
        rx = s * rng.uniform(1.15, 1.85) * (1.0 - 0.14 * max(0.0, z_off / (1.8 * s)))
        ry = rx * rng.uniform(0.82, 1.15)
        rz = s * rng.uniform(0.75, 1.15)
        _organic_clump(B, cm, (crown_cx + ox, crown_cy + oy, crown_cz + z_off), rx, ry, rz, rng, subdiv=1, lobe_amp=0.22)


def pine_tree(B, M, x, y, z, scale=1.0, seed=0):
    """Irregular layered Himalayan pine: 5-7 offset/tilted scalloped skirts, bark trunk, small branches."""
    rng = random.Random(seed)
    s = float(scale)
    bark = M["bark"]
    pa, pb = M["pine_a"], M["pine_b"]

    h = s * rng.uniform(8.2, 9.6)
    lean_a = rng.uniform(0.0, 2.0 * math.pi)
    lean_m = s * rng.uniform(0.14, 0.36)
    dx, dy = math.cos(lean_a), math.sin(lean_a)

    trunk_pts = [
        (x, y, z - 0.06 * s),
        (x + dx * lean_m * 0.25, y + dy * lean_m * 0.25, z + h * 0.24),
        (x + dx * lean_m * 0.62, y + dy * lean_m * 0.62, z + h * 0.56),
        (x + dx * lean_m * 0.88, y + dy * lean_m * 0.88, z + h * 0.78),
        (x + dx * lean_m, y + dy * lean_m, z + h * 0.91),
    ]
    _add_tube(B, bark, trunk_pts, [0.36 * s, 0.26 * s, 0.18 * s, 0.11 * s, 0.05 * s], sides=6, cap_bot=True)

    # 5-7 irregular offset/tilted scalloped canopy skirts from lower crown to apex.
    n_tiers = rng.randint(5, 7)
    for t in range(n_tiers):
        u = t / max(1, n_tiers - 1)  # 0 = lowest wide tier, 1 = crown tier
        zc = z + h * (0.28 + 0.64 * u + rng.uniform(-0.025, 0.025))
        # Center follows slight trunk lean plus irregular tier drift.
        drift = 1.0 - 0.72 * u
        cx = x + dx * lean_m * (0.30 + 0.70 * u) + rng.uniform(-0.26, 0.26) * s * drift
        cy = y + dy * lean_m * (0.30 + 0.70 * u) + rng.uniform(-0.26, 0.26) * s * drift
        rad = s * (2.92 * ((1.0 - u) ** 0.80) + 0.46) * rng.uniform(0.88, 1.12)
        drop = s * (1.42 * (1.0 - 0.42 * u)) * rng.uniform(0.88, 1.16)
        thick = s * (0.34 - 0.12 * u)
        tilt_x = rng.uniform(-0.16, 0.16)
        tilt_y = rng.uniform(-0.16, 0.16)
        mat_tier = pa if (t % 2 == 0) else pb
        _pine_skirt(B, mat_tier, (cx, cy, zc), rad, drop, thick, tilt_x, tilt_y, rng, n_boughs=7 + (t < 3))

        # Small angled bark limbs peeking under lower/mid tiers.
        if t < n_tiers - 2:
            n_stubs = 2 if t < 2 else 1
            for _ in range(n_stubs):
                ba = rng.uniform(0.0, 2.0 * math.pi)
                bl = rad * rng.uniform(0.45, 0.72)
                p0 = (cx, cy, zc - drop * 0.62)
                p1 = (cx + math.cos(ba) * bl, cy + math.sin(ba) * bl, zc - drop * 0.90)
                _add_tube(B, bark, [p0, p1], [0.09 * s, 0.04 * s], sides=4, cap_top=True)

        # Asymmetric needle-pad puffs tucked around skirt lobes to break any cone outline.
        n_pads = 3 if t < 3 else (2 if t < n_tiers - 1 else 1)
        for p in range(n_pads):
            pa_ang = rng.uniform(0.0, 2.0 * math.pi)
            pr = rad * rng.uniform(0.28, 0.62) if n_pads > 1 else rad * 0.14
            _organic_clump(
                B, pb if ((t + p) % 2 == 0) else pa,
                (cx + math.cos(pa_ang) * pr, cy + math.sin(pa_ang) * pr, zc - drop * rng.uniform(0.25, 0.65)),
                rad * rng.uniform(0.36, 0.54), rad * rng.uniform(0.30, 0.46), drop * rng.uniform(0.28, 0.40),
                rng, subdiv=0, lobe_amp=0.22, flatten_bot=0.72,
            )

    # Tapered overlapping spire whorl + slim crown shoot seated firmly into the top tier.
    top_x = x + dx * lean_m
    top_y = y + dy * lean_m
    _pine_skirt(
        B, pb, (top_x, top_y, z + h * 0.925),
        0.44 * s, 0.76 * s, 0.15 * s,
        rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08),
        rng, n_boughs=5,
    )
    _organic_clump(
        B, pb, (top_x, top_y, z + h * 0.945),
        0.19 * s, 0.17 * s, 0.42 * s, rng, subdiv=0, lobe_amp=0.16, flatten_bot=0.90,
    )


def shrub(B, M, x, y, z, scale=1.0, seed=0):
    """Small clustered broadleaf bush: 4-6 organic clumps with airy sunlit crown & leaf sprigs."""
    rng = random.Random(seed)
    s = float(scale)
    l_dark, l_mid, l_sun = M["leaf_dark"], M["leaf_mid"], M["leaf_sun"]
    n_clumps = rng.randint(4, 6)
    for k in range(2):
        a = rng.uniform(0.0, 2.0 * math.pi)
        _add_tube(
            B, M["bark"],
            [(x, y, z - 0.03 * s), (x + math.cos(a) * 0.24 * s, y + math.sin(a) * 0.24 * s, z + 0.40 * s)],
            [0.055 * s, 0.028 * s], sides=4, cap_bot=True, cap_top=True,
        )
    for i in range(n_clumps):
        a = (2.0 * math.pi * i / n_clumps) + rng.uniform(-0.38, 0.38)
        rr = 0.0 if i == 0 else s * rng.uniform(0.32, 0.56)
        rx = s * rng.uniform(0.48, 0.68)
        ry = rx * rng.uniform(0.82, 1.16)
        rz = s * rng.uniform(0.38, 0.56)
        is_top = (i == 0 or i == 1)
        cz = z + rz * (1.02 if i == 0 else (0.94 if i == 1 else rng.uniform(0.66, 0.86))) - 0.03 * s
        # Keep only one lower/inner base lobe dark so shrubs stay leafy instead of boulder-like.
        if is_top:
            cm = l_sun
        elif i == n_clumps - 1:
            cm = l_dark
        else:
            cm = l_mid
        _organic_clump(
            B, cm, (x + math.cos(a) * rr, y + math.sin(a) * rr, cz),
            rx, ry, rz, rng, subdiv=1, lobe_amp=0.26, flatten_bot=0.72,
        )
    # Feathery upper leaf sprigs breaking up the silhouette up close.
    for j in range(6):
        sa = (2.0 * math.pi * j / 6.0) + rng.uniform(-0.35, 0.35)
        sr = s * rng.uniform(0.28, 0.54)
        bx = x + math.cos(sa) * sr
        by = y + math.sin(sa) * sr
        bz = z + s * rng.uniform(0.46, 0.72)
        _blade_strip(
            B, l_mid, l_sun if (j % 2 == 0) else l_mid,
            (bx, by, bz), sa + rng.uniform(-0.4, 0.4),
            rng.uniform(0.48, 0.88), rng.uniform(0.32, 0.58),
            s * rng.uniform(0.24, 0.38), s * 0.085, segs=2, root_segs=1,
        )


def grass_clump(B, M, x, y, z=0.0, radius=0.45, count=14, height=0.48, seed=0):
    """Natural grass tuft built from tapered curved 3-segment blade strips (root + tip/straw)."""
    rng = random.Random(seed)
    g_root, g_tip, g_straw = M["grass_root"], M["grass_tip"], M["grass_straw"]
    w_scale = max(0.75, min(1.55, height / 0.48))
    for _ in range(int(count)):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        dist = radius * math.sqrt(rng.uniform(0.0, 1.0))
        bx = x + math.cos(ang) * dist
        by = y + math.sin(ang) * dist
        # Blades bias outward slightly from clump center.
        yaw = ang + rng.uniform(-0.95, 0.95)
        bh = height * rng.uniform(0.58, 1.24)
        bw = rng.uniform(0.032, 0.056) * w_scale
        lean = rng.uniform(0.14, 0.48)
        curl = rng.uniform(0.18, 0.56)
        tip_m = g_straw if rng.random() < 0.30 else g_tip
        _blade_strip(B, g_root, tip_m, (bx, by, z - 0.02), yaw, lean, curl, bh, bw, segs=3, root_segs=1)


def grass_field(B, M, rect, z_fn=None, density=0.35, min_dist=0.9, keep_clear_fn=None, seed=0):
    """Deterministically scatter grass clumps over ``(x0, y0, x1, y1)`` with min-distance spacing."""
    rng = random.Random(seed)
    x0, y0, x1, y1 = rect
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    area = (x1 - x0) * (y1 - y0)
    if area <= 0.0 or density <= 0.0:
        return 0
    target = max(1, int(round(area * density)))
    md = max(0.05, float(min_dist))
    md2 = md * md
    inv_cell = 1.0 / md
    grid = {}
    placed = 0
    max_attempts = max(target * 8, 64)
    p1 = rng.uniform(0.0, 6.28)
    p2 = rng.uniform(0.0, 6.28)
    use_drift = area > 40.0

    for _ in range(max_attempts):
        if placed >= target:
            break
        px = rng.uniform(x0, x1)
        py = rng.uniform(y0, y1)
        if use_drift:
            # Gentle organic clumpiness so open lawns don't read as uniform wallpaper.
            drift = 0.5 + 0.25 * math.sin(px * 0.27 + p1) + 0.25 * math.cos(py * 0.23 + p2)
            if rng.random() > (0.42 + 0.58 * drift):
                continue
        if keep_clear_fn is not None and keep_clear_fn(px, py):
            continue
        cx_i = int(math.floor(px * inv_cell))
        cy_i = int(math.floor(py * inv_cell))
        too_close = False
        for gx in range(cx_i - 1, cx_i + 2):
            for gy in range(cy_i - 1, cy_i + 2):
                for ox, oy in grid.get((gx, gy), ()):
                    dx = px - ox
                    dy = py - oy
                    if dx * dx + dy * dy < md2:
                        too_close = True
                        break
                if too_close:
                    break
            if too_close:
                break
        if too_close:
            continue
        grid.setdefault((cx_i, cy_i), []).append((px, py))
        pz = float(z_fn(px, py)) if z_fn is not None else 0.0
        clump_r = rng.uniform(0.36, 0.62)
        clump_n = rng.randint(11, 17)
        clump_h = rng.uniform(0.36, 0.62)
        grass_clump(B, M, px, py, z=pz, radius=clump_r, count=clump_n, height=clump_h, seed=rng.randint(0, 10**6))
        placed += 1
    return placed


def reeds(B, M, x, y, z=-0.08, count=18, height=1.25, seed=0):
    """Tall curved shoreline reed cluster rooted slightly below water with occasional cattail plumes."""
    rng = random.Random(seed)
    g_root, reed_m, straw_m, bark = M["grass_root"], M["reed"], M["grass_straw"], M["bark"]
    for i in range(int(count)):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        dist = 0.52 * math.sqrt(rng.uniform(0.0, 1.0))
        bx = x + math.cos(ang) * dist
        by = y + math.sin(ang) * dist
        yaw = ang + rng.uniform(-0.85, 0.85)
        bh = height * rng.uniform(0.72, 1.25)
        bw = rng.uniform(0.044, 0.068)
        lean = rng.uniform(0.05, 0.24)
        curl = rng.uniform(0.14, 0.38)
        tip_m = straw_m if rng.random() < 0.24 else reed_m
        _blade_strip(B, g_root, tip_m, (bx, by, z), yaw, lean, curl, bh, bw, segs=4, root_segs=1)

        # Add slender cattail seed head on ~30% of taller reeds.
        if bh > height * 0.90 and (i % 3 == 0):
            dx, dy = math.cos(yaw), math.sin(yaw)
            sx, sy, sz = bx, by, z
            ds = (bh * 0.92) / 4.0
            for s_i in range(4):
                th = lean + curl * ((s_i + 0.5) / 4.0)
                sx += ds * math.sin(th) * dx
                sy += ds * math.sin(th) * dy
                sz += ds * math.cos(th)
            th_end = lean + curl
            p0 = (sx, sy, sz - 0.14)
            p1 = (sx + 0.16 * math.sin(th_end) * dx, sy + 0.16 * math.sin(th_end) * dy, sz + 0.05 * math.cos(th_end))
            _add_tube(B, bark, [p0, p1], [0.026, 0.022], sides=5, cap_bot=True, cap_top=True)


def wildflower_patch(B, M, x, y, z=0.0, radius=0.9, count=8, seed=0):
    """Clustered bent olive stems, basal leaf tufts, and cupped 5-petal wildflowers."""
    rng = random.Random(seed)
    g_root, g_tip = M["grass_root"], M["grass_tip"]
    colors = (M["flower_y"], M["flower_w"], M["flower_p"])
    # Bias patch toward one dominant flower hue plus a few accents for natural clusters.
    dom = colors[rng.randrange(3)]
    for _ in range(int(count)):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        dist = radius * (rng.uniform(0.0, 1.0) ** 0.65)
        fx = x + math.cos(ang) * dist
        fy = y + math.sin(ang) * dist
        sh = rng.uniform(0.28, 0.52)
        lean_a = rng.uniform(0.0, 2.0 * math.pi)
        lean_d = rng.uniform(0.08, 0.22)
        ldx, ldy = math.cos(lean_a), math.sin(lean_a)
        px_s, py_s = -ldy, ldx
        sway = rng.uniform(-0.04, 0.04)
        p1 = (fx + ldx * lean_d * 0.16 + px_s * sway * 0.5, fy + ldy * lean_d * 0.16 + py_s * sway * 0.5, z + sh * 0.34)
        p2 = (fx + ldx * lean_d * 0.52 + px_s * sway, fy + ldy * lean_d * 0.52 + py_s * sway, z + sh * 0.68)
        tx = fx + ldx * lean_d
        ty = fy + ldy * lean_d
        tz = z + sh
        # Lighter olive-green curved stems avoid dark toothpick reads under dusk shadow.
        _add_tube(
            B, g_tip,
            [(fx, fy, z - 0.02), p1, p2, (tx, ty, tz)],
            [0.011, 0.010, 0.0085, 0.006], sides=4, cap_top=False,
        )
        # 3-blade arching basal leaf tuft + 1 small mid-stem leaf.
        l0 = lean_a + rng.uniform(-0.6, 0.6)
        for li in range(3):
            lyaw = l0 + 2.0 * math.pi * li / 3.0 + rng.uniform(-0.35, 0.35)
            _blade_strip(
                B, g_tip, g_tip, (fx, fy, z - 0.01), lyaw,
                rng.uniform(0.42, 0.66), rng.uniform(0.32, 0.54),
                sh * rng.uniform(0.42, 0.62), rng.uniform(0.032, 0.044), segs=2, root_segs=0,
            )
        _blade_strip(
            B, g_tip, g_tip, p1, lean_a + rng.choice((-1.15, 1.15)),
            rng.uniform(0.60, 0.85), rng.uniform(0.28, 0.48),
            sh * 0.30, 0.030, segs=2, root_segs=0,
        )
        petal_m = dom if rng.random() < 0.62 else colors[rng.randrange(3)]
        center_m = M["flower_y"] if petal_m != M["flower_y"] else M["bark"]
        pr = rng.uniform(0.062, 0.098)
        p0_ang = rng.uniform(0.0, 2.0 * math.pi)
        tilt_u = ldx * 0.32
        tilt_v = ldy * 0.32
        for pi in range(5):
            pa = p0_ang + 2.0 * math.pi * pi / 5.0 + rng.uniform(-0.12, 0.12)
            rx, ry = math.cos(pa), math.sin(pa)
            sx, sy = -ry * pr * 0.36, rx * pr * 0.36
            z_tilt = (rx * tilt_u + ry * tilt_v) * pr
            cup = pr * rng.uniform(0.22, 0.44)
            tip_dip = pr * rng.uniform(-0.08, 0.22)
            v0 = (tx + rx * pr * 0.12, ty + ry * pr * 0.12, tz + 0.004)
            v1 = (tx + rx * pr * 0.54 + sx, ty + ry * pr * 0.54 + sy, tz + cup + z_tilt * 0.6)
            v2 = (tx + rx * pr, ty + ry * pr, tz + cup * 0.85 + tip_dip + z_tilt)
            v3 = (tx + rx * pr * 0.54 - sx, ty + ry * pr * 0.54 - sy, tz + cup + z_tilt * 0.6)
            _add(B, petal_m, [v0, v1, v2, v3], [(0, 1, 2, 3)])
        _organic_clump(B, center_m, (tx, ty, tz + 0.018), pr * 0.20, pr * 0.20, pr * 0.14, rng, subdiv=0, lobe_amp=0.05)


def chautari_platform(B, M, x, y, z=0.0, size=5.2, seed=0):
    """Traditional Nepali square stone resting platform with steps and centered pipal/banyan tree."""
    rng = random.Random(seed)
    s = float(size)
    ms, ls, bark = M["moss_stone"], M["lightstone"], M["bark"]

    # Foundation plinth sunk slightly below z so mild slope edges never float.
    B.box((x, y, z + 0.07), (s + 0.56, s + 0.56, 0.30), ms)
    # Main stone masonry body.
    B.box((x, y, z + 0.47), (s, s, 0.50), ms)
    # Dressed corner quoins for Nepali stonework rhythm.
    qh = s * 0.5 - 0.14
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            B.box((x + sx * qh, y + sy * qh, z + 0.47), (0.38, 0.38, 0.52), ls)
    # Wide overhanging flat stone seating cap.
    B.box((x, y, z + 0.80), (s + 0.36, s + 0.36, 0.16), ls)

    # Opposite two-step flights on -y (lake side) and +y (street side).
    step_w = max(1.4, min(2.1, s * 0.33))
    for sgn in (-1.0, 1.0):
        y_body = y + sgn * (s * 0.5)
        B.box((x, y_body + sgn * 0.22, z + 0.28), (step_w, 0.46, 0.56), ms)
        B.box((x, y_body + sgn * 0.24, z + 0.55), (step_w + 0.06, 0.50, 0.07), ls)
        B.box((x, y_body + sgn * 0.68, z + 0.11), (step_w + 0.10, 0.46, 0.30), ms)
        B.box((x, y_body + sgn * 0.70, z + 0.27), (step_w + 0.16, 0.50, 0.07), ls)
        if sgn < 0.0:
            for cx in (-1.0, 1.0):
                B.box((x + cx * (step_w * 0.5 + 0.14), y_body - 0.46, z + 0.24), (0.24, 0.90, 0.56), ms)
                B.box((x + cx * (step_w * 0.5 + 0.14), y_body - 0.46, z + 0.54), (0.28, 0.94, 0.07), ls)

    # Raised central tree bed collar holding the sacred pipal/banyan.
    bed = max(1.55, min(2.25, s * 0.37))
    B.box((x, y, z + 0.98), (bed, bed, 0.20), ms)
    B.box((x, y, z + 1.11), (bed + 0.14, bed + 0.14, 0.08), ls)
    B.box((x, y, z + 1.10), (bed - 0.34, bed - 0.34, 0.09), bark)

    # Small grass tufts tucked around platform corners for grounded integration.
    off = s * 0.5 + 0.38
    for ci, (sx, sy) in enumerate(((-1.0, -1.0), (1.0, -1.0), (-1.0, 1.0), (1.0, 1.0))):
        grass_clump(
            B, M, x + sx * off, y + sy * off, z=z,
            radius=0.34, count=8, height=0.34, seed=seed + 101 + ci,
        )

    tree_scale = 1.18 * (s / 5.2) * rng.uniform(0.95, 1.06)
    broadleaf_tree(B, M, x, y, z + 1.08, scale=tree_scale, seed=seed + 31)

"""Harley wheels: front + rear tyres, black alloy rims, 40-spoke cross-laced hubs,
brake rotors + calipers, rear drive pulley + belt to the front sprocket.

Wheels lie in the YZ plane (axles along X), right side = +x. Built around S.FRONT_AXLE,
S.REAR_AXLE and S.*_TYRE; tyres touch the ground at z = 0.000.
"""
import math

import bmesh
from mathutils import Euler, Matrix, Vector

_CUBE_V = ((-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (0.5, 0.5, -0.5), (-0.5, 0.5, -0.5),
           (-0.5, -0.5, 0.5), (0.5, -0.5, 0.5), (0.5, 0.5, 0.5), (-0.5, 0.5, 0.5))
_CUBE_F = ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))


def _m(color, fin, role):
    return {"color": color, "fin": dict(fin), "role": role}


def _emit(k, bm, m, smooth):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    f = m["fin"]
    return k._ob(bm, m["color"], (0.0, 0.0, 0.0), (0.0, 0.0, 0.0),
                 f.get("rough", 0.5), f.get("emit", 0.0), 0.0, smooth,
                 spec=f.get("spec", 0.35), metal=f.get("metal", 0.0),
                 coat=f.get("coat", 0.0), role=m["role"])


def _lathe(k, m, prof, loc, rot=(0, 90, 0), segs=32, smooth=True, cap=False):
    k.lathe(prof, m["color"], loc=loc, rot=rot, segs=segs, smooth=smooth,
            cap_ends=cap, role=m["role"], **m["fin"])


def _cyl(k, m, r, h, loc, rot=(0, 0, 0), sides=16, r2=None):
    k.cyl(r, h, loc, m["color"], rot=rot, r2=r2, sides=sides, bevel=0.0,
          role=m["role"], **m["fin"])


def _box(k, m, size, loc, rot=(0, 0, 0)):
    k.box(size, loc, m["color"], rot=rot, bevel=0.0, role=m["role"], **m["fin"])


def _add_box(bm, size, loc, rot=(0, 0, 0)):
    mat = (Matrix.Translation(Vector(loc))
           @ Euler(tuple(math.radians(a) for a in rot), "XYZ").to_matrix().to_4x4()
           @ Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    vs = [bm.verts.new(mat @ Vector(p)) for p in _CUBE_V]
    for f in _CUBE_F:
        bm.faces.new([vs[i] for i in f])


def _add_prism(bm, p0, p1, r0, r1, sides=4, cap0=False, cap1=False):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    length = d.length
    if length < 1e-6:
        return
    ax = d / length
    ref = Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = ax.cross(ref).normalized()
    w = ax.cross(u).normalized()
    ring0, ring1 = [], []
    for i in range(sides):
        a = 2.0 * math.pi * i / sides
        off = u * math.cos(a) + w * math.sin(a)
        ring0.append(bm.verts.new(p0 + off * r0))
        ring1.append(bm.verts.new(p1 + off * r1))
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
    if cap0:
        bm.faces.new(tuple(reversed(ring0)))
    if cap1:
        bm.faces.new(tuple(ring1))


def _ring_prof(r0, r1, t, z=0.0):
    """Closed rectangular lathe profile (radial r0..r1, axial thickness t around z)."""
    a, b = z - t * 0.5, z + t * 0.5
    return [(r0, a), (r1, a), (r1, b), (r0, b), (r0, a)]


def _tyre(k, M, wy, wz, r_out, r_rim, width, rim_w, detail):
    rb, tr = M["rubber"], M["tread"]
    segs = 36 if detail >= 2 else 24
    hw = width * 0.5
    bead_z = rim_w * 0.5 - 0.004
    rc = r_out - 0.0035
    side = rc - r_rim
    prof = [
        (r_rim - 0.006, -bead_z),
        (r_rim + 0.22 * side, -bead_z - (hw - bead_z) * 0.45),
        (r_rim + 0.48 * side, -hw),
        (r_rim + 0.74 * side, -hw * 0.94),
        (rc - 0.032, -hw * 0.86),
        (rc - 0.013, -hw * 0.72),
        (rc - 0.003, -hw * 0.62),
        (rc - 0.007, -hw * 0.44),
        (rc - 0.002, -hw * 0.30),
        (rc - 0.006, -hw * 0.14),
        (rc, 0.0),
        (rc - 0.006, hw * 0.14),
        (rc - 0.002, hw * 0.30),
        (rc - 0.007, hw * 0.44),
        (rc - 0.003, hw * 0.62),
        (rc - 0.013, hw * 0.72),
        (rc - 0.032, hw * 0.86),
        (r_rim + 0.74 * side, hw * 0.94),
        (r_rim + 0.48 * side, hw),
        (r_rim + 0.22 * side, bead_z + (hw - bead_z) * 0.45),
        (r_rim - 0.006, bead_z),
        (r_rim - 0.022, bead_z * 0.7),
        (r_rim - 0.022, -bead_z * 0.7),
        (r_rim - 0.006, -bead_z),
    ]
    _lathe(k, rb, prof, (0.0, wy, wz), segs=segs, smooth=True, cap=False)

    # Two staggered rows of shallow angled tread blocks, outer corners touching r_out (ground).
    nt = 30 if detail >= 2 else 20
    xoff = hw * 0.46
    lat_w = width * 0.25
    tang = (2.0 * math.pi * r_out / nt) * 0.72
    bm = bmesh.new()
    for row, zoff in enumerate((xoff, -xoff)):
        phase = 0.0 if row == 0 else 0.5
        skew = 14.0 if row == 0 else -14.0
        sr = math.radians(abs(skew))
        e = (tang * math.cos(sr) + lat_w * math.sin(sr)) * 0.5
        r_flat = math.sqrt(max(1e-6, r_out * r_out - e * e))
        r_blk = r_flat - 0.004
        for i in range(nt):
            a = 2.0 * math.pi * (i + phase) / nt
            pos = (zoff, wy + r_blk * math.sin(a), wz + r_blk * math.cos(a))
            mat = (Matrix.Translation(Vector(pos))
                   @ Matrix.Rotation(-a, 4, "X")
                   @ Matrix.Rotation(math.radians(skew), 4, "Z")
                   @ Matrix.Diagonal((lat_w, tang, 0.008, 1.0)))
            vs = [bm.verts.new(mat @ Vector(p)) for p in _CUBE_V]
            for f in _CUBE_F:
                bm.faces.new([vs[i] for i in f])
    _emit(k, bm, tr, False)


def _rim(k, M, wy, wz, r_rim, w, detail):
    segs = 32 if detail >= 2 else 24
    prof = [
        (r_rim, -w * 0.5), (r_rim, -w * 0.5 + 0.006), (r_rim - 0.018, -w * 0.5 + 0.016),
        (r_rim - 0.034, -w * 0.18), (r_rim - 0.044, 0.0), (r_rim - 0.034, w * 0.18),
        (r_rim - 0.018, w * 0.5 - 0.016), (r_rim, w * 0.5 - 0.006), (r_rim, w * 0.5),
        (r_rim - 0.012, w * 0.5), (r_rim - 0.028, w * 0.5 - 0.012), (r_rim - 0.044, w * 0.18),
        (r_rim - 0.056, 0.0), (r_rim - 0.044, -w * 0.18), (r_rim - 0.028, -w * 0.5 + 0.012),
        (r_rim - 0.012, -w * 0.5), (r_rim, -w * 0.5),
    ]
    _lathe(k, M["rim"], prof, (0.0, wy, wz), segs=segs, smooth=True, cap=False)


def _hub(k, M, wy, wz, rear):
    segs = 20
    if rear:
        prof = [
            (0.0, -0.118), (0.048, -0.118), (0.056, -0.110), (0.056, -0.100),
            (0.100, -0.094), (0.106, -0.084), (0.106, -0.070), (0.064, -0.062),
            (0.056, -0.028), (0.070, 0.0), (0.056, 0.028), (0.064, 0.062),
            (0.106, 0.070), (0.106, 0.084), (0.100, 0.094), (0.056, 0.100),
            (0.056, 0.110), (0.048, 0.118), (0.0, 0.118),
        ]
    else:
        prof = [
            (0.0, -0.090), (0.036, -0.090), (0.042, -0.084), (0.042, -0.074),
            (0.086, -0.070), (0.092, -0.062), (0.092, -0.052), (0.052, -0.046),
            (0.046, -0.020), (0.060, 0.0), (0.046, 0.020), (0.052, 0.046),
            (0.092, 0.052), (0.092, 0.062), (0.086, 0.070), (0.042, 0.074),
            (0.042, 0.084), (0.036, 0.090), (0.0, 0.090),
        ]
    _lathe(k, M["satin"], prof, (0.0, wy, wz), segs=segs, smooth=True, cap=False)


def _spokes(k, M, wy, wz, r_rim, flange_r, flange_x, rim_x, n_spokes, detail):
    r_ra = r_rim - 0.038
    bm = bmesh.new()
    for i in range(n_spokes):
        side = 1.0 if (i % 2 == 0) else -1.0
        cross = 1.0 if ((i // 2) % 2 == 0) else -1.0
        a_rim = 2.0 * math.pi * i / n_spokes
        a_hub = a_rim + cross * math.radians(40.0)
        hub_p = Vector((side * flange_x, wy + flange_r * math.sin(a_hub), wz + flange_r * math.cos(a_hub)))
        rim_p = Vector((side * rim_x, wy + r_ra * math.sin(a_rim), wz + r_ra * math.cos(a_rim)))
        d = (rim_p - hub_p).normalized()
        _add_prism(bm, hub_p, rim_p - d * 0.006, 0.0042, 0.0042, sides=4)
        _add_prism(bm, rim_p - d * 0.004, rim_p - d * 0.042, 0.009, 0.009, sides=5, cap1=True)
    _emit(k, bm, M["titan"], True)


def _valve(k, M, wy, wz, r_rim, deg):
    a = math.radians(deg)
    rc = r_rim - 0.086
    loc = (0.022, wy + rc * math.sin(a), wz + rc * math.cos(a))
    _cyl(k, M["titan"], 0.008, 0.052, loc, rot=(-deg, 0, 0), sides=6)
    rc2 = r_rim - 0.112
    _cyl(k, M["titan"], 0.011, 0.016, (0.022, wy + rc2 * math.sin(a), wz + rc2 * math.cos(a)),
         rot=(-deg, 0, 0), sides=6)


def _rotor(k, M, wy, wz, x, r_out, r_in, r0, r1, arms=5):
    _lathe(k, M["mach"], _ring_prof(r_in, r_out, 0.011), (x, wy, wz), segs=36, smooth=True, cap=False)
    _lathe(k, M["rim"], _ring_prof(r0, r1, 0.008), (x, wy, wz), segs=24, smooth=True, cap=False)
    rc = (r1 - 0.008 + r_in + 0.008) * 0.5
    rlen = (r_in + 0.008) - (r1 - 0.008)
    for i in range(arms):
        th = 2.0 * math.pi * i / arms + math.radians(18.0)
        loc = (x, wy + rc * math.cos(th), wz + rc * math.sin(th))
        _box(k, M["rim"], (0.008, rlen, 0.030), loc, rot=(math.degrees(th), 0, 0))
        rb = r1 - 0.016
        _cyl(k, M["mach"], 0.010, 0.010, (x + 0.007, wy + rb * math.cos(th), wz + rb * math.sin(th)),
             rot=(0, 90, 0), sides=6)
    # dark drilled-hole dots on the swept ring (outboard face)
    rm = (r_in + r_out) * 0.5
    for i in range(12):
        th = 2.0 * math.pi * i / 12 + math.radians(15.0)
        rr = rm + (0.016 if i % 2 == 0 else -0.012)
        _cyl(k, M["wrap"], 0.0085, 0.002, (x + 0.006, wy + rr * math.cos(th), wz + rr * math.sin(th)),
             rot=(0, 90, 0), sides=6)


def _caliper(k, M, wy, wz, x_rot, deg, r_mid, r_len, t_len, x_in, x_out, x_br, bolts=True):
    th = math.radians(deg)
    cy = wy + r_mid * math.cos(th)
    cz = wz + r_mid * math.sin(th)
    _box(k, M["titan"], (x_out - x_br, r_len, t_len), ((x_out + x_br) * 0.5, cy, cz), rot=(deg, 0, 0))
    _box(k, M["titan"], (x_br - x_in, r_len, t_len), ((x_in + x_br) * 0.5, cy, cz), rot=(deg, 0, 0))
    ty, tz = -math.sin(th), math.cos(th)
    half = t_len * 0.5 + 0.004
    for s in (-1.0, 1.0):
        _box(k, M["titan"], (x_out - x_in - 0.002, r_len, 0.020),
             ((x_in + x_out) * 0.5, cy + ty * half * s, cz + tz * half * s), rot=(deg, 0, 0))
    if bolts:
        for s in (-1.0, 1.0):
            _cyl(k, M["mach"], 0.019, 0.014, (x_out + 0.004, cy + ty * 0.036 * s, cz + tz * 0.036 * s),
                 rot=(0, 90, 0), sides=8)


def _axle(k, M, wy, wz, length, cx, nut_xs, nut_r=0.034):
    _cyl(k, M["satin"], 0.018, length, (cx, wy, wz), rot=(0, 90, 0), sides=12)
    for nx in nut_xs:
        _cyl(k, M["titan"], nut_r, 0.030, (nx, wy, wz), rot=(0, 90, 0), sides=6)


def _pulley(k, M, cy, cz, x, r_tip, r_root, width, r_web_in, teeth, detail, flanges=0.0):
    _lathe(k, M["rim"], _ring_prof(r_web_in, r_root - 0.016, 0.018), (x, cy, cz), segs=28, smooth=True, cap=False)
    _lathe(k, M["rim"], _ring_prof(r_root - 0.022, r_root, width), (x, cy, cz), segs=28, smooth=True, cap=False)
    if flanges > 0.0:
        for s in (-1.0, 1.0):
            fx = x + s * (width * 0.5 + 0.0025)
            _lathe(k, M["rim"], _ring_prof(r_root - 0.004, r_root + flanges, 0.005), (fx, cy, cz),
                   segs=28, smooth=True, cap=False)
    nt = teeth
    rl = (r_tip - r_root) + 0.006
    rc = r_tip - rl * 0.5
    tw = 2.0 * math.pi * r_tip / nt * 0.52
    bm = bmesh.new()
    for i in range(nt):
        a = 2.0 * math.pi * i / nt
        loc = (x, cy + rc * math.sin(a), cz + rc * math.cos(a))
        _add_box(bm, (width * 0.82, tw, rl), loc, rot=(-math.degrees(a), 0, 0))
    _emit(k, bm, M["rim"], False)


def _belt(k, M, c1, R1, c2, R2, x, width, thick, detail):
    """Closed drive belt loop around rear pulley c1 and front sprocket c2 (in YZ, x = axle)."""
    y1, z1 = c1
    y2, z2 = c2
    dy, dz = y2 - y1, z2 - z1
    D = math.hypot(dy, dz)
    alpha = math.atan2(dz, dy)
    delta = math.acos(max(-1.0, min(1.0, (R1 - R2) / D)))
    a_up, a_dn = alpha + delta, alpha - delta
    n_up = (math.cos(a_up), math.sin(a_up))
    n_dn = (math.cos(a_dn), math.sin(a_dn))
    p1u = (y1 + R1 * n_up[0], z1 + R1 * n_up[1])
    p2u = (y2 + R2 * n_up[0], z2 + R2 * n_up[1])
    p2d = (y2 + R2 * n_dn[0], z2 + R2 * n_dn[1])
    p1d = (y1 + R1 * n_dn[0], z1 + R1 * n_dn[1])
    nf = 8 if detail >= 2 else 5
    nr = 12 if detail >= 2 else 7
    path = [(p1u, n_up), (p2u, n_up)]
    for i in range(1, nf + 1):
        ang = a_up + (a_dn - a_up) * i / nf
        nn = (math.cos(ang), math.sin(ang))
        path.append(((y2 + R2 * nn[0], z2 + R2 * nn[1]), nn))
    path.append((p1d, n_dn))
    for i in range(1, nr + 1):
        ang = a_dn + (a_up - 2.0 * math.pi - a_dn) * i / nr
        nn = (math.cos(ang), math.sin(ang))
        path.append(((y1 + R1 * nn[0], z1 + R1 * nn[1]), nn))
    path.append((p1u, n_up))

    hw, ht = width * 0.5, thick * 0.5
    sections = []
    for (py, pz), (ny, nz) in path:
        inner = (py - ny * ht, pz - nz * ht)
        outer = (py + ny * ht, pz + nz * ht)
        sections.append([
            (x - hw, inner[0], inner[1]), (x + hw, inner[0], inner[1]),
            (x + hw, outer[0], outer[1]), (x - hw, outer[0], outer[1]),
        ])
    k.loft(sections, M["chain"]["color"], loc=(0, 0, 0), closed_ring=True, cap_ends=True,
           smooth=False, role=M["chain"]["role"], **M["chain"]["fin"])

    # Belt cog teeth along the inner face (uniform spacing by arc length).
    dense = [(p, n, 0.0) for p, n in path]
    cum = [0.0]
    for i in range(1, len(dense)):
        pa, pb = dense[i - 1][0], dense[i][0]
        cum.append(cum[-1] + math.hypot(pb[0] - pa[0], pb[1] - pa[1]))
    total = cum[-1]
    nt = max(12, int(round(total / 0.088)))
    th = 0.010
    bw = width * 0.70
    tl = 0.038
    bm = bmesh.new()
    for ti in range(nt):
        s = (ti + 0.5) * total / nt
        j = 1
        while j < len(cum) - 1 and cum[j] < s:
            j += 1
        pa, na = dense[j - 1][0], dense[j - 1][1]
        pb, nb = dense[j][0], dense[j][1]
        f = (s - cum[j - 1]) / max(1e-9, cum[j] - cum[j - 1])
        py = pa[0] + (pb[0] - pa[0]) * f
        pz = pa[1] + (pb[1] - pa[1]) * f
        ny = na[0] + (nb[0] - na[0]) * f
        nz = na[1] + (nb[1] - na[1]) * f
        nl = math.hypot(ny, nz) or 1.0
        ny, nz = ny / nl, nz / nl
        off = ht + th * 0.5 - 0.001
        loc = (x, py - ny * off, pz - nz * off)
        _add_box(bm, (bw, th, tl), loc, rot=(math.degrees(math.atan2(nz, ny)), 0, 0))
    _emit(k, bm, M["chain"], False)


def build(k, P, S, paint=None, accent=None, stripe=None, rider=False, touring=False, detail=2, **kw):
    paint = paint or P.BODY
    M = {
        "rubber": _m(P.RUBBER_C, P.RUBBER, P.R_RUBBER),
        "tread": _m(P.RUBBER_HI, P.RUBBER_MATTE, P.R_RUBBER),
        "paint": _m(paint, P.PAINT, P.R_PAINT),
        "rim": _m(P.SATIN_C, dict(rough=0.46, spec=0.44, metal=0.40), P.R_METAL),
        "satin": _m(P.SATIN_C, P.SATIN, P.R_METAL),
        "titan": _m(P.TITAN_C, P.TITAN, P.R_METAL),
        "mach": _m(P.MACH_C, P.MACH, P.R_METAL),
        "wrap": _m(P.WRAP_C, P.WRAP, P.R_METAL),
        "chain": _m(P.CHAIN_C, P.CHAIN_F, P.R_METAL),
    }
    n_spokes = 40 if detail >= 2 else 24

    # ---------------- FRONT WHEEL ----------------
    _, fy, fz = S.FRONT_AXLE
    ft = S.FRONT_TYRE
    f_r, f_rimr, f_w = ft["r_out"], ft["r_rim"], ft["width"]
    f_rimw = 0.14
    _tyre(k, M, fy, fz, f_r, f_rimr, f_w, f_rimw, detail)
    _rim(k, M, fy, fz, f_rimr, f_rimw, detail)
    _hub(k, M, fy, fz, rear=False)
    _spokes(k, M, fy, fz, f_rimr, flange_r=0.078, flange_x=0.057, rim_x=0.020,
            n_spokes=n_spokes, detail=detail)
    _valve(k, M, fy, fz, f_rimr, 205.0)
    _axle(k, M, fy, fz, length=0.44, cx=0.0, nut_xs=(-0.218, 0.218), nut_r=0.034)
    _cyl(k, M["satin"], 0.030, 0.104, (-0.140, fy, fz), rot=(0, 90, 0), sides=14)
    _cyl(k, M["satin"], 0.036, 0.014, (0.088, fy, fz), rot=(0, 90, 0), sides=14)
    # front rotor (+x) + caliper at the fork slider
    _rotor(k, M, fy, fz, x=0.102, r_out=0.205, r_in=0.142, r0=0.060, r1=0.130, arms=5)
    _caliper(k, M, fy, fz, 0.0, 90.0, 0.176, 0.115, 0.140, 0.076, 0.150, 0.094)
    # mount tab from caliper toward fork slider (satin)
    _cyl(k, M["mach"], 0.014, 0.012, (0.152, fy + 0.050, fz + 0.174), rot=(0, 90, 0), sides=6)
    _cyl(k, M["mach"], 0.014, 0.012, (0.152, fy - 0.050, fz + 0.174), rot=(0, 90, 0), sides=6)
    _box(k, M["satin"], (0.030, 0.070, 0.100), (0.160, fy, fz + 0.170))

    # ---------------- REAR WHEEL ----------------
    _, ry, rz = S.REAR_AXLE
    rt = S.REAR_TYRE
    r_r, r_rimr, r_w = rt["r_out"], rt["r_rim"], rt["width"]
    r_rimw = 0.19
    _tyre(k, M, ry, rz, r_r, r_rimr, r_w, r_rimw, detail)
    _rim(k, M, ry, rz, r_rimr, r_rimw, detail)
    _hub(k, M, ry, rz, rear=True)
    _spokes(k, M, ry, rz, r_rimr, flange_r=0.090, flange_x=0.080, rim_x=0.024,
            n_spokes=n_spokes, detail=detail)
    _valve(k, M, ry, rz, r_rimr, 205.0)
    _axle(k, M, ry, rz, length=0.46, cx=-0.035, nut_xs=(-0.252, 0.180), nut_r=0.036)
    _cyl(k, M["satin"], 0.038, 0.040, (0.137, ry, rz), rot=(0, 90, 0), sides=14)
    # rear rotor (+x) + caliper near swingarm
    _rotor(k, M, ry, rz, x=0.112, r_out=0.192, r_in=0.132, r0=0.066, r1=0.122, arms=5)
    _caliper(k, M, ry, rz, 0.0, 128.0, 0.158, 0.112, 0.140, 0.086, 0.152, 0.104)
    # pulley on the left (-x) on a hub boss, belt to the front sprocket
    _cyl(k, M["satin"], 0.074, 0.090, (-0.155, ry, rz), rot=(0, 90, 0), sides=18)
    _pulley(k, M, ry, rz, x=-0.198, r_tip=0.190, r_root=0.170, width=0.044,
            r_web_in=0.078, teeth=32, detail=detail, flanges=0.014)
    for i in range(5):
        a = 2.0 * math.pi * i / 5
        _cyl(k, M["mach"], 0.012, 0.011, (-0.213, ry + 0.100 * math.cos(a), rz + 0.100 * math.sin(a)),
             rot=(0, 90, 0), sides=6)
    sp_y, sp_z = -0.20, 0.63
    _pulley(k, M, sp_y, sp_z, x=-0.205, r_tip=0.100, r_root=0.084, width=0.036,
            r_web_in=0.034, teeth=18, detail=detail)
    _cyl(k, M["satin"], 0.026, 0.070, (-0.196, sp_y, sp_z), rot=(0, 90, 0), sides=12)
    _cyl(k, M["mach"], 0.019, 0.012, (-0.221, sp_y, sp_z), rot=(0, 90, 0), sides=6)
    _belt(k, M, (ry, rz), 0.196, (sp_y, sp_z), 0.106, x=-0.199, width=0.034, thick=0.012,
          detail=detail)

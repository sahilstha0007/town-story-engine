"""Harley 45-degree V-twin engine, intake, primary drive, exhaust and foot controls.

Built around harley.spec anchors (CRANK_C, CYL_BASE_Y, CYL_TILT_DEG, PRIMARY_X, AIRBOX_X,
EXHAUST_TIPS, FOOTBOARD). Right = +x (exhaust / air cleaner), left = -x (primary), front = +y.
Everything is deterministic plain bpy/bmesh through proplib.Kit.
"""
import math

from mathutils import Vector

BORE_DARK = "#050506"


def _cyl_frame(S, sgn):
    """Cylinder local frame: base point, axis (up the barrel) and in-plane perpendicular."""
    a = math.radians(S.CYL_TILT_DEG)
    base = Vector((0.0, S.CRANK_C[1] + sgn * S.CYL_BASE_Y, 0.93))
    ax = Vector((0.0, sgn * math.sin(a), math.cos(a)))
    pp = Vector((0.0, math.cos(a), -sgn * math.sin(a)))   # points +y for front, -y for rear
    return base, ax, pp, S.CYL_TILT_DEG * (-sgn)


def _pt(frame, t, px=0.0, pv=0.0):
    base, ax, pp, _ = frame
    return tuple(base + ax * t + Vector((px, 0.0, 0.0)) + pp * pv)


def _se_ring(yc, zc, ay, az, f, n=26, e=0.62):
    """Superellipse ring (rounded rectangle/oval) in the y-z plane."""
    pts = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        y = yc + ay * f * math.copysign(abs(c) ** e, c)
        z = zc + az * f * math.copysign(abs(s) ** e, s)
        pts.append((y, z))
    return pts


def _tear_ring(x, cy, cz, ay, az, f, n=22):
    """Teardrop outline in the y-z plane: round upper/front lobe, pointed lower-rear tail."""
    t0 = math.atan2(-0.82, -0.57)
    pts = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        d = max(0.0, math.cos(a - t0))
        w = 1.0 - 0.30 * d ** 2.2
        pts.append((x, cy + ay * f * w * math.cos(a), cz + az * f * w * math.sin(a)))
    return pts


def _bolt(k, P, loc, rot=(0, 0, 0), r=0.015, h=0.024, sides=6, mat="mach", role=None):
    if mat == "mach":
        k.cyl(r, h, loc, P.MACH_C, rot=rot, sides=sides, bevel=0.0, role=role or P.R_METAL, **P.MACH)
    else:
        k.cyl(r, h, loc, P.TITAN_C, rot=rot, sides=sides, bevel=0.0, role=role or P.R_METAL, **P.TITAN)


def _band(k, P, p, t, r, mat="mach", width=0.024, segs=10):
    """Short clamp band ring around a tube at point p with unit tangent t."""
    p = Vector(p)
    t = Vector(t).normalized()
    k.tube([tuple(p - t * (width * 0.5)), tuple(p + t * (width * 0.5))], r, P.MACH_C if mat == "mach" else P.TITAN_C,
           segs=segs, caps=True, role=P.R_METAL, **(P.MACH if mat == "mach" else P.TITAN))


def _crankcase(k, P, S):
    cx, cy, cz = S.CRANK_C
    wrap = dict(role=P.R_ENGINE, **P.WRAP)
    # two rounded halves with a raised split seam band between them
    for sx in (-1, 1):
        k.sphere(0.235, (cx + sx * 0.048, cy, cz), P.WRAP_C, scale=(0.94, 1.55, 0.80),
                 role=P.R_ENGINE, u=16, v=9, **P.WRAP)
    k.sphere(0.240, (cx, cy, cz), P.TITAN_C, scale=(0.14, 1.585, 0.83),
             role=P.R_ENGINE, u=16, v=9, **P.TITAN)
    # sump / oil pan under the case
    k.sphere(0.160, (0.0, cy + 0.04, 0.505), P.WRAP_C, scale=(1.50, 1.85, 0.53),
             role=P.R_ENGINE, u=14, v=8, **P.WRAP)
    k.cyl(0.022, 0.026, (0.0, cy - 0.04, 0.412), P.MACH_C, sides=6, bevel=0.0, role=P.R_METAL, **P.MACH)
    # right case cover + cam cover with acorn nuts
    k.cyl(0.172, 0.050, (0.252, cy, cz), P.WRAP_C, rot=(0, 90, 0), sides=22, bevel=0.0, **wrap)
    k.sphere(0.150, (0.286, cy - 0.08, cz - 0.01), P.SATIN_C, scale=(0.32, 1.15, 0.86),
             role=P.R_ENGINE, u=16, v=9, **P.SATIN)
    for i in range(8):
        a = 2.0 * math.pi * (i + 0.5) / 8.0
        k.cyl(0.015, 0.024, (0.326, cy - 0.08 + 0.158 * math.cos(a), cz - 0.01 + 0.116 * math.sin(a)),
              P.MACH_C, rot=(0, 90, 0), sides=6, bevel=0.0, role=P.R_METAL, **P.MACH)
    k.cyl(0.082, 0.040, (0.312, cy + 0.155, cz - 0.02), P.WRAP_C, rot=(0, 90, 0), sides=18, bevel=0.0, **wrap)
    for i in range(4):
        a = 2.0 * math.pi * (i + 0.5) / 4.0
        k.cyl(0.013, 0.022, (0.334, cy + 0.155 + 0.060 * math.cos(a), cz - 0.02 + 0.060 * math.sin(a)),
              P.MACH_C, rot=(0, 90, 0), sides=6, bevel=0.0, role=P.R_METAL, **P.MACH)
    # perimeter bolts on the right crankcase half
    for i in range(8):
        a = 2.0 * math.pi * i / 8.0
        k.cyl(0.015, 0.022, (0.278, cy + 0.29 * math.cos(a), cz + 0.15 * math.sin(a)),
              P.TITAN_C, rot=(0, 90, 0), sides=6, bevel=0.0, role=P.R_METAL, **P.TITAN)
    # transmission case behind the crank
    k.cyl(0.170, 0.44, (0.0, -0.20, 0.70), P.WRAP_C, rot=(0, 90, 0), sides=20, bevel=0.0, **wrap)
    for sx in (-1, 1):
        k.cyl(0.128, 0.040, (sx * 0.228, -0.20, 0.70), P.WRAP_C, rot=(0, 90, 0), sides=18, bevel=0.0, **wrap)
    k.box((0.24, 0.24, 0.10), (0.0, -0.20, 0.865), P.WRAP_C, bevel=0.0, **wrap)
    for i in range(4):
        a = 2.0 * math.pi * (i + 0.25) / 4.0
        k.cyl(0.014, 0.022, (0.252, -0.20 + 0.085 * math.cos(a), 0.70 + 0.085 * math.sin(a)),
              P.MACH_C, rot=(0, 90, 0), sides=6, bevel=0.0, role=P.R_METAL, **P.MACH)


def _cylinders(k, P, S, detail=2):
    n_fin = 10 if detail >= 2 else 8
    seg = 16 if detail >= 2 else 12
    for sgn in (1, -1):
        fr = _cyl_frame(S, sgn)
        rot = (fr[3], 0.0, 0.0)
        wrap = dict(role=P.R_ENGINE, **P.WRAP)
        # spigot + barrel core
        k.cyl(0.128, 0.075, _pt(fr, 0.035), P.WRAP_C, rot=rot, sides=seg, bevel=0.0, **wrap)
        k.cyl(0.110, 0.32, _pt(fr, 0.195), P.WRAP_C, rot=rot, sides=seg, bevel=0.0, **wrap)
        # cooling fins (tapered aluminium, wrinkle black; top fin gets a machined edge)
        for i in range(n_fin):
            t = 0.075 + 0.255 * i / (n_fin - 1.0)
            r = 0.156 - 0.018 * (i / (n_fin - 1.0))
            k.cyl(r, 0.015, _pt(fr, t), P.WRAP_C, rot=rot, sides=seg, bevel=0.0, **wrap)
        k.cyl(0.158, 0.008, _pt(fr, 0.336), P.MACH_C, rot=rot, sides=seg, bevel=0.0, role=P.R_METAL, **P.MACH)
        # finned head
        for i in range(4):
            t = 0.354 + 0.024 * i
            k.cyl(0.150 - 0.005 * i, 0.014, _pt(fr, t), P.WRAP_C, rot=rot, sides=seg, bevel=0.0, **wrap)
        k.cyl(0.118, 0.135, _pt(fr, 0.415), P.WRAP_C, rot=rot, sides=seg, bevel=0.0, **wrap)
        k.cyl(0.120, 0.010, _pt(fr, 0.480), P.MACH_C, rot=rot, sides=seg, bevel=0.0, role=P.R_METAL, **P.MACH)
        # rocker box (black) + machined top plate with bolts
        k.box((0.200, 0.170, 0.085), _pt(fr, 0.530), P.WRAP_C, rot=rot, bevel=0.0, **wrap)
        k.box((0.180, 0.148, 0.040), _pt(fr, 0.586), P.WRAP_C, rot=rot, bevel=0.0, **wrap)
        k.box((0.108, 0.074, 0.011), _pt(fr, 0.610), P.MACH_C, rot=rot, bevel=0.0, role=P.R_METAL, **P.MACH)
        for px in (-0.072, 0.072):
            for pv in (-0.056, 0.056):
                k.cyl(0.014, 0.026, _pt(fr, 0.602, px, pv), P.MACH_C, rot=rot, sides=6, bevel=0.0,
                      role=P.R_METAL, **P.MACH)
        # twin pushrod tubes on the right (+x) side
        for pv in (-0.052, 0.052):
            k.tube([_pt(fr, 0.070, 0.114, pv * 0.82), _pt(fr, 0.30, 0.120, pv), _pt(fr, 0.545, 0.108, pv * 1.10)],
                   0.0135, P.STEEL_C, segs=6, role=P.R_METAL, **P.STEEL)
            for t in (0.095, 0.525):
                k.cyl(0.018, 0.022, _pt(fr, t, 0.117, pv * (0.86 if t < 0.3 else 1.07)), P.TITAN_C,
                      rot=rot, sides=8, bevel=0.0, role=P.R_METAL, **P.TITAN)
        # spark plug + black wire into the V
        py, pz = _pt(fr, 0.445, 0.105)[1], _pt(fr, 0.445, 0.105)[2]
        k.cyl(0.022, 0.034, (0.126, py, pz), P.MACH_C, rot=(0, 90, 0), sides=6, bevel=0.0,
              role=P.R_METAL, **P.MACH)
        k.cyl(0.016, 0.055, (0.160, py, pz), P.SATIN_C, rot=(0, 90, 0), sides=8, bevel=0.0,
              role=P.R_ENGINE, **P.SATIN)
        wy = 1.0 if sgn > 0 else -1.0
        k.tube([(0.180, py, pz), (0.222, py - 0.02 * wy, pz + 0.022),
                (0.215, py - 0.13 * wy, pz + 0.052), (0.140, S.CRANK_C[1] + 0.075 * wy, 1.385)],
               0.0080, P.RUBBER_HI, segs=5, role=P.R_RUBBER, **P.RUBBER_MATTE)
    # coil between the cylinders under the tank
    k.box((0.10, 0.18, 0.065), (0.135, S.CRANK_C[1], 1.385), P.WRAP_C, bevel=0.0,
          role=P.R_ENGINE, **P.WRAP)


def _intake(k, P, S):
    wrap = dict(role=P.R_ENGINE, **P.WRAP)
    # throttle body + manifold branches into both heads
    k.cyl(0.060, 0.17, (0.0, 0.16, 1.06), P.WRAP_C, rot=(90, 0, 0), sides=14, bevel=0.0, **wrap)
    for sgn in (1, -1):
        k.tube([(0.0, 0.16 + sgn * 0.045, 1.09), (0.0, 0.16 + sgn * 0.085, 1.16), (0.0, 0.16 + sgn * 0.125, 1.225)],
               0.040, P.WRAP_C, segs=10, role=P.R_ENGINE, **P.WRAP)
    k.cyl(0.064, 0.22, (0.145, 0.24, 1.06), P.WRAP_C, rot=(0, 90, 0), sides=14, bevel=0.0, **wrap)
    # oval backing plate behind the teardrop cover
    k.sphere(0.165, (0.245, 0.243, 1.075), P.WRAP_C, scale=(0.22, 1.02, 0.96),
             role=P.R_ENGINE, u=18, v=10, **P.WRAP)
    # iconic teardrop cover: gloss black, outer face at AIRBOX_X
    cy, cz, ay, az = 0.243, 1.075, 0.185, 0.170
    prof = [(0.252, 0.72), (0.272, 0.90), (0.310, 1.00), (0.360, 1.00), (0.388, 0.93), (S.AIRBOX_X, 0.76)]
    secs = [_tear_ring(x, cy, cz, ay, az, f) for x, f in prof]
    k.loft(secs, P.BODY, closed_ring=True, cap_ends=True, smooth=True, role=P.R_PAINT, **P.PAINT)
    # graphite ring around the cover
    ring = [p for p in _tear_ring(0.336, cy, cz, ay * 1.025, az * 1.025, 1.0)]
    k.tube(ring, 0.012, P.TITAN_C, segs=6, closed=True, role=P.R_METAL, **P.TITAN)
    # round black mesh/fin face inset on the cover (black-on-black slats)
    k.cyl(0.080, 0.014, (S.AIRBOX_X + 0.002, cy, cz + 0.004), P.WRAP_C, rot=(0, 90, 0), sides=18,
          bevel=0.0, **wrap)
    for dz in (-0.056, -0.028, 0.0, 0.028, 0.056):
        half = 0.122 * math.sqrt(max(0.05, 1.0 - (dz / 0.086) ** 2))
        k.box((0.012, half, 0.011), (S.AIRBOX_X + 0.008, cy, cz + 0.004 + dz), P.TITAN_C,
              bevel=0.0, role=P.R_METAL, **P.TITAN)


def _primary(k, P, S):
    px = S.PRIMARY_X
    yc, zc, ay, az, e, n = 0.125, 0.72, 0.425, 0.300, 0.62, 28
    prof = [(-0.150, 0.66), (-0.215, 0.90), (-0.262, 0.995), (-0.288, 0.965), (px, 0.86)]
    secs = []
    for x, f in prof:
        secs.append([(x, y, z) for (y, z) in _se_ring(yc, zc, ay, az, f, n=n, e=e)])
    k.loft(secs, P.BODY, closed_ring=True, cap_ends=True, smooth=True, role=P.R_PAINT, **P.PAINT)
    # graphite outline ring + two ridge lines on the outer face
    ring = [(px - 0.002, y, z) for (y, z) in _se_ring(yc, zc, ay, az, 0.88, n=n, e=e)]
    k.tube(ring, 0.010, P.TITAN_C, segs=6, closed=True, role=P.R_METAL, **P.TITAN)
    for zz in (0.515, 0.63):
        k.tube([(px - 0.004, 0.33, zz), (px - 0.006, 0.42, zz + 0.015), (px - 0.004, 0.505, zz + 0.04)],
               0.008, P.TITAN_C, segs=5, role=P.R_METAL, **P.TITAN)
    # derby cover (gloss black) with graphite ring and machined bolts
    k.cyl(0.120, 0.032, (px - 0.014, 0.155, 0.735), P.BODY, rot=(0, 90, 0), sides=22, bevel=0.0,
          role=P.R_PAINT, **P.PAINT)
    k.torus(0.104, 0.007, (px - 0.031, 0.155, 0.735), P.TITAN_C, rot=(0, 90, 0), seg=22, ring=6,
            role=P.R_METAL, **P.TITAN)
    k.torus(0.064, 0.006, (px - 0.031, 0.155, 0.735), P.TITAN_C, rot=(0, 90, 0), seg=16, ring=6,
            role=P.R_METAL, **P.TITAN)
    for i in range(5):
        a = 2.0 * math.pi * (i + 0.5) / 5.0
        k.cyl(0.013, 0.018, (px - 0.034, 0.155 + 0.088 * math.cos(a), 0.735 + 0.088 * math.sin(a)),
              P.MACH_C, rot=(0, 90, 0), sides=6, bevel=0.0, role=P.R_METAL, **P.MACH)
    # inspection plug + oval clutch inspection cover
    k.cyl(0.027, 0.020, (px - 0.006, 0.435, 0.565), P.MACH_C, rot=(0, 90, 0), sides=10, bevel=0.0,
          role=P.R_METAL, **P.MACH)
    k.sphere(0.085, (px - 0.008, -0.085, 0.62), P.WRAP_C, scale=(0.24, 1.15, 0.80),
             role=P.R_ENGINE, u=14, v=8, **P.WRAP)
    for dy in (-0.06, 0.06):
        k.cyl(0.012, 0.018, (px - 0.029, -0.085 + dy, 0.62), P.MACH_C, rot=(0, 90, 0), sides=6, bevel=0.0,
              role=P.R_METAL, **P.MACH)


def _exhaust(k, P, S):
    tips = S.EXHAUST_TIPS
    steel = dict(role="exhaust", **P.STEEL)
    r_h = 0.045
    front = [(0.12, 0.45, 1.24), (0.18, 0.51, 1.23), (0.25, 0.60, 1.18), (0.32, 0.71, 1.10),
             (0.375, 0.82, 1.00), (0.415, 0.92, 0.89), (0.435, 0.98, 0.77), (0.435, 0.99, 0.64),
             (0.428, 0.955, 0.52), (0.405, 0.87, 0.44), (0.385, 0.72, 0.41), (0.385, 0.50, 0.405),
             (0.385, 0.10, 0.405), (0.385, -0.35, 0.415), (0.385, -0.70, 0.435), (0.385, -0.98, 0.44),
             (0.385, -1.22, 0.44)]
    rear = [(0.12, -0.12, 1.22), (0.19, -0.21, 1.21), (0.26, -0.31, 1.16), (0.32, -0.41, 1.06),
            (0.375, -0.51, 0.92), (0.405, -0.59, 0.79), (0.40, -0.66, 0.69), (0.38, -0.76, 0.635),
            (0.375, -0.90, 0.61), (0.375, -1.05, 0.60)]
    k.tube(front, r_h, P.STEEL_C, segs=10, role="exhaust", **P.STEEL)
    k.tube(rear, r_h, P.STEEL_C, segs=10, role="exhaust", **P.STEEL)
    # port flanges + nuts
    for (py, pz) in ((0.44, 1.24), (-0.12, 1.22)):
        k.cyl(0.058, 0.030, (0.132, py, pz), P.TITAN_C, rot=(0, 90, 0), sides=14, bevel=0.0,
              role=P.R_METAL, **P.TITAN)
        for dz in (-0.045, 0.045):
            k.cyl(0.012, 0.030, (0.152, py, pz + dz), P.MACH_C, rot=(0, 90, 0), sides=6, bevel=0.0,
                  role=P.R_METAL, **P.MACH)
    # heat-shield sleeves + clamp bands on the headers
    f_sh = [(0.385, 0.50, 0.405), (0.385, 0.10, 0.405), (0.385, -0.35, 0.415)]
    k.tube(f_sh, 0.052, P.STEEL_C, segs=10, role=P.R_METAL, **P.STEEL)
    for y in (0.495, 0.10, -0.345):
        k.cyl(0.0555, 0.018, (0.385, y, 0.405 + (0.010 if y < -0.3 else 0.0)), P.TITAN_C, rot=(90, 0, 0),
              sides=14, bevel=0.0, role=P.R_METAL, **P.TITAN)
    r_sh = [(0.325, -0.415, 1.055), (0.375, -0.51, 0.92), (0.404, -0.595, 0.785)]
    k.tube(r_sh, 0.052, P.STEEL_C, segs=10, role=P.R_METAL, **P.STEEL)
    _band(k, P, (0.325, -0.40, 1.06), (0.07, -0.125, -0.165), 0.0555, "titan", 0.020, 14)
    _band(k, P, (0.406, -0.60, 0.78), (0.03, -0.12, -0.145), 0.0555, "titan", 0.020, 14)
    # vertical heat-shield sleeve on the front down-pipe
    fv = [(0.432, 0.975, 0.80), (0.435, 0.99, 0.655)]
    k.tube(fv, 0.052, P.STEEL_C, segs=10, role=P.R_METAL, **P.STEEL)
    for zz in (0.79, 0.665):
        k.cyl(0.0555, 0.018, (0.434, 0.987, zz), P.TITAN_C, rot=(0, 0, 0), sides=14, bevel=0.0,
              role=P.R_METAL, **P.TITAN)

    # staggered slash-cut mufflers, tips exactly at S.EXHAUST_TIPS
    specs = (
        (tips[0][0] - 0.010, -0.96, tips[0][1], tips[0][2], 0.076, 22.0),   # upper / rear cylinder
        (tips[1][0] + 0.010, -1.13, tips[1][1], tips[1][2], 0.085, 24.0),   # lower / front cylinder
    )
    for (mx, y0, y1, mz, mr, cut) in specs:
        _muffler(k, P, mx, y0, y1, mz, mr, cut)
    # muffler hangers to the frame side
    k.tube([(0.375, -1.26, 0.665), (0.29, -1.22, 0.765), (0.21, -1.17, 0.855)], 0.013, P.STEEL_C,
           segs=5, role=P.R_METAL, **P.STEEL)
    k.box((0.030, 0.060, 0.070), (0.20, -1.17, 0.865), P.STEEL_C, bevel=0.0, role=P.R_METAL, **P.STEEL)
    k.tube([(0.385, -1.62, 0.515), (0.30, -1.50, 0.60), (0.24, -1.34, 0.72)], 0.012, P.STEEL_C,
           segs=5, role=P.R_METAL, **P.STEEL)


def _muffler(k, P, mx, y0, y1, mz, mr, cut_deg, n=18):
    """Slash-cut muffler: lofted tapered body, steel rim annulus and a recessed dark bore."""
    tc = math.tan(math.radians(cut_deg))

    def ring(y, r, slash=0.0, inset=0.0):
        pts = []
        for i in range(n):
            a = 2.0 * math.pi * i / n
            dz = r * math.sin(a)
            dy = -tc * dz if slash else 0.0
            pts.append((mx + (r - inset) * math.cos(a), y + dy + inset * 0.6, mz + dz))
        return pts

    prof = [(y0 + 0.06, 0.018), (y0 + 0.03, mr * 0.74), (y0 - 0.04, mr * 0.99), (y0 - 0.22, mr),
            ((y0 + y1) * 0.5, mr * 1.01), (y1 + 0.18, mr * 1.035)]
    secs = [ring(y, r) for y, r in prof]
    rim_in_r = mr * 1.03 - 0.016
    tip_out = ring(y1, mr * 1.03, slash=1.0)
    secs.append(tip_out)
    k.loft(secs, P.STEEL_C, closed_ring=True, cap_ends=False, smooth=True, role="exhaust", **P.STEEL)
    # rim annulus at the slash-cut plane
    tip_in = ring(y1, rim_in_r, slash=1.0)
    k.loft([tip_out, tip_in], P.STEEL_C, closed_ring=True, cap_ends=False, smooth=False,
           role="exhaust", **P.STEEL)
    # recessed dark bore
    bore_a = ring(y1, rim_in_r, slash=1.0)
    bore_a = [(x, y + 0.035, z) for (x, y, z) in bore_a]
    bore_b = ring(y1, rim_in_r - 0.020, slash=1.0)
    bore_b = [(x, y + 0.16, z) for (x, y, z) in bore_b]
    k.loft([bore_a, bore_b], BORE_DARK, closed_ring=True, cap_ends=True, smooth=True,
           rough=0.86, spec=0.12, role=P.R_RUBBER)
    # heat-shield sleeve + end bands
    L = abs(y1 - y0)
    mid = 0.5 * (y0 + y1) - 0.02
    k.cyl(mr * 1.03 + 0.007, L * 0.56, (mx, mid, mz), P.STEEL_C, rot=(90, 0, 0), sides=n, bevel=0.0,
          role=P.R_METAL, **P.STEEL)
    for yy in (mid + L * 0.27, mid - L * 0.27):
        k.cyl(mr * 1.03 + 0.011, 0.016, (mx, yy, mz), P.TITAN_C, rot=(90, 0, 0), sides=n, bevel=0.0,
              role=P.R_METAL, **P.TITAN)


def _oil_system(k, P, S):
    wrap = dict(role=P.R_ENGINE, **P.WRAP)
    # black spin-on oil filter on the front lower right of the crankcase
    k.cyl(0.058, 0.14, (0.172, 0.505, 0.62), P.WRAP_C, rot=(90, 0, 0), sides=16, bevel=0.0, **wrap)
    k.torus(0.050, 0.007, (0.172, 0.577, 0.62), P.MACH_C, rot=(90, 0, 0), seg=16, ring=6,
            role=P.R_METAL, **P.MACH)
    k.cyl(0.022, 0.026, (0.172, 0.590, 0.62), P.MACH_C, rot=(90, 0, 0), sides=6, bevel=0.0,
          role=P.R_METAL, **P.MACH)
    # oil lines
    k.tube([(0.172, 0.545, 0.674), (0.225, 0.56, 0.745), (0.252, 0.50, 0.82), (0.232, 0.34, 0.865)],
           0.011, P.TITAN_C, segs=6, role=P.R_METAL, **P.TITAN)
    k.tube([(0.172, 0.545, 0.566), (0.235, 0.52, 0.505), (0.225, 0.36, 0.462), (0.10, 0.12, 0.445)],
           0.011, P.TITAN_C, segs=6, role=P.R_METAL, **P.TITAN)


def _controls(k, P, S):
    fb = S.FOOTBOARD
    fx, fy, fz = fb["x"], fb["y"], fb["z"]
    sx_, sy_, sz_ = fb["size"]
    for sx in (-1, 1):
        x = sx * fx
        # base plate + machined outer edge strip + rubber insert strips
        k.box((sx_, sy_, 0.030), (x, fy, fz - 0.011), P.STEEL_C, bevel=0.0, role=P.R_METAL, **P.STEEL)
        k.box((0.012, sy_ - 0.012, 0.026), (x + sx * (sx_ * 0.5 - 0.006), fy, fz + 0.006), P.MACH_C,
              bevel=0.0, role=P.R_METAL, **P.MACH)
        for dy in (-0.118, 0.0, 0.118):
            k.box((0.148, 0.098, 0.020), (x - sx * 0.012, fy + dy, fz + 0.024), P.RUBBER_HI,
                  bevel=0.0, role=P.R_RUBBER, **P.RUBBER_MATTE)
        # inner mounting bracket towards the frame
        k.tube([(x - sx * 0.07, fy - 0.02, fz - 0.03), (sx * 0.27, fy - 0.05, fz - 0.055),
                (sx * 0.205, fy - 0.07, fz - 0.075)], 0.016, P.STEEL_C, segs=6,
               role=P.R_METAL, **P.STEEL)

    # ---- right: brake pedal + master cylinder
    k.cyl(0.032, 0.055, (0.30, 0.625, 0.50), P.STEEL_C, rot=(0, 90, 0), sides=10, bevel=0.0,
          role=P.R_METAL, **P.STEEL)
    k.tube([(0.315, 0.64, 0.50), (0.35, 0.80, 0.505), (0.352, 0.93, 0.522), (0.35, 0.998, 0.535)],
           0.012, P.TITAN_C, segs=6, role=P.R_METAL, **P.TITAN)
    k.box((0.090, 0.078, 0.022), (0.35, 1.000, 0.535), P.STEEL_C, bevel=0.0, role=P.R_METAL, **P.STEEL)
    k.box((0.074, 0.062, 0.010), (0.35, 1.000, 0.550), P.RUBBER_HI, bevel=0.0, role=P.R_RUBBER, **P.RUBBER_MATTE)
    k.cyl(0.026, 0.11, (0.285, 0.555, 0.495), P.STEEL_C, rot=(90, 0, 0), sides=10, bevel=0.0,
          role=P.R_METAL, **P.STEEL)
    k.tube([(0.312, 0.63, 0.515), (0.30, 0.60, 0.53), (0.288, 0.595, 0.52)], 0.010, P.TITAN_C, segs=5,
           role=P.R_METAL, **P.TITAN)

    # ---- left: heel-toe shifter
    k.cyl(0.032, 0.055, (-0.30, 0.605, 0.50), P.STEEL_C, rot=(0, 90, 0), sides=10, bevel=0.0,
          role=P.R_METAL, **P.STEEL)
    k.tube([(-0.30, 0.62, 0.50), (-0.252, 0.585, 0.515), (-0.240, 0.55, 0.525)], 0.014, P.TITAN_C,
           segs=6, role=P.R_METAL, **P.TITAN)
    k.tube([(-0.315, 0.62, 0.50), (-0.35, 0.80, 0.505), (-0.355, 0.93, 0.522), (-0.355, 0.998, 0.535)],
           0.012, P.TITAN_C, segs=6, role=P.R_METAL, **P.TITAN)
    k.box((0.085, 0.072, 0.022), (-0.355, 1.000, 0.535), P.STEEL_C, bevel=0.0, role=P.R_METAL, **P.STEEL)
    k.box((0.070, 0.058, 0.010), (-0.355, 1.000, 0.550), P.RUBBER_HI, bevel=0.0, role=P.R_RUBBER, **P.RUBBER_MATTE)
    k.tube([(-0.315, 0.60, 0.50), (-0.365, 0.505, 0.512), (-0.378, 0.455, 0.528)], 0.012, P.TITAN_C,
           segs=6, role=P.R_METAL, **P.TITAN)
    k.box((0.085, 0.072, 0.022), (-0.380, 0.452, 0.535), P.STEEL_C, bevel=0.0, role=P.R_METAL, **P.STEEL)
    k.box((0.070, 0.058, 0.010), (-0.380, 0.452, 0.550), P.RUBBER_HI, bevel=0.0, role=P.R_RUBBER, **P.RUBBER_MATTE)


def build(k, P, S, paint=None, accent=None, stripe=None, rider=False, touring=False, detail=2, **kw):
    _crankcase(k, P, S)
    _cylinders(k, P, S, detail=detail)
    _intake(k, P, S)
    _primary(k, P, S)
    _exhaust(k, P, S)
    _oil_system(k, P, S)
    _controls(k, P, S)

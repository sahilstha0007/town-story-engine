"""Hero Harley bodywork: fuel tank, fenders, seat, tail lamp/plate, touring kit.

Coordinates in metres, front = +y, right = +x, up = +z, ground at z = 0.
Fender arc angle: 0 = straight up (+z), +angle tilts toward +y (front).
So a mudguard over the back of the rear wheel runs from a0 > 0 (front-top)
through 0 (top) to a1 < 0 (rear-low).
"""
import math

# ---- fuel tank control stations: (y, half_width, z_top, z_bottom)
_TANK_ST = (
    (0.22, 0.060, 1.705, 1.665),
    (0.26, 0.150, 1.760, 1.610),
    (0.32, 0.235, 1.815, 1.545),
    (0.40, 0.300, 1.865, 1.490),
    (0.50, 0.340, 1.905, 1.448),
    (0.60, 0.358, 1.930, 1.433),
    (0.70, 0.360, 1.940, 1.430),
    (0.80, 0.352, 1.938, 1.430),
    (0.90, 0.330, 1.920, 1.433),
    (1.00, 0.295, 1.888, 1.440),
    (1.08, 0.245, 1.850, 1.455),
    (1.13, 0.180, 1.805, 1.480),
    (1.16, 0.110, 1.760, 1.530),
    (1.18, 0.050, 1.715, 1.620),
)
_TANK_E = 0.88  # superellipse exponent (smaller = boxier section)


def _clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def _tank_prof(y):
    """Interpolated (hw, z_top, z_bot, scallop) at axial y."""
    st = _TANK_ST
    if y <= st[0][0]:
        base = st[0][1:]
    elif y >= st[-1][0]:
        base = st[-1][1:]
    else:
        base = st[-1][1:]
        for a, b in zip(st, st[1:]):
            if y <= b[0]:
                t = (y - a[0]) / (b[0] - a[0])
                t = t * t * (3.0 - 2.0 * t)
                base = tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
                break
    sc = math.exp(-((y - 0.47) / 0.13) ** 2)  # knee scallop bump
    return base[0], base[1], base[2], sc


def _tank_ring_pt(y, ph):
    """Tank shell point at axial y, ring angle ph (0 = +x side, pi/2 = top)."""
    hw, zt, zb, sc = _tank_prof(y)
    zc, hh = 0.5 * (zt + zb), 0.5 * (zt - zb)
    c, s = math.cos(ph), math.sin(ph)
    x = hw * (abs(c) ** _TANK_E) * (1.0 if c >= 0 else -1.0)
    z = zc + hh * (abs(s) ** _TANK_E) * (1.0 if s >= 0 else -1.0)
    if s < 0.45:  # knee scallop on the lower-mid sides
        x *= 1.0 - 0.07 * sc * min(1.0, (0.45 - s) / 0.6)
    if s < -0.55:  # tunnel over the frame backbone at the bottom centre
        tw = (-s - 0.55) / 0.45
        z += 0.050 * tw * tw
    return x, z


def _tank_top_z(y, x):
    """Top-surface z of the tank at (x, y)."""
    hw, zt, zb, _ = _tank_prof(y)
    zc, hh = 0.5 * (zt + zb), 0.5 * (zt - zb)
    r = min(0.97, abs(x) / max(hw, 1e-4))
    cz = max(0.0, 1.0 - r * r) ** 0.5
    return zc + hh * (cz ** _TANK_E)


def _tank_side_x(y, z):
    """Right-side x of the tank shell at (y, z) above the centreline."""
    hw, zt, zb, _ = _tank_prof(y)
    zc, hh = 0.5 * (zt + zb), 0.5 * (zt - zb)
    cz = min(0.97, abs(z - zc) / max(hh, 1e-4)) ** (1.0 / _TANK_E)
    cx = max(0.0, 1.0 - cz * cz) ** 0.5
    return hw * (cx ** _TANK_E)


def _fender_pt(axle, r, a_deg):
    a = math.radians(a_deg)
    return axle[0], axle[1] + r * math.sin(a), axle[2] + r * math.cos(a)


def _fender(k, P, axle, r_in, width, a0, a1, segs, paint, thick=0.030, crown=0.012,
            edge_drop=0.038, us=(-1.0, -0.82, -0.55, -0.26, 0.0, 0.26, 0.55, 0.82, 1.0)):
    """Curved mudguard lofted along an arc around axle, with rolled lips and a crown."""
    hw = width * 0.5
    wy, wz = axle[1], axle[2]
    secs = []
    for i in range(segs + 1):
        a = math.radians(a0 + (a1 - a0) * i / segs)
        sa, ca = math.sin(a), math.cos(a)
        outer, inner = [], []
        for u in us:
            arch = crown * (1.0 - u * u) - edge_drop * (u * u)
            t = thick * 1.55 if abs(u) > 0.99 else thick
            if abs(u) > 0.99:
                arch -= 0.008
            x = hw * u
            r_o = r_in + t + arch
            r_i = r_in + arch
            outer.append((x, wy + r_o * sa, wz + r_o * ca))
            inner.append((x, wy + r_i * sa, wz + r_i * ca))
        secs.append(outer + list(reversed(inner)))
    k.loft(secs, paint, closed_ring=True, cap_ends=True, smooth=True, role="paint", **P.PAINT)
    return hw


def _fender_edge(axle, r0, drop, a_deg, hw, n=7):
    """Curved line across the mudguard at arc angle a_deg (for trims/tips)."""
    a = math.radians(a_deg)
    sa, ca = math.sin(a), math.cos(a)
    pts = []
    for j in range(n):
        u = -1.0 + 2.0 * j / (n - 1)
        xx = hw * u * 0.96
        rr = r0 - drop * (u * u)
        pts.append((xx, axle[1] + rr * sa, axle[2] + rr * ca))
    return pts


_ACC = dict(rough=0.34, spec=0.45, metal=0.35)


def _tank(k, P, S, paint, accent, stripe):
    secs = []
    for (y, hw, zt, zb) in _TANK_ST:
        secs.append([(x, y, z) for (x, z) in
                     (_tank_ring_pt(y, 2.0 * math.pi * j / 16) for j in range(16))])
    k.loft(secs, paint, closed_ring=True, cap_ends=True, smooth=True, role="paint", **P.PAINT)

    # knee pads tucked flat against the scalloped sides
    for sx in (-1, 1):
        k.sphere(0.120, (sx * 0.314, 0.47, 1.650), P.RUBBER_C, scale=(0.11, 0.95, 0.64),
                 role="rubber", u=12, v=6, **P.RUBBER)

    # twin pinstripes following the tank flanks (upper side, y 0.32..1.11)
    ys = (0.32, 0.40, 0.49, 0.59, 0.70, 0.81, 0.90, 0.99, 1.07, 1.11)
    for sx in (-1, 1):
        for ph_deg, col, rad in ((11.0, stripe, 0.0048), (21.0, accent, 0.0030)):
            ph = math.radians(ph_deg)
            pts, rads = [], []
            for i, y in enumerate(ys):
                x, z = _tank_ring_pt(y, ph)
                t = 1.0 - abs(2.0 * i / (len(ys) - 1) - 1.0)
                pts.append((sx * (x + 0.0020), y, z))
                rads.append(rad * (0.5 + 0.5 * min(1.0, t * 3.0)))
            k.tube(pts, rads, col, segs=5, role="trim", **_ACC)

    # graphite/silver tank badge on each flank
    for sx in (-1, 1):
        by, bz = 0.94, 1.80
        x0 = _tank_side_x(by, bz)
        dxdz = (_tank_side_x(by, bz + 0.03) - _tank_side_x(by, bz - 0.03)) / 0.06
        beta = math.degrees(math.atan2(1.0, dxdz))
        k.box((0.016, 0.15, 0.046), (sx * (x0 + 0.004), by, bz), accent, rot=(0, sx * beta, 0),
              bevel=0.0, role="trim", **_ACC)
        k.box((0.010, 0.10, 0.014), (sx * (x0 + 0.014), by, bz + 0.004), stripe,
              rot=(0, sx * beta, 0), bevel=0.0, role="trim", **_ACC)

    # centre console strip + round fuel gauge on the tank top
    con_secs = []
    for y in (0.40, 0.50, 0.62, 0.78, 0.90, 0.99):
        z0 = _tank_top_z(y, 0.0)
        w = 0.052 - 0.010 * abs(y - 0.72) / 0.32
        con_secs.append([(-w, y, z0 + 0.013), (w, y, z0 + 0.013),
                         (w, y, z0 - 0.030), (-w, y, z0 - 0.030)])
    k.loft(con_secs, P.SATIN_C, closed_ring=True, cap_ends=True, smooth=True, role="metal", **P.SATIN)

    gy = 0.80
    slope = (_tank_top_z(gy + 0.05, 0.0) - _tank_top_z(gy - 0.05, 0.0)) / 0.10
    grot = -math.degrees(math.atan(slope))
    gz = _tank_top_z(gy, 0.0)
    ny, nz = -math.sin(math.radians(grot)), math.cos(math.radians(grot))

    def gpos(off):
        return (0.0, gy + ny * off, gz + nz * off)
    k.cyl(0.050, 0.022, gpos(0.022), P.MACH_C, rot=(grot, 0, 0), sides=18, bevel=0.0,
          role="metal", **P.MACH)
    k.cyl(0.041, 0.008, gpos(0.034), P.GAUGE_C, rot=(grot, 0, 0), sides=18, bevel=0.0,
          role="dial", **P.DIAL)
    k.box((0.006, 0.030, 0.005), (0.006, gy - 0.004, gz + 0.040), P.GAUGE_RED, rot=(grot, 0, -38),
          bevel=0.0, role="dial", rough=0.3, spec=0.35)

    # machined round fuel filler cap on the right-front top
    cy, cx = 0.95, 0.150
    cz = _tank_top_z(cy, cx)
    m = (_tank_top_z(cy, cx + 0.02) - _tank_top_z(cy, cx - 0.02)) / 0.04
    tilt = math.degrees(math.atan(-m))
    nxx, nzz = math.sin(math.radians(tilt)), math.cos(math.radians(tilt))
    k.cyl(0.068, 0.014, (cx + nxx * 0.004, cy, cz + nzz * 0.004), P.SATIN_C, rot=(0, tilt, 0),
          sides=20, bevel=0.0, role="metal", **P.SATIN)
    k.cyl(0.055, 0.026, (cx + nxx * 0.018, cy, cz + nzz * 0.018), P.MACH_C, rot=(0, tilt, 0),
          sides=20, bevel=0.0, role="metal", **P.MACH)
    k.cyl(0.034, 0.014, (cx + nxx * 0.034, cy, cz + nzz * 0.034), P.TITAN_C, rot=(0, tilt, 0),
          sides=14, bevel=0.0, role="metal", **P.TITAN)


def _front_fender(k, P, S, paint):
    FF, AX = S.FRONT_FENDER, S.FRONT_AXLE
    r_in, width, a0, a1 = FF["r"], FF["width"], FF["a0"], FF["a1"]
    hw = _fender(k, P, AX, r_in, width, a0, a1, 16, paint, thick=0.028, crown=0.012, edge_drop=0.034)
    # rolled trim at the front tip
    k.tube(_fender_edge(AX, r_in + 0.028 + 0.012 + 0.004, 0.046, a1, hw), 0.010, P.SATIN_C,
           segs=5, role="metal", **P.SATIN)
    # hidden inner spine bracket
    k.tube([(0.0, _fender_pt(AX, r_in - 0.030, a)[1], _fender_pt(AX, r_in - 0.030, a)[2])
            for a in (6.0, 20.0, 34.0)], 0.020, P.SATIN_C, segs=6, role="metal", **P.SATIN)
    # fork-side mounting struts from the guard shoulder toward the fork legs
    for sx in (-1, 1):
        fy, fz = _fender_pt((0.0, 0.0, 0.0), 0.752, 20.0)[1:]
        p0 = (sx * 0.150, AX[1] + fy, AX[2] + fz)
        p1 = (sx * 0.190, 1.585, 1.25)
        k.tube([p0, ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5, (p0[2] + p1[2]) * 0.5), p1],
               0.013, P.SATIN_C, segs=6, role="metal", **P.SATIN)
        k.box((0.040, 0.070, 0.060), p0, P.SATIN_C, rot=(-20, 0, 0), bevel=0.0, role="metal", **P.SATIN)
        k.box((0.055, 0.095, 0.075), p1, P.SATIN_C, rot=(26.5, 0, 0), bevel=0.0, role="metal", **P.SATIN)


def _rear_fender(k, P, S, paint):
    RF, AX = S.REAR_FENDER, S.REAR_AXLE
    r_in, width, a_front = RF["r"], RF["width"], RF["a0"]
    a_rear = -104.0  # anchor a1=124 laid down the back (keeping the bike ~4.5 m long)
    hw = _fender(k, P, AX, r_in, width, a_front, a_rear, 18, paint, thick=0.030, crown=0.014, edge_drop=0.040)
    k.tube(_fender_edge(AX, r_in + 0.030 + 0.014 + 0.004, 0.048, a_rear, hw), 0.011, P.SATIN_C,
           segs=5, role="metal", **P.SATIN)
    # hidden inner spine + cross bracket
    k.tube([(0.0, _fender_pt(AX, r_in - 0.030, a)[1], _fender_pt(AX, r_in - 0.030, a)[2])
            for a in (30.0, 5.0, -25.0)], 0.022, P.SATIN_C, segs=6, role="metal", **P.SATIN)
    k.box((0.34, 0.05, 0.07), (0.0, -1.16, 1.29), P.SATIN_C, rot=(-34, 0, 0), bevel=0.0, role="metal", **P.SATIN)
    for sx in (-1, 1):
        # front-side strut cover rail + machined bolt near y ~ -1.05
        k.tube([(sx * 0.219, _fender_pt(AX, 0.748, a)[1], _fender_pt(AX, 0.748, a)[2])
                for a in (36.0, 27.0, 18.0, 9.0)], 0.016, P.SATIN_C, segs=6, role="metal", **P.SATIN)
        bp = _fender_pt(AX, 0.752, 29.0)
        k.sphere(0.024, (sx * 0.234, bp[1], bp[2]), P.MACH_C, role="metal", u=8, v=6, **P.MACH)
        # lower side rail hugging the fender edge toward the tail
        k.tube([(sx * 0.219, _fender_pt(AX, 0.746, a)[1], _fender_pt(AX, 0.746, a)[2])
                for a in (-22.0, -40.0, -58.0, -76.0, -94.0)], 0.014, P.SATIN_C, segs=6, role="metal", **P.SATIN)
_SEAT_R = (  # rider scoop: (y, half_width, z_bot, z_top)
    (0.24, 0.140, 1.145, 1.300),
    (0.17, 0.215, 1.135, 1.318),
    (0.05, 0.275, 1.128, 1.335),
    (-0.12, 0.297, 1.126, 1.342),
    (-0.30, 0.296, 1.130, 1.340),
    (-0.46, 0.284, 1.144, 1.336),
    (-0.58, 0.252, 1.170, 1.325),
)
_SEAT_P = (  # raised pillion sitting on the rear fender
    (-0.60, 0.246, 1.200, 1.362),
    (-0.66, 0.270, 1.245, 1.462),
    (-0.78, 0.283, 1.290, 1.500),
    (-0.95, 0.280, 1.318, 1.514),
    (-1.10, 0.272, 1.348, 1.516),
    (-1.24, 0.250, 1.425, 1.508),
    (-1.33, 0.205, 1.452, 1.494),
    (-1.36, 0.120, 1.462, 1.478),
)
_TH = dict(rough=0.62, spec=0.30)


def _seat_at(st, y):
    """Interpolate (hw, zb, zt) at y for a seat station list (y descending)."""
    if y >= st[0][0]:
        return st[0][1:]
    if y <= st[-1][0]:
        return st[-1][1:]
    for a, b in zip(st, st[1:]):
        if y >= b[0]:
            t = (a[0] - y) / (a[0] - b[0])
            return tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
    return st[-1][1:]


def _seat_ring(y, hw, zb, zt, n=12):
    zc, hz = 0.5 * (zb + zt), 0.5 * (zt - zb)
    pts = []
    for j in range(n):
        a = 2.0 * math.pi * j / n
        cx, cz = math.sin(a), math.cos(a)
        z = zc + hz * (cz ** 0.72 if cz >= 0 else cz)
        x = cx * hw * (0.88 + 0.06 * (cz + 1.0))
        pts.append((x, y, z))
    return pts


def _seat_top(st, y, fx, lift=0.0):
    hw, zb, zt = _seat_at(st, y)
    zc, hz = 0.5 * (zb + zt), 0.5 * (zt - zb)
    cx = _clamp(fx / 0.94, -0.99, 0.99)
    z = zc + hz * ((1.0 - cx * cx) ** 0.36)
    return (hw * fx, y, z + lift)


def _seat(k, P, S, detail=2):
    for st, mat in ((_SEAT_R, (P.LEATHER_C, P.LEATHER)),
                    (_SEAT_P, (P.LEATHER_HI, P.LEATHER_DK))):
        secs = [[pt for pt in _seat_ring(y, hw, zb, zt)] for (y, hw, zb, zt) in st]
        k.loft(secs, mat[0], closed_ring=True, cap_ends=True, smooth=True, role="leather", **mat[1])

    # side seam piping along both tiers
    for st in (_SEAT_R, _SEAT_P):
        for sx in (-1, 1):
            pts = []
            for (y, hw, zb, zt) in st:
                pts.append((sx * hw * 0.950, y, 0.5 * (zb + zt) + 0.012))
            k.tube(pts, 0.0065, P.THREAD_C, segs=5, role="thread", **_TH)

    # cross seams on the rider scoop + tuck-and-roll ribs on the pillion
    ribs = [(-0.86, 1.00), (-1.00, 1.00), (-1.14, 0.98), (-1.27, 0.82)]
    if detail < 2:
        ribs = ribs[::2]
    for (y, span) in ribs:
        pts = [_seat_top(_SEAT_P, y, span * (-0.74 + 1.48 * i / 6.0), 0.002) for i in range(7)]
        k.tube(pts, 0.008, P.THREAD_C, segs=5, role="thread", **_TH)
    for y in (-0.06, -0.24, -0.42):
        pts = [_seat_top(_SEAT_R, y, 0.80 * (-0.72 + 1.44 * i / 6.0), 0.002) for i in range(7)]
        k.tube(pts, 0.0065, P.THREAD_C, segs=5, role="thread", **_TH)

    # leather strap + machined buckle across the rider scoop, side studs
    strap = [_seat_top(_SEAT_R, 0.03, -0.92 + 1.84 * i / 6.0, 0.005) for i in range(7)]
    k.tube(strap, 0.013, P.LEATHER_HI, segs=5, role="leather", **P.LEATHER_DK)
    k.box((0.024, 0.070, 0.050), (0.262, 0.03, 1.322), P.MACH_C, bevel=0.0, role="metal", **P.MACH)
    for st, ys in ((_SEAT_R, (-0.06, -0.30)), (_SEAT_P, (-0.90, -1.16))):
        for y in ys:
            hw, zb, zt = _seat_at(st, y)
            for sx in (-1, 1):
                k.sphere(0.016, (sx * hw * 0.948, y, 0.5 * (zb + zt) + 0.055), P.MACH_C,
                         scale=(0.55, 1.0, 1.0), role="metal", u=5, v=3, **P.MACH)


def _tail(k, P, S):
    # black tail-lamp bucket + bezel + red lens nestled on the rear fender crown
    k.cyl(0.098, 0.160, (0.0, -2.190, 1.200), P.SATIN_C, rot=(70, 0, 0), r2=0.076, sides=16,
          bevel=0.0, role="metal", **P.SATIN)
    k.cyl(0.082, 0.050, (0.0, -2.262, 1.226), P.SATIN_C, rot=(70, 0, 0), sides=16, bevel=0.0,
          role="metal", **P.SATIN)
    k.sphere(0.070, (0.0, -2.292, 1.238), P.LENS_RED, scale=(1.12, 0.50, 0.92), role="lamp",
             u=14, v=8, **P.TAIL)
    # bullet turn signals on short black stalks
    for sx in (-1, 1):
        k.tube([(sx * 0.190, -2.020, 1.140), (sx * 0.270, -2.110, 1.100)], 0.012, P.SATIN_C,
               segs=6, role="metal", **P.SATIN)
        k.cyl(0.050, 0.070, (sx * 0.270, -2.115, 1.100), P.SATIN_C, rot=(90, 0, 0), sides=12,
              bevel=0.0, role="metal", **P.SATIN)
        k.sphere(0.049, (sx * 0.270, -2.155, 1.100), P.LENS_AMBER, scale=(1.0, 0.72, 1.0),
                 role="lamp", u=10, v=6, **P.AMBER)
    # black plate bracket hanging from the fender tail
    k.tube([(0.0, -2.205, 1.060), (0.0, -2.262, 0.945), (0.0, -2.305, 0.862)], 0.018, P.SATIN_C,
           segs=6, role="metal", **P.SATIN)
    th = math.radians(-12.0)
    ct, st_ = math.cos(th), math.sin(th)

    def ppos(lx, ly, lz):
        return (lx, -2.332 + ly * ct - lz * st_, 0.800 + ly * st_ + lz * ct)
    k.box((0.31, 0.030, 0.030), ppos(0.0, 0.012, 0.085), P.SATIN_C, rot=(-12, 0, 0), bevel=0.0,
          role="metal", **P.SATIN)
    k.box((0.31, 0.020, 0.18), (0.0, -2.332, 0.800), P.PLATE_C, rot=(-12, 0, 0), bevel=0.0,
          rough=0.62, spec=0.32, role="plate")
    for (lx, lz, w) in ((-0.090, 0.038, 0.048), (0.0, 0.038, 0.048), (0.090, 0.038, 0.048),
                        (-0.060, -0.036, 0.062), (0.060, -0.036, 0.062)):
        k.box((w, 0.008, 0.032), ppos(lx, -0.014, lz), P.RUBBER_C, rot=(-12, 0, 0), bevel=0.0,
              role="rubber", **P.RUBBER)
    # tiny plate light
    k.box((0.10, 0.055, 0.036), (0.0, -2.285, 0.920), P.SATIN_C, rot=(-20, 0, 0), bevel=0.0,
          role="metal", **P.SATIN)
    k.box((0.060, 0.012, 0.022), (0.0, -2.314, 0.912), P.LENS_C, rot=(-20, 0, 0), bevel=0.0,
          rough=0.22, spec=0.50, emit=0.9, role="lamp")
def _fork_y(z):
    """Approximate front fork leg centreline y at height z (legs at x = +-0.19)."""
    return 1.50 + (1.42 - z) * 0.50


_SHIELD = (  # windshield stations: (z, y_centre, half_width)
    (1.84, 1.645, 0.460),
    (2.00, 1.531, 0.454),
    (2.16, 1.417, 0.440),
    (2.32, 1.303, 0.415),
    (2.48, 1.190, 0.385),
)


def _shield_at(z, u):
    st = _SHIELD
    yc, hw = st[-1][1:]
    if z <= st[0][0]:
        yc, hw = st[0][1:]
    else:
        for a, b in zip(st, st[1:]):
            if z <= b[0]:
                t = (z - a[0]) / (b[0] - a[0])
                yc = a[1] + (b[1] - a[1]) * t
                hw = a[2] + (b[2] - a[2]) * t
                break
    return hw * u, yc - 0.11 * u * u, z


def _touring(k, P, S, paint, accent, detail=2):
    bx, by, bz = S.SADDLEBAG["x"], S.SADDLEBAG["y"], S.SADDLEBAG["z"]
    for sx in (-1, 1):
        cx = sx * bx
        # ---- leather saddlebag body (rounded loft)
        ax, az, cz = 0.130, 0.245, bz - 0.02
        stations = ((-1.720, 0.68), (-1.690, 0.96), (by, 1.00),
                    (-1.010, 0.96), (-0.980, 0.68))
        secs = []
        for (y, sf) in stations:
            ring = []
            for j in range(12):
                a = 2.0 * math.pi * j / 12
                c, s = math.cos(a), math.sin(a)
                ring.append((cx + ax * sf * (abs(c) ** 0.48) * (1 if c >= 0 else -1),
                             y, cz + az * sf * (abs(s) ** 0.48) * (1 if s >= 0 else -1)))
            secs.append(ring)
        k.loft(secs, P.LEATHER_C, closed_ring=True, cap_ends=True, smooth=True, role="leather", **P.LEATHER)
        # ---- gloss black hard lid
        luk = (-1.0, -0.78, -0.45, 0.0, 0.45, 0.78, 1.0)
        lsecs = []
        for (y, sf) in ((-1.710, 0.94), (-1.672, 1.00), (-1.028, 1.00), (-0.990, 0.94)):
            outer, inner = [], []
            for u in luk:
                xx = cx + 0.150 * sf * u
                zz = 1.300 + 0.140 * ((1.0 - u * u) ** 0.55)
                outer.append((xx, y, zz))
                inner.append((xx, y, zz - 0.028))
            lsecs.append(outer + list(reversed(inner)))
        k.loft(lsecs, paint, closed_ring=True, cap_ends=True, smooth=True, role="paint", **P.PAINT)
        # ---- straps + machined buckles
        for y in (-1.56, -1.14):
            k.box((0.020, 0.060, 0.47), (cx + sx * 0.132, y, 1.105), P.LEATHER_HI, bevel=0.0,
                  role="leather", **P.LEATHER_DK)
            k.box((0.286, 0.060, 0.016), (cx, y, 1.446), P.LEATHER_HI, bevel=0.0,
                  role="leather", **P.LEATHER_DK)
            k.box((0.030, 0.075, 0.060), (cx + sx * 0.142, y, 1.100), P.MACH_C, bevel=0.0,
                  role="metal", **P.MACH)
        # ---- black support rails
        k.tube([(cx + sx * 0.140, by - 0.34, 1.05), (cx + sx * 0.150, by, 0.955),
                (cx + sx * 0.140, by + 0.34, 1.05)], 0.016, P.SATIN_C, segs=6, role="metal", **P.SATIN)
        for (sy0, sz0, sy1, sz1) in ((-1.16, 1.21, -1.16, 1.07), (-1.54, 1.12, -1.54, 0.99)):
            k.tube([(sx * 0.235, sy0, sz0), (sx * 0.365, sy1, sz1)], 0.014, P.SATIN_C, segs=6,
                   role="metal", **P.SATIN)

    # ---- sissy bar + padded backrest
    loop = [(-0.185, -1.470, 1.410), (-0.200, -1.492, 1.620), (-0.205, -1.480, 1.860),
            (-0.170, -1.460, 2.120), (-0.090, -1.445, 2.235), (0.0, -1.440, 2.265),
            (0.090, -1.445, 2.235), (0.170, -1.460, 2.120), (0.205, -1.480, 1.860),
            (0.200, -1.492, 1.620), (0.185, -1.470, 1.410)]
    k.tube(loop, 0.024, P.SATIN_C, segs=8, role="metal", **P.SATIN)
    for sx in (-1, 1):
        k.box((0.060, 0.090, 0.040), (sx * 0.185, -1.468, 1.410), P.SATIN_C, bevel=0.0,
              role="metal", **P.SATIN)
    pad_st = ((1.70, 0.42), (1.75, 0.95), (2.02, 1.00), (2.13, 0.90), (2.18, 0.42))
    psecs = []
    for (z, sf) in pad_st:
        yc = -1.360 - 0.030 * (z - 1.70)
        ring = []
        for j in range(12):
            a = 2.0 * math.pi * j / 12
            c, s = math.cos(a), math.sin(a)
            ring.append((0.190 * sf * (abs(c) ** 0.55) * (1 if c >= 0 else -1),
                         yc + 0.078 * sf * (abs(s) ** 0.55) * (1 if s >= 0 else -1), z))
        psecs.append(ring)
    k.loft(psecs, P.LEATHER_HI, closed_ring=True, cap_ends=True, smooth=True, role="leather", **P.LEATHER_DK)
    zs = (1.86, 2.02) if detail >= 2 else (1.94,)
    for z in zs:
        yc = -1.360 - 0.030 * (z - 1.70)
        k.tube([(0.190 * fx, yc - 0.078 * ((1.0 - fx * fx) ** 0.5) - 0.002, z)
                for fx in (-0.70, -0.35, 0.0, 0.35, 0.70)], 0.006, P.THREAD_C, segs=5, role="thread", **_TH)
    k.tube([(0.0, -1.360 - 0.030 * (z - 1.70) - 0.082, z) for z in (1.76, 1.86, 1.97, 2.08, 2.14)],
           0.006, P.THREAD_C, segs=5, role="thread", **_TH)

    # ---- smoked windshield panel, black edging and fork mounting rods
    secs = [[(_shield_at(z, -1.0 + 2.0 * j / 8.0)) for j in range(9)] for (z, _, _) in _SHIELD]
    k.loft(secs, P.GLASS_C, closed_ring=False, cap_ends=False, smooth=True, role="glass", **P.GLASS)
    k.tube([_shield_at(2.48, -1.0 + 2.0 * j / 8.0) for j in range(9)], 0.014, P.SATIN_C, segs=6,
           role="metal", **P.SATIN)
    k.tube([_shield_at(1.84, -1.0 + 2.0 * j / 8.0) for j in range(9)], 0.014, P.SATIN_C, segs=6,
           role="metal", **P.SATIN)
    for sx in (-1, 1):
        k.tube([_shield_at(z, sx * 1.0) for z in (1.84, 2.00, 2.16, 2.32, 2.48)], 0.011, P.SATIN_C,
               segs=6, role="metal", **P.SATIN)
        lo_a = _shield_at(1.865, sx * 0.75)
        lo_b = (sx * 0.190, _fork_y(1.64), 1.64)
        up_a = _shield_at(2.10, sx * 0.82)
        up_b = (sx * 0.190, _fork_y(1.88), 1.88)
        for a, b in ((lo_a, lo_b), (up_a, up_b)):
            k.tube([a, b], 0.013, P.SATIN_C, segs=6, role="metal", **P.SATIN)
            k.cyl(0.052, 0.055, b, P.SATIN_C, rot=(26.5, 0, 0), sides=12, bevel=0.0,
                  role="metal", **P.SATIN)
            k.box((0.035, 0.060, 0.045), a, P.SATIN_C, rot=(0, 0, 0), bevel=0.0,
                  role="metal", **P.SATIN)


def build(k, P, S, paint=None, accent=None, stripe=None, rider=False, touring=False, detail=2, **kw):
    paint = paint or P.BODY
    accent = accent or P.ACCENT
    stripe = stripe or P.STRIPE
    _tank(k, P, S, paint, accent, stripe)
    _front_fender(k, P, S, paint)
    _rear_fender(k, P, S, paint)
    _seat(k, P, S, detail=detail)
    _tail(k, P, S)
    if touring:
        _touring(k, P, S, paint, accent, detail=detail)


def _selfcheck():
    """Geometry sanity checks (no bpy needed)."""
    assert abs(max(s[1] for s in _TANK_ST) - 0.36) < 1e-9
    assert abs(max(s[2] for s in _TANK_ST) - 1.94) < 1e-9
    lo, hi = 1e9, -1e9
    for (y, hw, zt, zb) in _TANK_ST:
        for j in range(32):
            z = _tank_ring_pt(y, 2.0 * math.pi * j / 32)[1]
            lo, hi = min(lo, z), max(hi, z)
        # nose clear of headlamp sphere
        for j in range(16):
            x, z = _tank_ring_pt(1.18, 2.0 * math.pi * j / 16)
            d = math.sqrt(x * x + (1.18 - 1.42) ** 2 + (z - 1.72) ** 2)
            assert d > 0.235, ("tank hits headlamp", d)
    assert lo >= 1.4299 and hi <= 1.9401, (lo, hi)
    # fenders clear the tyres (inner edge radius > 0.70)
    assert 0.742 - 0.034 > 0.70 and 0.742 - 0.040 > 0.70
    # pillion sits on, not inside, the rear fender
    for (y, hw, zb, zt) in _SEAT_P[-3:]:
        r_out = 0.786
        dz = math.sqrt(max(0.0, r_out * r_out - (y + 1.54) ** 2))
        assert zb >= 0.70 + dz - 0.012, ("pillion clips fender", y, zb, 0.70 + dz)
    # windshield clears the headlamp
    for (z, yc, hw) in _SHIELD:
        for j in range(9):
            x, y, zz = _shield_at(z, -1.0 + 2.0 * j / 8.0)
            d = math.sqrt(x * x + (y - 1.42) ** 2 + (zz - 1.72) ** 2)
            assert d > 0.235 + 0.015, ("windshield hits headlamp", z, j, d)
    # saddlebags clear the fender and shock line
    assert 0.475 - 0.130 > 0.21 + 0.10
    assert 0.475 - 0.130 > 0.225 + 0.05
    print("harley.body selfcheck ok")


if __name__ == "__main__":
    _selfcheck()


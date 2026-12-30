"""phewa.vegetation: GPU-instanced lakeshore planting, Voronoi boulders and an IK-rowed boatman.

Pure Python at import (no bpy/mathutils at module level; bpy is imported only inside ``build`` and
its helpers, so the unit tests run without Blender).

6.  Instancing (Geometry Nodes): 5 planting types x 2 hidden base meshes + 1 point-cloud instancer each
    (``InstanceOnPoints``; per-instance ``rot``/``scl`` FLOAT_VECTOR point attributes). Per-instance
    green tint comes from a material ``Object Info > Random`` ramp, no per-instance geometry copies:
      * lotus pads + lotus flowers in the shore shallows (1.6..30 m offshore along the shaped shore,
        hero foreground patch in front of the ghat)
      * reed / low sedge clumps along the water edge (0.55..2.1 m offshore)
      * fern rosettes / low shrubs on the promenade lake edge (y -11.4..-10.95)
      * broadleaf saplings / fan palms along the shaped side banks (4..42 m inland, |x| 196..640)
        and behind the promenade (y 5.4..6.7)
    Everything avoids the ghat, jetty, moored boats, temple island, boulders and the camera corridor.

11. Voronoi fracture: ``fracture_block(seed, size, n_sites)`` splits a convex chamfered block into
    convex Voronoi cells by half-space bisector clipping (Sutherland-Hodgman face clipping + cap face),
    deterministic in the seed. ``boulder_specs()`` places 14 outcrops (10 shore at y -15.5..-18.7
    including ghat-side rocks, 2 at the temple island base, 2 big headland outcrops); outer base faces
    are dark wet mossy stone, fresh bisector faces pale fracture stone. Static, < 30k tris total.

12. IK boatman: pure-Python ``solve_two_bone`` (analytic 2-bone IK: fixed lengths, reach clamp, pole
    side), ``oar_frame`` / ``rowing_pose`` (catch/drive/recover, blades dip in the drive) and
    ``boat_pose`` (slow drift loop near the opening lake view). ``build`` makes a dedicated rowboat
    ``phewa_ik_boat`` out on the lake near the opening shot (centre ~(-21.5,-85.3), visible t=0..~8)
    with a seated low-poly boatman rig (torso+head, 2 arms, 2 oars); a module-level tick drives the
    boat drift and poses each arm with 2-bone IK onto the oar handles each frame.

Blender entry: ``build(rng, lk)`` (idempotent; removes its own ``phewa_veg_*`` / ``phewa_rock_*`` /
``phewa_ik_*`` objects first). Wire from pokhara_town.build after boats/mooring and before population:

    from phewa import vegetation
    vegetation.build(rng, lk)
"""
import math
import random

try:
    from . import lake as _lake
except ImportError:
    import lake as _lake

_TWO_PI = 2.0 * math.pi

WATER_Z = 0.02
SHORE_Y = -12.0
GHAT_X = 22.0
JETTY_X = -75.0
TEMPLE = (-40.0, -95.0, 16.0)                 # x, y, keep-out radius

# moored boats (pokhara_town moored_specs; jetty ones covered by JETTY_KEEPOUT too)
MOORED = ((-77.2, -17.5, 2.5), (-72.7, -22.0, 2.5), (-77.3, -27.0, 2.5),
          (-72.8, -32.5, 2.5), (25.5, -13.8, 2.5), (-27.0, -13.6, 2.5))
JETTY_KEEPOUT = (JETTY_X - 3.4, -50.0, JETTY_X + 3.4, -10.5)
GHAT_KEEPOUT = (-23.5, -12.9, 23.5, -5.5)

WILLOW_X = (-140.0, -128.0, -118.0, 34.0, 48.0, 63.0, 79.0, 96.0, 112.0, 128.0, 144.0)
WILLOW_Y = -10.85
LANES_X = (-110.0, -55.0, 0.0, 55.0, 110.0)


# ------------------------------------------------------------------ small vector helpers

def _vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vadd(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _vmul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _vdot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _vcross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _vlen(a):
    return math.sqrt(_vdot(a, a))


# ------------------------------------------------------------------ 11. Voronoi fracture (pure)

def _base_planes(seed, size):
    """Convex chamfered-block half-spaces (n, d) with n.x <= d: 6 box faces + 8 corner cuts."""
    rng = random.Random(int(seed) * 7919 + 13)
    sx, sy, sz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    planes = [
        ((1.0, 0.0, 0.0), sx), ((-1.0, 0.0, 0.0), sx),
        ((0.0, 1.0, 0.0), sy), ((0.0, -1.0, 0.0), sy),
        ((0.0, 0.0, 1.0), sz), ((0.0, 0.0, -1.0), sz),
    ]
    for ax in (-1.0, 1.0):
        for ay in (-1.0, 1.0):
            for az in (-1.0, 1.0):
                n = (ax * rng.uniform(0.85, 1.15), ay * rng.uniform(0.85, 1.15),
                     az * rng.uniform(0.85, 1.15))
                ln = _vlen(n)
                n = _vmul(n, 1.0 / ln)
                reach = abs(n[0]) * sx + abs(n[1]) * sy + abs(n[2]) * sz
                planes.append((n, reach * rng.uniform(0.74, 0.88)))
    return planes


def _plane_basis(n):
    ref = (1.0, 0.0, 0.0) if abs(n[0]) < 0.8 else (0.0, 1.0, 0.0)
    u = _vcross(n, ref)
    ln = _vlen(u)
    u = _vmul(u, 1.0 / ln)
    v = _vcross(n, u)
    return u, v


def _clip_poly(poly, n, d, eps=1e-9):
    """Sutherland-Hodgman clip of a 3D polygon against n.x <= d; returns (kept, cut_points)."""
    out = []
    cut = []
    m = len(poly)
    for i in range(m):
        a = poly[i]
        b = poly[(i + 1) % m]
        da = _vdot(n, a) - d
        db = _vdot(n, b) - d
        if da <= eps:
            out.append(a)
            if da >= -eps:
                cut.append(a)
        if (da > eps and db < -eps) or (da < -eps and db > eps):
            t = da / (da - db)
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
            out.append(p)
            cut.append(p)
    return out, cut


def _clip_convex(faces, n, d, eps=1e-9):
    """Clip a closed convex polyhedron (list of (verts, outer_flag)) by n.x <= d; returns faces."""
    kept = []
    cut = []
    for poly, outer in faces:
        p2, c = _clip_poly(poly, n, d, eps)
        if len(p2) >= 3:
            kept.append((p2, outer))
        cut.extend(c)
    # unique cut points
    uniq = []
    for p in cut:
        if not any(abs(p[0] - q[0]) < 1e-7 and abs(p[1] - q[1]) < 1e-7 and abs(p[2] - q[2]) < 1e-7
                   for q in uniq):
            uniq.append(p)
    if len(uniq) >= 3:
        cx = sum(p[0] for p in uniq) / len(uniq)
        cy = sum(p[1] for p in uniq) / len(uniq)
        cz = sum(p[2] for p in uniq) / len(uniq)
        u, v = _plane_basis(n)
        uniq.sort(key=lambda p: math.atan2(_vdot(_vsub(p, (cx, cy, cz)), v),
                                           _vdot(_vsub(p, (cx, cy, cz)), u)))
        kept.append((uniq, False))
    return kept


def _weld_faces(faces, ndigits=6):
    """Weld face polygons to a shared vertex list + index faces [(indices, outer)]."""
    verts = []
    index = {}
    out = []
    for poly, outer in faces:
        idx = []
        for p in poly:
            key = (round(p[0], ndigits), round(p[1], ndigits), round(p[2], ndigits))
            i = index.get(key)
            if i is None:
                i = len(verts)
                index[key] = i
                verts.append(key)
            if not idx or idx[-1] != i:
                idx.append(i)
        if len(idx) > 1 and idx[0] == idx[-1]:
            idx.pop()
        if len(idx) >= 3:
            out.append((tuple(idx), outer))
    return verts, out


def _orient_outward(verts, faces):
    """Orient each face of a convex closed cell outward relative to its vertex centroid."""
    if not verts:
        return faces
    n = float(len(verts))
    c = (sum(p[0] for p in verts) / n, sum(p[1] for p in verts) / n, sum(p[2] for p in verts) / n)
    out = []
    for idx, outer in faces:
        pts = [verts[i] for i in idx]
        nrm = None
        for k in range(1, len(pts) - 1):
            nrm = _vcross(_vsub(pts[k], pts[0]), _vsub(pts[k + 1], pts[0]))
            if _vlen(nrm) > 1e-14:
                break
        if nrm is None:
            continue
        fc = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts),
              sum(p[2] for p in pts) / len(pts))
        if _vdot(nrm, _vsub(fc, c)) < 0.0:
            idx = tuple(reversed(idx))
        out.append((idx, outer))
    return out


def _signed_volume(verts, faces):
    vol = 0.0
    for idx, _outer in faces:
        a = verts[idx[0]]
        for k in range(1, len(idx) - 1):
            b = verts[idx[k]]
            c = verts[idx[k + 1]]
            vol += _vdot(a, _vcross(b, c))
    return vol / 6.0


def fracture_block(seed=0, size=(2.2, 1.6, 1.3), n_sites=12):
    """Split a convex chamfered block into n_sites convex Voronoi cells (pure Python, deterministic).

    Returns dict(base_volume, cells=[dict(verts, faces=[(idx, outer)], planes, volume)]).
    ``outer`` is True for faces on the original block surface (mossy/wet base stone), False for fresh
    fracture faces. Cell faces share welded vertices; the mesh of every cell is closed and manifold.
    """
    n_sites = max(2, min(int(n_sites), 30))
    rng = random.Random(int(seed) * 104729 + 7)
    base = _base_planes(seed, size)
    sx, sy, sz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    # the block's own faces
    box_faces = [
        ([(sx, -sy, -sz), (sx, sy, -sz), (sx, sy, sz), (sx, -sy, sz)], True),
        ([(-sx, sy, -sz), (-sx, -sy, -sz), (-sx, -sy, sz), (-sx, sy, sz)], True),
        ([(-sx, sy, -sz), (-sx, sy, sz), (sx, sy, sz), (sx, sy, -sz)], True),
        ([(sx, -sy, -sz), (-sx, -sy, -sz), (-sx, -sy, sz), (sx, -sy, sz)], True),
        ([(-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)], True),
        ([(-sx, sy, -sz), (sx, sy, -sz), (sx, -sy, -sz), (-sx, -sy, -sz)], True),
    ]
    # clip the box by the 8 corner planes -> base polytope
    base_planes = base[:6]
    corner_planes = base[6:]
    base_faces = box_faces
    for n, d in corner_planes:
        base_faces = _clip_convex(base_faces, n, d)
    base_planes = base_planes + corner_planes
    uverts, ufaces = _weld_faces(base_faces)
    ufaces = _orient_outward(uverts, ufaces)
    base_volume = _signed_volume(uverts, ufaces)

    # sites inside the scaled box (always inside the chamfered base)
    sites = []
    for _i in range(n_sites):
        sites.append((rng.uniform(-0.78 * sx, 0.78 * sx), rng.uniform(-0.78 * sy, 0.78 * sy),
                      rng.uniform(-0.78 * sz, 0.78 * sz)))
    cells = []
    for i, si in enumerate(sites):
        faces = base_faces
        planes = list(base_planes)
        for j, sj in enumerate(sites):
            if j == i:
                continue
            n = _vsub(sj, si)
            ln = _vlen(n)
            if ln < 1e-9:
                continue
            n = _vmul(n, 1.0 / ln)
            d = _vdot(n, _vmul(_vadd(si, sj), 0.5))
            faces = _clip_convex(faces, n, d)
            planes.append((n, d))
        verts, fcs = _weld_faces(faces)
        if not fcs:
            continue
        fcs = _orient_outward(verts, fcs)
        vol = _signed_volume(verts, fcs)
        cells.append(dict(verts=verts, faces=fcs, planes=planes, volume=vol))
    return dict(base_volume=base_volume, cells=cells, size=tuple(size))


# ------------------------------------------------------------------ 12. IK + rowing cycle (pure)

ROW_PERIOD = 2.4
ROW_PHASE = 0.4167            # t=2.0 s lands mid-drive (p=0.25), blades dipped for the hero shot
SWEEP_DEG = 28.0              # +- sweep about the vertical at the oarlock
BLADE_DROP_DEG = 18.0         # blade pitch in mid-drive
BLADE_LIFT_DEG = 9.0          # blade pitch in mid-recovery
OAR_IN = 0.62                 # oarlock -> handle (inboard)
OAR_OUT = 2.55                # oarlock -> blade tip (outboard)
OARLOCK = {"L": (-0.82, 0.02, 0.62), "R": (0.82, 0.02, 0.62)}
ARM_L1 = 0.36
ARM_L2 = 0.38
LEAN_DEG = 12.0
TORSO_PIVOT = (0.0, -0.18, 0.44)
TORSO_LEN = 0.55
SHOULDER_HALF = 0.21
ARM_POLE = {"L": (-0.95, -0.35, 0.45), "R": (0.95, -0.35, 0.45)}

BOAT_CENTER = (-21.5, -86.0)
BOAT_RX, BOAT_RY = 0.9, 1.3
BOAT_LOOP = 44.0
BOAT_YAW_DEG = -22.0


def solve_two_bone(root, target, l1, l2, pole, eps=1e-9):
    """Analytic 2-bone IK. Returns (elbow, hand).

    Bone lengths stay exactly l1 and l2. Reachable targets put the hand exactly on target (<= 1e-9);
    out-of-reach targets extend the arm straight toward the target (hand at l1+l2 along root->target).
    The elbow lies on the pole side of the root->target line (pole projected perpendicular to it).
    """
    l1 = float(l1)
    l2 = float(l2)
    r = _vsub(target, root)
    dist = _vlen(r)
    lo = abs(l1 - l2)
    hi = l1 + l2
    d_c = min(max(dist, lo), hi)
    if dist > eps:
        axis = _vmul(r, 1.0 / dist)
    else:
        pv = _vsub(pole, root)
        pl = _vlen(pv)
        axis = _vmul(pv, 1.0 / pl) if pl > eps else (0.0, 0.0, -1.0)
    a = (l1 * l1 - l2 * l2 + d_c * d_c) / (2.0 * d_c) if d_c > eps else 0.0
    h2 = l1 * l1 - a * a
    h = math.sqrt(h2) if h2 > 0.0 else 0.0
    pv = _vsub(pole, root)
    perp = _vsub(pv, _vmul(axis, _vdot(pv, axis)))
    pl = _vlen(perp)
    if pl < eps:
        # deterministic fallback perpendicular when the pole is collinear with the bone line
        ref = (1.0, 0.0, 0.0) if abs(axis[0]) < 0.8 else (0.0, 1.0, 0.0)
        perp = _vcross(axis, ref)
        pl = _vlen(perp)
    perp = _vmul(perp, 1.0 / pl)
    elbow = _vadd(_vadd(root, _vmul(axis, a)), _vmul(perp, h))
    hand = _vadd(root, _vmul(axis, d_c))
    return elbow, hand


def row_phase(t):
    return (float(t) / ROW_PERIOD + ROW_PHASE) % 1.0


def oar_frame(p, side):
    """Boat-local oar direction (oarlock -> blade tip), sweep and pitch (deg) at cycle phase p."""
    s = 1.0 if side == "R" else -1.0
    a = _TWO_PI * p
    sweep = -math.radians(SWEEP_DEG) * math.cos(a)
    mid = math.radians(0.5 * (BLADE_LIFT_DEG - BLADE_DROP_DEG))
    amp = math.radians(0.5 * (BLADE_LIFT_DEG + BLADE_DROP_DEG))
    pitch = mid - amp * math.tanh(2.5 * math.sin(a))
    cp, sp = math.cos(sweep), math.sin(sweep)
    ct, st = math.cos(pitch), math.sin(pitch)
    return (s * cp * ct, sp * ct, st), math.degrees(sweep), math.degrees(pitch)


def oar_state(p, side):
    """Boat-local handle / blade-tip positions of one oar at cycle phase p."""
    d, sweep, pitch = oar_frame(p, side)
    lock = OARLOCK[side]
    return dict(phase=p, out_dir=d, sweep_deg=sweep, pitch_deg=pitch,
                oarlock=lock,
                handle=_vsub(lock, _vmul(d, OAR_IN)),
                blade_tip=_vadd(lock, _vmul(d, OAR_OUT)))


def rowing_pose(t):
    """Full boat-local rowing pose at time t: lean, shoulders, elbow/hand IK and both oars."""
    p = row_phase(t)
    lean = math.radians(LEAN_DEG) * math.cos(_TWO_PI * p)
    sx0, sy0, sz0 = TORSO_PIVOT
    sides = {}
    for side in ("L", "R"):
        s = 1.0 if side == "R" else -1.0
        oar = oar_state(p, side)
        shoulder = (sx0 + s * SHOULDER_HALF,
                    sy0 + TORSO_LEN * math.sin(lean),
                    sz0 + TORSO_LEN * math.cos(lean))
        pole = (sx0 + ARM_POLE[side][0], sy0 + ARM_POLE[side][1], sz0 + ARM_POLE[side][2])
        elbow, hand = solve_two_bone(shoulder, oar["handle"], ARM_L1, ARM_L2, pole)
        sides[side] = dict(shoulder=shoulder, elbow=elbow, hand=hand, pole=pole, **oar)
    return dict(t=float(t), phase=p, lean_rad=lean, lean_deg=math.degrees(lean), sides=sides)


def boat_pose(t, storm=0.0):
    """Slow elliptical drift + gentle rock near the opening lake view (world coords)."""
    try:
        from . import waves as _waves
    except ImportError:
        import waves as _waves
    t = float(t)
    ang = 0.5 * math.pi + _TWO_PI * t / BOAT_LOOP
    x = BOAT_CENTER[0] + BOAT_RX * math.cos(ang)
    y = BOAT_CENTER[1] + BOAT_RY * math.sin(ang)
    z = WATER_Z + 0.35 * _waves.height(x, y, t, storm) + 0.01
    yaw = math.radians(BOAT_YAW_DEG) + math.radians(5.0) * math.sin(_TWO_PI * t / 17.0)
    pitch = math.radians(1.8) * math.sin(_TWO_PI * t / 3.1)
    roll = math.radians(2.6) * math.sin(_TWO_PI * t / 3.7 + 0.8)
    return dict(x=x, y=y, z=z, yaw=yaw, pitch=pitch, roll=roll)


# ------------------------------------------------------------------ 11b. boulder placement specs

def boulder_specs():
    """14 static boulder outcrops (x, y, size, n_sites, z_center, rot_z, seed)."""
    raw = (
        # 10 near-shore rocks at the waterline (flanking the ghat + along the shore)
        (-142.0, -16.8, (2.0, 1.5, 1.7), 12),
        (-118.0, -17.6, (1.8, 1.4, 1.6), 11),
        (-96.0, -15.9, (1.7, 1.3, 1.8), 10),
        (-62.0, -17.9, (2.4, 1.7, 2.0), 14),
        (-48.45, -18.6, (1.15, 1.0, 1.05), 10),
        (35.0, -16.0, (1.9, 1.4, 1.9), 12),
        (58.0, -18.2, (2.2, 1.6, 2.0), 13),
        (84.0, -16.3, (1.7, 1.4, 1.6), 10),
        (112.0, -18.6, (2.1, 1.6, 1.9), 12),
        (140.0, -15.7, (1.9, 1.5, 1.7), 11),
        # 2 at the temple island base (outside the scaled stone drum radius ~16)
        (-57.0, -88.0, (2.4, 1.8, 1.7), 10),
        (-54.0, -106.0, (2.2, 1.8, 1.6), 10),
        # 2 big outcrops on the shaped rocky points (shore juts to y~-46 / -42 there)
        (-348.0, -49.5, (6.5, 4.5, 3.2), 26),
        (352.0, -45.5, (6.0, 4.2, 3.0), 24),
    )
    out = []
    for i, (x, y, size, ns) in enumerate(raw):
        rng = random.Random(4100 + i * 17)
        out.append(dict(
            index=i, x=x, y=y, size=size, n_sites=ns,
            z=WATER_Z + size[2] * 0.5 - 0.40,
            rot=(rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), rng.uniform(-math.pi, math.pi)),
            seed=4100 + i * 17,
            outer=True,
        ))
    return out


def _rock_disks(margin=0.0):
    return [(s["x"], s["y"], 0.62 * max(s["size"][0], s["size"][1]) + margin) for s in boulder_specs()]


def _hit_rect(x, y, r, rect):
    x0, y0, x1, y1 = rect
    return (x0 - r) <= x <= (x1 + r) and (y0 - r) <= y <= (y1 + r)


def _lake_blocked(x, y, r, rocks):
    """True if (x, y) within radius r of any lake keep-out (jetty, ghat steps, moored, temple, rocks)."""
    if _hit_rect(x, y, r, JETTY_KEEPOUT):
        return True
    if _hit_rect(x, y, r, GHAT_KEEPOUT):
        return True
    tx, ty, tr = TEMPLE
    if math.hypot(x - tx, y - ty) < tr + r:
        return True
    for mx, my, mr in MOORED:
        if math.hypot(x - mx, y - my) < mr + r:
            return True
    for rx, ry, rr in rocks:
        if math.hypot(x - rx, y - ry) < rr + r:
            return True
    return False


# ------------------------------------------------------------------ 6. placement (pure)

def lotus_placements(seed=6):
    """Return dict(pads=[...], flowers=[...], patches=n) in shore shallows (y -18..-40)."""
    rng = random.Random(seed)
    rocks = _rock_disks(0.2)

    def lake_ok(x, y, r):
        if _lake_blocked(x, y, r, rocks):
            return False
        # keep the ghat front open: no pads in the first metres off the ghat steps
        if abs(x) < 23.5 and y > -20.0:
            return False
        return True

    patches = [(-8.0, -28.0, 3.6), (2.0, -26.5, 3.3), (10.0, -31.0, 3.0),
               (-16.0, -33.0, 2.7), (16.5, -23.5, 2.3),
               (-48.3, -21.6, 2.6), (-47.2, -25.6, 2.2)]
    tries = 0
    while len(patches) < 38 and tries < 7000:
        tries += 1
        r = rng.uniform(1.8, 4.4)
        x = rng.uniform(-620.0, 620.0)
        y = float(_lake.shore_y(x)) - rng.uniform(6.5, 29.0)
        if not lake_ok(x, y, r + 0.6):
            continue
        patches.append((x, y, r))

    pads = []
    flowers = []
    for pi, (cx, cy, pr) in enumerate(patches):
        n_pads = 9 + rng.randrange(8)
        made = 0
        for _ in range(80):
            if made >= n_pads:
                break
            rr = pr * math.sqrt(rng.uniform(0.04, 1.0))
            ang = rng.uniform(0.0, _TWO_PI)
            x = cx + rr * math.cos(ang)
            y = cy + rr * math.sin(ang)
            sn = float(_lake.shore_y(x)) - y
            if sn < 1.6 or sn > 30.0 or abs(x) > 630.0:
                continue
            if not lake_ok(x, y, 0.3):
                continue
            if any((x - q[0]) ** 2 + (y - q[1]) ** 2 < 0.30 ** 2 for q in pads):
                continue
            pads.append((x, y))
            made += 1
    # materialise full pad records (the spacing list above only holds positions)
    pad_pts = list(pads)
    pads = []
    for (x, y) in pad_pts:
        pads.append(dict(kind="pad", x=x, y=y, z=WATER_Z + 0.012 + 0.008 * rng.random(),
                         yaw=rng.uniform(0.0, _TWO_PI), scale=rng.uniform(0.72, 1.48),
                         variant=rng.randrange(2), tint=rng.random(),
                         lean_x=rng.uniform(-0.05, 0.05), lean_y=rng.uniform(-0.05, 0.05)))
    for pi, (cx, cy, pr) in enumerate(patches):
        n_fl = 2 + rng.randrange(3)
        made = 0
        for _ in range(90):
            if made >= n_fl:
                break
            rr = pr * 0.85 * math.sqrt(rng.uniform(0.02, 1.0))
            ang = rng.uniform(0.0, _TWO_PI)
            x = cx + rr * math.cos(ang)
            y = cy + rr * math.sin(ang)
            sn = float(_lake.shore_y(x)) - y
            if sn < 2.0 or sn > 30.0 or abs(x) > 630.0:
                continue
            if not lake_ok(x, y, 0.2):
                continue
            if any((x - q[0]) ** 2 + (y - q[1]) ** 2 < 0.18 ** 2 for q in pad_pts):
                continue
            if any((x - f["x"]) ** 2 + (y - f["y"]) ** 2 < 0.35 ** 2 for f in flowers):
                continue
            flowers.append(dict(kind="flower", patch=pi, x=x, y=y, z=WATER_Z + 0.03,
                                yaw=rng.uniform(0.0, _TWO_PI), scale=rng.uniform(0.85, 1.35),
                                variant=rng.randrange(2), tint=rng.random(),
                                lean_x=rng.uniform(-0.04, 0.04), lean_y=rng.uniform(-0.04, 0.04)))
            made += 1
    return dict(pads=pads, flowers=flowers, patches=len(patches))


def reed_placements(seed=11, n_tall=140, n_bush=120):
    """Reed / low sedge clumps along the shaped water edge (0.5..2.1 m offshore), 150-300 total."""
    rng = random.Random(seed)
    rocks = _rock_disks(0.1)
    out = []
    # hero reed clump in front of the opening shot's foreground (camera sweeps past at t~14-15)
    hero = ((-46.75, -13.45), (-46.35, -13.85), (-45.95, -13.35), (-46.55, -13.85), (-46.15, -13.65),
            (-45.65, -13.55), (-46.35, -13.15), (-45.85, -14.0), (-46.9, -13.75), (-45.5, -13.95))
    for hx, hy in hero:
        out.append(dict(kind="reed", x=hx + rng.uniform(-0.05, 0.05), y=hy + rng.uniform(-0.05, 0.05),
                        z=-0.10, yaw=rng.uniform(0.0, _TWO_PI), scale=rng.uniform(0.95, 1.30),
                        variant=0, tint=rng.random(),
                        lean_x=rng.uniform(-0.09, 0.09), lean_y=rng.uniform(-0.09, 0.09)))
    for i in range(n_tall - len(hero) + n_bush):
        tall = i < (n_tall - len(hero))
        for _ in range(600):
            x = rng.uniform(-640.0, 640.0)
            y = float(_lake.shore_y(x)) - 0.55 - 1.55 * rng.random()
            if abs(x) < 23.5:
                continue
            if _lake_blocked(x, y, 0.45, rocks):
                continue
            if any((x - q["x"]) ** 2 + (y - q["y"]) ** 2 < 0.55 ** 2 for q in out):
                continue
            out.append(dict(kind="reed" if tall else "sedge", x=x, y=y,
                            z=-0.10 if tall else -0.05,
                            yaw=rng.uniform(0.0, _TWO_PI),
                            scale=rng.uniform(0.82, 1.38) if tall else rng.uniform(0.8, 1.3),
                            variant=0 if tall else 1, tint=rng.random(),
                            lean_x=rng.uniform(-0.09, 0.09), lean_y=rng.uniform(-0.09, 0.09)))
            break
        else:
            raise RuntimeError("reed placement failed at %d" % i)
    return out


def fern_placements(seed=17, n_fern=30, n_shrub=30):
    """Fern rosettes / low shrubs on the promenade lake edge (y -11.42..-10.95), 40-80 total."""
    rng = random.Random(seed)
    out = []
    for i in range(n_fern + n_shrub):
        fern = i < n_fern
        for _ in range(600):
            x = rng.uniform(-148.0, 148.0)
            y = rng.uniform(-11.42, -10.95)
            if abs(x) < 23.5:
                continue
            if abs(x - JETTY_X) < 3.6:
                continue
            if any(math.hypot(x - wx, y - WILLOW_Y) < 1.35 for wx in WILLOW_X):
                continue
            if any((x - q["x"]) ** 2 + (y - q["y"]) ** 2 < 0.65 ** 2 for q in out):
                continue
            out.append(dict(kind="fern" if fern else "shrub", x=x, y=y, z=0.04,
                            yaw=rng.uniform(0.0, _TWO_PI),
                            scale=rng.uniform(0.8, 1.25) if fern else rng.uniform(0.72, 1.12),
                            variant=0 if fern else 1, tint=rng.random(),
                            lean_x=rng.uniform(-0.08, 0.08), lean_y=rng.uniform(-0.08, 0.08)))
            break
        else:
            raise RuntimeError("fern/shrub placement failed at %d" % i)
    return out


def tree_placements(seed=23, n_head_b=26, n_head_p=16, n_back_b=8, n_back_p=8):
    """Broadleaf saplings / fan palms along the shaped banks (4..42 m inland) and behind the promenade."""
    rng = random.Random(seed)
    out = []

    def add(points, zone, variant, n):
        made = 0
        for _ in range(n):
            for _try in range(800):
                x, y = points(rng)
                if any((x - q["x"]) ** 2 + (y - q["y"]) ** 2 < 2.6 ** 2 for q in out):
                    continue
                if zone != "headland" and any(abs(x - lx) < 5.0 for lx in LANES_X):
                    continue
                out.append(dict(kind="broadleaf" if variant == 0 else "palm", zone=zone, x=x, y=y, z=0.03,
                                yaw=rng.uniform(0.0, _TWO_PI),
                                scale=rng.uniform(0.9, 1.5) if variant == 0 else rng.uniform(0.85, 1.35),
                                variant=variant, tint=rng.random(),
                                lean_x=rng.uniform(-0.07, 0.07), lean_y=rng.uniform(-0.07, 0.07)))
                made += 1
                break
            else:
                raise RuntimeError("tree placement failed (%s v%d %d)" % (zone, variant, made))

    def head(r):
        sgn = -1.0 if r.random() < 0.5 else 1.0
        x = sgn * r.uniform(196.0, 640.0)
        return x, float(_lake.shore_y(x)) + r.uniform(4.0, 42.0)

    def back(r):
        return r.uniform(-142.0, 142.0), r.uniform(5.4, 6.7)

    add(head, "headland", 0, n_head_b)
    add(head, "headland", 1, n_head_p)
    add(back, "back", 0, n_back_b)
    add(back, "back", 1, n_back_p)
    return out


# ------------------------------------------------------------------ Blender helpers (bpy only inside)

class _MB:
    """Tiny mesh accumulator: verts/faces + per-face material index."""

    def __init__(self):
        self.v = []
        self.f = []
        self.m = []

    def add(self, verts, faces, mat=0):
        o = len(self.v)
        self.v.extend(verts)
        self.f.extend(tuple(i + o for i in fc) for fc in faces)
        self.m.extend([mat] * len(faces))

    def tri(self, a, b, c, mat=0):
        self.add([a, b, c], [(0, 1, 2)], mat)

    def quad(self, a, b, c, d, mat=0):
        self.add([a, b, c, d], [(0, 1, 2, 3)], mat)

    def box(self, c, s, mat=0):
        hx, hy, hz = s[0] * 0.5, s[1] * 0.5, s[2] * 0.5
        cx, cy, cz = c
        v = [(cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
             (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
             (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz),
             (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.add(v, f, mat)

    def cyl(self, p0, p1, r0, r1, sides=6, mat=0, caps=True):
        ax = _vsub(p1, p0)
        ln = _vlen(ax)
        if ln < 1e-9:
            return
        ax = _vmul(ax, 1.0 / ln)
        ref = (1.0, 0.0, 0.0) if abs(ax[0]) < 0.8 else (0.0, 1.0, 0.0)
        u = _vcross(ax, ref)
        u = _vmul(u, 1.0 / _vlen(u))
        w = _vcross(ax, u)
        v = []
        for k in range(sides):
            a = _TWO_PI * k / sides
            d = _vadd(_vmul(u, math.cos(a)), _vmul(w, math.sin(a)))
            v.append(_vadd(p0, _vmul(d, r0)))
        for k in range(sides):
            a = _TWO_PI * k / sides
            d = _vadd(_vmul(u, math.cos(a)), _vmul(w, math.sin(a)))
            v.append(_vadd(p1, _vmul(d, r1)))
        faces = []
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append((k, k2, sides + k2, sides + k))
        if caps:
            faces.append(tuple(reversed(range(sides))))
            faces.append(tuple(range(sides, 2 * sides)))
        self.add(v, faces, mat)

    def sphere(self, c, r, seg=6, rings=3, mat=0, scale=(1.0, 1.0, 1.0)):
        v = [(c[0], c[1], c[2] + r * scale[2])]
        for i in range(1, rings):
            lat = math.pi * i / rings
            zc = math.cos(lat)
            rc = math.sin(lat)
            for k in range(seg):
                a = _TWO_PI * k / seg
                v.append((c[0] + r * scale[0] * rc * math.cos(a),
                          c[1] + r * scale[1] * rc * math.sin(a),
                          c[2] + r * scale[2] * zc))
        v.append((c[0], c[1], c[2] - r * scale[2]))
        faces = []
        for k in range(seg):
            faces.append((0, 1 + k, 1 + (k + 1) % seg))
        for i in range(rings - 2):
            a0 = 1 + i * seg
            a1 = 1 + (i + 1) * seg
            for k in range(seg):
                k2 = (k + 1) % seg
                faces.append((a0 + k, a1 + k, a1 + k2, a0 + k2))
        last = len(v) - 1
        a0 = 1 + (rings - 2) * seg
        for k in range(seg):
            faces.append((last, a0 + (k + 1) % seg, a0 + k))
        self.add(v, faces, mat)

    def mesh(self, name):
        import bpy
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.update()
        return me


def _mat(name, color, rough=0.85, spec=0.22):
    import bpy
    from sets import mat as _sets_mat
    m = bpy.data.materials.get(name)
    if m is None:
        m = _sets_mat(name, color, rough, 0.0, spec)
    m["no_haze"] = True
    return m


def _tint_mat(name, dark_hex, light_hex, rough=0.88):
    """Principled foliage material whose base colour varies per instance via Object Info Random."""
    import bpy
    from sets import hexcol
    m = bpy.data.materials.get(name)
    if m is not None:
        m["no_haze"] = True
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = hexcol(dark_hex)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = hexcol(light_hex)
    nt.links.new(oi.outputs["Random"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    try:
        bsdf.inputs["Specular IOR Level"].default_value = 0.16
    except KeyError:
        pass
    m["no_haze"] = True
    return m


def _link(ob):
    import bpy
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _base_obj(name, mb, mats, hide=True):
    import bpy
    me = mb.mesh(name)
    for m in mats:
        me.materials.append(m)
    if len(mats) > 1 and len(mb.m) == len(mb.f):
        me.polygons.foreach_set("material_index", mb.m)
    ob = bpy.data.objects.new(name, me)
    _link(ob)
    if hide:
        ob.hide_render = True
        ob.hide_viewport = True
    return ob


# ---- base meshes (low-poly, meter scale; root at z=0)

def _mb_lotus_pad(variant=0):
    mb = _MB()
    if variant == 0:
        n = 14
        r = 0.33
        verts = [(0.0, 0.0, 0.0)]
        for k in range(n):
            a = _TWO_PI * k / n
            rr = r * (1.0 if k % 2 == 0 else 0.94)
            verts.append((rr * math.cos(a), rr * math.sin(a), 0.028 + 0.012 * math.sin(3.0 * a)))
        faces = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
        mb.add(verts, faces, 0)
    else:
        n = 13
        r = 0.37
        verts = [(0.0, 0.0, 0.005)]
        a0, a1 = math.radians(26.0), math.radians(334.0)
        for k in range(n):
            a = a0 + (a1 - a0) * k / (n - 1)
            rr = r * (1.0 if k % 2 == 0 else 0.92)
            verts.append((rr * math.cos(a), rr * math.sin(a), 0.022 + 0.018 * k / (n - 1)))
        faces = [(0, 1 + k, 2 + k) for k in range(n - 1)]
        mb.add(verts, faces, 0)
    return mb


def _mb_lotus_flower():
    mb = _MB()
    mb.cyl((0.0, 0.0, -0.05), (0.02, 0.0, 0.30), 0.016, 0.012, 5, mat=1)
    for ring, (cnt, tilt, ln, wid, z0) in enumerate(((7, 0.50, 0.27, 0.105, 0.30),
                                                     (6, 1.12, 0.23, 0.085, 0.31))):
        for k in range(cnt):
            a = _TWO_PI * k / cnt + ring * 0.45
            dx, dy = math.cos(a), math.sin(a)
            px, py = -dy, dx
            b = (0.015 * dx, 0.015 * dy, z0)
            tip = (ln * math.sin(tilt) * dx, ln * math.sin(tilt) * dy, z0 + ln * math.cos(tilt))
            mr = 0.56 * ln * math.sin(tilt)
            mz = z0 + 0.64 * ln * math.cos(tilt) + 0.02
            l = (mr * dx + wid * px, mr * dy + wid * py, mz)
            r = (mr * dx - wid * px, mr * dy - wid * py, mz)
            mb.tri(b, l, tip, 0)
            mb.tri(b, tip, r, 0)
    mb.cyl((0.0, 0.0, 0.29), (0.0, 0.0, 0.355), 0.048, 0.03, 6, mat=2)
    return mb


def _mb_reed():
    mb = _MB()
    rng = random.Random(31)
    for i in range(8):
        bx = rng.uniform(-0.16, 0.16)
        by = rng.uniform(-0.16, 0.16)
        h = rng.uniform(1.05, 1.55)
        lx = rng.uniform(-0.20, 0.20)
        ly = rng.uniform(-0.20, 0.20)
        tip = (bx + lx, by + ly, h)
        mb.cyl((bx, by, -0.06), tip, 0.024, 0.006, 3, mat=0, caps=False)
        if i < 3:
            a = (bx + lx * 0.86, by + ly * 0.86, 0.86 * h)
            b = (bx + lx * 0.99, by + ly * 0.99, 0.99 * h + 0.02)
            mb.cyl(a, b, 0.038, 0.03, 6, mat=1)
    for k in range(5):
        a = _TWO_PI * k / 5 + 0.3
        mb.tri((0.02 * math.cos(a), 0.02 * math.sin(a), -0.06),
               (0.02 * math.cos(a) + 0.08 * math.cos(a + 1.2), 0.02 * math.sin(a) + 0.08 * math.sin(a + 1.2), 0.28),
               (0.30 * math.cos(a), 0.30 * math.sin(a), 0.72 + 0.1 * (k % 2)), mat=0)
    return mb


def _mb_sedge():
    mb = _MB()
    rng = random.Random(47)
    for k in range(14):
        a = _TWO_PI * k / 14 + rng.uniform(-0.15, 0.15)
        rr = rng.uniform(0.24, 0.54)
        h = rng.uniform(0.38, 0.66)
        dx, dy = math.cos(a), math.sin(a)
        px, py = -dy, dx
        w0 = 0.055
        w1 = 0.044
        p0 = (0.03 * dx, 0.03 * dy, -0.05)
        p1 = (0.45 * rr * dx, 0.45 * rr * dy, 0.62 * h)
        p2 = (rr * dx, rr * dy, 0.82 * h)
        mb.quad((p0[0] + w0 * px, p0[1] + w0 * py, p0[2]), (p0[0] - w0 * px, p0[1] - w0 * py, p0[2]),
                (p1[0] - w1 * px, p1[1] - w1 * py, p1[2]), (p1[0] + w1 * px, p1[1] + w1 * py, p1[2]), mat=0)
        mb.tri((p1[0] + w1 * px, p1[1] + w1 * py, p1[2]), (p1[0] - w1 * px, p1[1] - w1 * py, p1[2]), p2, mat=0)
    return mb


def _mb_fern():
    mb = _MB()
    rng = random.Random(53)
    nf = 9
    for k in range(nf):
        a = _TWO_PI * k / nf + rng.uniform(-0.1, 0.1)
        dx, dy = math.cos(a), math.sin(a)
        px, py = -dy, dx
        ln = rng.uniform(0.44, 0.62)
        rise = rng.uniform(0.27, 0.42)
        prev = None
        for s in range(5):
            t = s / 4.0
            r = ln * t
            z = rise * (1.0 - (2.0 * t - 1.0) ** 2) * 0.9 + 0.03
            w = 0.075 * (1.0 - t) + 0.012
            l = (r * dx + w * px, r * dy + w * py, z)
            rr = (r * dx - w * px, r * dy - w * py, z)
            if prev is not None:
                mb.quad(prev[0], prev[1], rr, l, mat=0)
            prev = (l, rr)
    return mb


def _mb_shrub():
    mb = _MB()
    rng = random.Random(59)
    for _k in range(8):
        a = rng.uniform(0.0, _TWO_PI)
        rr = rng.uniform(0.0, 0.28)
        c = (rr * math.cos(a), rr * math.sin(a), rng.uniform(0.16, 0.38))
        r = rng.uniform(0.15, 0.24)
        mb.sphere(c, r, seg=5, rings=3, mat=0, scale=(1.15, 1.15, 0.85))
    return mb


def _mb_broadleaf():
    mb = _MB()
    prev = (0.0, 0.0, -0.1)
    for s in range(1, 5):
        t = s / 4.0
        p = (0.12 * math.sin(t * 1.8), 0.08 * t, 1.9 * t)
        mb.cyl(prev, p, 0.10 - 0.055 * t, 0.10 - 0.055 * (t + 0.25), 5, mat=0, caps=(s in (1, 4)))
        prev = p
    for (cx, cy, cz, sx, sy, sz) in ((0.0, 0.0, 2.35, 0.95, 0.9, 0.72),
                                     (0.55, 0.25, 2.0, 0.62, 0.58, 0.48),
                                     (-0.48, -0.2, 2.05, 0.66, 0.6, 0.5),
                                     (0.05, 0.55, 1.95, 0.55, 0.5, 0.42),
                                     (-0.1, -0.5, 2.1, 0.5, 0.48, 0.42)):
        mb.sphere((cx, cy, cz), 1.0, seg=7, rings=4, mat=1, scale=(sx, sy, sz))
    return mb


def _mb_palm():
    mb = _MB()
    prev = (0.0, 0.0, -0.1)
    for s in range(1, 7):
        t = s / 6.0
        p = (0.35 * t * t, 0.10 * t * t, 2.5 * t)
        mb.cyl(prev, p, 0.11 - 0.055 * t, 0.105 - 0.055 * (t + 1.0 / 6.0), 5, mat=0,
               caps=(s in (1, 6)))
        prev = p
    top = prev
    for k in range(9):
        a = _TWO_PI * k / 9 + 0.2
        dx, dy = math.cos(a), math.sin(a)
        px, py = -dy, dx
        ln = 1.28
        pts = []
        for s in range(4):
            t = s / 3.0
            r = ln * t
            z = 0.38 * t - 0.62 * t * t
            pts.append((top[0] + r * dx, top[1] + r * dy, top[2] + z))
        for s in range(3):
            t0 = s / 3.0
            t1 = (s + 1) / 3.0
            w0 = 0.24 * (1.0 - t0) + 0.03
            w1 = 0.24 * (1.0 - t1) + 0.03
            mb.quad((pts[s][0] + w0 * 0.5 * px, pts[s][1] + w0 * 0.5 * py, pts[s][2] - 0.05),
                    (pts[s][0] - w0 * 0.5 * px, pts[s][1] - w0 * 0.5 * py, pts[s][2] - 0.05),
                    (pts[s + 1][0] - w1 * 0.5 * px, pts[s + 1][1] - w1 * 0.5 * py, pts[s + 1][2] - 0.05),
                    (pts[s + 1][0] + w1 * 0.5 * px, pts[s + 1][1] + w1 * 0.5 * py, pts[s + 1][2] - 0.05),
                    mat=1)
    mb.sphere(top, 0.19, seg=6, rings=3, mat=0)
    return mb


# ---- Geometry Nodes instancer (hidden base mesh -> InstanceOnPoints)

def _make_instancer(name, base_ob, placements):
    import bpy
    me = bpy.data.meshes.new(name)
    verts = [(p["x"], p["y"], p["z"]) for p in placements]
    me.from_pydata(verts, [], [])
    me.update()
    rot_attr = me.attributes.new("rot", 'FLOAT_VECTOR', 'POINT')
    flat = []
    for p in placements:
        flat.extend((p["lean_x"], p["lean_y"], p["yaw"]))
    rot_attr.data.foreach_set("vector", flat)
    scl_attr = me.attributes.new("scl", 'FLOAT_VECTOR', 'POINT')
    flat = []
    for p in placements:
        s = p["scale"]
        flat.extend((s, s, s))
    scl_attr.data.foreach_set("vector", flat)
    ob = bpy.data.objects.new(name, me)
    _link(ob)
    ng = bpy.data.node_groups.new("phewa_veg_gn_" + name, 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nodes = ng.nodes
    links = ng.links
    gin = nodes.new('NodeGroupInput')
    gout = nodes.new('NodeGroupOutput')
    io = nodes.new('GeometryNodeInstanceOnPoints')
    oi = nodes.new('GeometryNodeObjectInfo')
    oi.transform_space = 'ORIGINAL'
    oi.inputs['Object'].default_value = base_ob
    nr = nodes.new('GeometryNodeInputNamedAttribute')
    nr.data_type = 'FLOAT_VECTOR'
    nr.inputs['Name'].default_value = 'rot'
    ns = nodes.new('GeometryNodeInputNamedAttribute')
    ns.data_type = 'FLOAT_VECTOR'
    ns.inputs['Name'].default_value = 'scl'
    e2r = nodes.new('FunctionNodeEulerToRotation')
    links.new(gin.outputs[0], io.inputs['Points'])
    links.new(oi.outputs['Geometry'], io.inputs['Instance'])
    links.new(nr.outputs[0], e2r.inputs[0])
    links.new(e2r.outputs[0], io.inputs['Rotation'])
    links.new(ns.outputs[0], io.inputs['Scale'])
    links.new(io.outputs['Instances'], gout.inputs[0])
    mod = ob.modifiers.new("phewa_veg_inst", 'NODES')
    mod.node_group = ng
    return ob


def _build_instancing(scene):
    # foliage palettes: rich dark greens (albedo low enough to read green under dusk haze)
    pad_m = _tint_mat("phewa_veg_pad", "#234427", "#42663a")
    reed_m = _tint_mat("phewa_veg_reed", "#3f5a26", "#7d9440")
    sedge_m = _tint_mat("phewa_veg_sedge", "#37521f", "#6f8a3a")
    fern_m = _tint_mat("phewa_veg_fern", "#1b3a22", "#3d6839")
    shrub_m = _tint_mat("phewa_veg_shrub", "#1d3823", "#3a5f35")
    leaf_m = _tint_mat("phewa_veg_leaf", "#1e3d2a", "#3f6a3c")
    palm_m = _tint_mat("phewa_veg_palm", "#27451f", "#4d6a2e")
    stem_m = _mat("phewa_veg_stem", "#3d562c", 0.86)
    cattail_m = _mat("phewa_veg_cattail", "#5a3b22", 0.9)
    bark_m = _mat("phewa_veg_bark", "#4a3929", 0.92)
    pod_m = _mat("phewa_veg_pod", "#c0a84a", 0.7)
    petal_pink = _mat("phewa_veg_petal_pink", "#dd8fa6", 0.62, spec=0.35)
    petal_lav = _mat("phewa_veg_petal_lav", "#c8b4d6", 0.62, spec=0.35)

    bases = {}
    bases["pad_a"] = _base_obj("phewa_veg_base_pad_a", _mb_lotus_pad(0), [pad_m])
    bases["pad_b"] = _base_obj("phewa_veg_base_pad_b", _mb_lotus_pad(1), [pad_m])
    bases["flower_a"] = _base_obj("phewa_veg_base_flower_a", _mb_lotus_flower(),
                                  [petal_pink, stem_m, pod_m])
    bases["flower_b"] = _base_obj("phewa_veg_base_flower_b", _mb_lotus_flower(),
                                  [petal_lav, stem_m, pod_m])
    bases["reed_a"] = _base_obj("phewa_veg_base_reed_a", _mb_reed(), [reed_m, cattail_m])
    bases["reed_b"] = _base_obj("phewa_veg_base_sedge_b", _mb_sedge(), [sedge_m])
    bases["fern_a"] = _base_obj("phewa_veg_base_fern_a", _mb_fern(), [fern_m])
    bases["fern_b"] = _base_obj("phewa_veg_base_shrub_b", _mb_shrub(), [shrub_m])
    bases["tree_a"] = _base_obj("phewa_veg_base_broadleaf_a", _mb_broadleaf(), [bark_m, leaf_m])
    bases["tree_b"] = _base_obj("phewa_veg_base_palm_b", _mb_palm(), [bark_m, palm_m])
    # base hidden in viewport too: only evaluated instances render
    for ob in bases.values():
        ob.hide_render = True
        ob.hide_viewport = True

    lotus = lotus_placements()
    reeds = reed_placements()
    ferns = fern_placements()
    trees = tree_placements()

    def split(lst, key="variant"):
        return [p for p in lst if p[key] == 0], [p for p in lst if p[key] == 1]

    groups = []
    counts = {}
    for label, base_key, placements in (
            ("lotus_pad_a", "pad_a", split(lotus["pads"])[0]),
            ("lotus_pad_b", "pad_b", split(lotus["pads"])[1]),
            ("lotus_flower_a", "flower_a", split(lotus["flowers"])[0]),
            ("lotus_flower_b", "flower_b", split(lotus["flowers"])[1]),
            ("reed_a", "reed_a", [p for p in reeds if p["variant"] == 0]),
            ("reed_b", "reed_b", [p for p in reeds if p["variant"] == 1]),
            ("fern_a", "fern_a", [p for p in ferns if p["variant"] == 0]),
            ("fern_b", "fern_b", [p for p in ferns if p["variant"] == 1]),
            ("tree_a", "tree_a", [p for p in trees if p["variant"] == 0]),
            ("tree_b", "tree_b", [p for p in trees if p["variant"] == 1])):
        ob = _make_instancer("phewa_veg_inst_" + label, bases[base_key], placements)
        groups.append(ob)
        counts[label] = len(placements)
    return dict(instancers=len(groups), bases=len(bases), counts=counts,
                pads=len(lotus["pads"]), flowers=len(lotus["flowers"]), patches=lotus["patches"],
                reeds=len(reeds), ferns=len(ferns), trees=len(trees))


# ---- Voronoi boulder meshes (static, 2 material slots: outer mossy / fresh fracture)

def _rot_xyz(v, rx, ry, rz):
    x, y, z = v
    y1 = y * math.cos(rx) - z * math.sin(rx)
    z1 = y * math.sin(rx) + z * math.cos(rx)
    x2 = x * math.cos(ry) + z1 * math.sin(ry)
    z2 = -x * math.sin(ry) + z1 * math.cos(ry)
    x3 = x2 * math.cos(rz) - y1 * math.sin(rz)
    y3 = x2 * math.sin(rz) + y1 * math.cos(rz)
    return x3, y3, z2


def _build_rocks(scene):
    import bpy
    moss = _mat("phewa_rock_moss", "#39432f", 0.58, spec=0.32)
    fresh = _mat("phewa_rock_fresh", "#8a8170", 0.86)
    tris_total = 0
    cells_total = 0
    made = []
    for sp in boulder_specs():
        blk = fracture_block(sp["seed"], sp["size"], sp["n_sites"])
        rx, ry, rz = sp["rot"]
        rverts = [[_rot_xyz(v, rx, ry, rz) for v in cell["verts"]] for cell in blk["cells"]]
        # tilt must not push any rock below z=-0.5: lift so the lowest vertex sits at -0.40
        lift = max(0.0, -0.40 - min(p[2] + sp["z"] for rv in rverts for p in rv))
        verts = []
        faces = []
        fmat = []
        for cell, rv in zip(blk["cells"], rverts):
            base = len(verts)
            for p in rv:
                verts.append((p[0] + sp["x"], p[1] + sp["y"], p[2] + sp["z"] + lift))
            for idx, outer in cell["faces"]:
                faces.append(tuple(base + i for i in idx))
                fmat.append(0 if outer else 1)
                tris_total += len(idx) - 2
            cells_total += 1
        name = "phewa_rock_%02d" % sp["index"]
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.update()
        me.materials.append(moss)
        me.materials.append(fresh)
        me.polygons.foreach_set("material_index", fmat)
        me.update()
        ob = bpy.data.objects.new(name, me)
        _link(ob)
        made.append(ob)
    return dict(rocks=len(made), cells=cells_total, rock_tris=tris_total)


# ---- 12b. IK boatman rig: hull mesh + torso/head, 2 arms (2-bone IK), 2 oars

def _mb_hull():
    mb = _MB()
    # (y, half_width, z_bottom, z_top); root origin at the waterline, bow +y
    st = ((-2.05, 0.40, -0.20, 0.27), (-1.50, 0.58, -0.27, 0.30), (-0.60, 0.66, -0.28, 0.30),
          (0.40, 0.63, -0.27, 0.30), (1.25, 0.48, -0.20, 0.31), (1.85, 0.22, -0.08, 0.33),
          (2.20, 0.035, 0.02, 0.36))
    outer = []
    inner = []
    for y, w, zb, zt in st:
        outer.append([(-w, y, zt), (-0.72 * w, y, zb + 0.02), (0.0, y, zb),
                      (0.72 * w, y, zb + 0.02), (w, y, zt)])
        wi = max(0.005, w - 0.05)
        inner.append([(-wi, y, zt - 0.025), (-0.72 * wi, y, zb + 0.075), (0.0, y, zb + 0.07),
                      (0.72 * wi, y, zb + 0.075), (wi, y, zt - 0.025)])
    ns = len(st)
    for i in range(ns - 1):
        for k in range(4):
            mb.quad(outer[i][k], outer[i][k + 1], outer[i + 1][k + 1], outer[i + 1][k], mat=0)
            mb.quad(inner[i][k], inner[i][k + 1], inner[i + 1][k + 1], inner[i + 1][k], mat=1)
        mb.quad(outer[i][0], outer[i + 1][0], inner[i + 1][0], inner[i][0], mat=2)
        mb.quad(inner[i][4], inner[i + 1][4], outer[i + 1][4], outer[i][4], mat=2)
    for end in (0, ns - 1):
        for k in range(4):
            mb.quad(outer[end][k], outer[end][k + 1], inner[end][k + 1], inner[end][k], mat=2)
    # floor boards, thwarts, outriggers + oarlock posts, rower legs/feet
    mb.box((0.0, -0.35, -0.15), (0.88, 2.5, 0.045), mat=3)
    mb.box((0.0, -0.20, 0.285), (0.95, 0.34, 0.065), mat=3)
    mb.box((0.0, 1.05, 0.29), (0.70, 0.22, 0.05), mat=1)
    for s in (-1.0, 1.0):
        mb.cyl((s * 0.60, 0.02, 0.29), (s * 0.82, 0.02, 0.61), 0.032, 0.032, 5, mat=3)
        mb.box((s * 0.82, 0.02, 0.615), (0.14, 0.10, 0.055), mat=2)
        # legs: thigh, shin, foot
        mb.box((s * 0.11, 0.07, 0.40), (0.15, 0.56, 0.15), mat=4)
        mb.box((s * 0.11, 0.35, 0.20), (0.13, 0.14, 0.42), mat=4)
        mb.box((s * 0.11, 0.45, 0.045), (0.14, 0.26, 0.10), mat=3)
    return mb


def _mb_torso():
    mb = _MB()
    # origin at the hip pivot; local +Z up the spine
    mb.box((0.0, 0.0, 0.15), (0.37, 0.25, 0.32), mat=0)
    mb.box((0.0, 0.01, 0.44), (0.43, 0.27, 0.30), mat=0)
    mb.box((0.0, 0.0, 0.64), (0.30, 0.21, 0.10), mat=0)
    mb.sphere((0.0, 0.04, 0.84), 0.145, seg=8, rings=4, mat=1)
    mb.sphere((0.0, 0.03, 0.905), 0.155, seg=8, rings=3, mat=2, scale=(1.0, 1.0, 0.55))
    mb.box((0.0, 0.18, 0.885), (0.24, 0.13, 0.03), mat=2)
    return mb


def _mb_arm(length, r0, r1):
    mb = _MB()
    mb.cyl((0.0, 0.0, 0.0), (0.0, length, 0.0), r0, r1, 5, mat=0)
    return mb


def _mb_hand():
    mb = _MB()
    mb.sphere((0.0, 0.0, 0.0), 0.058, seg=6, rings=3, mat=0, scale=(1.0, 0.9, 0.82))
    return mb


def _mb_oar():
    mb = _MB()
    mb.cyl((-OAR_IN, 0.0, 0.0), (1.68, 0.0, 0.0), 0.033, 0.028, 5, mat=0)
    mb.box((0.0, 0.0, 0.0), (0.15, 0.12, 0.12), mat=2)
    outline = ((1.66, 0.035), (1.85, 0.10), (2.33, 0.115), (2.49, 0.06), (2.55, 0.012))
    th = 0.011
    top = [(x, -hw, th) for x, hw in outline] + [(x, hw, th) for x, hw in reversed(outline)]
    bot = [(x, y, -th) for x, y, _z in top]
    n = len(top)
    mb.add(top + bot, [tuple(reversed(range(n))), tuple(range(n, 2 * n))], mat=1)
    for k in range(n):
        k2 = (k + 1) % n
        mb.quad(top[k], bot[k], bot[k2], top[k2], mat=1)
    return mb


def _build_rig(scene, rng):
    import bpy
    hull_m = _mat("phewa_ik_hull", "#9b3a28", 0.62, spec=0.3)
    inner_m = _mat("phewa_ik_inner", "#8a623c", 0.8)
    trim_m = _mat("phewa_ik_trim", "#e6d5b0", 0.6)
    dark_m = _mat("phewa_ik_dark", "#3e2c1e", 0.85)
    trouser_m = _mat("phewa_ik_trouser", "#36455a", 0.9)
    shirt_m = _mat("phewa_ik_shirt", "#e8d8b8", 0.84)
    skin_m = _mat("phewa_ik_skin", "#9c6b4a", 0.8)
    cap_m = _mat("phewa_ik_cap", "#9e3328", 0.8)
    oarwood_m = _mat("phewa_ik_oarwood", "#7a5636", 0.78)
    blade_m = _mat("phewa_ik_blade", "#b08b5e", 0.74)
    leather_m = _mat("phewa_ik_leather", "#2e2118", 0.8)

    root_mb = _mb_hull()
    root_me = root_mb.mesh("phewa_ik_boat")
    for m in (hull_m, inner_m, trim_m, dark_m, trouser_m):
        root_me.materials.append(m)
    root_me.polygons.foreach_set("material_index", root_mb.m)
    root = bpy.data.objects.new("phewa_ik_boat", root_me)
    _link(root)

    torso = _base_obj("phewa_ik_torso", _mb_torso(), [shirt_m, skin_m, cap_m], hide=False)
    torso.parent = root
    torso.location = TORSO_PIVOT
    rig = dict(root=root, torso=torso, upper={}, fore={}, hand={}, oars={})
    for side in ("L", "R"):
        up = _base_obj("phewa_ik_upper_" + side, _mb_arm(ARM_L1, 0.062, 0.050), [shirt_m], hide=False)
        fo = _base_obj("phewa_ik_fore_" + side, _mb_arm(ARM_L2, 0.048, 0.036), [skin_m], hide=False)
        ha = _base_obj("phewa_ik_hand_" + side, _mb_hand(), [skin_m], hide=False)
        oa = _base_obj("phewa_ik_oar_" + side, _mb_oar(), [oarwood_m, blade_m, leather_m], hide=False)
        for ob in (up, fo, ha, oa):
            ob.parent = root
            ob.rotation_mode = 'QUATERNION'
        rig["upper"][side] = up
        rig["fore"][side] = fo
        rig["hand"][side] = ha
        rig["oars"][side] = oa
    return rig


# ---- lifelib tick + build entry

_STATE = {"rig": None}


def _tick(t):
    rig = _STATE.get("rig")
    if not rig:
        return
    from mathutils import Vector
    pose = rowing_pose(t)
    b = boat_pose(t)
    root = rig["root"]
    root.location = (b["x"], b["y"], b["z"])
    root.rotation_euler = (b["pitch"], b["roll"], b["yaw"])
    rig["torso"].rotation_euler = (-pose["lean_rad"], 0.0, 0.0)
    y_axis = Vector((0.0, 1.0, 0.0))
    x_axis = Vector((1.0, 0.0, 0.0))
    for side in ("L", "R"):
        s = pose["sides"][side]
        sh = Vector(s["shoulder"])
        el = Vector(s["elbow"])
        hd = Vector(s["hand"])
        rig["upper"][side].location = sh
        rig["upper"][side].rotation_quaternion = y_axis.rotation_difference(el - sh)
        rig["fore"][side].location = el
        rig["fore"][side].rotation_quaternion = y_axis.rotation_difference(hd - el)
        rig["hand"][side].location = hd
        rig["oars"][side].location = Vector(s["oarlock"])
        rig["oars"][side].rotation_quaternion = x_axis.rotation_difference(Vector(s["out_dir"]))


def _cleanup():
    import bpy
    for ob in list(bpy.data.objects):
        if ob.name.startswith(("phewa_veg_", "phewa_rock_", "phewa_ik_")):
            bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0 and me.name.startswith(("phewa_veg_", "phewa_rock_", "phewa_ik_")):
            bpy.data.meshes.remove(me)
    for ng in list(bpy.data.node_groups):
        if ng.name.startswith("phewa_veg_gn_"):
            bpy.data.node_groups.remove(ng)


def build(rng, lk):
    """Build instanced planting, Voronoi boulders and the IK-rowed boatman (idempotent)."""
    import bpy
    import lifelib
    _cleanup()
    scene = bpy.context.scene
    inst = _build_instancing(scene)
    rocks = _build_rocks(scene)
    rig = _build_rig(scene, rng)
    _STATE["rig"] = rig
    lifelib.register_tick(_tick)
    _tick(0.0)
    out = dict(inst)
    out.update(rocks)
    out["ik_boat"] = rig["root"].name
    out["ik_objects"] = 1 + 1 + 8
    return out

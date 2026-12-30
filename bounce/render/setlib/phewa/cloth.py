"""phewa.cloth: wind-driven prayer-flag cloth (pure-Python mass-spring bake + Blender shape keys).

Two layers, both driven per-frame from lifelib.register_tick (pure function of t):
1. Baked cloth: 5 lakeside prayer-flag strings on wooden poles (4 ghat spans at the water edge + 1
   west-shore span, in the opening lake shots, clear of the promenade camera corridor). One small
   flag cloth (6x5 verts) is simulated
   offline with a deterministic mass-spring solver (Verlet + PBD distance constraints, fixed dt, pinned
   top edge, steady wind + periodic gust) until the 4 s gust loop settles, then baked into N=6 shape keys
   ("gust_0".."gust_5") per flag; the tick sets key values by circular interpolation with a per-flag
   phase lag along the string. No alpha cards: opaque two-sided cloth material.
2. Analytic flutter: 3 shape keys ("wave_a","wave_b","wave_c") on the existing cross-lane `_flag_string_*`
   batch objects (their box flags), a travelling ripple + gust belly driven by the same wind curve.

Pure-Python core (no bpy at import): wind_at(), shape_weights(), simulate_flag().
Blender entry: build(rng, lk, flag_objs=None, post_signs=None).

Wiring (pokhara_town.build, after `_flag_string_*` objects are built + registered, and after
`lifelib.clear()`):
    from phewa import cloth
    cloth.build(rng, lk, flag_objs=flag_string_objs)   # or flag_objs=None (auto-discover by name)
"""
import math
import random

_TAU = 2.0 * math.pi

PERIOD = 4.0                   # gust loop period (s)
N_KEYS = 6                     # baked shape keys per cloth flag
KEY_NAMES = tuple("gust_%d" % k for k in range(N_KEYS))

# cloth grid
SIM_COLS = 6
SIM_ROWS = 5
SIM_FLAG_W = 0.20
SIM_FLAG_H = 0.26

# mass-spring solver
SIM_DT = 1.0 / 60.0
SETTLE_PERIODS = 6.0
SIM_ITERS = 4
SIM_STRETCH = 0.92
SIM_SHEAR = 0.42
SIM_DAMPING = 0.97
SIM_GRAVITY = 4.5
SIM_WIND_SPEED = 2.4
SIM_WIND_GUST = 0.8
SIM_WIND_SCALE = 1.05
SIM_WIND_DIR = (0.20, 0.95, 0.08)

FLAG_COLORS = (
    ("phewa_cloth_white", "#ece3cf"),
    ("phewa_cloth_red", "#a8322a"),
    ("phewa_cloth_blue", "#2c4f8a"),
    ("phewa_cloth_green", "#2f6e46"),
    ("phewa_cloth_yellow", "#d6a12c"),
)

# Lakeside strings: (label, x0, x1, y, base_z, top_z, sag_m, n_flags)
# Ghat spans stand on the lowest step at the water edge (y ~ -12.15, top z ~ -0.205), 0.6 m lakeward of the
# promenade camera corridor; the west-shore span stands on the sand edge at y ~ -11.9. Flags are small
# (0.20 x 0.26 m) and the cords sit near head height so they read as bunting, never blocking the lake view.
FLAG_STRINGS = (
    ("ghat_a", -22.0, -11.0, -12.15, -0.21, 2.65, 0.22, 18),
    ("ghat_b", -11.0, 0.0, -12.15, -0.21, 2.65, 0.22, 18),
    ("ghat_c", 0.0, 11.0, -12.15, -0.21, 2.65, 0.22, 18),
    ("ghat_d", 11.0, 22.0, -12.15, -0.21, 2.65, 0.22, 18),
    ("shore_west", -68.0, -56.0, -11.9, 0.03, 2.55, 0.24, 20),
)

_STATE = dict(driven=[])


# ------------------------------------------------------------------ pure Python core (no bpy)

def wind_at(t, period=PERIOD, phase=0.0, base=1.0, gust=0.8):
    """Periodic wind strength (m/s scale, strictly positive): one smooth gust per period + flutter."""
    u = (t / period + phase) % 1.0
    swell = 0.5 - 0.5 * math.cos(_TAU * u)
    flutter = 0.6 * math.sin(_TAU * 3.0 * u + 0.6) + 0.4 * math.sin(_TAU * 5.0 * u + 1.9)
    return max(0.05, base * (0.55 + gust * swell + 0.12 * gust * flutter))


def shape_weights(t, n_keys=N_KEYS, period=PERIOD, phase=0.0):
    """Circular linear-interpolation weights over n_keys baked loop snapshots (sum == 1, seam-continuous)."""
    u = (float(t) / period + phase) % 1.0
    k = u * n_keys
    i0 = int(math.floor(k)) % n_keys
    f = k - math.floor(k)
    w = [0.0] * n_keys
    w[i0] += 1.0 - f
    w[(i0 + 1) % n_keys] += f
    return w


def grid_rest(cols=SIM_COLS, rows=SIM_ROWS, width=SIM_FLAG_W, height=SIM_FLAG_H):
    """Rest grid positions: x across [-w/2, w/2], top row z=0 (pinned edge), hanging down to z=-height."""
    out = []
    for j in range(rows):
        for i in range(cols):
            out.append((-0.5 * width + width * i / float(cols - 1), 0.0,
                        -height * j / float(rows - 1)))
    return out


def _springs(cols, rows, width, height, stretch, shear):
    dx = width / float(cols - 1)
    dz = height / float(rows - 1)
    diag = math.hypot(dx, dz)
    out = []
    for j in range(rows):
        for i in range(cols):
            a = j * cols + i
            if i + 1 < cols:
                out.append((a, a + 1, dx, stretch))
            if j + 1 < rows:
                out.append((a, a + cols, dz, stretch))
            if i + 1 < cols and j + 1 < rows:
                out.append((a, a + cols + 1, diag, shear))
                out.append((a + 1, a + cols, diag, shear))
    return out


def simulate_flag(cols=SIM_COLS, rows=SIM_ROWS, width=SIM_FLAG_W, height=SIM_FLAG_H,
                  period=PERIOD, bake_keys=N_KEYS, settle_periods=SETTLE_PERIODS, dt=SIM_DT,
                  wind_speed=SIM_WIND_SPEED, wind_gust=SIM_WIND_GUST, wind_scale=SIM_WIND_SCALE,
                  wind_dir=SIM_WIND_DIR, gravity=SIM_GRAVITY, damping=SIM_DAMPING,
                  iterations=SIM_ITERS, stretch=SIM_STRETCH, shear=SIM_SHEAR, wind_fn=wind_at):
    """Deterministic mass-spring flag bakery (pure Python).

    Flag plane XZ, pinned top row, wind along +Y. Fixed timestep Verlet + PBD spring projections.
    Runs settle_periods warm-up periods, then records `bake_keys` snapshots spaced evenly across one
    period (offsets from the rest grid) and one more period to measure the loop seam error.
    Returns dict(rest, keys, seam_error, max_offset, max_side, mean_side, ...).
    """
    rest = grid_rest(cols, rows, width, height)
    n = len(rest)
    springs = _springs(cols, rows, width, height, stretch, shear)
    pinned = list(range(cols))                      # top row
    free = [k for k in range(n) if k not in pinned]
    pos = [list(p) for p in rest]
    prev = [list(p) for p in rest]
    # tiny deterministic out-of-plane seed so the sheet buckles toward the wind consistently
    for k in free:
        pos[k][1] = prev[k][1] = 0.004 * math.sin(0.7 * k + 1.0)

    steps_per_period = int(round(period / dt))
    if steps_per_period % bake_keys:
        raise ValueError("simulate_flag: period/dt (%d) must be divisible by bake_keys (%d)"
                         % (steps_per_period, bake_keys))
    steps_per_key = steps_per_period // bake_keys
    settle_steps = int(round(settle_periods * steps_per_period))
    total_steps = settle_steps + steps_per_period
    dt2 = dt * dt
    wl = math.sqrt(sum(v * v for v in wind_dir)) or 1.0
    wx0, wy0, wz0 = (v / wl for v in wind_dir)

    keys = []
    loop_start = None
    pos_at_start = None
    for step in range(total_steps):
        if step == settle_steps:
            pos_at_start = [p[:] for p in pos]
        t = step * dt
        # ---- accelerations (gravity + wind pressure on the local cloth normal)
        acc = [[0.0, 0.0, -gravity] for _ in range(n)]
        wbase = wind_speed * wind_fn(t, period=period, gust=wind_gust)
        for j in range(rows):
            jm = j - 1 if j > 0 else 0
            jp = j + 1 if j + 1 < rows else rows - 1
            for i in range(cols):
                idx = j * cols + i
                if idx < cols:
                    continue                     # pinned row
                im = i - 1 if i > 0 else 0
                ip = i + 1 if i + 1 < cols else cols - 1
                pa = pos[j * cols + im]
                pb = pos[j * cols + ip]
                pc = pos[jm * cols + i]
                pd = pos[jp * cols + i]
                ux, uy, uz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
                vx, vy, vz = pd[0] - pc[0], pd[1] - pc[1], pd[2] - pc[2]
                nx = uy * vz - uz * vy
                ny = uz * vx - ux * vz
                nz = ux * vy - uy * vx
                ln = math.sqrt(nx * nx + ny * ny + nz * nz)
                if ln > 1e-12:
                    nx /= ln
                    ny /= ln
                    nz /= ln
                else:
                    nx, ny, nz = 0.0, 1.0, 0.0
                # travelling spatial gust ripple across the cloth (periodic in t)
                loc = 1.0 + 0.20 * math.sin(_TAU * 1.5 * (i / float(cols - 1)) - _TAU * 2.0 * (t / period) + 0.7)
                wdot = nx * wx0 + ny * wy0 + nz * wz0
                s = wbase * loc * wdot * wind_scale
                a = acc[idx]
                a[0] += nx * s
                a[1] += ny * s
                a[2] += nz * s
        # ---- Verlet integration for free points
        for k in free:
            p = pos[k]
            q = prev[k]
            a = acc[k]
            nx = p[0] + (p[0] - q[0]) * damping + a[0] * dt2
            ny = p[1] + (p[1] - q[1]) * damping + a[1] * dt2
            nz = p[2] + (p[2] - q[2]) * damping + a[2] * dt2
            q[0], q[1], q[2] = p[0], p[1], p[2]
            p[0], p[1], p[2] = nx, ny, nz
        for k in pinned:
            p = pos[k]
            r = rest[k]
            p[0], p[1], p[2] = r[0], r[1], r[2]
            q = prev[k]
            q[0], q[1], q[2] = r[0], r[1], r[2]
        # ---- PBD spring projections
        for _ in range(iterations):
            for a_i, b_i, rl, stiff in springs:
                pa = pos[a_i]
                pb = pos[b_i]
                ddx = pb[0] - pa[0]
                ddy = pb[1] - pa[1]
                ddz = pb[2] - pa[2]
                l2 = ddx * ddx + ddy * ddy + ddz * ddz
                if l2 < 1e-16:
                    continue
                l = math.sqrt(l2)
                corr = (l - rl) / l * stiff
                a_pin = a_i < cols
                b_pin = b_i < cols
                if a_pin and b_pin:
                    continue
                if a_pin:
                    pb[0] -= ddx * corr
                    pb[1] -= ddy * corr
                    pb[2] -= ddz * corr
                elif b_pin:
                    pa[0] += ddx * corr
                    pa[1] += ddy * corr
                    pa[2] += ddz * corr
                else:
                    corr *= 0.5
                    pa[0] += ddx * corr
                    pa[1] += ddy * corr
                    pa[2] += ddz * corr
                    pb[0] -= ddx * corr
                    pb[1] -= ddy * corr
                    pb[2] -= ddz * corr
        # ---- record baked snapshots across the final period
        if step >= settle_steps and (step - settle_steps) % steps_per_key == 0:
            k_idx = (step - settle_steps) // steps_per_key
            if k_idx < bake_keys:
                keys.append([(pos[k][0] - rest[k][0], pos[k][1] - rest[k][1], pos[k][2] - rest[k][2])
                             for k in range(n)])
    if len(keys) != bake_keys:
        raise RuntimeError("simulate_flag: baked %d/%d keys" % (len(keys), bake_keys))
    seam = max(math.dist(pos[k], pos_at_start[k]) for k in range(n))
    max_offset = 0.0
    max_side = 0.0
    mean_side = 0.0
    for snap in keys:
        for k in free:
            dx, dy, dz = snap[k]
            d = math.sqrt(dx * dx + dy * dy + dz * dz)
            if d > max_offset:
                max_offset = d
            if dy > max_side:
                max_side = dy
        mean_side = max(mean_side, sum(snap[k][1] for k in free) / float(len(free)))
    # pinned edge displacement must be exactly zero
    pinned_err = max(abs(v) for snap in keys for k in pinned for v in snap[k])
    return dict(rest=rest, keys=keys, seam_error=seam, max_offset=max_offset, max_side=max_side,
                mean_side=mean_side, pinned_error=pinned_err, cols=cols, rows=rows,
                width=width, height=height, period=period, dt=dt, bake_keys=bake_keys)


# ------------------------------------------------------------------ lifelib tick (module-level, registered once)

def _tick(t):
    t = float(t)
    for e in _STATE["driven"]:
        if e["kind"] == "cloth":
            ws = shape_weights(t, e["n"], e["period"], e["phase"])
            for kb, w in zip(e["blocks"], ws):
                kb.value = w
        elif e["kind"] == "flutter":
            env = wind_at(t, e["period"], e["phase"], 1.0, e["gust"])
            th = _TAU * e["freq"] * t + e["phase"] * 3.1
            b = e["blocks"]
            b[0].value = env * 0.9 * math.cos(th)
            b[1].value = env * 0.9 * math.sin(th)
            b[2].value = 0.55 * env * env


# ------------------------------------------------------------------ Blender side

def _material(name, color_hex, rough=0.86):
    import bpy
    from sets import hexcol
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is not None:
        b.inputs["Base Color"].default_value = hexcol(color_hex)
        b.inputs["Roughness"].default_value = rough
        try:
            b.inputs["Specular IOR Level"].default_value = 0.22
        except KeyError:
            pass
    m.diffuse_color = hexcol(color_hex)
    try:
        m.use_backface_culling = False
    except Exception:
        pass
    return m


def _tube_object(name, pts, radius, material, sides=5):
    """Static tube strip along world-space polyline `pts` (catenary cord)."""
    import bpy
    verts, faces = [], []
    n = len(pts)
    for k, p in enumerate(pts):
        if k == 0:
            d = (pts[1][0] - p[0], pts[1][1] - p[1], pts[1][2] - p[2])
        elif k == n - 1:
            d = (p[0] - pts[k - 1][0], p[1] - pts[k - 1][1], p[2] - pts[k - 1][2])
        else:
            d = (pts[k + 1][0] - pts[k - 1][0], pts[k + 1][1] - pts[k - 1][1], pts[k + 1][2] - pts[k - 1][2])
        dl = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2) or 1.0
        dx, dy, dz = d[0] / dl, d[1] / dl, d[2] / dl
        # pick a reference "up" not parallel to the tangent
        ux, uy, uz = (0.0, 0.0, 1.0) if abs(dz) < 0.9 else (1.0, 0.0, 0.0)
        ax = dy * uz - dz * uy
        ay = dz * ux - dx * uz
        az = dx * uy - dy * ux
        al = math.sqrt(ax * ax + ay * ay + az * az) or 1.0
        ax, ay, az = ax / al, ay / al, az / al
        bx = dy * az - dz * ay
        by = dz * ax - dx * az
        bz = dx * ay - dy * ax
        for s in range(sides):
            a = _TAU * s / sides
            ca, sa = math.cos(a) * radius, math.sin(a) * radius
            verts.append((p[0] + ax * ca + bx * sa, p[1] + ay * ca + by * sa, p[2] + az * ca + bz * sa))
    for k in range(n - 1):
        o0 = k * sides
        o1 = (k + 1) * sides
        for s in range(sides):
            s2 = (s + 1) % sides
            faces.append((o0 + s, o0 + s2, o1 + s2, o1 + s))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(material)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _cloth_flag_object(name, width, height, cols, rows, keys_offsets, material, location, key_names):
    """New cloth flag mesh (cols x rows grid) with relative shape keys holding baked loop offsets."""
    import bpy
    rest = grid_rest(cols, rows, width, height)
    faces = []
    for j in range(rows - 1):
        for i in range(cols - 1):
            a = j * cols + i
            faces.append((a, a + 1, a + cols + 1, a + cols))
    me = bpy.data.meshes.new(name)
    me.from_pydata(rest, [], faces)
    me.materials.append(material)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = location
    ob.visible_shadow = True
    basis = ob.shape_key_add(name="Basis", from_mix=False)
    blocks = []
    for kn, snap in zip(key_names, keys_offsets):
        kb = ob.shape_key_add(name=kn, from_mix=False)
        for v in range(len(rest)):
            dx, dy, dz = snap[v]
            bx, by, bz = rest[v]
            # gentle per-vertex cap: static rest offsets come from the sim; keep the same local frame
            kb.data[v].co = (bx + dx, by + dy, bz + dz)
        kb.value = 0.0
        kb.slider_min = -1.5
        kb.slider_max = 1.5
        blocks.append(kb)
    return ob, blocks


def _flutter_keys(ob, amplitude=0.045):
    """Add wave_a/wave_b/wave_c shape keys to an existing `_flag_string_*` object; returns key blocks or None."""
    me = ob.data
    if me is None or len(me.vertices) == 0 or me.shape_keys is not None:
        return None
    # only flag meshes (wire objects have zero hang weight)
    info = []
    for v in me.vertices:
        x, y, z = v.co[0], v.co[1], v.co[2]
        if abs(x) > 3.05:
            w = 0.0
        else:
            cord_z = -0.16 * math.sin(math.pi * max(0.0, min(1.0, (x + 3.0) / 6.0)))
            w = (cord_z - 0.02 - z) / 0.28
            w = max(0.0, min(1.0, w))
        theta = _TAU * 2.0 * max(0.0, min(1.0, (x + 3.0) / 6.0))
        info.append((w, theta))
    if max(w for w, _ in info) < 0.2:
        return None
    ob.shape_key_add(name="Basis", from_mix=False)
    blocks = []
    for name, mode in (("wave_a", 0), ("wave_b", 1), ("wave_c", 2)):
        kb = ob.shape_key_add(name=name, from_mix=False)
        for vi, v in enumerate(me.vertices):
            w, th = info[vi]
            x, y, z = v.co[0], v.co[1], v.co[2]
            if mode == 0:
                kb.data[vi].co = (x, y + amplitude * math.sin(th) * w, z + 0.30 * amplitude * math.sin(th) * w)
            elif mode == 1:
                kb.data[vi].co = (x, y + amplitude * math.cos(th) * w, z + 0.30 * amplitude * math.cos(th) * w)
            else:
                kb.data[vi].co = (x, y + 0.85 * amplitude * w, z + 0.25 * amplitude * w)
        kb.value = 0.0
        kb.slider_min = -2.0
        kb.slider_max = 2.0
        blocks.append(kb)
    return blocks


def build(rng, lk, flag_objs=None, post_signs=None):
    """Build lakeside cloth flag strings and animate them + existing flag strings via lifelib.

    flag_objs: existing `_flag_string_*` objects (cross-lane strings). When None they are auto-discovered
    from bpy.context.scene.objects by name prefix "_flag_string_" (Batch objects are named after the batch,
    so both the wire and each colour mesh match). post_signs is accepted for future festoon/sign cloth and
    currently unused.
    Returns a summary dict.
    """
    import bpy
    import lifelib
    from sets import Batch, mat

    scene = bpy.context.scene
    rng = rng or random.Random(0)
    if flag_objs is None:
        flag_objs = [o for o in scene.objects if o.name.startswith("_flag_string_")]
    flag_objs = [o for o in (flag_objs or []) if o is not None and getattr(o, "type", None) == "MESH"]

    # ---- 1. bake the periodic cloth loop (shared snapshots; each flag gets its own keys + phase)
    sim = simulate_flag()
    keys = sim["keys"]
    key_names = KEY_NAMES

    wood = mat("phewa_flag_wood", "#5b4230", 0.84, spec=0.22)
    stone = mat("phewa_flag_stone", "#8f897c", 0.9, spec=0.2)
    cord_m = mat("phewa_flag_cord", "#3a3026", 0.8, spec=0.25)
    cloth_mats = [_material(n, c) for n, c in FLAG_COLORS]

    driven = []
    poles = Batch("phewa_flag_poles")
    n_flags_total = 0
    for si, (label, x0, x1, y, base_z, top_z, sag, nfl) in enumerate(FLAG_STRINGS):
        # catenary cord
        seg_n = 24
        cord_pts = []
        for k in range(seg_n + 1):
            u = k / float(seg_n)
            x = x0 + (x1 - x0) * u
            z = top_z - sag * math.sin(math.pi * u)
            cord_pts.append((x, y, z))
        _tube_object("phewa_flag_cord_%s" % label, cord_pts, 0.013, cord_m, sides=5)
        # poles + plinths
        for px in (x0, x1):
            poles.box((px, y, base_z + 0.05), (0.30, 0.30, 0.12), stone)
            poles.cone((px, y, base_z), 0.085, 0.055, top_z + 0.06 - base_z, wood, sides=8)
            poles.cone((px, y, top_z + 0.04), 0.075, 0.0, 0.17, wood, sides=6)
        # flags along the cord
        for fi in range(nfl):
            t_frac = (fi + 0.5) / float(nfl)
            fx = x0 + (x1 - x0) * t_frac
            fz = top_z - sag * math.sin(math.pi * t_frac) - 0.02
            mat_i = (fi + si) % len(cloth_mats)
            ph = 0.09 * fi + 0.27 * si + rng.uniform(-0.02, 0.02)
            name = "phewa_flag_%s_%02d" % (label, fi)
            ob, blocks = _cloth_flag_object(name, SIM_FLAG_W, SIM_FLAG_H, SIM_COLS, SIM_ROWS, keys,
                                            cloth_mats[mat_i], (fx, y, fz), key_names)
            driven.append(dict(kind="cloth", obj=ob, blocks=blocks, n=len(blocks),
                               period=PERIOD, phase=ph))
            n_flags_total += 1
    poles.build(shadows=True)

    # ---- 2. analytic flutter shape keys on the existing cross-lane `_flag_string_*` objects
    n_existing = 0
    for ob in flag_objs:
        blocks = _flutter_keys(ob)
        if blocks is None:
            continue
        driven.append(dict(kind="flutter", obj=ob, blocks=blocks, period=PERIOD,
                           phase=rng.uniform(0.0, 1.0), gust=0.8, freq=1.05))
        n_existing += 1

    _STATE["driven"] = driven
    lifelib.register_tick(_tick)
    return dict(strings=len(FLAG_STRINGS), flags=n_flags_total, poles=2 * len(FLAG_STRINGS),
                flag_objs=n_existing, keys=len(key_names),
                seam_error=sim["seam_error"], max_offset=sim["max_offset"])

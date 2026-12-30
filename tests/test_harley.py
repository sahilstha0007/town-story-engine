"""Self-check for the harley package builders + rowboat_red stripe fix + legacy bullet.

    flock /tmp/pokhara_blender.lock blender -b --factory-startup --python-exit-code 1 --python tests/test_harley.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "render", "setlib"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "core"))

import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import proplib  # noqa: E402
import propinfo  # noqa: E402
import harley  # noqa: E402

HARLEY_ALL = (
    "harley", "harley_red", "harley_orange", "harley_chrome", "harley_blue", "harley_olive",
    "harley_touring", "harley_rider", "harley_rider_red", "harley_rider_orange",
    "harley_rider_blue", "harley_rider_olive",
)
RIDER_VARIANTS = [n for n in HARLEY_ALL if "rider" in n]
PARKED_VARIANTS = [n for n in HARLEY_ALL if "rider" not in n]
DEFAULT_PAINT = "08090b"
PAINTS = {"harley_red": "6d1418", "harley_orange": "c84b11", "harley_chrome": "6f7782",
          "harley_blue": "162f59", "harley_olive": "3e4b2b"}
CORE_ROLES = ("paint", "metal", "engine", "exhaust", "rubber", "leather", "lamp", "plate", "dial")
TRIS_MAX = 52000


def geom(root):
    bpy.context.view_layer.update()
    obs = [o for o in root.children if o.type == "MESH"]
    by_role = {}
    lo = [1e9, 1e9, 1e9]
    hi = [-1e9, -1e9, -1e9]
    tris = verts = 0
    for o in obs:
        me = o.data
        assert len(me.materials) == 1 and me.materials[0] is not None, o.name
        role = o.get("prop_role", "")
        by_role.setdefault(role, []).append(o)
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        verts += len(me.vertices)
        for v in me.vertices:
            w = o.matrix_world @ v.co
            for i in range(3):
                lo[i] = min(lo[i], w[i])
                hi[i] = max(hi[i], w[i])
    return obs, by_role, lo, hi, verts, tris


def cleanup(root):
    for o in list(root.children):
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.data.objects.remove(root, do_unlink=True)


def role_verts(by_role, *roles):
    out = []
    for r in roles:
        for o in by_role.get(r, []):
            out.extend(o.matrix_world @ v.co for v in o.data.vertices)
    return out


def role_mats(by_role, role):
    return [o.data.materials[0].name for o in by_role.get(role, [])]


# ---- registration + propinfo matches measured bounds
assert len(HARLEY_ALL) == 12
for name in HARLEY_ALL:
    assert name in proplib.BUILDERS, f"{name} missing from proplib.BUILDERS"
    assert name in propinfo.PROPS, f"{name} missing from propinfo.PROPS"
    p = propinfo.PROPS[name]
    if name in RIDER_VARIANTS:
        assert p["size"] == (1.73, 4.92, 2.76) and p.get("height") == 2.76, (name, p)
    else:
        assert p["size"] == (1.64, 4.92, 2.71), (name, p)
for legacy in ("bullet", "bullet_red", "bullet_olive", "bullet_blue", "bullet_rider",
               "bullet_rider_red", "bullet_rider_olive", "bullet_rider_blue"):
    assert legacy in proplib.BUILDERS and legacy in propinfo.PROPS, legacy

# ---- every parked variant: grounded, bounded, full black by default, V-twin + exhaust present
summary = None
for name in PARKED_VARIANTS:
    root = proplib.build(name)
    obs, by_role, lo, hi, verts, tris = geom(root)
    assert abs(lo[2]) <= 0.005, f"{name} not grounded: z_min={lo[2]:.4f}"
    assert abs(lo[0] + 0.819) < 0.02 and abs(hi[0] - 0.819) < 0.02, (name, lo[0], hi[0])
    assert abs(lo[1] + 2.36) < 0.02 and abs(hi[1] - 2.56) < 0.02, (name, lo[1], hi[1])
    assert abs(hi[2] - 2.707) < 0.02, (name, hi[2])
    assert tris <= TRIS_MAX, (name, tris)
    assert 36 <= len(obs) <= 42, (name, len(obs))
    for role in CORE_ROLES:
        assert by_role.get(role), (name, role)
    assert "rider" not in by_role, f"{name} has a rider"
    # V-twin: engine verts both ahead (+y) and behind (-y) the crank, exhaust pipes on the right (+x)
    eng = role_verts(by_role, "engine")
    assert [p for p in eng if p.y > 0.3] and [p for p in eng if p.y < -0.1], name
    ex = role_verts(by_role, "exhaust")
    assert [p for p in ex if p.x > 0.25 and p.y < -1.3], f"{name} exhaust tail missing"
    # default paint is the full-black #08090b; colour variants carry their palette hex
    paint_hex = PAINTS.get(name, DEFAULT_PAINT)
    assert any(paint_hex in m for m in role_mats(by_role, "paint")), (name, role_mats(by_role, "paint"))
    if name == "harley":
        for m in role_mats(by_role, "paint"):
            assert DEFAULT_PAINT in m, f"default harley paint not black: {m}"
        assert not by_role.get("glass"), "parked harley has a windshield"
        summary = (len(obs), verts, tris, lo, hi, len(by_role.get("leather", [])))
    if name == "harley_touring":
        assert by_role.get("glass"), "touring windshield missing"
        glass_hi = max(p.z for p in role_verts(by_role, "glass"))
        assert glass_hi > 2.35, f"touring windshield too low: {glass_hi:.2f}"
        # saddlebags/backrest lift the leather vertex count well above the plain bike
        leather_pts = role_verts(by_role, "leather")
        bag_l = [p for p in leather_pts if p.x > 0.34 and -1.9 < p.y < -0.9]
        bag_r = [p for p in leather_pts if p.x < -0.34 and -1.9 < p.y < -0.9]
        assert len(bag_l) > 50 and len(bag_r) > 50, (name, len(bag_l), len(bag_r))
        assert max(p.z for p in leather_pts) > 1.9, "touring backrest missing"
    else:
        assert not by_role.get("glass"), f"{name} unexpectedly has glass"
    cleanup(root)

# ---- rider variants: seated rider above the bike, grounded, hands/feet within bike width
for name in RIDER_VARIANTS:
    root = proplib.build(name)
    obs, by_role, lo, hi, verts, tris = geom(root)
    assert abs(lo[2]) <= 0.005, f"{name} not grounded: z_min={lo[2]:.4f}"
    assert abs(lo[0] + 0.863) < 0.02 and abs(hi[0] - 0.863) < 0.02, (name, lo[0], hi[0])
    assert abs(hi[2] - 2.763) < 0.02, (name, hi[2])
    assert tris <= TRIS_MAX, (name, tris)
    assert by_role.get("rider"), f"{name} rider role missing"
    assert len(by_role["rider"]) >= 2, (name, len(by_role["rider"]))
    rd = role_verts(by_role, "rider")
    assert min(p.z for p in rd) > 0.4, f"{name} rider sinks into ground: {min(p.z for p in rd):.2f}"
    assert [p for p in rd if p.y > 0.4 and p.z > 1.8], f"{name} rider arms not reaching bars"
    cleanup(root)

# ---- determinism: build harley, harley_touring, harley_rider twice
for name in ("harley", "harley_touring", "harley_rider"):
    sigs = []
    for _ in range(2):
        root = proplib.build(name)
        obs, by_role, lo, hi, verts, tris = geom(root)
        sig = (len(obs), verts, tris, sorted((o.get("prop_role", ""), o.data.materials[0].name)
                                            for o in obs),
               tuple(round(v, 5) for v in lo + hi))
        sigs.append(sig)
        cleanup(root)
    assert sigs[0] == sigs[1], f"{name} build not deterministic"

# ---- legacy bullet still builds unchanged
root = proplib.build("bullet")
obs, by_role, lo, hi, verts, tris = geom(root)
assert abs(lo[2]) <= 0.005, f"bullet z_min={lo[2]:.4f}"
assert verts == 5828 and tris == 10500, (verts, tris)
n_bullet = len(obs)
cleanup(root)

# ---- rowboat_red stripe reaches stern transom (y <= -1.82)
root = proplib.build("rowboat_red")
obs, by_role, lo, hi, verts, tris = geom(root)
st = role_verts(by_role, "stripe")
assert st, "rowboat_red stripe object missing"
min_y = min(p.y for p in st)
assert min_y <= -1.82, f"rowboat_red stripe stops short of stern: y_min={min_y:.3f}"
assert min_y >= -1.95, f"rowboat_red stripe overshoots stern: y_min={min_y:.3f}"
stern_pts = [p for p in st if p.y < -1.84]
assert len(stern_pts) >= 12, f"stripe wrap around transom missing: {len(stern_pts)}"
assert min(p.x for p in stern_pts) < -0.25 and max(p.x for p in stern_pts) > 0.25, "stripe not on both stern corners"
cleanup(root)

print(f"harley self-check OK | variants={len(HARLEY_ALL)} | harley objs={summary[0]} verts={summary[1]} "
      f"tris={summary[2]} | bounds x[{summary[3][0]:.2f},{summary[4][0]:.2f}] "
      f"y[{summary[3][1]:.2f},{summary[4][1]:.2f}] z[{summary[3][2]:.3f},{summary[4][2]:.2f}] | "
      f"bullet objs={n_bullet} verts=5828 tris=10500 | rowboat_red stripe y_min={min_y:.3f}")

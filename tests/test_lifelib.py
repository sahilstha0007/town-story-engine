"""Self-check for bounce/render/lifelib.py and Camera.life().

    blender -b --factory-startup --python-exit-code 1 --python tests/test_lifelib.py
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "core"))

import bpy
import lifelib
import anim


def make_obj(name, kind="MESH", loc=(1.0, 2.0, 3.0), rot=(0.1, 0.2, 0.3), scale=(1.5, 1.0, 0.8)):
    if kind == "LIGHT":
        data = bpy.data.lights.new(name, "POINT")
        data.energy = 100.0
    else:
        data = bpy.data.meshes.new(name)
        data.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale
    return ob


def snapshot_all(objs):
    return {k: (tuple(ob.location), tuple(ob.rotation_euler), tuple(ob.scale),
                float(ob.data.energy) if ob.type == "LIGHT" else None)
            for k, ob in objs.items()}


def build_all():
    lifelib.clear()
    objs = {}
    specs = [
        ("sway", "sway", dict(amp=12.0, freq=0.4, axis="xy", gust=0.6, seed=3)),
        ("bob", "bob", dict(seed=5)),
        ("flap", "flap", dict(amp=30.0, freq=1.8, axis="y", seed=7)),
        ("drift", "drift", dict(span=(10.0, 0.0, 0.0), period=10.0, phase=0.0)),
        ("spin", "spin", dict(speed=30.0, axis="z")),
        ("steam", "steam", dict(rise=1.0, sway=0.1, period=4.0, phase=0.0)),
        ("pulse_scale", "pulse", dict(amp=0.04, freq=0.8, seed=2)),
        ("cruise_linear", "cruise", dict(points=[(0, 0, 0), (10, 0, 0), (10, 10, 0)], speed=2.0, loop=False)),
        ("cruise_closed", "cruise", dict(points=[(0, 0, 0), (8, 0, 0), (8, 8, 0), (0, 8, 0)],
                                         speed=4.0, closed=True)),
        ("cruise_rel", "cruise", dict(points=[(0, 0, 0), (0, 5, 0)], speed=1.0, relative=True, face=False)),
    ]
    for name, kind, params in specs:
        ob = make_obj(name)
        assert lifelib.register(ob, kind, **params) is ob
        objs[name] = ob
    light = make_obj("pulse_light", kind="LIGHT", loc=(0.0, 0.0, 4.0), rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0))
    lifelib.register(light, "pulse", amp=0.04, freq=0.9, seed=11)
    objs["pulse_light"] = light
    return objs


bpy.ops.wm.read_factory_settings(use_empty=True)
lifelib.clear()
assert lifelib.count() == 0
assert lifelib.update(1.3) is None

objs = build_all()
assert lifelib.count() == 11, lifelib.count()
# re-registering the same object replaces its entry instead of duplicating it
lifelib.register(objs["sway"], "sway", amp=12.0, freq=0.4, axis="xy", gust=0.6, seed=3)
assert lifelib.count() == 11

lifelib.update(0.0)
s0 = snapshot_all(objs)
lifelib.update(1.3)
s13 = snapshot_all(objs)
lifelib.update(0.0)
assert snapshot_all(objs) == s0, "update(0) not repeatable"
lifelib.update(1.3)
assert snapshot_all(objs) == s13, "update(1.3) not repeatable"
for k in objs:
    assert s0[k] != s13[k], "%s did not move between t=0 and t=1.3" % k

# pulse stays within +/-4% for lights (energy) and non-lights (scale)
for t in (0.0, 0.4, 1.3, 2.7, 5.1):
    lifelib.update(t)
    fac = objs["pulse_scale"].scale[0] / 1.5
    assert abs(fac - 1.0) <= 0.04 + 1e-9, ("pulse scale", t, fac)
    efac = objs["pulse_light"].data.energy / 100.0
    assert abs(efac - 1.0) <= 0.04 + 1e-9, ("pulse light", t, efac)
    assert tuple(objs["pulse_light"].scale) == (1.0, 1.0, 1.0)

# drift wraps over span around rest (rest x=1, span 10 -> x in [-4, 6])
lifelib.update(0.0)
assert abs(objs["drift"].location[0] - (-4.0)) < 1e-5
lifelib.update(5.0)
assert abs(objs["drift"].location[0] - 1.0) < 1e-5
lifelib.update(10.0)
assert abs(objs["drift"].location[0] - (-4.0)) < 1e-5

# steam rises and fades
lifelib.update(0.0)
assert abs(objs["steam"].scale[0] - 1.5 * 0.02) < 1e-5
lifelib.update(1.0)   # u = 0.25
assert abs(objs["steam"].location[2] - 3.25) < 1e-5
assert abs(objs["steam"].scale[2] - 0.8 * (0.35 + 0.65 * 0.25) * (1.0 - 0.25 ** 3)) < 1e-6

# cruise: constant-speed open clamp, closed wrap, relative offset, heading +Y forward
lifelib.update(0.0)
assert tuple(round(v, 6) for v in objs["cruise_linear"].location) == (0.0, 0.0, 0.0)
assert abs(objs["cruise_linear"].rotation_euler[2] - (-math.pi / 2)) < 1e-5
lifelib.update(2.5)
assert tuple(round(v, 6) for v in objs["cruise_linear"].location) == (5.0, 0.0, 0.0)
lifelib.update(6.0)
assert tuple(round(v, 6) for v in objs["cruise_linear"].location) == (10.0, 2.0, 0.0)
assert abs(objs["cruise_linear"].rotation_euler[2]) < 1e-5
lifelib.update(12.0)
assert tuple(round(v, 6) for v in objs["cruise_linear"].location) == (10.0, 10.0, 0.0)

lifelib.update(2.0)   # closed route perimeter 32, speed 4 -> at (8, 0, 0)
assert tuple(round(v, 6) for v in objs["cruise_closed"].location) == (8.0, 0.0, 0.0)
lifelib.update(8.0)   # full lap wraps to start
assert tuple(round(v, 6) for v in objs["cruise_closed"].location) == (0.0, 0.0, 0.0)

lifelib.update(0.0)
assert tuple(round(v, 6) for v in objs["cruise_rel"].location) == (1.0, 2.0, 3.0)
assert all(abs(a - b) < 1e-5 for a, b in zip(objs["cruise_rel"].rotation_euler, (0.1, 0.2, 0.3)))
lifelib.update(2.0)
assert tuple(round(v, 6) for v in objs["cruise_rel"].location) == (1.0, 4.0, 3.0)

# no NaN / inf anywhere
for t in (-3.7, 0.0, 0.5, 1.3, 12.34, 999.9):
    lifelib.update(t)
    for k, ob in objs.items():
        vals = list(ob.location) + list(ob.rotation_euler) + list(ob.scale)
        if ob.type == "LIGHT":
            vals.append(ob.data.energy)
        assert all(math.isfinite(v) for v in vals), (k, t)

# a fresh clear()+register run reproduces update(1.3) bit-for-bit
lifelib.clear()
objs2 = build_all()
assert lifelib.count() == 11
lifelib.update(1.3)
assert snapshot_all(objs2) == s13, "second clear/register run differs"

# validation errors are loud
for bad in (lambda: lifelib.register(objs2["sway"], "wobble"),
            lambda: lifelib.register(objs2["sway"], "sway", bogus=1),
            lambda: lifelib.register(objs2["sway"], "sway", axis="q"),
            lambda: lifelib.register(objs2["sway"], "cruise", points=[(0, 0, 0)])):
    try:
        bad()
    except (TypeError, ValueError):
        pass
    else:
        raise AssertionError("expected TypeError/ValueError")

# empty registry is a strict no-op: nothing is touched, even objects modified afterwards
lifelib.clear()
assert lifelib.count() == 0 and lifelib.update(1.3) is None
objs2["sway"].location = (42.0, 43.0, 44.0)
before = snapshot_all(objs2)
lifelib.update(1.3)
assert snapshot_all(objs2) == before

# Camera.life additive helper: default off, deterministic, zero outside [t0, t1]
c0 = anim.Camera()
base = c0.sample(1.0)
c1 = anim.Camera()
c1.life(0.0, 2.0, amp_deg=0.5, amp_z=0.05, rate=0.3, seed=4)
c2 = anim.Camera()
c2.life(0.0, 2.0, amp_deg=0.5, amp_z=0.05, rate=0.3, seed=4)
s1 = c1.sample(1.0)
assert s1 == c2.sample(1.0), "Camera.life not deterministic"
assert s1 != base and s1["pos"] != base["pos"], "Camera.life had no effect"
assert c1.sample(0.0) == base and c1.sample(2.5) == base

# hook wiring present in the two render entry points
br = open(os.path.join(ROOT, "bounce", "render", "blender_render.py"), encoding="utf8").read()
assert "lifelib.count()" in br and "lifelib.update((scn.frame_current - 1) / data[\"fps\"])" in br
rw = open(os.path.join(ROOT, "bounce", "tools", "render_town_walk.py"), encoding="utf8").read()
assert "lifelib.update(t)" in rw and "--look" in rw and "--himalaya" not in rw

print("lifelib self-check OK: 11 objects, kinds=%s" % ",".join(sorted(lifelib._DEFAULTS)))

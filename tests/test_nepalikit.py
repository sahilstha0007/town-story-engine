"""Self-check for bounce/render/nepalikit.py (legacy parity + opt-in detail=True v2).

    flock /tmp/pokhara_blender.lock blender -b --factory-startup --python-exit-code 1 --python tests/test_nepalikit.py
    NEPALIKIT_QA=1 ... renders /tmp/qa_nepalikit/facade.png (540x960, EEVEE 8 spp)
"""
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))

import bpy
from sets import Batch, mat
from townkit import Template
import nepalikit as nk

bpy.ops.wm.read_factory_settings(use_empty=True)

LEGACY_MAT_KEYS = {
    "blue", "brick", "dark", "gold", "green", "mari1", "mari2", "ochre", "red", "rose", "sand",
    "slate", "stone", "teal", "tile", "timber", "white", "win", "winlit", "wood",
}
DETAIL_MAT_KEYS = LEGACY_MAT_KEYS | {"winnight", "shut_teal", "shut_green", "shut_blue", "metal", "damp", "rust"}


def stats(B):
    v = t = 0
    lo = [1e9] * 3
    hi = [-1e9] * 3
    for m, (vs, fs) in B.parts.items():
        assert m is not None, "material cannot be None"
        assert vs and fs, f"empty part for {m.name}"
        v += len(vs)
        for p in vs:
            assert len(p) == 3 and all(math.isfinite(c) for c in p), f"non-finite vert {p}"
            for k in range(3):
                lo[k] = min(lo[k], p[k])
                hi[k] = max(hi[k], p[k])
        for f in fs:
            assert len(f) >= 3 and all(0 <= i < len(vs) for i in f), f"bad face {f}"
            t += len(f) - 2
    return v, t, lo, hi


def sig(B):
    out = []
    for m in sorted(B.parts, key=lambda x: x.name):
        vs, fs = B.parts[m]
        out.append((m.name, tuple(tuple(round(c, 5) for c in p) for p in vs), tuple(fs)))
    return tuple(out)


def mats_sig(M):
    return sorted(M)


CASES = [
    dict(kind="newari", w=4.8, d=3.8, floors=2, fh=2.2, seed=1),
    dict(kind="newari", w=5.6, d=4.2, floors=3, fh=2.3, seed=3, lit=True, side_windows=True),
    dict(kind="ghar", w=4.8, d=3.8, floors=2, fh=2.2, seed=2, lit=True, chimney=True),
    dict(kind="shop", w=4.4, d=3.8, floors=1, fh=2.2, seed=4, lit=True),
    dict(kind="shop", w=5.2, d=3.8, floors=2, fh=2.4, seed=5, lit=True, face=1),
]
LEGACY_COUNTS = [(592, 888), (1488, 2232), (576, 864), (248, 372), (496, 744)]

# ---- 1. legacy default output unchanged (exact vertex/triangle counts captured before the detail work)
for real in (False, True):
    M0 = nk.materials("tst_%s" % real, real=real)
    assert set(M0) == LEGACY_MAT_KEYS, f"legacy materials changed: {sorted(M0)}"
for i, (c, want) in enumerate(zip(CASES, LEGACY_COUNTS)):
    M0 = nk.materials("tst")
    B = Batch("legacy%d" % i)
    nk.ghar(B, M0, 0.0, 0.0, **c)
    v, t, lo, hi = stats(B)
    assert (v, t) == want, f"legacy ghar case {i} changed: {(v, t)} != {want}"
B = Batch("legacy_far")
nk.far_house(B, nk.materials("tst")["white"], nk.materials("tst")["slate"], 0, 0,
             lit=nk.materials("tst")["winlit"])
assert stats(B)[:2] == (32, 48), stats(B)[:2]

# legacy determinism
def build(M, case, detail):
    B = Batch("h")
    nk.ghar(B, M, 0.0, 0.0, detail=detail, **case)
    return B

M_legacy_leg = nk.materials("t1")
for c in CASES:
    Bl = build(M_legacy_leg, c, False)
    assert stats(Bl)[:2] == LEGACY_COUNTS[CASES.index(c)]

# ---- 2. detail=True materials + builds, determinism, richer geometry
M_legacy = nk.materials("dm_legacy")
M_detail = nk.materials("dm_detail", detail=True)
assert set(M_legacy) == LEGACY_MAT_KEYS
assert set(M_detail) == DETAIL_MAT_KEYS, sorted(set(M_detail) ^ DETAIL_MAT_KEYS)
M_detail_real = nk.materials("dm_detail_real", real=True, detail=True)
assert set(M_detail_real) == DETAIL_MAT_KEYS

report = []
for i, c in enumerate(CASES):
    B1 = build(M_detail, c, True)
    B2 = build(M_detail, c, True)
    v, t, lo, hi = stats(B1)
    assert sig(B1) == sig(B2), f"detail build not deterministic for case {i}"
    assert (v, t) > LEGACY_COUNTS[i], f"detail did not add geometry for case {i}: {(v, t)}"
    # detail must also build when the palette has NO extra keys (fallbacks)
    Bfb = Batch("fb")
    nk.ghar(Bfb, M_legacy, 0.0, 0.0, detail=True, **c)
    assert stats(Bfb)[0] > 0
    # Template (pokhara_town caller path) accepts detail=True + side windows
    tpl = Template("tpl_%d" % i)
    nk.ghar(tpl, M_detail_real, 0.0, 0.0, detail=True, **c)
    me = tpl.mesh()
    assert len(me.polygons) > 0 and len(me.materials) >= 1
    assert all(p.material_index < len(me.materials) for p in me.polygons)
    report.append((c["kind"], c.get("floors"), v, t))

# seed variation: shutter colour / moss / roof patch / lit layout differ deterministically
M_d = nk.materials("sv", detail=True)
Ba = Batch("sa"); nk.ghar(Ba, M_d, 0, 0, kind="shop", w=4.4, d=3.8, floors=1, detail=True, seed=1, lit=True)
Bb = Batch("sb"); nk.ghar(Bb, M_d, 0, 0, kind="shop", w=4.4, d=3.8, floors=1, detail=True, seed=2, lit=True)
assert sig(Ba) != sig(Bb), "seed should vary moss/patch placement"
# same seed → identical
Bc = Batch("sc"); nk.ghar(Bc, M_d, 0, 0, kind="shop", w=4.4, d=3.8, floors=1, detail=True, seed=1, lit=True)
assert sig(Ba) == sig(Bc)
# newari windows: seed changes shutter colour and lit-window pattern
Bn1 = Batch("n1"); nk.ghar(Bn1, M_d, 0, 0, kind="newari", w=4.8, d=3.8, floors=2, detail=True, seed=1, lit=True)
Bn2 = Batch("n2"); nk.ghar(Bn2, M_d, 0, 0, kind="newari", w=4.8, d=3.8, floors=2, detail=True, seed=2, lit=True)
assert sorted(m.name for m in Bn1.parts) != sorted(m.name for m in Bn2.parts)

# balcony rooflet / tin patches / torana are present
B_new = Batch("bn"); nk.ghar(B_new, M_d, 0, 0, kind="newari", w=5.6, d=4.2, floors=3, fh=2.3, detail=True,
                            seed=3, lit=True, side_windows=True)
assert any(m.name.endswith("_ngold") for m in B_new.parts)
assert any(m.name.endswith("_nshut_teal") or m.name.endswith("_nshut_green") or m.name.endswith("_nshut_blue")
           for m in B_new.parts)
B_shop = Batch("bs"); nk.ghar(B_shop, M_d, 0, 0, kind="shop", w=4.4, d=3.8, floors=1, detail=True, seed=4, lit=True)
assert any(m.name.endswith("_nrust") for m in B_shop.parts), "shop detail needs tin rust patch plates"
assert any("metal" in m.name for m in B_shop.parts)

# far_house / hamlet detail + legacy parity
B_far = Batch("far_d")
nk.far_house(B_far, M_d["white"], M_d["slate"], 0, 0, lit=M_d["winlit"], detail=True)
vf, tf, _, _ = stats(B_far)
assert (vf, tf) > (32, 48)
B_far2 = Batch("far_d2")
nk.far_house(B_far2, M_d["white"], M_d["slate"], 0, 0, lit=M_d["winlit"], detail=True)
assert sig(B_far) == sig(B_far2)

def hamlet_batch(detail):
    B = Batch("ham")
    rng = random.Random(7)
    nk.hamlet(B, [M_d["white"], M_d["ochre"]], [M_d["slate"], M_d["tile"]], M_d["winlit"],
              rng, -10.0, 10.0, 0.0, 0.0, 5, detail=detail)
    return B

Bh0 = hamlet_batch(False)
Bh1 = hamlet_batch(True)
assert stats(Bh1)[0] > stats(Bh0)[0]

print("nepalikit legacy parity OK | detail builds OK | " +
      " ".join("%s/f%s=%dv/%dt" % r for r in report))

# ---- 3. optional QA still (2 detail=True facades up close)
if os.environ.get("NEPALIKIT_QA", "0") == "1":
    import mathutils
    Bq = Batch("qa_facades")
    Mq = nk.materials("qa", real=True, detail=True)
    nk.ghar(Bq, Mq, -2.35, 0.0, w=4.4, d=3.6, floors=3, fh=2.2, kind="newari", face=-1, lit=True,
            seed=3, side_windows=True, detail=True)
    nk.ghar(Bq, Mq, 2.35, 0.0, w=4.0, d=3.4, floors=2, fh=2.25, kind="shop", face=-1, lit=True,
            seed=6, wall=Mq["teal"], sign=Mq["red"], detail=True)
    obs = Bq.build()
    assert obs
    # ground + simple dusk sky + key/fill lights
    gm = mat("qa_ground", "#7c7a70", 0.92)
    me = bpy.data.meshes.new("qa_ground")
    me.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(gm)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("qa_ground", me))
    scene = bpy.context.scene
    wd = bpy.data.worlds.new("qa_world")
    scene.world = wd
    wd.use_nodes = True
    bg = wd.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.16, 0.20, 0.30, 1.0)
    bg.inputs["Strength"].default_value = 0.8
    for nm, loc, rot, energy, col in (
            ("key", (-6, -9, 11), (math.radians(52), 0, math.radians(-32)), 3.2, (1.0, 0.86, 0.70)),
            ("fill", (7, -7, 6), (math.radians(68), 0, math.radians(38)), 1.1, (0.72, 0.82, 1.0))):
        ld = bpy.data.lights.new(nm, "SUN")
        ld.energy = energy
        ld.color = col
        ob = bpy.data.objects.new(nm, ld)
        ob.location = loc
        ob.rotation_euler = rot
        scene.collection.objects.link(ob)
    cd = bpy.data.cameras.new("qa_cam")
    cd.lens = 21.0
    cam = bpy.data.objects.new("qa_cam", cd)
    cam.location = (0.25, -9.8, 4.7)
    aim = mathutils.Vector((0.25, 0.0, 4.1)) - cam.location
    cam.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.resolution_x = 540
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.eevee.taa_render_samples = 8
    except Exception:
        pass
    os.makedirs("/tmp/qa_nepalikit", exist_ok=True)
    scene.render.filepath = "/tmp/qa_nepalikit/facade.png"
    bpy.ops.render.render(write_still=True)
    print("nepalikit QA render ->", scene.render.filepath)

"""Self-check for bounce/render/setlib/pokhara_props.py.

    blender -b --factory-startup --python-exit-code 1 --python tests/test_pokhara_props.py
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "render", "setlib"))

import bpy
from sets import Batch
import pokhara_props as pkp

EXPECTED_KEYS = {
    "bark", "leaf_dark", "leaf_mid", "leaf_sun", "pine_a", "pine_b",
    "grass_root", "grass_tip", "grass_straw", "reed",
    "flower_w", "flower_y", "flower_p", "moss_stone", "lightstone",
    # built/man-made prop palette
    "wood", "darkwood", "sign_cream", "brick", "slate", "tin", "metal_dark",
    "rubber_dark", "glass_dark", "bulb_warm", "window_warm",
    "canvas_cream", "canvas_red", "canvas_teal", "canvas_blue", "canvas_white",
    "marigold", "terracotta", "kayak_red", "kayak_yellow", "kayak_teal",
    "vest_orange", "vest_red", "vest_blue", "cow_white", "cow_tan", "cow_dark", "rope",
    # K3/K4 sacred / water palette
    "stupa_white", "stupa_shade", "gold", "gold_bright", "brass", "flame", "diya_glow",
    "lotus_pad", "lotus_pink", "lotus_lav", "willow_a", "willow_b",
}

NEW_BUILDERS = {
    "ticket_kiosk", "kayak_rack", "lifejacket_rack", "cafe_umbrella", "lantern_bollard",
    "signpost", "trash_bin", "bazaar_arch", "bus_shelter", "street_cart", "rooftop_kit",
    "paraglider_v2", "bird_flock", "cow_v2", "street_dog", "parked_bus",
    "shanti_stupa", "aarati_pavilion", "weeping_willow", "lotus_patch", "floating_diya", "diyas",
}


def _batch_stats(B):
    verts = 0
    tris = 0
    lo = [1e9, 1e9, 1e9]
    hi = [-1e9, -1e9, -1e9]
    for m, (vs, fs) in B.parts.items():
        assert m is not None, "material cannot be None"
        assert len(vs) > 0 and len(fs) > 0, f"empty part for {m.name}"
        verts += len(vs)
        for v in vs:
            assert len(v) == 3 and all(math.isfinite(c) for c in v), f"non-finite vert {v}"
            for k in range(3):
                lo[k] = min(lo[k], v[k])
                hi[k] = max(hi[k], v[k])
        for f in fs:
            assert len(f) >= 3 and all(0 <= i < len(vs) for i in f), f"bad face {f}"
            tris += len(f) - 2
    assert verts > 0 and tris > 0, f"{B.name} produced empty geometry"
    return verts, tris, lo, hi


def _signature(B):
    return {
        m.name: (
            len(vs),
            len(fs),
            tuple(round(c, 5) for v in vs for c in v),
            tuple(tuple(f) for f in fs),
        )
        for m, (vs, fs) in B.parts.items()
    }


bpy.ops.wm.read_factory_settings(use_empty=True)

M = pkp.props_materials("pkp_t")
assert set(M.keys()) == EXPECTED_KEYS, f"palette keys mismatch: {set(M.keys()) ^ EXPECTED_KEYS}"
n_mats = len(bpy.data.materials)
M2 = pkp.props_materials("pkp_t")
assert len(bpy.data.materials) == n_mats, "props_materials duplicated materials on repeat call"
for k in EXPECTED_KEYS:
    assert M[k] is M2[k], f"material {k} not cached"
    assert ".0" not in M[k].name, f"unexpected suffix in {M[k].name}"

# Test every archetype individually for non-empty mesh, finite coords, ground contact near z=0, determinism.
cases = [
    ("broadleaf_tree", lambda B, s: pkp.broadleaf_tree(B, M, 0.0, 0.0, 0.0, scale=1.0, seed=s), (-0.15, 0.02), (5.5, 11.5)),
    ("pine_tree", lambda B, s: pkp.pine_tree(B, M, 0.0, 0.0, 0.0, scale=1.0, seed=s), (-0.15, 0.02), (6.5, 11.5)),
    ("shrub", lambda B, s: pkp.shrub(B, M, 0.0, 0.0, 0.0, scale=1.0, seed=s), (-0.12, 0.02), (0.6, 2.2)),
    ("grass_clump", lambda B, s: pkp.grass_clump(B, M, 0.0, 0.0, z=0.0, radius=0.45, count=14, height=0.48, seed=s), (-0.08, 0.01), (0.25, 0.90)),
    ("reeds", lambda B, s: pkp.reeds(B, M, 0.0, 0.0, z=-0.08, count=18, height=1.25, seed=s), (-0.14, -0.05), (0.75, 2.1)),
    ("wildflower_patch", lambda B, s: pkp.wildflower_patch(B, M, 0.0, 0.0, z=0.0, radius=0.9, count=8, seed=s), (-0.08, 0.01), (0.22, 0.85)),
    ("chautari_platform", lambda B, s: pkp.chautari_platform(B, M, 0.0, 0.0, z=0.0, size=5.2, seed=s), (-0.16, 0.02), (7.0, 14.0)),
]

summary = []
for name, fn, (min_z_lo, min_z_hi), (max_z_lo, max_z_hi) in cases:
    b1 = Batch(f"t_{name}_1")
    fn(b1, 42)
    v, t, lo, hi = _batch_stats(b1)
    assert min_z_lo <= lo[2] <= min_z_hi, f"{name} min z {lo[2]:.3f} outside [{min_z_lo}, {min_z_hi}]"
    assert max_z_lo <= hi[2] <= max_z_hi, f"{name} max z {hi[2]:.3f} outside [{max_z_lo}, {max_z_hi}]"

    # Determinism check for fixed seed.
    b2 = Batch(f"t_{name}_2")
    fn(b2, 42)
    assert _signature(b1) == _signature(b2), f"{name} is not deterministic for fixed seed"

    # Verify Blender object build works cleanly.
    obs = b1.build()
    assert len(obs) == len(b1.parts)
    for ob in obs:
        assert ob.type == "MESH" and len(ob.data.vertices) > 0 and len(ob.data.materials) == 1
        bpy.data.objects.remove(ob, do_unlink=True)
    summary.append(f"{name}:{v}v/{t}t/z[{lo[2]:.2f},{hi[2]:.2f}]")

# Test grass_field with z_fn, keep_clear_fn, and determinism.
bf1 = Batch("t_grass_field_1")
n1 = pkp.grass_field(
    bf1, M, (-6.0, -4.0, 6.0, 4.0),
    z_fn=lambda x, y: 0.05 * max(0.0, y),
    density=0.35, min_dist=0.9,
    keep_clear_fn=lambda x, y: abs(x) < 1.5 and abs(y) < 1.5,
    seed=77,
)
bf2 = Batch("t_grass_field_2")
n2 = pkp.grass_field(
    bf2, M, (-6.0, -4.0, 6.0, 4.0),
    z_fn=lambda x, y: 0.05 * max(0.0, y),
    density=0.35, min_dist=0.9,
    keep_clear_fn=lambda x, y: abs(x) < 1.5 and abs(y) < 1.5,
    seed=77,
)
assert n1 > 5, f"expected grass_field to place >5 clumps, got {n1}"
assert n1 == n2, f"grass_field clump count mismatch {n1} vs {n2}"
fv, ft, flo, fhi = _batch_stats(bf1)
assert -0.05 <= flo[2] <= 0.05, f"grass_field min z {flo[2]:.3f}"
assert _signature(bf1) == _signature(bf2), "grass_field is not deterministic"
fobs = bf1.build()
assert len(fobs) <= 3, f"grass_field should merge into <=3 material objects, got {len(fobs)}"
summary.append(f"grass_field:{n1}c/{fv}v/{ft}t/z[{flo[2]:.2f},{fhi[2]:.2f}]")

# Ensure broadleaf_tree actually uses 2-3 greens and pine_tree uses both pine materials.
bb = Batch("t_bl_mats")
pkp.broadleaf_tree(bb, M, 0.0, 0.0, 0.0, scale=1.0, seed=5)
bl_greens = {M[k] for k in ("leaf_dark", "leaf_mid", "leaf_sun") if M[k] in bb.parts}
assert len(bl_greens) >= 2, f"broadleaf_tree should use >=2 greens, got {len(bl_greens)}"

bp = Batch("t_pn_mats")
pkp.pine_tree(bp, M, 0.0, 0.0, 0.0, scale=1.0, seed=5)
assert M["pine_a"] in bp.parts and M["pine_b"] in bp.parts and M["bark"] in bp.parts, "pine_tree missing expected mats"

# Ensure no wildflowers left out when count is generous.
bw = Batch("t_wf_mats")
pkp.wildflower_patch(bw, M, 0.0, 0.0, 0.0, radius=1.0, count=24, seed=9)
wf_cols = {M[k] for k in ("flower_w", "flower_y", "flower_p") if M[k] in bw.parts}
assert len(wf_cols) >= 2, f"wildflower_patch should show varied flower colors, got {len(wf_cols)}"

# ---- T06 street/lakeside prop builders -------------------------------------------------
assert NEW_BUILDERS <= set(pkp.BUILDERS), f"BUILDERS missing: {NEW_BUILDERS - set(pkp.BUILDERS)}"
assert all(callable(fn) for fn in pkp.BUILDERS.values()), "BUILDERS has non-callables"

prop_cases = [
    ("ticket_kiosk", lambda B, s: pkp.ticket_kiosk(B, M, 0.0, 0.0, seed=s), (3.3, 3.8)),
    ("kayak_rack", lambda B, s: pkp.kayak_rack(B, M, 0.0, 0.0, seed=s), (2.6, 2.95)),
    ("lifejacket_rack", lambda B, s: pkp.lifejacket_rack(B, M, 0.0, 0.0, seed=s), (1.55, 1.9)),
    ("cafe_umbrella", lambda B, s: pkp.cafe_umbrella(B, M, 0.0, 0.0, seed=s), (2.7, 3.05)),
    ("lantern_bollard", lambda B, s: pkp.lantern_bollard(B, M, 0.0, 0.0, seed=s), (1.3, 1.55)),
    ("signpost", lambda B, s: pkp.signpost(B, M, 0.0, 0.0, seed=s), (2.15, 2.5)),
    ("trash_bin", lambda B, s: pkp.trash_bin(B, M, 0.0, 0.0, seed=s), (0.85, 1.0)),
    ("bazaar_arch", lambda B, s: pkp.bazaar_arch(B, M, 0.0, 0.0, seed=s), (6.9, 7.3)),
    ("bus_shelter", lambda B, s: pkp.bus_shelter(B, M, 0.0, 0.0, seed=s), (2.45, 2.85)),
    ("street_cart", lambda B, s: pkp.street_cart(B, M, 0.0, 0.0, seed=s), (1.0, 1.4)),
    ("rooftop_kit", lambda B, s: pkp.rooftop_kit(B, M, 0.0, 0.0, seed=s), (2.0, 2.35)),
    ("paraglider_v2", lambda B, s: pkp.paraglider_v2(B, M, 0.0, 0.0, seed=s), (3.3, 3.75)),
    ("bird_flock", lambda B, s: pkp.bird_flock(B, M, 0.0, 0.0, count=7, spread=5.0, seed=s), (0.6, 1.8)),
    ("cow_v2", lambda B, s: pkp.cow_v2(B, M, 0.0, 0.0, pose="rest", seed=s), (0.95, 1.45)),
    ("street_dog", lambda B, s: pkp.street_dog(B, M, 0.0, 0.0, pose="sit", seed=s), (0.55, 0.85)),
    ("parked_bus", lambda B, s: pkp.parked_bus(B, M, 0.0, 0.0, seed=s), (3.1, 3.4)),
]

peer_rows = []
for name, fn, (max_z_lo, max_z_hi) in prop_cases:
    b1 = Batch(f"t_{name}_1")
    fn(b1, 42)
    v, t, lo, hi = _batch_stats(b1)
    assert -1e-4 <= lo[2] <= 1e-4, f"{name} not grounded: min z {lo[2]:.4f}"
    assert max_z_lo <= hi[2] <= max_z_hi, f"{name} max z {hi[2]:.3f} outside [{max_z_lo}, {max_z_hi}]"
    assert t <= 6000, f"{name} tri budget exceeded: {t}"
    b2 = Batch(f"t_{name}_2")
    fn(b2, 42)
    assert _signature(b1) == _signature(b2), f"{name} is not deterministic for fixed seed"
    obs = b1.build()
    assert len(obs) == len(b1.parts)
    for ob in obs:
        assert ob.type == "MESH" and len(ob.data.vertices) > 0 and len(ob.data.materials) == 1
        bpy.data.objects.remove(ob, do_unlink=True)
    peer_rows.append(f"{name}:{v}v/{t}t/bbox[{hi[0]-lo[0]:.2f}x{hi[1]-lo[1]:.2f}x{hi[2]:.2f}]")
print("prop bboxes | " + " | ".join(peer_rows))

# yaw/translation is rigid: rotated prop keeps same height & z=0 ground, x/y bounds swap at 90 deg
bt = Batch("t_kiosk_yaw")
pkp.ticket_kiosk(bt, M, 10.0, -4.0, z=0.5, yaw=90.0, seed=0)
tv, tt, tlo, thi = _batch_stats(bt)
bk = Batch("t_kiosk_flat")
pkp.ticket_kiosk(bk, M, 0.0, 0.0, z=0.0, yaw=0.0, seed=0)
kv, kt, klo, khi = _batch_stats(bk)
assert abs(tlo[2] - 0.5) < 1e-5 and abs((thi[2] - tlo[2]) - (khi[2] - klo[2])) < 1e-4, "kiosk yaw/z not rigid"
assert abs((thi[0] - tlo[0]) - (khi[1] - klo[1])) < 1e-4, "kiosk 90deg yaw did not swap footprint axes"

# Optional args: variants build, stay grounded and respect part routing
bl = Batch("t_laundry")
br = Batch("t_roof_core")
pkp.rooftop_kit(br, M, 0.0, 0.0, seed=3, crates=False, laundry_B=bl)
assert bl.parts and br.parts and M["rope"] in bl.parts, "rooftop_kit laundry_B routing broken"
for bx in (br, bl):
    _batch_stats(bx)
br2 = Batch("t_roof_core2")
bl2 = Batch("t_laundry2")
pkp.rooftop_kit(br2, M, 0.0, 0.0, seed=3, crates=False, laundry_B=bl2)
assert _signature(br) == _signature(br2) and _signature(bl) == _signature(bl2), "rooftop_kit not deterministic"

for nm, fn in (
    ("umbrella_teal_4ch", lambda B: pkp.cafe_umbrella(B, M, 0.0, 0.0, color="teal", chairs=4)),
    ("umbrella_plain", lambda B: pkp.cafe_umbrella(B, M, 0.0, 0.0, color="blue", table=False, chairs=0)),
    ("cow_stand_white", lambda B: pkp.cow_v2(B, M, 0.0, 0.0, pose="stand", variant="white")),
    ("dog_stand", lambda B: pkp.street_dog(B, M, 0.0, 0.0, pose="stand")),
    ("paraglider_blue", lambda B: pkp.paraglider_v2(B, M, 0.0, 0.0, colors=("blue", "white"))),
    ("flock_3", lambda B: pkp.bird_flock(B, M, 0.0, 0.0, count=3, spread=3.0, seed=11)),
):
    bv = Batch(f"t_{nm}")
    fn(bv)
    _, _, vlo, vhi = _batch_stats(bv)
    assert -1e-4 <= vlo[2] <= 1e-4, f"{nm} not grounded: {vlo[2]:.4f}"
    if nm == "cow_stand_white":
        assert vhi[2] > 1.5, f"standing cow too short: {vhi[2]:.2f}"
    for ob in bv.build():
        bpy.data.objects.remove(ob, do_unlink=True)

# ---- K3/K4 world landmark / water props ------------------------------------------------
world_cases = [
    ("shanti_stupa", lambda B, s: pkp.shanti_stupa(B, M, 0.0, 0.0, scale=1.0, seed=s), (-1e-4, 1e-4), (29.0, 29.6), 6000),
    ("aarati_pavilion", lambda B, s: pkp.aarati_pavilion(B, M, 0.0, 0.0, seed=s), (-1e-4, 1e-4), (5.4, 5.8), 9000),
    ("weeping_willow", lambda B, s: pkp.weeping_willow(B, M, 0.0, 0.0, scale=1.0, seed=s), (-0.15, 0.01), (6.0, 7.6), 1500),
    ("lotus_patch", lambda B, s: pkp.lotus_patch(B, M, 0.0, 0.0, radius=3.0, seed=s), (0.02, 0.04), (0.2, 0.4), 1500),
    ("floating_diya", lambda B, s: pkp.floating_diya(B, M, 0.0, 0.0, seed=s), (0.02, 0.05), (0.28, 0.38), 600),
    ("diyas", lambda B, s: pkp.diyas(B, M, [(0.0, 0.0, s), (2.0, 1.0, s + 1)]), (0.02, 0.05), (0.28, 0.38), 1200),
]
world_rows = []
for name, fn, (min_z_lo, min_z_hi), (max_z_lo, max_z_hi), tri_cap in world_cases:
    b1 = Batch(f"w_{name}_1")
    fn(b1, 42)
    v, t, lo, hi = _batch_stats(b1)
    assert min_z_lo <= lo[2] <= min_z_hi, f"{name} min z {lo[2]:.3f} outside [{min_z_lo}, {min_z_hi}]"
    assert max_z_lo <= hi[2] <= max_z_hi, f"{name} max z {hi[2]:.3f} outside [{max_z_lo}, {max_z_hi}]"
    assert t <= tri_cap, f"{name} tri budget exceeded: {t} > {tri_cap}"
    b2 = Batch(f"w_{name}_2")
    fn(b2, 42)
    assert _signature(b1) == _signature(b2), f"{name} is not deterministic for fixed seed"
    obs = b1.build()
    assert len(obs) == len(b1.parts)
    for ob in obs:
        assert ob.type == "MESH" and len(ob.data.vertices) > 0 and len(ob.data.materials) == 1
        bpy.data.objects.remove(ob, do_unlink=True)
    world_rows.append(f"{name}:{v}v/{t}t/bbox[{hi[0]-lo[0]:.2f}x{hi[1]-lo[1]:.2f}x{hi[2]:.2f}]")
print("world props | " + " | ".join(world_rows))

# Guarded textures: kiosk sign + bus livery use flow images when present; missing livery falls back to paint.
for nm in ("ticket_kiosk", "parked_bus"):
    btx = Batch(f"t_tex_{nm}")
    getattr(pkp, nm)(btx, M, 0.0, 0.0, seed=0)
    tex_mats = [m for m in btx.parts if any(n.type == "TEX_IMAGE" for n in m.node_tree.nodes)]
    if (nm == "ticket_kiosk" and os.path.exists(os.path.join(ROOT, "assets", "textures", "flow", "26_sign_lodge.jpg"))) or \
       (nm == "parked_bus" and os.path.exists(os.path.join(ROOT, "assets", "textures", "flow", "30_bus_livery.jpg"))):
        assert len(tex_mats) >= (2 if nm == "parked_bus" else 1), f"{nm} missing textured card material"
        assert all(m.name.startswith("pkp_") for m in tex_mats), f"{nm} texture material name not deterministic"
    for ob in btx.build():
        bpy.data.objects.remove(ob, do_unlink=True)

bfb = Batch("t_bus_fallback")
pkp.parked_bus(bfb, M, 0.0, 0.0, livery="flow/__missing_livery__.jpg", seed=0)
assert M["canvas_red"] in bfb.parts, "parked_bus missing livery fallback to canvas_red"
_batch_stats(bfb)

# Emissive materials really emit (bulb + kiosk window).
for k in ("bulb_warm", "window_warm"):
    b = next(n for n in M[k].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    assert b.inputs["Emission Strength"].default_value > 0.0, f"{k} not emissive"

summary.append("props16_ok")
print("pokhara_props self-check OK | " + " | ".join(summary))

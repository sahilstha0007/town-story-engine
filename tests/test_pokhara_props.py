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

print("pokhara_props self-check OK | " + " | ".join(summary))

# S07 — Grass & vegetation: natural ground cover, reeds, trees, flowers

Status: planned · Depends on: S01 (grass ground + textures), S03 (new layout) · Commit: `pokhara realism S07: natural grass + vegetation`
Proofs: `proofs/realism/s07/` · Files: `bounce/render/setlib/pokhara_props.py` (new builder module, or inside `proplib.py`), `bounce/render/setlib/pokhara_ambience.py`, `bounce/render/sets.py` (only if a shared helper is needed)

## Goal

Ground cover reads as natural lakeside grass in warm dusk light — varied blade clumps with soft colour, taller reeds at the waterline, a few wildflowers in small patches, real trees with trunks and clustered crowns. No cones, no neon colours, no random confetti. (Earlier feedback: cone tufts read as clutter and Flow picture-grass cards read as fake — so the primary method is real blade geometry.)

## Current state

Ground = `tex_mat("amb_grass", "grass", tile=8, tint="#7c8f5e", mix 0.38)`; cones removed; 18 tiny flower spheres; 7 `lowpoly_pine` cone trees + 5 inland; no reeds.

## Do

1. **Grass clump builder** in new `setlib/pokhara_props.py`:
   - `grass_clump(B, cx, cy, radius, count, height, mats, seed, lean=0.25)` — each clump = 12–30 blades; a blade = thin tapered 3–4 segment strip (or crossed triangle pair) 0.02–0.05 wide, 0.25–0.75 tall, curved outward with random lean/twist; base colour darker (mat root), tip lighter (second material) or vertex-colour gradient; merge into **one batch mesh per zone** (not one object per clump).
   - Density mask per zone (dense near edge/rocks/posts, sparse/thin in open lawn, none on path/road/water).
   - `grass_field(B, zone, density_fn, seed, ...)` places clumps deterministically with `rng`, keep-clear checks against existing lane helpers.
2. **Zones on ambience** (after S03 layout): footpath verges and grass edge along the promenade parapet, around tree bases and lamp posts, knoll between houses and footpath, ghat shore edges (taller tufts 0.5–0.9), inland slope y 18–45 sparse (fade with distance to save polys). Keep the camera lanes, path to tea stall, stalls' front, and hero Bullet spot clear.
3. **Palette:** olive/straw greens — base `#55663a`, mid `#77874a`, tip `#9aa55f` / warm `#a89a58`; low saturation, matched to the ground texture tint `#7c8f5e`. Check under graded `dusk_real` (AgX + vivid) that it doesn't go neon or grey.
4. **Reeds at the shore/ghat:** tall thin blades (0.8–1.5) in 3–5 clusters where water meets stone/sand, slightly bent, darker olive/straw, placed in shallow water edge with the base below waterline; a couple of rocks (lathe/ico noise-displaced) with moss.
5. **Trees:** new `tree()` builder replacing `lowpoly_pine` on ambience:
   - trunk: tapered lathe with slight bend, bark material (`woodplank`/`trunk` tint);
   - branches: 3–5 main limbs (`tube` helper from S05 if available, else cylinders);
   - foliage: 8–16 overlapping flattened/noisy icospheres or cloud-clumps (displaced ico spheres) in 2–3 greens (dark `#2e4626`, mid `#3f5d2e`, sunlit `#5c7438`) forming a broad canopy for ficus/peepal; pine = stacked darker irregular tiers;
   - 3 species: peepal/ficus (iconic broad crown, 1–2 trees), pine (flank cluster), flowering shrub (small).
   - Trees on the flanks + 2 small ones on temple island; wind sway comes in S12 (name/register later or store pivots).
6. **Flowers:** small clumps (3–6 tiny petal quads/spheres on thin stems) in 2–3 patches near the ghat/verge, marigold orange/yellow by pots + a few pink/white; not scattered uniformly.
7. **Other sets:** helpers stay generic (params, no hardcoded ambience coords) so S15 reuses them.

## Gate

- **Close-up still** (temporary low camera on the footpath verge, 540×960): blades visible with colour/height variation, natural silhouette, no cone shapes, no card-like flatness.
- Shot 3 + 6 crops (verge & shore) and full 7-shot sheet: reads calmer and more natural than S00; no grass on road/path/water; no z-fighting.
- Trees read as trees at shot distance (silhouette) and look okay in shot 1/7.
- Frame time delta ≤ **+15 %** vs S03; object count reported (grass merged in ≤ ~8–12 objects, blades per zone count).
- R6/R15 grounding unaffected (cast_check on ambience).

## Risks

- Blade geometry can be heavy → keep blade count and segments modest; if EEVEE slows too much, cut inland slope density first, then blade segments.
- EEVEE Next alpha cards would need alpha-hashed; avoided by using geometry blades.
- Under AgX low-saturation greens can look olive-brown; tune with real frames (that's why the gate is a rendered close-up).

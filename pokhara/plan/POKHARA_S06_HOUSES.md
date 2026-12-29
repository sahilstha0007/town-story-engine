# S06 — Houses: architecture kit v2 (real facade depth)

Status: planned · Depends on: S01 (textures; can start on CC0 only if Flow tiles pending) · Commit: `pokhara realism S06: nepalikit architecture v2`
Proofs: `proofs/realism/s06/` · Files: `bounce/render/nepalikit.py`, `bounce/render/setlib/pokhara_ambience.py` (house list / flags), `bounce/render/sets.py` (only if a helper is needed)

## Goal

The house row reads as real Nepali lakeside architecture at street level: Newari shopfronts and ghar houses with true facade depth — recessed windows with timber frames and carved/traditional details, shutters, doors with lintels, balconies with railings and brackets, eaves with rafter ends, slate/tin roofs with ridges and overhangs, stone plinths and steps, awnings and layered signs. Tal Barahi temple reads as a proper tiered pagoda on its island. Far-shore hamlet stays cheap but believable.

## Current state

`nepalikit.py`: `materials(pfx, real=False)` (S2 real palette), `ghar(B, NM, x, y, w, d, floors, fh, kind, wall, sign, face, lit, seed, chimney)`, `far_house`, `hamlet` — box body + roof box + simple window boxes + door box + sign plane. `pokhara_ambience.py` calls `ghar` for 6 houses with kinds `shop`, `newari`, `ghar`.

## Do

1. **Keep the API compatible:** `ghar(B, NM, x, y, w, d, floors, fh, kind, wall, sign, face, lit, seed, chimney)` keeps working for other sets; add optional `detail=True`/real branch that builds the richer facade (auto-on when `NM` comes from `materials(..., real=True)` or via explicit param). Keep default path unchanged for non-Pokhara sets.
2. **New pieces in `nepalikit.py`:**
   - `_window(...)`: recessed opening (dark glass / lit pane with warm gradient or Flow `31_window_night` card, emissive only when `lit`), timber frame + sill, Newari carved lattice (tikijhya: a small grid of dark wood mullions + arched top for `newari`), shutters (painted green/teal panels, half-open variation by seed), small overhang/hood; sizes ~0.9–1.3 wide, 1.3–1.7 tall.
   - `_door(...)`: timber double door with panels, frame, threshold step (stone), carved lintel / torana for Newari; shop version = rolling shutter or open counter with goods.
   - `_balcony(...)`: Newari projecting timber balcony: floor slab on 4–6 carved brackets, turned balusters/rail, rooflet or eave above; width 2–3.5; only on Newari/shop upper floors.
   - `_eaves(...)`: overhanging roof (0.5–0.8 studs) with exposed joist ends (small dark timber blocks spaced along the wall), fascia board, optional bracket struts.
   - `_roof(...)`: slate roof (S01 `rooftile`/`64_slateroof` texture, 2–3 stepped slabs for profile), ridge cap (thin box along the top), tin roof variant (corrugated `tin` texture + `62_tin_rust`, ridge, 1–2 patch plates), chimney pipe.
   - `_shopfront(...)`: awning (sloped fabric/tin on thin rods), counter, sign board over the door (existing `pic_plane` sign textures), hanging goods/snacks strips, crates.
   - `_plinth(...)`: stone base course 0.5–0.7 high (S01 `stone`/`65_stonepave`, grime), 2–3 steps at the door, damp darkening.
   - wall dressing: alternating plaster/brick (plaster tinted from `NM` colour, brick texture showing at corners/upper floor), electric meter box + cable, drain pipe; vary per house by `seed`.
3. **Temple (`pokhara_ambience.py`):** Tal Barahi rebuilt as a two-tier pagoda: stone plinth + steps, whitewashed sanctum, tiered timber eaves (sloping roofs with upturned corners — segmented curved mesh or stacked beveled sheets), gilt finial (lathe, gold), carved struts under the eaves, small bells/prayer flags; keep footprint ~7×6 at the island contact.
4. **Ambience house row:** use the new details for the 6 houses (shop teal, newari, ghar ochre, shop rose, newari, ghar white); keep sign planes and marigold pots (pots become lathe/clay style if cheap); add balconies/awnings where they help composition (don't clutter shot 3).
5. **Hamlet/far_house:** keep cheap (roof caps + a few lit windows) but use S01 textures at distance; reduce count per S03.
6. **Budget:** join per-material within each house (avoid hundreds of tiny objects); record object count and frame time. Target ≤ +20 % vs S00.

## Gate

- Shot 3 A/B (old vs new) + close-up crop of two facades; one **1080×1920 / 8 spp** single frame of shot 3 for the detail check.
- Facade reads with depth: window recess/frames/shutters, door steps, balcony, eaves + joists, roof ridge, plinth grime; no z-fighting, no texture seams, no stretched textures on side walls.
- Oblique/back view sanity (no missing faces when camera pans or shot 7 sees the row from distance).
- Non-Pokhara set using `nepalikit.materials()` default + `ghar` renders identical (diff 0) — old path untouched.
- Object/frame-time numbers recorded (≤ +20 %).

## Risks

- Many sub-objects per window × 6 houses → keep detail as small joined batches per house (one mesh per material) or one batch for all windows/trims.
- Lit windows must not bloom into white blobs under AgX — emissive 1.2–2.2 with warm tint; check in graded frame.
- Texture orientation on box-projected trims (thin boxes) can look stretched → tile sizes per material calibrated; keep trim materials solid/tinted where tiling reads bad.

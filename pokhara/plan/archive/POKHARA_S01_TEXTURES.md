# S01 — Texture library: CC0 PBR + Flow bespoke tiles

Status: **done `71d5b63`** · Depends on: S00 · Commit: `pokhara realism S01: PBR texture library + Flow tiles`
Proofs: `proofs/realism/s01/`

## Goal

A real texture library the material helpers can pull by name: photo-scanned CC0 PBR families (albedo + normal + optional roughness) for the generic surfaces, and a small batch of AI/Flow tiles for the Nepali-specific surfaces that photo packs don't nail (weathered painted plaster, rusty tin, painted boat planks, slate roof, stone paving). Everything loadable through `box_tex_mat(kind=...)` / `tex_mat(kind=...)` without touching the old `tex_mat` code path.

## Part A — CC0 photo PBR sets (download, 2K JPEG, CC0 only)

Save into `assets/textures/` as `<kind>_col.jpg`, `<kind>_nrm.jpg` (and `<kind>_rough.jpg` when the source has it). Max 2K, JPEG quality ~90, total new size target < 50 MB. Record each file's source URL + license in `assets/textures/LICENSES.md`.

| Kind | Use | Candidate sources (verify CC0 + resolution before download) |
|---|---|---|
| `plaster` | plaster walls (tintable neutral) | Poly Haven `painted_plaster_wall`, `stucco`; ambientCG `Plaster001`–`Plaster007` |
| `rooftile` | slate / tiled roofs | Poly Haven `roof_tiles_*`, ambientCG `RoofingTiles*` |
| `terracotta` | jhingati / clay tile roofs | ambientCG `RoofingTiles*` clay variant, Poly Haven `clay_roof_tiles` |
| `woodplank` | boats, jetty, doors, shutters | Poly Haven `wood_planks`, `dark_wooden_planks`, `weathered_planks`; ambientCG `Planks*` |
| `tin` | corrugated tin roofs, stall roof | ambientCG `CorrugatedSteel*` (clean + rusty); Poly Haven `corrugated_iron` |
| `pebble` / `dirt_path` | shore, path, verge edges | existing `dirt` is fine; add `pebbles` (ambientCG `Ground037` / Poly Haven `pebbles`) |
| `moss_stone` | ghat stones near waterline | Poly Haven `mossy_rock` or reuse `stone` + grime/moss mix in shader |

Already on disk and kept: `brick`, `wood`, `slate`, `stone`, `dirt`, `concrete`, `grass`, `asphalt` (root) + `flow/18_brick`…`22_dirt` with normals.

**Optional roughness maps:** extend `_tex_paths(kind)` / `box_tex_mat` with `rough_tex=True` reading `<kind>_rough.jpg` (greyscale) mixed with the existing noise variation. Keep the param default `False` so S00 behaviour is unchanged unless requested.

## Part B — Flow bespoke tiles (user generates, Q10 batch)

Prompts to generate in Flow (square 1:1, 1K or 2K, count 1 each, **seamless tileable texture, flat top-down orthographic, neutral even light, no shadows, no objects, no text, no border**). Save as `assets/textures/flow/60_…65_….jpg`. Optionally also ask for a matching normal map or let Blender derive bump from luminance (keep it simple: colour only; box_tex_mat normal stays off for hand-added kinds unless a `_nrm` file exists).

- **`60_plaster_ochre.jpg`** — "Seamless tileable texture of an old weathered Nepali ochre/mustard lime-plaster wall, fine hairline cracks, subtle water stains and fading under the eaves, small patches of grey cement showing through, warm earthy yellow, photographic, flat even lighting, top-down, no objects, no text."
- **`61_plaster_teal.jpg`** — same wording with "faded teal / blue-green painted plaster, flaking paint, chalky patches, damp streaks".
- **`62_tin_rust.jpg`** — "Seamless tileable texture of corrugated galvanised iron roofing sheet with soft vertical ridges, dusty grey zinc with rust streaks and brown-orange corrosion around old nail heads, flat even lighting, top-down, no objects, no text."
- **`63_boatwood.jpg`** — "Seamless tileable texture of weathered painted wooden boat planks, old blue and cream peeling paint over warm brown timber grain, dry cracked wood, flat even lighting, top-down, no objects, no text." (one colour; the others are tinted in shader)
- **`64_slateroof.jpg`** — "Seamless tileable texture of Nepali slate roof tiles, overlapping blue-grey stone slates in irregular rows, weathered edges, a little moss in the joints, flat even lighting, top-down, no objects, no text."
- **`65_stonepave.jpg`** — "Seamless tileable texture of old stone paving slabs / ghat steps, worn grey-tan stones with tight joints, moss and damp darkening in crevices, flat even lighting, top-down, no objects, no text."

**Q10 Gate on images:** tileable when repeated 3×3 (no visible seam line), no baked shadows/highlights, no text, colour reads under `dusk_real`; reject and regenerate only the failing one.

## Do

1. Download + convert CC0 sets; write `LICENSES.md` entries (file, source URL, license).
2. Add optional `_rough` support in `_tex_paths` / `box_tex_mat` / `tex_mat` (additive, default off) if a downloaded set has a roughness map; otherwise keep noise roughness.
3. `nepalikit.materials(real=True)`: map `plaster` walls to `plaster` + Flow `60`/`61` for ochre/teal identity (tint mix tuned), `slate`/`tin` roofs to `rooftile`/`64` and `tin`/`62`, wood to `woodplank`.
4. `pokhara_ambience.py` material palette: `sand`→`pebble` mix or keep dirt, ghat/stone work to `65`, boats to `63` (boilerplate for S08).
5. **Swatch proof:** a small test render (`bounce/scenes/settest.py`-style throwaway or `--look dusk_real` on ambience) showing a swatch wall with each family at its planned tile scale, under `dusk_real`, plus a 3×3 tiling check sheet in Python.
6. Optional: if Flow tiles are not ready when S06/S08 need them, code must fall back to the CC0 family by checking file existence in `_tex_paths` (no crash).

## Gate

- `proofs/realism/s01/texture_sheet.jpg` (all families + 3×3 tiles), `swatches_dusk.jpg` (real render), `LICENSES.md` updated, total size reported.
- Missing-family fallback still works (temporarily rename one file → renders with tint, restored after).
- Old path unaffected (no changes to `tex_mat` default behaviour).

## Notes

- Keep it to these families; do not build a giant library. Anything not listed here uses the S00 set.
- User said "we will think about it" for textures — exact CC0 choices are confirmed at the start of this section (one short message to user with chosen packs/sizes before committing the download).

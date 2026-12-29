# S08 — Boats: rowboats v2, jetty, moorings, boatman

Status: planned · Depends on: S03 (new shoreline/jetty/temple), S01 (`63_boatwood` if generated) · Commit: `pokhara realism S08: rowboats + jetty v2`
Proofs: `proofs/realism/s08/` · Files: `bounce/render/proplib.py` (`_rowboat` + helpers), `bounce/render/setlib/pokhara_ambience.py` (jetty, boats, moorings), `bounce/clips/pokhara_ambience/story.py` only if boat prop names change (they must not)

## Goal

Phewa Tal's rowboats read as real painted wooden boats on the water (curved hull, visible planks/ribs, gunwale trim, oars, rope, anchor) and the jetty as real weathered timber. Boats sit *in* the water with a believable waterline; moored fleet is small and tidily clustered; gliding boats have a proper boatman.

## Current state

`_rowboat(k, hull, trim, man=False)` at `proplib.py` ~819: box slab bottom, two tilted boxes as sides, box transom, boxed bow stack, box thwarts, 2 cylinder oars, flat dark floor; names `rowboat`, `rowboat_red`, `rowboat_yellow`, `rowboat_blue`, `rowboat_man`, `rowboat_man_red`; length ~4.6, bow +y. Jetty in `pokhara_ambience.py`: 8 box planks, 8 posts, mast + bulb + point light. Fleet ~18 moored + 13 scattered.

## Do

### 1. Rowboat v2 (`_rowboat` rewrite, same names & footprint: bow +y, ~4.6 long, ~1.5 beam)

- **Hull via loft/stations:** define ~9 cross-sections along y from stern to bow: half-width (max ~0.75 amidships, tapering to ~0.25 at stern, ~0.06–0.12 pointed/plumb prow), sheer height rising toward bow (~0.95 at bow, ~0.75 stern), keel/rocker profile rising at both ends (~0.05 at ends, −0.08 amidships), slight flare. Build inner + outer skin (or solidify thickness ~0.05), so the gunwale edge reads as real wood thickness and the interior is a real cavity.
- **Details:** gunwale rail strip following the sheer, painted trim band (white/red or second colour) near the rail, 6–8 ribs (curved strips on the inner hull), 3 thwarts (plank benches at z ~0.70), floor boards, stem post at bow, small deck/triangle at bow with mooring ring, stern transom board painted with hull colour + trim, painted name stripe (optional simple band).
- **Sitting in water:** hull waterline at ~0.22–0.28 above keel → build at origin then set boats z so water plane cuts at the right draft (currently boats at z=−0.02; recompute for v2).
- **Oars:** `oar()` builder: tapered shaft (tube), flat blade with rounded tip, leather collar; 2 oars resting in oarlocks (thole pins / rope loops) or held by boatman; spare oar along the floor.
- **Mooring kit:** bow rope from ring to post (short tube) for moored boats, rope coil in bow (torus stack), stone anchor / small buoy (lathe/octagon), optional folded tarp or basket.
- **Materials:** outer hull paint (blue `#2f6f8f`, red `#a5372c`, yellow `#d39a2c`, plus teal/green variant) over S01 `63_boatwood`/`woodplank` with worn edges (mix paint colour with wood at noise mask or simple roughness/bump variation); interior weathered wood; trim paint; dark wet wood near keel; rope mat (roughness 0.95, beige).
- **Boatman** (`man=True`): keep blocky figure, seated on stern thwart, hands on oars, torso leaning slightly; check R6 pose and R15 fit (S13).

### 2. Jetty v2 (`pokhara_ambience.py`)

- Individual deck planks (0.22–0.3 wide, small gaps 0.02–0.04, slight length jitter and height jitter ±0.01) on two stringers; posts every ~3.5 studs with rope lashing (torus wrap), cross-bracing X on taller outer posts, dark wet band at/below waterline (`z < 0.35`), top caps; end platform 2.6×2.4 with ladder steps into the water on one side; lantern post at the end (reuse lamp builder from S11 if already there, or simple bracket + bulb); mooring cleats. Length per S03 (~y −10.5 → −28/−30).
- Use `box_tex_mat` wood/darkwood textures; shared materials.

### 3. Placement in `pokhara_ambience.py`

- Moored fleet per S03 declutter: 2 clusters of 2–3 boats alongside the jetty + 1–2 pulled onto the shore edge (tilted, resting on sand/promenade edge) + 1–2 moored near shore; yaw varied naturally (±6–12°). Delete the rest.
- Gliding boats (story.py BOATS): 2 boats, names `rowboat_man`, `rowboat_man_red`, stay on open water in the new lake; set z so they float at the waterline; wake is S12's job (optional).
- Make sure the boats don't overlap the jetty posts or each other; check from shot 2 and 6 cameras.

### 4. Proofs

- Prop sheet: boat 3 views (side, 3/4, top) + close-up of bow/oars, one floating on a water-coloured plane at dusk lighting.
- In-scene crops: shots 2 and 6 (jetty + moored cluster + gliding boat), shot 1/7 wide.
- `REPORT.md`: object count, prop tri estimate, frame time delta, waterline z values used.

## Gate

- Boat reads as a real painted wooden rowboat in crops: visible interior ribs/thwarts, gunwale, pointed prow, oars, rope; no z-fighting; sits in the water (no floating above or sunk below the waterline).
- Jetty reads as timber pier with individual planks, posts, wet bases; lantern present; no gaps showing missing faces.
- Prop names unchanged (`rowboat`, `rowboat_red`, `rowboat_yellow`, `rowboat_blue`, `rowboat_man`, `rowboat_man_red`); gliding paths still on water.
- Frame time ≤ **+15 %** vs S03; no missing textures; old `proplib` build callers unaffected.

## Risks

- Gliding boats + bob (S12) will parent to an empty — keep boat root transform predictable (origin at waterline centre, not at hull base).
- Loft mesh normals can flip → recalc normals outside, check backface culling in EEVEE (materials are not backface-culled by default, but lighting needs correct normals).
- Reflection of boats on water depends on S04; fine if subtle.

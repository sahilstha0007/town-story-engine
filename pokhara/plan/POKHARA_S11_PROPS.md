# S11 — Props & set dressing (curated, not cluttered)

Status: planned · Depends on: S03 (layout), S08 (jetty), optionally S06/S07 builders · Commit: `pokhara realism S11: curated props + tea stall + paragliders`
Proofs: `proofs/realism/s11/` · Files: `bounce/render/setlib/pokhara_ambience.py`, `bounce/render/setlib/pokhara_props.py` (new builders), `bounce/render/proplib.py` (if a prop belongs in the shared lib), reused Flow assets `23–29, 31–34, 32–34, 27`

## Goal

The signature details read as a real busy-but-clean lakeside: an inviting tea stall with kettle steam, slender lamp posts with warm lanterns, prayer-flag strings as leading lines, paragliders with real canopy cells over the lake, a couple of resting cows out of hero lanes, a few posters/signs placed with intent. No confetti, no duplicate junk, no overlapping hero lanes.

## Current state

Tea stall: box counter + box pillars + box tin roof + sign planes + box kettle/glasses + boxes as steam + marigold garland boxes + point light. Lamps: 15 box poles + sphere bulbs + 5 point lights. Flags: 3 strings of boxes (20/22/22). Paragliders: `_paraglider` = 7 boxes arc + 2 box lines + box pilot. Cows: `_cow` boxes. Birds: 4 box pairs. Motes: 34 tiny cubes (dusk). Pines: cones (S07 replaces). Poster assets 32–34 unused.

## Do

### 1. New builders (in `pokhara_props.py` or `proplib.py`)

- **`tea_stall(...)`**: timber counter with plank fascia + shelves, corrugated tin roof (S01 tin texture) with slight overhang + ridge + support poles, cloth or tin awning, counter-top details (kettle lathe + spout, thermos row, steel glasses, jars with snacks, stacked cups), hanging snack strips + marigold garland (small spheres/leaf strips), wooden bench + 2 stools, menu board (Flow 28/29) and main sign (`23_sign_tea`), warm bulb under roof with point light, steam source anchor (S12 adds wisp), small crate/storage box at the back.
- **`lamp_post(...)`**: slender dark cast-iron pole (lathe/cylinder tapered) with base plinth, decorative collar rings, curved bracket arm (tube) holding a lantern housing (glass panels + cap + finial) with warm emissive core + point light; height ~3.6–4.0. One builder for promenade (hanging lantern) and footpath variant.
- **`church? no`** — skip.
- **`prayer_flags(start, end, count, sag, colours, sag_fn)`**: catenary curve, string (thin tube), each flag a small slightly-curved quad/cloth (two-sided, 5 colours in Tibetan order blue/white/red/green/yellow) with its own origin at the top edge for S12 sway; bunting variant for colour strings.
- **`paraglider(...)`**: arc canopy of ~13–15 inflated cells (curved wing profile with chord and thickness, colour bands per cell, slight cell rib grooves), edge lines/risers (thin tubes) to two harness straps, pilot seated in harness (rounded blocky/figure); keep small at distance, readable silhouette. Name/tag objects for S12 path motion.
- **`cow(...)`**: keep blocky-engine-compatible but softer: rounded body/head/legs (subdivided boxes or lathe-ish ellipsoids), horns, ears, tail tuft, coat colours warm off-white/brown/dark; 1 standing + 1 resting, placed on green away from hero lanes.
- **`bird_flock(...)`**: simple bird mesh (body + 2 wing quads) — S12 animates wings.
- **`poster_plane(...)`** helper wrapping `pic_plane`/`pic_mat` with poster/sign textures.
- **Shared props for the other 10 sets (built here once, placed in S15):**
  - **`bench(...)`** — timber-slat + carved/cast legs lakeside bench, seat height ~0.55 (R6/R15 sit in S13); used by `pokhara_bench` hero + promenade.
  - **`bus_shelter(...)`** — posts, corrugated roof, bench seat, small sign board.
  - **`street_cart(...)`** — vendor cart: box tray, 2 spoked wheels (reuse S05 `spoke_wheel`), canopy awning, fruit/jar boxes.
  - **`rooftop_kit(...)`** — water tank (cylinder/lathe on steel stand), clothesline posts + sagging rope + hanging cloth strips (sway-ready for S12), pots/planters, satellite/dish optional.
  - **`prayer_flags`** is reused by pagoda/village/bench; **`paraglider`** by maidan/bench/sarangkot.

### 2. Composite the ambience set pieces (coordinate with S03 list)

- Tea stall at (3.5, 6.1) with the new build, front facing promenade as before; keep sign readable in shot 4 and back sign visible from lake side if composition uses it.
- Lamps: 4–5 promenade + 3 footpath (per S03 count) — place them at composition anchors (leading into the jetty, framing the stall, along promenade), point lights intensity 30–45 W equivalent tuned so pools read warm on paving without blowing out.
- Flag strings: jetty mast → promenade lamp post, and one across-road eave string (as lines, not walls of flags): 20–24 flags each, smaller size 0.20–0.24 so they read as flags not confetti. Register for S12 sway.
- Paragliders: 2 (or 3 well separated) at z 18–26 over the lake (valid for the bigger lake), varied canopy colours (red/gold, blue/white, teal/ochre); S12 gives them circular paths.
- Posters/signs: `27_sign_guest` on guesthouse (newari/ghar), `32_poster_festival`, `33_poster_movie`, `34_posters_small` on 2–3 wall spots/poles; `31_window_night` used in S06/S11 windows only if S06 didn't already.
- Remove: stray motes (none), duplicate birds, anything listed in S03 declutter not already applied.
- **Dressing audit table** in `REPORT.md`: every visible object family, count, location, purpose; anything without purpose is removed.

### 3. R6/R15 interaction spots

- Bench (promenade) heights usable by R6 + R15 (verify in S13 harness; adjust if needed).
- Tea stall counter height ~1.1 and stool height ok for both seated/standing.

## Gate

- 7-shot A/B sheet vs S03: same or fewer distractions, richer hero details; stall crop, lamp crop, paraglider crop, flag-string crop (preview res).
- No floating/intersecting props; lamps' light pools visible but not blown; flags not a solid wall.
- Object count and frame time recorded (≤ **+15 %** vs S03; if exceeded, drop far-detail first).
- S12 hooks exist (flag/quasi-sway names or registry ready) — no motion required yet.

## Risks

- Point lights × several lamps can cost render time and bloom; keep ≤ 5–6 lights and moderate radius/energy.
- Flags as individual planes → object count; join string+flags per span but keep each flag's top-edge pivot via vertex group or per-flag object for sway (S12 can also sway via shared vertex group/shape key; choose simplest).
- Paraglider cells are the one place where complex geometry pays off only if the silhouette reads at 540×960 — check distance size first.

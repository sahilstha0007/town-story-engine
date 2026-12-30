# Pokhara 2.5D — Google Flow Generation Queue

_23 Dec 2026 · Google AI Pro · Flow project: `Pokhara 2.5D Plates` · Downloads: `Downloads\pokhara-flow\`_

## How this queue works
Run **one batch** → download files with the exact names below → tell me "Q# done" → I verify (dimensions, peak shape, magenta keying, tile seams, text zoom) and integrate → you say **go** → next batch. No batch starts until the previous passes its gate.

**Global rules:** heroes/signs = Nano Banana 3 native 2K · everything else = Nano Banana 2.1 → upscale winners only to 2K · sprites always on pure magenta `#FF00FF` · textures always "seamless, edges wrap" · plates always "empty scene, no people, no text" unless the item is a sign/poster.

**Ingredient (upload once):** `flow-inputs/peakref_hero.jpg` (in this folder) → tag as `@peakref`. All Batch Q1/Q3 prompts say "keep the same fishtail peak shape as @peakref".

---

## Q1 — Dusk hero plate FIRST · NB3 · 2K · 16:9 · Count 4 (pick best)
- [ ] `01_peak_dusk.jpg`
> Cinematic painted backdrop, empty scene, no people, no text: snow-covered fishtail peak Machhapuchhre center-right at dusk, keep the same fishtail peak shape as @peakref, purple-pink-orange gradient sky, warm golden light on the snow, layered dark foothills, calm lake band across the bottom third with a soft reflection, flat painted clouds, clear empty sky space in the top-right corner, photoreal-painterly, wide 16:9 composition.

**Gate:** peak-shape overlay vs reference bench frame + moon space top-right + lake band bottom third.

## Q2 — Magenta key test · NB 2.1 · Count 1–2
- [ ] `02_moon_magenta.jpg` (1:1)
> A single full moon with a soft glowing halo, perfectly centered on a flat solid pure magenta background hex FF00FF, lots of empty magenta margin around it, no stars, no text, no clouds.
- [ ] `03_cloud_puff_pink.jpg` (21:9)
> One fluffy painted cloud puff cluster, soft pink-orange dusk color, centered on a flat solid pure magenta background hex FF00FF, wide empty magenta margins around it, no other clouds, no text.

**Gate:** key out magenta → clean alpha edges, no fringe/shadow.

## Q3 — Other three times · NB3 · 2K · 16:9 · Count 4 each
- [ ] `04_peak_morning.jpg`
> Cinematic painted backdrop, empty scene, no people, no text: snow-covered fishtail peak Machhapuchhre center-right at dawn, keep the same fishtail peak shape as @peakref, pink-orange alpenglow on the snow, soft mist band over the lake, layered green foothills, calm mirror lake band across the bottom third with the peak's clear reflection, flat painted pink clouds, clear empty sky space in the top-right corner, photoreal-painterly, wide 16:9 composition.
- [ ] `05_peak_day.jpg`
> Cinematic painted backdrop, empty scene, no people, no text: snow-covered fishtail peak Machhapuchhre center-right at clear midday, keep the same fishtail peak shape as @peakref, bright blue sky with two small white clouds, crisp white snow, layered bright green foothills, turquoise lake band across the bottom third with gentle sparkle, clear empty sky space in the top-right corner, photoreal-painterly, wide 16:9 composition.
- [ ] `06_peak_night.jpg`
> Cinematic painted backdrop, empty night scene, no people, no text: snow-covered fishtail peak Machhapuchhre center-right under a deep blue starry sky with a faint milky way band, keep the same fishtail peak shape as @peakref, moonlit snow, dark foothills, still lake band across the bottom third with a faint reflection, clear empty sky space in the top-right corner, photoreal-painterly, wide 16:9 composition.

**Gate:** same framing as Q1 (peak position matches within tolerance), only light changes.

## Q4 — Skies + sprites + silhouettes · NB 2.1 · Count 1–2 · upscale winners 2K
- [ ] `07_sky_morning.jpg` (16:9)
> Empty dawn sky only, no ground, no mountains: smooth gradient from deep rose-pink at the bottom to soft teal-blue at the top, a few thin painted pink clouds near the bottom, clean and calm, painterly, nothing else in frame.
- [ ] `08_sky_day.jpg` (16:9)
> Empty daytime sky only, no ground, no mountains: rich clear blue gradient, lighter toward the bottom, two small soft white clouds, clean and calm, painterly, nothing else in frame.
- [ ] `09_sky_dusk.jpg` (16:9)
> Empty dusk sky only, no ground, no mountains: smooth gradient from warm orange at the bottom through pink to deep purple-blue at the top, soft painted clouds tinted pink-orange near the bottom, clean and calm, painterly, nothing else in frame.
- [ ] `10_cloud_streak_pink.jpg` (21:9, magenta)
> One long thin painted cloud streak, soft pink-orange dusk color, centered horizontally on a flat solid pure magenta background hex FF00FF, wide empty magenta margins above and below, no other clouds, no text.
- [ ] `11_cloud_wisp_pink.jpg` (21:9, magenta)
> One delicate thin wispy painted cloud wisp, pale pink, centered on a flat solid pure magenta background hex FF00FF, wide empty magenta margins around it, no other clouds, no text.
- [ ] `12_cloud_streak_white.jpg` (21:9, magenta)
> One long thin painted cloud streak, clean white, centered horizontally on a flat solid pure magenta background hex FF00FF, wide empty magenta margins above and below, no other clouds, no text.
- [ ] `13_cloud_puff_white.jpg` (21:9, magenta)
> One fluffy painted cloud puff cluster, clean white with soft grey underside, centered on a flat solid pure magenta background hex FF00FF, wide empty magenta margins, no other clouds, no text.
- [ ] `14_cloud_wisp_white.jpg` (21:9, magenta)
> One delicate thin wispy painted cloud wisp, white, centered on a flat solid pure magenta background hex FF00FF, wide empty magenta margins around it, no other clouds, no text.
- [ ] `15_glint_strip.jpg` (21:9)
> A horizontal strip of golden sparkle glints on dark water, seen from slightly above, warm dusk light reflections scattered across the surface, graphic painted style, no objects, no text, edge to edge water texture.
- [ ] `16_skyline_city.jpg` (21:9, magenta)
> A row of distant city building silhouettes in muted blue-grey, flat graphic painted style, windows as tiny pale dots, bottom edge of the buildings in a straight horizontal line, on a flat solid pure magenta background hex FF00FF, no text.
- [ ] `17_hills_silhouette.jpg` (21:9, magenta)
> A rolling green hill silhouette ridge, flat graphic painted style, smooth layered hills getting darker toward the front, straight bottom edge, on a flat solid pure magenta background hex FF00FF, no text, no trees.

**Gate:** all magenta items key clean; silhouettes have straight bottom edges; glint tiles horizontally.

## Q5 — Seamless textures · NB 2.1 · 1:1 · Count 2 each
- [ ] `18_brick.jpg`
> Seamless tileable texture of an old Nepali red brick wall, worn mortar joints, subtle weathering and color variation, perfectly flat even lighting, straight-on flat surface filling the whole frame, edges wrap seamlessly, no perspective, no objects, no text.
- [ ] `19_wood.jpg`
> Seamless tileable texture of weathered wooden planks, warm brown tones, visible grain and knots, perfectly flat even lighting, straight-on flat surface filling the whole frame, edges wrap seamlessly, no perspective, no objects, no text.
- [ ] `20_slate.jpg`
> Seamless tileable texture of dark grey-blue slate roof shingles, layered rows, subtle moss in the joints, perfectly flat even lighting, straight-on flat surface filling the whole frame, edges wrap seamlessly, no perspective, no text.
- [ ] `21_stone.jpg`
> Seamless tileable texture of rough grey stone blocks with dark mortar joints, perfectly flat even lighting, straight-on flat surface filling the whole frame, edges wrap seamlessly, no perspective, no objects, no text.
- [ ] `22_dirt.jpg`
> Seamless tileable texture of a worn dirt footpath, packed earth with small pebbles and sparse grass flecks at the edges, perfectly flat even lighting, straight-on flat surface filling the whole frame, edges wrap seamlessly, no perspective, no text.

**Gate:** mirror-tile seam test (I wrap-repair small seams here).

## Q6 — Signs, bus, posters, window · NB3 · 2K · Count 2 each (text zoom-verified)
- [ ] `23_sign_tea.jpg` (4:1)
> A weathered Nepali tea shop signboard, bold Devanagari text reading 'चिया पसल' in cream letters on a deep red board, slightly worn painted wood, straight-on flat front view filling the frame, no other text.
- [ ] `24_sign_food.jpg` (4:1)
> A weathered Nepali snack house signboard, bold Devanagari text reading 'खाजा घर' in cream letters on a deep green board, slightly worn painted wood, straight-on flat front view filling the frame, no other text.
- [ ] `25_sign_momo.jpg` (4:1)
> A weathered Nepali restaurant signboard, bold Devanagari text reading 'मोमो हाउस' in yellow letters on a dark blue board, slightly worn painted wood, straight-on flat front view filling the frame, no other text.
- [ ] `26_sign_lodge.jpg` (4:1)
> A weathered Nepali lodge signboard, bold Devanagari text reading 'लज' in white letters on a teal board with a small painted mountain icon, slightly worn painted wood, straight-on flat front view filling the frame, no other text.
- [ ] `27_sign_guest.jpg` (4:1)
> A weathered Nepali guest house signboard, bold Devanagari text reading 'गेस्ट हाउस' in white letters on a maroon board, slightly worn painted wood, straight-on flat front view filling the frame, no other text.
- [ ] `28_stall_board.jpg` (4:3)
> A hand-painted Nepali tea stall board, Devanagari text reading 'चिया • कफी • खाजा' in cream on dark wood, a small painted teapot icon at the left, warm worn colors, straight-on flat front view filling the frame, no other text.
- [ ] `29_stall_menu.jpg` (1:1)
> A small handwritten Nepali tea stall menu card on stained paper, short Devanagari lines reading 'चिया २०', 'कफी ३०', 'मोमो १००', 'समोसा २५', pencil handwriting, straight-on flat front view filling the frame, no other text.
- [ ] `30_bus_livery.jpg` (21:9)
> Side view of a white Nepali intercity bus with a blue stripe along the windows and red trim, dark tinted windows in a row, small Devanagari text 'पोखरा' near the front door, clean flat illustration style, vehicle centered with plain pale background, no people, no other text.
- [ ] `31_window_night.jpg` (4:5)
> View through an old wooden window at night: a full moon and stars over dark green hills, deep blue sky, warm wooden window frame visible at the edges, cozy painterly mood, no people, no text.
- [ ] `32_poster_festival.jpg` (3:4)
> A colorful Nepali festival poster, bold Devanagari headline text reading 'पोखरा महोत्सव' at the top, illustrated mountains, lake and prayer flags below, flat graphic poster style, straight-on flat front view filling the frame, no other text.
- [ ] `33_poster_movie.jpg` (3:4)
> A vintage Nepali cinema poster, dramatic painted illustration of a hero and heroine against Himalayan mountains, bold Devanagari title text reading 'माया' at the bottom, flat graphic poster style, straight-on flat front view filling the frame, no other readable text.
- [ ] `34_posters_small.jpg` (3:4)
> Three small weathered paper notices taped on a rough stone wall, simple bold Devanagari headlines, faded colors, flat graphic style, straight-on flat front view filling the frame, no people.

**Gate:** every Devanagari string legible at 100% zoom; broken letterforms → regenerate that item only.

## Q7 — Foreground cards · NB 2.1 · magenta · Count 1–2
- [ ] `35_grass_a.jpg` (21:9)
> A dense fringe row of tall green grass blades growing along the bottom edge, photoreal, rising from the bottom of the frame, everything above the grass on a flat solid pure magenta background hex FF00FF, no ground visible, no text.
- [ ] `36_grass_b.jpg` (21:9)
> A dense fringe row of tall meadow grass with seed heads along the bottom edge, photoreal, rising from the bottom of the frame, everything above the grass on a flat solid pure magenta background hex FF00FF, no ground visible, no text.
- [ ] `37_grass_c.jpg` (21:9)
> A dense fringe row of lush green grass blades and small leaves along the bottom edge, photoreal, rising from the bottom of the frame, everything above the grass on a flat solid pure magenta background hex FF00FF, no ground visible, no text.
- [ ] `38_flowers_a.jpg` (1:1)
> A small cluster of wildflowers with green stems and leaves, white and yellow blossoms, centered on a flat solid pure magenta background hex FF00FF, generous empty magenta margin around it, no text.
- [ ] `39_flowers_b.jpg` (1:1)
> A small cluster of wildflowers with green stems and leaves, pink and purple blossoms, centered on a flat solid pure magenta background hex FF00FF, generous empty magenta margin around it, no text.
- [ ] `40_terraces.jpg` (21:9, magenta)
> Layered green terrace field bands on a hillside, flat graphic painted style, horizontal curved bands getting lighter with distance, straight bottom edge, on a flat solid pure magenta background hex FF00FF, no text, no buildings.

**Gate:** keyed cards read at foreground scale in a close-up proof frame.

## Status log
- Queue created 23 Dec 2026. Awaiting Q1.
- **23 Dec 2026: Q1–Q7 GENERATED + INTEGRATED.** 97 Flow images verified (heroes 2720×1530, signs 4096×1024, Devanagari legible); 40 winners in `flow-final/` (magenta keyed alpha, texture normals generated), copied to engine `assets/textures/flow/` + brick/wood/slate/stone/dirt col/nrm at root. Wired into bench/lakeside/village/stall/city + NEW pagoda/sarangkot sets; `pic_mat/pic_plane` helpers in engine `sets.py`; `cinematic_warm` default style wired through `make_video.py _render` + `settings.json` (verified in render command). TP3.5 polish same day: paragliders, boat fleets, garlands, festoons, café dressing, Nepali lattice houses; grass dialed stylized/artificial (picture cards removed). All sets settest-verified; sheets in `proofs/engine-town/`. Story direction locked: pilot twist one-sided ("Bench Ma Eklo" / pilot variant in STORY_SKETCH) — see `TOWN_PHASES.md`.

---

## Q8 - Vertical 9:16 hero backdrops for the bench / lakeside (pilot look match) - NB3 - 2K - 9:16 - Count 4 each
_Why: the landscape 16:9 plates are cropped to the middle 43% in the vertical frame, so the peak fills the top and there is no open sky for the moon at upper-right like the reference. These portrait plates put the peak in the lower-left third and open the sky for the engine moon sprite (moon is NOT in the plate). Same framing across all four; only light changes. Use `@peakref` for shape._

- [ ] `41_peak_dusk_9x16.jpg` (9:16)
> Cinematic painted backdrop, empty scene, no people, no moon, no text: vertical 9:16 composition. Snow-covered fishtail peak Machhapuchhre (same shape as @peakref) small in the lower-left third, summit around one third from the bottom, warm golden-pink alpenglow on the snow, dark layered foothills and a calm lake band along the bottom fifth. Huge dusk sky filling the top two thirds: deep teal-blue at the top (#4a7189) fading through dusty mauve-pink to a warm cream-gold glow low on the right, chunky flat painted pink and peach clouds floating in the middle sky, soft warm haze. Photoreal-painterly, crisp peak detail, lots of clean sky.
- [ ] `42_peak_night_9x16.jpg` (9:16)
> Cinematic painted backdrop, empty night scene, no people, no moon, no text: vertical 9:16 composition, exactly the same framing as 41_peak_dusk_9x16. Snow-covered fishtail peak Machhapuchhre (same shape as @peakref) small in the lower-left third under cool blue moonlit snow, dark navy foothills, still lake band along the bottom fifth with a faint reflection. Huge deep-navy night sky (#061228 at the top) filling the top two thirds: dense pin-sharp stars, a vivid diagonal Milky Way band glowing softly in the upper-left sky, a thin wispy pale cloud band at the mountain base, and clean dark empty star field in the upper-right sky (moon is added later by the engine, do not paint a moon). Photoreal-painterly.
- [ ] `43_peak_morning_9x16.jpg` (9:16)
> Cinematic painted backdrop, empty scene, no people, no moon, no text: vertical 9:16 composition, exactly the same framing as 41_peak_dusk_9x16. Snow-covered fishtail peak Machhapuchhre (same shape as @peakref) small in the lower-left third with soft pink-orange alpenglow, layered green foothills, calm mirror lake band along the bottom fifth. Huge fresh dawn sky filling the top two thirds: pale blue at the top fading to soft peach-pink at the horizon, a few thin painted pink clouds, clear and calm. Photoreal-painterly.
- [ ] `44_peak_day_9x16.jpg` (9:16)
> Cinematic painted backdrop, empty scene, no people, no moon, no text: vertical 9:16 composition, exactly the same framing as 41_peak_dusk_9x16. Snow-covered fishtail peak Machhapuchhre (same shape as @peakref) small in the lower-left third, crisp white snow, bright green foothills, turquoise lake band along the bottom fifth. Huge clear midday sky filling the top two thirds: rich blue gradient getting lighter toward the horizon, two small soft white clouds, bright and clean. Photoreal-painterly.

**Gate:** all four share the same peak position/size within tolerance (overlay check); sky at top matches the sampled reference hues (dusk top teal-blue, night top #061228 with Milky Way clearly brighter than sky); night upper-right sky clean for the engine moon; no baked moon, no people, no text. Integrate as portrait backdrop planes in `pokhara_bench.py` / `pokhara_lakeside.py` (keep the landscape plates for city/village/pagoda/sarangkot).

---

## Q9 — New-place boards (optional: generate only for the sets that get kept) · NB3 · 2K · 4:1 · Count 2 each (text zoom-verified)
Signs only. The sets themselves (maidan, Seti bridge, rooftop, houses, props, flags, paragliders) are built in code; the tea shack reuses `23_sign_tea` / `28_stall_board` and the guesthouse reuses `27_sign_guest`, so nothing here is required for a first render.
- [ ] `45_sign_paragliding.jpg` (4:1) — maidan landing board
> A weathered Nepali painted signboard at a paragliding landing field, bold Devanagari text reading 'प्याराग्लाइडिङ' in cream letters on a sky-blue board, a small painted white paraglider wing icon at the left, slightly worn painted wood, straight-on flat front view filling the frame, no other text.
- [ ] `46_sign_rooftop.jpg` (4:1) — rooftop café board
> A weathered Nepali painted signboard for a rooftop café, bold Devanagari text reading 'छत क्याफे' in cream letters on a deep maroon board, a small painted steaming tea cup icon at the left, slightly worn painted wood, straight-on flat front view filling the frame, no other text.
- [ ] `47_sign_seti.jpg` (4:1) — Seti viewpoint board
> A weathered Nepali painted signboard at a river viewpoint, bold Devanagari text reading 'सेती नदी' in white letters on a teal board, a small painted wave icon at the left, slightly worn painted wood, straight-on flat front view filling the frame, no other text.
- [ ] `48_sign_buspark.jpg` (4:1) — bus park board
> A weathered Nepali painted signboard at a bus park, bold Devanagari text reading 'बस पार्क' in white letters on a deep green board, a small painted bus icon at the left, slightly worn painted wood, straight-on flat front view filling the frame, no other text.
- [ ] `49_sign_cloth.jpg` (4:1) — bazaar cloth shop board
> A weathered Nepali painted shop signboard, bold Devanagari text reading 'कपडा पसल' in yellow letters on a deep red board, slightly worn painted wood, straight-on flat front view filling the frame, no other text.

**Gate:** every Devanagari string legible at 100% zoom; broken letterforms → regenerate that item only. Integrate on the shack / stair-head wall / parapet at `pic_plane` scale 1.6–2.4 wide.

---

## Status log
- 25 Dec 2026: Q8 (41–44 portrait peak plates) still not generated — now the priority: the three new greybox sets (`maidan`, `seti`, `rooftop`) reuse the landscape plates and crop to the middle 43% in the vertical frame. Q9 added for the new-place signboards (optional, per set kept).
- 2026-12-30: **All-3D directive** — peak plates, sky cards and moon cards are obsolete; sets use 3D Himalaya + procedural sky. Do not generate Q1/Q3/Q4 sky/moon/peak plate items; the Q5 textures and Q6/Q9 sign/poster/menu cards stay in use.

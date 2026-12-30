> **Superseded (2026-12-30, all-3D directive):** this 2.5D card/sky-slot plan is archived under
> `pokhara/plan/archive/2.5d_deprecated/` and `pokhara/archive_2.5d/`. Every Pokhara set now uses
> 3D Himalaya + foothills + procedural sky (no photo backdrops, peak/sky cards or moon cards).
> Kept below as historical record only.

# Pokhara 2.5D Town-Story Sets — whole set built, images next

_23 December 2026 · Builder: `set.py` (Blender 5.3.1, Cycles) · Master: `pokhara-25d.blend` (152 KB — greybox, no packed assets)_

## Why 2.5D now

The full-3D Pokhara place (archived at `_archive/pokhara-3d-2026-12-23/`,
master blend 144.8 MB) was built for town-story videos, but full 3D is the
wrong tool for them: minutes per frame, millions of tris, and story beats
that live on characters, not terrain. The 3D build is kept whole as the
reference and plate source. The 2.5D set replaces it for production:
layered cards + a real stage floor + locked vertical camera. Greybox
proof renders take seconds.

## Layer stack (every set, same rig)

- **L0 sky slot** — pink plane at y=70. Image goes here in phase 2.
- **L1 far card** — shaped silhouette geometry (fishtail peak / hills /
  roofline). Phase 2 drapes texture onto the same shapes.
- **L2 mid card** — second silhouette (hills / rooftops), base meets stage.
- **L3 stage** — sloped ground strip, y=-15..30. Characters stand here
  with real feet contact (sink/float/kneel verbs read against it).
- **L4 foreground** — near-camera blocks per set (bench, stall counter,
  school facade…). Framing + occlusion depth cues.
- **Marks A/B/C** — capsule stand-ins at story scale/positions. Real R6
  cast swaps in at engine phase; mark positions are the blocking plan.

Camera per set: `CAM_<set>`, 28 mm, y=-16, z=2.4, tilted up 5°, portrait
1080×1920. One `--set` build renders one location; `--all` builds the
whole set into one file (sets offset 220 units apart on X).

## The whole set (8 locations)

| Set | Far → Mid | Foreground | Town-story use |
|---|---|---|---|
| `bench` | PEAK → hills | bench block, framing pine | Pokhara establishing / hook frames; `lie_sink` loops end here |
| `lakeside` | PEAK → hills | jetty block, post | lake scenes, compliment-float park variant on the shore |
| `stall` | PEAK → roofs | tea counter + awning frame | street encounters, chautari beats |
| `village` | PEAK → hills | homestay block | home/village scenes |
| `city` | roofs → roofs | street slabs both sides | crowd scenes (sorry-step-back backlog) |
| `school` | hills → roofs | facade, door, windows | `lie_sink` (homework, Ms Oka); yawn-chain cafeteria |
| `park` | hills → hills | bench, pines | `compliment_float`; copies-your-move followers loop |
| `home` | — (interior) | back wall, furniture blocks | interior beats |

Episode mapping source: `town-stories-2026-12-21.md` (ep1 `lie_sink`,
ep2 `compliment_float`, backlog 1–4). Landmark dressing (Tal Barahi,
Bindhyabasini, Peace Pagoda, Sarangkot, Davis Falls) rides as phase-2
image content on the far/mid cards of `bench`/`lakeside`, not new sets.

## Scripts first (done 23 Dec, engine skill-verified)

Written in the town-story engine (`~/town-story-engine/scripts/`, WSL)
with its `town-story-scripts` skill; checker `scriptcheck` equivalent
(ViewGum `check.mjs --seconds 60`): **all 5 pass 0 FAIL, 0 WARN**.

| Script | Title | Words | Places it needs |
|---|---|---|---|
| `yawn_sleep` | Never Yawn | 274 | school_front, cafeteria, school_hall |
| `sorry_steps_back` | Say Sorry | 259 | pokhara_stall*, pokhara_city*, school_front |
| `everyone_copies` | Copycat Town | 257 | park, pokhara_bench (exists) |
| `lie_sink` | Don't Lie | 257 | cafeteria, school_front, school_hall, pokhara_stall* (1 line) |
| `compliment_float` | Float Up | 255 | school_front, cafeteria, driveway, park |

`*` = engine setlib set still TO BUILD. Existing 26 s clips `lie_sink` /
`compliment_float` in the engine are NOT replaced until the new scripts
are approved for staging. Small props flagged TO BUILD in each script's
Pictures table (rolling mirror, Mayor's cart, statue, goat, hawk nest…).

Town sets BUILT 23 Dec (engine `bounce/render/setlib/`, per STORY_PIPELINE
0d, each verified with settest sheets; proofs in `proofs/engine-town/`):
`pokhara_lakeside` (shore, jetty, boats, island temple, photo peak),
`pokhara_stall` (tea stall + chautari + prayer flags + terrace hills),
`pokhara_city` (Lakeside street, shopfronts, skyline, lamps, dusk),
`pokhara_village` (homestay hero house, neighbours, chautari, terraces,
photo peak). Plus existing `pokhara_bench` and `basantapur`.
Built-in sets used by the scripts: school_front/hall, cafeteria, park,
playground, dining_room, driveway, bedroom. This Windows `set.py`
greybox stays as the visual preview mirror; engine setlib is truth.

Grass upgrade (user-requested, same day): engine-wide `grass_mat` now
uses the real grass photo texture at tile 5 studs, tint mix 0.28,
bright 1.08, normal 1.0 (was tile 9 / 0.5 / 1.28 / 0.8 — washed out).
Town sets carry 70–150 grass tufts each (lakeside 150, village 140,
stall 130, city verges 70). Verified on settest sheets + full frame.

## TP3.5 Environment polish (done 23 Dec)
Paraglider flocks (bench/lakeside skies), boat fleet rows, marigold garlands (stall/city/village), festoon bulbs (stall/city), café umbrellas (city), stone path + longer jetty leading lines, village fence, Nepali house detail (lattice windows, pitched slate roofs, door lintels+marigold on bench house/city shops/village homestay), NEW sets `pokhara_pagoda` (terrace+stupa) and `pokhara_sarangkot` (sunrise deck). Grass kept artificial/stylized (user limit): subtle texture + blocky tufts, picture-grass cards removed. Backdrop flip bug fixed (pic_plane negative-scale). All sets settest-verified; proofs in `proofs/engine-town/`. Production phases TP0–TP10 in `TOWN_PHASES.md`.

## Nepali house pass (done 25 Dec, engine)
New shared kit `bounce/render/nepalikit.py` (`materials`, `ghar`, `far_house`,
`hamlet`) builds three house kinds from batched boxes/frustums: `newari`
(red-brick townhouse, white lattice windows, slate hip roof, balcony),
`ghar` (stone/plaster hill house, timber bands, slate or tile roof, optional
chimney) and `shop` (plaster shop-house, roller shutter, coloured signboard).
Lit windows switch on for the dusk/night looks. No Flow images needed for
the houses; signs reuse the existing Flow planes.
Placement rule learned the hard way: the canon az0 camera sits at
`(1.24, +25.28, 2.5)` looking `-y`, so anything in the `+y` half near the
centre axis blocks the shot (lakeside rose house, village teal shop, city
south row were all moved to the flanks). Sets:
`pokhara_stall` (dense Newari/shop terraces, unchanged after smoke),
`pokhara_village` (hillside `ghar` rows, teal shop moved to `-15.5, 19.5`),
`pokhara_city` (Newari + ochre/white/rose flanking houses, south row moved to
`|x| >= 16`), `pokhara_lakeside` (inland row, rose vista house moved to
`-27, 20.5`, shore guesthouses peeking at the lake edges),
`pokhara_bench` (shore/town guesthouses, pines moved clear, far-shore
reflections moved onto open water), `pokhara_pagoda` (2-storey bank village
at `y ~ -20` so roofs clear the terrace rail; day-look moon card now gated
to dusk/night), `pokhara_sarangkot` (hillside roofs below the deck rail).
Proofs: `proofs/engine-town/*Houses*.png`.

## Whole-lake ambience set (27 Dec, engine)
New engine set `pokhara_ambience` (dusk look) for the vertical ambience
clip `bounce/clips/pokhara_ambience` (12 s, 7 camera shots, no voice, no
captions, ambience audio). One postcard place: Machhapuchhre dusk plate
with seamless side extensions, Phewa Tal, Tal Barahi island temple,
jetty with prayer flags, moored rowboats (18) plus two gliding rowboats
with boatmen, shore road, Newari/shop house row (4 signs: tea stall both
sides, food, momo, lodge), house-door marigold pots, tea stall with
kettle and steam, street lamps, benches, cow on the green, pines behind
the east houses, flags from two house eaves across the road, extended
far-shore hamlet (26 houses), grass tufts, wildflowers, dusk motes,
birds and three paragliders over the lake. Parked Bullet bikes plus seven
Bullet passes with seated riders (new prop builders `bullet*`,
`bullet_rider*`, `rowboat*` in `proplib.py`; sizes in `propinfo.py`).
Story is a hand-written `story.py` (segments ambA/ambB/ambC); custom
`make.py` renders segs, joins + grades (`vivid`), scores audio with
`make_audio.py` (water, wind, birds, temple bell, oars, 6 Bullet passes,
street hum; loudnorm -16 LUFS). Proofs: `proofs/tmp_prev/` (temp).

## Phase 2 — images and sky (later, on your say-so)

Each card carries `slot_role` (`sky`/`far`/`mid`) and empty `slot_image`
custom properties. Filling a slot = set the path, add an image texture
on that card. Plate source = archived 3D renders (no new 3D renders
needed for most slots):

| Slot | Card | Plate (in `_archive/pokhara-3d-2026-12-23/pokhara-layers/`) |
|---|---|---|
| `bench_sky` | sky | `final1080-gh/final1080-hero-dawn/final1080-hero.png` (top band) |
| `bench_far` | far | same hero frame (peak band) |
| `lakeside_*` | sky/far/mid | `final1080-gh/final1080-lakeside-dawn/` |
| `stall_*` | mid | `final1080-gh/final1080-stall-dawn/` |
| `village_*` | far/mid | `final1080-gh/final1080-homestay-dawn/` |
| `city_*` | far/mid | `final1080-gh/final1080-city-dusk/`, `final1080-hero-dusk.png` |
| `school_*`, `park_*`, `home` | — | no 3D plate; generate image cards fresh (flat illustration) |

Sky variants per preset (dawn/day/dusk/night) swap only the L0 image;
night adds moon/galaxy on the sky slot. Stage, marks and cameras never
change between presets.

## Commands

```
blender -b --factory-startup -noaudio --python set.py -- --set bench --res 270x480 --samples 8 --render proofs/test-25d-bench.png
blender -b --factory-startup -noaudio --python set.py -- --all --save pokhara-25d.blend
```

Proofs: `proofs/test-25d-<set>.png` ×8 + `proofs/contact-sheet-25d.png`
(23 Dec, all slots empty by design — pink = image goes here).

## Skipped this pass (deliberate)

- No images/sky content yet — phase 2 above.
- No character animation/rig — marks are blocking stand-ins; the
  town-story engine cast and verbs come at integration.
- No camera moves — locked rig; push-ins are an engine-phase concern.

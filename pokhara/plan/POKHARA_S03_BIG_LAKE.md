# S03 — Big Phewa Tal: master layout redesign + declutter + composition

Status: **done `bf1c604`** (2026-12-29). Gate: 7-shot sheet (`proofs/realism/s03/after_sheet.jpg`, `before_after_sheet.jpg`), water ~24–40% in vista shots, no plane/set edge, temple at (−12,−52), hamlet 14 small houses at y≈−129, boats 18→8, lamps 15→9, flags 3→2, motes removed, paragliders 3→2; objs 1,004→556, tris 67,958→55,866; frame ms −18…−28% (shot 6 +2.6%, within +10%); walkers' lanes/spots still on promenade; main verify render pixel-identical to proof frame. · Depends on: S00 · Commit: `pokhara realism S03: big Phewa Tal layout + declutter`
Proofs: `proofs/realism/s03/` · Files: `bounce/render/setlib/pokhara_ambience.py`, `bounce/clips/pokhara_ambience/story.py` (SHOTS only if needed)

## Goal

`pokhara_ambience` stops reading as a small diorama pond in front of houses: Phewa Tal becomes the subject of the frame — a broad, deep lake with real distance to the far shore, the island temple small out on the water, mountains beyond — while the same identity landmarks stay (island temple, jetty, tea stall, Bullet, house row, paragliders, peaks). Fewer, better-placed objects: clear foreground / subject / background per shot.

## Current layout (measured from the file)

| Element | Current |
|---|---|
| Lake plane | x −78…78, y −80…−11.5 (about 68 studs of water depth visible, mostly cut by frame) |
| Shore strip (sand) | y −11.5…−8.6 |
| Promenade | y −8.6…−4.3 |
| Road | y −3.8…3.4 |
| Footpath | y 3.8…5.8 |
| Grass ground | y 5.8…48 |
| House row | y ≈ 9, x −26.6…26.2 (6 houses) |
| Tea stall | x 3.5, y 6.1 |
| Jetty | x −15, y −12.0 → −25.0 (8 planks), mast 3.5 tall |
| Temple | (−10.5, −38) |
| Far shore strip + hamlet | y ≈ −64, x −48…48 |
| Backdrop plate | plane at y −78, 110×48 centred z 30 (+ 2 side extensions at x ±219.5) |
| Boats | ~18 moored along y ≈ −12.9 + 13 scattered mid-lake at −17…−35 |
| Lamps | 8 promenade + 7 footpath; flags 2 strings + jetty string; 4 flower colours × 6; 34 motes; 4 birds; 3 paragliders; 2 cows; 7 pines + 5 back pines |
| Cameras (`SHOTS`) | targets ty −24…+9, tz 1.35–6.3, dist 8.8–42.5, az −50…145.5, el −1.95…7, fov 42–60 |

## Target layout (design intent — exact numbers tuned in-stage)

- **Water dominates the vista shots** (shots 1, 2, 6, 7): lake plane extended to roughly x ±140, y −170…−12 (shore line similar or pushed slightly inland to ~−10.5), far shore pushed to y ≈ −120…−140, island temple moved out to ~(−12, −52), jetty extended to ~y −30. Keep the whole lake from ever showing an edge in any of the 7 shots.
- **Far shore** becomes a thin, hazy strip with tiny hamlet lights (hamlet houses smaller, fewer, more distant) so it reads as "other side of a big lake", not a wall of houses.
- **Vertical rhythm stays:** inland house row / road / promenade / shore / water / far shore / mountains. The road stays at the same place (the Bullet road shots line up).
- **Landmark coordinates kept or shifted only where noted:** tea stall (3.5, 6.1), house row y≈9, parked Bullet cluster around x −8…12 (hero spot near (−4, 4.8)), road y −3.8…3.4.
- **Composition per shot** (leave the final camera checks to S10 but the layout must support them):
  - Shot 1 (wide opening) and 7 (pull-out): water fills the lower/middle third to half; temple sits left-of-centre on the water; peak upper-left/centre; sky opens upper-right; teal shop/ghar and tea stall anchor the right foreground.
  - Shot 2 & 6 (ghat/jetty low): jetty leads into open water, gliding boat mid-lake, temple at distance, far shore hazy.
  - Shot 3 (house row): street-level depth, no lake needed.
  - Shot 4 (road): Bullet crossing with stall/houses behind.
  - Shot 5 (Bullet hero): bike foreground left/centre, water + temple + peak soft behind (needs the lake visible past the promenade parapet).

## Declutter (remove what adds noise without meaning)

- Moored boat fleet: ~18 boats → **6–8** arranged in 2 clusters near the jetty and one pulled onto shore (detail upgrade is S08).
- Lamps: promenade 8 → **4–5** evenly spaced; footpath 7 → **3–4** (stronger, cleaner rhythm).
- Flag strings: keep 1 jetty→lamp string and 1 across-road string (drop duplicates).
- Ground scatter: no cones (already gone), wildflowers fewer (~3 clusters), remove 34 floating motes (or ≤ 8, optional).
- Cows: keep 2 but place both out of the hero lanes (not behind the Bullet).
- Back pines: keep a clean cluster on the right/inland flank, not a scatter row.
- Far shore hamlet: ~26 houses → ~14 smaller, lower.
- Paragliders: 3 → 2 (or 3 far apart, none overlapping the peak silhouette in the vista shots).

## Do

1. Read the full `pokhara_ambience.py` + `story.py`; write down the new coordinate plan (shore, jetty, temple, far shore, boats clusters) before editing.
2. Update geometry constants and all dependent placements in one pass:
   - lake plane (`lake_mat` shore_y must match the new shoreline → pass `shore_y=`), shore strip, jetty length, temple island + its point light, far-shore strip + hamlet, backdrop plane position/scale (placeholder until S10).
   - boats: rebuild the moored/scattered list from the declutter rules (names/kinds stay for S08).
   - lamps, flags, flowers, motes, cows, pines per declutter list.
3. Update `story.py` SHOTS camera targets/dist/fov only where the new layout needs it (keep 7 shots, durations and cuts; shot 5 stays the Bullet hero, shot 3 stays the house row). If `RIDERS`/`BOATS` paths assume old coordinates, adjust so bikes stay on the road and gliding boats stay on open water.
4. Check every shot with a 7-frame contact sheet (frames 12, 40, 60, 74, 86, 104, 120 approx — or one frame mid-shot each) at 540×960, 8 spp, `--look dusk_real --style cinematic_real`.
5. Iterate on composition with real frames, not numbers in the abstract (camera is the judge: water share, temple size/position, leading lines, no empty dead zones, no visible set edge).
6. Save proofs: `before_after_sheet.jpg` (old 7 shots vs new), `REPORT.md` (new coordinate table, water share estimate per shot, object count before/after, frame ms).
7. Commit only the section files (+ proofs).

## Gate

- 7-shot sheet shows: big open water in shots 1/2/6/7, no visible plane/set edge, temple on the lake, hamlet small and hazy, Bullet hero still framed (shot 5), house row intact (shot 3).
- Clutter list applied (object count printed before/after; fewer lamps/flags/boats/motes).
- R6/R15 walkers can still walk the promenade (quick `cast_check` on the new layout).
- Preview frame time ≤ +10 % vs S00.
- No missing-texture errors in the render log.

## Risks

- Backdrop plane scale/position interacts with S10 portrait plates — leave the backdrop hook easy to swap (named object `amb_backdrop`).
- Moving the shore changes the water reflection/glint alignment (S04) and jetty waterline (S08) — coordinates must be documented in `REPORT.md` for those sections.
- If the camera has to move a lot for the big lake, shot timing stays identical (only camera values change).

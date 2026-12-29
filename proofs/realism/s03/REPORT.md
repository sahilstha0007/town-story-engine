# S03 Big Phewa Tal: ambience redesign report

Date: 2026-12-29. Scope: only `bounce/render/setlib/pokhara_ambience.py` and
`bounce/clips/pokhara_ambience/story.py` were edited. No commit, no plan files touched.

## What changed

Layout (metres, +Y inland, lake at -Y):

| item | before | after |
|---|---|---|
| lake plane `amb_lake` | x -78..78, y -80..-11.5 | x -140..140, y -170..-10.5, `lake_mat(..., shore_y=-10.5)` |
| sand strip `amb_sand` | x -75..75, y -11.5..-8.6 | x -90..90, y -10.5..-8.6 |
| promenade / road / footpath | y -8.6..-4.3 / -3.8..3.4 / 3.8..5.8 | unchanged (walkable promenade still y -8.6..-4.3) |
| jetty | 8 planks, ends ~y -26.5 | 10 planks, x -15, y -12.0..-28.65, mast/bulb at y -29.4 |
| temple island `TEMPLE` | (-10.5, -38.0) | (-12.0, -52.0) |
| far shore strip | y -64, x -49..49 | y -128, x -120..120 |
| far hamlet | 26 houses, w 2.2..3.4, x -48..48 | 14 houses, w 1.6..2.4, x -42..42, y ~-129.2 |
| backdrop `amb_backdrop` | loc (0,-78,30), scale 110x48, sides x +-219.5 | loc (0,-142,47), scale 188x82, sides x +-375.5 (same 1.71x upscale, keeps apparent peak size; placeholder for S10 plate swap) |

Declutter / composition:

- Boat fleet 18 -> 8: 4 moored by the jetty, 3 on the east shore near the promenade, 1 pulled onto the sand. Gliding boats `BOATS` moved off the jetty lane to y -36 and y -44 (had been crossing through the jetty planks at y -21.8 / -27.6).
- Street lamps 15 -> 9 (5 promenade at x -28,-14,0,14,28; 4 footpath at x -24,-8,8,24); point lights 5 -> 4 (2 promenade, 2 footpath).
- Prayer flag strings 3 -> 2 (jetty mast -> promenade lamp, one house eave -> lamp; second across-road string removed).
- Wildflowers 18 random -> 3 tight clusters of 5 (15), placed in the lane by the shop houses.
- Dusk motes batch removed (34 boxes).
- Cows moved off the Bullet hero lane to (16.8, 7.2) and (-23.0, 7.4).
- Back pines 5 scattered -> 3 tight on the inland east flank (x 18.5..24.5, y 15.4..17.0).
- Paragliders 3 -> 2, separated: (-20,-72,31) and (20,-82,17); birds shifted to the far water (y ~-84).
- House row, tea stall, Bullets, tea-stall cluster, island pines, jetty, temple kept.

Story/camera (`story.py`): same 7 shots, same cut times and durations (12 s, 24 fps, 288 frames).
Shots 1, 2, 5, 6, 7 retargeted for the deeper lake (longer water span, target pushed to y ~-30 or -46, FOV 54-56 on the wides); shot 3 and 4 kept their house-row / tea-stall framing. `BOATS` glide lanes changed as above.

## Object / triangle count

Headless `bpy` build (`pokhara/tmp/measure_amb.py`, same method as S00 measure):

| | before (MEASURE) | after |
|---|---|---|
| mesh objects | 1,004 | 556 |
| triangles | 67,958 | 55,866 |
| all scene objects | 1,045 | 577 |

Determinism: two independent headless rebuilds gave 556 objects / 55,866 triangles both times; seeded `rng` unchanged in principle, layout coordinates are literals.

## Frames checked

All renders: `--res 540x960 --samples 8 --quality preview --look dusk_real --style cinematic_real`, graded with `bounce/tools/grade.py --preset vivid`. One render at a time. `SEG` is the 4 s segment (ambA/ambB/ambC); `--frames N-N` is 1-based local frame.

The prompt's frame list (12,40,60,74,86,104,120) does not map to the 7 shots on the 288-frame timeline, so mid-shot frames were used instead:

| shot | global time | SEG | local frame | grade frame |
|---|---|---|---|---|
| 1 vista | 0.5 s | 0 | 12 | `s03_s1_g/0012.png` |
| 2 jetty/water | 3.0 s | 0 | 72 | `s03_s2_g/0072.png` |
| 3 house row | 4.83 s | 1 | 20 | `s03_s3_g/0020.png` |
| 4 road / tea stall | 6.0 s | 1 | 48 | `s03_s4_g/0048.png` |
| 5 Bullet hero | 7.5 s | 1 | 84 | `s03_s5_g/0084.png` |
| 6 low jetty | 8.96 s | 2 | 24 | `s03_s6_g/0024.png` |
| 7 final wide | 10.96 s | 2 | 72 | `s03_s7_g/0072.png` |

Logs (`pokhara/tmp/logs/s03_*.log`): no missing textures, warnings, errors or tracebacks.

Water share (share of frame height occupied by open lake, visual estimate; mask measurement on shots with no blue sky agrees):

| shot | water share | notes |
|---|---|---|
| 1 | ~24-26% (mask 24.4%) | old ~12%; water from y~430 to promenade; temple right-of-centre, far hamlet tiny on horizon, paragliders clear of the peak silhouette |
| 2 | ~35% (mask 36.0%) | jetty leads into open water; temple centre; far shore small/hazy |
| 3 | ~0% | house row close-up unchanged in framing; slate roof/shuttered windows read cleanly |
| 4 | ~0% (mask counts blue sky) | tea stall + Bullet crossing; no set edge visible |
| 5 | ~7-8% visible strip + boats/temple island behind Bullets | lake, moored boats, temple island and peak all readable behind the hero bike; foreground grass at bottom |
| 6 | ~40% visual (mask 22% because dark reflections fail blue threshold) | water wraps jetty both sides; temple island on centre line, far shore behind |
| 7 | ~34% (mask 34.2%) | widest water; temple island right, tiny lit hamlet, glider, biker foreground, no plane edge |

No render shows the lake plane edge, far-shore strip edge, or backdrop plate edge inside the frame (side extensions still span the oblique views).

## Frame time vs S00 baseline

Wall clock of `run.py --sheet-only --frames N-N` (includes bake), machine idle load ~0.7-1.0. First s1 run (68.8 s) was a cold start and excluded.

| shot | S00 ms | S03 ms | delta |
|---|---|---|---|
| 1 (SEG0 f12) | 18,843 | 13,564 | -28.0% |
| 3 (SEG1 f20) | 16,992 | 13,965 | -17.8% |
| 4 (SEG1 f48) | 19,232 | 14,163 | -26.4% |
| 6 (SEG2 f24) | 20,630 | 21,167 | +2.6% |
| 2 (SEG0 f72) | - | 13,477 | - |
| 5 (SEG1 f84) | - | 20,480 | - |
| 7 (SEG2 f72) | - | 13,828 | - |

All four comparable shots are within +10% (three are faster; fewer objects/triangles).

## Walker check (R6/R15 promenade)

`pokhara_ambience.json` (read-only metadata, not edited): `stage` = [-12, -7, 12, 6]; `lanes` at y -6.3 and -5.2 (x -32..32); `spots` at y -6.6, -6.0, -6.1, -6.2. Promenade/kerb/sand strip boundaries kept at y -8.6 / -4.3, so every lane/spot sits fully on the promenade plane (z 0.035, kerb top 0.2 at y -8.85). Note: the JSON `regions` field still says `[-75, -11.5, 75, -3.8]` ("grass"); it is stale metadata from the old shoreline and was not edited because only the two allowed files may change. No walker uses it.

## Gate checklist

- Big open water in shots 1/2/6/7: yes, measured/estimated 24-40% of frame.
- No visible plane/set edge: yes in all 7 frames.
- Temple on lake: yes, island at (-12, -52), surrounded by water.
- Hamlet small / hazy on far shore: yes, 14 small houses at y ~-129, horizon distance.
- Bullet hero shot 5: yes, bike foreground with lake, boats, temple island, peak behind.
- House row shot 3: yes, framing preserved.
- Clutter list: boats 18->8, lamps 15->9, flag strings 3->2, flowers 18->15 clustered, motes removed, pines 5->3 clustered, paragliders 3->2, cows moved off hero lane. All applied.
- Object count before/after: 1,004 -> 556 meshes (-44.6%), 67,958 -> 55,866 tris (-17.8%).
- Preview frame time <= +10% vs S00 on >= 1 comparable shot: met on all 4 (shot 6 +2.6%, others faster).
- Determinism: 2 identical rebuilds.
- R6/R15 walkers can walk promenade: yes (lanes/spots inside plane; not physically walked in a clip here, metadata checked).

## Proof files

- `proofs/realism/s03/before_after_sheet.jpg`: 2 rows x 7 shots. Baseline stills available for shots 1, 3, 4, 5, 6 (from earlier `pokhara/tmp/renders/s2_*` and `base_s5_g`). No pre-edit baseline still existed for shots 2 and 7; those cells are marked "no baseline still captured (S03)" rather than re-rendered.
- `proofs/realism/s03/after_sheet.jpg`: the 7 current graded frames.
- Mirrored to `pokhara/proofs/s03/`.

## Notes / risks for downstream sections

- S04 (water/reflections): `lake_mat("amb_lake", shore_y=-10.5)` is the new waterline; anything computing shore masks should use SHORE_Y = -10.5 (constants exported at top of `pokhara_ambience.py`: SHORE_Y, FAR_SHORE_Y, JETTY_X, JETTY_END = -30.0, TEMPLE = (-12, -52), BACKDROP_Y = -142).
- S08 (jetty/boats): jetty planks span y -12.0..-28.65 at x -15; posts at -12.6, -16.5, -20.4, -24.4, -28.4; mast/bulb at y -29.4; gliding boat lanes at y -36 and -44.
- S10 (sky/backdrop plate): `amb_backdrop` is still the S01 placeholder plate, now at (0,-142,47) scale 188x82 (side extensions at x +-375.5). The S10 portrait plate swap should keep this plane's centre/scale or re-derive the 1.71x factor.
- `pokhara_ambience.json` `regions` still carries old y -11.5 grass boundary (metadata only, read-only file).

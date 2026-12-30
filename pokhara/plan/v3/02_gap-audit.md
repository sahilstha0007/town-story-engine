# 02 — Gap Audit

**Goal:** Turn what we saw in docs, code status, and two proof images into a prioritized gap list. Separate **confirmed** from **suspected**. Gate 0/1 close the suspected rows.

Legend: **C** confirmed from local files/images/commands today; **S** suspected, must verify by proof; severity P0 blocks delivery, P1 hurts the hero result, P2 polish.

## Delivery and truth gaps

| ID | Gap | Evidence | Sev | Closed by |
|---|---|---|---|---|
| G-01 | Old plan is stale and dirty; no single active plan | master plan has 197 uncommitted lines; old checkboxes vs commits `43dbf7f`, `925e4a1`, `0128bbe` | P0 | 00 T-A1..A5 |
| G-02 | No verified full 86 s 1080×1920 final | plan T18/T26/T27 open; no final media listed in today's checks | P0 | 14 film gate |
| G-03 | CI/local Blender mismatch | plan says CI 5.0.1 vs local 5.3.1; no post-all-3D smoke dispatch | P0 | 21 pipeline |
| G-04 | Uncommitted prop code + untracked tests/pics could be lost | `git status`: `pokhara_props.py` +562, `test_audio_fixes.py`, `test_episode_join.py`, `pokhara/pics/` | P0 | 00 T-A3 |
| G-05 | Audio/bike state uncertain | earlier log: 3 Harley pass-bys while bike is parked; commit `d44b886` claims removal, later `0128bbe` adds cues; needs listen + loudness check | P1 | 12 sound |

## Visual gaps (from images; re-verify on latest HEAD)

| ID | Gap | Evidence | Sev | Closed by |
|---|---|---|---|---|
| G-10 | Lake reads as a flat rectangular plane, beige/tan from overlook and in drone | `drone_town_lake_mountain.png`; storyboard `84s`; plan T32 | P1 | 10 water/shore |
| G-11 | Hard shoreline seam; land is a raised rectangular slab with vertical sides; waterline lacks beach/wet edge | drone: straight cut where town platform meets lake | P1 | 10 shore geometry |
| G-12 | Far shore/headlands look like thin floating islands/plates | drone: two green blobs with visible underside at left/right | P1 | 10 Rani Ban/headlands |
| G-13 | Supporting snow peak reads as smooth clay dome; rock detail only on main peak | storyboard `15s`/`25s`/`84s` | P1 | 10 mountains |
| G-14 | Distant ranges look like separate vertical slabs with uniform texture | drone skyline | P1 | 10 mountains |
| G-15 | Forest is sparse lollipop trees, hills bald; little canopy mass or understory | storyboard 84s, drone | P1 | 10 vegetation |
| G-16 | Town is a regular grid of box houses; repeated silhouette, little street-specific character | storyboard 34s/45s/58s, drone | P1 | 11 architecture |
| G-17 | Material read is flat/plasticky: roofs, walls, paving, plastics; few wet/wear cues | storyboard 29s/58s; plan defect notes | P1 | 13 materials/look |
| G-18 | Sky is mostly flat gradient; little cloud structure, sun glow, atmospheric depth | storyboard | P1 | 13 atmosphere |
| G-19 | Bazaar arch panel/placeholder and sign legibility issues | plan 15.2; storyboard 58s | P1 | 11 landmarks |
| G-20 | Sahil on Harley rigid/awkward; possible leg/frame intersection and sign blocked | plan 15.2; storyboard 29s | P1 | 12 culture |
| G-21 | Ghat/promenade feels empty; aarati/diya/willow/lotus additions are uncommitted and not wired/proven | `pokhara_props.py` diff; storyboard 2s | P1 | 12 culture |

## Living-world and sound gaps

| ID | Gap | Evidence | Sev | Closed by |
|---|---|---|---|---|
| G-30 | Very little visible life/motion: boats, birds, paragliders, flags, leaves, water surface, people | storyboard stills; docs claim some motion but no current proof | P1 | 12 |
| G-31 | Audio cues not verified against timeline; spatial believability and loudness need evidence | audio commits exist; no listen/ffmpeg report in hand | P1 | 12 |
| G-32 | Narration/story is not defined for this film | it is currently a walkthrough; decide whether it stays ambient-only | P2 | 14 |

## Viewer and cross-platform gaps

| ID | Gap | Evidence | Sev | Closed by |
|---|---|---|---|---|
| G-40 | Viewer GLBs are flat-colour, merged meshes; real materials/textures lost | `pokhara/viewer/README.md` Limits | P1 | 15 |
| G-41 | No terrain LOD; mobile budget unproven | README Limits; only one desktop/mobile screenshot documented | P1 | 15 |
| G-42 | Water/sky fidelity improved in commits but parity/reflection limits unmeasured | commits `925e4a1`, `66b0577`; README older text may be stale | P1 | 15 |
| G-43 | Viewer sound mentions "occasional motorbike pass" while bike is parked | viewer README Controls | P2 | 15 |
| G-44 | Accessibility: no visible reduced-motion, focus, keyboard-only look, sound opt-in proof | source not yet audited | P2 | 15 |
| G-45 | Export drift risk: Blender layout and `public/town.json` can disagree | duplicate generated data | P1 | 21 |
| G-46 | Viewer/Blender stats and parity test not one automated gate | current checks partial | P2 | 21 |

## Pipeline, skills, and harness gaps

| ID | Gap | Evidence | Sev | Closed by |
|---|---|---|---|---|
| G-50 | 201 project skills, no routing; agents may load many irrelevant skills | `TOWN_SKILLS_TRIM.md`; skill count in README | P2 | 04, 03 |
| G-51 | No independent visual review round; self-review only | docs show builder-run stills | P1 | 22 |
| G-52 | Proof images not indexed against claims; two docs disagree on counts/status | stale checkboxes, multiple log entries | P2 | 00, 22 |
| G-53 | Astra deps missing; unclear if worth activating | `npm run doctor` output | P2 | 01 R4 |
| G-54 | NVIDIA path unknown/not a skill | no `nvidia-smi`, no NVIDIA skill | P2 | 01 R4 |
| G-55 | No post-gate archive convention for proofs/finals | proofs in multiple paths | P2 | 21 |

## What is *not* a gap (avoid rework)

- Core town exists with layout tests, instancing, camera tests, and version snapshots.
- All-3D directive is already enforced and archived.
- Single-Harley rule is already encoded in `townplan.harley_spots()`.
- Viewer exists with Jolt, terrain, TOD, presets, stats, and an offline build.
- Audio synthesis and location cues exist; the remaining question is verification/polish.
- 12 sibling sets exist and are snapshotted; they only need proven shared-kit gains, not rebuilding.

## Audit method (used in Gate 0/1)

1. Inspect latest full-size storyboard stills at the beats listed in `14_camera-and-final-film.md`; compare against the old sheet. Record what changed.
2. Inspect one high overlook and one eye-level ghat still for horizon, shore seam, and water color.
3. Inspect 100% crops (peak snow, house wall, paving, Sahil/Harley hand/leg contact).
4. Run viewer in headless Chromium at desktop + phone; capture console, network, FPS/draw calls.
5. Check each claim in the old master plan against commit/files/proofs; update truth matrix.
6. Write `GAP_AUDIT_2026-12-30.md` with only evidence-backed rows; close or reclassify this list.

## Priority order for fixing

1. Truth, archive, final delivery path (P0).
2. First-frame/hero credibility: lake water color + shoreline + peaks + forest mass (the viewer's first 5 seconds).
3. Street credibility: house variety, material wear, arch/sign, Sahil/Harley contact.
4. Life and sound: movement that reads in motion, timed cues, loudness.
5. Viewer fidelity/performance and export parity.
6. Sibling propagation, docs, skill routing polish.

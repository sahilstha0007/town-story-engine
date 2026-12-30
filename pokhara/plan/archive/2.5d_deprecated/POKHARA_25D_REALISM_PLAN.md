# Pokhara 2.5D Realism — Program Plan (section by section)

Date: 2026-12-29 · Status: **active** — S00 done (`08fee40`), S01 done (`71d5b63`), S03 done (`bf1c604`), S04 done (`090da99`); whole-place baseline measured before building: `~/town-story-engine/pokhara/notes/MEASURE_2026-12-29.md` (+ `tmp/audit/pokhara_audit.json`, re-run `tools/s_audit.py` after each section). **Work dir moved to WSL `~/town-story-engine/pokhara/`** (2026-12-29): `plan/ notes/ proofs/ tools/ tmp/`, see `~/town-story-engine/pokhara/README.md`. Next: S05 Bullet. S01–S16 as planned.
Supersedes the old S0–S8 staged plan (archived as `POKHARA_25D_REALISM_PLAN_v1_ARCHIVE.md`).
Engine: WSL Debian `~/town-story-engine` (git; HEAD `71d5b63`), Blender: `blender` on PATH = 5.3.1 (`~/blender-5.3.1`, installed 2026-12-29); old 4.3.2 still at `/usr/bin/blender`; EEVEE Next.
Benchmark frame: `videos/projects/best-place-in-town/pokhara-25d/proofs/engine-town/benchDuskRefPass1_f3.png`.
Baseline stills: `proofs/realism/baseline/`. S1 proofs: `proofs/realism/s1/`.

## What we are making (locked by interview, 2026-12-29)

- **Whole place, world first.** Upgrade all 11 Pokhara sets + re-render the existing 12 s `pokhara_ambience` clip as the motion proof. No new story, editing, voice or music in this program.
- **Look:** realistic cinematic environment + blocky characters kept. **R6 and R15 are both first-class** — every set verified with both (scale, grounding, seats, bikes, doors, camera framing); R6 stays the default showcase.
- **Big Phewa Tal:** enlarge the lake physically in every lakeside set; free layout redesign with the same identity (Tal Barahi island temple, jetty, tea stall, Bullet, house row, paragliders, Machhapuchhre + ranges).
- **Textures:** CC0 photo-scanned PBR (Poly Haven / ambientCG) + AI/Flow bespoke Nepali tiles + Blender node/bake work. Exact list in S01.
- **Foundation is kept:** S1 (`b68a1c7`) and the uncommitted S2 material edits stay and are built on.
- **Time of day:** each set keeps its natural time of day via `dusk_real` (done) / `day_real` / `night_real` (+ morning only if a set needs it).
- **Render path:** previews locally in WSL; probe the Windows Blender/GPU path; **final 1080×1920 renders on GitHub Actions**.
- **Done means:** all 11 sets upgraded, each with a hero still (designed time of day) + R6/R15 test stills + proof sheet; docs updated; `pokhara_ambience` re-rendered at 1080×1920 on the new world.
- **Decluttered:** every prop is placed for a reason; keep hero lanes clear; if a frame reads busier than the benchmark, remove instead of adding.
- **Vast, not congested** (user, 2026-12-29: "i need vast places like its too conjusted"): every set must read open and roomy — big sky and mountains/horizon breathing room (roughly upper third or more), long clear ground/water planes, houses and props pulled back to the sides or clustered into one or two pockets with long empty lanes between, fewer and larger elements instead of many small ones. Every set gate reports a measured open-space share: from the `measure_sets.py` planes/bbox, the ground/water plane footprint vs total objects footprint, and the hero camera's clear foreground/midground. A section that adds props must not reduce open ground; when in doubt delete.

## Working rules (non-negotiable)

1. **Opt-in only.** Never edit existing looks (`dusk`, `day`, `night`, `cinematic_warm`), `vivid`, `settings.json`, or existing key behaviour. Add new names / new optional params (defaults unchanged).
2. **One section = one gate = one commit.** No next section starts until its gate evidence exists (frames/crops/command output in `proofs/realism/<section>/`, small JPEGs only).
3. **Do not stage unrelated dirty files** in the engine repo (avatars, CHARACTERS.md, etc.). Some files are untracked → `git add -f`.
4. **Blender-built via bpy** (procedural geometry + node materials) with deterministic seeds; no manual-only `.blend` assets.
5. **Previews:** 540×960, 8 samples, `--quality preview`. Single-frame probes via `SEG=<i> ... --frames N-N`. 1080×1920 only for a gate spot-check or the final (S16).
6. **Shell:** everything runs in WSL now. Tool scripts live in `~/town-story-engine/pokhara/tools/`, scratch/renders/logs in `~/town-story-engine/pokhara/tmp/{renders,logs,audit}/`, plans in `~/town-story-engine/pokhara/plan/`, notes in `~/town-story-engine/pokhara/notes/`, proof mirror in `~/town-story-engine/pokhara/proofs/`. Do not write new temp scripts to Windows.
7. **Frame-time budget:** every section records preview frame ms against the S00 measurement. Caps listed per section; if exceeded, trim far-field detail.
8. **Benchmark-proof:** the S2 edits already started (box projection, lake mat, palette) are the baseline; anything that turns the set into flat-colour plastic again fails the gate.

## Section map

2026-12-29 addendum: opt-in `pokhara_town` set + walkthrough added for the user's "vast lake / full instanced town / walkthrough" goal. S00/S01/S03/S04 remain as-is for old sets.  
See `pokhara/notes/POKHARA_TOWN_LOG.md` and `C:\Users\gauta\.opencode\plan\2026-12-29-pokhara-town-walkthrough.md`.

| ID | Plan file | Outcome | Depends on | Status |
|---|---|---|---|---|
| S00 | `POKHARA_S00_MATERIALS.md` | Finish + commit the materials foundation (box projection, real palette, lake mat v1) | — | **done `08fee40`** |
| S01 | `POKHARA_S01_TEXTURES.md` | Texture library: CC0 PBR sets + Flow bespoke Nepali tiles + loader | S00 | **done `71d5b63`** |
| S02 | `POKHARA_S02_PIPELINE.md` | GPU probe, GitHub Actions final workflow, R6/R15 check harness, proof tooling | — | planned |
| S03 | `POKHARA_S03_BIG_LAKE.md` | Big Phewa Tal redesign of `pokhara_ambience` + declutter + composition | S00 | **done `bf1c604`** |
| S04 | `POKHARA_S04_WATER.md` | Water look: depth, reflections, ripples, glint, shoreline, scroll motion | S03 | **done `090da99`** |
| S05 | `POKHARA_S05_BULLET.md` | Hero Bullet motorcycle built as real geometry and materials | S00 | planned |
| S06 | `POKHARA_S06_HOUSES.md` | Architecture kit v2: facades with depth, roofs, windows, temple | S01 | planned |
| S07 | `POKHARA_S07_GRASS.md` | Natural grass, reeds, trees, flowers (no cones, no fake cards) | S01, S03 | planned |
| S08 | `POKHARA_S08_BOATS.md` | Rowboats v2, jetty, moorings, boatman | S03 | planned |
| S09 | `POKHARA_S09_GROUND.md` | Road, promenade, ghat steps, paving, puddles, wet stone | S01, S03 | planned |
| S10 | `POKHARA_S10_SKY_PLATES.md` | Portrait peak plates 41–44, seam fix, composition | S03, user Q8 | planned |
| S11 | `POKHARA_S11_PROPS.md` | Tea stall, lamps, flags, paragliders, birds, cows, curated dressing | S03, S08 | planned |
| S12 | `POKHARA_S12_MOTION.md` | `lifelib` + shader drivers + `Camera.life` + people, boats, flags, birds | S04–S11 | planned |
| S13 | `POKHARA_S13_CAST_R6_R15.md` | R6 + R15 verification on all 11 sets; prop fits; hero interactions | S02, S03–S11 | planned |
| S14 | `POKHARA_S14_LOOKS_GRADE.md` | `day_real`, `night_real`, `cine_real` grade preset; old looks untouched | S02 | planned |
| S15 | `POKHARA_S15_SETS.md` | Propagate the upgraded kit to the other 10 sets (lakeside + town) | S03–S13 | planned |
| S16 | `POKHARA_S16_FINAL.md` | Final 1080×1920 clip via GitHub Actions, grade, docs, acceptance | all | planned |

### Recommended order

```
S00 → S01 → S03 → S04 → S05 → S06 → S07 → S08 → S09 → S10 → S11 → S12 → S14 → S13 → S15 → S16
                 (S02 can run any time before S16; S05 Bullet is self-contained and can be pulled forward)
```

- **S02** is independent — do it whenever a break is useful (it gates S16 and the R6/R15 harness used later).
- **S05 Bullet** lives in `proplib.py` and only needs its final spot from S03; it can be done right after S01 if you want the bike first.
- **S10** needs the user's Q8 plates (41–44); write the code with `01_peak_dusk.jpg` fallback so it never blocks.
- **S14** (day/night looks) can move earlier if S03/S10 need `day_real` for the day sets only; the ambience work is all `dusk_real`.

## Engine map (where each section touches code)

| Area | File | Notes |
|---|---|---|
| Look / styles / materials helpers | `bounce/render/sets.py` (~1973 lines) | `LOOKS`, `STYLE_PRESETS`, `tex_mat` (~460, untouched), `box_tex_mat` (~521, S2), `lake_mat` (~719, S2), `backdrop_mat`, `lowpoly_pine`, `prop`, `Batch` |
| Render pipeline | `bounce/render/blender_render.py` | EEVEE Next, AgX, HDRI world, compositor, `_apply_frame` (lifelib hook in S12) |
| Props | `bounce/render/proplib.py` (891 lines) | `Kit`, `_bullet` (~717), `_rowboat` (~819), other props |
| Architecture kit | `bounce/render/nepalikit.py` (218 lines) | `materials(pfx, real=False)`, `ghar`, `far_house`, `hamlet` |
| 11 Pokhara sets | `bounce/render/setlib/pokhara_{ambience,bench,city,lakeside,maidan,pagoda,rooftop,sarangkot,seti,stall,village}.py` + `.json` | JSON `look`: dusk = ambience, bench, city, lakeside, rooftop, sarangkot; day = maidan, pagoda, seti, stall, village |
| Master set | `bounce/render/setlib/pokhara_ambience.py` (410 lines) | Coords: x east, y north; lake at −y (currently −80…−11.5), road y −3.8…3.4, houses y≈9, tea stall (3.5, 6.1), jetty x −15, temple (−10.5, −38), far shore y −64, backdrop y −78 |
| Clip | `bounce/clips/pokhara_ambience/{story.py,make.py}` | 7 shots, 3 segments, 12 s, 24 fps; already passes `--look dusk_real --style cinematic_real`; still grades `vivid` until S14 |
| Anim / camera | `bounce/core/anim.py` | `Camera.key` (~583); `Camera.life` added in S12 |
| Grade | `bounce/tools/grade.py` | `vivid` (untouched); `cine_real` added in S14 |
| Scene sheets | `bounce/scenes/settest.py` (`SET=<name>`), `bounce/tools/model_preview.py` | Set stills / model contact sheets |
| Assets | `assets/textures/` (root PBR: asphalt, brick, concrete, dirt, grass, slate, stone, wood + `_nrm`), `assets/textures/flow/` (46 Flow assets), `assets/skies/` (HDRI + README), `assets/avatars_r15/` | Skin by `box_tex_mat` kinds |
| CI | `.github/workflows/render-video.yml`, `render-split.yml`, `render-episode.yml`, `render-video`/`join-*` | ubuntu-latest + Blender **5.0.1** (local WSL is **4.3.2** → parity risk, S02) |

## Flow assets — what the user generates

| Batch | Status | Needed by | Files |
|---|---|---|---|
| **Q8** portrait peak plates (prompts in `FLOW_QUEUE.md` lines 128–139, model NB3, 2K, 9:16) | **pending from user** | S10 (fallback 01 until then) | `41_peak_dusk_9x16.jpg`, `42_peak_night_9x16.jpg`, `43_peak_morning_9x16.jpg`, `44_peak_day_9x16.jpg` → `assets/textures/flow/` |
| **Q10** bespoke Nepali texture tiles (prompts in `POKHARA_S01_TEXTURES.md`) | to generate after S01 | S06–S09 | `60_plaster_ochre.jpg`, `61_plaster_teal.jpg`, `62_tin_rust.jpg`, `63_boatwood.jpg`, `64_slateroof.jpg`, `65_stonepave.jpg` |
| Q9 signs 45–49 (optional) | not needed unless S15 wants new signs | S15 | optional |

No Flow needed for: water surface, ripples/glint, flags/bunting, steam, clouds motion, birds, paragliders, wires, rocks, reeds, grime/rust, window glow.

## Dispatch: skills + agents per section

Find-skills marketplace scan (2026-12-29) found only duplicates of locally installed Blender skills → **no installs needed**. Optional external candidates (not installed; need your OK first): `vincentwei1021/video-shotcraft@video-shotcraft` (18.8K) for S03/S10 staging; `moh4696/cinematic-skill@cinematic-film` (6.1K) for S14 grade/camera notes.

### Dispatch rules

1. **Main thread = director.** Owns plan status, every gate check, every git commit, user touchpoints (Flow prompts, acceptance), and all edits to shared/hot files: `sets.py`, `blender_render.py`, `anim.py`, `grade.py`, `pokhara_ambience.py`, `story.py`, `make.py`, `.json` looks.
2. **Skills: max 2 loaded per task** — 1 primary craft skill + 1 support skill from the table. A subagent is given the exact skill ids in its prompt and loads them itself. Don't stack 5 skills on one task.
3. **Subagents (`general`) only on isolated files.** One subagent = one file set (e.g. `proplib.py` Bullet, `nepalikit.py`, `pokhara_props.py`, `lifelib.py`, `assets/` downloads, `.github/workflows/`). **Never two subagents on the same file.** A subagent never commits, never edits plan files, looks, `settings.json`, or files outside its list.
4. **Every subagent prompt carries:** its file ownership (may edit / must not touch), the section plan path to read, the skill ids to load, the deliverable, where to write proofs (`proofs/realism/<section>/`), and the return format: files changed, commands run, proof paths, numbers (frame ms / object count / tris), blockers.
5. **Main verifies every subagent return** with a real run (syntax check + one render/crop) before its gate counts. Subagent output is a draft, not a gate.
6. **Strictly one agent at a time (user rule, 2026-12-29).** No parallel subagents and no parallel renders: one section, one task, one render at a time, in the recommended order. The table's "parallel with" column is informational only — ignore it. Never start section N+1 before section N's gate proof + commit exist.
7. **Read-only lookups go to `explore`** (set files, `anim.py` R15 API, `blender_render.py` hooks) so the main thread doesn't burn context reading 250-line files.

### Per-section table

| Section | Skills (primary + support) | Who does what (file ownership) | Parallel with | User touchpoint |
|---|---|---|---|---|
| **S00** materials | `materials` + `realistic-style` | **Main:** finish `sets.py` / `nepalikit.py` / `pokhara_ambience.py`, render gate frames, proofs, commit | — | show S1/S2 A/B sheet |
| **S01** textures | `texture-workflow` + `blender-pbr-materials` | **Subagent A:** CC0 downloads → `assets/textures/` + `LICENSES.md` + 3×3 tile sheet. **Main:** `_tex_paths`/rough support, material mapping, swatch render | **S02** | confirm download list + send Q10 Flow tiles |
| **S02** pipeline | `ci-cd-and-automation` + `verification-loop` | **Subagent B:** Windows GPU probe, `render-pokhara.yml`, `cast_check.py`, `proof_sheet.py` → proofs. **Main:** review + dry-run + commit | **S01** | approve only if a Windows Blender download is needed |
| **S03** big lake | `scene-assembly` + `camera-cinematography` | **`explore`:** map current ambience coords + `story.py` camera keys. **Main:** edit `pokhara_ambience.py` + `story.py`, 7-shot sheet | **S05** (subagent, `proplib.py`) | review new layout sheet |
| **S04** water | `materials` + `blender-pbr-materials` | **Main:** `lake_mat` v2 in `sets.py` + water setup in ambience; drivers; crops | — | — |
| **S05** bullet | `hard-surface` + `prop-artist` (`prop-artist` starts; `blender-modeler` if bpy API issue) | **Subagent:** `_bullet` v2 + helpers (`lathe`, `tube`, `spoke_wheel`) in `proplib.py`, turntable render script, prop proofs. **Main:** wire into ambience, shot 5 A/B, 1080p still, commit | **S03** (disjoint files) | — |
| **S06** houses | `hard-surface` + `blender-modeler` (`prop-artist` support) | **Subagent:** `nepalikit.py` v2 (windows, doors, balconies, eaves, roofs, plinths, shopfronts). **Main:** temple pagoda in ambience, house row, shot 3 A/B + 1080p still | **S08** (subagent, `proplib.py`) | — |
| **S07** grass | `vegetation-artist` + `blender-modeler` | **Subagent:** `setlib/pokhara_props.py` grass/reeds/trees/flowers builders + close-up test scene. **Main:** place zones on ambience, crops, timing | — | — |
| **S08** boats | `prop-artist` + `hard-surface` | **Subagent:** `_rowboat` v2 in `proplib.py` + boat proofs. **Main:** jetty + moorings + placement in ambience, shots 2/6 crops | **S06** (disjoint files) | — |
| **S09** ground | `materials` + `scene-assembly` | **Main:** paving/steps/puddles helpers in `pokhara_props.py`, ambience ground zones, crops | — | — |
| **S10** sky/plates | `lookdev` + `compositing` | **Main:** plate selection, portrait backdrop, horizon sampling, hill/mist cards, composition nudges. **`explore`:** camera key extremes | — | **Q8 plates 41–44** (fallback works without) |
| **S11** props | `prop-artist` + `set-dressing` | **Subagent:** `pokhara_props.py` builders (tea stall, lamp_post, prayer_flags, paraglider, cow, bird_flock, poster_plane + shared `bench`, `bus_shelter`, `street_cart`, `rooftop_kit`). **Main:** composite ambience + dressing audit + crops | — | — |
| **S12** motion | `animation` + `camera-cinematography` | **Subagent:** `lifelib.py` + pure-function self-check. **Main:** `blender_render.py` hook, `Camera.life` in `anim.py`, drivers, flag/boat/bird registrations, `story.py` paths + walkers, motion proofs | — | — |
| **S13** R6/R15 | `qa-review` + `blender-character-rigging` | **`explore`:** R15 avatar/action API. **Main:** run `cast_check` on 11 sets, prop fit fixes, R15 rider/boatman decision, REPORT | — | review 11-set R6/R15 sheets |
| **S14** looks/grade | `lighting` + `rendering` | **Main:** `day_real` / `night_real` in `sets.py`, `cine_real` in `grade.py`, `make.py` grade switch, A/B strips | — | — |
| **S15** sets | `scene-assembly` + `qa-review` | **Subagent(s):** one per set group on separate `pokhara_<set>.py` files (never two on same file), kit application + report. **Main:** review, look flips, solo timings, commits, `PROGRESS.md` | groups sequentially | review per-set hero stills |
| **S16** final | `rendering` + `verification-before-completion` | **Subagent:** docs updates + proofs index. **Main:** GH Actions final, ffprobe, contact sheet, `audit`, acceptance | — | final sign-off |

## Measured baseline (pre-S1, 540×960 / 8 spp, WSL software EEVEE)

- Shot 1 f12 `SEG=0`, shot 3 f20 `SEG=1`, shot 5 f82 `SEG=2`: **35.5 s / 43.9 s / 44.3 s** solo.
- Parallel renders (3 jobs) run ~90 s each due to CPU contention — never compare parallel timings against solo.
- S1 gate: timing 0.75× / 0.94× / 1.10× of baseline; old `dusk + cinematic_warm` pixel-identical (max diff 0).
- Reproduce: `SEG=<i> python3 bounce/run.py bounce/clips/pokhara_ambience/story.py --fps 24 --res 540x960 --samples 8 --frames N-N --quality preview --sheet-only --out <dir> --look dusk_real --style cinematic_real`.

## Known facts / risks

- **Blender version parity:** local WSL 4.3.2 vs GitHub Actions workflows on 5.0.1 (`BLENDER_EEVEE` vs `BLENDER_EEVEE_NEXT` engine id, EEVEE Next attrs). S02 must verify one frame on 5.0.1 or pin the final workflow to 4.3.2.
- **AgX look names / EEVEE attrs drift:** probe inside Blender before hardcoding; wrap `setattr` in try/except with a log line.
- **Backdrop plate vs AgX/grade:** watch for milky sky or crushed plate; tune look keys not shared nodes.
- **Keyframed boats + bob:** never animate the same transform twice — parent visual root under an empty and let `lifelib` drive the empty (or vice versa).
- **Determinism:** `lifelib` and shader drivers must be pure functions of frame/time; gate hashes a repeated frame.
- **Object / material count:** hero props × 7 bikes / boats × materials can balloon; share materials via cache, join meshes per material, support `detail` LOD.
- **Old look impact:** existing clips on Pokhara sets (`bench_wait` uses `pokhara_bench`) will pick up new looks only when their set JSON flips (S15) — decide per clip then (clip flag override keeps old look if wanted).
- **Grass history:** TP3 (23 Dec) removed Flow picture-grass cards as fake; S07 must prove natural grass with geometry blades first and only use cards if they genuinely read.
- **Unrelated dirty tree:** engine repo has unrelated modifications (avatars, CHARACTERS.md, LOOKISM_R15.md, SAHIL.md). Never stage them.

## Deferred / out of scope

- New story, new clips, scripts, voice, captions, music, editing (after this program).
- Audio/SFX rework (`make_audio.py` stays).
- Non-Pokhara sets (must stay pixel-identical on the old path).
- Local 1080×1920 full renders (finals on GitHub Actions).
- Community skill installs without explicit user confirmation.
- Cast art changes (blocky R6/R15 stay as they are).

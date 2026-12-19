# FULL_ENGINE_STATE — town-story-engine forensic audit

Date: 2026-12-18 · Repo: `/home/sahil/town-story-engine` (WSL Debian; no such dir on Windows) · Read-only audit. Only output file: this report.
Method: `git status/log`, `ffprobe`/`ffmpeg volumedetect` on every `bounce/clips/*/out.mp4`, `py_compile` (to `/tmp`) on all 137 `.py` in `blender/ bounce/ tools/` → **137 OK, 0 syntax errors**, caller scan (import/subprocess/filename refs), JSON mesh/hash inspection of every avatar. `WIRED` = verified call chain from a CLI entry point; filename/docstring claims alone never counted.

## 1. Environment, git, repo map

| Item | Measured value |
|---|---|
| Branch / HEAD | `clean-english` @ `ab00373` "Sharpen Lookism cast faces…" (log: `c22ee16, f3c7c1f, dcc29d0, a0a50bc render-split…, 1f6a11b, 0fae143/21048fa Lookism ch1-3, 404f9ce, 5a38e67`) |
| Working tree | **DIRTY: 146 modified + 225 untracked = 371 entries** (`git status --porcelain`). Almost the whole R15/episode/audio layer is uncommitted. Remotes: `origin=CocajolaOffical/town-story-engine`, `fork=sahilstha0007/town-story-engine` |
| Python | system `python3 3.13.5`, no `python` alias; `~/tse-venv` py3.13.5 (same pkgs) |
| Blender local | `/usr/bin/blender` **4.3.2**; `settings.json: blender=""` → `settings.blender_exe()` (`settings.py:50-52`) falls back to PATH. CI uses **5.0.1** (see §2) — version skew is real |
| ffmpeg/ffprobe | 7.1.6 (Debian) |
| Importable (system + tse-venv) | `edge_tts ✓, PIL ✓, numpy ✓, scipy ✓` · `kokoro ✗, faster_whisper ✗, torch ✗, bpy ✗` (bpy only inside Blender). `~/tts-venv`: kokoro ✗, edge_tts ✗ too |

| Folder | Files | `.py` lines | Note |
|---|---:|---:|---|
| `blender/` | 7 | 399 (2 files) | `rbx_import.py` 263 + `props.py` 136 (name-collision, §3) |
| `bounce/` | 9,291 | 20,918 (106 files) | bulk = `clips/` frames (8,585 files) |
| `tools/` | 29 | 9,073 | cast-building + QA/report tools |
| `assets/` | 1,330 | 0 | avatars, models (31), textures, sfx (155 wav) |
| `episodes/` | 1 | 0 | only `test_manhwa_ep.json` |
| `.github/` | 4 | — | workflows only, §2 |
| `bounce/render/setlib/` | 62 | 1,563 (18 py) | §5 |
| `bounce/out/` | 541 | 0 | reports + QA stills, §6 |

Top-level (depth 3, excl. `.git/__pycache__/frames/cache`): `assets/{anims,avatars,avatars_classic(68),avatars_r15(17),cache,fonts,generated,models,signs,sfx,textures}` · `bounce/{audio,camera,clips(23),core,moves,render,scenes,tools,out}` · `blender/ tools/` · root entry points: `make_video.py, bounce/run.py, bounce/tools/{make_episode,story_render,plan_story}.py, settings.py, Makefile, setup_check.py, build_avatar.py, new_character.py`.

## 2. GitHub Actions & render infrastructure

All workflows are `workflow_dispatch` (no schedule). Runner everywhere `ubuntu-latest`, Python 3.12 via `setup-python@v5` with `cache: pip` (that is the *only* cache except Blender below). `pip install -r requirements.txt` = `numpy scipy pillow opencv-python-headless soundfile pocketsphinx edge-tts` (no kokoro/torch). `settings.json` is synthesised per-job with `render_jobs=1` (render-split/join) or `2` (render-video).

| Workflow (lines) | Trigger / inputs | Parallelism | Blender install | Render command (exact) | Artifact |
|---|---|---|---|---|---|
| `render-split.yml` (385) | dispatch: `clip, target=30, segs, seg_frames(JSON), export_blend, blend_seg=5, auto_join=true, chunk_frames=20, samples=24, res=1080x1920` | **Yes**: `voice` job → `prep-blender` → `render` job `strategy.matrix.include=fromJSON(jobs)`, `fail-fast:false`, timeout 240m, max 250 jobs, ≤26 chunks/seg. Each matrix job = 1 seg × ≤20 frames | `prep-blender`: `actions/cache@v4` key `blender-5.0.1-linux-x64-tar-v1` on tarball, uploads `blender-tar` artifact (1d); every job untars it. `voice` job additionally downloads Blender itself (duplication) | `python make_video.py voice $CLIP --target …` + `check`, then per part: `SEG=… BLENDER=… python bounce/run.py bounce/clips/$CLIP/story.py --fps 24 --res $RES --samples $SAMPLES --quality final --sheet-only [--frames a-b] --out bounce/clips/$CLIP/segs/$OUTSUFFIX` | `voice-<clip>` (7d), `part-<clip>-<seg><a..>` frames+bake (7d), join job merges frames by global number → `make_video.py post` → `<clip>-video` (30d) |
| `render-split.yml` `export-blend` job | same dispatch, `export_blend=true` | single seg | same tarball path | `bounce/run.py … --quality final --curves --out /tmp/blendbake`, then `blender -b --python bounce/render/export_blend.py -- bake.json seg.blend`, verify via `verify_blend.py` frames 1,40 | `blend-<clip>-seg<N>` (14d) |
| `render-video.yml` (117) | dispatch `clip=sneeze_teleports, mode=final\|preview` **+ push to main** path-filtered to itself/`sneeze_teleports/**`; `concurrency: render-<ref>, cancel-in-progress` | **No matrix** — 1 runner, whole clip, 180m | `actions/cache@v4` key `blender-5.0.1-linux-x64-v1` on extracted dir, else curl tarball (3 mirrors × 3 tries) | `make_video.py voice --target 12 --redo` + `check`, then `make_video.py preview $CLIP` **or** `make_video.py final $CLIP --jobs 2` (→ `story_render.py`, §3) | `<clip>-video` out.mp4 (30d) |
| `join-runs.yml` (96) | dispatch `clip, run1, run2?` | no render | **none installed** (ffmpeg only) | `gh run download` parts+voice from 1–2 runs, merge frames, `python make_video.py post $CLIP` | `<clip>-video` (30d) |
| `join-video.yml` (92) | dispatch `clip=elf_saved_christmas, oldrun=49257267473, newrun=49278381823` (hardcoded defaults) | no render | none | `dawidd6/action-download-artifact@v6` parts `…-(0\|1\|…\|16)$` + 7,12 from second run, rename folders, `make_video.py post`, blackdetect scan | `<clip>-video-fixed` (30d) |

**Makefile** (44 lines, itself untracked): `audit`→`python3 tools/engine_audit.py`; `check`→`py_compile` of 6 named files + `tools/r15_qa.py --only expr,turnaround,action,r6` + assert R15 grounding/expressions=9 from `asset_health.json`; `qa`→`r15_qa.py` + `engine_report.py assets`; `bench`→`engine_report.py bench`; `report CLIP=…`→`engine_report.py clip $(CLIP)` (errors if unset). `BLENDER` var computed but unused in any target.

## 3. Wiring matrix (CLI → execution verified)

Entry points that actually run: `make_video.py {voice,check,preview,final,post,demo,cast,new,dub,scriptcheck}`, `bounce/run.py <story.py>`, `bounce/tools/make_episode.py <episode.json>` (manual only — **no workflow/Makefile calls it**), `tools/{engine_report,r15_qa,engine_audit}.py` (Makefile), Blender-side scripts `blender_render.py / export_blend.py / verify_blend.py` (subprocess/`-b --python`). Everything else is library or dead.

| File | Lines | Status | Called by | Key functions / notes |
|---|---:|---|---|---|
| `blender/rbx_import.py` | 263 | **WIRED** | `blender_render.py:29, batch_worker.py:35` | `import_avatar, resolve_joint/part, R15_JOINTS:230` |
| `blender/props.py` | 136 | **DEAD_CODE** | nobody (shadowed) | Roblox-model `place()`; `import props` in renderers resolves to `bounce/render/props.py` because `bounce/render` is prepended last (`blender_render.py:27-28`). Same stem, different module = collision hazard |
| `bounce/run.py` | 110 | **WIRED** | CI render-split, `story_render.py:53` | bake → Blender → `post.captions/sheet/encode`. Accepts `--quality/--draft/--look/--frames`; **no `--tod/--style/--shutter/--outlines`** |
| `bounce/render/blender_render.py` | 1041 | **WIRED** | `run.py:86, core/episode.py` per-shot | main renderer, §3.1 |
| `bounce/render/batch_worker.py` | 405 | **DEAD_CODE** | **zero callers** (only its own usage docstring:5) | persistent-process renderer; never invoked by episode/story/CI paths |
| `bounce/render/sets.py` | 1506 | **WIRED** | `blender_render:166, batch_worker, setlib` | `build(), look_for:99, apply_tod_style:143, prop(), finish(), build_effects()` |
| `bounce/render/sets_school.py` | 783 | **WIRED** | `sets.py` (+ maze_kit, some setlib) | school/maze set builders |
| `bounce/render/setlib/*.py` (18) | 31–161 ea | **WIRED** (dynamic) | `sets.build:1085-88` imports `setlib/<set>.py` by name | §5; procedural only (no `images.load/TexImage` in any setlib file) |
| `bounce/render/vfx.py` | 582 | **BROKEN-partial** | `blender_render:956` (via `build_anime_vfx`) | duplicate def shadows first copy — §3.2 |
| `bounce/render/props.py` | 136 | **WIRED** | `blender_render:299, batch_worker:174` | `attach_props:116, build_prop:57` (phone/backpack/boba/stick/cash/umbrella) |
| `bounce/render/proplib.py` | 729 | **WIRED** | `blender_render:213, sets.py` | `build(kind,parent)` for `held` items via `propinfo.grip` |
| `bounce/render/aura.py` | 255 | **WIRED** | `blender_render:186 build, :906 update` per frame | character auras from bake `aura` key |
| `bounce/render/manhwa_look.py` | 156 | **WIRED*** | `blender_render:297` only if look/style enables cel/outlines and not draft | `apply_manhwa_look`; *never called by batch_worker (imported, unused) |
| `bounce/render/creatures.py` | 224 | WIRED | `sets.py` | creature builders |
| `bounce/render/maze_kit.py` | 272 | WIRED | maze `setlib/*` | shared maze geometry |
| `bounce/render/scarymonster.py` | 838 | WIRED-narrow | only `bounce/tools/horrorclown_render.py` | not in any episode path |
| `bounce/render/townmonster.py` | 137 | **DEAD_CODE** | nobody | — |
| `bounce/render/export_blend.py` / `verify_blend.py` | 218 / 36 | **WIRED** | render-split `export-blend` job only | bake → `.blend` export + verify |
| `bounce/core/anim.py` | 916 | **WIRED** | `run.py, plan_story, make_episode, episode` | `Scene.bake:726, Actor, Camera`; bake keys incl. `events, effects, held, held_props, joint_order` |
| `bounce/core/director.py` | 195 | **WIRED-partial** | `make_episode:188` lazily; `Scene.bake:821` consumes `focus_at` | 8 shot funcs exist; make_episode uses 3 (`shot_ots/closeup/wide`). **plan_story/story_render do not use Director** (they use `camera/shots.py`) |
| `bounce/core/episode.py` | 190 | **WIRED** | `make_episode._render_episode:207` only | per-shot cache renderer §3.3; also used by `lookism_showdown/make_clip.py` |
| `bounce/core/ease.py` | 226 | WIRED | `anim.py, plot_curves.py` | easing |
| `bounce/core/propinfo.py` | 146 | WIRED | renderers, `proplib, sets` | grip transforms |
| `bounce/core/setinfo.py` | 99 | WIRED | `sets.py, plan_story, crowd` | set metadata (`setlib/*.json`) |
| `bounce/camera/shots.py` | 1122 | **WIRED** | `plan_story` (auto shots) + scenes | the *actual* camera system of the main pipeline (not Director) |
| `bounce/camera/measure_cam.py` | 132 | DEAD_CODE | nobody (standalone `__main__`) | — |
| `bounce/moves/walk.py` | 476 | **WIRED** | `plan_story W.walk`, scenes | `walk_to` **does not exist** (verified `hasattr=False`) → make_episode walk beat crashes, §3.4 |
| `bounce/moves/act.py` | 536 | WIRED | `plan_story A.*`, social/combat/crowd | pose/point/wave/shock/slap/nod/look/loop |
| `bounce/moves/fall.py` | 450 | WIRED | `plan_story FL.*`, demo | trip_fall/fall_back/get_up… |
| `bounce/moves/jump.py` | 441 | WIRED | `plan_story J.*`, demo | jump/land/hop/pop_up |
| `bounce/moves/sit.py` | 631 | WIRED | `plan_story SI.*`, crowd, scenes | sit/stand/pin-base |
| `bounce/moves/use.py` | 127 | WIRED | `plan_story U.*`, actiontest | eat/ride/give/lie |
| `bounce/moves/crowd.py` | 97 | WIRED | `plan_story` walkers/groups | extras |
| `bounce/moves/combat.py` | 268 | **WIRED-partial** | `make_episode clash_exchange` only (+ QA, showdown clip) | jab/uppercut/roundhouse/dodge/block/stagger exist; **plan_story never imports combat** |
| `bounce/moves/social.py` | 138 | **WIRED-partial** | `make_episode gesture_explain` only | shove/point_accuse/facepalm/double_take/phone_scroll… unused by main pipeline |
| `bounce/moves/basic.py` | 270 | **DEAD_CODE** | **zero callers** | older basic moves (`idle/walk/jump/fall/sit/wave`) superseded by per-domain modules |
| `bounce/tools/plan_story.py` | 982 | **WIRED** | `make_video.py:42` → generated `story.py: build()` | main staging compiler; aliased imports `W/J/FL/SI/A/U/crowd/shots` |
| `bounce/tools/story_render.py` | 133 | **WIRED** | `make_video._render:193` (preview/final/post) | seg render via `run.py` (ThreadPool `--jobs`) → join → `post.captions` → `audio_tools/mix.py` → ffmpeg. `--tod/--style/--no-cache` parsed, **never used** (0 refs each) |
| `bounce/tools/make_episode.py` | 276 | **BROKEN** | manual CLI only | §3.4 — walk beat, lipsync, timing→mix all broken |
| `bounce/tools/post.py` | 225 | WIRED | `run.py, story_render, sets` | captions/sheet/encode |
| `bounce/tools/foley.py` | 92 | WIRED | `story_render:74` | per-seg SFX/ambience extraction |
| `bounce/tools/grade.py` | 85 | WIRED | `story_render` (`--grade vivid` default) | per-frame colour grade |
| `bounce/tools/dub.py` | 149 | WIRED | `make_video dub` | dubbing path |
| `bounce/tools/{vo_prep,frame_qc,picture_check,shot_check}.py` | 62/33/136/273 | WIRED | `make_video` check/voice stages | clip checks |
| `bounce/tools/compare.py, plot_curves.py, model_preview.py, thumb*.py, tb2/tb3/tb_debug.py, horrorclown_render.py, build_sfx_lib.py` | 20–316 ea | STUB/standalone | `run.py`→plot_curves only; rest manual/QA | tb* are thumb_blender test drivers; no pipeline caller |
| `bounce/scenes/*.py` (6) | 20–112 ea | WIRED-manual | via `run.py <scene>` / `r15_qa` | demo/bugtest/actiontest/gktest/proptest/setshow |
| `bounce/audio/voice_gen.py` | 105 | **WIRED** | `make_episode, lookism_showdown` | edge-tts + offline sine fallback §3.5 |
| `bounce/audio/lipsync.py` | 86 | **WIRED-narrow** | only `bounce/clips/lookism_showdown/make_clip.py:92`; imported-but-unused in make_episode | WAV RMS→mouth/face/head-nod §3.5 |
| `bounce/audio/captions.py` | 89 | **WIRED** | `core/episode.py:176` only | face-aware ASS from `scene_meta.json` heads §3.5 |
| `bounce/audio/sfx_mixer.py` | 101 | **WIRED** | `core/episode.py:170` | ffmpeg event-SFX+ambience+dialogue mix |
| `bounce/audio/gen_sfx.py` | 106 | WIRED | `sfx_mixer.generate_all()` | procedurally writes 14 WAVs to `assets/sfx/` if missing |
| `bounce/audio/bgm.py` | 180 | **DEAD_CODE** | **zero callers** (only own `__main__`, itself broken: `json` never imported at module scope) | silence-drop logic exists but is never applied anywhere §3.5 |
| `tools/engine_report.py` | 653 | **WIRED** | Makefile `qa/bench/report`, `make_episode._run_qa_report` | asset/clip/bench reports (§6) |
| `tools/engine_audit.py` | 216 | WIRED | Makefile `audit` | Stage-0 report generator (§6) |
| `tools/r15_qa.py` | 582 | **WIRED** | Makefile `check/qa` | R15 expression/turnaround/action/R6 QA renders |
| `tools/r15_build.py, r15_cast.py, r15_rig.py, r15_face.py, r15_hair*.py, r15_clothes.py, r15_male/female.py, lookism_*cast*.py, pretty_*.py, classic_*.py, make_cast.py, find_models.py, retarget_action.py, face_sheet.py` | 20–931 ea | BUILD-TIME only | chain among themselves (`r15_cast→r15_male/female→r15_rig→clothes/hair_styles`, `lookism_r15_paint→…`); all have `__main__` or are imported once | produced current `assets/avatars_r15/`; not runtime. `retarget_action.py` (113) uncalled — yet `_sample_r15_action` reads its output blend at render time |
| `bounce/clips/*/story.py` (16) | 5–16 ea | WIRED | `story_render/run.py` load `build(index)` | generated shims over `plan_story.load()` |

### 3.1 `rbx_import.py` · `blender_render.py` / `batch_worker.py` render settings

**`blender/rbx_import.py`:** (a) R15-first lookup is *not* in rbx_import — `import_avatar(dir)` takes a dir. Callers resolve: `blender_render.py:174-177` and `batch_worker.py:128-131` try `assets/avatars_r15/<avatar>` → `avatars_classic` → (if `PAINTED` env) `assets/avatars`; `director._eye_height:11` same order; `thumb.py:100` is **reversed** (classic first). (b) `R15_JOINTS:230-236` lists all 15 exactly. (c) Z=0 grounding: for the root part of an R15 rig, `z_ground = -min(LeftFoot/RightFoot center_y + min vert_y)` (`:187-195`), i.e. recomputed from mesh every import — `rig_meta.foot_min_z` is never read at render time. R6 path hardcodes `z_ground=3.0`. Returned `type=data["rig"]` (`:227`) — correct because every R15 `avatar.json` carries `"rig":"R15"`.

**Actual engine settings** (`blender_render.py:73-147`, duplicated in `batch_worker.py:57-99`):

| Mode | Engine | Samples | Shadows / RT | Motion blur / DOF / volumetrics |
|---|---|---|---|---|
| `--draft` | `BLENDER_WORKBENCH`, flat STUDIO+cavity, Standard view, compositing off, blur off (`:75-103`) | n/a (Workbench) | n/a | none; res/fps from `--draft-res 360x640`, `--draft-fps 15` defaults |
| `--quality preview` | `BLENDER_EEVEE_NEXT` else `BLENDER_EEVEE` (`:106`) | `--samples` (default 16; make_episode preview=8) | `use_shadows=True, use_raytracing=False, shadow_ray_count=1, shadow_step_count=4, use_fast_gi=False, shadow_resolution_scale=0.5, gi_diffuse_bounces=0` (`:119-122`) — **identical for preview and final** | blur if `--shutter/--blur>0` (default 0.18 in renderer, **0.0 via run.py**); DOF auto/fixed/off; world **mist pass** (`:142-147`, depth 60) instead of volumetric scatter |
| `--quality final` | same EEVEE | `--samples` (CI 24; make_episode 32) | **same tuple as preview** — raytracing still `False`. Only difference: compositor Glare `Quality=High` vs `Medium` (`:601/611`) | same |

So the docstring claim "`final` (raytraced GI, AO, more shadow rays)" (`blender_render.py:12`) is **false in code**: final = preview + more TAA samples + higher glare quality. `--tod/--style` feed `sets.apply_tod_style` (`sets.py:143-162`: 5 TOD presets w/ sun/haze/emit_scale; 4 style presets, `lookism_dramatic/manhwa_cel` enable cel+outlines). `--outlines auto|on|off` (`:66,295-297`) gates `manhwa_look.apply_manhwa_look`. Haze from TOD presets exists in look dicts, but renderer substitutes mist pass — no world volumetrics anywhere.
Via `bounce/run.py` (the CI/story path) none of `--tod/--style/--shutter/--outlines` can even be passed (no such args; verified), and `--blur` defaults 0.0 → **CI renders have no motion blur, no TOD/style override** beyond bake.json look.

**R15 joints in `blender_render.py`:** bake joints are R6-named (`Torso, Head, Left/Right Arm/Leg` — `anim.JOINT_ORDER` has only these 6). Renderer resolves via `resolve_joint` (`:770`) then *synthesises* all secondary R15 joints procedurally per frame (`:774-841`): LowerTorso = 40% torso euler + counter-twist (`:782-786`), Head stabilisation (`:787`), both `LowerArm` elbows (`:808-814`), both `Hand` wrists (`:815-820`), both `LowerLeg` knees + `Foot` ankles (`:822-834`), plus explicit `r15_joints`/`action` overrides (`:836-841`, action sampled from `assets/r15_actions.blend` loaded `:700-706`). Verdict: **all 15 joints are keyed**, but elbows/knees/ankles are formula-driven from the R6 parent channel + 1–2 frame lag — not from bake data or IK. `batch_worker.py:281-293` replicates this.

**Head boxes → `scene_meta.json`: PRESENT and wired in `blender_render.py:993-1022`** — projects every `Head` bound_box corner with `world_to_camera_view` per frame, writes `{frame,t,cut,heads:{actor:[x0,y0,x1,y1]}}` to `<outdir>/../scene_meta.json`, `WROTE_META` marker. `batch_worker.py` has **no** scene_meta code at all.

**`batch_worker.py` reuse:** single Blender process, manifest-driven (`:5`); on set change it deletes all collections/objects except cam and calls `_setup_scene` again — which does `read_factory_settings(use_empty=True)` (`:55,373`), i.e. a full reset, not a warm swap; shot 0 is also built twice (pre-loop build `:354` then loop `shot_set != None` rebuild `:363`). `orphans_purge(do_local_ids/do_linked_ids/do_recursive)` **is** called after every shot (`:394`). But: zero callers, no `scene_meta`, manhwa/VFX imported never called (`apply_manhwa/build_anime_vfx/bvfx.` — 0 occurrences). Header claim "only swaps camera/actor keyframes" is not what the code does.

### 3.2 VFX & props (`vfx.py`, `props.py`)

`vfx.build_anime_vfx` is defined **twice** (`:339` and `:513`); Python keeps the second. Renderer calls it once (`blender_render:956`, skipped in draft; per-frame `_vfx_update` in frame handler `:943`).

| Effect | Verdict | Evidence |
|---|---|---|
| 3D emotes (`emote_3d`) | WIRED | 2nd def `:522-534`; emitted by `anim.Actor.emote` → bake `effects` (`anim.py:256,768`) |
| Smear arcs (`punch_arc`) | WIRED | 2nd def `:535-537`, `_build_smear_arc:485` keyframes hide/scale; emitted by `combat.py:79,111,144` only |
| Impact frame flash (`impact_frame`) | WIRED (legacy compositor only) | 2nd def `:538-563` rewires `scene.node_tree` COMPOSITE node; emitted `combat.py:263-264` |
| `eye_uv_offset` (pupil tracking) | **DEAD** | no such symbol; `_setup_eye_uv_tracking/_update_eye_uv:51,79` called only from shadowed 1st def `:349,419` (which also references undefined `f` at `:419` — would NameError if live) |
| `mastery_trail` | **DEAD** | `_build_mastery_trail:128` only referenced `:377` (shadowed); no emitter sets `mastery` on effects |
| `ui_eye_glow` | **DEAD** | `:172,206` only from shadowed def |
| `ground_crack` | **DEAD** | `_spawn_ground_crack:239` only `:381` (shadowed) |
| `intro_card` | **DEAD in renderer** | `_build_intro_card:288` only `:390` (shadowed) — yet `make_episode` emits it (`:200`) and the sole test episode's first beat is an intro card |
| `split_standoff` | **DEAD** | `:330,393` shadowed; no emitter exists |

Held props: **WIRED two ways** — standardised props via `bounce/render/props.attach_props` on bake `held_props` (`blender_render:299`, from `anim.Actor.hold_prop:260`), and legacy `held` items (phone/camera/proplib) at `:311-320`, visibility windowed per frame in the handler (`:890-893`). `aura.update` also per-frame (`:906`).

### 3.3 anim / director / moves; make_episode / story_render / plan_story; cache

- `anim.py` is the spine (Scene/Actor/Camera/channels/springs, `world()` IK-ish posing, `bake()` with look_at override `:776-820` and director `focus_at`). `director.py` (195 lines, 8 public shots + trauma/whip/zoom) is consumed only via `Scene.director` if set.
- `plan_story.build_beat:453` dispatches ~30 verbs to `walk/jump/fall/sit/act/use/crowd` via aliases and `camera/shots.py` for coverage — this is the pipeline behind every `bounce/clips/*/story.py` and CI. It imports **neither combat nor social nor director nor basic**.
- `story_render.py` calls zero move/director functions itself; it shells to `run.py` per segment (`ThreadPoolExecutor --jobs`, default 3) then joins frames, extracts SFX via `foley`, burns word captions via `post.captions` (not face-aware), mixes via `audio_tools/mix.py`. `--no-cache/--tod/--style` are dead flags; there is **no caching at all** in this path — every run re-renders every segment (run.py even deletes existing frames `:83-85` unless `--frames`).
- `make_episode.py` compiles JSON beats → `anim.Scene` using only `social.gesture_explain`, `combat.clash_exchange`, `Director{shot_ots,closeup,wide}`, `Actor.emote/face/talking`, intro_card effect. Of 98 public move/director functions, it touches 6 names.
- **Shot cache (only in `core/episode.py`, used only by make_episode):** `_shot_hash:37` = SHA256[:12] over `{frames[f0:f1], effects±0.5s, set, actors, held, held_props, props, look, res, samples, tod, style, shutter, dof, draft, draft_res, draft_fps}`. **Excludes `quality`** (preview/final with same res/samples collide) and any renderer-code version. Cache dir: `<clip>/cache/shot_<NN>_<hash12>/` (`shot.mp4` + `scene_meta.json` + `frames/`). Hit condition (`:108`): both `shot.mp4` and `scene_meta.json` exist and not `--no-cache` → Blender is **not launched** for that shot (verified in code path); miss → fresh `blender_render.py` subprocess per shot (so make_episode path pays full Blender startup per shot — the dead batch_worker was meant to fix this), PNGs copied to `<clip>/frames/`, encoded `libx264 crf17`, concat `-c copy`, then `sfx_mixer` + optional ASS captions → `out.mp4`.

### 3.4 `make_episode.py` broken wires (verified in code)

1. **Walk beat crashes**: `:175 walk.walk_to(...)` — `bounce/moves/walk.py` defines `walk(a,t,x,y,…):364`, no `walk_to` (runtime `hasattr` = False). Any episode with a `walk` beat dies.
2. **Lip sync never applied**: `import lipsync:61`, timing built `:111`, but `_build_scene` never calls `apply_lipsync`; dialogue gets only fixed-window `a.talking(t, t_end)` (`:172`).
3. **Dialogue missing from final mix**: `_render_episode:220` calls `render_episode(clip_dir, baked, …)` **without `timing=`** → `episode.py:170` mixes with `timing={}` (no dialogue tracks, ambience+SFX only) and `:175` caption burn is skipped (`if timing and timing.get("words")`). The `vo.wav` make_episode carefully assembles (`_synth_dialogue:111-141`) is never consumed by episode.py. Corroborated on disk: `bounce/clips/test_manhwa_ep/` has line WAVs + `vo.wav` but **no `out.mp4`, no `final_audio.wav`, no root `scene_meta.json`** — only `cache/shot_00_*/` (1 of 2 shots; the 7.5s camera cut never rendered). Its clip report (§6) nevertheless describes a 360×640 10s video — stale/generated from a since-removed file.
4. `style` passed to renderer is actually the *look* name (`_render_episode:218 style=base_look`), and `tod` is read from bake which never sets it → always `"golden"` default.
5. `act` imported (`:57`), referenced 0 times.

### 3.5 Audio (`bounce/audio/`)

| Module | Ground truth |
|---|---|
| `voices.json` | **18 voices**: narrator + 17 `*_r15` (beom…zack). Each `{edge, rate, pitch, color}` |
| `voice_gen.py` | **edge-tts only** (`_edge_tts_async:45`, WordBoundary timings → ffmpeg 24k mono wav). Kokoro: not imported anywhere in `bounce/audio`, not installable-found (`kokoro=False` in system/venv/tts-venv). Fallback = offline sine-cadence synth (`_offline_synth_wav:14`) on any edge failure or `TSE_OFFLINE_TTS=1` — silent quality cliff, only a stdout WARN |
| `lipsync.py` | `apply_lipsync:22` reads each track WAV, per-frame RMS+ZCR → `talking_a/talking_o/neutral` + head nod into baked frames. Actor mapping: explicit `actor` else avatar-name match (`:37-39`) — the old ID-mismatch bug is fixed *in this file*, but make_episode still never calls it; only `lookism_showdown/make_clip.py:92` does |
| `sfx_mixer.py` + `gen_sfx.py` | WIRED via episode.py. `gen_sfx.generate_all` procedurally writes 14 files (footstep_brick/asphalt, skid, whoosh_light/heavy, punch_hit, punch_heavy_boom, block_thud, emote_pop/alert/anger, amb_j_high/basantapur/alley_night) into `assets/sfx/` if absent. `sfx_mixer` maps bake `events` (footstep→brick/asphalt by set, whoosh heavy→whoosh_heavy, impact intensity→boom/hit/block, emote→alert/anger/pop) with 0.14s step dedupe, ambience bed vol 0.22, dialogue vol 1.15, `amix normalize=0 + alimiter 0.92` → 44.1k stereo. `assets/sfx/` on disk: **155 wavs** (the 14 generated + 141 library files: footsteps×~24, ui×~25, hits, amb_*) |
| `bgm.py` | **DEAD_CODE, never applied.** `apply_bgm_and_silence:91` implements 0.25s pre-impact silence drops (`:122-131`, reads `scene_json["events"]` kind `impact_frame`), −14dB duck + extra −16dB under speech, procedural 112bpm fallback loop. Zero callers; `assets/bgm/` **does not exist** so `_load_bgm_track` always falls through to procedural. Episode JSON `"bgm"` field and make_episode `--music-db` are decorative in this path (story_render's `--music-db` feeds the *other* mixer, `audio_tools/mix.py`). Nobody applies silence drops in FFmpeg or numpy anywhere |
| `captions.py` | **Truly reads frame-level Head boxes** — `build_ass(timing, scene_meta_path,…):44` loads merged `scene_meta.json`, `_safe_margin_v:22` scans frames in `[t0,t1]` for any head with `y1>0.68 and y0<0.88` → moves caption to top (`MarginV 6%`) else lower-third (19%). It is a *vertical-band* heuristic, not a full caption-rectangle collision test, and horizontal position is never considered. Only reached via episode.py when timing passed — which make_episode doesn't |

## 4. Character & asset inventory

`assets/avatars_r15/` — 17 avatars, every one: 15 parts, 15 declared joints, `rig_meta.foot_min_z = 0.0`, base part faces = **5,502 for all 17** (identical topology; geometry differs by preset scaling — UpperTorso vert hashes all distinct except hyeji≡soojin). Poly counts below are `asset_health.md` totals (parts+accessories). "Actual foot min" = mesh-derived `center_y+min(vert_y)` (Roblox up-axis), whose negation is exactly what `rbx_import` uses — i.e. meta `0.0` is the *post-grounding* claim, mesh itself sits at −root_offset.

| Name | Gender / preset | foot_min_z (meta / actual) | Polys | 3D clothes shells | Hair mesh | Expr |
|---|---|---|---:|---|---|---:|
| beom_r15 | male / slim_nerd, v_jaw, tidy_part | 0.0 / −1.9108 | 7,090 | collar+tie only (no jacket) | unique `beom_hair_manhwa` 856f | 9 |
| daniel_new_r15 | male / model_athletic, two_block | 0.0 / −2.1701 | 7,682 | jacket_ut+lt, lapels, collar, tie | unique 960f | 9 |
| daniel_r15 | male / chubby, messy_bowl | 0.0 / −1.7196 | 7,158 | collar+tie only | unique 968f | 9 |
| goo_r15 | male / model_athletic, swept_blonde | 0.0 / −2.1428 | 8,146 | jacket+lapels+collar+glasses | unique 1,144f | 9 |
| gun_r15 | male / muscular_tall, square, slick_back | 0.0 / −2.2520 | 7,702 | jacket_ut+lt+lapels | unique 1,200f; scalp_core ≡ jake's | 9 |
| hyeji_r15 | female / slim, soft_fem, hime_cut | 0.0 / −1.8562 | 7,830 | collar+tie+skirt3d | unique 1,248f | 9 |
| jake_r15 | male / muscular_tall, slick_back | 0.0 / −2.2247 | 7,922 | jacket+lapels+collar+tie | unique 1,200f | 9 |
| james_r15 | male / model_athletic, pink_curtain | 0.0 / −2.1701 | 7,798 | jacket+lapels+turtleneck | unique 1,008f | 9 |
| johan_r15 | male / model_athletic, shaggy_brown | 0.0 / −2.0882 | 7,766 | jacket+lapels+collar | unique 1,088f | 9 |
| logan_r15 | male / heavy_bulky, square, logan_pomp | 0.0 / −2.3544 | 7,526 | jacket+lapels+collar | unique 848f | 9 |
| mae_r15 | female / slim, wavy_bob | 0.0 / −1.8835 | 8,170 | jacket+lapels+skirt3d | unique 808f; scalp ≡ mrs_park | 9 |
| mira_r15 | female / petite, long_soft_wavy | 0.0 / −1.8289 | 8,882 | jacket+lapels+bow+skirt3d | unique 1,528f | 9 |
| mrs_park_r15 | female / mature, mature_bob | 0.0 / −1.7196 | 7,310 | jacket+lapels (no skirt) | unique 808f | 9 |
| prashna_r15 | female / slim (no jaw/hair fields in meta) | 0.0 / −2.0475 | 12,634 | collar only; dress via limb_dress textures | **unique high-poly** `PrashnaHairR15` 6,376f + core 756f | 9* |
| soojin_r15 | female / slim, high_ponytail | 0.0 / −1.8562 | 7,526 | collar+bow+skirt3d | unique 952f | 9 |
| vasco_r15 | male / muscular_tall, pompadour_tall | 0.0 / −2.3066 | 7,250 | jacket_ut only (no lt/lapels) | unique 1,056f | 9 |
| zack_r15 | male / model_athletic, spiky_undercut | 0.0 / −2.1428 | 7,582 | jacket+lapels | unique 1,080f | 9 |

*prashna has 8 expression PNGs + base `limb_head.png` (=neutral); all other 16 have 9 variant PNGs + base, including **both** `limb_head_shock.png` and `limb_head_shocked.png` (alias pair the renderer tries in order, `blender_render:928-934`). Hair *textures* (`acc_hair_<name>.png`) are per-avatar unique for all 17. Clothes shells are accessory meshes parented to torso parts (jacket_ut 472f / jacket_lt 236f identical counts wherever present, skirt3d 640f).

**Male vs female geometry — distinct, not shared:** measured UpperTorso bounds (Roblox units, x/y half-extents): gun ±0.819/±0.946, vasco ±0.833/±0.968, jake ±0.779/±0.934 vs hyeji/soojin ±0.557/±0.779, mira ±0.535/±0.768. LowerTorso: females ±0.69–0.80 wide hips vs males ±0.40–0.56. Same face-count topology, genuinely different silhouettes per preset. (Named males checked: gun, vasco, logan ±0.77/±0.989 heavy_bulky, jake, daniel_new — all distinct hashes/bounds.)

- `assets/avatars_classic/`: **68 R6 avatars**, **zero** stray `*_r15` folders ✓ (but `assets/avatars/prashna_r15/` exists as a stray duplicate of the R15 prashna — the `PAINTED`-env fallback target).
- `assets/props/` **MISSING** (props are code-built in `render/props.py`+`proplib.py`, no asset dir). `assets/bgm/` **MISSING**. `assets/r15_actions.blend` present (401,868 B; loaded by renderer, §3.1). `assets/sfx/` 155 wav + `LICENSES.md`. `assets/models/` 31 Roblox model folders feed `blender/props.py`/sets. `assets/cache/` 21 `.bin` blobs (untracked).

## 5. Sets, episodes, rendered clips

`bounce/render/setlib/` — 18 sets, each `build(rng, lk)` procedural geometry + flat/emissive materials (0 image textures in any setlib `.py`; photo textures `assets/textures/{asphalt,concrete,grass}_{col,nrm}.jpg` are used only by `sets.py:453-474` ground material). Every set has a sibling `.json` look metadata consumed by `sets.look_for:102-105` and `core/setinfo.py`.

| Set | Lines | Key features |
|---|---:|---|
| basantapur | 134 | enclosed Durbar Square courtyard, staged corridors |
| j_high | 101 | J High courtyard + Seoul perimeter |
| alleyway_night | 54 | wet alley, neon, vending machine, fence, overhead lines |
| classroom | 161 | school classroom (largest setlib file) |
| rooftop_sunset | 129 | rooftop at sunset |
| dining_room / dmv_office / doctor_office / map_room / playground / north_pole / snow_cabin / snow_house | 62–107 ea | saved one-scene sets (Thanksgiving kitchen, DMV waiting room, exam room, map room, playground, Santa plaza, cabin, house+tree) |
| maze_hall / maze_gate / maze_deadend / maze_exit / maze_aerial | 31–98 ea | maze series via `maze_kit.py`; maze_hall is the only file with no `mat(` calls |

`sets.py:1071 build()` also owns the older procedural sets (baseplate, park, school_front, etc. via `sets_school.py`). TOD/style presets live in `sets.py:119-162` (§3.1).

**Episodes/clips:** `episodes/` = only `test_manhwa_ep.json` (10s, basantapur, gun+daniel_new, intro+dialogue+combat+emote+ots beats). `bounce/clips/` = 21 clip dirs (+ stray `audio/`). 16 have `plan.json`+generated `story.py` (door_no_house_1-5, elf, five_minutes, food, hus, huss×2, laugh, lookism_ch1-3, one_more, romeo, sneeze); `lookism_showdown/` (own `make_clip.py`, the only lipsync caller) and `prashna_basantapur/` (`run_clip.py`) have neither. Existing `out.mp4` probed for real:

| Clip | Res @ fps | Codec | Dur | Size | Audio | volumedetect mean/max |
|---|---|---|---:|---:|---|---|
| elf_saved_christmas | 1080×1920 @24 | h264 | 45.15s | 27.5 MB | aac 2ch 48k | −17.3 / −3.9 dB |
| huss_huss_party | 1080×1920 @24 | h264 | 77.92s | 69.0 MB | aac 2ch 48k | −17.3 / −3.8 dB |
| huss_huss_town | 1080×1920 @24 | h264 | 53.38s | 43.2 MB | aac 2ch 48k | −16.9 / −3.8 dB |
| laugh_falls_down | 540×960 @24 | h264 | 11.99s | 4.8 MB | aac 2ch 48k | −17.1 / −3.9 dB |
| one_more_game | 1080×1920 @24 | h264 | 29.83s | 28.3 MB | aac 2ch 48k | −17.0 / −3.9 dB |
| prashna_basantapur | 540×960 @30 | h264 | 5.00s | 2.1 MB | **none (no audio stream)** | n/a |
| romeo_juliet | 1080×1920 @24 | h264 | 26.03s | 22.4 MB | aac 2ch 48k | −17.0 / −3.9 dB |
| sneeze_teleports | 1080×1920 @24 | h264 | 12.00s | 12.0 MB | aac 2ch 48k | −17.3 / −4.0 dB |

Uniform −17 dB mean / −3.9 dB max across all voiced clips = the `story_render→audio_tools/mix.py` chain's fixed levelling, not per-clip mastering.

## 6. Existing reports snapshot (`bounce/out/reports/`, `bounce/out/qa/`)

`reports/`: `ENGINE_AUDIT_REPORT.md` (9.3 KB, 2026-12-17, baseline `ab00373`), `engine_audit.json`, `asset_health.{md,json}` (8.7 KB / 85 KB), `render_benchmark.{md,json}`, `lookism_ch1_report.{md,html,json}` (**21.8 MB each** — base64 contact strip inlined), `test_manhwa_ep_report.{md,html,json}` (1.2 MB each, same bloat), `scene_meta.json`, `_bench/` + `_baseline_frames/` PNGs. `qa/`: ~90 files — turnaround/expression grids, set overviews, `_tmp_*` single-frame probes (incl. `_tmp_mf_batch`, `_tmp_mt_batch` batch-worker test frames), and a **0-byte `scene_meta.json`**.

Key recorded findings: audit baseline = 5-frame preview 25.7s wall (5.14 s/f incl. startup), cold start 1.6s; benchmark (2026-12-18, Blender 4.3.2): draft 2.98 s/f cold, preview 360×640@4spp 2.65 s/f, final 1080×1920@12spp **16.4 s/f cold / 19.5 warm** (warm *slower* — cache does not help in that harness); asset_health: 17/17 R15 PASS, 68 R6 WARN (missing 3D clothes), 0 leaks.

**Contradictions between those reports and current code/on-disk state:**
1. Audit P0 "`prashna_r15 rig_meta foot_min_z=-2.04751 FAIL`" — **now fixed**: current meta = 0.0, and mesh-derived grounding passes for all 17 (asset_health agrees). Audit is stale here.
2. Audit "MISSING: no Makefile, no --draft, no batch worker, no make_episode.py, no classroom/rooftop sets, no BGM mixer, no mastery/eye/intro effects" — **all now exist in tree** (untracked, added after the Dec-17 baseline): Makefile, `--draft`, `batch_worker.py`, `make_episode.py`, `classroom.py`+`rooftop_sunset.py`, `bgm.py`, first-copy VFX in `vfx.py`. But existence ≠ wiring: batch/BGM are dead code and most VFX are shadowed (§3) — the audit's *conclusion* (not main-pipeline) still holds for different reasons.
3. Audit P0 "lip sync silently misses actors whose ID ≠ avatar" — **fixed in `lipsync.py:37-39`** (avatar-name fallback + miss reporting), yet make_episode never calls it, so user-visible behaviour is unchanged.
4. Audit "`final` = raytraced GI" framing / code docstring — **false**: final disables raytracing identically to preview (`blender_render:119`).
5. Audit "cache omits quality" — **still true**: `_shot_hash` has no `quality` field (verified). Audit "story_render --no-cache unused" — still true.
6. `test_manhwa_ep_report.md` claims a 360×640 10s video + freeze spans, but the clip dir has **no `out.mp4`/`scene_meta.json`/`final_audio.wav`** and its report's Audio section misreads codec as `h264` (first-stream bug — same bug in `lookism_ch1_report`). Reports are not reliable evidence of rendered output; ffprobe (§5) is.
7. Benchmark "final" numbers use samples=12@1080p, while CI final = samples 24 and make_episode final = 32 — expect ~2–2.7× the 16.4 s/f figure in real final renders.

## 7. Top 10 real bottlenecks & broken wires

1. **`make_episode.py` (the only declarative episode compiler) cannot finish an episode.** Walk beat → nonexistent `walk.walk_to` (`make_episode.py:175` vs `walk.py:364`); `_render_episode` drops `timing` (`:220`) so episode.py mixes no dialogue and burns no captions (`episode.py:170,175`); lipsync imported never called (`:61`). Its sole test episode has no `out.mp4` on disk. Everything episode-shaped must currently go through the older `plan_story→story_render` path instead.
2. **`vfx.py` duplicate `build_anime_vfx` silently kills half the VFX stack.** Second def (`:513`) shadows first (`:339`): eye-UV/pupil tracking, mastery trails, UI eye glow, ground cracks, intro cards, split standoff are all **DEAD_CODE** despite the renderer "calling VFX" every frame (`blender_render:956,943`). The shadowed copy also contains a NameError (`f` undefined, `:419`).
3. **BGM + pre-impact silence drops are implemented but never applied.** `bgm.apply_bgm_and_silence` has zero callers, `assets/bgm/` doesn't exist, and its `__main__` crashes on unimported `json`. No code path ducks/drops music before impacts; the `bgm` episode field and `--music-db` flag (make_episode) do nothing.
4. **"Final" quality is a placebo.** Preview and final share the identical EEVEE tuple with `use_raytracing=False, gi_diffuse_bounces=0` (`blender_render.py:119-122`, `batch_worker.py:78-81`); only TAA samples + glare quality differ. At CI samples=24/1080×1920 this is the dominant cost (benchmark: 16.4 s/f @12spp) buying no GI/shadow quality — CPU-bound GitHub runners pay ~2× that per frame for zero visual delta.
5. **The persistent batch renderer is dead and the live cache path pays full Blender startup per shot.** `batch_worker.py` has zero callers, resets the whole factory scene on set change (`:55,373`), builds shot 0 twice, writes no `scene_meta.json`, and never calls the manhwa/VFX it imports. `episode.py` instead spawns a fresh Blender per shot — startup+set+avatar import tax on every cache miss, exactly what batching was for.
6. **Shot cache key excludes `quality` (and renderer version).** `_shot_hash` (`episode.py:37-61`) hashes res/samples/tod/style/shutter/dof/draft but not quality — a preview-cached shot can be served as "final". (`story_render.py` has no cache at all: `--no-cache` is a dead flag, `:37`.)
7. **R15 secondary joints are formulas, not animation.** Elbows/knees/ankles/wrists/LowerTorso are synthesised from the R6 parent euler + frame lag (`blender_render:805-834`); bake data carries only 6 R6 channels (`anim.JOINT_ORDER`). Knee bend is a pure function of leg swing (`:825`) — no foot planting/IK, so stride/contact quality is capped regardless of move quality. `r15_actions.blend` overrides exist but only fire when a beat sets `action` (make_episode never does).
8. **Combat/social/Director are boutique, not pipeline.** `plan_story` (all 16 shipped clips + CI) imports none of them; `make_episode` wires 6 of 98 move/director functions and combat's `punch_arc/impact_frame` effects only fire there. The richer combat layer (`combat.py` mistargets: stance/jab/uppercut/roundhouse/dodge/block) is exercised only by QA scenes and `lookism_showdown/make_clip.py`.
9. **Audio quality cliffs are silent.** `voice_gen` falls back from edge-tts to a sine-cadence buzzer on *any* exception (`voice_gen.py:14-43,82`) with one stdout WARN; Kokoro is referenced in settings/CLAUDE-era docs but is not importable in any venv present. Face-aware captions exist (`captions.py`) but only on the make_episode path that never passes timing — shipped clips use `post.captions` word-burns with no face avoidance. QA report audio probing reads the video stream as audio (§6.6).
10. **Repo state itself is the risk multiplier.** 371 uncommitted/untracked entries: the entire R15 cast, setlib, audio layer, Makefile, workflows' Blender-5.0.1 assumption (local Blender is 4.3.2 — `BLENDER_EEVEE_NEXT`/compositor-group code paths behave differently across the two), and `vfx.py`'s shadowed-defect all live only on this disk. Reports in `bounce/out/reports/` are partly stale (pre-draft/pre-batch baseline) and partly bloated (21.8 MB base64 clip reports), so they mislead more than they measure. Until committed, a CI checkout (which sees only HEAD `ab00373` + tracked files) contains **none** of §3–§4's R15/episode features — `assets/avatars_r15/` is untracked, so a fresh CI runner falls back to R6 classic avatars.

---
*Audit scope note: file listing in §1 summarises the depth-3 tree (9,291 files under `bounce/` are dominated by clip frames); all counts, ffprobe/volumedetect numbers, mesh hashes/bounds, and line references above were produced by executed commands during this audit.*

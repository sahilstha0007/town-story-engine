# ENGINE_STATE_V2 — Forensic Audit (2026-12-19, read-only)

Method: every claim re-verified in code/on disk this session (git, AST, compile sweep,
ffprobe/ebur128, PIL pixel math, mtimes, headless-Blender inspection). Docstrings/old reports
treated as untrusted. Note: `out.mp4` regenerated 01:47 by a render launched under the previous
task; audio/pixel numbers measured on the 01:25 file, then re-verified on final file (11/11 PASS).

Legend: `WIRED_OK` works · `PARTIAL` gaps · `DEAD_CODE` never invoked · `BROKEN` fails · `MISSING`.

---

## 1. Git, Environment & CI Readiness

| Check | Evidence |
|---|---|
| Branch/HEAD | `clean-english` @ `ab00373`; tree = **147 modified, 204 untracked, 1 deleted** |
| `assets/avatars_r15/` (17 avatars, 22 MB) | **0 tracked** |
| `episodes/`, `bounce/audio/` | **0 tracked** |
| `bounce/core/{director,episode}.py`, `bounce/render/{vfx,manhwa_look,props,aura,batch_worker,intro_card_image}.py`, all `setlib/*.py`, `bounce/tools/make_episode.py`, `tools/{r15_cast,r15_clothes,engine_report,verify_ep_pixels}.py` | **untracked** |
| `.github/workflows/render-episode.yml` | **untracked — CI cannot see it** |
| `.gitignore` | ignores `settings.json`, `bounce/clips/*/`, `bounce/out/` (correct); R15 paths merely never added |

**`git push` now:** GitHub gets only the tracked tree (Pipeline A + classic avatars). **None** of
Pipeline B reaches CI — the episode factory exists only on this machine.

| Env | Local | CI |
|---|---|---|
| Blender | **4.3.2** | **5.0.1** everywhere — skew on all API surfaces |
| Python | edge_tts/PIL/numpy/scipy/soundfile ✓; kokoro/faster_whisper/librosa ✗ | render-episode installs only `edge-tts numpy pillow` (tracked `requirements.txt` adds scipy/opencv/soundfile/pocketsphinx) |
| Compile sweep | **138 `.py`** (`blender/ bounce/ tools/`) — **0 failures** | — |
| `settings.json` | present, gitignored ✓ | recreated in render-split only |

### Workflow audit

| Workflow | Tracked | Verdict |
|---|---|---|
| `render-split.yml` (385 ln) | ✓ | Pipeline A, mature: 1-based frames (`:126`), ≤26 chunks/seg, 240-min timeout, `bounce/run.py --sheet-only` |
| `render-video.yml` (117) | ✓ | Pipeline A single-run |
| `join-video.yml`, `join-runs.yml` | ✓ | assembly helpers |
| `render-episode.yml` (201) | ✗ | Pipeline B — **BROKEN** (below) |

`render-episode.yml` defects (verified in file):
1. prep: `cd bounce && python3 tools/make_episode.py <episode> --draft` — episode path resolves
   under `bounce/` (not found); `--draft` bakes from a Workbench render.
2. Chunk matrix **0-based** (`f0=i`) but `blender_render.py --frames` is 1-based → off-by-one.
3. Chunk `outdir` lacks `frames/` subdir; join globs `chunks/*/frames/*.png` → empty video.
4. Join calls `render_episode(...)` which **re-renders shots** (discards matrix work); QA calls
   `bounce/tools/engine_report.py` — real path `tools/engine_report.py`.
5. `--outlines` passed bare; renderer expects `--outlines on|off`; matrix string `"false"` is truthy.
6. No Blender download cache: ~300 MB × **72 jobs** (60 s@24fps, 20 f chunks), `max-parallel: 4`.

Blender 5.0.1 risks (code-inspected): compositor 5.x node-group + 4.x `scene.node_tree` branches
both present; EEVEE name feature-detected (`blender_render.py:106`); `ShaderNodeUVWarp` fallback
exists but dead. **No 5.0.1 test has ever been run locally.**

---

## 2. Ground-Truth Verification of Recent Fixes

### 2.1 `bounce/render/vfx.py` (AST: **zero duplicate defs**)

| Symbol | Line | Status | Evidence |
|---|---|---|---|
| `_setup_eye_uv_tracking` | 57 | `DEAD_CODE` | call commented (`:415`) |
| `_setup_ui_eye_glow` | 204 | `DEAD_CODE` | call commented (`:416`) |
| `_update_eye_uv` | 103 | `DEAD_CODE` | called per-frame (`:527`), state always empty → no-op |
| `_apply_intro_card` (Blender card) | 386 | `DEAD_CODE` | no-op `:387-388`; card now FFmpeg (§2.4) |
| `_build_intro_card_image` | 369 | `WIRED_OK` | delegates to pure-PIL `bounce/render/intro_card_image.py` |
| `_build_smear_arc` | 593 | `WIRED_OK` | 12 tapered emissive boxes; visible @6.2s frame |
| `_spawn_ground_crack` | 312 | `PARTIAL` | procedural-noise decal; visible damage mostly debris chunks |
| `impact_frame` | 449-452 | `WIRED_OK` | 4.x + 5.x compositor flash branches |
| `_build_mastery_trail` | 160 | `DEAD_CODE` | no emitter (grep: vfx-only refs) |
| `_build_split_standoff` | 395 | `DEAD_CODE` | no emitter anywhere |

### 2.2 `test_manhwa_ep/out.mp4` pixel & audio audit

Final file: **2,478,617 bytes**, h264 **540×960**, **10.000 s**, aac 44.1 kHz (`ffprobe`).
Loudness: **−17.3 LUFS integrated, −3.0 dBFS true peak** (ebur128). `timings.json` =
`{words, times, duration:6.164}` — **no `tts_fallback` key exists**.

Black-head check (frames→`/tmp`, boxes from `scene_meta.json`, 1200 frames):

| t | Actor | Skin % (R>140,G>95,B>70,R>B) | Near-black % (RGB<30) |
|---|---|---|---|
| 1.6 s | gun `[0.123,0.269,0.911,0.636]` | **59.6%** | 10.4% (hair/eyes) |
| 4.4 s | daniel `[0.130,0.284,0.914,0.653]` | **45.2%** | 5.2% |

Source cheeks: gun `limb_head.png` mean RGB **(232,184,142)**, daniel **(234,192,155)**.
Gate ≥25% **PASS**. `verify_ep_pixels.py` re-run on final file: **11/11 PASS**.
True root cause (found forensically): face-swap fell back to
`assets/generated/faces/neutral.png` (black + giant white eyes) when `face="neutral"`
(gun: 240/240 frames). Fixed `blender_render.py:938` — R15 never uses generated R6 faces.

### 2.3 Captions

`captions.ass`: **11 Dialogue lines, 0 overlaps** (`all(a.end<=b.start)`), min gap **0.020 s**:
`1.10–1.35 THIS TOWN REMEMBERS · 1.37–1.60 · 1.62–2.11 · 2.13–2.32 EVERY PUNCH · 2.34–2.87 ·
3.60–3.87 THEN LET ME · 3.89–4.02 · 4.04–4.13 · 4.15–4.39 MAKE NEW MEMORIES · 4.41–4.59 · 4.61–5.35`.
Mechanism: global-index clamp + final sort/clamp (`captions.py:96`); `captions.json` written
(`captions.py:151`). QA report: `caption_face_collision={checked:true, collisions:[]}`;
independent recomputation: **0 collisions**. **PASS**.

### 2.4 Intro card — 2D FFmpeg overlay ✓
PIL-built RGBA diagonal banner (`bounce/render/intro_card_image.py`, dark band + red slashes +
white title), composited via `overlay=0:0:enable='between(t,t0,t1)'`
(`bounce/core/episode.py:200-230`). On disk: `intro_card.png` **540×960**, alpha>10 fraction
**20.5%** (center band), max alpha 255; t=0.3s frame visually confirmed readable. PASS.

### 2.5 Jacket collar & Basantapur horizon ✓
`tools/r15_clothes.py` `_build_jacket_torso`: top extended to full UpperTorso height (`:156`),
neck pinch to 70% radius for ty>0.88 (`:179-180`), shoulder clearance +0.022 kept. Rebuild
proof: source mtime 2026-12-18 18:27 < `gun_r15/avatar.json` 19:07 < `daniel_new_r15` 19:08. PASS.
`basantapur.py`: south (+Y) shophouse row (`:102-110`, 5 buildings y≈28–30) + 4 corner fillers
(`:112-116`, NW at (−44,−28) closes the exact gap the 8.8s closeup used to stare through).
Visually: 8.8s now shows brick shophouse behind actor. PASS.

### 2.6 Cleanup & dead code

| Item | State |
|---|---|
| `blender/props.py` | **gone** ✓ (note: distinct `bounce/render/props.py` is live) |
| `assets/avatars/prashna_r15/` | **gone** ✓ (cast copy lives in `avatars_r15/prashna_r15`) |
| 0-byte `bounce/out/qa/scene_meta.json` | now 132 bytes — junk stub remains, harmless (ignored dir) |
| `bounce/render/batch_worker.py` (16,864 B) | `DEAD_CODE` — only self-references; never called by episode/run/CI |
| `bounce/audio/bgm.py` | `WIRED_OK` via `episode.py:184-185` (ducking + 0.25 s pre-impact silence) — but `assets/bgm/` **does not exist** → always procedural synth fallback |

---

## 3. Pipeline Architecture & Wiring Map

**A (legacy/CI):** `make_video.py` → `bounce/tools/plan_story.py` → `bounce/tools/story_render.py`
→ `bounce/run.py` → shared `blender_render.py`. **B (R15 episode):**
`bounce/tools/make_episode.py` → `bounce/core/episode.py` → `blender_render.py`.

| Capability | A | B | Exact gap |
|---|---|---|---|
| R15 avatars/expressions | `PARTIAL` same renderer; classic story clips, no R15 expression bake in `story.py` clips | `WIRED_OK` per-frame `limb_head_*` swap, blink cycle (`blender_render.py:~920`) | A never exercises R15 faces in CI story clips |
| `director.py` (OTS/two-shot/Dutch/trauma/look_at) | `MISSING` — 0 story clips use Director; raw `scene.cut` only | `WIRED_OK` (`make_episode.py:185-198`; trauma via `combat.py:266`; Dutch only in manual `lookism_showdown/make_clip.py:72`) | A has no multi-camera language |
| Move packs | `PARTIAL` walk/act code | `WIRED_OK` walk/act/combat/social/clash | `assets/r15_actions.blend` = **1 action** (`martial_taunt`, 0–36f, 6 fcurves, 0 objects) — both pipelines effectively code-driven; blend path `blender_render.py:701` |
| VFX | `PARTIAL` emote/hole (shared Blender side) | `WIRED_OK` smear/crack/impact/intro-overlay; `DEAD_CODE`: mastery, split, eye-glow/uv | mastery+split have no emitters in either |
| Lighting/look (`--tod/--style/--outlines/--shutter`, DOF) | `PARTIAL` tod/style via run.py flags | `WIRED_OK` (`blender_render.py:65-68,106`; cel+outlines `manhwa_look.py`; DOF 2.8) | CI B defaults `lookism_dramatic` ≠ episode `manhwa_cel` |
| Audio (voices/lipsync/SFX/BGM/captions) | `PARTIAL` edge-tts voice; captions via separate `post.captions` (`run.py:114`); **no lipsync/SFX-mix/BGM** | `WIRED_OK` multi-voice + lipsync (`make_episode.py:283`), `sfx_mixer` (`episode.py:174`), bgm ducking, face-aware `.ass` | A's audio is voice-only; lip-sync exists only in B |
| Shot cache | `MISSING` (per-segment re-render) | `PARTIAL` per-shot SHA-256 (`episode.py:37`) — hash omits **code versions** → stale frames after renderer edits (bit us: face fix needed `--no-cache`) | batch_worker dead; shots sequential (no parallelism) |
| GH Actions matrix | `WIRED_OK` render-split (tracked, proven pattern) | `BROKEN` render-episode (untracked + 6 defects §1) | B has no working CI |

---

## 4. Deep Quality Bottleneck Audit

### 4.1 Characters/rigs/shading
17 R15 avatars, template-uniform: **15 parts, ~4,160 verts, 5,502 faces each** (counts from
`avatar.json`); `prashna_r15` diverges (3,799 verts, 9 head textures vs 10, 3 accessories vs 4–8).
Every head ships 9–10 expression textures (identity/angry/blink/happy/sad/shock/shocked/smirk/
talking_a/talking_o) — but swap logic only ever selects angry/shocked/blink/talking/neutral-orig;
happy/sad/smirk are **unreachable** from episode JSON. Hair: one generator
(`tools/r15_hair_styles.py:241 build_hair(style,…)`, strand strips + crown/back shell) with
per-character params — consistent quality, limited silhouette variety. `manhwa_look.py` cel:
ShaderToRGB 3-band ramp (skin shadow tint `(0.70,0.56,0.58)`), 78% emission mix, hair gloss band,
inverted-hull outlines 0.008 (head) / 0.0105 (body) — outlines read well at 540×960 but risk
speckle at 1080×1920. Weaknesses: identical body template under all clothing; flat texture-painted
skin (no subsurface variation); neck seam visible where head meets pinched collar; hands/feet are
texture-only (no knuckle/toe geometry); prashna_r15 built by a different path → style drift.

### 4.2 Animation/kinematics
All motion is code-keyframed (`anim.py` + `bounce/moves/*`); `r15_actions.blend` contributes
**one** 36-frame taunt. R15 secondary solver (`blender_render.py:~801-840`) is **heuristic lag
offsets**, not IK: elbow `min(1.52, 0.28+…)`, knee `−min(1.60, 0.14+…)`, wrist from arm delta —
feet are not planted, so walk cycles slide; `idle_breathe` (`act.py:525`, trapezoid wave
torso.pitch/head.nod) is additive and subtle. Hitstop/anticipation live in `combat.py` moves.
Net: motion reads puppet-stiff beyond dialogue gestures; no retargeted mocap library exists
(`tools/retarget_action.py` present, library empty).

### 4.3 Sets/lighting/props
18 sets in `bounce/render/setlib/` (alleyway_night, basantapur, classroom, dining_room,
dmv_office, doctor_office, j_high, map_room, maze×5, north_pole, playground, rooftop_sunset,
snow_cabin, snow_house) — box-batch architecture (`Batch.box`) with procedural brick/wood
materials; basantapur is the richest (pagoda tiers, shophouses, prayer flags, 360° perimeter now
complete). Grounds are flat planes with brick-noise materials (no normal detail at close range).
Crowd/background-character support: none found. Props (`bounce/render/props.py:57 build_prop`):
smartphone, backpack, boba_cup, wooden_stick, cash_stack, umbrella — wired via `held_props`
(both pipelines) but **no shipped episode/clip uses them** (test episode: none). Camera-wall
safety: sets are enclosed; closeup cameras can still exit geometry (no collision check).

### 4.4 Audio/voices/captions
`bounce/audio/voices.json`: **18 edge-tts voices, all en-US/en-GB** — **zero Nepali (ne-NP)**
voices despite Basantapur/Prashna stories (prashna = en-US-JennyNeural). `assets/bgm/` missing →
procedural marimba loop only. `assets/sfx/`: 30 MB real WAVs (ambience/hits/cloth) — wired in B
via `sfx_mixer`. Lip-sync (`lipsync.py`, applied `make_episode.py:283`): amplitude-driven mouth
texture swap (talking_a/o/neutral cycle) — no viseme accuracy. Captions B: kinetic word-pop ASS,
face-aware margins, verified non-overlapping + zero head collisions (§2.3).

---

## 5. Speed, Caching & CI Reality Check

Measured (real episode logs): preview 540×960 ≈ **420–483 ms/frame** (plus per-shot Blender
startup). `render_benchmark.md` is **misleading** — 5-frame runs dominated by startup
(draft 2.98 s/f ≈ preview 2.65 s/f; final s12 16.4–19.5 s/f includes fixed overhead).

Modes: `--draft` Workbench 360×640@15 (fast blocking) · preview EEVEE 540×960 s8 (~0.45 s/f) ·
final 1080×1920 s12–32 EEVEE raytraced. Distinct and sane, but draft≠preview visually (no cel).

60 s episode estimates (1,440 frames @24fps):
- **Local preview:** ~11 min render + shot restarts/captions ≈ **13–16 min** sequential.
- **Local final:** pixel×sample scaling ≈16× preview ≈ 7.2 s/f → **~3 h** (up to ~5 h with GI);
  benchmark-scaled upper bound is worse.
- **CI (if render-episode worked):** 72 chunks × (checkout + 300 MB Blender + ~2–3 min render)
  at `max-parallel: 4` ≈ **1–1.5 h wall** — dominated by per-job overhead, not rendering.

Cache: per-shot SHA-256 over frames/effects/set/actors/props/look+render params
(`episode.py:37-61`) — hits are real (verified CACHE HIT logs) but **code changes don't bust it**.

---

## 6. Ranked Action Plan

### Bucket A — Still Broken / Half-Wired (ship-blockers)
1. **Commit the entire R15 stack** (204 untracked entries incl. `avatars_r15/`, `episodes/`,
   `bounce/audio/`, `make_episode.py`, `render-episode.yml`) — nothing ships until this lands.
2. **Rewrite `render-episode.yml`**: fix episode path (run from repo root), 1-based frames,
   `frames/` outdir, concat (don't re-render) in join, `tools/engine_report.py` path,
   `--outlines on/off`, cache Blender download, `pip install -r requirements.txt`.
3. **Pin CI = local Blender**: either upgrade local to 5.0.1 or CI to 4.3.2; run one full
   5.0.1 episode end-to-end before trusting it.
4. **Cache-hash must include code**: add hashes of `blender_render.py`, `vfx.py`,
   `manhwa_look.py`, `setlib/*.py` to `_shot_hash` (`episode.py:37`) — stale-frame bug class.
5. `assets/bgm/` doesn't exist → BGM is synth-only; add real tracks or document synth as intended.
6. Delete or wire dead code: `batch_worker.py`, mastery trails, split-standoff, eye-glow/uv
   (`vfx.py:57,103,160,204,395`), unreachable expressions happy/sad/smirk.

### Bucket B — Highest-Impact Visual & Acting Upgrades
1. **Foot planting / IK for legs** (`blender_render.py:~801-840` heuristic solver) — biggest
   stiff-motion tell in every walk/combat frame.
2. **Retargeted action library**: `retarget_action.py` exists but `r15_actions.blend` holds 1
   action; even 5–10 real actions (punch, recoil, gesture) beat procedural waves.
3. **Body-template variety**: one 5,502-face template under all 17 outfits — vary proportions/
   shoulders/hands per character (gun/daniel already rebuilt once; extend pipeline to all).
4. **Nepali voices** for prashna/basantapur (`voices.json` — add ne-NP edge voices).
5. **Disable/keep cel emission by shot scale**: ShaderToRGB 78% emission (`manhwa_look.py`)
   flattens faces in closeup; lower emission for head material specifically.

### Bucket C — Workflow, Unification & CI Scaling
1. **1-command factory**: merge B's `make_episode.py` into A's proven `render-split.yml` matrix
   pattern (chunk math, artifact handoff, join) instead of fixing render-episode piecemeal.
2. **Parallel shots locally**: `render_episode` shots are sequential (`episode.py` subprocess
   loop) — `--jobs` exists in `make_episode.py` args but is unused; wire a process pool.
3. **Fix the benchmark** (long runs, report ms/frame steady-state) — current numbers mislead
   every capacity decision.
4. **Unify captions**: A uses `post.captions` (`run.py:114`), B uses `captions.py` — one path,
   with the §2.3 collision/non-overlap gates in both.
5. **Props in shipped content**: 6 prop kinds wired but unused — put a phone/boba in an episode.


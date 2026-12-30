# R4 — Pipeline, CI, Tests, Skills (Pokhara v3, Gate 1)

Read-only audit, 2026-12-30. Repo `/home/sahil/town-story-engine`, branch `clean-english`, HEAD `6104525`. No product edits, pushes, dispatches, or installs.

## CI audit

| Workflow | Trigger / location | Pins & steps | Gaps / evidence |
|---|---|---|---|
| `.github/workflows/render-pokhara-town.yml` | `workflow_dispatch` only (`L2-3`) | Inputs `L5-48`: `engine` eevee/cycles, `samples` 16, `res` 1080x1920, `look` dusk_real/morning_real/day_real/night_real (default dusk_real), `population` 0/1, `chunk_frames` 24, `frames_total` 2065, `auto_join` true. `prep-blender` `L52-79` caches/downloads Blender 5.0.1 tarball. `plan` `L80-107` makes 1..N chunks (2065/24=87; >250 fails `L101-102`). `render` matrix `L108-188`: checkout v4, apt `ffmpeg libegl1 libgl1` `L118-120`, Blender from tarball `L121-131`, strict asset fetch `L132-152` (`POKHARA_ASSETS_STRICT=1` `L137`; URL derived from repo owner/name `L136`), runs `render_town_walk.py` `L167-169`, verifies every frame `L170-181`, uploads `town-frames-<start>-<end>` 7d `L182-188`. `join` `L189-237`: py3.12, apt ffmpeg + `pip install -r requirements.txt` `L200-203`, merge artifacts `L204-209`, verify 1..N `L216-227`, `finish.py --preset cine_real --expect-seconds` `L228-229`, uploads `pokhara-town-walkthrough` 30d `L231-237`. | No test step. Inputs satisfy v3 strict all-3D contract (no `himalaya` input). 87 jobs for final. |
| `.github/workflows/check-pokhara-viewer.yml` | `workflow_dispatch`, PR paths, push `main` paths (`L2-16`) | py3.12 + node 22 (`L33-37`); asset presence `L38-44`; export + asserts `L45-60` (220 `hill_houses` z-grounded, 210 houses, 176 trees, 1 Harley, `tal_barahi` landmark); `npm ci` + `npm run build` `L61-64`. | Push paths `L13-16` omit `bounce/render/townplan.py` (PR paths `L8` include it). Not present on remote `render/main` (contents API 404; `git ls-tree` lists 6 old workflows). Local assertion passes (`worst z 0.0005`, landmark `tal_barahi`). |

Remote facts (read-only): remotes `fork=sahilstha0007/town-story-engine`, `render=sahilstha0007/town-story-render`, `origin` upstream untouched. `render/main` = `fb9171e`; its workflow tree (GitHub contents API + `git ls-tree`) is the OLD version (`himalaya` input, `frames_total` 2064, no `look`/`population`); `git diff render/main HEAD` shows 6 changed files. Fork `clean-english` = `090da99`; local HEAD is 31 commits ahead of `render/main` and 52 ahead of fork/`clean-english` — the new workflow/code and viewer workflow are unpushed. Remote runs (old main) succeeded 2026-12-30 05:26/04:55/02:54Z (18-20 min), so runner Blender 5.0.1 and release `pokhara-assets-v1` asset zip (8.0 MB; only `machapuchare-secad.glb`, matches `_find_glb()`) exist on the render repo.

Smoke: `frames_total=24, chunk_frames=24` gives 1 render job + join; `finish.py --expect-seconds 1.0` expects 24 frames; `make_audio.py` builds fixed `DUR=86.0` (`make_audio.py:28`) but `finish.py` encodes with `-shortest` and accepts ~1.0 s output. Structurally possible after push (needs user OK). First-smoke risks: (1) code only tested on local Blender 5.3.1 while CI pins 5.0.1; static grep found no 5.3-only call on render path (engine tries `BLENDER_EEVEE_NEXT` then `BLENDER_EEVEE` `render_town_walk.py:130`; EEVEE `use_raytracing`/`ray_tracing_options.resolution_scale` `blender_render.py:138-150`; AgX look `AgX - Punchy` `sets.py:104-155`) but 5.0.1 is not installed locally to verify; (2) uncommitted `bounce/render/setlib/pokhara_props.py` (+562) and untracked `tests/test_audio_fixes.py`, `tests/test_episode_join.py` would be absent in Actions; (3) join `pip install -r requirements.txt` (opencv, pocketsphinx, edge-tts etc.) and apt `ffprobe` not exercised locally; (4) strict asset fetch hard-fails if release/URL missing (asset verified present now; `POKHARA_ASSETS_STRICT=1` disables fallback).

## Tests and audio checks

| Test | Kind | R4 result |
|---|---|---|
| `tests/test_townplan.py`, `tests/test_pokhara_town_cam.py` | pure unittest | 17 tests OK |
| `tests/test_audio_fixes.py` (untracked) | pure unittest (skips if no ffmpeg) | 6 OK: bgm stereo/44.1k/impact/drop + determinism, bgm track-name normalization, captions comma/overlap, lipsync non-16bit, silent VO/single temp mix, foley kind without name |
| `tests/test_episode_join.py` (untracked) | pure unittest | 8 OK: episode fingerprint + join integrity (missing/duplicate/extra/missing scene/contiguous) |
| `tests/test_harley_audio.py` | pure unittest | 3 OK (shape/finite/nonsilent/tail, determinism, pan/doppler/alias) |
| `tests/test_pokhara_props.py` | Blender script | FAILS under 5.3.1: `palette keys mismatch` (uncommitted props add stupa/willow/lotus/aarati/diya/brass keys; `EXPECTED_KEYS` at `tests/test_pokhara_props.py:18-25` not updated) |
| `tests/test_looks_grade.py` | plain assert script (0 unittest collected) | not run in R4 |
| `test_harley.py`, `test_himalaya.py`, `test_lifelib.py`, `test_nepalikit.py`, `test_tal_barahi.py`, `test_townkit.py` | Blender scripts | not rerun in R4 (TRUTH baseline; `test_townkit` needs bpy) |

CI runs none of `tests/` in either workflow; viewer workflow only does export asserts + build. Audio loudness: `make_audio.py:29,402-424` uses `TARGET_LUFS=-14.0` with ffmpeg `loudnorm=I=-14:TP=-1.5:LRA=11`, `measure_loudness()` and a corrective linear gain if off >0.15 LU. No automated LUFS assertion exists in tests; `finish.py:139-146` verifies codec/channels/duration/size only, not loudness.

## Skills inventory and 14-role routing

Verified skill roots: `C:\Users\gauta\.agents\skills` 506, `C:\Users\gauta\.config\opencode\skills` 60, WSL `~/.config/opencode/skills` 6, repo `.claude/skills` 91, repo `.opencode/skills` 1, hub `skills/projects` 5 packs. v3 "411 global / 201 project" counts are stale. All implementation/process skills named in `03_agent-roster.md` exist except naming mismatches noted.

| # | Role | Skills (all exist unless marked) |
|---|---|---|
| 1 | Orchestrator / Director | `writing-plans`, `dispatching-parallel-agents`, `executing-plans` or `subagent-driven-development`, `verification-before-completion` |
| 2 | Truth Archivist | `verification-before-completion`, `documentation-writer` |
| 3 | Reference Scout | `deep-research`, `astra-detail`; `websearch` is a harness tool, not a skill |
| 4 | Technical Researcher | `blender-rendering`, `blender-compositing`, `lookdev`, `blender-pbr-materials` |
| 5 | Viewer Researcher | `threejs-performance`, `threejs-scene`, `better-accessibility` |
| 6 | Pipeline & Render Engineer | `verification-before-completion`, `documentation-writer`, `render-github-action` (stale Pokhara section), `systematic-debugging` |
| 7 | World Builder | `blender-modeler`, `blender-geometry-nodes`, `blender-scene-setup`, `blender-8layer-video` |
| 8 | Architecture Builder | `blender-hardsurface-modeling`, `prop-artist`, `blender-modeler`, `blender-pbr-materials` |
| 9 | Look & Atmosphere Builder | `blender-lighting-lookdev`, `blender-pbr-materials`, `color-expert`, `realistic-style`, `blender-compositing` (`blender-weather-fx` optional) |
| 10 | Culture & Character Builder | `blender-character-rigging`, `blender-modeler`, `rig-characters`, `lookdev` |
| 11 | Motion & Camera Builder | `blender-animation`, `blender-camera-framing`, `camera-cinematography`, `animation-quality-gate` |
| 12 | Audio Builder | `sound-design`, `design-sound`, `video-sound` |
| 13 | Viewer Builder | `threejs-scene`, `threejs-shaders`, `threejs-performance`, `site-check`, `better-accessibility` |
| 14 | Independent Reviewer (3 seats) | `qa-review`, `blender-asset-qa`, `animation-quality-gate`, `threejs-performance`, `verification-before-completion` |

Also present: `render-video`, `edit-video`, `captions-overlay`, `frame-capture`, `watch-video`, `video-editing`, `blender-export-pipelines`, `blender-game-optimization`. Missing-name items only: `websearch` (tool), `browser` (no such skill dir; harness exposes `browse:browse`). Required routing note `pokhara/notes/SKILL_ROUTING_2026-12-30.md` is missing (`21_pipeline-ci-docs-and-skills.md:24`).

## Astra / NVIDIA

- Astra: `/home/sahil/tools/astra-3d-studio` clean at `1d816ab`; `node_modules` absent; WSL node v26.15.0 satisfies `engines` (`^22.12||>=24`). Did not run `npm ci`/`doctor` (installs deps, not read-only). Use method only; `astra-detail` is already in global skills. No activation or install justified.
- NVIDIA: none. Windows GPU is AMD Radeon(TM) Graphics (driver 31.0.21925.1001, 512 MB) on Ryzen 7 5700U (16 threads). WSL has no `nvidia-smi`, no `/dev/nvidia*`; `/usr/lib/wsl/lib` has only dxcore/d3d12. Blender 5.3.1 Cycles devices = `[('AMD Ryzen 7 5700U','CPU')]`. Stay CPU preview + GitHub Actions; no NVIDIA agent/driver.

## Docs cutover mismatches

- `pokhara/plan/v3/README.md:4` still says plan-only/Windows path; `:17-25` baseline HEAD `925e4a1`, active plan `POKHARA_MASTER_DEEPSEEK_PLAN.md`, skills 411/201, no routing (stale vs HEAD `6104525`, active `pokhara/plan/v3`, missing routing note).
- `pokhara/notes/POKHARA_TOWN_CHECKLIST.md:3` and `POKHARA_TOWN_LOG.md:3` point to `C:\Users\gauta\.opencode\plan\2026-12-29-pokhara-town-walkthrough.md`; checklist `:88` references non-existent `pokhara/plan/POKHARA_25D_REALISM_PLAN.md`.
- `render-github-action/SKILL.md` (agents global; repo `.claude/skills` copy modified dirty) documents old Pokhara inputs (`himalaya=photo`, `frames_total=2064`, 86 chunks) vs local workflow (`look`, `population`, 2065, no `himalaya`). Sync via hub scripts, not hand-copy.
- `04_skill-and-tool-map.md` lists `websearch` and `browser` as skills; neither is a skill (tool / `browse:browse`).
- `pokhara/notes/research/` did not exist before this note; `01_research-plan.md` allows repo path.

## Ranked actions (≤5)

1. On explicit paths, commit needed work: `bounce/render/setlib/pokhara_props.py` + fix `tests/test_pokhara_props.py` `EXPECTED_KEYS`, add untracked `tests/test_audio_fixes.py`/`tests/test_episode_join.py`; confirm props test passes under 5.3.1.
2. With user OK, push clean-english exact tree to `fork` and `render`; run 24-frame smoke `gh workflow run render-pokhara-town.yml -R sahilstha0007/town-story-render --ref main -f frames_total=24 -f chunk_frames=24 -f res=1080x1920 -f look=dusk_real -f population=0 -f auto_join=true`, watch, verify frames/artifact; only then run 2065 final.
3. Keep Blender 5.0.1 pin if smoke passes (bump only with verified tarball URL + passing smoke per 21 P1); add viewer CI push path `bounce/render/townplan.py` to match PR trigger; add a small unittest/Blender test job if CI is meant to guard tests.
4. Update docs after smoke: v3 README baseline/status, checklist/log old plan links, write `pokhara/notes/SKILL_ROUTING_2026-12-30.md`, fix `websearch`/`browser` names, refresh `render-github-action` Pokhara inputs via hub sync.
5. Keep Astra renderer/deps and NVIDIA out of pipeline; no installs. Revisit only if viewer needs repeatable browser capture beyond `site-check`.

## find-skills

No confirmed skill gap: all 14-role skills exist. Optional candidate only if needed later: browser visual-regression/Playwright harness (run `find-skills` only after `site-check` proves insufficient; no install without user approval).

## Skipped / unchecked / risk

- No push, dispatch, or Actions run performed; new workflow has never run on Blender 5.0.1 — compatibility inferred by grep only.
- Viewer `npm ci`/`npm run build` not run (would write `dist`); export assertions pass locally and `package-lock.json` exists.
- Remaining Blender tests (`test_harley`, `test_himalaya`, `test_lifelib`, `test_nepalikit`, `test_tal_barahi`, `test_looks_grade`) not rerun in R4.
- Astra `npm ci`/`doctor` not run (no `node_modules`); NVIDIA verified absent on Windows/WSL.
- Unrelated dirty files (`join-runs.yml`, `render-episode.yml`, `render-split.yml`, `.claude/skills/*`) untouched and not audited.
- Risk: current remote main still holds old workflow/code; uncommitted props/tests and unpushed 31 commits mean a dispatch now would not test v3.

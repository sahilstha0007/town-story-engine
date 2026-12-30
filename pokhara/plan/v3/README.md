# Pokhara v3 — Master Plan Index

**Date:** 2026-12-30
**Status:** Plan only. No repo files changed. This package lives in `C:\Users\gauta\.opencode\plan\2026-12-30-pokhara-v3\`.
**Mode:** Plan mode. Execution requires switching agents and explicit approval.

## What this is

A fresh, evidence-first plan to take the existing Pokhara build from "impressive prototype" to a finished, defensible 3D place and walkthrough. It archives the old master plan, verifies what is actually done, runs four short research lanes in parallel, then fixes the largest visible problems first and finishes the film, viewer, and pipeline.

It is **not** a rebuild. The town, 12 sets, viewer, audio, tests, and CI already exist.

## Verified baseline (read-only checks today)

| Item | Fact |
|---|---|
| Repo | `/home/sahil/town-story-engine`, HEAD `925e4a1` (2026-12-30) |
| Pokhara build | 12 sets; `pokhara_town` v2 snapshot; 1024 objects, ~1.97M tris; townplan, viewer, audio, walkthrough scripts exist |
| Active plan | `pokhara/plan/POKHARA_MASTER_DEEPSEEK_PLAN.md` — T01–T44, now stale in places (unchecked tasks touched by later commits) |
| Archive already present | 2.5D plans + blend; `archive/pokhara_old_archive_2026-12-30.tar.gz`; `pokhara/plan/archive/POKHARA_S00..S16` |
| Uncommitted Pokhara work | `bounce/render/setlib/pokhara_props.py` (+562 lines; stupa, aarati, diyas, willow, lotus), master plan modified; untracked `tests/test_audio_fixes.py`, `tests/test_episode_join.py`, `pokhara/pics/` |
| Outstanding delivery | No verified full 86 s 1080×1920 final; T18/T26/T27 still open; CI pins Blender 5.0.1 while local is 5.3.1 |
| Astra 3D Studio | Repo at `/home/sahil/tools/astra-3d-studio`; `npm run doctor` fails on Three/Vite/Playwright/Chrome because deps are not installed. Blender detected. |
| NVIDIA Studio | No NVIDIA skill found. `nvidia-smi` not found in WSL. Not verified on Windows. |
| Skills | 411 global, 201 in town project pack; no per-task routing yet |

## Visual evidence that drives priorities

Looked at `pokhara/pics/storyboard_sheet.jpg` and `pokhara/pics/drone_town_lake_mountain.png`.

- Storyboard: flat pale lake, smooth clay-white supporting peak, sparse forest, box-like repeated houses, visible avatar/handlebar awkwardness, plain arch panel at 58 s.
- Drone: lake reads as a flat pink/tan rectangle; hard seam at water/terrain; hill islands float as thin pancakes; town meets lake with a straight edge; distant ranges look like separate slabs.
- Later commits (enlarged lake, viewer water/sky, audio cues) may have fixed some of this. The first execution task is to re-render and confirm, not assume.

## The plan in one picture

```
Gate 0  Archive old plan + baseline truth (read-only audit, clean ownership)
          ↓
Gate 1  Four research lanes in parallel → written evidence + gap list confirmed
          ↓
Gate 2  Scope lock: keep / cut / defer. Copy v3 plan into repo. New active plan only.
          ↓
Gate 3  Build in three lanes (one Blender job total at a time)
          ├─ World & look: geography → water → terrain/forest → architecture → culture
          ├─ Viewer: data export → water/sky → controls/perf → accessibility
          └─ Pipeline: tests, CI, skills routing, docs (no Blender contention)
          ↓
Gate 4  Independent review on frozen revision (form, world/materials, motion/sound, code)
          ↓
Gate 5  Picture/audio lock → push fork+render → GH Actions preview → review → GH Actions final → download → verify → deliver → archive
```

## Files

| File | What it decides |
|---|---|
| `00_archive-and-truth.md` | How to archive the old plan without losing uncommitted work; baseline truth matrix |
| `01_research-plan.md` | Four parallel research lanes, questions, sources, outputs |
| `02_gap-audit.md` | Confirmed gaps, suspected gaps, severity, what evidence closes each |
| `03_agent-roster.md` | 14 roles, how many run at once, ownership, handoffs, prompt shape |
| `04_skill-and-tool-map.md` | Which skills each role loads; Astra/NVIDIA stance; skill install policy |
| `10_world-geography-and-water.md` | Lake basin, shoreline, water, Rani Ban, Pame, Damside, reflections |
| `11_architecture-and-landmarks.md` | Houses, town grain, bazaar, Tal Barahi, Shanti Stupa, ghats, props |
| `12_culture-life-and-sound.md` | Sahil + Harley, people, animals, aarati, boats, living motion, soundscape |
| `13_light-and-atmosphere.md` | Four TODs, sky, mist, material readability, colour, grade |
| `14_camera-and-final-film.md` | Camera route, lens, pacing, draft, storyboard, final cloud render |
| `15_viewer-and-cross-platform.md` | Three.js viewer fidelity, performance, controls, accessibility, export parity |
| `20_shared-kits-and-sibling-sets.md` | Shared kit upgrades and propagation to the other 11 sets without mass edits |
| `21_pipeline-ci-docs-and-skills.md` | CI parity, tests, docs, skill/agent routing, archive close-out |
| `22_quality-gates-and-acceptance.md` | Numeric and visual gates; definition of done; review rounds; risk register |

## Agent count

- **14 named roles** total (one orchestrator + 13 specialists/reviewers).
- **Max 5 concurrent** in research (read-only).
- **Max 3 concurrent** in build: one Blender/geometry lane, one viewer lane, one pipeline/docs lane.
- **3 independent reviewers** on the same frozen revision at Gate 4; they do not edit.
- Exact roster, skills, ownership, and dispatch rules: `03_agent-roster.md`.

## Non-negotiable constraints carried forward

1. **All-3D.** No photo backdrops, sky cards, peak plates, moon cards. Generated images are not geometry.
2. **One full-black Harley-Davidson** in all of Pokhara, parked at the lakeside bay with Sahil's R6 avatar. No other Harleys.
3. **One Blender process at a time** across all agents. Use `flock /tmp/pokhara_blender.lock`.
4. **Never touch unrelated dirty files.** Stage explicit paths only.
5. **No push, CI dispatch, paid cloud render, dependency install, or driver change** without user approval.
6. **No new dependencies** unless research shows the existing stack cannot meet a gate.
7. **Existing names and interfaces stay** unless a section plan says otherwise with a migration note.
8. **No success claims without evidence**: command output, proof image, or measurement.

## Pushback and decisions to confirm

| Decision | Recommendation | Why |
|---|---|---|
| Scope: improve everything vs finish one hero build | Finish `pokhara_town` + viewer + film to a high bar, then propagate only proven kits to siblings | 12 sets × 44 tracks is sprawl; hero quality first |
| Astra install | Use Astra **skills/roles/evidence rules**, not its renderer or dependency tree | Current Blender/Three stack already works; installing Node deps adds nothing yet |
| NVIDIA Studio | Treat as **optional hardware question**, not an agent or tool dependency | No skill, no WSL GPU; local software EEVEE is slow; cloud T4 path already exists |
| New skills | Install none until research names a concrete missing capability | 411 global/201 project skills already; routing is the gap, not count |
| Execution | Subagent-driven for research + independent reviewers; one main integrator for edits | Protects file ownership and makes review real |
| Rendering path | **All previews and finals via `render-github-action`** (`render-pokhara-town.yml` on `sahilstha0007/town-story-render`); local only single-frame probes and unit tests | User directive; CI is the render box; local CPU EEVEE is too slow and blocks iteration |
| Commit/archive location | Archive old plan under `pokhara/plan/archive/v2-master-2026-12-30/`, new active at `pokhara/plan/v3/` | Keeps history and uncommitted diffs recoverable |

If any of these is wrong, say so before Gate 2. Otherwise the default is the recommendation.

## Execution method

Recommended: **subagent-driven with a single integrator**. Research agents are read-only. Build agents get disjoint file lists; Blender jobs are serialized; the integrator commits and resolves conflicts. At Gate 4, three fresh-context reviewers see the same revision.

After approval, an execution agent should:
1. Read this file, `03_agent-roster.md`, `22_quality-gates-and-acceptance.md`.
2. Execute `00_archive-and-truth.md` first. It is the only file allowed to touch the old plan.
3. Copy the v3 docs into `~/town-story-engine/pokhara/plan/v3/` only after Gate 0 confirms the archive is intact.
4. Run Gate 1 research in parallel.
5. Pause at Gate 2 for user scope lock.

Rendering rule: use the `render-github-action` skill. Commit and push the exact tree to `fork` and `render`, dispatch `render-pokhara-town.yml` with `-R sahilstha0007/town-story-render`, download the artifact, and verify frames locally. **Do not ask for push or dispatch approval implicitly** — each push/dispatch is a user checkpoint. See `14_camera-and-final-film.md` and `21_pipeline-ci-docs-and-skills.md`.

## Not done in this Plan-mode pass

- Nothing archived, moved, committed, installed, rendered, or dispatched.
- No research executed beyond reading local docs and images.
- No claim that the four visual defects or later T29–T44 items are fixed or unfixed; that is Gate 0/1 work.

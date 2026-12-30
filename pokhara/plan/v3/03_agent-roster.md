# 03 — Agent Roster and Dispatch Rules

**Count:** 14 named roles. The reviewer role runs as **3 fresh instances**, so a full Gate 4 review is 3 agents. Concurrent cap: **5 read-only researchers**, or **3 build agents** (one Blender lane, one viewer, one pipeline). One subagent never delegates further.

The orchestrator is the current session/integrator. Subagents are existing harness `general` agents given a self-contained brief plus the named SKILL.md to load. No new agent framework is required.

## Roster

| # | Role | Phase | Mission | Skills to load | Own files (write) | Must not touch |
|---|---|---|---|---|---|---|
| 1 | **Orchestrator / Director** | all | Scope, sequence, integration, commits, user checkpoints | `writing-plans`, `dispatching-parallel-agents`, `executing-plans` or `subagent-driven-development`, `verification-before-completion` | plan docs, commit staging, final report | section-owned code unless resolving a merge; never push without OK |
| 2 | **Truth Archivist** | 0, 5 | Archive dirty state, build truth matrix; later docs/archive close-out | `verification-before-completion`, `documentation-writer` | `pokhara/plan/archive/v2-master-2026-12-30/*`, `pokhara/notes/TRUTH_2026-12-30.md`, docs | product code; old plan until snapshot exists |
| 3 | **Reference Scout** | 1 | Real Pokhara geography/culture/architecture/sound evidence | `deep-research`, `astra-detail`, `websearch` | `pokhara/notes/research/R1_real_pokhara.md` | product code, generated "reference" images |
| 4 | **Technical Researcher** | 1 | Blender 5.3 EEVEE/reflection/material feasibility with quick probes | `blender-rendering`, `blender-compositing`, `lookdev`, `blender-pbr-materials` | `pokhara/notes/research/R2_blender_capabilities.md`, `/tmp` probes | product files, >1 Blender job, new add-ons |
| 5 | **Viewer Researcher** | 1 | Three.js/Jolt budget, parity, accessibility baseline | `threejs-performance`, `threejs-scene`, `better-accessibility` | `pokhara/notes/research/R3_viewer.md` | build code, dependency installs |
| 6 | **Pipeline & Render Engineer** | 1, build, release | CI/version parity, tests, export parity, docs, **runs the `render-github-action` flow**: commit, push fork+render (with user OK), dispatch, watch, download artifact, verify frames | `verification-before-completion`, `documentation-writer`, `render-github-action` | `.github/workflows/render-pokhara-town.yml`, `.github/workflows/check-pokhara-viewer.yml`, `tests/test_*` (owned new tests), `pokhara/README.md`, `pokhara/plan/v3/*`, render logs/artifacts under `/tmp` | renderer code, audio, viewer source |
| 7 | **World Builder** | build | Lake basin, shoreline, mountains, vegetation, scene assembly | `blender-modeler`, `blender-geometry-nodes` (if scatter), `blender-scene-setup`, `blender-8layer-video` | `bounce/render/townplan.py`, `setlib/pokhara_town.py`, `setlib/himalaya.py`, `setlib/himalaya_hills.py`, new `setlib/pokhara_basin.py` if needed, `setlib/proplib.py` only for flora helpers coordinated | `nepalikit.py`, viewer, story timing |
| 8 | **Architecture Builder** | build | House variety, landmark structures, ghats, arch, stupa/temple geometry | `blender-hardsurface-modeling`, `prop-artist`-style craft, `blender-modeler`, `blender-pbr-materials` | `setlib/nepalikit.py`, `setlib/tal_barahi.py`, new `setlib/pokhara_landmarks.py` | `pokhara_town.py` (World integrates), `pokhara_props.py` |
| 9 | **Look & Atmosphere Builder** | build | Materials, TOD lighting, sky, mist, grade; consistency across sets | `blender-lighting-lookdev`, `blender-pbr-materials`, `color-expert`, `realistic-style`, `blender-compositing` | `bounce/render/sets.py` look entries only, new `setlib/pokhara_atmosphere.py`, material defs in owned files (via owner) | geometry, camera keys, unrelated looks |
| 10 | **Culture & Character Builder** | build | Sahil + Harley pose, props (aarati, diyas, boats, animals, shops) | `blender-character-rigging`, `blender-modeler`, `rig-characters` (only if rig needed), `lookdev` | `bounce/render/proplib.py`, `setlib/pokhara_props.py`, new `setlib/pokhara_culture.py` | `nepalikit.py`, `story.py`, `pokhara_town.py` |
| 11 | **Motion & Camera Builder** | build | Camera route/lens, living motion, timing, draft/final render scripts | `blender-animation`, `blender-camera-framing`, `camera-cinematography`, `animation-quality-gate` | `bounce/clips/pokhara_town/story.py`, `bounce/tools/render_town_walk.py`, `save_town_blend.py`, `bounce/render/lifelib.py` | audio, town geometry |
| 12 | **Audio Builder** | build | Location-cued soundscape, sync, loudness, stems | `sound-design`, `design-sound`, `video-sound` | `bounce/clips/pokhara_town/make_audio.py`, `audio/*.wav`, new `audio/mix_report.md` | visual files |
| 13 | **Viewer Builder** | build | Three.js fidelity, water/sky, LOD/perf, controls, accessibility | `threejs-scene`, `threejs-shaders`, `threejs-performance`, `site-check`, `better-accessibility` | `pokhara/viewer/{main.js,index.html,src/*,public/*}` (excluding generated exports owned jointly with Pipeline), `bounce/tools/export_town_web.py`, `export_town_glb.py` | Blender set code, CI files |
| 14 | **Independent Reviewer** (3 seats: Form; World & Materials; Motion, Sound & Code) | 4, rechecks | Blind review of frozen revision, no edits | `qa-review`, `blender-asset-qa`, `animation-quality-gate`, `threejs-performance` (viewer seat), `verification-before-completion` | `pokhara/reviews/round-<n>/*.md` only | all product code, plan scope |

Shared-file rule: if two roles must edit the same file, World Builder or Orchestrator applies the second change after the first owner's commit. Never concurrent edits to `pokhara_town.py`, `pokhara_props.py`, `sets.py`, or `public/town.json`.

## Wave sizes and timing

| Wave | Active subagents | Why |
|---|---|---|
| Gate 0 | 1 Archivist + orchestrator | Read-only snapshot; avoid racing git |
| Gate 1 Research | 4 (Scout, Technical, Viewer, Pipeline) | Independent questions; read-only |
| Gate 2 Scope lock | 0 | Orchestrator + user decide keep/cut/defer |
| Build wave 1 | 3: World, Viewer, Pipeline | World owns Blender lock; other two no Blender |
| Build wave 2 | 3: Architecture/Culture vs Look/Motion (pick one Blender owner), Viewer, Pipeline | Serial Blender lanes; disjoint files |
| Build wave 3 | 3: Motion/Audio (serial with geometry), Viewer, Pipeline | Finish film/audio and docs |
| Gate 4 Review | 3 reviewers, same frozen SHA/proof set | Independent perspectives; no edits |
| Fix rounds | 1-2 builders at a time | Only findings accepted by director |

Blender serialization: any agent that starts Blender prefixes with `flock /tmp/pokhara_blender.lock`. A full render blocks all other Blender work; never run "just a quick still" alongside it.

## Dispatch brief template

```
Role: <ID and name>
Mode: read-only | edit (exact files below)
Repo: /home/sahil/town-story-engine
First read: <minimum docs, plan section, files>
Skills: load <exact skill paths> before acting
Task: <one problem domain, concrete deliverable>
Own files: <paths>
Do not touch: <paths and actions: no push, no install, no new deps, no dispatch>
Evidence required: <command/test/proof path, measurements, limitations>
Output: <file to write and 7-line summary: changed, verified, not verified, risks, next>
Stop if: <ambiguous requirement, need to edit outside ownership, paid/external action>
```

For reviewers add: "Do not read the builder's rationale until after your own findings are written. Review the artifact, not the intent."

## Handoff contract (each role returns)

1. What changed (paths + one line each).
2. Commands run and pass/fail output.
3. Proof paths looked at (and at what size).
4. Measurements (tris, objects, frame time, loudness, draw calls) where relevant.
5. What is not verified, with reason.
6. Blocker or decision needed from director.

## Why these roles, not more

- `find-skills` shows plenty of adjacent skills, but this project's gaps are mostly execution and review quality. Adding roles without disjoint ownership creates merge conflicts.
- Astra's specialist list maps onto this roster; no separate Astra subagent framework is needed.
- Roles 4, 7, 8, 9, 10, 11, 12 and 13 can be reused across waves; only the reviewer seats must be fresh contexts.

## Rules that apply to every agent

- No push, workflow dispatch, paid render, dependency install, driver install, or skill install without user approval. The user has directed that rendering uses `render-github-action`; that decides the *method*, not standing permission to push or spend Actions minutes on a full run.
- Only the Pipeline & Render Engineer pushes/dispatches, and only after the Director confirms the exact commit and preview-vs-final inputs with the user. No builder runs a full local render; single-frame probes only under the Blender lock.
- No generated images pretending to be 3D scene content.
- No plan checkbox marked done without evidence; partial work is labeled partial.
- If blocked, return the blocker instead of editing outside ownership.
- Keep final renders/evidence under the paths the section names; no loose files in `~`.

# 01 — Research Plan (Gate 1)

**Goal:** Answer the questions that could change the build before spending render hours or adding features. Research runs in parallel, read-only, with written outputs and cited evidence.

**When:** after Gate 0 archive/truth snapshot; before Gate 2 scope lock.
**Writers:** four research agents, each writing a separate note under `research/pokhara-v3/` (hub) or `pokhara/notes/research/` (repo) — pick one location per note and link from the truth matrix.
**Skills:** `deep-research` for sourcing, `astra-detail` for observation discipline, `websearch` for current facts. Do not use generated images as evidence.

## Evidence rule (borrowed from Astra 3D Studio)

Every research note records: **source + date**, **observation**, **assumption/calculation**, **what it changes in the scene**, **confidence**, **what could not be verified**. Snippets count as text, not proof of appearance, timing, or sound.

## Four parallel lanes

### R1 — Real Pokhara: geography, architecture, culture, sound
**Owner:** Reference Scout. **Output:** `pokhara/notes/research/R1_real_pokhara.md`.
Questions:
- Phewa Tal shape, scale relative to the town; what a lakeside view actually contains at 2 km and 4 km.
- Rani Ban, Anadu Hill, World Peace Pagoda silhouette/placement; Pame wetlands and Damside positioning relative to Barahi Ghat.
- Lakeside street grain: building heights, materials, balconies, shopfronts, ghats, boats, aarati, signage (Devanagari + English), rooftop water tanks/solar heaters.
- What reads as Nepali vs generic game town; the 8 most recognizable silhouettes/props.
- Sound: aarati bells/conch, café guitar, boats, bazaar, dusk insects. What is authentic vs cliché.

Deliver: 10–15 image references with URLs/licence, a "must-keep / should-fix / do-not-add" list, and five concrete geometry/material changes ranked by visual impact. Use Wikimedia/CC sources where possible; no copyrighted photos shipped into the build.

### R2 — Blender 5.3 / EEVEE technical feasibility
**Owner:** Technical Researcher. **Output:** `pokhara/notes/research/R2_blender_capabilities.md`.
Questions:
- On this CPU-only WSL setup, what works and at what cost: EEVEE raytracing, reflection probes/planes, compositor glare, volumetrics, motion blur? Find in docs/actual test, not memory.
- Cheapest way to make lake reflections convincing in Blender stills/frames: geometry probe, screen-space/world shader, or post? Benchmark one 540×960 frame each, if feasible; otherwise state exact test to run in build.
- What makes the Himalaya read as rock/snow rather than clay: normal/detail scale, triplanar/bump, snowline mask, albedo break-up, haze. Compare current shader params with target material descriptions.
- Water shader options, wake/foam decals, diya glow sprites, and whether any need new add-ons (prefer none).
- Blender 5.0.1 vs 5.3.1 differences that affect CI render (engine names, EEVEE API, AgX).

Deliver: measurements + recommendation with cost/time, plus "do not do" list.

### R3 — Viewer and cross-platform reality
**Owner:** Viewer Researcher. **Output:** `pokhara/notes/research/R3_viewer.md`.
Questions:
- Current `pokhara/viewer` load path and budgets: GLB sizes, draw calls, triangle counts, texture memory, frame rate on desktop + phone viewport, Jolt cost.
- Why GLBs are flat-colour; effort to export vertex colours vs baked textures vs triplanar in Three.js. Which gives the best fidelity per MB?
- Reflection options in Three.js (Reflector, env map, SSR/post) vs target of "reads like the same lake"; performance limits on mobile.
- PBR/shadow/fog/sky parity with Blender; what should differ deliberately.
- Accessibility/interaction gaps: keyboard, focus, reduced motion, sound default, touch, HUD readability, loading states, no-audio path.
- Deployment target: static build in `dist/`, offline assets, CI smoke.

Deliver: measured baseline, budget table, ranked fixes, and an explicit "viewer is a companion, not a 1:1 render" boundary.

### R4 — Pipeline, skills, and harness fit
**Owner:** Pipeline Researcher. **Output:** `pokhara/notes/research/R4_pipeline_skills.md`.
Questions:
- Which CI workflows currently render/check Pokhara, what they pin, and what would fail today (Blender version, asset fetch URL, workflow paths, artifact names). Apply the `render-github-action` skill: verify `render-pokhara-town.yml` inputs (`look`, `population`, `frames_total`, `res`, `samples`, `chunk_frames`; strict all-3D asset fetch via `POKHARA_ASSETS_STRICT=1`, no photo input), 5.0.1 vs 5.3.1 compatibility (`blend` API changes, AgX, EEVEE), `pokhara-assets-v1` release/secret availability, and whether a tiny `frames_total` preview smoke (e.g. 24) is possible before committing to 2065 frames. Also check whether one `look` per full render is intended or whether the film needs a multi-TOD arc (currently `look` default `dusk_real` for all frames). Remotes: `fork`=`town-story-engine`, `render`=`town-story-render`, `origin`=upstream untouched; every `gh` call uses `-R sahilstha0007/town-story-render`.
- What the uncommitted `tests/test_audio_fixes.py` and `test_episode_join.py` cover; where audio loudness is checked.
- Which skills are actually used repeatedly vs redundant for this project. Use the project pack index and recent commits/docs; do not install anything.
- Is Astra 3D Studio worth activating beyond its skills/roles? What does `npm ci` + doctor change? Cost/benefit only.
- What would NVIDIA Studio mean on this machine? Check Windows GPU/driver (read-only), CUDA/OptiX availability in Blender, and whether cloud T4 already covers the need. Do not install drivers.
- Skill routing proposal: one primary implementation skill per lane, one process skill, reviewer skills; list exact names and where they live.
- Any missing capability worth a skill search (`find-skills`) after evidence, with candidate names only.

Deliver: CI matrix, skills routing table, Astra/NVIDIA recommendation, and a short list of candidate installs (likely empty).

## Dispatch shape

Parallel, one message, four agents:

- Scout: general subagent, read-only, `websearch` + local docs, output note R1.
- Technical: general subagent, may run quick Blender probes only under `flock /tmp/pokhara_blender.lock`; otherwise read code/docs. If another agent is rendering, skip probes and mark unverified.
- Viewer: general subagent, read-only; may run `npm run build` in viewer if no install is needed; no new dependencies.
- Pipeline: general subagent, read-only.

No agent edits product code. No renders longer than a single-frame probe. No push/dispatch/install.

## Gate 1 exit

- Four notes exist with sources, measurements, and confidence.
- Each proposes at most five changes, ranked.
- Gate 2 scope sheet lists: KEEP (do now), CUT (not worth it), DEFER (after final), VERIFY (needs a test).
- Any new dependency/skill has a named gap it closes and waits for user approval.

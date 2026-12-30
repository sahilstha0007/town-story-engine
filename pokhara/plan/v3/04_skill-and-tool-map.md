# 04 — Skill and Tool Map

**Goal:** Pick few, exact skills per task and remove ambiguity around Astra, NVIDIA Studio, and installing more skills. More skills are not the fix; routing and evidence are.

## Harness / process skills (always available)

| Skill | Use it for | Owner |
|---|---|---|
| `using-superpowers` | Gate: load only skills that change the next action | Orchestrator, every agent |
| `using-agent-skills` | Phase-to-skill lifecycle, assumptions, verification | Orchestrator |
| `writing-plans` | Plan shape: files, interfaces, tests, review focus | Plan author |
| `dispatching-parallel-agents` | Independent domains, disjoint ownership, self-contained briefs | Orchestrator |
| `subagent-driven-development` | Per-task implementation + fresh review | Build waves |
| `executing-plans` | Single-agent inline execution (fallback only) | Orchestrator |
| `verification-before-completion` | No done claim without command/proof | Everyone |
| `systematic-debugging` | Reproduce → localize → fix → guard when something breaks | Builders |
| `qa-review` | Final QA checklist and ship/no-ship verdict | Reviewers |
| `deep-research` | Sourced research with citations | Reference Scout |
| `find-skills` | Only when a named capability gap exists | Pipeline Engineer |
| `render-github-action` | Push → dispatch → watch → download for preview/final | Pipeline & Render Engineer |

## Production skills by lane

| Lane | Primary skills | Supporting skills | Avoid |
|---|---|---|---|
| Research / visual evidence | `deep-research`, `astra-detail` | `websearch` | generated images as evidence |
| Blender geometry | `blender-modeler`, `blender-hardsurface-modeling`, `blender-geometry-nodes` | `prop-artist` guidance, `blender-scene-setup` | loading all 40 Blender skills |
| Materials / look | `blender-pbr-materials`, `blender-lighting-lookdev`, `lookdev`, `realistic-style` | `color-expert`, `blender-compositing`, `blender-weather-fx` | generic "realistic" without target |
| Cameras / animation | `blender-camera-framing`, `camera-cinematography`, `blender-animation` | `animation-quality-gate`, `blender-8layer-video` | changing timing before layout locks |
| Export / cloud render | `render-github-action` (primary), `blender-export-pipelines` | `blender-game-optimization` | local full renders; dispatch without user OK; photo backdrops/cards (all-3D only) |
| Viewer | `threejs-scene`, `threejs-shaders`, `threejs-performance` | `site-check`, `browser`, `better-accessibility` | piling on Three.js render passes without budget |
| Sound | `sound-design`, `design-sound`, `video-sound` | `video-editing` only for final mux | music over voice cues |
| Final delivery | `render-video`, `edit-video`, `captions-overlay` (if captions) | `frame-capture`, `watch-video` | claiming quality from logs alone |

Rule: **one process skill + at most two implementation skills** per task. A role loads a skill only when its trigger matches the task. If a skill adds no next action, skip it.

## Astra 3D Studio: what we take and what we don't

**Use:**
- `astra-detail` is installed (global). Load it for visual review and evidence discipline.
- Repo `/home/sahil/tools/astra-3d-studio` has a useful working method: reference search first, lock camera/clock, grey-block contact, work in code, inspect final/clay/wire at 360 px, reviewer roles (director, reference-scout, physics-researcher, character-researcher, lead, independent form/world/motion reviewers), at most three review rounds per milestone.
- Borrow its `QA.md` structure: computed results separate from visible/audible judgments; record untested parts.

**Do not:**
- Do not bolt Astra's Three.js/Playwright renderer onto the existing Blender film pipeline. The studio's `npm run doctor` currently reports Three.js/Vite/Playwright/Chrome unavailable because dependencies are not installed. Installing them just to duplicate an existing working pipeline is not justified.
- Do not claim to run Astra's named model-specific agents (Fable/Opus/GPT profiles). Those are their harness's role templates. We use our 14-role roster with available subagents.
- Do not let Astra's "no downloaded art" rule delete legitimately credited CC-BY assets already in the repo (e.g. SECAD DEM). Keep licences and credits.

Decision: use Astra as **method + review references** only. Revisit if the viewer needs a browser-capture QA harness that `site-check` cannot cover.

## NVIDIA Studio: not an agent, not a current dependency

Findings:
- No NVIDIA-related skill among the available skills.
- `nvidia-smi` is not present in WSL. Windows GPU/driver state is unverified.
- Current rendering runs on CPU EEVEE locally and a cloud T4 path for final.
- NVIDIA Studio is a driver/creator-platform designation, not a render agent or pipeline. It cannot be "dispatched."

Decision:
1. Pipeline Researcher checks the Windows GPU/driver read-only (Device Manager / `nvidia-smi` on Windows) and whether Blender can see a GPU in WSL.
2. If a supported NVIDIA GPU + driver exists, benchmark whether Blender EEVEE/Cycles GPU or OptiX denoise actually improves local iteration. Only then propose enabling it; no driver installs without user approval.
3. If not, stay on CPU previews + cloud final. Do not add an "NVIDIA agent" that has no capability behind it.
4. In the roster, this is a tool check under Technical Researcher/Pipeline Engineer, not a role.

This is the direct response to "use NVIDIA Studio": if you meant a specific NVIDIA app or generative model, name it and we will evaluate that exact tool before adding it.

## Skill install policy

- Default: install nothing.
- A proposal must name: capability missing, task blocked, existing skills tried, candidate skill + source + install count/audit, cost/risk, fallback.
- `find-skills` candidate searches to run **only if** research confirms the gap:
  - browser visual regression / Playwright harness if `site-check` cannot cover repeatable frame comparison;
  - WebGL performance profiling if `threejs-performance` lacks a measuring helper;
  - spatial audio mixing only if `sound-design` and `video-sound` cannot cover verification.
- Present candidates to the user in the Gate 2 scope sheet. Never install with `-y` or silently.

## Tool paths (verified today)

| Tool | Path / state |
|---|---|
| Blender | 5.3.1 on PATH in WSL; 4.3.2 `/usr/bin/blender`; CI pins 5.0.1 (fix section 21) |
| Python | `python3` in WSL, repo tests use `unittest` |
| Node/npm | v26.15.0 / 11.21.3 in WSL |
| Viewer | `pokhara/viewer`, build works per prior docs; verify at Gate 0 |
| Astra | `/home/sahil/tools/astra-3d-studio`, deps not installed |
| Cloud render | `render-github-action`: push `fork` + `render`, dispatch `render-pokhara-town.yml` on `sahilstha0007/town-story-render`, artifact `pokhara-town-walkthrough`; pushes/dispatches need explicit OK. Current inputs: `look` (default `dusk_real`), `population`, `frames_total` (default `2065`), strict all-3D asset fetch (`POKHARA_ASSETS_STRICT=1`, no photo fallback input). |
| NVIDIA | not in WSL; Windows unverified |

## Why this helps the harness get the best result

1. One orchestrator controls scope; specialists cannot run wild.
2. Read-only research first prevents expensive renders aimed at the wrong target.
3. Disjoint file ownership prevents parallel agents from clobbering each other.
4. Fresh-context reviewers catch what builders rationalize.
5. Numeric budgets + proof images replace vague "make it better."
6. Skills load just in time; no context flood from 201 project skills.

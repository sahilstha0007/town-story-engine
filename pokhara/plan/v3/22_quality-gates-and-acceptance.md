# 22 — Quality Gates, Review, Definition of Done

**Goal:** Define "good enough to ship" with evidence, and make independent review a real gate, not a vibe check. Numbers marked **proposed** get confirmed at Gate 2 after R2/R3 measurements; do not silently tighten or loosen them later.

## Evidence format (all sections)

Every completed item reports:
1. What changed (paths, one line each).
2. Commands run + pass/fail excerpt (tests, version check, build, ffprobe).
3. Proof paths inspected, at what size (1080p full frame and 100% crop where relevant).
4. Measurements (tris, objects, ms/frame, draw calls, MB, LUFS, dBTP, frame count).
5. What was not verified and why.
6. Residual risk or decision needed.

A checkbox without the above is not done.

## Gate table

| Gate | Input | Exit criteria | Who signs |
|---|---|---|---|
| G0 Archive + truth | dirty tree | archive folder hashes match; dirty paths dispositioned; truth matrix T01–T44 filled; one active plan path agreed | Orchestrator + Truth Archivist |
| G1 Research | G0 | R1–R4 notes with sources/measurements; ≤5 ranked changes each; Azure/NVIDIA/Astra answered | Orchestrator |
| G2 Scope lock | G1 | user approves KEEP/CUT/DEFER, budgets, TOD list, ambient vs narration, render plan | User + Orchestrator |
| G3a World | scope | W1–W4 gates + proof stills; townplan/cam/himalaya tests pass | Independent World & Materials |
| G3b Town | World | A1–A4 + C1–C2 gates; street/landmark/rider proofs | Independent Form |
| G3c Look + Life + Sound | G3b | L1–L4, C3–C4 gates; TOD sheet; mix report; chunk-determinism check | Independent Motion & Sound |
| G3d Viewer | parallel | V1–V5 gates; budgets met; parity test; accessibility checklist | Code/Viewer review |
| G4 Review | frozen SHA + proofs | 3 fresh reviewers (Form; World & Materials; Motion/Sound/Code) submit findings; no builder rationale read first | 3 reviewers |
| G5 Picture lock | fixes from G4 | only P0/P1 findings closed; director triage log; no open P0; user OK to render | Orchestrator + User |
| G6 Render + deliver | G5 | Actions smoke → preview → final artifact verified; section 22 delivery checks; version snapshot; archive | Pipeline + Orchestrator |

## Section acceptance targets

### World (10)
- No straight water/land seam in eye/overlook/drone proofs.
- No floating headland underside visible at any film camera.
- Every visible snow peak has rock/snow detail (no smooth uniform dome at 100%).
- Lake is not a flat uniform tan at the 84 s beat; water color variation present.
- Hills in frame carry canopy mass; forest doesn't read as isolated lollipop trees.
- Tests pass. Tri/object delta reported against baseline (1024 objs, ~1.97M tris).

### Architecture + culture (11, 12)
- ≥3 distinct facade silhouettes per block view; no adjacent duplicates.
- Arch text legible at 1080p; no tofu glyphs; path unblocked at 58 s.
- Tal Barahi, Shanti Stupa, ghat, dhara recognisable from camera beats.
- One and only one black Harley; rider contacts (hands/feet/seat) correct; no intersection.
- Aarati/diyas/lights visible in dusk/night beat; boat wakes/birds/flags move at 540×960 in motion strips.
- Ambient sound matches screen: no motorbike pass-bys with parked bike; no clipping; cues logged.

### Look (13)
- 100% material crops show variation (no flat single-color hero surface).
- Sky has sun glow/cloud structure; TOD contact sheet reads as continuous day → dusk → night.
- Night retains silhouette + aarati readability; grade applied once in finish; parity checked on CI output.

### Film (14)
- Storyboard beats covered; vertical framing safe; no camera clipping.
- Actions smoke completed before preview; preview/final run IDs + SHAs recorded.
- Final artifact: **1080×1920, 24 fps, 2065 frames, 86.0417 s** (existing workflow/local parity), H.264/AAC or existing workflow codec, audio present, no black/duplicate frames at sampled beats.
- **Loudness proposed:** integrated −16 to −14 LUFS, true peak ≤ −1 dBTP (confirm at G2 with R4/ffmpeg); report measured values in `mix_report.md`.
- Final downloaded artifact is the exact delivered file (SHA256 in manifest).

### Viewer (15)
- Build passes; no console errors on load/preset switch.
- Budgets **proposed** (confirm with R3): desktop ≥30 fps at 1080p-class viewport; mobile-viewport interactive (≥24 fps target) or documented adaptive quality; GLB total within agreed MB cap; draw calls within R3 budget.
- Lake/sky screenshots at film TODs read consistent; no flat tan lake; no hard seam.
- Keyboard-only, reduced-motion, sound-off default, loading/error states verified; audio matches film (parked bike).
- Export parity test fails on drift.

### Pipeline (20, 21)
- Workflow inputs and strict all-3D asset fetch verified at smoke; Blender 5.0.1 path proven (or approved bump); single-look vs multi-TOD decision recorded.
- Unit tests + relevant Blender tests pass; new tests guard new logic.
- One active plan; old archived; docs reflect evidence; version snapshot v3; final archived with SHA.

## Review protocol

- Cross-review at each G3 gate: builder returns evidence, a different builder checks it first.
- G4 seats are fresh contexts. They receive: frozen SHA, proof set, section plans, acceptance targets — not the builders' chat history.
- Findings are severity-ranked: **P0** blocks delivery (wrong/harmful, broken artifact, evidence missing), **P1** clearly fails acceptance, **P2** polish.
- Director triages each round; builders fix P0/P1; max 3 rounds per milestone before scope reduction.
- Reviewer seats do not edit code. Their reports live in `pokhara/reviews/round-<n>/`.

## Definition of done (overall)

1. Final 86 s 1080×1920 video downloaded from a recorded `render-github-action` run, verified, archived with SHA in hub `output/`.
2. All G3/G4 P0/P1 findings closed and re-checked.
3. Viewer builds and meets agreed budgets + accessibility checklist.
4. Tests and CI smoke green on the delivered SHA; docs and version snapshot consistent; old plan archived; no loose unrelated edits staged.
5. A short release note lists what changed, what was verified (with evidence), what wasn't, and known limits.

## Risks register (top)

| Risk | Mitigation |
|---|---|
| Actions render fails on 5.0.1 due to local 5.3.1 API drift | smoke-first; fix compat before full run |
| Uncommitted user work lost | Gate 0 archive + explicit path commits only |
| Visual improvements blow tri/frame budget | measure first; budgets at G2; cut variants not hero readability |
| Chunked CI reveals per-frame nondeterminism | frame-number-only motion; chunk-boundary test |
| File ownership collisions in parallel | disjoint write sets; serial Blender lock; integrator commits |
| Scope creep across 12 sets | hero-first; section 20 stop rule |
| User work pushed/dispatched without OK | explicit checkpoint for every push/dispatch/install |

## Ponytail check (what not to build)

- No new render engine, no custom web app framework, no replacement for `render-github-action`.
- No dependency installs or NVIDIA drivers without a named need from R2/R4.
- No new agents beyond the 14 roles unless a gate is blocked by a missing capability.
- No full sibling rebuild, no narration, no captions, no music unless the user asks at G2.

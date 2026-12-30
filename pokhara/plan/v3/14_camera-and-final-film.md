# 14 — Camera, Final Film, and GitHub Actions Rendering

**Goal:** Lock a deliberate 86 s vertical camera journey, then render preview and final **through `render-github-action`**, verify the downloaded artifact frame by frame, and deliver the finished film with storyboard and evidence.

**Owners:** Motion & Camera Builder (route/timing), Pipeline & Render Engineer (push/dispatch/download/verify), Orchestrator (user checkpoints). **Reviewers:** Independent Motion & Sound; Form.
**Skills:** `render-github-action` (required), `blender-camera-framing`, `camera-cinematography`, `blender-animation`, `animation-quality-gate`, `render-video`, `verification-before-completion`.
**Depends on:** World/architecture/culture/look changes stable enough to frame. **Blocks:** delivery.

## Files (write)

- `bounce/clips/pokhara_town/story.py` — beats, TOD, camera moves.
- `bounce/tools/render_town_walk.py`, `bounce/tools/save_town_blend.py` — only if needed for the flow.
- `bounce/clips/pokhara_town/finish.py` — grade/audio mux/verify if needed.
- `.github/workflows/render-pokhara-town.yml` — Pipeline & Render Engineer only.
- `pokhara/proofs/film/*`, `pokhara/storyboards/*`, `pokhara/clips/pokhara_town/out/*` outputs.

Do not touch: geometry (request refits), audio content (Audio Builder), viewer source.

## Rendering contract (user directive: use `render-github-action`)

- **All film renders happen on GitHub Actions.** Local WSL Blender is only for unit tests and single-frame probes (`flock /tmp/pokhara_blender.lock`), never for an 86 s preview/final.
- Remotes: `fork` = `sahilstha0007/town-story-engine`, `render` = `sahilstha0007/town-story-render`, `origin` = upstream (never push). Every `gh` command uses `-R sahilstha0007/town-story-render`.
- Only committed, pushed files exist to the runner. Dirty edits/untracked files are invisible. Stage explicit paths only; never `git add -A`.
- Current workflow inputs (verified 2026-12-30): `engine` (`eevee`/`cycles`, default `eevee`), `samples` (default 16), `res` (default `1080x1920`), `look` (`dusk_real` default; also `morning_real`, `day_real`, `night_real`), `population` (`0`/`1`, default `0`), `chunk_frames` (default 24), `frames_total` (default **2065** = 86 s at 24 fps, local final parity), `auto_join` (default true). All-3D asset fetch is strict (`POKHARA_ASSETS_STRICT=1`), no photo input.
- **Open decision for Gate 2:** the workflow renders the whole film with ONE `look` (default `dusk_real`) — there is no per-beat TOD switch in the render path today. Either confirm a single dusk look for the film, or add a per-beat look/TOD render path before final. Resolve before final render.
- Workflow pins Blender 5.0.1; local PATH is 5.3.1. The first CI smoke is the parity check (see section 21).
- Push and dispatch require explicit user approval each time. Asking for a preview includes asking to push to both repos and spend Actions minutes.

### Render sequence (after picture/audio lock and user OK)

1. **Commit** exact tree; record SHA. `git push fork HEAD:main`; `git push render HEAD:main` (fast-forward from shared main).
2. **Smoke (cheap):** dispatch a very short run (`frames_total=24` = one chunk, `res=540x960`, `samples=8`, `look=dusk_real`, `population=0`) to prove workflow, strict asset fetch, Blender 5.0.1 compatibility, join/finish. One job.
   `gh workflow run render-pokhara-town.yml -R sahilstha0007/town-story-render --ref main -f engine=eevee -f samples=8 -f res=540x960 -f look=dusk_real -f population=0 -f chunk_frames=24 -f frames_total=24 -f auto_join=true`
3. **Preview:** same inputs, `res=540x960`, `samples` low, `frames_total=2065` (full 86 s), `chunk_frames` as cost allows. Download `-n pokhara-town-walkthrough`, extract storyboard frames, review against references + section gates. This is the first full 86 s draft; expect fixes, not a final.
4. **Fix rounds:** at most 3 review rounds per milestone (Astra discipline). Each round: specific findings → owned builder fix → commit → push → dispatch. No silent scope creep.
5. **Final:** `res=1080x1920`, `samples` agreed, `look` per Gate 2 decision, `population` per Gate 2, `frames_total=2065`, `auto_join=true`. Watch non-blocking; read failing step logs only.
6. **Download and verify:** `gh run download <run-id> -R sahilstha0007/town-story-render -n pokhara-town-walkthrough -D /tmp/render-pokhara`. Verify with ffprobe: 1080×1920, 24 fps, **2065 frames**, duration **86.0417 s** (2065/24), audio present, integrated loudness/true peak from section 12. Extract frames at every storyboard beat and inspect at full size.
7. **Deliver:** copy verified `walkthrough_1080p.mp4` to `bounce/clips/pokhara_town/out/` under a versioned name and the hub `output/`, update notes/manifest. Clean `/tmp`.

## Tasks and gates

### F1 — Camera route and beats
Refit camera keys to final geometry. Each beat must earn its shot: opening hook, lake reveal, street/ghat, Sahil+Harley, bazaar arch, Tal Barahi, aarati/night, 84 s lake/mountain payoff. Vertical 9:16 safe areas considered (no key subject under UI edges).

**Gate F1:** beat sheet with timecodes, TOD, subject, camera move; contact strip of stills at each beat; no clipped subject; no camera clip through geometry.

### F2 — Draft render via Actions
Smoke + preview runs complete; artifact downloaded; storyboard extracted.

**Gate F2:** recorded run ID, SHA, inputs; artifact frame count verified; storyboard sheet saved; no missing/blank/black frames; audio present.

### F3 — Final render via Actions
Final run complete after fixes.

**Gate F3:** all section 22 delivery checks pass on the downloaded file; evidence logged in `pokhara/notes/TRUTH_2026-12-30.md` / release notes.

## Proof required

- `pokhara/storyboards/storyboard_v3_2026-12-30.jpg` (and beats)
- `/tmp/render-pokhara` run logs + extracted verification frames (then archive selected frames under `pokhara/proofs/film/`)
- `pokhara/notes/RENDER_LOG_2026-12-30.md`: run ID, SHA, inputs, duration, artifact path, checks.

## Risks / limits

- Actions minutes: chunk matrix on 2065 frames is large; smoke first. Public repos use free standard runners, but don't waste matrix jobs on unverified inputs.
- Single `look` per full render: if the film needs multiple TODs, that is a render-path change, not a workflow input tweak; resolve at Gate 2.
- CI is 5.0.1 vs local 5.3.1; differences may only appear in CI — that's why smoke precedes preview.
- 2065 frames at 1080×1920 can take 30–60+ min; never poll in chat. Use `gh run watch` in background or occasional `gh run view`.
- If `gh` auth is missing, ask the user to run `gh auth login`; never ask for tokens.

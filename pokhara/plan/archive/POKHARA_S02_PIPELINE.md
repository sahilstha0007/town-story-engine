# S02 — Pipeline: Windows GPU probe, GitHub Actions finals, R6/R15 harness

Status: planned (independent — can run any time before S16)
Depends on: — · Commit: `pokhara realism S02: pipeline probe + GHA final workflow + cast harness`
Proofs: `proofs/realism/s02/`

## Goal

Know where the heavy frames render, have a repeatable 1080×1920 final path on GitHub Actions, and a cast-check harness every later section uses to prove R6 + R15.

## Do

### 1. Windows Blender / GPU probe

- Find Blender on Windows (Start Menu install, `C:\Program Files\Blender Foundation\...`, Steam, `Get-Command blender`). If absent, download the portable zip to a temp folder (do **not** install system-wide without asking).
- Benchmark the same shot on Windows: run the ambience single frame (shot 1 f12, 540×960, 8 spp, `--look dusk_real --style cinematic_real`) using Windows Blender against `\\wsl.localhost\Debian\home\sahil\town-story-engine\bounce\run.py` (or a `.sh`-equivalent `.ps1` wrapper calling `python bounce/run.py ...`). Capture: wall ms, Blender version, engine used (EEVEE engine id), GPU renderer line from the log.
- Record speedup vs WSL (35.5 s shot 1). If ≥ **2× faster**, write the exact command in `proofs/realism/s02/REPORT.md` and add a small wrapper (`bounce/tools/render_win.ps1` or WSL script using `settings.py`'s blender path) for previews; do not change default look/render settings.
- Blender version parity: compare a rendered frame Windows vs WSL (same shot) — note any visible difference; if outputs diverge, the Windows path is only for look-dev, not for final parity checks.

### 2. GitHub Actions final render

- Existing workflows (`render-video.yml`, `render-split.yml`, `render-episode.yml`) run `ubuntu-latest` with **Blender 5.0.1**; local WSL is **4.3.2** and uses `BLENDER_EEVEE_NEXT`. Check:
  - `bounce/render/blender_render.py` engine selection works on 5.0 (`BLENDER_EEVEE` vs `BLENDER_EEVEE_NEXT`), plus AgX look names / EEVEE ray tracing attrs on 5.0.1.
  - Render one ambience test frame (shot 1 f12, 540×960, 8 spp, `--look dusk_real --style cinematic_real`) inside Actions; compare against local frame (pixel diff or side-by-side). If EEVEE 5.0.1 output differs visibly, pin the Pokhara final workflow to Blender **4.3.2** (Linux x64 tarball) instead of 5.0.1.
- Add a dedicated workflow `.github/workflows/render-pokhara.yml` (workflow_dispatch inputs: `clip=pokhara_ambience`, `mode=preview|final`, `look`, `style`; matrix over the 3 segments; cache Blender + pip; upload segment frames as artifacts; join job runs `make.py join`-equivalent grade+audio+encode or simply runs the clip `make.py final --jobs 1` per segment then join). Keep it minimal: reuse existing patterns from `render-split.yml`.
- Measure one Actions segment job: minutes per segment at 1080×1920 / 24 spp (or the sample count chosen at S16). Record runtime + artifact size.

### 3. R6 + R15 cast-check harness

- Check how R15 avatars are used in clips (e.g. `S.actor(..., avatar="prashna_r15")` and R15 rig/moves in `bounce/core/anim.py` + `assets/r15_actions.blend`). Pick one R6 avatar (e.g. `red`) and one R15 avatar (e.g. `prashna_r15`) for tests.
- Write `bounce/tools/cast_check.py` (or `bounce/scenes/casttest.py`): builds `SET=<name>` scenes via the setlib, places one R6 + one R15 actor on the set's walkable/ground area (coords per set: optional `--at x,y,yaw` or the set JSON spawn), renders 2–3 camera angles (wide, medium) at 540×960 / 8 spp / `--sheet-only`, outputs `proofs/realism/cast/<set>_r6r15.jpg`.
- Run it on `pokhara_ambience` now (baseline sheet); it is the gate proof.
- Proof helper: small `bounce/tools/proof_sheet.py` (PIL) that takes image list + labels + tile size → JPEG sheet; used by every later section.

### 4. Report

`proofs/realism/s02/REPORT.md`: probe table (WSL vs Windows vs GHA), Blender version notes, workflow file name + how to trigger, harness command + example sheet, old-path status (this section changes no render defaults).

## Gate

- Benchmark table with real numbers; Windows path verdict (adopt or fallback).
- Actions test frame produced and compared to local; final workflow committed and dry-run for one segment (or full preview if cheap).
- `cast_check` sheet for `pokhara_ambience` with R6 + R15 visible and grounded.
- Old renders unaffected (no changes to default look paths).

## Risks

- Actions runners have no GPU; EEVEE software render time for 288 frames at 1080×1920 may be long → segments run in parallel matrix (3 jobs) and/or reduce samples to 16 if quality holds (record decision).
- Blender 5.0 API drift in `blender_render.py` (S1 code was probed on 4.3.2) → pin 4.3.2 in the Pokhara workflow if needed.
- Free GitHub Actions minutes: public repo unlimited; private repo 2000 min/month — note the minutes used per final.

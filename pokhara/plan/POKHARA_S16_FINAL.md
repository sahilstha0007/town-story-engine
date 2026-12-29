# S16 — Final: 1080×1920 clip on GitHub Actions, grade, docs, acceptance

Status: planned · Depends on: all sections, user acceptance of S03/S05/S06/S07 stills, Q8 plates
Proofs: `proofs/realism/final/` + workspace copy · Commit: `pokhara realism S16: final clip + docs`

## Goal

Ship the final 1080×1920 `pokhara_ambience` (12 s, 24 fps, 7 shots) rendered on GitHub Actions from the upgraded world, graded `cine_real`, verified playable, with documentation for the whole upgrade and a contact sheet + R6/R15 evidence.

## Pre-final checklist

- [ ] All section gates passed and committed; master plan table shows done.
- [ ] `pokhara_ambience/make.py` passes `--look dusk_real --style cinematic_real`; grades with `cine_real` (S14); audio unchanged.
- [ ] GitHub Actions workflow (S02) runs the Pokhara final with the verified Blender version and 1080×1920 resolution; sample count chosen (24 if time allows, else 16 with a note; previews stay 8).
- [ ] User Q8 plates 41–44 integrated (S10) and Q10 tiles (S01) present or fallback intact.
- [ ] Engine repo clean of unrelated changes in the commit set (check `git status` before/after).

## Do

1. **Dry runs first:** preview clip (`make.py preview`, 540×960, 9 samples? keep 8) full 288 frames → contact sheet, check all 7 shots at current state; fix anything before spending Action minutes.
2. **Final render on GitHub Actions:** trigger `render-pokhara.yml` (final). For each of the 3 segments (96 frames at 1080×1920) matrix job renders frames; join job grades `cine_real`, adds audio (`make_audio.py`), encodes `out.mp4`; uploads artifact (frames + mp4) — download to clip dir `bounce/clips/pokhara_ambience/out.mp4`.
3. **Verify file:** `ffprobe` → 1080×1920, 24 fps, 12 s, 288 frames, audio AAC present; file size sane; play through (desktop video or `watch` skill) every shot; look for EEVEE Next artefacts at full res (shadow acne, denoiser ghosting, DOF edges, water shimmer, flag/crowd glitches).
4. **Contact sheet & proofs:** 7-shot (or 12-frame) contact sheet at small size → `proofs/realism/final/sheet.jpg`; copy `out.mp4` + sheet + `REPORT.md` to workspace `videos/projects/best-place-in-town/pokhara-25d/` (project copy; note large mp4 stays in engine repo or workspace per existing convention — check `videos/.../pokhara-25d/`).
5. **Update docs:**
   - `videos/projects/best-place-in-town/pokhara-25d/SETS.md` (or add `SETS_REALISM.md`): new looks, materials (`box_tex_mat`, `lake_mat`), helpers (`proplib` builders, `pokhara_props`), `lifelib`, `Camera.life`, grade `cine_real`, texture sources + licenses.
   - `FLOW_QUEUE.md`: mark Q8 complete, Q10 status.
   - `TOWN_PHASES.md` / `REF_LOOK_GAP_2026-12-24.md` addendum: which gaps closed with which proof frames.
   - `bounce/STORY_PIPELINE.md` if helpers/CLI changed.
   - Engine `proofs/realism/` index with section list + links.
6. **Acceptance review** (user checks final frames):
   - Bullet looks like a real classic bike;
   - light is filmic (dusk_real + cine_real);
   - houses have real material/facade depth;
   - grass reads natural; lake is big; water/boats/flags/clouds alive;
   - no shot reads cluttered;
   - R6 and R15 both verified on all 11 sets (sheet index).
7. **Final commit** + summary to user.

## Gate

- `out.mp4` verified with `ffprobe` (resolution, fps, duration, frames, audio) and watched through; all 7 shots present; motion visible in every non-cut shot.
- Final contact sheet in `proofs/realism/final/`; docs updated; grep shows `dusk`, `day`, `night`, `cinematic_warm`, `vivid`, `settings.json` untouched (old defaults byte-identical); non-Pokhara spot-check diff 0.
- 11-set R6/R15 proof sheets exist and are linked.
- User acceptance checklist answered.

## Risks

- GitHub Actions minute budget/time: 288 frames at 1080×1920 EEVEE software could be slow; matrix over 3 segments cuts wall-clock ~3×; if jobs exceed the 6 h/job limit, split further per segment chunk (workflow matrix over 6 chunks of 48 frames) or lower samples. Decide from S02 measurements.
- Blender 5.0.1 vs 4.3.2 output difference: any visible drift at final res fails the gate → pin 4.3.2 in the workflow.
- Large PNG frames exceed artifact limits/size: upload zipped frames or only graded mp4 + sheet; keep the workspace free of giant PNGs (OneDrive).

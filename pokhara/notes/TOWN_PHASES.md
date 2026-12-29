# Pokhara Town Story — Production Phases

_23 Dec 2026 · Mirrors the Blender director pipeline (Analyze → Plan → Brief → Delegate → Execute → Validate → Deliver) mapped onto the town-story engine skills (`town-story-scripts`, `make-town-video`, `new-character`, `setup`). One phase at a time; each phase gates the next._

## TP0 — Reference & research lock
- **Do:** study reference videos (3 attached + Bloxu Dai lane research), freeze look bible (warm cinematic, realistic plates + blocky cast, push-ins + fast cuts, dusk default), measure placements (moon, bench hero framing).
- **Skill:** blender-director reference-match workflow.
- **Gate:** reference analysis written; decisions answered by user.
- **Status: DONE 23 Dec.**

## TP1 — Script writing
- **Do:** write episode scripts to skill format (rule line 1, loophole, loved one, villain, trouble ~35%, idea ~64%, "Now" callback), word budget counted, ViewGum checker 0 FAIL.
- **Skill:** `town-story-scripts`.
- **Gate:** scriptcheck clean; user approves staging that script.
- **Status: DONE (EN) 23 Dec** — 5 scripts in engine `scripts/` (`yawn_sleep`, `sorry_steps_back`, `everyone_copies`, `lie_sink`, `compliment_float`), all 0 FAIL/0 WARN. **Pending:** Romanized Nepali translation (same beat structure) once world is approved.

## TP2 — World blockout (sets)
- **Do:** build every location the scripts name as engine sets (greybox first): bench, lakeside, stall, city, village + built-ins (school, park, home…).
- **Skill:** STORY_PIPELINE §0d set recipe (`build(rng, lk)` + json), settest sheets.
- **Gate:** settest sheets viewed, actors grounded, no void/blocked camera angles in used ranges.
- **Status: DONE 23 Dec** — Pokhara sets in engine setlib, sheet-verified.

## TP3 — Lookdev & pictures
- **Do:** Flow-generated plates/textures/sprites integrated (4 TOD composites, skies, clouds, moon, silhouettes, brick/wood/slate/stone/dirt, signs, bus, posters), `cinematic_warm` default style (verified flowing into renders), grass kept stylized/artificial (blocky tufts, subtle texture — user limit 23 Dec; picture-grass cards removed, looked fake).
- **Skill:** lookdev + materials + lighting (engine looks), Flow queue Q1–Q7.
- **Gate:** hero bench dusk frame matches reference (backs-to-camera, peak, moon in frame, lake); per-set sheets pass.
- **Status: DONE 23 Dec** (bench hero re-verified after grass dial-back: moon (-14,72,36) in frame, 280 artificial tufts, no picture cards. Remaining close-up spot-checks: stall board/menu and city signs at full res during TP5 staging).

## TP4 — Characters & casting
- **Do:** cast per script (existing engine cast: niko/tara/msoka, junio/sana/odo…); build new characters only where a script needs them; decide fixed "Dai" mascot vs rotating cast.
- **Skill:** `new-character` when needed; `make_video.py cast`.
- **Gate:** cast lineup viewed; every named role has a character.
- **Status: QUEUED** — existing cast covers all 5 scripts on paper; mascot decision open.

## TP5 — Staging (plan.json)
- **Do:** per beat: set, place marks `[x,y,yaw]`, verbs/props on the named words (`at: w#`), shots automatic (push-in default), `life` extras per set lanes/spots. Bench hero beats use az180 backs-to-camera; TOD via look override per segment (plates in `assets/textures/flow/`).
- **Skill:** `make-town-video` §3 + `bounce/STORY_PIPELINE.md` + `plan_story.py` docstring.
- **Gate:** every beat's objects/places/actions staged (Pictures table from TP1).
- **Status: NEXT after world approval.**

## TP6 — Voice, captions, music
- **Do:** Romanized Nepali narration (`ne-NP-SagarNeural` — verified available), word timings; captions word-by-word bold white/black stroke, keyword red; foley auto from engine; music bed (phonk-style, rights-checked source).
- **Skill:** `make-town-video` §4 (`voice`), engine post/caption tools.
- **Gate:** voice duration matches script target (~60 s); timings align to beats.
- **Status: QUEUED.**

## TP7 — Check loop
- **Do:** `make_video.py check <clip>` until 0 problems (HOOK, PICTURE, BACK, BLOCK, INSIDE, EDGE, TINY, CLIP).
- **Skill:** `make-town-video` §5.
- **Gate:** 0 problems printed.
- **Status: QUEUED.**

## TP8 — Preview & visual QA
- **Do:** preview render; view every contact sheet + first/middle/last frame per shot (snx bug checklist: half-cut subjects, floating/sinking, wrong faces, text mismatch, camera in walls).
- **Skill:** `make-town-video` §6 + `snx_camera_and_bugs.md`.
- **Gate:** sheets pass vs reference style; user approves preview.
- **Status: QUEUED.**

## TP9 — Final render & delivery
- **Do:** full 1080×1920 final (`make_video.py final`), `cinematic_warm` default from settings, grade post, verify duration/resolution, deliver `bounce/clips/<name>/out.mp4`.
- **Skill:** `make-town-video` §7–8.
- **Gate:** ffprobe + viewed frames; file handed to user.
- **Status: QUEUED.**

## TP10 — Publish & iterate
- **Do:** titles (2–4 words, ≤1 word CAPS, offer 3), thumbnail frame = hook frame, post; log results to engine `my-notes/what-works.md`; next episode reuses sets.
- **Skill:** `town-story-scripts` §7.
- **Gate:** results recorded; next script pitched from data.
- **Status: QUEUED.**

## Current position
TP0–TP3 done. **Waiting on:** user world approval → TP1-Nepali translation + TP4 mascot decision → TP5 staging of episode 1.
**Pending doc sync (blocked by plan mode, do on switch):** FLOW_QUEUE.md status log, SETS.md integration note, vault CONTEXT update + lint.

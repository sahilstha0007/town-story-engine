# S13 — Characters: R6 + R15 first-class on every set

Status: planned · Depends on: S02 harness, S03–S11 (geometry) · Commit: `pokhara realism S13: R6 + R15 verification + prop fits`
Proofs: `proofs/realism/cast/` (per-set sheets) + `proofs/realism/s13/REPORT.md`

## Goal

Every one of the 11 Pokhara sets works with **both R6 and R15** blocky characters: right scale, feet on ground, doors/counters/benches/bikes/boats at usable heights, camera framing that doesn't crop R15 heads in standard set checks, no clipping or blocking. R6 remains the default showcase; R15 is supported, not an afterthought. No changes to cast art, rigs, or faces.

## Current state

- Engine actors: R6 avatars (e.g. `avatar="red"`) and R15 avatars (e.g. `avatar="prashna_r15"`, many in `assets/avatars_r15/`, `assets/r15_actions.blend`).
- R15 support exists in anim (`act`, mouth-flap hooks, action strips); clips mostly showcase R6. `pokhara_ambience` has R6 riders/walkers only.
- No per-set R6/R15 verification sheet exists yet.

## Do

1. **Baseline harness run (S02 tool):** render all 11 Pokhara sets with one R6 + one R15 actor on the set's natural standing area, at wide + medium framing (`SET=<name> cast_check`). Save sheets under `proofs/realism/cast/<set>_r6r15.jpg`. Note every failure in a table: scale mismatch, floating/sunk feet, clipping into props, blocked path, cropped head.
2. **Fix per failure class (shared fixes first):**
   - **Grounding**: actor z from set ground height; ensure steps/promenade/grass/paths are at heights where actors stand (R6 vs R15 leg/hip lengths differ if rig proportions differ; use harness render, not guesses).
   - **Seats/heights**: benches (promenade + stall), tea-stall counter/stools, boat thwarts, Bullet saddle + bars + pegs, temple/ghat steps, door openings, balcony rails. Adjust prop dimensions in the builders if R15 clips or looks wrong (e.g. seat height 0.55→0.62, bar/peg placement, boat thwart/stern seat height). R6 fit must not regress.
   - **Camera framing**: default `settest` angles are the reference; note if R15 head crops at close/medium and adjust the set's recommended camera or just document for clip staging.
   - **Bullet fit (S05):** parked bike scale ok for both; for the seated rider, verify the existing R6 blocky rider pose stays correct; for R15 produce either a seated R15 pose using existing actions or a dedicated blocky R15 rider variant seated on the Bullet (hands on grips, feet on pegs), whichever matches engine capability. Same for boatman on the rowboat if R15 boatman is wanted.
   - **Walkers in `pokhara_ambience` (S12):** include at least one R15 walker if the R15 walk action exists (`assets/r15_actions.blend` / anim API); otherwise document R6-only crowd and R15 standing/seated support.
3. **Per-set interaction shots where relevant** (part of each sheet or a second row):
   - bench: R6 + R15 sitting on the bench (set's signature);
   - ambience: R6 + R15 standing on promenade, R15 beside the hero Bullet, both on the ghat / by the tea stall;
   - lakeside: on the jetty / beside boat;
   - pagoda, maidan, seti, stall, city, village, rooftop, sarangkot: standing on the main ground, near the main prop.
4. **No cast-art edits.** If an R15-specific rig bug outside sets appears, record it as a separate note for the cast team rather than hacking here.
5. `proofs/realism/s13/REPORT.md`: 11-set table (R6 pass / R15 pass / notes), list of prop dimension changes (old → new), what R15 interactions are supported.

## Gate

- 11/11 set sheets with R6 + R15 both visible, grounded, non-clipping, correct scale relative to props (doors, counters, bench, bike).
- `pokhara_ambience` hero interactions proven: R6 + R15 beside Bullet; bench sit for both on `pokhara_bench`; boat/boatman check on rowboat.
- No changes to cast art files; old-look render of a non-Pokhara set still pixel-identical (no engine-wide default change).
- Any prop dimension changes re-verified in their own section's hero still (no regression).

## Risks

- R15 rig proportions may need per-seat pose work (knee bend); if the engine lacks an R15 sit move, fall back to a static blocky seated R15 pose mesh for hero props and state the limit clearly.
- Changing prop heights after S06/S08 means re-running those gates — keep changes minimal and local (params).

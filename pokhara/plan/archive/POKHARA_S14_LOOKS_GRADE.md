# S14 — Looks & grade: `day_real`, `night_real`, `cine_real`

Status: planned · Depends on: S02 (Blender version check), S10 (plates optional) · Commit: `pokhara realism S14: day_real + night_real looks + cine_real grade`
Proofs: `proofs/realism/s14/` · Files: `bounce/render/sets.py` (`LOOKS` additions only), optional new HDRIs in `assets/skies/`, `bounce/tools/grade.py` (`cine_real` only), `bounce/clips/pokhara_ambience/make.py` (use `cine_real`)

## Goal

Every set's natural time of day rendered with the same realistic-cinematic quality: `dusk_real` (done), `day_real` for the five day sets (maidan, pagoda, seti, stall, village), `night_real` where night layers exist (rooftop, bench, city, lakeside, ambience night plates 42), plus a filmic `cine_real` grade that replaces `vivid` for the new work. Old looks/grades untouched.

## Current state

- `LOOKS["dusk_real"]` exists (commit `b68a1c7`): copy of `dusk` + AgX Punchy, EEVEE Next rt, HDRI sky (`kloofendal_48d_partly_cloudy_puresky_2k.hdr`) with camera-ray sky preserved, `emit_gain=1.6`, sun 6° `#ffb36e`.
- Old `day` / `night` looks exist; `STYLE_PRESETS["cinematic_real"]` exists.
- `pokhara_ambience/make.py` still grades with `vivid`; `grade.py` has `vivid` only (for our purposes).

## Do

1. **Probe Blender** for look enum items again if needed (S1 already knows AgX looks); reuse the `dusk_real` key set (`view`, `agx_look`, `rt`, `sky_hdri`, `sky_strength`, `exposure`, `emit_gain`).
2. **`LOOKS["day_real"]`** (copy of `day` + overrides):
   - sun: elevation ~45–55°, azimuth per existing day sets (check how `day` sets sun/shadows), warm-white `#fff4e0`, moderate intensity.
   - HDRI: day sky, CC0 Poly Haven (e.g. `kloofendal_48d_partly_cloudy` or a clearer high-sun sky) 2K; camera rays keep the painted/plate sky.
   - AgX + rt on; exposure tuned so whites don't clip, shadows stay soft; sky colours matched to `44_peak_day_9x16.jpg` / `05_peak_day.jpg` if available (sampled horizon colours).
   - verify on `pokhara_maidan` and `pokhara_pagoda` (one frame each, `--look day_real --style cinematic_real`).
3. **`LOOKS["night_real"]`** (copy of `night` + overrides):
   - low blue ambient/HDRI (night sky or dark blue world), moon light colour cool `#8fa6d8`, low intensity; let emissive windows/lamps (`winlit`, lamps, jetty bulb) carry the warmth via `emit_gain` (tune 1.4–2.0) + bloom threshold.
   - AgX + rt on; test on `pokhara_bench` night + `pokhara_rooftop` night + plate `42` if generated.
   - Check no crush to pure black: foreground silhouettes still read.
4. **Optional `morning_real`:** only if a set/plate really needs it (43); skip otherwise (document).
5. **`grade.py` add `"cine_real"`** (leave `vivid` untouched):
   - starting point: clarity 0.16–0.20, contrast 0.10–0.14, black lift/black point 0.006, gamma 0.98, vibrance 0.22–0.30, saturation 1.02–1.05; warm highlights / cool shadows split if supported.
   - tune on preview-res stills of shots 1/3/5/6 (dusk), plus one day still; produce A/B strip `vivid` vs `cine_real`.
   - `pokhara_ambience/make.py`: switch clip grade from `vivid` to `cine_real` (only for this clip); docs.
6. **Old-path check:** `--look dusk --style cinematic_warm` + `vivid` still pixel-identical on a spot-check frame (diff 0); old `day`/`night` unchanged.
7. Proofs: A/B sheets for day_real (maidan, pagoda), night_real (bench night, rooftop night), dusk_real recheck, grade A/B (vivid vs cine_real) on shot 1/3/5/6.

## Gate

- Day looks natural/cinematic (not flat toy colours): blue-warm sky, readable shadows, materials visible, no clipped white buildings; night reads as night with warm lamps/windows glowing and readable silhouettes.
- `cine_real` improves contrast/richness without crushing shadows or oversaturating; `vivid` untouched (diff on same source images = 0 when using `vivid`).
- Old `dusk` spot-check diff 0; old `day`/`night` code paths unchanged (new keys only in new look dicts).
- Timing delta ≤ +15 % vs S00 on the tested day/night frames (rt on).

## Risks

- HDRI availability/licensing: use Poly Haven CC0 2K files, record in `assets/skies/README.md`.
- AgX day scenes can look desaturated → balance with look contrast/exposure, not by raising saturation in the grade beyond natural.
- Night emissive intensities from the old night look may blow out under AgX → tune `emit_gain` per look, keep shared material helpers untouched.

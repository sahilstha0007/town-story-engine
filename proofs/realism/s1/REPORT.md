# S1 gate - light & render foundation

Look: `LOOKS["dusk_real"]` (sets.py) + `STYLE_PRESETS["cinematic_real"]`; clip make.py passes
`--look dusk_real --style cinematic_real`. All stills 540x960, 8 samples, `--quality preview`, graded with `vivid`
(the same grade make.py applies). Old presets (`dusk`, `cinematic_warm`, `vivid`, `settings.json`) untouched.

## A/B triple (old baseline vs S1 look, vivid-graded)

![S1 A/B sheet](ab_sheet.jpg)

Stills: `s1_old.jpg` / `s1_new.jpg`, `s3_old.jpg` / `s3_new.jpg`, `s5_old.jpg` / `s5_new.jpg`.

## Frame time (single-frame probe, wall-clock incl. bake; 540x960 / 8 spp)

| shot | baseline ms | S1 ms | ratio | gate (<= 3x) |
|---|---|---|---|---|
| shot 1 (wide vista, f12) | 47040 | 35461 | 0.75x | pass |
| shot 3 (house row, f20) | 46482 | 43877 | 0.94x | pass |
| shot 5 (Bullet hero, f82) | 40265 | 44296 | 1.10x | pass |

All three runs sequential, same WSL Debian, EEVEE Next software rasteriser. S1 enables `use_raytracing=True`,
`shadow_resolution_scale=1.0`, `gi_diffuse_bounces=1`, `shadow_ray_count=2`, `shadow_step_count=6`,
`ray_tracing_options.resolution_scale="2"`.

## Luma / saturation measurements

| shot | frame set | luma mean | p5 | p50 | p95 | p99 | sat |
|---|---|---|---|---|---|---|---|
| s1 | baseline raw | 0.362 | 0.098 | 0.306 | 0.696 | 0.868 | 0.369 |
| s1 | baseline vivid | 0.364 | 0.074 | 0.298 | 0.714 | 0.906 | 0.522 |
| s1 | dusk_real raw | 0.381 | 0.100 | 0.366 | 0.643 | 0.704 | 0.325 |
| s1 | dusk_real vivid | 0.392 | 0.078 | 0.367 | 0.711 | 0.796 | 0.441 |
| s3 | baseline raw | 0.431 | 0.125 | 0.432 | 0.789 | 0.844 | 0.364 |
| s3 | baseline vivid | 0.438 | 0.099 | 0.445 | 0.795 | 0.859 | 0.520 |
| s3 | dusk_real raw | 0.485 | 0.136 | 0.538 | 0.654 | 0.679 | 0.348 |
| s3 | dusk_real vivid | 0.509 | 0.110 | 0.577 | 0.703 | 0.731 | 0.451 |
| s5 | baseline raw | 0.269 | 0.023 | 0.263 | 0.557 | 0.831 | 0.387 |
| s5 | baseline vivid | 0.264 | 0.008 | 0.251 | 0.619 | 0.878 | 0.554 |
| s5 | dusk_real raw | 0.373 | 0.019 | 0.354 | 0.660 | 0.762 | 0.270 |
| s5 | dusk_real vivid | 0.386 | 0.003 | 0.355 | 0.722 | 0.847 | 0.371 |

## Sky / backdrop hue (top band mean)

| shot | baseline vivid | S1 vivid |
|---|---|---|
| s1 | #e28d8a (top 4%) -> #eb9477 (top 4-12%) | #be8580 (top 4%) -> #c98872 (top 4-12%) |
| s3 | #da966e (top 4%) -> #f2a661 (top 4-12%) | #c6886b (top 4%) -> #dc9163 (top 4-12%) |
| s5 | #be835a (top 4%) -> #905d62 (top 4-12%) | #b17459 (top 4%) -> #83585d (top 4-12%) |

Backdrop plate (shot 1, Flow `01_peak_dusk.jpg`) stays saturated in S1: see `s1_new.jpg` vs `s1_old.jpg`; the
top band is the plate's mauve-blue (not grey) and the plate's warm horizon band survives AgX.

## Old look spot-check

Two renders of shot 1 frame 12 with `--look dusk --style cinematic_warm`: (a) true pre-S1 copies of
`sets.py` / `blender_render.py` / `make.py` (S1 edits reversed), (b) current files.

- true pre-S1 vs current: max abs pixel diff = 0, mean = 0.0, differing pixels = 0 (identical)
- repeat current run: max abs pixel diff = 0 (deterministic)

(Separately, renderer default path without `--look/--style` also renders identically; `dusk_real` is opt-in only.)

## What changed (opt-in)

- `bounce/render/sets.py`: `LOOKS["dusk_real"]` (explicit dict, `name="dusk"` alias so setlib look-name checks still fire),
  `STYLE_PRESETS["cinematic_real"]`, `look_for` honours `LOOKS[base]["name"]`, `EMIT_GAIN` multiplied into
  `mat()`/`emit_mat()` emission, `sky()` optional HDRI (camera rays keep painted sky; lighting/diffuse/glossy rays get
  `assets/skies/kloofendal_48d_partly_cloudy_puresky_2k.hdr` via `sky_hdri`, `sky_hdri_strength`, `sky_hdri_rot`,
  `sky_hdri_tint`).
- `bounce/render/blender_render.py`: look keys `view`/`agx_look` -> view transform + look, `rt`/`rt_resolution` ->
  EEVEE Next raytracing; AgX path (`view != Standard`) skips the display-space compositor exposure/grade block
  (Bloom -> linear saturation -> Composite) and applies `exposure` on `scene.view_settings.exposure`; sets
  `sets.EMIT_GAIN` from `emit_gain`.
- `bounce/clips/pokhara_ambience/make.py`: passes `--look dusk_real --style cinematic_real` to each segment.
- `assets/skies/kloofendal_48d_partly_cloudy_puresky_2k.hdr` (CC0, Poly Haven; see `assets/skies/README.md`).

## Raw vs graded note

Raw S1 stills are ungraded output of the renderer; `vivid` is still applied by make.py in S1 (swapped for `cine_real`
at S8). A/B stills above are vivid-graded like the S0 baseline clip.

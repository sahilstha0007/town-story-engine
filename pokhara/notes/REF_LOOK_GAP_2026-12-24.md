# Reference look gap — sky, moon, ambience (ref video vs bench render)

_24 Dec 2026 (status updated 25 Dec) · Source: `Downloads\Saanjh parepachhi sabai ghar farkinchhan... ma chahi yahi bench ma basera uslai parkhinchhu.mp4` (2:34, 1080×1920, 30 fps) vs `proofs/engine-town/benchMeadow2Night_f3.png` + `benchMeadow2Dusk_f3.png`. Frames read with the `watch` skill (local engine, 38 frames); numbers sampled with PIL from full-res frames at t=4, 6, 13, 17, 21, 29, 102, 106, 131, 138, 149 s._

**Status (25 Dec): fix list applied and accepted by user.** `no_haze` on
`pic_mat`/`backdrop_mat`/custom backdrops, night plate graded to
`strength=0.70, tint=(0.80,0.97,1.20)`, dusk sky re-graded via
`backdrop_mat(sky_key=(0.16,0.36), sky_tint=...)`, bigger cool moon with
baked halo (`flow/02b_moon_halo.png`), paragliders gated to `day`, tiny
night junkiri + shore lights + dusk motes, haze retuned per look. Measured
after: night sky `#00082d`–`#01153f`, moon `#cae2f0` 18.3 %W (ref 19.6–20.9),
dusk top `#627a95`, horizon `#eda97f`. Proofs:
`proofs/engine-town/benchNightRefPass1_f3.png`,
`benchDuskRefPass1_f3.png`. The "Ours now" column below is the
before-state, kept for the record. Pagoda's leftover day-look moon card was
gated to dusk/night on 25 Dec (house pass).

## Measured differences

| Area | Reference (measured) | Ours now | Gap |
|---|---|---|---|
| Night sky top | `#040e20`–`#061228`, lum 0.05–0.07, sat 0.84–0.87, hue 219 | `#3e4f6a`–`#415470`, lum 0.30–0.32, sat 0.42 | **5–6× too bright**, half the saturation → grey-blue instead of deep navy |
| Milky Way contrast | band `#1d385c` lum 0.207 vs sky top 0.068 = **3.0×** | band lum 0.39 vs top 0.32 = **1.23×** | Milky Way barely separates from the sky |
| Night moon | disc **19.6–20.9 %W** (212–232 px), centre 80 %W / 22–27 %H, cool blue-white `#bed0de`–`#c2d3e2`, halo ≈3× dark sky out to ~3R | disc **9.6–10 %W** (52 px), centre 22 %W / 12 %H, warm cream `#dacbc6`, halo flat (~1.2× sky) | **half the size**, wrong side/top, warm instead of cool, **no glow** |
| Night mountain snow | `#506d91`, lum 0.41, sat 0.48 (cool blue steel) | `#a3b2c0`, lum 0.69, sat 0.17 | +68 % brighter, 1/3 the saturation → milky white wash |
| Night grass | `#203921`–`#274e22`, lum 0.20–0.26, sat 0.56 | `#252d25`, lum 0.17, sat 0.33 | grey-green, needs saturated moonlit green |
| Dusk sky top | teal-blue `#366078`–`#527082` (hue 203, lum 0.35–0.42) → mauve → peach `#ebcbbb` near horizon | rose-pink `#b1858c` (hue 350, lum 0.56–0.58) | **wrong hue** (no blue top at all — plate `01_peak_dusk.jpg` top is mauve `#756c84`), 1.5× brighter |
| Dusk snow | `#d2ada0`, lum 0.70 (warm alpenglow) | `#af8073`, lum 0.54 | 25 % too dim / muddy |
| Dusk grass | `#4d502c`–`#485314`, lum 0.30, sat 0.51–0.78 | `#362c25`, lum 0.18, sat 0.35 | ~40 % too dark, pink-grey |
| Moon at dusk | golden-dusk frames (t=4, 6, 2:18, 2:29) show **no moon**; only the violet bus scene (t=1:46) has one, 18 %W, cool white | moon visible top-left in golden dusk | extra moon where ref has none |
| Sky clutter | zero paragliders in any of the 38 frames | 5 paragliders in hero dusk + night frames | at night they read as dark saucers |
| Particles / lights | tiny warm motes drifting in dusk **and** night; night: tiny orange shore lights + lake reflections | junkiri only at night, larger lime-white balls; no dusk motes; no shore lights | ambience is sparse and one-note |

## Causes in the engine (grounded in code)

1. **Haze is hitting the picture cards.** `sets.apply_haze()` mixes every material without `m["no_haze"]`. `pic_mat()` (used for `pok_moonpic` and picture planes) and the bench's custom `pok_backdrop` material never set `no_haze`, so at night `#7e93b0` at max 0.30 blends ~21–25 % into the **backdrop plate and the moon** at ~90 m. That alone lifts the night sky from plate `#0e1f39` (lum 0.11) to rendered 0.30 and flattens the Milky Way and halo.
2. **Night plate is bright/low-contrast to begin with**: `06_peak_night.jpg` top is `#0e1f39` (lum 0.114, 2.2× ref) with only 1.5× top→band contrast (ref 3×). Backdrop emission is 1.15 in `pokhara_bench.py`.
3. **Moon geometry**: `pic_disc("pok_moon", (-12, 72, 44), 2.36, pic_mat("pok_moonpic", "flow/02_moon.png", 1.6))` — radius gives 9.6 %W; `02_moon.png` itself is warm cream (`#d7c6b9`); `pic_mat` has no glow/backdrop halo disc; night bloom threshold (0.9) is above the moon's halo level.
4. **Dusk plate**: `01_peak_dusk.jpg` has a mauve top (`#756c84`, sat 0.19) — the reference's blue→peach gradient is not in the plate, and the warm dusk grade pushes the render further pink.

## Fix list (biggest payoff first, not applied yet)

1. Exclude backdrop plates + picture cards from haze (`no_haze = True` in `pic_mat`, and on `pok_backdrop`); keep lake/valley fog only on geometry (or drop night haze to ≤0.10 with a dark colour). Restores navy sky, MW contrast, moon/glow colour and crisp snow.
2. Night plate: darken/graded emission to target top ≈ `#06112a` (about ×0.35–0.45 of the plate) + sat/contrast boost, or regenerate `06_peak_night.jpg` darker with a stronger Milky Way.
3. Moon: radius 2.36 → ~4.7 m (pagoda 1.83 → 3.7), cool tint (`#dfe8ff` multiply / cool-graded moon texture), add soft additive halo disc behind it (~2.5–3R) or raise moon emission so night bloom catches it. Move to upper-right (~80 %W, 24 %H) only if the backdrop/camera framing also shifts — our peak currently sits right where the ref's moon is.
4. Dusk: blue-teal top third → peach horizon (new plate or top-sky tint in backdrop material); brighten snow and grass, cut the pink cast.
5. Ambience: hide paragliders at night; add subtle warm dusk motes; shrink/dim junkiri toward tiny specks; add warm shore lights + lake reflections at night; lift night grass saturation.

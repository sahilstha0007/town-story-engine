# R3 — Viewer baseline, materials, water/sky parity, a11y, export drift

Gate 1 read-only lane (2026-12-30), commit HEAD `6104525` (includes `925e4a1` water/sky and `66b0577` lake rect). Scope: `pokhara/viewer` only; no product/docs edits, no installs, no push. Method: source read (`main.js` 850, `sky.js` 430, `water.js` 144, `terrain.js` 152, `kits.js` 140, `index.html` 93 = 1,809 lines), clean `npm run build`, GLB/manifest binary inspection, and Playwright CR 1260 headless Chromium (ANGLE SwiftShader/WASM) on the built `preview` at 1440x900 and 390x844 dpr2. Viewer is a companion, not a 1:1 render.

## 1. Measured baseline

| Evidence (2026-12-30) | Observation | Confidence / limit |
|---|---|---|
| `npm run build` | OK 664 ms; `dist/` 16.94 MB / 32 files; `index-Dvqy4TTR.js` 4,256,779 B (gzip 1,128.09 kB, 72% of transfer), `index.html` 4,010 B; Vite chunk-size warning. | High. `dist/` is gitignored and was rebuilt clean. |
| `public/` scan | 24 GLBs = 12,518,360 B (23 kit GLBs 10,434,208 B + `himalaya.glb` 2,084,152 B), `manifest.json` 24,769 B, textures 52 KB total (heightmap 34,531 B, splat 652 B, terrain.json 518 B), `town.json` 99,656 B. | High. |
| Live page load (desktop) | Ready in 1.2 s (DCL 386 ms, boot ~1.9 s; reload 1.05 s). Runtime transfer 13,690,321 B (JS encoded 1,118,195 B). | High for local SwiftShader; network/caching not measured. |
| Steady `renderer.info` (desktop) | 43 calls, 469,138 tris, 4 textures, 40 geometries, 22 programs, pixelRatio 1, mode `glb`, kits 23, heightfield true, 210 houses / 220 hill houses / 176 trees / 655 instances. First frame 69 calls / 734,521 tris (includes shadow map). Shadow 2048 `autoUpdate=false`; re-render adds +26 calls / +265,383 tris. | High static count. SwiftShader fps 1–2.1 is CPU raster, NOT representative of a real GPU. |
| TOD stats | morning 69 calls / 734,521 tris; dusk 43 / 469,138; night 70 / 734,521 and 41 geometries (stars only at night). | High. |
| `main.js` structure | Single scene, no post-processing: sky dome, Himalaya GLB, terrain splat, water quad, instanced boxes/flags/kits, hero `THREE.LOD`s, Jolt (`jolt-physics` WASM, `mMaxWorkerThreads=2`, 2-layer filter, static boxes + 256x256 `HeightFieldShapeSettings`, `CharacterVirtual` capsule). `kitMaterial` = one shared `MeshStandardMaterial({vertexColors:true, roughness:0.87, metalness:0.02})`. | High. |
| Jolt timing probe | `jolt.Step(1/60,1)` 0.0008–0.003 ms/call (500-call loop); memory/init cost not captured. | Low signal (timer/WASM resolution); treat as low CPU, not a benchmark. Not a real-GPU frame test. |
| Phone 390x844 dpr2, touch/iPhone UA | Ready 0.8 s; 43 / 469,138; pixelRatio 2 (cap `min(dpr,2)`), so backing buffer ~780x1688 inferred. fps 4.6 SwiftShader. Joystick drag moved pos [0,0.2,-9] -> [-0.3,0.2,-9.1], `#joy` shown. HUD/preset/stats rects do not overlap ([14,12,199x395], [24,254,179x145], [238,8,144x46]). | High for DOM/state; fps/backing-buffer inference; real phone untested. |
| Console (all runs) | Only warnings: `KHR_parallel_shader_compile extension not supported`, `PCFSoftShadowMap has been removed. Using PCFShadowMap instead.`; info `[pokhara] draw calls ...`; no pageerror/requestfailed. GLB fallback path exists but was not exercised. | High. |
| Presets (hardcoded, keys 5–0/-) | 7: aarati, tal_barahi, harley, bazaar, hill, pame, shanti. Measured pos/calls: aarati [16,0.2,-8.7] 69; harley [-63,0,5.2] 45; bazaar [-55,0,46] 73; hill (71,15.9,199) 44; pame free [-1300,30,430] 30; shanti free [-340,165,760] 30. `pame`/`shanti` contain no built geometry (T30/T31 open). In `freeCam`, `applyLook()` returns early until WASD/Arrow/Space clears it; looking around is dead in free presets and clearing snaps to the player. | High code + screenshot; 900 ms waits unreliable at 1 fps. |

## 2. Flat-colour GLB material reality vs options

| Evidence (2026-12-30) | Observation | What it changes |
|---|---|---|
| GLB chunk scan (`models/*.glb`) | All 23 kit GLBs: 2 nodes `<kit>_LOD0`/`_LOD1`, attributes only `NORMAL/POSITION/TEXCOORD_0` (no `COLOR_0`), 0 images/textures, solid Principled materials `eb_*` (baseColorFactor/roughness/metallic, some emissive incl. `KHR_materials_emissive_strength` 3 and `winlit`). Kit tris LOD0 146,132 / LOD1 42,815. `himalaya.glb`: 5 meshes, 74,319 tris, attrs `COLOR_0/1/2`, 2 materials; manifest says palette is `COLOR_0` but real palette is `COLOR_1/2` (stale manifest; `sky.js` has `bakedColor()` workaround). | True flat-colour kits, not just “flat-looking”. |
| `kits.js` merge | Bakes only `material.color` into vertex colour; drops roughness, metalness, emissive and UVs; one `MeshStandardMaterial` for every kit. No `scene.environment`/PMREM, so metalness is mostly inert; no post. | Lit windows, lamps, gold/chrome and varied roughness are lost, worst at night/dusk. |
| Size breakdown | `harley_touring` 2.82 MB / 47,612 tris / 26 mats — ZERO placements in `town.json` (only one `harley` spot), yet loaded at boot via manifest loop. `harley` 2.70 MB / 45,738 tris; `tal_barahi` 2.52 MB / 32,414; `himalaya` 2.08 MB / 74,319. Top 4 = 10,124,136 B = 80.9% of all GLBs. `TEXCOORD_0` = 2,358,984 B = 18.8% of GLBs (2.24 MB in kits), unused after merge. | Payload is concentrated and partly dead weight; UV data is pure cost today. |
| Options | (a) Export per-vertex colour (material color, RGBA8) into `COLOR_0`; drop unused UVs on kits: frees ~2.24 MB UV, adds 4 B/vert (est. <0.6 MB total for kits, unmeasured vertex sum) -> net win, zero runtime cost. (b) Procedural/triplanar tint shader + emissive flag attribute: ~0 payload, recovers material identity at low/medium quality; cannot recover exact textures. (c) Baked texture atlas: adds MBs of image data and texture memory, contradicts mobile budget except for hero `tal_barahi`/`harley`; not recommended as baseline. | Recommend (a)+(b) now; (c) desktop-only hero later if ever. |

## 3. Water / sky parity after `925e4a1` and `66b0577`

| Evidence (2026-12-30) | Observation | What it changes |
|---|---|---|
| `water.js`, `sky.js`, `git show --stat 925e4a1` | No `Reflector`, env map, PMREM or SSR. Water is one analytic `ShaderMaterial` quad sized from `townplan.LAKE` (x -9000..9000, y -2800..-12; commit `66b0577`): 3-scale sine + fbm, Fresnel `pow(1-ndv,4)`, analytic sky gradient (horizon -> zenith + 20% fbm cloud mottle + 42% inverted fake-ridge band), sun spec/glint, shore foam, TOD fog mix, alpha 0.90–0.985, transparent, `depthWrite:false`, `renderOrder 5`, `uTime = t % 600`. `925e4a1` added multi-scale water, cumulus/Milky Way/mist sky, `him_range` rock mapping, teleport presets, stats HUD. | Visual reflection is synthetic/art-directed. Parity with the film is approximate; real object/mountain reflections and silhouettes are absent. |
| Terrain/fog | Fog near/far: morning 20/2300, day 20/2400, dusk 15/2200, night 10/1600, but sky dome radius 2500 and Himalaya 4–23 km (scale 0.62) uses its own haze blend to horizon air because scene fog is too short. | Acceptance should be judged per TOD against stills, not assumed from shared palettes. |
| Blender source (`pokhara_town.py`, `sets.py:lake_mat`) | `_sky_world` uses 360° procedural gradient palettes per TOD; `lake_mat` gives deep/shallow + wind/fine bump, and `_lake_reflection()` is a fake emission-gradient sky/mist reflection with noise streaks (3D path only). No planar reflection there either. TRUTH 2026-12-30 says Gate 0 Blender lake still reads flat beige. | Blender and viewer share TOD palette names but different shading stacks; matching requires side-by-side stills, not code parity. |
| Mobile cost + wakes/diya | Analytic water is cheap ALU but a full-lake transparent overdraw at dpr2 (~780x1688) is fill-rate heavy; unmeasured on real GPU. No wakes, no diya glows/particles or flicker in viewer (`town.json` has 1 `tal_barahi`, 9 rowboats; no diya set). Feasible cheaply as additive point sprites/instanced quads from `town.json` anchors + 2–3 water shader uniforms; not implemented. | Keep analytic reflection for mobile; a desktop-only static PMREM sky cubemap is the cheapest “more real” upgrade. Add wake/diya only after anchors exist in `town.json`. |

## 4. Accessibility, controls, HUD, README consistency

| Evidence (2026-12-30) | Observation | What it changes |
|---|---|---|
| Tab/keyboard probe | Tab cycles 13 buttons (4 TOD, Sound, 7 presets, JUMP) and never reaches canvas (`canvas.tabIndex=-1`, no tabindex attr); explicit keys 1–4 TOD, WASD/Arrows walk (not look), Space jump, R reset, P stats; mouse-look needs click/pointer lock. W 800 ms moved [0,0.17,9] -> [-0.13,0.17,9.28] (frame-limited). | Keyboard-only user can never look around or focus the view; arrows double as walking, not camera. |
| Focus / semantics | No `:focus-visible` CSS (native 1px outline only); status div not `aria-live`, hides after 7 s, no progress bar, errors only status text + `window.__pkError`; no retry/fallback message path tested. Stats HUD 11 px (9 px <=520 px), toggled only by P (no touch button). Viewport `maximum-scale=1,user-scalable=no` + `touch-action:none` block pinch zoom. | Basic WCAG gaps: zoom blocked, small text, status invisible to AT. |
| Phone first paint | `body.touch` false until first pointerdown, so initial phone HUD shows keyboard help (“WASD move…”, “Click the view…”); touch copy only after first tap. | First-run mobile guidance is wrong by default. |
| Sound | Default off (`aria-pressed=false`); Enter/click starts context (`running`, label `Sound: on`); off label flips but context stays `running` (master gain to 0). `playHarley()` schedules synth loop at +2 s then every 15 s; `HARLEY_PASSES=[]`, film has parked bike (T17). README still claims “occasional motorbike pass”. | Audio cue contradicts film; README > code > film are inconsistent. |
| Reduced motion | Context `prefers-reduced-motion: reduce` matches true, yet water `uTime` advanced 0.05 -> 0.1667 over 1.2 s; no reduced-motion branch anywhere (water, clouds, mist, stars all time-animated). | Simple CSS/JS flag can freeze/slow animation and skip mist/stars drift. |
| README (`viewer/README.md`) | Says “23 GLB kits” but there are 24 GLBs (23 kits + `himalaya.glb`); omits presets (5–0/-), stats HUD (P), cumulus/Milky Way/mist, analytic reflection, free-cam look lockout, and missing pame/shanti geometry. | Docs understate features and hide known gaps. |

## 5. Export drift: `town.json` / GLBs vs Blender source

| Evidence (2026-12-30) | Observation | What it changes |
|---|---|---|
| `export_town_web.py`, `townplan.py`, `pokhara_town.py` | `town.json` 99,656 B: ground 11, boxes 210, houses 210, hill_houses 220, trees 176, lamps 26, boats 9, stalls 6, chautari 3, arches 2, kiosks 1, bus 1, landmarks 1, hill_path_points 12, templates 6, start [0,-9,0.08] yaw -0.4354; `meta.generator = bounce/tools/export_town_web.py`. Web exporter duplicates boat/stall/lamp/tree placement constants from `pokhara_town.py` (“same spots”). Blender has coloured boats (`rowboat_red` -16.5,-62,38; `rowboat_man` -49,-76,-24; `rowboat_blue` -15,-86,62; animated glider) and inline lamps/bollards; web maps all 9 boats to one `rowboat` kit with tints, `lamp_post` -> `lantern_bollard`, `tea_stall` -> `street_cart`, `hill_c/d/e` substitutes. | Placement/palette drift is structural: two sources of truth. Visual parity cannot be assumed from counts alone. |
| `export_town_glb.py`, manifest | 23 KIT_SPECS, LOD0/LOD1 decimate ratio 0.42; materials flattened to solid colour; Himalaya exported separately from `himalaya.build()+himalaya_hills.build()` (74,319 tris, 4 alpha fog cards skipped); manifest.lod recorded; manifest.himalaya description wrong (`COLOR_0` vs actual `COLOR_1/2`). `harley_touring` in manifest but absent from `town.json`. | Manifest is not validated against the actual GLB payload or layout usage. |
| `.github/workflows/check-pokhara-viewer.yml` | Regenerates `town.json`, asserts hill_houses 220, houses 210, trees 176, harley_spots 1, z err <0.01, tal_barahi landmark, `himalaya.glb` exists; does NOT `git diff --exit-code`, has no browser/Playwright smoke. `tests/test_townplan.py` only. | Drift and runtime regressions can merge green. |
| Cheapest parity check | (1) CI `git diff --exit-code -- public/town.json` after export (no Blender needed); (2) tiny Python test: every `kit` referenced in `town.json` exists in `manifest.json`, flag unreferenced kits (would catch `harley_touring`), assert manifest counts vs GLB tris and `COLOR_1` reality; (3) add one headless Playwright smoke (ready, no pageerror, draw calls/tris snapshot). Full GLB rebuild hash needs Blender -> nightly/optional. | Minutes of CI cost catches placement drift, dead payload, and boot regressions. |

## Proposed viewer budget (PROPOSED targets, NOT measured requirements)

| Metric | Current (measured 2026-12-30 unless noted) | Proposed mobile | Proposed desktop |
|---|---|---|---|
| First-load transfer | 13.69 MB local (JS 4.26 MB raw / 1.12 MB gzip; GLBs 12.52 MB) | <=4 MB | <=8 MB |
| JS (gzip) | 1,118 kB (one chunk) | <=1.5 MB | <=2 MB |
| GLB payload | 12.52 MB (top 4 = 10.12 MB; unused `harley_touring` 2.82 MB) | <=2 MB | <=4 MB |
| Draw calls | 43 steady / 69 shadow frame | <=60 | <=60 |
| Triangles | 469k steady / 734k shadow frame | <=350k | <=700k |
| pixelRatio cap | 2 on phone (dpr2); 1 desktop | <=1.5 | <=2 |
| Shadow map | 2048 | 1024 | 2048 |
| First frame ready | 0.8 s phone / 1.2 s desktop (SwiftShader local) | <=2 s | <=2 s |
| FPS (real GPU) | UNMEASURED (SwiftShader 1–2 desktop, 4.6 phone) | >=30 | >=60 |

## Ranked recommendations (max 5)

1. **Cut GLB payload first**: remove unused `harley_touring` (-2.82 MB), drop unused kit `TEXCOORD_0` (-2.24 MB), export RGBA8 `COLOR_0`, lazy/opt-in LOD1 or meshopt/gzip. Biggest win per hour; no visual loss.
2. **Replace flat material with vertex colour + cheap procedural/tint layer**: preserve emissive/tint tags (window glow, lamp gold) via a small attribute/flag understood by `kitMaterial`; skip texture atlases except possibly hero `tal_barahi` (desktop tier). Fixes night/dusk flatness at ~0 payload.
3. **Keep analytic water/sky; add only cheap parity**: no planar Reflector on mobile; optional desktop static PMREM sky; add wake/diya as additive instanced sprites once `town.json` anchors exist; gate dpr 1.5 on phones; honour `prefers-reduced-motion`.
4. **Close a11y/control glitches**: focusable canvas + visible focus, non-zoom-blocking viewport, coarse-pointer touch HUD from first paint, aria-live status + touch stats toggle, Enter-to-toggle semantics, and replace `playHarley()` synth pass-by with a parked-bike idle/none; update README to real features/presets/limits.
5. **Add parity CI**: `git diff --exit-code` on regenerated `town.json`, manifest<->layout kit cross-check + unreferenced-kit flag + GLB truth check, and a headless Playwright boot smoke; GLB rebuild hash optional nightly.

## Confidence and unverified

- **High**: file sizes, GLB structure/material/attribute data, draw-call/triangle/texture/program counts, code paths, DOM/keyboard/touch state, CI content, README drift — from direct inspection and live instrumented runs on 2026-12-30.
- **Medium**: screenshots/visual quality vs Blender (viewed desktop day/morning/dusk/night, 7 presets, phone initial/touch; no side-by-side stills), mobile fill-rate estimate, vertex-colour byte estimate.
- **Unverified / limits**: real mobile/desktop GPU fps and thermal/battery (SwiftShader is not a GPU); Safari/iOS WebGL2/Jolt behavior; network latency/compression (preview serves uncompressed; no CDN test); Jolt init memory and real `CharacterVirtual` update (our ExtendedUpdate probe passed a wrong argument list and threw — not a viewer bug); backing-buffer size inferred; screen-reader behavior not tested; `git` HEAD/remote untouched; `dist/` rebuilt only.

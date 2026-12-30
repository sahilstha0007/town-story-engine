# Pokhara Town walkthrough (Three.js + Jolt physics)

A small browser version of the town. Three.js draws the houses, trees, lake, Tal Barahi and the
Himalaya sky. Jolt Physics (`jolt-physics` WASM) walks a capsule character around with real
collisions: a terrain heightfield, house boxes, kerbs, stairs, and jumping. One sun casts shadows.
It is separate from the Blender video pipeline.

## Run it

```bash
cd pokhara/viewer
python3 ../../bounce/tools/export_town_web.py   # writes public/town.json from bounce/render/townplan.py
npm install                                      # first time only
npm run dev                                      # open http://127.0.0.1:5173
```

To make a static build: `npm run build`, then `npm run preview` (or put `dist/` on any web server).
Everything the page needs (models, heightmap, sky photos, `town.json`) lives in `public/`; no
network requests leave the page.

The GLB house/prop kits and the terrain images are already in `public/` (committed). To rebuild
them from Blender:

```bash
flock /tmp/pokhara_blender.lock blender -b --factory-startup --python-exit-code 1 --python bounce/tools/export_town_glb.py
```

## Controls

- **W A S D** or arrow keys: walk
- **Shift**: run
- **Space**: jump
- **R**: reset to the lake view at the start
- **1–4** or the buttons: morning / day / dusk / night
- **Sound** button: lake breeze + occasional motorbike pass (starts on your click)
- **Click the view**: capture the mouse to look around (Esc lets the mouse go)
- **Touch**: left thumb = walk (joystick), drag elsewhere = look, JUMP button = hop

## Files

- `main.js` — scene assembly, Jolt world + character, input/touch, audio, TOD, stats HUD
- `index.html` — page, HUD, TOD/sound buttons, touch controls
- `src/kits.js` — loads GLB kits, merges per kit, `InstancedMesh` LOD instancer
- `src/terrain.js` — 16-bit heightmap decoder, splat-textured terrain mesh, Jolt heightfield grid
- `src/sky.js` — TOD presets, sky dome + sun glow, curved Himalaya panorama, stars
- `src/water.js` — lake shader (ripples, fresnel, sun glint, shore foam, fog)
- `public/town.json` — generated layout (ground, boxes, houses, hill houses, trees, props, flags…)
- `public/models/` — 23 GLB kits (`*_LOD0.glb`, `*_LOD1.glb`) + `manifest.json`
- `public/textures/` — 16-bit heightmap PNG, RGB splat PNG, `terrain.json`, `sky/` panoramas
- `../../bounce/tools/export_town_web.py` — exports the layout from the same `townplan.py` the Blender set uses
- `../../bounce/tools/export_town_glb.py` — headless Blender exporter for the GLB kits and terrain images

## Limits

- The GLB kits are simplified: flat solid colours per material (no textures), one merged mesh per LOD.
  Some builder materials with procedural textures (newari brick/stone/slate, lit windows, bus livery)
  fall back to a plain tone.
- No LODs for terrain; far mountain is a photo panorama (not 3D geometry).
- Physics is one static world (terrain + boxes) plus one character capsule; nothing dynamic.
- If you walk into the lake you fall and respawn at the start.
- Sound is synthesised with Web Audio (no audio files); automation/headless browsers may not start audio.

# S05 — Bullet: hero motorcycle built in Blender

Status: planned · Depends on: S00 · Commit: `pokhara realism S05: Bullet v2 hero motorcycle`
Proofs: `proofs/realism/s05/` · Files: `bounce/render/proplib.py` (`_bullet` + helpers), `bounce/render/setlib/pokhara_ambience.py` (colours/placement/hero glow)

## Goal

The Royal Enfield Bullet reads as a real classic motorcycle at 1080p in the hero shot (shot 5) and in motion (shots 4, 7), with correct scale for the R6 and R15 riders. Built procedurally in Blender (bpy/bmesh) inside `proplib.py` — no external model downloads.

## Current state

`_bullet(k, body, stripe="#c9a13a", rider=False)` at `proplib.py` ~717: torus tyres + chrome rims, 6 box "spokes" per wheel crossed at 30° steps, boxes for fenders/tank/seat/engine, 5 stacked boxes as cooling fins, cylinder exhaust, box headlamp. Variants: `bullet`, `bullet_red`, `bullet_olive`, `bullet_blue` (+ `bullet_rider*` with blocky rider). Footprint ~4.4 long, wheel centres y +1.62 / −1.45, wheel centre z 0.72, front +y.

## Do

### 1. New helpers in `proplib.py`

- `lathe(k, profile, segs, mat, loc=(0,0,0), rot=(0,0,0), smooth=True)` — revolve an `(r, z)` profile into a mesh (tank, hub, lamp shell, muffler body, pots, finials; also usable in S06/S08/S11).
- `tube(k, points, radius, mat, segs=8, caps=True)` — sweep a circle along a polyline (exhaust header, frame tubes, cables, handlebars, fork lowers, grab rail).
- `spoke_wheel(k, center, r_tyre=0.60, r_rim=0.45, n=32, ...)` — tyre (torus, slightly flattened), rim, hub with flanges, brake drum, **32 laced spokes** (thin cylinders from hub flange to rim in alternating cross pattern, radius ~0.008–0.010 so they survive the 540×960 preview and read at 1080p).
- `box_round` / `loft_sections` if needed for the tank and fenders (fender = curved arc strip with thickness + rolled edge, front ~100–110°, rear ~125–140°).

### 2. Bullet v2 geometry (keep origin, front +y, same overall size & wheel positions so paths/riders line up)

- **Wheels:** tyre, rim, laced spokes, hub, front brake drum, rear sprocket + chain; valve stem.
- **Fenders:** curved glossy arcs hugging the tyres, rolled edge, stays (thin tubes to hub); rear fender with tail lamp + number plate + grab rail.
- **Tank:** teardrop via lathe/loft with knee indents, gloss paint + clearcoat (Principled coat weight 1.0), optional gold pinstripe band; chrome filler cap.
- **Engine:** finned cylinder barrel (8–10 thin discs), cylinder head + chrome rocker box, crankcase with rounded covers, primary chain case, carburettor + air filter, kick start lever, gear lever, footpegs.
- **Exhaust:** header pipe via `tube()` curving from the head to a cigar muffler (lathe), heat-tint gradient (chrome near head → straw/blue-gold band → chrome tip) using a colour ramp along object Y; exhaust clamp.
- **Frame:** single downtube into double cradle (tubes), swingarm, twin rear shock absorbers with coil springs (stacked tori or helix tube), centre/ side stand (side stand down on parked hero bikes).
- **Saddle:** rounded leather seat + pillion pad (leather brown/dark with subtle bump + piping), springs.
- **Front end:** fork legs (chrome uppers, painted/black lowers), triple clamps, wide handlebar (tube) with grips + levers + mirrors (chrome stem, oval mirror), headlamp shell (lathe) with chrome bezel, glass lens (emissive `#fff0c4` at ~1.0–1.6 for dusk), pilot lamp; speedometer; front indicators (amber emissive); cables (thin tubes).
- **Rear:** tail lamp (red emissive), indicators, number plate ("BA 12 PA 1234" style can be a plain off-white plate — no text needed, or small dark blocks as felt lettering), chain guard.
- **Materials (shared cache, created once):** paint (per variant: gloss black, maroon `#7b1e1c`, olive `#4b5a2b`, blue `#1d3a6b`; metallic 0.15–0.3, rough 0.22–0.3, coat 1.0), chrome (metal 1.0, rough 0.08–0.14), alloy (metal 1.0, rough 0.32), rubber (near black, rough 0.85–0.92), leather (dark brown/black, rough 0.55, bump), heat-tint exhaust, glass/emissives.
- **Play with EEVEE Next rt + HDRI (S1) on chrome:** verify chrome reflects sky/ground; tweak roughness if it looks grey/flat.
- **LOD:** `_bullet(..., detail=2)` hero (default for parked bikes), `detail=1` for moving riders (reduced spokes 16, fewer bolts/cables); join parts per material into a couple of meshes per bike so object count stays sane ×7 bikes. Record tris/objects.

### 3. Riders & placement

- Keep existing `rider=True` blocky R6 rider pose (seat, feet, hands on bars); verify no limb clips through tank/bars after geometry changes; adjust bar/peg/seat positions to fit the rider.
- R15: check parked bike scale beside R15 avatar (S02 harness); if the rider pose is needed, provide `rider="r15"` variant or seated R15 pose using existing anim (decide in S13 if the full set of R15 rider clips exists; S05 gate only needs scale + seat/bar reach check).
- In `pokhara_ambience.py`: parked bikes (hero shot 5 spot kept; colours as in S03), crossing bikes for `RIDERS`. Add subtle headlamp pool of light on the hero bike if it helps (low-intensity point/spot), avoiding overblown bloom.

### 4. Proof stills

- Prop turntable: side, front-3/4, rear-3/4, top-down, close-up of engine/wheel (render via a small temp `bpy` scene script or `bounce/scenes/proptest.py` pattern; dark neutral ground + HDRI/dusk_real lighting, 800×800 or 540×960).
- In-scene A/B of shot 5 (old vs new) at preview res + **one 1080×1920 / 8 spp frame of shot 5** for the 1080p legibility check (single frame, ~2–4 min).
- In-motion check of shot 4 (Bullet crossing road) and shot 7.
- Scale sheet: bike next to R6 and R15 avatars.

## Gate

- At the 1080p hero frame the bike reads as a real classic motorcycle: spoked wheels, curved tank/fenders, finned engine, chrome exhaust, gloss paint highlights, leather seat; no floating parts or z-fighting; sits on the ground (tyre contact + contact shadow).
- Shot 5 A/B clearly replaces the blocky bike; rider alignment holds for the moving variants (shots 4/7).
- R6 scale correct; R15 next to it reads right; no clipping.
- Object/triangle count recorded; preview frame time ≤ **+15 %** vs S00 (use LOD for moving bikes if needed).
- No edits to other props' behaviour; `rider_test`-type checks still pass (if such a check exists in the repo).

## Risks

- Many small objects per bike × 7 bikes → object count explosion; mitigate by joining by material and LOD.
- Chrome with no HDRI reflections reads flat grey; verify under `dusk_real` (HDRI + rt) and add roughness variation if needed.
- Spokes thinner than ~2 px vanish or alias → thickness 0.008–0.012 and 16–32 count; check at preview and 1080p.

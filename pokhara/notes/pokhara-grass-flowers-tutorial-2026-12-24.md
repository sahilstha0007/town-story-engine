# How the Pokhara grass and flowers were built

Date: 2026-12-24
Source: `C:\Users\gauta\AppData\Local\Temp\opencode\pokhara\` (`pk_env.py`, `pk_flowers.py`, `pk_mats.py`, `pk_util.py`, `render_sahil_pokhara.py`).

This is the actual recipe used in the `sahil_bad` Pokhara render, not a generic scatter tutorial. Everything is procedural Python in Blender 4.3.2 / Cycles: no assets, no textures, no add-ons. Geometry is pushed into NumPy arrays and batched into one mesh per material by `Acc`, so the whole meadow is a handful of objects.

The short version:

1. One analytic height function (`terrain_h`) places everything exactly on the ground.
2. Grass is 22,000 curved, tapered ribbon blades scattered in four depth bands, culled to the camera cone and around the rock, then split across four translucent green materials.
3. Wildflowers are 430 reusable stem + leaf + head plants, rejection-sampled into a far knoll band, a ring around the rock, and the foreground.
4. Loose petals and glowing motes add depth; the held bouquet and two cut sprigs reuse the same petal/bloom code at hero scale.
5. Two low suns (one behind the subject) plus translucency on every leaf and petal do the visual heavy lifting.

---

## 0. Coordinates you need to understand every number

- The camera sits at `y = 12.8` looking toward `-y` at the character (`y ≈ 0.22`).
- So **positive y is foreground / close to camera**, and **negative y is the distant knoll** behind the character.
- Camera frame at any depth is a cone:

```python
CAM_X, CAM_Y, CAM_TAN_H = -0.22, 12.8, 0.2596   # half-width per metre of depth, 3:4 portrait
half_width(y) = CAM_TAN_H * (CAM_Y - y)
# a point is inside the frame (+4% margin) when:
abs(x - CAM_X) < 1.04 * half_width(y)
```

- Rock centre `(-0.55, 0.15)`, footprint ellipse radii `(1.95, 1.60)`, top `z = 1.12`.
- Random seed is fixed: `np.random.default_rng(20261224)`.

---

## 1. Ground first

### Height field

`pk_env.terrain_h(x, y)` is the single source of truth for every `z` in the scene. It is vectorised so it can be evaluated on 22,000 points at once.

```python
near = 0.042 * y + 0.0022 * y * y      # rises toward camera
far  = 0.042 * y - 0.004 * y * y       # falls away behind
z = np.where(y >= 0, near, far)
# knoll crest centred at y = -9.6, plus side mounds
z += 0.64 * np.exp(-((y + 9.6) / 2.7) ** 2) * np.exp(-((x - 1.4) / 6.6) ** 2)
...
# flatten a pad under the rock so it sits cleanly
d = np.sqrt(((x - ROCK_CX) / 3.0) ** 2 + ((y - ROCK_CY) / 2.6) ** 2)
w = 1.0 - smoothstep(0.75, 1.35, d)
z = z * (1.0 - w) + (0.02 + 0.050 * (y - ROCK_CY)) * w
```

The mesh `build_terrain` is a regular grid, `step = 0.25 m`, x from -12 to 12, y from -15.5 to 12.6, built from the same function. Nothing is raycast or shrinkwrapped; plants just call `terrain_h(x, y)`.

### Terrain material

`m["terrain"] = noise_mat("terrain", "#2c461a", "#4f6c25", scale=0.34, detail=8.0, rough=0.93, bump=0.55, col_c="#7a7433", c_pos=0.80, spec=0.18)`

A dark green-to-olive object-space noise with bump. Its job is to be dark, matte and uneven in tone so grass bases disappear into it. If the ground is a flat light green, scattered grass immediately looks like sticks on a lawn.

---

## 2. Grass

Files: `pk_env._blade_geo` (geometry) and `pk_env.build_grass` (scatter). Materials in `pk_mats.make_mats`.

### 2.1 Blade geometry: one curved tapered ribbon, fully vectorised

Each blade is a strip with `n_seg = 4` segments, i.e. 5 cross-sections × 2 sides = 10 vertices and 4 quads (8 triangles). All blades are generated in one NumPy pass.

The shape is built by integrating a bend angle from vertical:

```python
t = np.linspace(0.0, 1.0, n_seg + 1)                  # 0 at root, 1 at tip
theta = lean[:, None] + curl[:, None] * t[None, :]      # bend angle grows toward tip
ds = (height / n_seg)[:, None]
# integrate horizontal travel (sin) and vertical rise (cos) per segment
dh = concat([0, cumsum(ds * sin(theta_mid))])
dv = concat([0, cumsum(ds * cos(theta_mid))])
cx = x + dh * cos(yaw);  cy = y + dh * sin(yaw);  cz = z + dv
```

- `lean` (-0.22..0.42 rad) is the initial tilt away from vertical; `yaw` (0..2π) picks which way it leans.
- `curl` (0.15..1.05) makes the tip arc over more than the root, so blades bend over like real grass instead of being straight spikes.
- Blade base is sunk 0.03 m (`z - 0.03`) so no base ever floats.

Width profile:

```python
w = width * (1.0 - 0.94 * t ** 1.7) * (0.55 + 0.45 * np.minimum(1.0, t * 6.0))
```

This gives a narrow root (55% width), full body just above the ground, then a long taper to 6% at the tip: a pointed blade that is widest low down.

Twist:

```python
twist = (0.35 * lean + 0.9 * curl * t) * 0.35       # radians, grows toward the tip
sx = -sin(yaw) * cos(twist);  sy = cos(yaw) * cos(twist);  sz = sin(twist) * 0.9
left  = (cx + sx*w/2, cy + sy*w/2, cz + sz*w/2)
right = (cx - sx*w/2, cy - sy*w/2, cz - sz*w/2)
```

The ribbon normally lies across the lean direction. Rotating its width vector around the bend axis by `twist` (up to about 0.38 rad) lets curved tips show their face to the light and to camera instead of going edge-on and vanishing.

Quads join ring `k` to ring `k+1`; `Acc.add` splits them into triangles. `Acc` defaults to smooth shading, so the 4 segments interpolate into a smooth curve.

### 2.2 Scatter in four depth bands

`build_grass(mats, rng, col, n_total=22000)` (preview uses 14,000). Shares are fractions of `n_total` **before culling**, so actual kept blades are fewer.

| Region | Share | y range | x range | Height (m) | Role |
|---|---|---|---|---|---|
| `knoll` | 0.28 | -12.8 .. -2.8 | -6.2 .. 5.8 | 0.34 .. 0.66 | distant crest, short so the skyline stays calm |
| `mid` | 0.24 | -3.0 .. 3.0 | -3.6 .. 3.2 | 0.46 .. 0.86 | surrounds the rock and character |
| `meadow` | 0.34 | 2.8 .. 11.9 | -3.0 .. 2.6 | 0.52 .. 0.95 | foreground fill |
| `tall` | 0.14 | 6.0 .. 11.9 | -3.0 .. 2.6 | 0.92 .. 1.55 | accent stalks at frame edges and bottom |

Per-blade parameters after acceptance:

```python
# knoll crest is shortened by up to 10% so its silhouette is calm
h = rng.uniform(h_lo, h_hi, n) * (1.0 - 0.10 * np.exp(-((y + 9.6) / 3.0) ** 2))
w = rng.uniform(0.030, 0.052, n) * (1.0 + 0.35 * (h > 1.0))   # tall blades get 35% wider
yaw   = rng.uniform(0, 2*np.pi, n)
lean  = rng.uniform(-0.22, 0.42, n)
curl  = rng.uniform(0.15, 1.05, n)
```

### 2.3 The culling masks (what makes it look composed, not noisy)

Every candidate must pass these, in order:

1. **Inside the camera cone (+4%)**

   ```python
   keep = np.abs(x - CAM_X) < CAM_TAN_H * (CAM_Y - y) * 1.04
   ```

2. **Outside the rock footprint** (ellipse shrunk to 96% so blades can hug its edge)

   ```python
   d = ((x - ROCK_CX) / (ROCK_RX * 0.96)) ** 2 + ((y - ROCK_CY) / (ROCK_RY * 0.96)) ** 2
   keep &= d > 1.0
   ```

3. **Tall band: edges + immediate foreground only**

   ```python
   if tag == "tall":
       frac = (x - CAM_X) / (CAM_TAN_H * (CAM_Y - y))
       keep &= (np.abs(frac) > 0.70) | (y > 8.6)
   ```

   The outer 30% each side of the frame gets tall stalks, plus everything within about 4 m of the camera. The centre stays shorter so the character, rock and bouquet are not blocked.

4. **Mid band: thin the patch right in front of the rock**

   ```python
   front = (np.abs(x - ROCK_CX) < 1.8) & (y > ROCK_CY + 0.9) & (y < ROCK_CY + 3.0)
   keep &= ~(rng.random(n_b) < 0.80 * front)      # drop 80% there
   ```

   This single mask keeps the rock face and his legs readable. Without it the mid grass buries the seat.

Blades are generated for all surviving points at once, then split by material.

### 2.4 Four grass materials

`weights = [0.30, 0.34, 0.24, 0.12]`, picked per blade with `rng.choice`:

| Key | Hex | Rough | Spec | Translucency | Role |
|---|---|---|---|---|---|
| `grass_d` | `#28431a` | 0.62 | 0.30 | 0.00 | dark base / depth |
| `grass_m` | `#43631f` | 0.60 | 0.32 | 0.18 | main mid green |
| `grass_l` | `#6b8a2b` | 0.58 | 0.34 | 0.26 | sunlit light green |
| `grass_y` | `#9c9040` | 0.60 | 0.30 | 0.22 | dry yellow accents |

Each is a plain Principled BSDF. If `translucency > 0`, `pk_util.principled` adds a `ShaderNodeBsdfTranslucent` using the same base colour and mixes it with a `Mix Shader` at that factor, then sets `mat.use_backface_culling = False`.

There is no per-blade colour noise. Variation comes from the four materials, the curvature/twist, and the lighting. All blades of one material are flushed into one mesh object (4 objects total).

---

## 3. Wildflowers in the meadow

File: `pk_env.build_wildflowers(mats, rng, col, n=430)` (preview 300).

### 3.1 Rejection sampling with three biases

Loop until `n` accepted or `n * 40` tries:

```python
r = rng.random()
if r < 0.44:        # far knoll crest, the flower band behind the character
    x, y = rng.uniform(-6.8, 6.2), rng.normal(-9.3, 1.75)
elif r < 0.72:      # ring hugging the rock
    a = rng.uniform(0, 2*pi); d = rng.uniform(1.05, 2.9)
    x = ROCK_CX + cos(a) * ROCK_RX * d * 1.02
    y = ROCK_CY + sin(a) * ROCK_RY * d * 1.02
else:               # foreground strip, kept inside the camera cone
    y = rng.uniform(2.6, 10.6)
    hw = CAM_TAN_H * (CAM_Y - y)
    x = CAM_X + rng.uniform(-hw, hw)
```

Reject if:

- outside `y ∈ [-12.8, 11.2]`, `x ∈ [-7.4, 6.8]`;
- inside the rock ellipse ×1.02;
- in the "lap / bouquet zone": `abs(x - ROCK_CX) < 1.5 and ROCK_CY + 0.8 < y < ROCK_CY + 3.2` (nothing tall in front of the seat or the bouquet);
- on the knoll (`y < -2.8`) but outside the frame cone ×1.06 (wasted geometry);
- in the foreground and within `abs(x - ROCK_CX) < 1.1, y < 4.6` — 75% of those are skipped.

### 3.2 Species mix and size

```python
kind = rng.choice(["daisy", "butter", "cosmos", "poppy", "marigold"],
                  p=[0.20, 0.26, 0.23, 0.10, 0.21])
size = rng.uniform(0.072, 0.118)  # marigold: 0.052 .. 0.082
if y > 7.0:  size *= 0.84         # closer to camera: shrink to offset perspective
```

### 3.3 Stem, leaves, flower head

For each flower:

```python
h = rng.uniform(0.45, 0.95)              # marigold: 0.38 .. 0.72
if y > 3.0: h *= rng.uniform(1.05, 1.35) # foreground flowers are taller
lean = Vector((U(-0.16, 0.16), U(-0.12, 0.14), 1.0)).normalized()
base = (x, y, z - 0.03)
tip  = base + Vector((lean.x*h, lean.y*h, lean.z*h))
mid  = base + (tip - base) * 0.5 + Vector((U(-.05,.05), U(-.04,.04), 0.02))
tube_geo([base, mid, tip], [0.016, 0.013, 0.010], seg=5)    # tapered 3-point curved stem
```

- **Leaves:** 1–2 per stem, placed at 20–55% up the stem, random azimuth, blade vector `(cos a, sin a, 0.2..0.6)`, `leaf_geo(..., length 0.16–0.28, width 0.055–0.085, lift=0.2, fold=0.15, nu=3, nv=1)`. Alternating dark/light leaf materials (`wf_leaf`).
- **Head facing:** `face = (lean * 0.75 + Vector((U(-.35,.35), U(.25,.6), .35))).normalized()`. It tilts generally upward and toward camera so you see the petal face, not the edge.
- **Head geometry** — all flowers reuse `flat_bloom(acc, center, axis, r, rng, petals, w, cup)` from `pk_flowers.py`:

| Kind | Share | Material(s) | Geometry |
|---|---|---|---|
| Daisy | 20% | `wf_white` petals + `wf_yellow` centre | `flat_bloom(r=s*1.25, petals=9, w=0.20, cup=0.22)` + ico core `r = s*0.30` |
| Buttercup | 26% | `wf_yellow` | `flat_bloom(r=s, petals=5, w=0.52, cup=0.25)` |
| Cosmos | 23% | `wf_pink` (62%) or `wf_white` | `flat_bloom(r=s*1.1, petals=7, w=0.42, cup=0.25)` + `wf_core` ico `r = s*0.20` |
| Poppy | 10% | `wf_violet` (35%) / `hot` / `coral` | `flat_bloom(r=s*1.05, petals=5, w=0.62, cup=0.34)` + `wf_core` ico `r = s*0.24` |
| Marigold | 21% | `marigold_o` (55%) or `marigold_g` | `marigold(acc, tip, s*1.35, rng)`: subdivided icosphere pushed around by 3D noise, scaled `[r, r, 0.86r]` |

`flat_bloom` makes one open 5-vertex petal per petal count (3 triangles: base, wide shoulders, tip) arranged around `axis`, tilted up by `cup`. Two-sided materials let the open cards read from either side. That is cheap and reads correctly at meadow distances.

Wildflower materials all live in `pk_mats.make_mats` as plain Principled colours with translucency on petals: `wf_white #f3ead6`, `wf_yellow #ffd23f`, `wf_pink #f58bb0`, `wf_violet #7b5cc2`, `wf_core #f0b429`, `wf_stem #3c5a28`, `wf_leaf #48702c`.

---

## 4. Loose petals and glowing motes

### Petals — `pk_env.build_petals(mats, rng, col, n_ground=60, n_air=9)`

Uses `pk_flowers.loose_petal`, which is just `petal_geo(center, radial, normal, r*2.0, r*1.15, lift=0.22, ruffle=0.05, nu=3, nv=2)` — a small curved spoon petal. Four colours: `hot, pink, blush, coral`.

- **45% of ground petals** sit on the rock top: around rock centre, random angle, radius factor 0.2–0.9, `z = ROCK_TOP + 0.055 + U(0, 0.02)`, size `U(0.05, 0.075)`.
- The rest ring the rock: ellipse distance factor 1.1–2.3, `z = terrain_h(x, y) + U(0.55, 0.85)` so they rest on top of the grass rather than on the dirt.
- **9 air petals:** foreground drift band, `x = CAM_X + U(-1.65, 1.55)`, `y ∈ [0.2, 5.6]`, `z ∈ [1.3, 3.4]`, random tilted normals, size `U(0.045, 0.068)`.
- Separate accumulators per colour for ground and air (8 objects).

### Motes — `pk_env.build_motes(mat, rng, col, n=40)`

40 tiny ico spheres (`r = 0.010–0.024`), 55% clustered in a cloud near the bouquet: `x = ROCK_CX + normal(-1.05, 0.95)`, `y = normal(2.6, 1.2)`, `z = 1.3–3.3`. The rest are spread over the meadow. Culled outside 96% of the frame cone. One object, material `mote` with emission `#ffb870` at strength `8.0` so they read as sunlit dust.

---

## 5. Hero flowers: petals that are actually spoon-shaped

File: `pk_flowers.py`. This is where the bouquet, the cut sprigs and the marigold heads are built.

### 5.1 `petal_geo` — a cupped, ruffled, drooping spoon

Not a flat card. For each length step `u ∈ [0, 1]` and width step `v ∈ [-1, 1]`:

```python
wu = width * sin(pi * min(1.0, 0.06 + 0.94*u) ** 0.85) ** 0.72     # widest at ~40% length
ctr = c0 + radial * (length * u)
          + axis * (lift * length * u**1.7 - droop * length * u**2)  # rises then droops
edge = axis * (lift * 0.85 * width * v**2)                         # edges curl up toward axis
rf   = axis * (ruffle * width * sin(6*u + phase) * abs(v)**1.5)    # ruffled rim only
p    = ctr + side * (v * wu) + edge + rf
```

`nu = 4, nv = 2` gives 25 vertices and 16 quads per petal. The centreline lifts up toward the facing axis and then droops at the tip; the edges lift more than the centre (`v²`), forming a cup; the sine term ruffles only the outer edge (`|v|^1.5`), keeping the petal base clean.

### 5.2 `bloom` — a rhododendron / wild-rose style flower

```python
bloom(acc, center, axis, r, rng, petals=5, tilt=0.42, lift=0.30,
      ruffle=0.13, droop=0.06, core_acc=None, core_r=0.055)
```

For each of `petals` around `axis` (with random start angle and ±0.10 rad jitter):

- radial direction `radial = t1*cos(a) + t2*sin(a)`;
- petal direction `pdir = radial*cos(tilt) + axis*sin(tilt)` — tilted off the facing axis by about 24° so it is an open bowl, not a flat disk;
- petal length `U(0.94, 1.12) * r`, width `U(0.56, 0.68) * r`;
- base `center + radial*(r*0.10) - axis*(r*0.05)` so petals overlap slightly behind the centre;
- `petal_geo(..., lift, ruffle, droop)`.

If `core_acc` is given, an icosphere of radius `core_r` (flattened to 0.8 in z) is placed at `center + axis * (r * 0.10)`.

### 5.3 `marigold` — noise-displaced ball

```python
V, F = ico_geo(2, 1.0)
off = rng.uniform(0, 50, 3)
for i, p in enumerate(V):
    n = noise((p[0]*3.2 + off[0], p[1]*3.2 + off[1], p[2]*3.2 + off[2]))
    V[i] = p * (1.0 + 0.26 * n)
V = V * [r, r, r*0.86] + center
```

A subdivided icosphere with per-vertex 3D noise displacement. Close enough to a ruffled double marigold at bouquet scale, and it costs no extra objects.

### 5.4 `build_bouquet` — the held bouquet

Built around local origin, pointing up `+z`; the caller scales it by `0.86` and sets `matrix_world` so its base sits in the character's left hand.

- **Kraft wrap:** outer `cone_geo(0.060, 0.405, z 0..0.50, seg=28, jag=0.03, wave=0.09)` and an inner paper rim `cone_geo(0.055, 0.385, z 0.02..0.475, jag=0.026, wave=0.06)`. The jagged, wavy cone reads as folded paper.
- **Twine:** two `torus_geo` bands at `z=0.130` (R 0.150) and `z=0.178` (R 0.168) plus two short curved hanging tube ends.
- **Stems:** 9 tapered 3-point tubes from inside the wrap up into the blooms.
- **9 rhododendron trusses** at hand-placed `(cx, cy, cz, ax, ay, az, colour, r)` with `r = 0.17–0.215` and colours cycling through `hot, pink, blush, coral`.
  - Main bloom: `bloom(..., c + a*r*0.20, a, r, tilt=0.40, lift=0.34, ruffle=0.16)`.
  - Satellites: 2 in preview, 3 in final, radius `0.62–0.80 r`, placed around a ring of `0.62 r`, lowered `0.20 r`, facing outward and up (`radial*0.62 + a*0.78`), `tilt=0.36, lift=0.32, ruffle=0.14, core_r=0.042`. Together they form a dome-shaped truss.
- **7 marigolds:** ring at radius 0.39–0.44, `z = 0.98–1.05`, size `0.070–0.085`, alternating `marigold_o` and `marigold_g`.
- **Leaves:** 22 around the wrap rim in the final (`14` preview), alternating `leaf_d` / `leaf_l`, radiating outward with random slope, `L = 0.46–0.66`, `W = 0.13–0.17`, `lift=0.22, fold=0.20, nu=5, nv=1`; plus 4 upward leaves behind the blooms (see `lines 202–209` of `pk_flowers.py`).
- **Baby's-breath filler:** 22 thin stems (`12` preview) rising from the wrap, each carrying 3 tiny white 5-petal `flat_bloom`s (`2` preview), radius `0.034–0.050`.

Bouquet materials: `hot #d81f3f`, `pink #e9557d`, `blush #f7a6bb`, `coral #ef6d4a` (rough 0.52–0.55, translucency 0.20–0.26), `marigold_o #f2891a`, `marigold_g #ffc02e`, `filler #fbf5e8`, `core #e9b94a`, `leaf_d #2a5325`, `leaf_l #4a7a33`, `stem #3d5a26`, wrap `paper #c9976b` (rough 0.82, sheen 0.25), `paper_in #e6cfa8`, `twine #6e5335`.

### 5.5 `sprig` — two cut rhododendron sprigs on the rock

`pk_flowers.sprig(accs, origin, direction, rng, scale, key, n_blooms, n_leaves)`:

- curved 4-point stem tube, `L = 0.78 * scale`, radii `[0.024, 0.021, 0.017, 0.012] * scale`;
- leaves alternating left/right along the outer 70% of the stem (`leaf_geo`, length `0.34*scale`, width `0.115*scale`, `lift=0.2, fold=0.18`);
- 2 blooms near the tip, radius `0.185 * scale`, facing along the stem + up.

In the scene (`render_sahil_pokhara.py`):

```python
sprig(..., origin=(ROOT_X - 1.15, ROOT_Y + 0.75, ROCK_TOP + 0.07),
      direction=(-0.55, 0.75, 0.06), scale=0.72, key="hot",  n_blooms=2, n_leaves=4)
sprig(..., origin=(ROOT_X - 0.55, ROOT_Y + 1.20, ROCK_TOP + 0.06),
      direction=(0.72, 0.62, 0.04),  scale=0.62, key="pink", n_blooms=2, n_leaves=3)
```

They are loose, not parented to the character, and bridge the rock and the bouquet.

---

## 6. Light, camera and post: why it reads as a painted meadow

Geometry alone would not look like the final frame. The render setup (`render_sahil_pokhara.py`):

- **Engine:** Cycles CPU, 64 spp, adaptive threshold 0.035, 4 max bounces, transparent film, AgX with Medium High Contrast look, exposure **+0.35**.
- **World:** flat violet dusk `#6b5878` at strength 0.55 (cools the shadows).
- **`key_sun`:** direction `(-0.62, -0.52, -0.56)`, energy **4.4**, colour `#ffd0a2`, angle 0.045 rad. Warm, from camera-right/above, lights the petal faces and rock.
- **`rim_sun`:** direction `(0.52, 0.80, -0.30)`, energy **2.6**, colour `#ff9a78`, angle 0.09 rad. This one travels **toward** the camera, so it is a backlight. It is the reason grass and petals glow: the translucent lobes let light pass through them, and the thin single-sided cards catch rim light instead of turning black.
- **`fill_area`:** 420 W cool `#9fb4ff` disk at `(-6.5, 9.5, 4.5)`.
- **`kick_area`:** 160 W warm `#ffbe86` disk at `(6.5, 7.0, 1.2)` aimed at the rock face.
- **Camera:** 52 mm lens, 36 mm sensor, 3:4 frame, 7-blade DOF at **f/2.6**, focus on the torso. Background grass and flowers fall softly out of focus while the rock, bouquet and character stay sharp.
- **Composite** (`compose_sahil_pokhara.py`): foreground RGBA over the Machhapuchhre dusk plate, then bloom 0.22, vignette 0.28, contrast 1.05, saturation 1.06, grain 0.018. Bloom is what gives the brightest wildflower and mote highlights their slight halo.

---

## 7. Rebuild it yourself

```bash
# Preview: 14k grass, 300 wildflowers, reduced bouquet
/usr/bin/blender -b --python render_sahil_pokhara.py -- \
  --out fg.png --res 960 540 --samples 32 --preview

# Final: 22k grass, 430 wildflowers, full bouquet
/usr/bin/blender -b --python render_sahil_pokhara.py -- \
  --out fg.png --res 2160 2880 --samples 64

python3 compose_sahil_pokhara.py --fg fg.png --out comp_final.png \
  --res 2160 2880 --bg-xa 0.58
```

Useful switches while experimenting: `--no-grass`, `--no-flowers`, `--no-motes`, `--no-tree`, `--aperture 2.6`.

If you are rebuilding this in your own `.blend` rather than editing the scripts, the minimum viable setup is:

1. Create the terrain from `terrain_h` (or any height function you can sample in Python).
2. Paste `_blade_geo` and `build_grass`; scatter ribbons with the four masks.
3. Create the four grass materials with translucency and disable backface culling.
4. Paste `flat_bloom`, `leaf_geo`, `tube_geo` and the wildflower scatter.
5. Add one backlight sun and one warm key, put translucency on all foliage, and enable DOF.
6. Add composition post (bloom + vignette + gentle contrast).

---

## 8. Tweak table

| Want | Change | Where |
|---|---|---|
| Denser / sparser meadow | `n_total` (22,000), region `share` values, `n` (430) | `render_sahil_pokhara.py` call, `build_grass`, `build_wildflowers` |
| Grass blocking the character | Raise the 0.80 drop fraction or widen `front` | `build_grass`, `front = ...` |
| Calmer / wilder skyline | `tall` share (0.14), `h_lo/h_hi` (0.92–1.55), the `frac > 0.70` test | `build_grass` |
| More bent, wind-swept grass | Raise `lean` upper bound (0.42) and `curl` upper bound (1.05) | `build_grass` |
| More yellow-green sunlit grass | Change `weights = [dark, mid, light, yellow]` | `build_grass` |
| Stronger glow through leaves | Raise `translucency` (currently 0.18–0.34) or `rim_sun` energy (2.6) | `pk_mats.py`, `render_sahil_pokhara.py` |
| More / fewer / different colours of wildflowers | `p=[...]` species mix, `wf_*` hex values, or per-kind `size` multipliers | `build_wildflowers`, `pk_mats.py` |
| Flowers too small in frame | `size` range 0.072–0.118, or remove the `y > 7.0` 0.84 shrink | `build_wildflowers` |
| Bouquet fuller | Satellite count (`n_sat = 3`), truss radii, `n_leaves`, `n_fill` | `build_bouquet` |
| Rock face hidden by grass | Mid-band `front` mask threshold 0.80 and y bounds | `build_grass` |

---

## 9. Pitfalls that actually bite

1. **Forgetting backface culling is on by default.** Grass ribbons, flat petals and leaves are single-sided sheets. Set `mat.use_backface_culling = False` or half of them vanish from behind.
2. **Planting at z = 0.** Always sample the same height function and sink stems/bases a few centimetres (`z - 0.03`). On sloped terrain a flat base floats immediately.
3. **Culling after generating geometry.** Generate only for surviving points; on 22k blades the masks are done in NumPy before any mesh is built. Also cull to the frame cone, or most of your blades land outside the picture.
4. **Not thinning in front of the subject.** The 80% mid-band drop and the 430-flower "lap zone" rejection are not cosmetic; they are what keeps the rock and bouquet legible.
5. **Uniform height and colour.** A single grass height and one green reads as fur. The four height bands, the knoll-crest 10% shortening, the 35% width boost on tall blades and the four weighted colours are the whole realism trick.
6. **Flat petals at hero distance.** `flat_bloom` is fine for 0.07 m meadow flowers, but the held bouquet uses the 25-vertex cupped/ruffled `petal_geo` spoon. Mixing those two levels is intentional.
7. **No backlight + no translucency.** Thick opaque petals look like plastic. The warm `rim_sun` plus `BsdfTranslucent` in the material is doing most of the atmosphere.
8. **Straight blades.** Without `curl` and width twist, tips are edge-on to camera and disappear. Twist is cheap and makes the field look much fuller.
9. **Too many materials/objects.** One mesh per material keeps the scatter to a few objects. Do not create one object per flower or per blade.

---

## 10. File map

| File | What is in it |
|---|---|
| `pk_env.py` | `terrain_h`, `build_terrain`, `build_rock`, tree, `_blade_geo`, `build_grass`, `build_wildflowers`, `build_petals`, `build_motes`, paragliders, optional foreground sprigs |
| `pk_flowers.py` | `petal_geo` callers: `bloom`, `flat_bloom`, `marigold`, `loose_petal`, `sprig`, `build_bouquet` |
| `pk_util.py` | `Acc` (batcher), `principled` (translucency mixer), `noise_mat`, `leaf_geo`, `petal_geo`, `tube_geo`, `cone_geo`, `torus_geo`, `ico_geo` |
| `pk_mats.py` | all grass, wildflower, bouquet, terrain, rock, mote materials |
| `render_sahil_pokhara.py` | counts, camera, suns, DOF, character, bouquet placement, sprig placement, render |
| `compose_sahil_pokhara.py` | RGBA foreground over the Machhapuchhre plate, bloom, grade, grain |

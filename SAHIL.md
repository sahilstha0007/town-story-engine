# Sahil — how this character was made

Date: 2026-12-15 · Project: Town Story Engine (`/home/sahil/town-story-engine`, WSL Debian)

Sahil is a custom **classic R6** character built for this engine from two reference
photos the user supplied: a Roblox-style render of the same outfit, and a real
night-street photo (light grey henley sweater, wide black pants, brown handbag
with a cream teddy charm, black watch). This file records the exact recipe so
the character can be rebuilt, tweaked, or understood later.

**Final look:** `sahil-final.png` (full-body render with bag + watch, below).
In the cast list he is character #35 (33 bundled + `coach` + `sahil`, both made
2026-12-15): `python make_video.py cast` shows `sahil — Sahil`.

---

## 1. Final recipe (spec)

File: `avatars_classic/sahil.json`

```json
{
  "name": "sahil",
  "role": "Sahil",
  "height": 1.12,
  "body_colors": { "head": "#F0BE97", "torso": "#F0BE97", "left_arm": "#F0BE97",
                   "right_arm": "#F0BE97", "left_leg": "#F0BE97", "right_leg": "#F0BE97" },
  "face": "assets/generated/faces_classic/sahil.png",
  "accessories": [139952763739095],
  "shirt": 5163409072,
  "pants": 10270598376
}
```

| Part | Source | Why |
|---|---|---|
| Skin | `#F0BE97` all body parts (warm light tan) | matches the photos |
| Height | `1.12` | young adult (1.0 = kid, 1.15–1.2 = grown-up) |
| Shirt | catalog `5163409072` = Dad's grey sweater | crew neck, ribbed cuffs/hem, full sleeves — closest to the henley in the photos |
| Pants | catalog `10270598376` = Doctor's black pants | plain black, then widened (§5) |
| Hair | catalog `139952763739095` = **Remy's** messy black hair | user chose Remy after comparison renders (§4) |
| Face | custom-drawn `sahil.png` (§3) | brows, brown almond eyes, thin mustache, small goatee |

Parts discarded during iteration: the engine's painted-outfit sweater
(`rbx/outfit.py` `paint_atlas`) — it leaves a big skin scoop at the neck and
skin forearm bands, which looked wrong vs the photos; the catalog sweater
above reads much closer.

## 2. Environment fixes needed first (WSL)

1. **Use the venv python**, not system `python3` (system python misses the
   packages): the project `.venv`symlinks to `/home/sahil/tse-venv`.
   Everything below ran with `.venv/bin/python`.
2. **Roblox is installed on Windows, not in WSL.** Character building needs
   the R6 body meshes from a Roblox install
   (`C:\Users\gauta\AppData\Local\Roblox\Versions\<ver>\content\avatar\...`).
   `rbx/composite.py: roblox_content_dir()` reads `$LOCALAPPDATA`, which is
   unset in WSL (so `setup_check.py` wrongly reports "Roblox not installed"
   on Linux). Fix for every WSL command that builds characters:
   `export LOCALAPPDATA=/mnt/c/Users/gauta/AppData/Local`
3. **Blender missing system libraries.** `~/blender/blender` (5.0.1) failed
   with `libSM.so.6: cannot open shared object file`. No sudo available, so
   the two libs were downloaded and extracted locally:
   ```bash
   mkdir -p ~/blender-libs/debs ~/blender-libs/root
   cd ~/blender-libs/debs && apt-get download libsm6 libice6
   for d in *.deb; do dpkg-deb -x "$d" ~/blender-libs/root; done
   export LD_LIBRARY_PATH=$HOME/blender-libs/root/usr/lib/x86_64-linux-gnu
   export BLENDER=/home/sahil/blender/blender
   ```
   (`/tmp` copies of these libs get cleaned between WSL sessions — keep them
   in `~/blender-libs`. Render commands must export both variables above.)

## 3. Custom neutral face (`assets/generated/faces_classic/sahil.png`, 256×256)

Drawn with PIL at 8× supersampling (2048×2048 canvas, coordinates below are in
256-space, ×8 when drawing), transparent background, then downscaled.
PIL's y-axis is top-down and this matches how the classic head UV renders.

- **Brows:** level straight bars, `line (76,66)-(122,66)` and `(134,66)-(180,66)`,
  width 12, colour `(24,18,15)`.
- **Eyes:** centres `(98,·)` and `(158,·)` — wide-set matters, clustered
  features look pinched on the R6 head. Almond sclera polygon
  `[(cx-22,102),(cx-11,84),(cx+11,83),(cx+22,94),(cx+16,112),(cx,118),(cx-17,114)]`
  filled `(247,243,238)`; brown iris ellipse `cx±13, 86–114` `(96,62,36)`;
  pupil `cx±6, 93–109`; white highlight; 5px upper lid line; faint lower lid.
- **Nose:** soft shadow line `x≈128, y124–146`, nostril arc `y142–157`.
- **Mustache (the fixed version):** thin crescents hugging the upper lip,
  soft dark brown `(64,44,30,235)` — *not* a black bar:
  left `[(128,163),(115,158),(103,161),(103,164),(115,166),(128,167)]`, mirrored right.
  (First version was ~16px thick pure black and looked like a sticker bar;
  half thickness + brown fixed it.)
- **Mouth:** gentle smile, arc over `[82,176,174,214]`, width 6, `(110,52,40)`,
  plus a faint lower-lip arc.
- **Goatee:** soft-brown pointed chin patch under the lip,
  `[(112,207),(144,207),(138,221),(128,231),(118,221)]`.
- **Moles:** three small dark spots in a triangle on the viewer-right cheek
  (character's left), centres `(200,126) r1.7`, `(174,143) r1.4`, `(194,161) r1.5`
  (256-space), colour `(52,36,26)` with darker centre. Added to the neutral
  face and every expression (§6), then the asset was rebuilt so the built
  face carries them. (Placements shifted right + shrunk twice per user feedback: first
  `(180,128)/(154,144)/(174,162)` r2.6/2.0/2.4, then
  `(188,126)/(162,143)/(182,161)` r1.9/1.5/1.7, now final above.)
- **Hairy texture (mustache + goatee):** both shapes are first filled with base
  brown `(64,44,30,205)`, then hundreds of individual strands are drawn inside
  the polygon (point-in-polygon mask, 2px grid in 256-space, seeded RNG):
  strand length 5–10px, width ~0.9px (256-space), colours varied across
  `(38,26,18) / (52,36,24) / (74,52,34) / (96,68,44) / (120,88,58)`, alpha
  200–235. Mustache strands grow outward+down from centre
  (`vx=(x−128)/18` clamped, `vy=0.75`); goatee strands grow down
  (`vx=(x−128)*0.10`, `vy=1`). The same `mustache_hairy` / `goatee_hairy`
  helpers are used for every expression in §6 (per-expression tip/dy offsets).
  At render scale this reads as fuzzy facial hair instead of flat stickers.

Lesson from 5 face iterations: features must be **large and wide-set** on the
256 texture (the head UV compresses them); small realistic details render as
tiny pictograms. Level brows read calm — inner-ends-up reads sad,
inner-ends-down reads angry.

## 4. Hair: Remy's, fringe lifted

Candidates rendered and compared (small thumb renders): Doctor
(`11111488248`, messy but short with a crown knot), Rosa (`112754742554681`,
long but two thin curls hang onto the chest), Mia (`6794704014`, smooth bob /
helmet), Theo (`106533599599015` + `106851539565182`, straight bob covering
the eyes), Mom (`14770789212`, tinted black via accessory `tint`, smooth bob),
**Remy (`139952763739095`, chosen by the user)** — messy black fringe, but
unmodified it covers the eyes (bbox `x −1.02..1.08, y −0.48..1.28, z −1.17..0.91`;
front fringe reaches `z=−1.17`, well in front of the face plane `z=−0.5`).

Built-asset deformation applied to `assets/avatars_classic/sahil/avatar.json`
accessory verts (Roblox local coords, `y` up, front is `−z`):

```python
for v in verts:
    if v[2] < -0.55 and v[1] < 0.45:            # front fringe only
        f = clamp((0.45 - v[1]) / 0.93, 0, 1)   # strongest at the tips
        v[1] += 0.38 * f                        # 663 verts lifted
    if v[1] > 0.95:                             # crown flatten
        v[1] = 0.95 + (v[1] - 0.95) * 0.70
```

Result: fringe tips end at brow level — eyes visible under the messy fringe,
side hair keeps its length.
Later tame pass (built `avatar.json` only): verts with horizontal distance
from the head axis `r > 0.75` pulled in ×0.88 (2578 verts) and crown
flattened again above `y=0.85` (×0.55) — spikes stick out less, style unchanged.

## 5. Built-only edits (order matters!)

`build_avatar.build()` regenerates `avatar.json` + `body.png` from the spec
and **wipes edits 5.1–5.3**. Always run in this order:
build → hair deform → leg widen → texture paint → render.
(Sahil's spec carries an `_note` saying the same.)

Build with the *classic* output root (the CLI default writes to
`assets/avatars/`, which videos don't use):

```python
import build_avatar
build_avatar.build("avatars_classic/sahil.json", out_root="assets/avatars_classic")
```
(with `LOCALAPPDATA` exported, §2.)

### 5.1 Wide black pants — leg geometry widened
In `avatar.json`, for `Left Leg` / `Right Leg` verts (local coords):
scale `x ×1.15` about each leg's bbox centre + shift outward `±0.10`,
`z ×1.12`; renormalise normals. Leg width 1.00 → 1.15 studs. **Update 2026-12-15:** the widening/shift was later fully undone (inverse transform — the original shift had moved *both* legs the same direction, breaking the straight head/torso/legs column vs. bundled characters like coach). Final legs: original centres/width 1.00, flush under the torso; wide-pants look comes from texture only.

### 5.2 Henley buttons, placket, white undershirt hem — painted into `body.png`
Rasterise `torso.mesh` triangles into the 1024×512 atlas with the **correct**
barycentric solve (same math as `rbx/outfit.py:144–146` — copy it exactly;
a transcription slip in the `w1` term silently maps positions diagonally and
paints nothing where you expect):

```python
# per face: a=x1-x0, b=x2-x0, c=y1-y0, d=y2-y0, det=a*d-b*c
w1 = (dx*d - b*dy) / det
w2 = (a*dy - dx*c) / det
w0 = 1 - w1 - w2
```

Painter rules over interpolated torso-local position `(x, y)`:
- front faces = all verts at `z ≈ −0.5`;
- **buttons:** ellipse `(x/0.070)² + ((y−by)/0.060)² < 1` for `by ∈ {0.45, 0.18}`,
  colour `(18,16,15)` — 466 texels painted;
- **placket:** front, `|x| < 0.035`, `0.05 < y < 0.78`, darken existing texel ×0.82;
- **white hem:** all torso faces, `y < −0.84` → `(242,242,238)`
  (the count, 50744, includes the hidden bottom cap).

Verify painted-texel counts > 0 before rendering.

### 5.3 Chelsea boots — painted into `body.png` leg region

Same rasterisation (correct barycentric, §5.2) over `leftleg.mesh` /
`rightleg.mesh`, painting by leg-local position `(x, y, z)`:

- **boot upper + foot:** `y < -0.68` → `(10,10,12)` (below the pants hem);
- **pants hem stitch line:** `-0.72 < y < -0.66` → `(95,97,102)`, so the
  boot top reads against the black pants;
- **elastic gore panels:** outer side faces (`x = ±0.5` planes), centre strip
  `|z| < 0.22`, `-0.90 < y < -0.70` → `(48,48,54)`;
- **chunky sole:** `y < -0.93` → `(66,66,72)`, plus toe-cap front `(34,34,38)` and heel back `(28,28,32)` detail from the shoe repaint pass (2026-12-15).

79190 boot texels painted (both legs, incl. foot faces). The boots are part
of the built texture, so they appear in videos too; the prescribed
rebuild order is build → hair deform → leg widen → texture paint
(buttons/hem §5.2 + boots here) → render.

### 5.4 Right forearm tattoo — ADDED then REVERTED (2026-12-15)

A stylised right-forearm tattoo (domed bell with ridge bands at the elbow,
red petal, scallop scales, flowing wave bands to the wrist, beaded chain,
pink blossom, red script marks; sleeve rolled to the elbow) was painted
into `body.png` on all Sahil variants and rendered, then **fully reverted
per user request the same day**: every Sahil asset was rebuilt clean
(full sleeves restored, no tattoo texels), and the lookbook/duo renders
were regenerated tattoo-free. The tattoo paint code was deleted with it.
Final Sahil assets have **no tattoo** — this section is kept only as a
record that it existed briefly. (Design details from the reverted version:
bell `|u|<0.26` tapered dome at v −0.02..0.24, red petal ellipse at
(0, 0.12), wave bands `phase=u*4.5+sin(v*5)*0.6`, bead chain diagonal —
all in arm-local coords, front faces at z=−0.5.)

## 6. Funny expressions for Sahil

Six expressions, drawn at 2048² (8× supersample of the 256 design) and saved
at both sizes the engine uses. All keep the strand-textured mustache/goatee
from §3. A neutral 1024 copy is also saved as `assets/generated/faces/sahil.png`
(use `face="sahil"` in a plan to force his built-in look):

- `assets/generated/faces/sahil_<name>.png` — 1024×1024.
  **This is the folder video rendering reads:**
  `bounce/render/blender_render.py: face_image()` loads
  `assets/generated/faces/<fname>.png`.
- `assets/generated/faces_classic/sahil_<name>.png` — 256×256 downscales.

All keep Sahil's nose, thin brown mustache and goatee; only brows/eyes/mouth change:

| Expression | Brows | Eyes | Mouth |
|---|---|---|---|
| `sahil_laugh` | raised, y=56 | closed happy crescents (∩ arcs) | big open oval, pink tongue inside, mustache tips up, goatee smaller/lower |
| `sahil_happy` | raised, y=60 | normal open | wide toothy grin (dark mouth + white teeth pieslice) |
| `sahil_shock` | high, y=50 | wide round eyes, small iris | small "o" oval |
| `sahil_wink` | uneven (one raised, one level) | left open, right wink arc | smile + tongue sticking out below-left |
| `sahil_angry` | inner-ends-down polygons | half-lidded (skin-colour lid patch + slant lid line) | flat grimace: white teeth box with vertical ticks |
| `sahil_sleepy` | droopy (outer-ends-down) | closed sleepy arcs (∪) | tiny wavy line |

Use in a video plan (`bounce/clips/<name>/plan.json`), e.g.:

```json
{"who": "sahil", "do": "face", "face": "sahil_laugh", "at": "w3"}
```

or in a hand-written `story.py`: `a.face(t, "sahil_laugh")`.
Note generic names (`"happy"`, `"shock"`…) load the *generic* engine faces and
would replace Sahil's mustache/goatee face entirely — use the `sahil_*` names for him.
With no face set, the renderer falls back to his built `face.png` (§3).

Test renders: `bounce/tools/thumb.py` bake with
`dict(avatar="sahil", pose="rest", face="sahil_<name>")`, res 600, samples 8,
close crops — contact sheet `sahil-expressions.png` (in the Windows
Default Project folder; renders themselves land in gitignored `bounce/out/thumbs/`).

## 7. Picture render with bag + watch (picture-only props)

The bag and watch are **not** in Sahil's character asset — they were built in
Blender for the photo-match render only (in videos he'd need them as scene props).

Method: bake the rest pose with `thumb.bake()`, write a job JSON
(`res=1200, samples=16, engine="eevee"`), and run a patched copy of
`thumb_blender.py` (`bounce/tools/thumb_bag_tmp.py`, deleted after rendering)
whose render-mode branch calls `add_bag(rig)` + `add_watch(rig)` before framing:

- **Hand finding:** average the Right Arm mesh verts with `z < min_z + 0.4`
  → `HAND_POINT (1.578, −0.021, 2.065)`.
- **Bag:** centre = hand + `(±0.06, +0.20, −0.80)`; body = UV sphere scaled
  `(0.40, 0.20, 0.28)` leather `(0.29,0.17,0.11)` sRGB; top band cube
  `(0.74,0.40,0.12)` at `+0.20z`; gold clasp `(0.16,0.04,0.07)` on the front;
  handle = bézier curve (bevel 0.028) from bag top (±0.26 x) up to the hand;
  **teddy centred on the bag front** at `centre + (0, +0.21, −0.20)` —
  body/head/muzzle/ears/arms spheres + gold torus ring, cream-tan muzzle.
- **Watch:** Left Arm verts with `z < min_z + 0.85` averaged for the wrist
  centre, placed at `z = min_z + 0.38` (`WATCH_POINT (−1.578, −0.021, 2.388)`);
  band cube scaled `(0.53,0.53,0.08)` bevelled, face cube `(0.14,0.035,0.14)`
  at front `y+0.545`, near-black `(0.05,0.05,0.06)`.
  (A narrow z-slice search for the wrist found no verts — the arm mesh only
  has rings at discrete heights — hence the averaging method.)
- Camera framing includes bag/watch points (`frame(mesh_points + props)`).
  **Do not use lineup mode for one character** — its grid camera crops a
  single character's head; render mode frames the full body correctly.
- Check `THUMBS DONE` in the Blender log before copying outputs (Blender can
  exit 0 after a Python traceback).

Outputs: `bounce/out/thumbs/sahil_full.png` (900×1200) + `sahil_close.png`
(1200×1200) in-repo (gitignored), copied out to `sahil-final.png` /
`sahil-full.png` / `sahil-close.png`, plus `sahil-expr-*.png` and
`sahil-expressions.png` — in `C:\Users\gauta\Documents\Default Project\`.

## 8. Files created

| File | What |
|---|---|
| `avatars_classic/sahil.json` | spec (§1) + `_note` rebuild warning |
| `assets/avatars_classic/sahil/avatar.json` | built rig — hair-lifted, legs widened |
| `assets/avatars_classic/sahil/body.png` | atlas with henley buttons/hem + Chelsea boots painted (§5.2–5.3) |
| `assets/avatars_classic/sahil/face.png` | built copy of the neutral face |
| `assets/avatars_classic/sahil/acc_139952763739095.png` | Remy hair texture |
| `assets/generated/faces_classic/sahil.png` | neutral face (§3, hairy mustache/goatee) |
| `assets/generated/faces/sahil.png` | neutral face, 1024² (for `face="sahil"`) |
| `assets/generated/faces/sahil_{laugh,happy,shock,wink,angry,sleepy}.png` | expressions 1024² (§6) |
| `assets/generated/faces_classic/sahil_{...}.png` | same, 256² |
| `SAHIL.md` | this file |

## 9. Verification (2026-12-15)

- `make_video.py cast` → 35 characters, `sahil — Sahil` present.
- Final full-body and close renders viewed and compared against both
  reference photos; expressions sheet viewed (all six read correctly,
  laugh/wink also checked individually at full size). Hairy-strand
  mustache/goatee checked in the face preview and close render.
- Triangle cheek moles (§3) checked in the face preview and close render
  after shifting them right/smaller (twice; final centres in §3).
- Right-forearm tattoo (§5.4) was added, rendered and checked, then
  fully reverted per user request: assets rebuilt clean and lookbook/duo
  re-rendered tattoo-free (verified in final renders).
- Chelsea boots (§5.3) checked in the full-body render: pants-hem stitch
  line, black boot section and chunky sole visible below the wide pants.
- Final bag picture + expressions sheet regenerated after the mole shift
  and boot paint (all renders viewed).
- Texture paint counts asserted (buttons 466 > 0) before rendering.
- **Not yet committed:** all Sahil files above (and `coach`) are untracked
  in git as of writing.

## 11. Outfit variants (same Sahil, different clothes)

Five extra specs built the same way (same face/hair lift/leg widening/boot
paint; no henley buttons except the original). All are full cast members and
can be used by name in any plan:

| Variant | Shirt (catalog) | Pants (catalog) | Vibe |
|---|---|---|---|
| `sahil` (original) | Dad grey sweater `5163409072` + painted buttons/hem | Doctor black `10270598376` | faithful to the real photo |
| `sahil_midnight` | Kai mustard zip hoodie `2072082108` | Doctor black | colour-pop street |
| `sahil_denim` | Fogg sky-blue shirt `109463444481140` | Dad grey `7718540287` | light/uniform-like (logo patch on chest) |
| `sahil_teal` | Mom teal cable sweater `7602647632` | Doctor black | cozy colour knit |
| `sahil_formal` | Principal suit `11871465972` | Doctor black | sharp formal |
| `sahil_hoodie` | Ivy dark-teal hoodie `10837896774` | Dad grey | cozy street |

Lookbook sheet (dark backdrop): `sahil-outfits.png` (copies in the Windows
Default Project folder; individual renders `sahil-outfit-<variant>.png`).
Bag + watch picture props (§7) are used **only with the original grey henley
outfit** (`sahil`) — the variant lookbook renders are prop-free.

**Best aesthetic pick (2026-12-15 check):** `sahil_formal` — cleanest,
most premium look (black suit / white shirt contrast against the dark
backdrop, matches hair + boots). Best faithful everyday look remains the
original `sahil`; best colour pop is `sahil_midnight` (mustard zip).

## 10. Known limits

- Face is a flat-drawn classic texture — stylised, not the realistic face in
  the photos. Remy's fringe hides the brows, so expressions read mainly
  through eyes + mouth.
- Rebuilding from the spec alone loses §4–§5 edits (hair lift, wide legs,
  painted buttons/hem); expressions and the neutral face PNGs persist.
- Bag, teddy and watch exist only in the picture render (§7), not in videos.
- Sweater is Dad's light-grey catalog sweater — lighter than the real
  henley's lavender-grey, but the closest bundled match.

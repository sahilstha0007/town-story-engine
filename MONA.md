# Mona — how this character was made

Date: 2026-12-15 · Project: Town Story Engine (`/home/sahil/town-story-engine`, WSL Debian)

Mona is a custom **classic R6** female character made the same way as Sahil
([SAHIL.md](SAHIL.md)) and Prashna ([PRASHNA.md](PRASHNA.md)) — invented
(no reference photo supplied): glam blonde look, signature red dress,
with black-dress and street-crop variants. Tasteful fashion outfits only.

Final renders: `mona-outfits.png` lookbook (red / black / street),
individuals `mona-outfit-<variant>.png`, closes `mona-close-<variant>.png`
(Windows Default Project folder).

---

## 1. Final recipe (signature spec)

File: `avatars_classic/mona.json` (variants: `mona_gown`, `mona_pink`, `mona_denim`, `mona_hoodie`, `mona_street`)

```json
{
  "name": "mona",
  "role": "Mona",
  "height": 1.10,
  "body_colors": { "head": "#F5CDB0", "torso": "#F5CDB0", "left_arm": "#F5CDB0",
                   "right_arm": "#F5CDB0", "left_leg": "#F5CDB0", "right_leg": "#F5CDB0" },
  "face": "assets/generated/faces_classic/mona.png",
  "accessories": [5645317235],
  "outfit": {
    "top":    { "style": "dress", "color": "#8E1420", "trim": "#6E0E1C" },
    "bottom": { "style": "skirt", "color": "#8E1420", "shoes": "#141416", "sole": "#2A2A2E" }
  }
}
```

| Part | Source | Why |
|---|---|---|
| Skin | `#F5CDB0` (fair) | distinct from Sahil/Prashna |
| Height | `1.10` | adult woman |
| Hair | catalog `5645317235` = Skye's **Sam HairAccessory** (long blonde wavy), fringe-lifted (§4) | glam blonde look |
| Face | custom-drawn `mona.png` (§2) | glam makeup, red lips, beauty mark |
| Outfits | painted outfits + texture paint (§5) | red signature dress, black dress, street crop + jeans |

Cast count after adding Sahil + Prashna + their variants + Mona ×3: **49**.

## 2. Custom face (`assets/generated/faces_classic/mona.png`, 256×256)

PIL at 8× supersampling (2048² canvas, coords in 256-space ×8), downscaled;
also saved 1024² as `assets/generated/faces/mona.png`.

- **Brows:** glam arches `(82,68)-(102,60)-(124,64)` + mirror, width 5, `(60,42,28)`.
- **Eyeshadow:** soft mauve ellipses above both eyes, alpha ~85, drawn first.
- **Blush:** stronger pink concentric ellipses, alpha 16–24.
- **Eyes:** almond, light-brown iris `(120,80,45)`, black pupil + highlight,
  4px lid line, longer eyeliner wing (outer ±24, y87, width 3), faint lower lid.
- **Nose:** soft shadow line + nostril arc, low alpha.
- **Beauty mark:** one small mole on the viewer-left cheek at `(88,150)`, r≈1.9.
- **Lips:** glossy red closed smile — lip fill ellipse `(198,72,78)` +
  outline arc `(165,45,55)` + lower highlight.

## 3. Build

Same environment fixes as SAHIL.md §2 (venv python, Windows Roblox via
`LOCALAPPDATA` in WSL, Blender libs in `~/blender-libs`):

```python
import build_avatar
build_avatar.build("avatars_classic/mona.json", out_root="assets/avatars_classic")
```

## 4. Hair: Sam blonde, fringe lifted

Sam hair bbox (accessory local): `x −0.82..0.82, y −0.73..0.94, z −0.72..0.92`
— medium-long wavy blonde to the shoulders/chest. Built-asset deform
(same method as Remy fringe lift, SAHIL.md §4): front verts (`z < −0.55`,
`y < 0.45`) raised by `0.38 * clamp((0.45−y)/0.93)`, crown verts (`y > 0.95`)
flattened ×0.70. No tint (blonde is the point).

## 5. Outfit texture paint (built-only, after build)

Order: **build → hair lift → leg widen → texture paint → render**.

- **Leg widening:** dress variants `x ×1.28, z ×1.22`, shift `±0.12`
  (skirt flare); street variant `×1.15/×1.12`, shift `±0.10` (wide jeans). **Update 2026-12-15:** leg widening/shift later fully undone (inverse transform) — original leg centres/widths restored, flush under the torso; shoes repainted per outfit (black pumps / X-lace white sneakers).
- **Dresses:** raise the neckline to a narrow V (fabric where
  `|x| > clip((y−0.45)*0.38, 0, 0.28)`, `y > 0.45`, front faces only),
  repaint legs to `y > −0.78` in the dress colour (long skirt to the ankles),
  gold belt line at the waist (`−0.86 < y < −0.74` → `(180,150,80)`),
  shoes `y < −0.92` (black pumps `(16,16,20)`, sole `(42,42,48)`).
- **Street crop + jeans:** painter tee/jeans as-is, plus midriff skin painted
  on torso texels `y < −0.55` → `#F5CDB0` (crop-top gap above the jeans).

Mona's five dress/jacket/hoodie outfits above the last row are Prashna's
former variants transferred to Mona (per user request, except Prashna's
original polka dress which stays hers) — same configs, rebuilt on Mona's
face/hair/skin. `mona_street` (crop + jeans) is Mona's own and kept.

| Variant | Dress/top colour | Skirt/jeans paint | Shoes |
|---|---|---|---|
| `mona` (Red Dress) | red `#8E1420` | red `(142,20,32)` + gold belt | black pumps |
| `mona_gown` (Black Gown) | black `#121218` | black `(18,18,24)` + gold belt | white flats |
| `mona_pink` (Pink Polka) | pink `#C65D7A` | pink `(198,93,122)` + white polka dots | white flats |
| `mona_denim` (Denim Jacket) | jacket `#3A5A78`, white inner | painter only (jeans) | white sneakers |
| `mona_hoodie` (Street Hoodie) | hoodie `#17171C` | painter only (dark jeans) | white sneakers |
| `mona_street` (Crop + Jeans) | white tee `#F2F0EB` | jeans painter `#3A5A78` + midriff skin | white sneakers (painter) |

Shoes repainted per variant (2026-12-15): black pumps with toe highlight +
chunky sole + heel (dresses), white sneakers with black X-laces on the toe
front + sole (denim/hoodie/street) — flat colour bands alone read as hems,
not shoes.

Rasterise body-part meshes with the correct barycentric solve
(SAHIL.md §5.2). Painted counts (signature): skirt 290862, belt 13016,
shoes 44094 texels.

## 6. Lookbook renders (gold necklace is picture-only)

Solo renders via a patched `thumb_blender.py` copy (deleted after use) that
adds a **gold chain necklace**: torus `major 0.50, minor 0.042` at the neck
(torso-top centre from verts with `z > max_z − 0.45`), offset
`(0, +0.30, −0.35)`, rotation `(−0.60, 0, 0)`, scale `(1, 0.9, 1)`, gold
`(0.72,0.53,0.25)` metallic — included in the frame-fit points.
Settings: rest pose, res 900, samples 10, Eevee. The necklace is a Blender
picture prop only, not part of Mona's asset (in videos, use a scene prop).

**Best pick (2026-12-15 check):** `mona` (Red Dress) — the signature hot
party look (red + gold belt/chain against blonde hair); `mona_street` is
the best casual everyday look; `mona_gown` the elegant one.

## 7. Files created

| File | What |
|---|---|
| `avatars_classic/mona*.json` (6 outfit specs) | specs (§1, §5) |
| `assets/avatars_classic/mona*/avatar.json` | built rigs — hair lifted, legs widened |
| `assets/avatars_classic/mona*/body.png` | atlases with dress/skirt/belt/midriff painted |
| `assets/avatars_classic/mona*/face.png` | built neutral face |
| `assets/avatars_classic/mona*/acc_5645317235.png` | Sam hair texture |
| `assets/generated/faces_classic/mona.png` | neutral face 256² (§2) |
| `assets/generated/faces/mona.png` | neutral face 1024² |

## 8. Verification (2026-12-15)

- `make_video.py cast` → 49 characters, all three Monas present.
- Lookbook + closes viewed: blonde hair with eyes visible under the lifted
  fringe, red/black dresses with gold belts and chains, crop + jeans with
  midriff gap, white/black shoes at the hems.
- Texture paint counts asserted (>0) before rendering.
- **Not yet committed:** Mona files are untracked in git as of writing
  (same state as Sahil/Prashna files).

## 9. Known limits

- Invented character (no reference photo was supplied) — face/hair/outfits
  are a glam interpretation built from bundled parts.
- Flat-drawn classic face; dress silhouettes are texture on widened block
  legs, not cloth. Gold necklace is picture-only (§6).
- No Mona expressions yet (add `mona_<name>.png` faces like SAHIL.md §6
  if wanted).

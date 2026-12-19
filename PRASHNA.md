# Prashna — how this character was made

Date: 2026-12-15 · Project: Town Story Engine (`/home/sahil/town-story-engine`, WSL Debian)

Prashna is a custom **classic R6** character built the same way as Sahil
(see [SAHIL.md](SAHIL.md)) from the user's photos: a duo selfie with Sahil and
two solo night-street shots — long dark-brown hair, black polka-dot dress with
short puff sleeves, pearl necklace, white flat shoes.

Final renders: `prashna-full.png` / `prashna-close.png` (solo),
`sahil-prashna-duo.png` / `sahil-prashna-duo-close.png` (duo, with Sahil).

---

## 1. Final recipe (spec)

File: `avatars_classic/prashna.json`

```json
{
  "name": "prashna",
  "role": "Prashna",
  "height": 1.08,
  "body_colors": { "head": "#EFC9A8", "torso": "#EFC9A8", "left_arm": "#EFC9A8",
                   "right_arm": "#EFC9A8", "left_leg": "#EFC9A8", "right_leg": "#EFC9A8" },
  "face": "assets/generated/faces_classic/prashna.png",
  "accessories": [10154313766],
  "outfit": {
    "top":    { "style": "dress", "color": "#18181E", "trim": "#101014" },
    "bottom": { "style": "skirt", "color": "#18181E", "shoes": "#F2F0EB", "sole": "#D9D9D4" }
  }
}
```

| Part | Source | Why |
|---|---|---|
| Skin | `#EFC9A8` (light warm tan) | matches the photos |
| Height | `1.08` | adult woman, slightly shorter than Sahil (1.12) |
| Hair | catalog `10154313766` = **Nora's** long dark hair, darkened + front locks tucked (§4) | long past shoulders, dark brown |
| Outfit | painted outfit (`rbx/outfit.py` dress + skirt), then texture-painted (§5) | black polka-dot dress to the ankles, white flats |
| Face | custom-drawn `prashna.png` (§2) | arched brows, eyeliner eyes, pink lips, blush |

Cast count after adding her (and Sahil + his outfit variants): 41.

## 2. Custom face (`assets/generated/faces_classic/prashna.png`, 256×256)

PIL, 8× supersampling (2048² canvas, coords below in 256-space ×8), downscaled.
Saved also at 1024² as `assets/generated/faces/prashna.png`.

- **Brows:** thin arches, `(80,69)-(101,66)-(122,68)` and mirrored, width 4,
  `(45,32,24)`.
- **Blush:** soft concentric ellipses on both cheeks, `(233,145,130)` at
  alpha 14–18 (drawn before the eyes).
- **Eyes:** centres `(102,·)` / `(154,·)`; almond sclera, brown iris
  `(80,48,28)`, pupil, highlight; 4px upper-lid line plus a short eyeliner
  wing at the outer corner (outer ±19, y88, width 2); faint lower lid.
- **Nose:** soft shadow line + nostril arc, low alpha.
- **Lips:** closed gentle smile only (no filled lip blob — v1's filled oval
  rendered as a pink mouth blob): smile arc `[104,178,152,204]` width 4
  `(185,105,100)`, lower-lip arc `(222,155,145)` width 3.

No facial hair and no moles on Prashna (none were requested; add them to the
same texture if wanted, cf. SAHIL.md §3).

## 3. Build

```bash
export LOCALAPPDATA=/mnt/c/Users/gauta/AppData/Local   # WSL: find Windows Roblox
.venv/bin/python -c "import build_avatar; build_avatar.build('avatars_classic/prashna.json', out_root='assets/avatars_classic')"
```

Environment fixes (venv python, Blender libs) are in [SAHIL.md](SAHIL.md) §2.

## 4. Hair: Nora's, darkened, front locks tucked

Nora hair bbox (accessory local): `x −1.17..1.17, y −2.4..0.93, z −0.66..0.92`
— very long. Two built-asset edits in `avatar.json` (lost on plain rebuild):

```python
av["accessories"][0]["tint"] = [0.45, 0.38, 0.34]   # medium brown -> dark brown
for v in verts:                                     # tuck front locks behind shoulders
    if v[2] < -0.55 and v[1] < 0.10:
        v[2] += 0.78
        v[0] += 0.24 if v[0] >= 0 else -0.24
```

Unmodified, Nora's two front locks hung down the chest like ribbons and the
hair colour was too light/reddish. After tint + tuck: dark long hair behind
the shoulders with thin front strands at the chest sides, like the photos.
(Rosa's hair was the alternative tested for Sahil — long but with wiry front
curls; Nora reads straighter and matches Prashna's straight hair better.)

**Poke-through fix (final):** the tucked long panels still poked small
dark tips through clothing at the torso sides. Final built assets delete,
in order: (1) faces whose centroid is inside the torso box
(`|x|<1.02, −2.02<y<0.02, |z|<0.52`) with `|cx| > 0.82` (158 faces),
(2) same with `|cx| > 0.68` (170 more), (3) faces with any vertex inside the
box at the side waist (`|cx| > 0.85, cy < −0.3`, 44 faces), and
(4) front-draped faces below the neckline (`cz < −0.48, cy < −0.15`, 46 faces).
Kept: 1868 of 2286 faces — long hair preserved at sides/back, front strands
end cleanly at the chest, clothes poke-free in renders. (Earlier clamp-to-
surface and subdivide attempts distorted the coarse Nora mesh and were
discarded in favour of this targeted deletion.)

## 5. Dress texture paint (built-only, after build)

Order: **build → hair tint/tuck → leg widen → texture paint → render**.

- **Leg widening (skirt flare):** `Left/Right Leg` verts scale `x ×1.28`,
  `z ×1.22` about each leg centre + shift outward `±0.12`; normals renormalised. **Update 2026-12-15:** leg widening/shift later fully undone (inverse transform) — final legs are original width/centres, flush under the torso in one straight column; skirt/dress width comes from texture paint only. Shoes repainted per variant (flats / X-lace sneakers, §10 table).
- **Long skirt:** paint leg texels `y > −0.78` dress black `(20,20,26)`
  (overrides the painter's mid-thigh skirt cut) — dress to the ankles.
- **Polka dots** on torso, skirt and sleeve regions: grid spacing `0.16`,
  radius `0.018` (leg-local units), colour `(235,232,225)`. Coordinates per
  face plane: front/back faces use `(x, y)`, side faces use `(z, y)`.
  V1 dots (spacing 0.24, radius 0.038) rendered as big Minnie-style spots;
  the smaller/denser v2 dots match the photos' tiny speckle pattern.
- **Raised neckline:** on torso front faces, paint fabric above the painter's
  scoop except a narrowing V: fabric where `|x| > clip((y−0.45)*0.38, 0, 0.28)`,
  `y > 0.45`. (The pearl necklace in renders covers the centre scoop.)
- **White flats:** leg texels `y < −0.92` → `(242,240,235)`, sole `y < −0.96`
  → `(205,205,200)`.

Rasterise with the **correct barycentric solve** (SAHIL.md §5.2 — same math
as `rbx/outfit.py:144–146`; copy it exactly). Painted counts (final build):
torso dots 6420, skirt 290862, leg dots 7624, sleeve dots 3024, shoes 3600. Shoes repainted per variant (2026-12-15): white flats with toe highlight +
sole line (original/sweater/denim dress), white sneakers with black X-laces on
the toe front + sole (tee/pink hoodie/sport) — like coach's sneakers, not flat bands.

## 6. Solo + duo picture renders (props are picture-only)

Solo: standard `bounce/tools/thumb.py` render mode (rest pose), 900×1200 +
1200² close — `prashna-full.png` / `prashna-close.png`.

Duo (`sahil-prashna-duo.png` 1200×744 landscape + square close): custom bake
with both actors, then a patched `thumb_blender.py` copy
(`bounce/tools/thumb_duo_tmp.py`, deleted after use) whose render branch:

- builds Sahil at `(-2.3, 0)` and Prashna at `(2.3, 0)` — must pass explicit
  build locations, the default builds both at the origin (overlap);
- adds Sahil's bag + watch and Prashna's **pearl necklace**:
  torso-top centre averaged from verts with `z > max_z − 0.45`
  (`NECK_POINT (2.348, −0.021, 3.972)` in the final render), torus
  `major 0.50, minor 0.042` at `centre + (0, +0.30, −0.35)`,
  rotation `(-0.60, 0, 0)`, scale `(1, 0.9, 1)`, pearl white `(0.92,0.90,0.84)`;
- frames both rigs + props together; check `THUMBS DONE` in the log.

Bag/watch/necklace are render-only props (Blender), not part of either
character asset — in videos they would need scene props.

## 7. Files created

| File | What |
|---|---|
| `avatars_classic/prashna.json` | spec (§1) incl. `_note` rebuild warning |
| `assets/avatars_classic/prashna/avatar.json` | built rig — hair tinted/tucked, legs widened |
| `assets/avatars_classic/prashna/body.png` | dress atlas with dots/neckline/skirt/shoes painted |
| `assets/avatars_classic/prashna/face.png` | built copy of the neutral face |
| `assets/avatars_classic/prashna/acc_10154313766.png` | Nora hair texture |
| `assets/generated/faces_classic/prashna.png` | neutral face 256² (§2) |
| `assets/generated/faces/prashna.png` | neutral face 1024² |

## 8. Verification (2026-12-15)

- `make_video.py cast` → 41 characters, `prashna — Prashna` present.
- Solo full + close renders viewed vs the photos: dark long hair, small
  polka dots, soft lips/blush, white shoes at the hem.
- Duo renders viewed: side-by-side Sahil + Prashna, bag between them,
  pearl necklace visible on her chest, no limb overlap after spacing fix.
- Texture paint counts asserted (>0) before rendering.
- **Not yet committed:** Prashna files (like all SAHIL.md files) are
  untracked in git as of writing.

## 9. Known limits

- Flat-drawn classic face, stylised as with every character here.
- Dress is texture on blocky legs — silhouette is a wide column skirt, not cloth.
- No expressions yet for Prashna (add `prashna_<name>.png` faces like
  SAHIL.md §6 if wanted); generic expression names would replace her face.
- Necklace/bag/watch are picture-only (§6).

## 10. Outfit variants — dresses moved to Mona, casuals for Prashna

Prashna's earlier hot-outfit variants (red dress, black gown, pink polka,
denim jacket, street hoodie) were **transferred to Mona** (except the first,
her original polka dress, which stays Prashna's signature) so the two
characters look clearly different: Mona = blonde glam dresses, Prashna =
dark hair + polka signature + casuals. The transferred specs/assets live
under `mona_red`-equivalent slugs on Mona (`mona`, `mona_gown`, `mona_pink`,
`mona_denim`, `mona_hoodie` — see MONA.md); Prashna's old variant files were
deleted in the swap. Cast count after the swap: 52.

Prashna's current outfits (all same face/hair §2–§4, painter + texture paint
as in §5):

| Variant | Outfit (painter) | Texture paint | Shoes |
|---|---|---|---|
| `prashna` (original) | dress + skirt, black `#18181E` | white polka dots, raised V neckline | white flats |
| `prashna_tee` | tee `#F2F0EB` + jeans `#33456B` | painter only | white sneakers |
| `prashna_sweater` | sweater `#D8C9A8` + skirt black | long skirt paint to `y=−0.78` | white flats |
| `prashna_denimdress` | dress `#3A5A78` + skirt | skirt paint to `y=−0.20` (mini dress, bare legs below) | white flats |
| `prashna_pinkhoodie` | hoodie `#D97A9C` + jeans `#23232E` | painter only | white sneakers |
| `prashna_sport` | tee `#7FC8A9` + shorts `#23232E` | painter only | white sneakers |

Lookbook: `prashna-outfits.png` (pearl necklace picture prop on all panels).
Best casual pick (2026-12-15): `prashna_tee` (clean everyday), with
`prashna_denimdress` the best casual-dress look.

## 11. Prashna expressions

Six funny expressions, same system as Sahil's (SAHIL.md §6), drawn at 8×
supersample and saved at 1024² (`assets/generated/faces/prashna_<name>.png`,
what video rendering loads) + 256² (`faces_classic/`):

| Expression | Design |
|---|---|
| `prashna_laugh` | raised brows, closed happy-crescent eyes, big open laughing mouth + tongue, stronger blush |
| `prashna_happy` | raised brows, open eyes, wide toothy grin |
| `prashna_shock` | high brows, wide round eyes, small "o" mouth |
| `prashna_wink` | uneven brows, one open eye + wink arc, tongue out below-left of the smile |
| `prashna_angry` | inner-down brows, half-lidded eyes (skin lid patch), flat grimace teeth |
| `prashna_sleepy` | droopy brows, closed sleepy-arc eyes, tiny wavy mouth |

Use in a plan: `{"who": "prashna", "do": "face", "face": "prashna_laugh", "at": "w3"}`
(generic names like `"happy"` would replace her whole face). Contact sheet:
`prashna-expressions.png` (Windows Default Project folder), individual
renders `prashna-expr-<name>.png`.

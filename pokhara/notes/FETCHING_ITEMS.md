# Fetching Roblox Items and Avatars — 2026-12-25

How to get Marketplace items (hair, bows, clothes, accessories, full avatars) into this
workspace, pick the good ones from a thumbnail sheet, and use the real mesh in a build —
the same pipeline that produced `dalli_hair_a` and the other avatars in
`~/town-story-engine/assets/avatars_classic/`.

## What "fetching" produces

Per item, a folder `assets/avatars_classic/<name>/` containing:

- `avatar.json` — item/accessory records (id, verts, faces, uvs, texture filename)
- the texture PNG(s) the item uses (e.g. `acc_132777036201905.png` for Dalli's hair)

That format is what the build reads: e.g. Dalli's hair config points at
`from_avatar="dalli_hair_a", id=132777036201905`, and Prashna's hair at
`from_avatar="lily", id=76933646020995` (`tools/r15_female.py`).

Note the difference: a **thumbnail** (preview picture from the catalog) is only for
choosing. A **fetch** downloads the actual mesh + texture so it can be rendered or rebuilt.

## Method 1 — by ID (fastest, proven)

You paste catalog asset IDs; each ID is downloaded as mesh + texture into
`assets/avatars_classic/<name>/`.

Example — the black-bow sheet (IDs as printed under each thumbnail):

```
105480849917740  1060267266508843  108703582295129  11427625272452
87728534667677   109204645564715   109942794790862  123720930851998
```

Give the agent chosen IDs like: *"fetch 105480849917740 and 87728534667677"* → it downloads
both, attaches one to a character if asked, and renders it for approval. Nothing is added
to a character without your pick.

## Method 2 — by keyword search (proven in this repo)

Search the catalog first, look at a thumbnail sheet, then fetch the winners (Method 1).

- Search endpoint already used in this repo:
  `https://catalog.roblox.com/v1/search/items/details?Category=3&Subcategory=<n>&Keyword=<word>&Limit=10`
  (`tools/classic_cast.py`, `tools/make_cast.py` — `search()` / `pick()` helpers)
- Example ask: *"search 'black bow', make a sheet"* → agent returns a labelled contact
  sheet (one thumbnail per result, asset ID printed underneath — exactly the bow sheet
  format) → you reply with the IDs you like.

## Method 3 — thumbnail contact sheet (for picking)

How a sheet like the bow image is made:

1. For each candidate asset ID, download its catalog thumbnail image.
2. Tile the thumbnails into a grid with PIL, printing the asset ID under each cell.
3. You pick by number; only picked IDs go to Method 1 (no wasted mesh downloads).

## Method 4 — by avatar / username (available, not yet tested here)

Fetch what a user/avatar is wearing, then reuse individual pieces. Use the
`roblox-avatar-appearance` skill for this (its catalog-API pipeline sources and validates
clothing, hair, and faces from Marketplace); load it first and test on one avatar before
batch use. The two proven methods above are the default until that test passes.

## Standard workflow

1. **Search** by keyword (Method 2) or supply IDs (Method 1).
2. **Sheet review** — pick IDs from the thumbnail contact sheet.
3. **Fetch** mesh + texture per ID into `assets/avatars_classic/<name>/`.
4. **Verify** — build/attach and render (front, 3/4, back); check scale, pivot, normals,
   UVs, triangle count (`scenario-roblox-assets` skill covers Studio import + validation:
   studs scale, triangle budgets, non-watertight meshes, SurfaceAppearance/PBR).
5. **Keep or reject** — rejected fetches stay as loose folders; only approved items get
   referenced from a character config (`from_avatar` + `id`).

## Skills for this job

| Skill | Use |
|---|---|
| `roblox-avatar-appearance` | Catalog sourcing pipeline: search, validate, render-pick items (load for Method 4) |
| `scenario-roblox-assets` | Bringing fetched items into Studio/validation (scale, tris, watertightness, textures) |
| `hair-groom`, `scenario-blender-hair`, `blender-hair-grooming` | Working on fetched hair meshes (sculpt, groom, fix) |
| `watch` | Learning a technique from a supplied video link (frames + transcript) |
| `find-skills` | Finding/installing a skill for a new item type |

## Troubleshooting

- **Thumbnail exists but mesh fetch fails:** item may be off-sale, private, or broken —
  pick another ID from the sheet.
- **Sheet looks wrong/unrelated:** keyword too broad; narrow it (add material/style words,
  e.g. *"black lace bow goth"*).
- **Fetched mesh renders inside-out, huge, or tiny:** orientation/scale fix at verify step
  (step 4) before attaching — do not ship unviewed fetches.
- **Rate limits:** fetch in small batches (a sheet of ~30, then fetch the ~5 picked).

## Rights note

Fetching a thumbnail/mesh for reference and render-checking is one thing; shipping another
creator's UGC mesh in a released game is another. Keep fetched items for study/prototyping
unless you have the rights or the item's terms allow reuse.

## One-command tool (town-story-engine)

`~/town-story-engine/tools/fetch_items.py` — reusable from any project/perspective:

```bash
python3 tools/fetch_items.py search --category Clothing --subcategory Dresses --keyword "black dress"
python3 tools/fetch_items.py sheet --keyword "cute face" --category Accessories --subcategory Face --out refs.png
python3 tools/fetch_items.py fetch 105480849917740 --name bow_gem   # -> assets/avatars_classic/bow_gem/
```

Handles MeshPart + classic SpecialMesh accessories, Draco v7 meshes (optional
`pip install --user DracoPy`), face/shirt/pants templates, and layered-clothing
`SurfaceAppearance.ColorMap` textures; anything unrecognised is saved raw with a
`meta.json` explanation. Verts are stored handle-local — place with the layer
`offset`/`scale` in the character config (see meta attachments for hints).
Verified Dec 2026: bow 105480849917740 (3,866 tris, rendered on-head), face
16549269226, dress 75759073335202.

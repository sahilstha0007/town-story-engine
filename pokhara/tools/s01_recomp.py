import os
from PIL import Image

TEX = os.path.expanduser("~/town-story-engine/assets/textures")
KINDS = ["plaster", "rooftile", "terracotta", "woodplank", "tin", "pebbles", "moss_stone"]
SUF = ["_col", "_nrm", "_rough"]
before = after = 0
for k in KINDS:
    for s in SUF:
        p = os.path.join(TEX, k + s + ".jpg")
        b = os.path.getsize(p); before += b
        im = Image.open(p).convert("RGB")
        im.save(p, "JPEG", quality=84 if s != "_col" else 88, optimize=True, subsampling=2)
        a = os.path.getsize(p); after += a
        print(f"{k+s}: {b//1024} -> {a//1024} KB  {im.size}")
print("total MB", round(before / 1e6, 1), "->", round(after / 1e6, 1))

# 3x3 tiling check sheet: each family col tiled 3x3 at 280 px per tile -> 840 px per family, downsample to 280
tile = 96
out = Image.new("RGB", (tile * 3 * 4, tile * 3 * 2), (25, 25, 25))
for i, k in enumerate(KINDS):
    im = Image.open(os.path.join(TEX, k + "_col.jpg")).convert("RGB").resize((tile, tile), Image.LANCZOS)
    cx, cy = (i % 4) * tile * 3, (i // 4) * tile * 3
    for dx in range(3):
        for dy in range(3):
            out.paste(im, (cx + dx * tile, cy + dy * tile))
out.save(r"C:\Users\gauta\AppData\Local\Temp\opencode\s01_tile_sheet.jpg", quality=90)
print("sheet", out.size)

"""S01 proofs: swatches_dusk.jpg (labelled swatch render) + texture_sheet.jpg (families + 3x3 tiling)."""
import os
from PIL import Image, ImageDraw, ImageFont

T = "/home/sahil/town-story-engine/pokhara/tmp"
TEX = os.path.expanduser("~/town-story-engine/assets/textures")
OUT = os.path.join(T, "renders", "s01_proof")
os.makedirs(OUT, exist_ok=True)


def font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


# ---- 1. swatches_dusk.jpg: rendered swatch wall (graded) + label strip
im = Image.open(os.path.join(T, "renders", "s01_swatch_g", "0001.png")).convert("RGB")
top = im.crop((0, 30, im.width, 412))
f = font(15)
# 1600 px = 27.2 m ortho span, centre x=0 at px 800; panels 3.24 m apart (3.1 wide)
rows = [
    ["plaster ochre", "plaster teal", "plaster white", "plaster rose", "brick", "slate (rooftile)",
     "tile (terracotta)", "tin (corrugated)"],
    ["woodplank timber", "woodplank dark", "woodplank wood", "stone", "lightstone", "pebbles (shore)",
     "moss_stone", "plaster wall"],
]
pxm = im.width / 27.2
out2 = Image.new("RGB", (im.width, top.height + 26 + 2 * 22 + 8), (18, 18, 20))
out2.paste(top, (0, 26))
d2 = ImageDraw.Draw(out2)
for r, row in enumerate(rows):
    y = 4 if r == 0 else 26 + top.height + 4 + r * 22
    for c, name in enumerate(row):
        x = 800 + (c - 3.5) * 3.24 * pxm
        w = d2.textlength(name, font=f)
        d2.text((x - w / 2, y), name, font=f, fill=(240, 236, 228))
out2.save(os.path.join(OUT, "swatches_dusk.jpg"), quality=90)
print("swatches_dusk.jpg", out2.size)

# ---- 2. texture_sheet.jpg: new CC0 families (col, 3x3 col, nrm, rough) + existing root families 3x3
NEW = ["plaster", "rooftile", "terracotta", "woodplank", "tin", "pebbles", "moss_stone"]
OLD = ["brick", "slate", "wood", "stone", "concrete", "dirt", "grass", "asphalt"]
CELL, LBL, PAD = 200, 30, 8


def tile3(path, cell):
    t = Image.open(path).convert("RGB").resize((cell // 3, cell // 3), Image.LANCZOS)
    o = Image.new("RGB", (cell, cell))
    for dx in range(3):
        for dy in range(3):
            o.paste(t, (dx * (cell // 3), dy * (cell // 3)))
    return o


def one(path, cell):
    return Image.open(path).convert("RGB").resize((cell, cell), Image.LANCZOS)


cols = 4
W = cols * (CELL + PAD) + PAD
H = LBL + len(NEW) * (CELL + LBL + PAD) + PAD + LBL + (LBL + CELL + PAD) * 2 + PAD
sheet = Image.new("RGB", (W, H), (22, 22, 24))
dr = ImageDraw.Draw(sheet)
fh = font(17)
fl = font(13)
dr.text((PAD, 4), "S01 CC0 families (2K): colour | colour 3x3 (seam check) | normal | roughness", font=fh,
        fill=(245, 240, 230))
used = set()


def put(img, c, y):
    used.add((c, y))
    sheet.paste(img, (PAD + c * (CELL + PAD), y + LBL))


y = LBL + PAD
for k in NEW:
    dr.text((PAD, y + 6), k, font=fl, fill=(240, 236, 228))
    put(one(os.path.join(TEX, k + "_col.jpg"), CELL), 0, y)
    put(tile3(os.path.join(TEX, k + "_col.jpg"), CELL), 1, y)
    put(one(os.path.join(TEX, k + "_nrm.jpg"), CELL), 2, y)
    put(one(os.path.join(TEX, k + "_rough.jpg"), CELL), 3, y)
    y += CELL + LBL + PAD

dr.text((PAD, y + 4), "Existing root families kept (colour 3x3 seam check)", font=fh, fill=(245, 240, 230))
y += LBL
for i, k in enumerate(OLD):
    c, r = i % 4, i // 4
    yy = y + r * (CELL + LBL + PAD)
    dr.text((PAD + c * (CELL + PAD), yy + 6), k, font=fl, fill=(240, 236, 228))
    put(tile3(os.path.join(TEX, k + "_col.jpg"), CELL), c, yy)
sheet = sheet.crop((0, 0, W, y + 2 * (CELL + LBL + PAD) + PAD))
sheet.save(os.path.join(OUT, "texture_sheet.jpg"), quality=88)
print("texture_sheet.jpg", sheet.size)

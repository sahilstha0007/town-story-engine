import os
from PIL import Image, ImageChops

T = "/home/sahil/town-story-engine/pokhara/tmp"
OUT = os.path.join(T, "renders", "s00_proof")
os.makedirs(OUT, exist_ok=True)


def diff(a, b, label):
    ia = Image.open(os.path.join(T, a)).convert("RGB")
    ib = Image.open(os.path.join(T, b)).convert("RGB")
    d = ImageChops.difference(ia, ib)
    bbox = d.getbbox()
    mx = max(c[1] for c in d.getextrema()) if bbox else 0
    n = sum(1 for px in d.getdata() if px != (0, 0, 0)) if bbox else 0
    print(label, "size", ia.size, ib.size, "maxdiff", mx, "ndiff", n)


diff("classroom_head/frames/0001.png", "classroom_s2/frames/0001.png", "classroom HEAD vs S2:")
diff("maze_exit_head/frames/0001.png", "maze_exit_s2/frames/0001.png", "maze_exit HEAD vs S2:")

# A/B: S1 (dusk_real, top) vs S00 (box-projected mats, bottom), vivid-graded
pairs = [
    ("shot1 f12", "s1_v9_g/0012.png", "s00_s1_g/0012.png"),
    ("shot3 f20", "s3_final_g/0020.png", "s00_s3_g/0020.png"),
    ("shot6 f24", "base_s3_g/0020.png", "s00_s6_g/0024.png"),
]
W, H = 270, 480
sheet = Image.new("RGB", (W * 3, H * 2), (20, 20, 20))
for i, (_name, a, b) in enumerate(pairs):
    for j, rel in enumerate((a, b)):
        p = os.path.join(T, rel)
        if not os.path.exists(p):
            print("missing", rel)
            continue
        im = Image.open(p).convert("RGB").resize((W, H))
        sheet.paste(im, (i * W, j * H))
sheet.save(os.path.join(OUT, "ab_sheet.jpg"), quality=88)
print("ab saved", sheet.size)

# crops from the S00 graded frames
crops = [
    ("s00_s3_g/0020.png", (40, 240, 420, 520)),   # slate roof + plaster + timber
    ("s00_s3_g/0020.png", (100, 540, 420, 780)),  # brick/stone plinth + wall base
    ("s00_s4_g/0048.png", (200, 220, 540, 620)),  # red brick wall + tin roof + stone base
    ("s00_s6_g/0024.png", (40, 560, 500, 900)),   # lake water depth/roughness + jetty
]
cw, ch = 340, 280
cs = Image.new("RGB", (cw * 2, ch * 2), (20, 20, 20))
for i, (rel, box) in enumerate(crops):
    im = Image.open(os.path.join(T, rel)).convert("RGB").crop(box)
    im = im.resize((cw, ch))
    cs.paste(im, ((i % 2) * cw, (i // 2) * ch))
cs.save(os.path.join(OUT, "crops.jpg"), quality=90)
print("crops saved", cs.size)

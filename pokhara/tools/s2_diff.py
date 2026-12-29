from PIL import Image, ImageChops
import os

T = "/home/sahil/town-story-engine/pokhara/tmp/renders"


def diff(a, b, label):
    ia = Image.open(os.path.join(T, a)).convert("RGB")
    ib = Image.open(os.path.join(T, b)).convert("RGB")
    d = ImageChops.difference(ia, ib)
    bbox = d.getbbox()
    mx = max(c[1] for c in d.getextrema()) if bbox else 0
    n = sum(1 for px in d.getdata() if px != (0, 0, 0)) if bbox else 0
    print(label, "bbox", bbox, "maxdiff", mx, "ndiff", n)


diff("classroom_head/frames/0001.png", "classroom_s2/frames/0001.png", "classroom HEAD vs S2:")
diff("maze_exit_head/frames/0001.png", "maze_exit_s2/frames/0001.png", "maze_exit HEAD vs S2:")

# crop sheet from s2_s3 / s2_s6 / s2_s1 (graded) for gate close-ups
srcs = [
    ("s2_s3_g/0020.png", (120, 430, 420, 700)),   # slate roof + plaster wall + timber
    ("s2_s3_g/0020.png", (110, 640, 430, 860)),   # stone base grime + grass
    ("s2_s4_g/0048.png", (0, 0, 540, 960)),
    ("s2_s6_g/0024.png", (120, 560, 460, 800)),   # lake + kerb
]
sheet = Image.new("RGB", (900, 520), (20, 20, 20))
x = 0
for i, (rel, box) in enumerate(srcs[:3]):
    p = os.path.join(T, rel)
    if not os.path.exists(p):
        print("missing", rel)
        continue
    im = Image.open(p).convert("RGB").crop(box)
    im.thumbnail((300, 480))
    sheet.paste(im, (i * 300, 0))
for i, (rel, box) in enumerate(srcs[3:]):
    p = os.path.join(T, rel)
    if os.path.exists(p):
        im = Image.open(p).convert("RGB").crop(box)
        im.thumbnail((300, 200))
        sheet.paste(im, (i * 300, 500 - im.size[1]))
sheet.save(os.path.join(T, "s2_crops.jpg"), quality=90)
print("crops ok")

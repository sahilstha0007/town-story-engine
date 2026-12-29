from PIL import Image
import os

T = "/home/sahil/town-story-engine/pokhara/tmp/renders"
pairs = [
    ("s1", "s1_v9_g/0012.png", "s2_s1_g/0012.png"),
    ("s3", "s3_final_g/0020.png", "s2_s3_g/0020.png"),
    ("s6", "base_s3_g/0020.png", "s2_s6_g/0024.png"),
]
W, H = 270, 480
sheet = Image.new("RGB", (W * 3, H * 2), (20, 20, 20))
for i, (name, a, b) in enumerate(pairs):
    for j, rel in enumerate((a, b)):
        p = os.path.join(T, rel)
        if os.path.exists(p):
            im = Image.open(p).convert("RGB").resize((W, H))
            sheet.paste(im, (i * W, j * H))
        else:
            print("missing", rel)
sheet.save(os.path.join(T, "s2_ab.jpg"), quality=88)
print("ok")

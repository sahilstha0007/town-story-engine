"""S01 A/B sheet: S00 (materials v1) top vs S01 (PBR families) bottom, vivid-graded ambience frames."""
import os
from PIL import Image, ImageDraw, ImageFont

T = "/home/sahil/town-story-engine/pokhara/tmp"
OUT = os.path.join(T, "renders", "s01_proof")
os.makedirs(OUT, exist_ok=True)
pairs = [("shot 1 f12", "s00_s1_g/0012.png", "s01_s1_g/0012.png"),
         ("shot 3 f20", "s00_s3_g/0020.png", "s01_s3_g/0020.png"),
         ("shot 4 f48", "s00_s4_g/0048.png", "s01_s4_g/0048.png"),
         ("shot 6 f24", "s00_s6_g/0024.png", "s01_s6_g/0024.png")]
W, H = 270, 480
sheet = Image.new("RGB", (W * 4, H * 2), (20, 20, 20))
for i, (_n, a, b) in enumerate(pairs):
    for j, rel in enumerate((a, b)):
        im = Image.open(os.path.join(T, rel)).convert("RGB").resize((W, H), Image.LANCZOS)
        sheet.paste(im, (i * W, j * H))
sheet.save(os.path.join(OUT, "ab_sheet.jpg"), quality=88)
print("ab_sheet.jpg", sheet.size)

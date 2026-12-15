"""Generate Nepali sign boards + Dhaka pattern textures (2026-12-15, see NEPALI_TOWN.md).

    .venv/bin/python tools/make_np_assets.py

Writes assets/signs/np_<name>.png (boards with Devanagari text via Noto Sans Devanagari,
assets/fonts/NotoSansDevanagari.ttf) and assets/textures/dhaka_topi.png (Dhaka diamond
pattern for the topi accessory texture).
"""
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "assets", "fonts", "NotoSansDevanagari.ttf")
SIGNS = os.path.join(ROOT, "assets", "signs")
TEX = os.path.join(ROOT, "assets", "textures")


def dhaka_row(d, y, w, cols=("#F39C12", "#F5E9D0", "#0E7C7B")):
    """A row of small diamonds along a border."""
    s = 17
    for i, x in enumerate(range(s, w, s * 2)):
        c = cols[i % len(cols)]
        d.polygon([(x, y - s // 2), (x + s // 2, y), (x, y + s // 2), (x - s // 2, y)], fill=c)


def sign(name, text, bg, fg="#F8F3E8", sub=None):
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    d.rectangle([10, 10, W - 11, H - 11], outline=fg, width=6)
    dhaka_row(d, 42, W)
    dhaka_row(d, H - 42, W)
    font = ImageFont.truetype(FONT, 150)
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((W - tw) / 2 - bbox[0], (H - th) / 2 - bbox[1] - 6), text, fill=fg, font=font)
    if sub:
        f2 = ImageFont.truetype(FONT, 54)
        b2 = d.textbbox((0, 0), sub, font=f2)
        d.text(((W - (b2[2] - b2[0])) / 2 - b2[0], H - 118), sub, fill=fg, font=f2)
    path = os.path.join(SIGNS, "np_%s.png" % name)
    img.save(path)
    print("sign", path)


def dhaka_pattern():
    """512x256 repeating stepped-diamond Dhaka weave (black/red/orange/cream)."""
    W, H = 512, 256
    img = Image.new("RGB", (W, H), "#5C1420")
    d = ImageDraw.Draw(img)
    cols = ["#F39C12", "#F5E9D0", "#D6493B", "#0E7C7B"]
    for row in range(0, H, 64):
        off = 32 if (row // 64) % 2 else 0
        for i, x in enumerate(range(-32 + off, W + 32, 64)):
            c = cols[(i + row // 64) % len(cols)]
            s = 46
            d.polygon([(x, row - s // 2), (x + s // 2 - 8, row), (x, row + s // 2), (x - s // 2 + 8, row)], fill=c)
            d.polygon([(x, row - 12), (x + 12, row), (x, row + 12), (x - 12, row)], fill="#F5E9D0")
            d.ellipse([x - 4, row - 4, x + 4, row + 4], fill="#2A2A2E")
    for y in (0, 64, 128, 192, 255):
        d.line([(0, y), (W, y)], fill="#F5E9D0", width=3)
    path = os.path.join(TEX, "dhaka_topi.png")
    img.save(path)
    print("dhaka", path)


def main():
    os.makedirs(SIGNS, exist_ok=True)
    os.makedirs(TEX, exist_ok=True)
    sign("chiya", "चिया पसल", "#A61C24")
    sign("kirana", "किराना पसल", "#1D4E9E", fg="#F2C230")
    sign("momo", "मम", "#14532D", sub="तातो मम")
    sign("vidyalaya", "विद्यालय", "#F2EDE4", fg="#A61C24")
    sign("office", "कार्यालय", "#334155")
    sign("lodge", "चिया घर", "#14532D")
    sign("pahad", "पहाड दृश्य", "#1D4E9E", fg="#F2C230")
    sign("basantapur", "बसन्तपुर", "#A61C24")
    sign("buspark", "बस पार्क", "#1D4E9E", fg="#F2C230")
    sign("pokhara", "पोखरा", "#0E7C7B")
    sign("bhaktapur", "भक्तपुर", "#7A2E22")
    sign("lumbini", "लुम्बिनी", "#7A2E22", fg="#F2C230")
    sign("chitwan", "चितवन", "#14532D")
    sign("saraswati", "सरस्वती मन्दिर", "#F2EDE4", fg="#A61C24")
    dhaka_pattern()


if __name__ == "__main__":
    main()

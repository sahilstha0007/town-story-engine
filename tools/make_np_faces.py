"""Custom faces for the Nepali cast (2026-12-15, see NEPALI_TOWN.md + SAHIL.md §3 method).

    .venv/bin/python tools/make_np_faces.py

Draws each character at 8x supersampling (256-space design, wide-set features), neutral
plus 6 funny expressions, saved at 1024 (assets/generated/faces/, what video loads)
and 256 (assets/generated/faces_classic/, what the avatar build embeds).
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SS = 8
EXPRS = ("angry", "happy", "laugh", "shock", "sleepy", "wink")


class Ctx:
    def __init__(self):
        self.img = Image.new("RGBA", (256 * SS, 256 * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def line(self, pts, fill, width=3):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=fill, width=max(1, int(width * SS)))

    def poly(self, pts, fill, outline=None, width=2):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill,
                       outline=outline, width=max(1, int(width * SS)) if outline else 1)

    def ellipse(self, box, fill, outline=None, width=2):
        self.d.ellipse([box[0] * SS, box[1] * SS, box[2] * SS, box[3] * SS], fill=fill,
                       outline=outline, width=max(1, int(width * SS)) if outline else 1)

    def arc(self, box, a0, a1, fill, width=3):
        self.d.arc([box[0] * SS, box[1] * SS, box[2] * SS, box[3] * SS], a0, a1,
                   fill=fill, width=max(1, int(width * SS)))

    def done(self):
        return self.img.resize((256, 256), Image.LANCZOS)


def _eye(c, cfg, cx, expr, side):
    """One eye. side=-1 left (viewer), +1 right. cfg: eye_w, iris colour, eyeliner."""
    w = cfg["eye_w"]
    sclera = (247, 243, 238, 255)
    if expr == "laugh" or (expr == "wink" and side < 0):
        c.arc([cx - 16, 84, cx + 16, 112], 180, 360, fill=(40, 28, 20, 255), width=5)   # happy closed arc
        return
    if expr == "shock":
        c.ellipse([cx - 17, 78, cx + 17, 120], fill=sclera)
        c.ellipse([cx - 7, 92, cx + 7, 106], fill=cfg["iris"] + (255,))
        c.ellipse([cx - 2, 94, cx + 2, 98], fill=(20, 14, 10, 255))
        return
    c.poly([(cx - w, 102), (cx - w * 0.5, 84), (cx + w * 0.5, 83), (cx + w, 94),
            (cx + w * 0.75, 112), (cx, 118), (cx - w * 0.75, 114)], fill=sclera)
    c.ellipse([cx - 13, 86, cx + 13, 114], fill=cfg["iris"] + (255,))
    c.ellipse([cx - 6, 93, cx + 6, 109], fill=(18, 12, 9, 255))
    c.ellipse([cx + 2, 90, cx + 8, 96], fill=(255, 255, 255, 255))
    lid_y = 88 if expr == "angry" else 84
    c.line([(cx - w, 100), (cx - w * 0.5, lid_y), (cx + w * 0.5, lid_y - 1), (cx + w, 96)],
           fill=(40, 28, 20, 255), width=5)                                              # upper lid
    if cfg.get("eyeliner"):
        c.line([(cx + side * w, 96), (cx + side * (w + 9), 88)], fill=(30, 20, 14, 255), width=3)
    if expr == "sleepy":
        c.line([(cx - w * 0.8, 104), (cx + w * 0.8, 104)], fill=(40, 28, 20, 220), width=4)
    else:
        c.line([(cx - w * 0.6, 116), (cx + w * 0.6, 116)], fill=(120, 90, 70, 140), width=2)


def _brows(c, cfg, expr):
    col = cfg["brow"] + (255,)
    (x0a, x0b), (x1a, x1b) = cfg["brow_x"]
    y = cfg["brow_y"]
    wdt = cfg["brow_w"]
    if expr == "angry":
        c.line([(x0a, y - 2), (x0b, y + 10)], fill=col, width=wdt)         # inner ends down (viewer-left brow)
        c.line([(x1a, y + 10), (x1b, y - 2)], fill=col, width=wdt)
    elif expr == "shock":
        c.line([(x0a, y - 12), (x0b, y - 12)], fill=col, width=wdt)
        c.line([(x1a, y - 12), (x1b, y - 12)], fill=col, width=wdt)
    elif cfg.get("arch"):
        for (a, b) in ((x0a, x0b), (x1a, x1b)):
            mid = (a + b) / 2
            c.line([(a, y + 3), (mid, y - 5), (b, y + 2)], fill=col, width=wdt)
    else:
        c.line([(x0a, y), (x0b, y)], fill=col, width=wdt)
        c.line([(x1a, y), (x1b, y)], fill=col, width=wdt)


def _mouth(c, cfg, expr):
    col = cfg["lip"] + (255,)
    if expr == "angry":
        c.line([(108, 196), (148, 196)], fill=col, width=5)
    elif expr == "laugh":
        c.ellipse([96, 176, 160, 216], fill=(96, 44, 38, 255))
        c.ellipse([112, 198, 144, 214], fill=(205, 110, 105, 255))        # tongue
        c.poly([(104, 178), (152, 178), (152, 188), (104, 188)], fill=(250, 248, 244, 255))
    elif expr == "shock":
        c.ellipse([118, 184, 138, 208], fill=(80, 36, 32, 255))
    elif expr == "sleepy":
        c.line([(116, 194), (140, 194)], fill=col, width=4)
    elif expr == "wink":
        c.arc([92, 174, 166, 214], 15, 165, fill=col, width=5)            # smirk
    elif expr == "happy":
        c.arc([88, 172, 168, 216], 10, 170, fill=col, width=6)
        c.arc([104, 184, 152, 210], 20, 160, fill=cfg["lip2"] + (255,), width=3)
    else:
        c.arc(cfg.get("mouth_box", (88, 176, 168, 214)), 20, 160, fill=col, width=5)
        c.arc([106, 186, 150, 208], 30, 150, fill=cfg["lip2"] + (255,), width=3)


def draw(cfg, expr="neutral"):
    c = Ctx()
    if cfg.get("blush"):
        for cx in (cfg["eye_x"][0], cfg["eye_x"][1]):
            for r, a in ((20, 10), (14, 14), (8, 18)):
                c.ellipse([cx + (22 if cx < 128 else -22) - r, 138 - r, cx + (22 if cx < 128 else -22) + r, 138 + r],
                          fill=(233, 145, 130, a))
    if cfg.get("bindi"):
        c.ellipse([125, 82, 131, 88], fill=(150, 30, 30, 255))
    _brows(c, cfg, expr)
    for side, cx in ((-1, cfg["eye_x"][0]), (1, cfg["eye_x"][1])):
        _eye(c, cfg, cx, expr, side)
    # nose (all expressions)
    c.line([(128, 122), (126, 142)], fill=(140, 95, 65, 120), width=3)
    c.arc([118, 140, 138, 158], 0, 180, fill=(130, 88, 60, 130), width=3)
    if cfg.get("phuli"):
        c.ellipse([112, 148, 117, 153], fill=(212, 175, 55, 255))
    if cfg.get("mustache"):
        for sgn in (-1, 1):
            pts = [(128, 163), (128 + sgn * 13, 158), (128 + sgn * 25, 161),
                   (128 + sgn * 25, 164), (128 + sgn * 13, 166), (128, 167)]
            if expr == "angry":
                pts = [(x, y + 3) for x, y in pts]
            c.poly([(x * SS / SS, y) for x, y in pts], fill=(64, 48, 36, 200))
    _mouth(c, cfg, expr)
    if cfg.get("smile_lines"):
        c.arc([70, 150, 112, 205], 300, 360, fill=(130, 90, 60, 80), width=2)
        c.arc([144, 150, 186, 205], 180, 240, fill=(130, 90, 60, 80), width=2)
    return c.done()


CHARS = {
    "aakash": dict(eye_x=(98, 158), eye_w=22, iris=(74, 50, 30), eyeliner=False,
                   brow=(24, 18, 15), brow_x=((76, 122), (134, 180)), brow_y=66, brow_w=8, arch=False,
                   lip=(120, 64, 48), lip2=(180, 105, 90), mouth_box=(88, 176, 168, 214)),
    "hari": dict(eye_x=(100, 156), eye_w=21, iris=(70, 46, 28), eyeliner=False,
                 brow=(52, 44, 36), brow_x=((78, 120), (136, 178)), brow_y=68, brow_w=9, arch=False,
                 lip=(125, 72, 55), lip2=(170, 100, 85), mouth_box=(94, 180, 162, 212),
                 mustache=True, smile_lines=True),
    "rita": dict(eye_x=(101, 155), eye_w=20, iris=(80, 48, 28), eyeliner=True,
                 brow=(45, 32, 24), brow_x=((80, 122), (134, 176)), brow_y=68, brow_w=4, arch=True,
                 lip=(185, 105, 100), lip2=(222, 155, 145), mouth_box=(104, 178, 152, 204),
                 blush=True, bindi=True),
    "gita": dict(eye_x=(101, 155), eye_w=19, iris=(66, 44, 30), eyeliner=False,
                 brow=(95, 85, 72), brow_x=((82, 120), (136, 174)), brow_y=70, brow_w=4, arch=True,
                 lip=(150, 80, 75), lip2=(190, 115, 105), mouth_box=(102, 180, 154, 208),
                 phuli=True, smile_lines=True),
    "sujata": dict(eye_x=(100, 156), eye_w=20, iris=(62, 40, 26), eyeliner=True,
                   brow=(38, 28, 20), brow_x=((79, 121), (135, 177)), brow_y=67, brow_w=5, arch=False,
                   lip=(168, 92, 80), lip2=(205, 130, 115), mouth_box=(100, 178, 156, 208),
                   blush=True),
    "kamala": dict(eye_x=(101, 155), eye_w=20, iris=(76, 48, 28), eyeliner=True,
                   brow=(42, 30, 22), brow_x=((80, 122), (134, 176)), brow_y=68, brow_w=4, arch=True,
                   lip=(178, 98, 92), lip2=(218, 148, 138), mouth_box=(102, 178, 154, 206),
                   blush=True, phuli=True),
    "suraj": dict(eye_x=(99, 157), eye_w=21, iris=(72, 48, 30), eyeliner=False,
                  brow=(26, 20, 16), brow_x=((77, 121), (135, 179)), brow_y=66, brow_w=7, arch=False,
                  lip=(135, 78, 60), lip2=(185, 112, 95), mouth_box=(90, 178, 166, 212)),
    "sita": dict(eye_x=(101, 155), eye_w=20, iris=(80, 48, 28), eyeliner=False,
                 brow=(45, 32, 24), brow_x=((81, 121), (135, 175)), brow_y=68, brow_w=4, arch=True,
                 lip=(188, 110, 102), lip2=(224, 158, 148), mouth_box=(104, 180, 152, 206)),
}


def main():
    fdir = os.path.join(ROOT, "assets", "generated", "faces")
    cdir = os.path.join(ROOT, "assets", "generated", "faces_classic")
    os.makedirs(fdir, exist_ok=True)
    os.makedirs(cdir, exist_ok=True)
    for name, cfg in CHARS.items():
        for expr in ("neutral",) + EXPRS:
            img = draw(cfg, expr)
            tag = name if expr == "neutral" else "%s_%s" % (name, expr)
            img.resize((1024, 1024), Image.LANCZOS).convert("RGBA").save(os.path.join(fdir, tag + ".png"))
            img.save(os.path.join(cdir, tag + ".png"))
            print("face", tag)
    # contact sheet for eyeballing
    sheet = Image.new("RGBA", (7 * 256, len(CHARS) * 256), (245, 240, 230, 255))
    for r, name in enumerate(CHARS):
        sheet.paste(draw(CHARS[name], "neutral"), (0, r * 256), draw(CHARS[name], "neutral"))
        for i, expr in enumerate(EXPRS):
            im = draw(CHARS[name], expr)
            sheet.paste(im, ((i + 1) * 256, r * 256), im)
    sheet.save(os.path.join(ROOT, "assets", "generated", "np_faces_sheet.png"))
    print("sheet saved")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate Lookism character faces (256 classic + 1024 expression face) with the engine's pretty_faces painter."""
import copy, os, sys
ROOT = os.path.expanduser("~/town-story-engine")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import pretty_faces as pf
from PIL import Image, ImageDraw, ImageFilter

FC = os.path.join(ROOT, "assets", "generated", "faces_classic")
F = os.path.join(ROOT, "assets", "generated", "faces")


def style_from(base, **over):
    st = copy.deepcopy(pf.STYLES[base])
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(st.get(k), dict):
            st[k].update(v)
        else:
            st[k] = v
    st["facial_hair"] = over.get("facial_hair", None)
    return st


def eye_dark(base=(62, 40, 26)):
    b = base
    return dict(R=11.2, base=b, light=tuple(min(255, int(c * 1.45)) for c in b),
                dark=tuple(int(c * 0.35) for c in b), glow=tuple(min(255, int(c * 1.9)) for c in b))


def build_styles():
    S = {}
    # ---- Daniel Park, original body (soft, tired, timid)
    S["daniel"] = style_from(
        "sahil", skin=pf.hx("#E8B58C"),
        brow=dict(color=(22, 16, 13), x_in=121.5, x_out=77.0, y_in=66.5, y_out=67.2, arch=1.8, h0=4.0, straight=True, strokes=130),
        eye=dict(cx=98.0, cy=100.8, bu=8.8, bl=8.6, lid=0.32, tilt_u=0.6, tilt_l=0.5, inner_flick=1.2,
                 iris=eye_dark((66, 44, 28))),
        lips=dict(my=181.0, w=26.0, uh=4.8, lh=7.6, smile=-1.2, gloss=0.08, upper=(150, 92, 78), lower=(176, 110, 94)),
        blush=dict(a=0.07), contour=0.10, moles=[])
    # ---- Daniel Park, second body (calm, clean, confident)
    S["daniel_new"] = style_from(
        "sahil", skin=pf.hx("#EBC19C"),
        brow=dict(color=(24, 17, 14), x_in=121.5, x_out=77.0, y_in=65.0, y_out=66.0, arch=2.8, h0=4.6, straight=True, strokes=150),
        eye=dict(cx=98.0, cy=100.4, bu=9.8, bl=9.0, lid=0.15, tilt_u=1.8, tilt_l=0.8, inner_flick=1.9,
                 iris=eye_dark((72, 48, 30))),
        lips=dict(my=181.0, w=27.5, uh=5.2, lh=8.2, smile=1.8, gloss=0.12, upper=(158, 94, 80), lower=(186, 114, 98)),
        blush=dict(a=0.06), contour=0.10, moles=[])
    # ---- Logan Lee (rough, smug)
    S["logan"] = style_from(
        "sahil", skin=pf.hx("#E3AE84"),
        brow=dict(color=(20, 14, 11), x_in=122.0, x_out=75.5, y_in=64.0, y_out=66.0, arch=2.8, h0=5.3, straight=False, strokes=140),
        eye=dict(cx=98.0, cy=101.0, bu=9.0, bl=8.6, lid=0.24, tilt_u=2.0, tilt_l=0.8, inner_flick=1.8,
                 iris=eye_dark((64, 42, 26)), under_eye=(140, 86, 66, 0.10)),
        lips=dict(my=181.0, w=29.0, uh=5.0, lh=8.0, smile=3.2, gloss=0.10, upper=(146, 88, 74), lower=(172, 106, 90)),
        blush=dict(a=0.05), contour=0.16, moles=[])
    # ---- Mrs. Park (kind, tired, older)
    S["mrs_park"] = style_from(
        "prashna", skin=pf.hx("#E7B58E"),
        brow=dict(color=(58, 42, 32), x_in=121.0, x_out=79.0, y_in=68.8, y_out=67.8, arch=3.2, h0=2.45, straight=False, strokes=80),
        eye=dict(cx=102.0, cy=101.2, a=19.6, bu=10.2, bl=9.4, tilt_u=1.4, tilt_l=0.8, lash=False, lower_lash=False,
                 lower_line_a=0.35, eyeshadow=None, under_eye=(150, 92, 74, 0.16), iris=eye_dark((74, 50, 32))),
        lips=dict(my=181.0, w=26.0, uh=6.4, lh=9.4, smile=2.6, gloss=0.14, upper=(156, 94, 86), lower=(178, 112, 102),
                  line=(88, 46, 40), line_w=1.25),
        blush=dict(a=0.11), contour=0.20, freckles=0.0, moles=[(198.0, 132.0, 1.4)])
    # ---- Zack Lee (hot-headed boxer)
    S["zack"] = style_from(
        "sahil", skin=pf.hx("#E5B089"),
        brow=dict(color=(20, 14, 11), x_in=122.0, x_out=75.0, y_in=64.5, y_out=66.4, arch=3.4, h0=5.4, straight=False, strokes=140),
        eye=dict(cx=98.0, cy=100.8, bu=8.8, bl=8.6, lid=0.26, tilt_u=2.4, tilt_l=0.9, inner_flick=2.0,
                 iris=eye_dark((66, 42, 26)), under_eye=(140, 84, 64, 0.13)),
        lips=dict(my=181.0, w=28.0, uh=5.0, lh=8.0, smile=-2.2, gloss=0.08, upper=(150, 88, 74), lower=(176, 106, 90)),
        blush=dict(a=0.08), contour=0.15, moles=[])
    # ---- Mira Kim (warm, bright)
    S["mira"] = style_from(
        "prashna", skin=pf.hx("#F3C6A5"),
        brow=dict(color=(48, 34, 26), x_in=120.5, x_out=78.5, y_in=68.8, y_out=67.6, arch=4.2, h0=2.6, straight=False, strokes=90),
        eye=dict(cx=102.0, cy=101.0, bu=12.6, bl=11.2, tilt_u=2.0, tilt_l=1.0, lash=True, lower_lash=True,
                 eyeshadow=(150, 104, 92, 0.22), iris=eye_dark((78, 50, 30))),
        lips=dict(my=181.0, w=25.0, uh=7.8, lh=11.0, smile=3.0, gloss=0.48, upper=(184, 108, 102), lower=(210, 132, 126),
                  line=(104, 52, 48), line_w=1.3),
        blush=dict(a=0.20), contour=0.10, freckles=0.0, moles=[])
    # ---- Vasco (calm, powerful, older-looking)
    S["vasco"] = style_from(
        "sahil", skin=pf.hx("#D9A074"),
        brow=dict(color=(18, 13, 10), x_in=122.5, x_out=75.0, y_in=63.6, y_out=65.6, arch=2.2, h0=5.6, straight=False, strokes=140),
        eye=dict(cx=98.0, cy=101.0, bu=8.4, bl=8.8, lid=0.30, tilt_u=1.6, tilt_l=0.8, inner_flick=1.6,
                 iris=eye_dark((48, 32, 22)), under_eye=(120, 68, 52, 0.20)),
        lips=dict(my=181.5, w=29.0, uh=5.0, lh=8.0, smile=0.6, gloss=0.06, upper=(132, 78, 62), lower=(156, 94, 76),
                  line=(64, 34, 26), line_w=1.35),
        blush=dict(a=0.04), contour=0.20, moles=[], facial_hair="sahil")
    # ---- Hyeji (cold, sharp)
    S["hyeji"] = style_from(
        "prashna", skin=pf.hx("#F5CBA9"),
        brow=dict(color=(38, 27, 22), x_in=121.0, x_out=77.5, y_in=67.6, y_out=66.6, arch=5.2, h0=2.35, straight=False, strokes=90),
        eye=dict(cx=102.0, cy=101.0, bu=11.4, bl=10.6, tilt_u=2.8, tilt_l=1.2, lash=True, lower_lash=True,
                 eyeshadow=(120, 84, 110, 0.30), iris=eye_dark((52, 36, 28))),
        lips=dict(my=181.0, w=24.0, uh=7.6, lh=10.8, smile=1.8, gloss=0.55, upper=(150, 62, 74), lower=(176, 78, 92),
                  line=(92, 32, 42), line_w=1.3),
        blush=dict(a=0.10), contour=0.12, freckles=0.0, moles=[])
    # ---- Mae Kim (shifty follower)
    S["mae"] = style_from(
        "sahil", skin=pf.hx("#E8B48C"),
        brow=dict(color=(24, 18, 14), x_in=121.0, x_out=78.0, y_in=67.0, y_out=67.3, arch=1.8, h0=3.3, straight=True, strokes=120),
        eye=dict(cx=99.0, cy=101.0, a=19.0, bu=8.2, bl=8.0, lid=0.28, tilt_u=2.2, tilt_l=0.8, inner_flick=1.4, gaze=(-1.8, 0.4),
                 iris=eye_dark((62, 42, 28))),
        lips=dict(my=181.0, w=25.5, uh=4.8, lh=7.6, smile=2.8, gloss=0.10, upper=(150, 90, 76), lower=(176, 108, 92)),
        blush=dict(a=0.06), contour=0.10, moles=[])
    # ---- Beom Kim (soft, sleepy music student)
    S["beom"] = style_from(
        "sahil", skin=pf.hx("#F0C29F"),
        brow=dict(color=(44, 31, 22), x_in=121.0, x_out=77.5, y_in=65.8, y_out=66.4, arch=2.6, h0=3.6, straight=False, strokes=120),
        eye=dict(cx=98.0, cy=101.2, bu=8.8, bl=9.2, lid=0.44, tilt_u=0.8, tilt_l=0.6, inner_flick=1.4,
                 iris=eye_dark((84, 56, 34))),
        lips=dict(my=181.0, w=26.0, uh=5.0, lh=8.0, smile=1.6, gloss=0.14, upper=(158, 96, 82), lower=(184, 114, 98)),
        blush=dict(a=0.08), contour=0.09, moles=[])
    # ---- Soojin (bright, starstruck)
    S["soojin"] = style_from(
        "prashna", skin=pf.hx("#F4C8A8"),
        brow=dict(color=(50, 36, 28), x_in=120.0, x_out=78.0, y_in=67.6, y_out=66.4, arch=4.4, h0=2.55, straight=False, strokes=90),
        eye=dict(cx=102.0, cy=100.8, bu=12.8, bl=11.2, tilt_u=2.0, tilt_l=1.1, lash=True, lower_lash=True,
                 eyeshadow=(158, 108, 100, 0.20), iris=eye_dark((86, 58, 36))),
        lips=dict(my=181.0, w=24.5, uh=7.9, lh=11.2, smile=3.4, gloss=0.52, upper=(188, 108, 102), lower=(214, 132, 126),
                  line=(108, 54, 50), line_w=1.3),
        blush=dict(a=0.27), contour=0.09, freckles=0.0, moles=[])
    # ---- Gun Park (cold, intimidating)
    S["gun"] = style_from(
        "sahil", skin=pf.hx("#E9B98F"),
        brow=dict(color=(16, 12, 10), x_in=122.5, x_out=74.5, y_in=64.2, y_out=66.0, arch=2.2, h0=5.2, straight=False, strokes=140),
        eye=dict(cx=98.0, cy=100.8, bu=8.0, bl=8.2, lid=0.30, tilt_u=2.6, tilt_l=1.0, inner_flick=2.0,
                 iris=eye_dark((38, 28, 22)), under_eye=(116, 66, 54, 0.20)),
        lips=dict(my=181.0, w=28.0, uh=4.8, lh=7.6, smile=-1.6, gloss=0.05, upper=(142, 86, 72), lower=(166, 100, 84),
                  line=(66, 36, 28), line_w=1.3),
        blush=dict(a=0.03), contour=0.18, moles=[])
    # ---- James Lee (composed, polished)
    S["james"] = style_from(
        "sahil", skin=pf.hx("#EBC19C"),
        brow=dict(color=(20, 15, 13), x_in=121.0, x_out=77.0, y_in=65.2, y_out=66.2, arch=2.6, h0=4.2, straight=True, strokes=150),
        eye=dict(cx=98.0, cy=100.6, bu=8.6, bl=8.6, lid=0.24, tilt_u=1.8, tilt_l=0.8, inner_flick=1.8,
                 iris=eye_dark((56, 38, 26))),
        lips=dict(my=181.0, w=27.0, uh=5.0, lh=7.8, smile=-0.8, gloss=0.10, upper=(152, 92, 78), lower=(176, 108, 92)),
        blush=dict(a=0.05), contour=0.14, moles=[])
    # ---- Johan Seong (soft, sleepy, friendly-sharp)
    S["johan"] = style_from(
        "sahil", skin=pf.hx("#F2C4A2"),
        brow=dict(color=(48, 34, 26), x_in=121.0, x_out=77.5, y_in=66.0, y_out=66.6, arch=2.8, h0=3.8, straight=False, strokes=130),
        eye=dict(cx=98.0, cy=101.2, bu=9.4, bl=9.0, lid=0.36, tilt_u=1.6, tilt_l=0.7, inner_flick=1.5,
                 iris=eye_dark((74, 50, 32))),
        lips=dict(my=181.0, w=26.0, uh=5.2, lh=8.2, smile=1.2, gloss=0.14, upper=(160, 98, 86), lower=(186, 116, 102)),
        blush=dict(a=0.09), contour=0.09, moles=[])
    # ---- Jake Kim (tough, confident leader)
    S["jake"] = style_from(
        "sahil", skin=pf.hx("#E3AE85"),
        brow=dict(color=(18, 13, 11), x_in=122.5, x_out=74.5, y_in=63.6, y_out=65.4, arch=3.4, h0=5.3, straight=False, strokes=140),
        eye=dict(cx=98.0, cy=100.6, bu=9.2, bl=8.8, lid=0.20, tilt_u=2.2, tilt_l=0.9, inner_flick=2.0,
                 iris=eye_dark((58, 38, 25))),
        lips=dict(my=181.0, w=27.5, uh=5.2, lh=8.2, smile=1.0, gloss=0.08, upper=(146, 88, 74), lower=(172, 106, 90)),
        blush=dict(a=0.05), contour=0.15, moles=[])
    # ---- Goo Kim (cunning, playful)
    S["goo"] = style_from(
        "sahil", skin=pf.hx("#EBC09A"),
        brow=dict(color=(22, 16, 13), x_in=121.0, x_out=77.5, y_in=64.6, y_out=66.2, arch=3.4, h0=4.0, straight=False, strokes=140),
        eye=dict(cx=98.0, cy=100.6, bu=8.6, bl=8.4, lid=0.26, tilt_u=2.6, tilt_l=1.0, inner_flick=1.9,
                 iris=eye_dark((60, 40, 26))),
        lips=dict(my=181.0, w=27.5, uh=5.2, lh=8.2, smile=3.6, gloss=0.12, upper=(152, 92, 78), lower=(178, 110, 94)),
        blush=dict(a=0.06), contour=0.12, moles=[])
    return S


def draw_extras(im1024, name):
    """PIL overlay for marks that pretty_faces doesn't model. Coordinates are in 256-space, x4 for 1024."""
    U = 4
    layer = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    def line(pts, fill, w):
        d.line([(x * U, y * U) for x, y in pts], fill=fill, width=int(round(w * U)), joint="curve")

    if name == "daniel":
        # bruise on the cheek (viewer-left side)
        br = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        bd = ImageDraw.Draw(br)
        def ell(cx, cy, rx, ry, col):
            bd.ellipse([(cx - rx) * U, (cy - ry) * U, (cx + rx) * U, (cy + ry) * U], fill=col)
        ell(89, 147, 8, 5.5, (120, 86, 140, 48))
        ell(92, 149, 4.5, 3, (82, 58, 110, 78))
        ell(86, 144, 5, 3, (172, 134, 150, 40))
        br = br.filter(ImageFilter.GaussianBlur(3.0 * U))
        layer = Image.alpha_composite(layer, br)
        d = ImageDraw.Draw(layer)
    elif name == "logan":
        # scar cutting through the character's left eyebrow (viewer-right)
        line([(154, 57), (169, 74)], (236, 190, 160, 210), 1.9)
        line([(155, 58), (168, 73)], (214, 150, 132, 150), 0.8)
    elif name == "zack":
        # small scar on the chin
        line([(144, 207), (154, 198)], (232, 182, 156, 200), 1.7)
        line([(145, 206), (153, 199)], (206, 140, 120, 130), 0.7)
    elif name == "jake":
        # small scar on the left cheek (viewer-right)
        line([(172, 147), (181, 158)], (230, 180, 156, 200), 1.7)
        line([(173, 148), (180, 157)], (204, 140, 122, 120), 0.7)
    elif name == "vasco":
        # small scar across the right brow (viewer-left) - subtle
        line([(108, 61), (96, 74)], (226, 176, 148, 170), 1.5)
    return Image.alpha_composite(im1024, layer)


def main():
    S = build_styles()
    for n, st in S.items():
        e = st["eye"]
        e["a"] = e["a"] * 1.06
        e["bu"] = e["bu"] * 1.07
        e["bl"] = e["bl"] * 1.07
        if isinstance(e.get("iris"), dict):
            e["iris"]["R"] = e["iris"]["R"] * 1.06
        st["brow"]["h0"] = st["brow"]["h0"] * 1.10
        st["contour"] = st.get("contour", 0.12) * 1.10
        pf.STYLES[n] = st
    os.makedirs(FC, exist_ok=True)
    os.makedirs(F, exist_ok=True)
    only = sys.argv[1:] or list(S)
    all_expr = bool(os.environ.get("ALL_EXPR"))
    for n in only:
        if all_expr:
            for expr in pf.EXPRESSIONS:
                if expr == "neutral":
                    continue
                im = pf.render_face(n, expr, 1024)
                im = draw_extras(im, n)
                im.save(os.path.join(F, n + "_" + expr + ".png"))
            print("expressions wrote", n)
        else:
            im = pf.render_face(n, "neutral", 1024)
            im = draw_extras(im, n)
            im.save(os.path.join(F, n + ".png"))
            im.resize((256, 256), Image.LANCZOS).save(os.path.join(FC, n + ".png"))
            print("face wrote", n)


if __name__ == "__main__":
    main()

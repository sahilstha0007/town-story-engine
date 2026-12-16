#!/usr/bin/env python3
"""Generate Lookism character faces (256 classic + 1024 expression face) with the engine's pretty_faces painter.

Reference-sheet pass: thick angled brows + narrow sharp eyes + natural thin lips for the boys;
bigger soft eyes + gentle smiles for the girls; Mrs. Park has closed happy eyes.
"""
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


def male(skin, brow_y_in=70.0, brow_y_out=62.5, brow_arch=1.8, brow_h=5.0, eye_bu=8.2, eye_bl=8.0,
         eye_tilt=2.6, eye_lid=0.34, smile=-0.8, lip_w=25.5, iris=(58, 38, 26), contour=0.14, brow_col=(18, 13, 11)):
    return style_from(
        "sahil", skin=pf.hx(skin),
        brow=dict(color=brow_col, x_in=120.5, x_out=75.0, y_in=brow_y_in, y_out=brow_y_out, arch=brow_arch,
                  h0=brow_h, straight=False, strokes=150),
        eye=dict(cx=98.0, cy=101.0, bu=eye_bu, bl=eye_bl, lid=eye_lid, tilt_u=eye_tilt, tilt_l=0.8,
                 inner_flick=1.8, iris=eye_dark(iris)),
        lips=dict(my=182.0, w=lip_w, uh=4.2, lh=6.6, smile=smile, gloss=0.05, upper=(166, 108, 92),
                  lower=(188, 126, 108), line=(86, 44, 36), line_w=1.25),
        blush=dict(a=0.04), contour=contour, moles=[])


def female(skin, brow_y_in=68.8, brow_y_out=67.2, brow_arch=4.0, brow_h=2.45, eye_bu=12.4, eye_bl=11.0,
           eye_tilt=2.2, smile=2.4, lip_w=24.0, lip_upper=(196, 120, 112), lip_lower=(216, 142, 134),
           gloss=0.35, blush=0.16, iris=(78, 50, 30), brow_col=(48, 34, 26), contour=0.10):
    return style_from(
        "prashna", skin=pf.hx(skin),
        brow=dict(color=brow_col, x_in=120.5, x_out=78.5, y_in=brow_y_in, y_out=brow_y_out, arch=brow_arch,
                  h0=brow_h, straight=False, strokes=90),
        eye=dict(cx=102.0, cy=101.0, bu=eye_bu, bl=eye_bl, tilt_u=eye_tilt, tilt_l=1.0, lash=True, lower_lash=True,
                 eyeshadow=(150, 104, 92, 0.20), iris=eye_dark(iris)),
        lips=dict(my=181.0, w=lip_w, uh=7.2, lh=10.2, smile=smile, gloss=gloss, upper=lip_upper, lower=lip_lower,
                  line=(104, 52, 48), line_w=1.3),
        blush=dict(a=blush), contour=contour, freckles=0.0, moles=[])


def build_styles():
    S = {}
    # ---- MAIN CAST
    S["daniel"] = male("#E8B58C", brow_y_in=68.0, brow_y_out=63.5, brow_arch=2.6, brow_h=4.4,
                       eye_bu=8.8, eye_bl=8.6, eye_tilt=1.4, eye_lid=0.30, smile=-1.6, lip_w=24.5)
    S["daniel_new"] = male("#EBC19C", brow_y_in=70.0, brow_y_out=62.0, brow_arch=1.6, brow_h=5.2,
                           eye_bu=8.2, eye_bl=8.0, eye_tilt=2.8, smile=-1.2)
    S["logan"] = male("#E3AE84", brow_y_in=69.5, brow_y_out=62.5, brow_arch=2.2, brow_h=5.4,
                      eye_bu=8.2, eye_bl=8.2, eye_tilt=2.6, smile=0.8, lip_w=27.0)
    S["mrs_park"] = style_from(
        "prashna", skin=pf.hx("#E7B58E"),
        brow=dict(color=(58, 42, 32), x_in=121.0, x_out=79.0, y_in=68.5, y_out=67.5, arch=3.0, h0=2.4,
                  straight=False, strokes=80),
        eye=dict(cx=102.0, cy=101.2, a=19.6, bu=10.2, bl=9.4, tilt_u=1.4, tilt_l=0.8, lash=False, lower_lash=False,
                 lower_line_a=0.35, eyeshadow=None, under_eye=(150, 92, 74, 0.16), iris=eye_dark((74, 50, 32))),
        lips=dict(my=181.0, w=26.0, uh=6.0, lh=9.0, smile=2.8, gloss=0.14, upper=(172, 108, 96),
                  lower=(194, 128, 114), line=(96, 52, 44), line_w=1.25),
        blush=dict(a=0.11), contour=0.18, freckles=0.0, moles=[(198.0, 132.0, 1.4)], closed_eyes=True)
    S["zack"] = male("#E5B089", brow_y_in=70.5, brow_y_out=62.0, brow_arch=1.4, brow_h=5.4,
                     eye_bu=8.0, eye_bl=8.0, eye_tilt=3.0, smile=-2.0)
    S["mira"] = female("#F3C6A5", brow_arch=4.0, brow_h=2.4, eye_bu=12.4, eye_bl=11.0, eye_tilt=2.2,
                       smile=2.6, lip_w=24.0, blush=0.16)
    S["vasco"] = male("#D9A074", brow_y_in=70.0, brow_y_out=62.5, brow_arch=1.8, brow_h=5.6,
                      eye_bu=7.8, eye_bl=8.2, eye_tilt=2.2, smile=-0.8, iris=(48, 32, 22), contour=0.20)
    # ---- SUPPORTING CAST
    S["hyeji"] = female("#F5CBA9", brow_y_in=69.5, brow_y_out=66.0, brow_arch=3.0, brow_h=2.5,
                        eye_bu=11.4, eye_bl=10.4, eye_tilt=3.0, smile=0.6, lip_upper=(186, 104, 102),
                        lip_lower=(206, 126, 122), gloss=0.30, blush=0.10, iris=(52, 36, 28))
    S["mae"] = female("#F0C8A8", brow_y_in=69.2, brow_y_out=66.6, brow_arch=3.6, brow_h=2.4,
                      eye_bu=11.8, eye_bl=10.8, eye_tilt=2.6, smile=0.8, lip_upper=(196, 122, 116),
                      lip_lower=(216, 142, 136), gloss=0.30, blush=0.12, brow_col=(62, 46, 34))
    S["beom"] = male("#F0C29F", brow_y_in=68.0, brow_y_out=63.5, brow_arch=2.6, brow_h=4.2,
                     eye_bu=8.6, eye_bl=8.6, eye_tilt=1.6, eye_lid=0.36, smile=-0.4, iris=(84, 56, 34))
    S["soojin"] = female("#F4C8A8", brow_arch=4.4, brow_h=2.5, eye_bu=12.8, eye_bl=11.2, eye_tilt=2.2,
                         smile=3.2, gloss=0.40, blush=0.22, iris=(86, 58, 36))
    # ---- KEY ART CAST
    S["gun"] = male("#E9B98F", brow_y_in=71.0, brow_y_out=61.5, brow_arch=1.2, brow_h=5.4,
                    eye_bu=7.8, eye_bl=7.8, eye_tilt=3.2, smile=-1.8, iris=(38, 28, 22), contour=0.18)
    S["james"] = male("#EBC19C", brow_y_in=69.0, brow_y_out=62.5, brow_arch=2.4, brow_h=4.6,
                      eye_bu=8.4, eye_bl=8.2, eye_tilt=2.2, smile=-0.4, iris=(56, 38, 26))
    S["johan"] = male("#F2C4A2", brow_y_in=68.5, brow_y_out=63.0, brow_arch=2.8, brow_h=4.4,
                      eye_bu=8.8, eye_bl=8.6, eye_tilt=1.4, eye_lid=0.40, smile=0.4, iris=(74, 50, 32))
    S["jake"] = male("#E3AE85", brow_y_in=70.5, brow_y_out=62.0, brow_arch=1.6, brow_h=5.3,
                     eye_bu=8.4, eye_bl=8.2, eye_tilt=2.8, smile=-0.6, iris=(58, 38, 25))
    S["goo"] = male("#EBC09A", brow_y_in=69.0, brow_y_out=62.5, brow_arch=2.6, brow_h=4.4,
                    eye_bu=8.2, eye_bl=8.0, eye_tilt=2.8, smile=1.8, iris=(60, 40, 26))
    return S


def draw_extras(im1024, name):
    """No scars/bruise on the reference-sheet faces - kept as a hook for later marks."""
    return im1024


def main():
    S = build_styles()
    for n, st in S.items():
        pf.STYLES[n] = st
    os.makedirs(FC, exist_ok=True)
    os.makedirs(F, exist_ok=True)
    only = sys.argv[1:] or list(S)
    for n in only:
        im = pf.render_face(n, "neutral", 1024)
        im = draw_extras(im, n)
        im.save(os.path.join(F, n + ".png"))
        im.resize((256, 256), Image.LANCZOS).save(os.path.join(FC, n + ".png"))
        print("face wrote", n)


if __name__ == "__main__":
    main()

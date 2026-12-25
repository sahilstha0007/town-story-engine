#!/usr/bin/env python3
"""Matina (R15) face/atlas/skirt painter.

Inputs:
  - nine delivered face/expression JPEGs in `matina` (2048x2048, flat peach background)
  - the cookbook-derived body parts (for the UV masks used to paint the 916x568 body atlas)

Outputs (written by `matina_build.py`):
  - limb_head.png + limb_head_<expr>.png (1024x1024 RGB)
  - limb_body.png (916x568 RGB body atlas, skin #FDBA94 + black/red outfit)
  - acc_matina_skirt.png (512x512 RGB, black pleats + red woven hem/waistband)
"""
import os

import numpy as np
from PIL import Image

EXPRESSIONS = ["neutral", "blink", "happy", "smirk", "angry", "shocked", "sad", "talking_a", "talking_o"]
FACE_DIR_DEFAULT = "/mnt/c/Users/gauta/Downloads/matina"
FACE_FILES = {
    "neutral": "Retain_character_and_style_cc8622e0.jpg",
    "blink": "Character_blinking_with_eyes_closed_4deb519e.jpg",
    "happy": "Character_smiling_with_happy_exp…_211e2215.jpg",
    "smirk": "Character_maintaining_style_with…_3f850c52.jpg",
    "angry": "Character_with_angry_facial_expr…_fe06f228.jpg",
    "shocked": "Character_showing_shocked_facial…_7a3605b7.jpg",
    "sad": "Character_with_sad_facial_expres…_f1251260.jpg",
    "talking_a": "Character_speaking_with_mouth_open_d0399b3a.jpg",
    "talking_o": "Character_speaking_with_mouth_open_142cf022.jpg",
}

# Palette: Matina's own black/red Newar dress, warm peach skin matched to her face art.
SKIN_HEX = "#FDBA94"
SKIN = (253, 186, 148)
BLACK = (20, 17, 21)
BLACK_DEEP = (10, 8, 11)
BLACK_LIGHT = (43, 38, 44)
RED = (170, 32, 38)
RED_DEEP = (112, 18, 24)
RED_BRIGHT = (203, 50, 52)
SHOES = (23, 19, 23)
HAIR = (20, 18, 24)
BLACK_HEX = "#141115"
SHOES_HEX = "#171317"
HAIR_HEX = "#141218"

HEAD_SIZE = 1024
BG_TOL = 6

ATLAS_W, ATLAS_H = 916, 568
# Free flat-skin rect in the export atlas (already verified uncovered by any body UV group).
LOWER_ARM_PATCH_RECT = (200, 0, 264, 64)
LOWER_ARM_PATCH_CENTER = (232, 32)
LOWER_ARM_UV_SIZE_PX = 12


def resolve_face_dir(src_dir=None):
    d = src_dir or os.environ.get("MATINA_FACE_DIR", "").strip() or FACE_DIR_DEFAULT
    d = os.path.abspath(d)
    if not os.path.isdir(d):
        raise ValueError(f"face directory not found: {d}; expected {', '.join(FACE_FILES.values())}")
    return d


def _corner_median(arr):
    """Median RGB of 24-px bands at the four corners (same measure used to colour-match the pack)."""
    n = max(8, min(24, arr.shape[0] // 4, arr.shape[1] // 4))
    corners = np.concatenate([arr[:n, :n].reshape(-1, 3), arr[:n, -n:].reshape(-1, 3),
                              arr[-n:, :n].reshape(-1, 3), arr[-n:, -n:].reshape(-1, 3)])
    return np.median(corners, axis=0)


def load_face_textures(src_dir=None, size=HEAD_SIZE):
    """Convert the nine delivered face JPEGs to RGB PNG-ready PIL images keyed by expression."""
    d = resolve_face_dir(src_dir)
    missing = [fn for fn in FACE_FILES.values() if not os.path.isfile(os.path.join(d, fn))]
    if missing:
        raise ValueError("missing face source file(s): " + ", ".join(missing))
    out = {}
    for expr in EXPRESSIONS:
        fn = FACE_FILES[expr]
        try:
            with Image.open(os.path.join(d, fn)) as im:
                rgb = im.convert("RGB")
        except OSError as e:
            raise ValueError(f"{fn}: unreadable face image ({e})") from e
        med = _corner_median(np.asarray(rgb))
        if float(np.abs(med - np.asarray(SKIN)).max()) > BG_TOL:
            raise ValueError(f"{fn}: background {tuple(int(v) for v in med)} is off skin {SKIN}")
        out[expr] = rgb.resize((size, size), Image.Resampling.LANCZOS)
    return out


def paint_face_set(outdir, faces):
    """Save nine 1024x1024 face textures with engine names; returns written filenames."""
    os.makedirs(outdir, exist_ok=True)
    written = []
    for expr in EXPRESSIONS:
        fn = "limb_head.png" if expr == "neutral" else f"limb_head_{expr}.png"
        faces[expr].save(os.path.join(outdir, fn), optimize=True)
        written.append(fn)
    return written

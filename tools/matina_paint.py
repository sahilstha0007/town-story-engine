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
import math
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
ATLAS_PAD_PX = 16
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


# --------------------------------------------------------------------------- body atlas
UV_GROUPS = {
    "torso": ["LowerTorso", "UpperTorso"],
    "arms": ["LeftUpperArm", "RightUpperArm", "LeftHand", "RightHand"],
    "legs": ["LeftUpperLeg", "LeftLowerLeg", "RightUpperLeg", "RightLowerLeg"],
    "feet": ["LeftFoot", "RightFoot"],
}
_SKIN_A = np.asarray(SKIN, dtype=np.float64)
_BLACK_A = np.asarray(BLACK, dtype=np.float64)
_BLACK_DEEP_A = np.asarray(BLACK_DEEP, dtype=np.float64)
_BLACK_LIGHT_A = np.asarray(BLACK_LIGHT, dtype=np.float64)
_RED_A = np.asarray(RED, dtype=np.float64)
_RED_DEEP_A = np.asarray(RED_DEEP, dtype=np.float64)
_RED_BRIGHT_A = np.asarray(RED_BRIGHT, dtype=np.float64)
_SHOES_A = np.asarray(SHOES, dtype=np.float64)


def rasterize_body_uv(parts, aw=ATLAS_W, ah=ATLAS_H):
    """Rasterize body UV triangles into the atlas; records group mask and hip-local x/y per texel."""
    gid_of = {"torso": 1, "arms": 2, "legs": 3, "feet": 4}
    group = np.zeros((ah, aw), dtype=np.int8)
    yw = np.full((ah, aw), np.nan, dtype=np.float64)
    xw = np.full((ah, aw), np.nan, dtype=np.float64)
    for gname, names in UV_GROUPS.items():
        gid = gid_of[gname]
        for pname in names:
            part = parts[pname]
            uv = np.asarray(part["uvs"], dtype=np.float64)
            if not np.isfinite(uv).all() or uv.min() < -1e-6 or uv.max() > 1.0 + 1e-6:
                raise AssertionError(f"{pname}: UV out of atlas bounds")
            V = np.asarray(part["verts"], dtype=np.float64)
            c = np.asarray(part["center"], dtype=np.float64)
            wy = V[:, 1] + c[1]
            wx = V[:, 0] + c[0]
            F = np.asarray(part["faces"], dtype=np.int64)
            px = uv[:, 0] * aw
            py = uv[:, 1] * ah
            for i0, i1, i2 in F:
                X0, X1, X2 = px[i0], px[i1], px[i2]
                Y0, Y1, Y2 = py[i0], py[i1], py[i2]
                xa = max(int(math.floor(min(X0, X1, X2) - 0.5)), 0)
                xb = min(int(math.ceil(max(X0, X1, X2) - 0.5)), aw - 1)
                ya = max(int(math.floor(min(Y0, Y1, Y2) - 0.5)), 0)
                yb = min(int(math.ceil(max(Y0, Y1, Y2) - 0.5)), ah - 1)
                if xa > xb or ya > yb:
                    continue
                den = (Y1 - Y2) * (X0 - X2) + (X2 - X1) * (Y0 - Y2)
                if abs(den) < 1e-12:
                    continue
                gx, gy = np.meshgrid(np.arange(xa, xb + 1) + 0.5, np.arange(ya, yb + 1) + 0.5)
                w0 = ((Y1 - Y2) * (gx - X2) + (X2 - X1) * (gy - Y2)) / den
                w1 = ((Y2 - Y0) * (gx - X2) + (X0 - X2) * (gy - Y2)) / den
                w2 = 1.0 - w0 - w1
                m = (w0 >= 0.0) & (w1 >= 0.0) & (w2 >= 0.0)
                if not m.any():
                    continue
                sub = group[ya:yb + 1, xa:xb + 1]
                hit = sub[m]
                if ((hit != 0) & (hit != gid)).any():
                    raise AssertionError(f"{pname}: UV overlap between body groups in pixel regions")
                sub[m] = gid
                yw[ya:yb + 1, xa:xb + 1][m] = w0[m] * wy[i0] + w1[m] * wy[i1] + w2[m] * wy[i2]
                xw[ya:yb + 1, xa:xb + 1][m] = w0[m] * wx[i0] + w1[m] * wx[i1] + w2[m] * wx[i2]
    return {"group": group, "y_world": yw, "x_world": xw}


def _black_fabric(x, y, k=0.55, freq=28.0):
    s = 0.5 + 0.5 * np.sin(x * freq + 0.4 * np.sin(y * 5.0))
    d = 0.5 + 0.5 * np.sin(y * 9.0 + x * 3.0)
    col = _BLACK_A[None, :] + (_BLACK_LIGHT_A - _BLACK_A)[None, :] * (k * s)[:, None]
    col = col + (_BLACK_DEEP_A - _BLACK_A)[None, :] * (0.25 * d)[:, None]
    return np.clip(col, 0, 255)


def _woven(x, y, y0, y1, period):
    """Red woven border pixels: deep/bright edge rules + repeating diamond motif + twill hatch."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    y0 = np.broadcast_to(np.asarray(y0, dtype=np.float64), x.shape)
    y1 = np.broadcast_to(np.asarray(y1, dtype=np.float64), x.shape)
    hgt = np.maximum(y1 - y0, 1e-6)
    t = (y - y0) / hgt
    per = float(period)
    col = np.empty(x.shape + (3,), dtype=np.float64)
    col[:] = _RED_A
    cell = max(per / 6.0, 1e-4)
    hatch = ((np.floor(x / cell).astype(np.int64) + np.floor(y / cell).astype(np.int64)) % 5) == 0
    col[hatch] = 0.68 * _RED_A + 0.32 * _RED_DEEP_A
    dx = ((x + per / 2.0) % per) - per / 2.0
    dy = y - (y0 + y1) / 2.0
    metric = np.abs(dx) / (per * 0.32) + np.abs(dy) / np.maximum(hgt * 0.30, 1e-6)
    col[metric < 1.0] = _RED_DEEP_A
    col[metric < 0.45] = _RED_BRIGHT_A
    col[t < 0.10] = _RED_DEEP_A
    col[(t >= 0.10) & (t < 0.20)] = _RED_BRIGHT_A
    col[(t > 0.78) & (t <= 0.90)] = _RED_BRIGHT_A
    col[t > 0.90] = _RED_DEEP_A
    return col


def _pad_painted(img, painted, steps=ATLAS_PAD_PX):
    """Bleed island edge colours into free atlas space so bilinear/mip filtering never pulls flat skin across UV seams."""
    h, w = painted.shape
    x0, y0, x1, y1 = LOWER_ARM_PATCH_RECT
    protect = np.zeros((h, w), dtype=bool)
    protect[y0:y1, x0:x1] = True
    cur = painted.copy()
    for _ in range(steps):
        grew = np.zeros((h, w), dtype=bool)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            sp = np.pad(cur, 1, mode="constant", constant_values=False)
            srcmask = sp[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
            target = srcmask & ~cur & ~protect
            if not target.any():
                continue
            cp = np.pad(img, ((1, 1), (1, 1), (0, 0)), mode="edge")
            srccol = cp[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
            sel = target & ~grew
            img[sel] = srccol[sel]
            grew |= target
        if not grew.any():
            break
        cur |= grew
    return img


def paint_body_atlas(parts):
    """Paint Matina's 916x568 limb_body.png: flat #FDBA94 skin + black/red dress, tights, flats."""
    uv = rasterize_body_uv(parts)
    group, yw, xw = uv["group"], uv["y_world"], uv["x_world"]
    img = np.empty((ATLAS_H, ATLAS_W, 3), dtype=np.float64)
    img[:] = _SKIN_A

    def put(mask, cols):
        img[mask] = cols

    # 1) torso: scoop-neck black bodice + red woven neckline and waistband
    m = group == 1
    if m.any():
        x, y = xw[m], yw[m]
        ax = np.minimum(np.abs(x) / 0.42, 1.0)
        yn = 1.62 + 0.20 * ax * ax
        blackm = y < yn
        cols = np.empty((x.size, 3), dtype=np.float64)
        cols[:] = _SKIN_A
        cols[blackm] = _black_fabric(x[blackm], y[blackm], k=0.55, freq=28.0)
        band_lo = yn - 0.055
        bandm = blackm & (y >= band_lo)
        cols[bandm] = _woven(x[bandm], y[bandm], band_lo[bandm], yn[bandm], 0.062)
        waist = (y >= 0.84) & (y <= 0.94)
        cols[waist] = _woven(x[waist], y[waist], 0.84, 0.94, 0.105)
        put(m, cols)

    # 2) arms: short black cap sleeves + red hem bands; hands/rest stay skin
    m = group == 2
    if m.any():
        x, y = xw[m], yw[m]
        cols = np.empty((x.size, 3), dtype=np.float64)
        cols[:] = _SKIN_A
        slv = y >= 1.56
        cols[slv] = _black_fabric(x[slv], y[slv], k=0.6, freq=32.0)
        hem = (y >= 1.50) & (y < 1.56)
        cols[hem] = _woven(x[hem], y[hem], 1.50, 1.56, 0.07)
        put(m, cols)

    # 3) legs: opaque black tights with subtle vertical rib shading
    m = group == 3
    if m.any():
        x, y = xw[m], yw[m]
        rib = 0.5 + 0.5 * np.sin(x * 58.0 + 0.5 * np.sin(y * 4.0))
        cols = _BLACK_DEEP_A[None, :] + (_BLACK_LIGHT_A - _BLACK_DEEP_A)[None, :] * (0.25 + 0.55 * rib)[:, None]
        put(m, cols)

    # 4) feet: black flats with red trim band and deep sole; tights continue above
    m = group == 4
    if m.any():
        x, y = xw[m], yw[m]
        rib = 0.5 + 0.5 * np.sin(x * 58.0 + 0.5 * np.sin(y * 4.0))
        cols = _BLACK_DEEP_A[None, :] + (_BLACK_LIGHT_A - _BLACK_DEEP_A)[None, :] * (0.25 + 0.55 * rib)[:, None]
        sole = y < -2.03
        upper = (y >= -2.03) & (y < -1.70)
        trim = (y >= -1.70) & (y < -1.64)
        sheen = 0.5 + 0.5 * np.sin(x * 40.0 + y * 6.0)
        cols[sole] = _BLACK_DEEP_A
        cols[upper] = _SHOES_A[None, :] + (_BLACK_LIGHT_A - _SHOES_A)[None, :] * (0.25 * sheen[upper])[:, None]
        cols[trim] = _woven(x[trim], y[trim], -1.70, -1.64, 0.065)
        put(m, cols)

    # Pad painted islands outward so UV seams do not sample flat skin; keep the reserved lower-arm patch untouched.
    img = _pad_painted(img, group != 0)
    x0, y0, x1, y1 = LOWER_ARM_PATCH_RECT
    img[y0:y1, x0:x1] = _SKIN_A

    out = np.clip(img, 0.0, 255.0).round().astype(np.uint8)
    return Image.fromarray(out, "RGB")


# --------------------------------------------------------------------------- 3D skirt texture
def paint_skirt_texture(w=512, h=512):
    """512x512 skirt texture: red woven hem rows 0..96, black pleats, red woven waistband rows 430+.

    `_finalize_acc` wraps u over 0.05..0.95 (460.8 px at w=512), so the 16-diamond pattern and pleat shading use
    period 460.8/16 = 28.8 px: the pattern is phase-locked at the back UV seam (columns 25 and 486 match).
    """
    u0, u1 = 0.05, 0.95
    period = (u1 - u0) * w / 16.0
    x = np.arange(w, dtype=np.float64) + 0.5
    t = 0.5 + 0.5 * np.sin(2.0 * math.pi * (x - u0 * w) / period)
    blend = 0.32 + 0.42 * t
    arr = np.empty((h, w, 3), dtype=np.float64)
    field = _BLACK_DEEP_A[None, :] + (_BLACK_LIGHT_A - _BLACK_DEEP_A)[None, :] * blend[:, None]
    arr[:] = field[None, :, :]
    arr[:24, :, :] = _RED_DEEP_A
    yy, xx = np.meshgrid(np.arange(24, 96, dtype=np.float64), x, indexing="ij")
    arr[24:96] = _woven(xx.ravel(), yy.ravel(), 24.0, 96.0, period).reshape(72, w, 3)
    yy, xx = np.meshgrid(np.arange(430, 486, dtype=np.float64), x, indexing="ij")
    arr[430:486] = _woven(xx.ravel(), yy.ravel(), 430.0, 486.0, period).reshape(56, w, 3)
    arr[486:, :, :] = _RED_DEEP_A
    out = np.clip(arr, 0.0, 255.0).round().astype(np.uint8)
    return Image.fromarray(out, "RGB")

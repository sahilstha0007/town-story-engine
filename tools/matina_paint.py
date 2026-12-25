#!/usr/bin/env python3
"""Matina (R15) face/atlas/garment painter.

Inputs:
  - nine delivered face/expression JPEGs in `matina` (2048x2048, flat peach background)
  - the cookbook-derived body parts (for the UV masks used to paint the 916x568 body atlas)

Outputs (written by `matina_build.py`):
  - limb_head.png + limb_head_<expr>.png (1024x1024 RGB, red tika baked into all nine)
  - limb_body.png (916x568 RGB body atlas, skin #FDBA94 + red woven choli, black flats)
  - acc_matina_skirt.png (512x512 RGB, black Haku Patasi with red geometric bands)
  - acc_matina_patuka.png (256x128 RGB, crimson woven waist wrap with gold motifs)
  - acc_matina_shawl.png (256x256 RGB, ivory weave with red geometric borders)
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

# Palette: Matina's red woven choli, black Haku Patasi, crimson patuka, ivory shawl, warm gold.
SKIN_HEX = "#FDBA94"
SKIN = (253, 186, 148)
BLACK = (20, 17, 21)
BLACK_DEEP = (10, 8, 11)
BLACK_LIGHT = (43, 38, 44)
RED = (170, 32, 38)
RED_DEEP = (112, 18, 24)
RED_BRIGHT = (203, 50, 52)
GOLD_THREAD = (226, 184, 96)
GOLD_DEEP = (158, 110, 38)
IVORY = (241, 238, 230)
IVORY_DEEP = (207, 200, 186)
IVORY_BRIGHT = (250, 248, 243)
SHOES = (23, 19, 23)
HAIR = (20, 18, 24)
TIKA = (166, 22, 31)
TIKA_DEEP = (118, 14, 22)
BLACK_HEX = "#141115"
SHOES_HEX = "#1A1519"
HAIR_HEX = "#141218"
GOLD_HEX = "#D8A63C"
RED_ACCENT_HEX = "#B01C26"
IVORY_HEX = "#F1EEE6"

HEAD_SIZE = 1024
BG_TOL = 6
TIKA_CENTER = (512, 338)
TIKA_RADIUS = 26

ATLAS_W, ATLAS_H = 916, 568
ATLAS_PAD_PX = 16
# Free flat rectangle in the export atlas (already verified uncovered by any body UV group).
LOWER_ARM_PATCH_RECT = (200, 0, 264, 64)
LOWER_ARM_PATCH_CENTER = (232, 32)
LOWER_ARM_UV_SIZE_PX = 19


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


def add_tika(im):
    """Bake the round crimson tika onto a resized face texture (forehead centre, eyebrows untouched)."""
    a = np.asarray(im.convert("RGB"), dtype=np.float64).copy()
    size = a.shape[0]
    scale = size / float(HEAD_SIZE)
    cx, cy = TIKA_CENTER[0] * scale, TIKA_CENTER[1] * scale
    r = TIKA_RADIUS * scale
    yy, xx = np.mgrid[0:size, 0:size]
    dist = np.hypot(xx - cx, yy - cy)
    alpha = np.clip(r + 0.5 - dist, 0.0, 1.0)
    tr = np.clip(dist / r, 0.0, 1.0)
    base = np.asarray(TIKA, dtype=np.float64)
    deep = np.asarray(TIKA_DEEP, dtype=np.float64)
    shade = base[None, None, :] * (1.0 - 0.18 * tr[..., None]) + deep[None, None, :] * (0.18 * tr[..., None])
    a = a * (1.0 - alpha[..., None]) + shade * alpha[..., None]
    return Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8), "RGB")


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
        out[expr] = add_tika(rgb.resize((size, size), Image.Resampling.LANCZOS))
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
_GOLD_A = np.asarray(GOLD_THREAD, dtype=np.float64)
_GOLD_DEEP_A = np.asarray(GOLD_DEEP, dtype=np.float64)
_IVORY_A = np.asarray(IVORY, dtype=np.float64)
_IVORY_DEEP_A = np.asarray(IVORY_DEEP, dtype=np.float64)
_IVORY_BRIGHT_A = np.asarray(IVORY_BRIGHT, dtype=np.float64)
_SHOES_A = np.asarray(SHOES, dtype=np.float64)


def rasterize_body_uv(parts, aw=ATLAS_W, ah=ATLAS_H):
    """Rasterize body UV triangles into the atlas; records group mask and world x/y/z per texel."""
    gid_of = {"torso": 1, "arms": 2, "legs": 3, "feet": 4}
    group = np.zeros((ah, aw), dtype=np.int8)
    yw = np.full((ah, aw), np.nan, dtype=np.float64)
    xw = np.full((ah, aw), np.nan, dtype=np.float64)
    zw = np.full((ah, aw), np.nan, dtype=np.float64)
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
            wz = V[:, 2] + c[2]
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
                zw[ya:yb + 1, xa:xb + 1][m] = w0[m] * wz[i0] + w1[m] * wz[i1] + w2[m] * wz[i2]
    return {"group": group, "y_world": yw, "x_world": xw, "z_world": zw}


def _black_fabric(x, y, k=0.55, freq=28.0):
    s = 0.5 + 0.5 * np.sin(x * freq + 0.4 * np.sin(y * 5.0))
    d = 0.5 + 0.5 * np.sin(y * 9.0 + x * 3.0)
    col = _BLACK_A[None, :] + (_BLACK_LIGHT_A - _BLACK_A)[None, :] * (k * s)[:, None]
    col = col + (_BLACK_DEEP_A - _BLACK_A)[None, :] * (0.25 * d)[:, None]
    return np.clip(col, 0, 255)


def _red_weave(x, y):
    """Red woven choli cloth: crimson ground, fine twill hatch, gold-red diamond lattice + pin stripes."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    col = np.empty(x.shape + (3,), dtype=np.float64)
    col[:] = _RED_A
    hatch = ((np.floor(x / 0.012) + np.floor(y / 0.012)) % 4) == 0
    col[hatch] = 0.78 * _RED_A + 0.22 * _RED_DEEP_A
    hatch2 = ((np.floor(x / 0.014) - np.floor(y / 0.014)) % 5) == 0
    col[hatch2] = 0.86 * _RED_A + 0.14 * _RED_BRIGHT_A
    per = 0.105
    u = x / per
    v = y / per
    a = np.abs(((u + v + 0.5) % 1.0) - 0.5)
    b = np.abs(((u - v + 0.5) % 1.0) - 0.5)
    gold_line = (a < 0.060) | (b < 0.060)
    col[gold_line] = 0.55 * _GOLD_A + 0.45 * _RED_BRIGHT_A
    center_dot = (a > 0.44) & (b > 0.44)
    col[center_dot] = 0.70 * _RED_BRIGHT_A + 0.30 * _GOLD_A
    pin = ((x / 0.235 + 0.5) % 1.0) < 0.045
    col[pin] = 0.72 * _GOLD_A + 0.28 * _RED_BRIGHT_A
    return np.clip(col, 0.0, 255.0)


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


def _gold_woven(x, y, y0, y1, period):
    """Gold-thread cuff band: warm gold ground, deep gold hatch, crimson diamond centres."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    y0 = np.broadcast_to(np.asarray(y0, dtype=np.float64), x.shape)
    y1 = np.broadcast_to(np.asarray(y1, dtype=np.float64), x.shape)
    hgt = np.maximum(y1 - y0, 1e-6)
    t = (y - y0) / hgt
    per = float(period)
    col = np.empty(x.shape + (3,), dtype=np.float64)
    col[:] = _GOLD_A
    cell = max(per / 6.0, 1e-4)
    hatch = ((np.floor(x / cell).astype(np.int64) + np.floor(y / cell).astype(np.int64)) % 4) == 0
    col[hatch] = 0.62 * _GOLD_A + 0.38 * _GOLD_DEEP_A
    dx = ((x + per / 2.0) % per) - per / 2.0
    dy = y - (y0 + y1) / 2.0
    metric = np.abs(dx) / (per * 0.30) + np.abs(dy) / np.maximum(hgt * 0.30, 1e-6)
    col[metric < 1.0] = _GOLD_DEEP_A * 0.55 + _RED_DEEP_A * 0.45
    col[metric < 0.45] = _RED_A
    col[t < 0.16] = _GOLD_DEEP_A
    col[t > 0.84] = _GOLD_DEEP_A
    return np.clip(col, 0.0, 255.0)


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
    """Paint Matina's 916x568 limb_body.png: #FDBA94 skin, red woven choli + sleeves, black flats."""
    uv = rasterize_body_uv(parts)
    group, yw, xw, zw = uv["group"], uv["y_world"], uv["x_world"], uv["z_world"]
    img = np.empty((ATLAS_H, ATLAS_W, 3), dtype=np.float64)
    img[:] = _SKIN_A

    def put(mask, cols):
        img[mask] = cols

    # 1) torso: red woven choli, dark diagonal chest wrap with geometric borders, V neckline with gold piping
    m = group == 1
    if m.any():
        x, y, z = xw[m], yw[m], zw[m]
        cols = _red_weave(x, y)
        front = z < 0.08
        q = y + 0.86 * x - 1.58
        dark = front & (np.abs(q) < 0.082)
        cols[dark] = _black_fabric(x[dark], y[dark], k=0.36, freq=30.0) * 0.92
        hi = front & (q >= 0.082) & (q < 0.114)
        cols[hi] = _woven(x[hi], (q[hi] - 0.082) / 0.032, 0.0, 1.0, 0.078)
        lo = front & (q <= -0.082) & (q > -0.114)
        cols[lo] = _woven(x[lo], (q[lo] + 0.114) / 0.032, 0.0, 1.0, 0.078)
        gline = front & (q >= 0.114) & (q < 0.124)
        cols[gline] = _GOLD_A
        gline2 = front & (q <= -0.114) & (q > -0.124)
        cols[gline2] = _GOLD_A
        ax = np.abs(x)
        yn = 1.735 + 1.04 * ax
        neck = front & (y > yn) & (ax < 0.34)
        pipe = front & ~neck & (y <= yn) & (y > yn - 0.038) & (ax < 0.36)
        trim = front & ~neck & (y <= yn - 0.038) & (y > yn - 0.060) & (ax < 0.37)
        cols[trim] = _RED_BRIGHT_A
        cols[pipe] = _GOLD_A
        cols[neck] = _SKIN_A
        put(m, cols)

    # 2) arms: long red woven sleeves; hands and wrists stay skin
    m = group == 2
    if m.any():
        x, y = xw[m], yw[m]
        cols = np.empty((x.size, 3), dtype=np.float64)
        cols[:] = _SKIN_A
        slv = y >= 0.48
        cols[slv] = _red_weave(x[slv], y[slv])
        put(m, cols)

    # 3) legs: bare skin (no tights) below the long black Haku Patasi
    #    (group 3 keeps the base #FDBA94 skin fill)

    # 4) feet: black flat shoes with a red geometric trim band at the opening and deep sole
    m = group == 4
    if m.any():
        x, y = xw[m], yw[m]
        cols = np.empty((x.size, 3), dtype=np.float64)
        cols[:] = _SKIN_A
        shoe_top, sole_top = -1.74, -2.045
        sole = y < sole_top
        upper = (y >= sole_top) & (y < -1.80)
        trim = (y >= -1.80) & (y < shoe_top)
        cols[sole] = _BLACK_DEEP_A
        if upper.any():
            sheen = 0.5 + 0.5 * np.sin(x[upper] * 34.0 + y[upper] * 7.0)
            cols[upper] = (_SHOES_A[None, :] + (_BLACK_LIGHT_A - _SHOES_A)[None, :] * (0.24 * sheen)[:, None])
        cols[trim] = _woven(x[trim], y[trim], -1.80, shoe_top, 0.074)
        put(m, cols)

    # Reserved lower-arm block: full-length red woven sleeve + gold cuff at the wrist end.
    x0, y0, x1, y1 = LOWER_ARM_PATCH_RECT
    pw, ph = x1 - x0, y1 - y0
    yy, xx = np.mgrid[0:ph, 0:pw]
    px = (xx.ravel() + 0.5) * 0.0100 + 0.37
    py = (yy.ravel() + 0.5) * 0.0100 + 0.22
    pcols = _red_weave(px, py)
    row = yy.ravel() + y0
    cuff = row >= 53
    if cuff.any():
        pcols[cuff] = _gold_woven(px[cuff], (row[cuff] - 53.0) / 4.0, 0.0, 1.0, 0.052)
    edge = row >= 58
    pcols[edge] = _RED_DEEP_A
    img[y0:y1, x0:x1] = pcols.reshape(ph, pw, 3)

    # Pad painted islands outward so UV seams do not sample flat skin; the reserved lower-arm patch is protected.
    img = _pad_painted(img, group != 0)
    out = np.clip(img, 0.0, 255.0).round().astype(np.uint8)
    return Image.fromarray(out, "RGB")


# --------------------------------------------------------------------------- 3D garment textures
def _wrap_band(arr, x0, y0, x1, y1, half_w, period):
    """Paint a red geometric wrap border along a line in the texture (pixel coords, y down)."""
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    px, py = xx + 0.5, yy + 0.5
    vx, vy = float(x1 - x0), float(y1 - y0)
    l2 = vx * vx + vy * vy
    ln = math.sqrt(l2)
    dx, dy = px - x0, py - y0
    t = (dx * vx + dy * vy) / l2
    s = (-dx * vy + dy * vx) / ln
    inside = (t >= 0.0) & (t <= 1.0) & (np.abs(s) <= half_w)
    if not inside.any():
        return
    xi, yi, ti, si = px[inside], py[inside], t[inside], s[inside]
    q = si / half_w
    cols = np.empty((xi.size, 3), dtype=np.float64)
    cols[:] = _RED_A
    hatch = ((np.floor(xi / 4.0).astype(np.int64) + np.floor(yi / 4.0).astype(np.int64)) % 4) == 0
    cols[hatch] = 0.72 * _RED_A + 0.28 * _RED_DEEP_A
    a = (ti * ln) / float(period)
    dphase = np.abs(((a + 0.5) % 1.0) - 0.5)
    metric = np.abs(q) / 0.62 + dphase / 0.44
    cols[metric < 1.0] = _RED_DEEP_A
    cols[metric < 0.52] = _RED_BRIGHT_A
    edge_in = (np.abs(q) >= 0.74) & (np.abs(q) < 0.86)
    cols[edge_in] = _RED_BRIGHT_A
    cols[np.abs(q) >= 0.86] = _RED_DEEP_A
    cols[np.abs(q) > 0.96] = _RED_DEEP_A
    arr[inside] = np.clip(cols, 0.0, 255.0)


def paint_skirt_texture(w=512, h=512):
    """512x512 long Haku Patasi: black pleated field, red diamond hem border, red diagonal wrap borders.

    `_finalize_acc` wraps u over 0.05..0.95 (460.8 px at w=512), so the 16-diamond hem motif and the black
    pleat shading use period 460.8/16 = 28.8 px: phase-locked at the back UV seam (columns 25 and 486 match).
    v=0.05 is the hem (top image rows), v=0.95 the waist (bottom rows).
    """
    u0, u1 = 0.05, 0.95
    period = (u1 - u0) * w / 16.0
    x = np.arange(w, dtype=np.float64) + 0.5
    y = np.arange(h, dtype=np.float64)[:, None] + 0.5
    t = 0.5 + 0.5 * np.sin(2.0 * math.pi * (x - u0 * w) / period)
    blend = 0.30 + 0.38 * t
    arr = np.empty((h, w, 3), dtype=np.float64)
    field = _BLACK_DEEP_A[None, :] + (_BLACK_LIGHT_A - _BLACK_DEEP_A)[None, :] * blend[:, None]
    arr[:] = field[None, :, :]
    cloth = 0.5 + 0.5 * np.sin(y * 0.47 + x[None, :] * 0.085)
    arr += (_BLACK_LIGHT_A - _BLACK_DEEP_A)[None, None, :] * (0.055 * (cloth - 0.5))[..., None]
    arr = np.clip(arr, 0.0, 255.0)

    # deep hem edge + geometric hem border + lower rule
    arr[:26] = _RED_DEEP_A
    yy, xx = np.meshgrid(np.arange(26, 70, dtype=np.float64) + 0.5, x, indexing="ij")
    arr[26:70] = _woven(xx.ravel(), yy.ravel(), 26.0, 70.0, period).reshape(44, w, 3)
    arr[70:76] = _RED_DEEP_A
    # waistband (mostly tucked under the 3D patuka)
    arr[470:486] = _RED_DEEP_A
    yy, xx = np.meshgrid(np.arange(440, 470, dtype=np.float64) + 0.5, x, indexing="ij")
    arr[440:470] = _woven(xx.ravel(), yy.ravel(), 440.0, 470.0, period).reshape(30, w, 3)
    arr[486:] = _RED_DEEP_A

    # diagonal wrap borders on the front: viewer-left band runs to the hem, viewer-right band ends mid-thigh
    _wrap_band(arr, 256.0, 492.0, 322.0, 50.0, 16.0, 26.0)
    _wrap_band(arr, 256.0, 490.0, 172.0, 142.0, 15.0, 24.0)
    out = np.clip(arr, 0.0, 255.0).round().astype(np.uint8)
    return Image.fromarray(out, "RGB")


def paint_patuka_texture(w=256, h=128):
    """256x128 crimson patuka wrap: horizontal woven stripes, gold-thread rules and repeating diamond brocade."""
    u0, u1 = 0.05, 0.95
    period = (u1 - u0) * w / 8.0
    x = np.arange(w, dtype=np.float64)[None, :] + 0.5
    y = np.arange(h, dtype=np.float64)[:, None] + 0.5
    arr = np.empty((h, w, 3), dtype=np.float64)
    arr[:] = _RED_A
    twill = ((np.floor(x / 4.0).astype(np.int64) + np.floor(y / 4.0).astype(np.int64)) % 4) == 0
    arr[0:1] = _RED_A
    arr = np.where(twill[..., None], 0.76 * _RED_A + 0.24 * _RED_DEEP_A, arr)

    for ya, yb, col in ((6, 12, _RED_DEEP_A), (12, 16, _GOLD_DEEP_A), (16, 20, _RED_BRIGHT_A),
                        (20, 25, _RED_DEEP_A), (25, 29, _GOLD_A),
                        (99, 103, _GOLD_A), (103, 108, _RED_DEEP_A), (108, 112, _RED_BRIGHT_A),
                        (112, 116, _GOLD_DEEP_A), (116, 122, _RED_DEEP_A)):
        arr[ya:yb] = col

    yy, xx = np.mgrid[0:h, 0:w]
    px, py = xx + 0.5, yy + 0.5
    dx = ((px - u0 * w + period / 2.0) % period) - period / 2.0
    mid = (29.0 + 99.0) / 2.0
    half_h = (99.0 - 29.0) / 2.0
    band = (py > 29.0) & (py < 99.0)
    # large diamonds with a smaller gold diamond nested inside
    d_big = np.abs(dx) / (period * 0.40) + np.abs(py - mid) / (half_h * 0.94)
    d_in = np.abs(dx) / (period * 0.20) + np.abs(py - mid) / (half_h * 0.46)
    arr[band & (d_big > 0.80) & (d_big < 1.0)] = _GOLD_A
    arr[band & (d_big > 0.62) & (d_big <= 0.80)] = _GOLD_DEEP_A
    arr[band & (d_in < 1.0)] = _GOLD_DEEP_A * 0.4 + _RED_DEEP_A * 0.6
    arr[band & (d_in < 0.48)] = _GOLD_A
    # small diamond rosettes between the large cells at top/bottom of brocade band
    dx2 = ((px - u0 * w) % period) - period / 2.0
    for cy in (43.0, 85.0):
        d2 = np.abs(dx2) / (period * 0.17) + np.abs(py - cy) / (half_h * 0.22)
        arr[band & (d2 < 1.0)] = _GOLD_A
        arr[band & (d2 < 0.45)] = _RED_DEEP_A
    out = np.clip(arr, 0.0, 255.0).round().astype(np.uint8)
    return Image.fromarray(out, "RGB")


def paint_shawl_texture(w=256, h=256):
    """256x256 ivory shawl: soft woven off-white ground with red geometric borders on both long edges."""
    border = int(round(0.155 * w))
    x = np.arange(w, dtype=np.float64)[None, :] + 0.5
    y = np.arange(h, dtype=np.float64)[:, None] + 0.5
    arr = np.empty((h, w, 3), dtype=np.float64)
    arr[:] = _IVORY_A
    # subtle cloth weave / slub variation
    grain = 0.5 + 0.5 * np.sin(x * 2.1 + y * 0.07) * np.sin(y * 1.7 + 0.4)
    threads = 0.5 + 0.5 * np.sin(x * 2.95) * np.sin(y * 2.35)
    arr += (_IVORY_BRIGHT_A - _IVORY_A)[None, None, :] * (0.45 * grain + 0.35 * threads)[..., None]
    arr += (_IVORY_DEEP_A - _IVORY_A)[None, None, :] * (0.10 * (1.0 - threads) + 0.08 * y / h)[..., None]
    # light red woven border strips on both edges, with geometric diamonds running along the length
    period = 24.0
    yy, xx = np.meshgrid(np.arange(h, dtype=np.float64) + 0.5, np.arange(border, dtype=np.float64) + 0.5, indexing="ij")
    arr[:, :border] = _woven(yy.ravel(), xx.ravel(), 0.0, float(border), period).reshape(h, border, 3)
    xr = (w - 1 - np.arange(border, dtype=np.float64)) + 0.5
    xx2, yy2 = np.meshgrid(xr, np.arange(h, dtype=np.float64) + 0.5)
    arr[:, w - border:] = _woven(yy2.ravel(), xx2.ravel(), 0.0, float(border), period).reshape(h, border, 3)
    # thin deep-red piping on the ivory side of each border
    for c in (border, w - border - 1):
        arr[:, c] = 0.55 * _RED_DEEP_A + 0.45 * _IVORY_DEEP_A
    out = np.clip(arr, 0.0, 255.0).round().astype(np.uint8)
    return Image.fromarray(out, "RGB")

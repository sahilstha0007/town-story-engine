"""Build the Nepali cast (2026-12-15, see NEPALI_TOWN.md).

    export LOCALAPPDATA=/mnt/c/Users/gauta/AppData/Local
    .venv/bin/python tools/build_np_characters.py [aakash|aakash_topi|hari|rita|gita ...]

Runs build_avatar.build() per spec (out_root=assets/avatars_classic), then the
built-only edits a plain rebuild would wipe, in order: hair deform -> texture paint.
  aakash:      Remy fringe lift (SAHIL.md §4)
  rita/gita:   Nora hair tint + front-lock tuck + poke-through face deletions (PRASHNA.md §4)
  rita:        kurtha tunic painted down the upper legs
  gita:        ankle skirt + red border paint, pote/tilhari necklace paint
Topi characters (hari, aakash_topi) need no post-edit: spec key "topi" in build_avatar.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import build_avatar  # noqa: E402
from rbx import composite  # noqa: E402
from rbx.mesh import parse_mesh  # noqa: E402

OUT_ROOT = os.path.join(ROOT, "assets", "avatars_classic")
MESH_DIR = os.path.join(composite.roblox_content_dir(), "avatar", "meshes")
W, H = 1024, 512


def _load(name):
    p = os.path.join(OUT_ROOT, name, "avatar.json")
    return json.load(open(p)), p


def _save(av, p):
    json.dump(av, open(p, "w"))


def fringe_lift(name):
    av, p = _load(name)
    verts = av["accessories"][0]["verts"]
    n = 0
    for v in verts:
        if v[2] < -0.55 and v[1] < 0.45:
            f = min(1.0, max(0.0, (0.45 - v[1]) / 0.93))
            v[1] += 0.38 * f
            n += 1
        if v[1] > 0.95:
            v[1] = 0.95 + (v[1] - 0.95) * 0.70
    _save(av, p)
    print("%s fringe lift: %d verts" % (name, n))


def hair_tuck(name, tint):
    av, p = _load(name)
    acc = av["accessories"][0]
    acc["tint"] = tint
    verts = acc["verts"]
    tucked = 0
    for v in verts:
        if v[2] < -0.55 and v[1] < 0.10:
            v[2] += 0.78
            v[0] += 0.24 if v[0] >= 0 else -0.24
            tucked += 1
    # poke-through deletions (PRASHNA.md §4): drop faces poking through the torso/clothes
    V = np.array(verts)
    faces = acc["faces"]
    steps = [
        lambda c: (-1.02 < c[0] < 1.02 and -2.02 < c[1] < 0.02 and -0.52 < c[2] < 0.52 and abs(c[0]) > 0.82),
        lambda c: (-1.02 < c[0] < 1.02 and -2.02 < c[1] < 0.02 and -0.52 < c[2] < 0.52 and abs(c[0]) > 0.68),
        lambda c: (abs(c[0]) > 0.85 and c[1] < -0.3 and -1.02 < c[0] < 1.02 and -0.52 < c[2] < 0.52),
        lambda c: (c[2] < -0.48 and c[1] < -0.15),
    ]
    # steps 1-2 as one pass with the tighter bound after the looser (order between them is immaterial)
    kept = []
    dropped = 0
    for f in faces:
        c = V[f].mean(axis=0)
        drop = False
        if -1.02 < c[0] < 1.02 and -2.02 < c[1] < 0.02 and -0.52 < c[2] < 0.52 and abs(c[0]) > 0.68:
            drop = True
        elif abs(c[0]) > 0.85 and c[1] < -0.3 and -1.02 < c[0] < 1.02 and -0.52 < c[2] < 0.52:
            drop = True
        elif c[2] < -0.48 and c[1] < -0.15:
            drop = True
        if drop:
            dropped += 1
        else:
            kept.append(f)
    acc["faces"] = kept
    _save(av, p)
    print("%s hair tuck: %d verts tucked, %d faces dropped, %d kept" % (name, tucked, dropped, len(kept)))


def paint_part(img, mesh_name, fn):
    """Rasterise a body mesh into the atlas `img` (RGBA np array), painting where fn(pos)->(mask, colors01) says.
    NOTE body.png is 2048x1024 (paint_atlas scale=2) - UVs must scale by the ACTUAL image size."""
    W, H = img.shape[1], img.shape[0]
    m = parse_mesh(open(os.path.join(MESH_DIR, mesh_name + ".mesh"), "rb").read())
    V = np.array(m["verts"], dtype=float)
    T = np.array(m["uvs"], dtype=float)
    P = T * np.array([W, H])
    painted = 0
    covered = np.zeros((H, W), dtype=bool)
    for f in m["faces"]:
        (x0, y0), (x1, y1), (x2, y2) = P[f[0]], P[f[1]], P[f[2]]
        a, b, c, d = x1 - x0, x2 - x0, y1 - y0, y2 - y0
        det = a * d - b * c
        if abs(det) < 1e-9:
            continue
        xa, xb = max(int(np.floor(min(x0, x1, x2))), 0), min(int(np.ceil(max(x0, x1, x2))), W)
        ya, yb = max(int(np.floor(min(y0, y1, y2))), 0), min(int(np.ceil(max(y0, y1, y2))), H)
        if xb <= xa or yb <= ya:
            continue
        gx, gy = np.meshgrid(np.arange(xa, xb), np.arange(ya, yb))
        dx, dy = gx - x0, gy - y0
        w1 = (dx * d - b * dy) / det
        w2 = (a * dy - dx * c) / det
        w0 = 1 - w1 - w2
        mask = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if not mask.any():
            continue
        pos = w0[mask][:, None] * V[f[0]] + w1[mask][:, None] * V[f[1]] + w2[mask][:, None] * V[f[2]]
        hit, cols = fn(pos)
        if not hit.any():
            continue
        rows = gy[mask][hit]
        colidx = gx[mask][hit]
        img[rows, colidx, :3] = (cols[hit] * 255).astype(np.uint8)
        painted += int(hit.sum())
        covered[ya:yb, xa:xb] |= mask
    return painted


def _c(hexstr):
    h = hexstr.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def texture_paint(name, jobs):
    path = os.path.join(OUT_ROOT, name, "body.png")
    img = np.array(Image.open(path).convert("RGBA"))
    total = 0
    for part_mesh, fn in jobs:
        n = paint_part(img, part_mesh, fn)
        print("%s paint %s: %d texels" % (name, part_mesh, n))
        total += n
    Image.fromarray(img, "RGBA").save(path)
    return total


def rita_leg(pos):
    y = pos[:, 1]
    cols = np.zeros((len(pos), 3))
    mask = y > 0.12
    cols[mask] = _c("#0E7C7B")
    hem = (y <= 0.12) & (y > 0.06)
    cols[hem] = _c("#F2C230")
    return mask | hem, cols


def gita_leg(pos):
    y = pos[:, 1]
    cols = np.zeros((len(pos), 3))
    black, red, gold = _c("#141416"), _c("#A61C24"), _c("#D4AF37")
    m1 = y > -0.52
    cols[m1] = black
    m2 = (y <= -0.52) & (y > -0.70)
    cols[m2] = red
    m3 = (y <= -0.70) & (y > -0.76)
    cols[m3] = gold
    m4 = (y <= -0.76) & (y > -0.84)
    cols[m4] = black
    return m1 | m2 | m3 | m4, cols


def _seg_dist(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    t = np.clip((wx * vx + wy * vy) / (vx * vx + vy * vy), 0, 1)
    return np.hypot(px - (ax + t * vx), py - (ay + t * vy))


def gita_torso(pos):
    x, y, z = pos[:, 0], pos[:, 1], pos[:, 2]
    front = z < -0.42
    cols = np.zeros((len(pos), 3))
    d1 = _seg_dist(x, y, 0.0, 0.74, -0.44, -0.12)
    d2 = _seg_dist(x, y, 0.0, 0.74, 0.44, -0.12)
    pote = front & ((d1 < 0.038) | (d2 < 0.038)) & (y > -0.16)
    cols[pote] = _c("#187A42")
    gold = _c("#D4AF37")
    til = front & (np.abs(x) < 0.055) & (y < -0.10) & (y > -0.32)
    cols[til] = gold
    return pote | til, cols


def pangden_leg(pos):
    """Sherpa pangden apron: front (+back) horizontal rainbow wool stripes over the skirt front."""
    y, z = pos[:, 1], pos[:, 2]
    cols = np.zeros((len(pos), 3))
    # documented pangden palette (no canonical order): black, indigo, turquoise, white, green, yellow, red, purple
    band_cols = ["#17181C", "#2B3A8E", "#2AB0A6", "#F2EDE4", "#1E7A46", "#F2C230", "#A61C24", "#7A3A8E"]
    zone = (np.abs(z) > 0.42) & (y < 0.55) & (y > -0.45)
    idx = np.floor((0.55 - y) / 0.16).astype(int) % len(band_cols)
    for i, c in enumerate(band_cols):
        cols[zone & (idx == i)] = _c(c)
    return zone, cols


def sujata_torso(pos):
    """Coral + turquoise bead necklace V (alternating by height)."""
    x, y, z = pos[:, 0], pos[:, 1], pos[:, 2]
    front = z < -0.42
    d1 = _seg_dist(x, y, 0.0, 0.74, -0.42, -0.10)
    d2 = _seg_dist(x, y, 0.0, 0.74, 0.42, -0.10)
    near = front & ((d1 < 0.04) | (d2 < 0.04)) & (y > -0.14)
    cols = np.zeros((len(pos), 3))
    cols[near & (np.sin(y * 42.0) > 0)] = _c("#E4572E")       # coral
    cols[near & (np.sin(y * 42.0) <= 0)] = _c("#2AB0A6")      # turquoise
    return near, cols


def kamala_torso(pos):
    """Gold dots along the black ghalek sash band (same edge line as outfit.py kurtha sash)."""
    x, y, z = pos[:, 0], pos[:, 1], pos[:, 2]
    front = z < -0.42
    edge = 0.55 - 0.75 * (y + 1.0) / 2.0
    band = front & (np.abs(x - edge) < 0.15)
    dots = band & (np.sin(y * 36.0) > 0.25)
    cols = np.zeros((len(pos), 3))
    cols[dots] = _c("#D4AF37")
    return dots, cols


def kamala_leg(pos):
    """Long fariya skirt to the ankles with a gold hem line."""
    y = pos[:, 1]
    cols = np.zeros((len(pos), 3))
    m1 = y > -0.55
    cols[m1] = _c("#4A1F2A")
    m2 = (y <= -0.55) & (y > -0.63)
    cols[m2] = _c("#D4AF37")
    return m1 | m2, cols


def sita_leg(pos):
    """School skirt extended below the knee (navy, light hem stitch)."""
    y = pos[:, 1]
    cols = np.zeros((len(pos), 3))
    m1 = y > -0.35
    cols[m1] = _c("#232C4E")
    m2 = (y <= -0.35) & (y > -0.41)
    cols[m2] = _c("#7FB8D8")
    return m1 | m2, cols


POST = {
    "aakash": [lambda: fringe_lift("aakash")],
    "sujata": [lambda: hair_tuck("sujata", [0.42, 0.36, 0.32]),
               lambda: texture_paint("sujata", [("leftleg", pangden_leg), ("rightleg", pangden_leg),
                                                 ("torso", sujata_torso)])],
    "kamala": [lambda: hair_tuck("kamala", [0.40, 0.34, 0.30]),
               lambda: texture_paint("kamala", [("torso", kamala_torso),
                                                 ("leftleg", kamala_leg), ("rightleg", kamala_leg)])],
    "suraj": [lambda: fringe_lift("suraj")],
    "sita": [lambda: hair_tuck("sita", [0.45, 0.38, 0.34]),
             lambda: texture_paint("sita", [("leftleg", sita_leg), ("rightleg", sita_leg)])],
    "rita": [lambda: hair_tuck("rita", [0.50, 0.42, 0.36]),
             lambda: texture_paint("rita", [("leftleg", rita_leg), ("rightleg", rita_leg)])],
    "gita": [lambda: hair_tuck("gita", [1.30, 1.30, 1.42]),
             lambda: texture_paint("gita", [("leftleg", gita_leg), ("rightleg", gita_leg),
                                             ("torso", gita_torso)])],
    "aakash_topi": [],
    "hari": [],
}


def main():
    names = sys.argv[1:] or list(POST.keys())
    for name in names:
        spec = os.path.join(ROOT, "avatars_classic", name + ".json")
        print("=== build %s ===" % name)
        build_avatar.build(spec, out_root=OUT_ROOT)
        for fn in POST.get(name, []):
            fn()
        print("=== done %s ===" % name)


if __name__ == "__main__":
    main()

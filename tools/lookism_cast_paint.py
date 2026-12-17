#!/usr/bin/env python3
"""Built-only edits for the Lookism cast: hair texture recolours + Remy fringe lift.
Run after build_avatar.build(): .venv/bin/python lookism_cast_paint.py [names...]
Body/outfit painting lives in lookism_cast_detail.py (runs after this).
"""
import json, os, sys
import numpy as np
from PIL import Image

ROOT = os.path.expanduser("~/town-story-engine")
BUILT = os.path.join(ROOT, "assets", "avatars_classic")

REMY = 139952763739095
BEN = 119537025570923
MESSY = 10376960504
KAI = 78195816190825
DOCTOR = 11111488248
MOM = 14770789212
PAL = 63690008
NORA = 10154313766
SAM = 5645317235

# name -> (accessory id, dark rgb, light rgb, gamma)
HAIR = {
    "daniel_new": (BEN, (12, 12, 16), (54, 54, 66), 1.0),
    "logan": (MESSY, (118, 84, 38), (238, 202, 122), 0.95),
    "mrs_park": (MOM, (38, 24, 14), (112, 76, 50), 1.0),
    "zack": (KAI, (14, 14, 18), (56, 56, 68), 1.0),
    "mira": (NORA, (26, 17, 12), (92, 62, 42), 1.0),
    "vasco": (KAI, (14, 14, 18), (56, 56, 68), 1.0),
    "hyeji": (NORA, (12, 12, 16), (52, 52, 62), 1.0),
    "mae": (SAM, (176, 150, 108), (250, 240, 214), 0.95),
    "soojin": (NORA, (12, 12, 16), (52, 52, 62), 1.0),
    "gun": (KAI, (14, 14, 18), (56, 56, 68), 1.0),
    "james": (PAL, (168, 140, 86), (250, 232, 178), 0.92),
    "johan": (REMY, (188, 104, 134), (255, 206, 220), 0.9),
}
HAIR_LIFT = ("daniel", "johan", "jake", "beom", "goo")


def recolor_acc(path, dark, light, gamma=1.0):
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im, dtype=np.float32)
    rgb = a[..., :3]
    lum = rgb.mean(axis=2)
    alpha = a[..., 3] > 0
    if alpha.any():
        lo, hi = np.percentile(lum[alpha], [3, 97])
        if hi - lo < 1e-3:
            hi = lo + 1.0
        t = np.clip((lum - lo) / (hi - lo), 0, 1) ** gamma
    else:
        t = lum
    d = np.array(dark, np.float32).reshape(1, 1, 3)
    l = np.array(light, np.float32).reshape(1, 1, 3)
    a[..., :3] = d + (l - d) * t[..., None]
    Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), "RGBA").save(path)


def lift_remy_hair(name):
    """Built-only edit from SAHIL.md: lift the Remy hair fringe so the eyes show (copy Sahil's edited mesh)."""
    src = os.path.join(BUILT, "sahil", "avatar.json")
    dst = os.path.join(BUILT, name, "avatar.json")
    sa = json.load(open(src))
    ha = next(a for a in sa["accessories"] if str(a["id"]) == str(REMY))
    da = json.load(open(dst))
    ok = False
    for i, a in enumerate(da.get("accessories", [])):
        if str(a["id"]) == str(REMY):
            da["accessories"][i] = json.loads(json.dumps(ha))
            ok = True
    if ok:
        json.dump(da, open(dst, "w"))
    print("lifted remy hair mesh:", name, ok)


def run(name):
    if name in HAIR_LIFT:
        lift_remy_hair(name)
    if name in HAIR:
        aid, dark, light, gamma = HAIR[name]
        p = os.path.join(BUILT, name, "acc_%d.png" % aid)
        if os.path.exists(p):
            recolor_acc(p, dark, light, gamma)
            print("recoloured hair:", name, aid)
        else:
            print("MISSING hair texture:", name, p)
    print("painted", name)


if __name__ == "__main__":
    names = sys.argv[1:] or list(dict.fromkeys(list(HAIR_LIFT) + list(HAIR)))
    for n in names:
        run(n)
    print("PAINT_DONE")

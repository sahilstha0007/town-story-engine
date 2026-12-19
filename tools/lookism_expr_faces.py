#!/usr/bin/env python3
"""Generate own expression faces for the R6 Lookism cast (assets/generated/faces/<char>_<expr>.png).

The renderer swaps a head decal to "<avatar>_<expr>.png" for plan face actions (and "neutral" back to the
avatar's own base face). Without these files, expressions on the Lookism cast would fall back to the generic
googly engine faces, which look like a different character.

Run:  .venv/bin/python tools/lookism_expr_faces.py [--sheet out.jpg] [--jobs N] [chars...]
"""
import argparse
import multiprocessing as mp
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

FACES = os.path.join(ROOT, "assets", "generated", "faces")

# extra expressions used by the Lookism chapter plans (on top of pretty_faces.EXPRESSIONS)
NEW_EXPR = {
    "pain": dict(close="calm", brow_in=4.2, brow_out=-1.6, brow_dy=1.0, smile_add=-5.6,
                 mouth_open=0.55, mouth_w=0.60, mouth_h=0.72, asym=0.8),
    "teary": dict(eye_open=1.06, brow_in=-3.6, brow_out=1.4, smile_add=-4.4, mouth_w=0.82, mouth_h=0.9,
                  tears=True, gaze_dy=1.0),
    "sob": dict(close="calm", brow_in=-4.4, brow_out=1.8, smile_add=-5.4, mouth_open=0.52, mouth_w=0.66,
                mouth_h=0.80, tears=True),
    "confused": dict(eye_open=1.04, brow_in=-0.4, brow_out=0.4, brow_l=-3.2, brow_r=1.4, smile_add=-2.2,
                     asym=1.8, mouth_open=0.10, mouth_w=0.80, mouth_h=0.95),
    "scream": dict(eye_open=1.28, brow_dy=-4.6, brow_in=0.8, brow_out=-0.6, smile_add=0.0, mouth_open=1.25,
                   mouth_w=0.66, round_mouth=True, pupil=0.80),
}

# expressions the three chapter clips actually use on each Lookism cast member (after face aliases)
NEEDED = {
    "daniel": ["angry", "confused", "cry", "happy", "pain", "sad", "scream", "shock", "sleepy", "smug", "sob", "teary", "worried"],
    "daniel_new": ["angry", "confused", "happy", "sad", "shock", "sleepy", "smug", "worried"],
    "logan": ["angry", "happy", "shock", "smug"],
    "mrs_park": ["angry", "cry", "sad", "shock", "teary", "worried"],
    "zack": ["angry", "confused", "happy", "pain", "scream", "shock", "sleepy", "smug", "worried"],
    "mira": ["happy", "shock", "worried"],
    "vasco": ["angry", "happy", "shock"],
}


def _styles():
    import pretty_faces as pf
    import lookism_cast_faces as lcf
    for k, v in NEW_EXPR.items():
        pf.EXPR[k] = v
    S = lcf.build_styles()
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
    return pf, lcf


def _work(job):
    pf, lcf = _styles()
    name, expr = job
    im = lcf.draw_extras(pf.render_face(name, expr, 1024), name)
    out = os.path.join(FACES, "%s_%s.png" % (name, expr))
    im.save(out)
    return "%s_%s" % (name, expr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chars", nargs="*")
    ap.add_argument("--jobs", type=int, default=min(10, os.cpu_count() or 4))
    ap.add_argument("--sheet", default=None, help="write a contact sheet jpg for review")
    a = ap.parse_args()
    chars = a.chars or list(NEEDED)
    jobs = [(n, ex) for n in chars for ex in NEEDED[n]]
    with mp.Pool(a.jobs) as pool:
        for done in pool.imap_unordered(_work, jobs):
            print("wrote", done, flush=True)
    if a.sheet:
        from PIL import Image, ImageDraw
        pf, _ = _styles()
        cell = 200
        sheet = Image.new("RGB", (cell * 10, cell * len(chars)), (40, 40, 40))
        d = ImageDraw.Draw(sheet)
        for r, n in enumerate(chars):
            skin = tuple(int(v) for v in pf.STYLES[n]["skin"])
            for c, ex in enumerate(NEEDED[n]):
                im = Image.open(os.path.join(FACES, "%s_%s.png" % (n, ex))).convert("RGBA")
                bg = Image.new("RGBA", (1024, 1024), skin + (255,))
                bg.alpha_composite(im)
                sheet.paste(bg.convert("RGB").resize((cell, cell), Image.LANCZOS), (c * cell, r * cell))
                d.text((c * cell + 4, r * cell + 2), n + ":" + ex, fill=(255, 255, 0))
        sheet.save(a.sheet, quality=88)
        print("sheet", a.sheet)


if __name__ == "__main__":
    main()

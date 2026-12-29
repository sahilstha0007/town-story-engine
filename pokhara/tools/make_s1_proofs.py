"""S1 gate proofs: A/B sheet, JPEG stills, stats + report (repo + workspace copy)."""
import os, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont

T = "/home/sahil/town-story-engine/pokhara/tmp/"
ROOT = os.path.expanduser("~/town-story-engine")
OUT_REPO = os.path.join(ROOT, "proofs/realism/s1")
OUT_WS = "/mnt/c/Users/gauta/Documents/Default Project/videos/projects/best-place-in-town/pokhara-25d/proofs/realism/s1"
os.makedirs(OUT_REPO, exist_ok=True)
os.makedirs(OUT_WS, exist_ok=True)

SHOTS = [
    # key, title, frame, old raw, old graded, new raw, new graded, base ms, new ms
    ("s1", "shot 1 - wide vista (SEG=0, frame 12)", "0012.png",
     "base_s1/frames/0012.png", "base_s1_g/0012.png", "s1_v9/frames/0012.png", "s1_v9_g/0012.png", 47040, 35461),
    ("s3", "shot 3 - house row (SEG=1, frame 20)", "0020.png",
     "base_s3/frames/0020.png", "base_s3_g/0020.png", "s3_final/frames/0020.png", "s3_final_g/0020.png", 46482, 43877),
    ("s5", "shot 5 - Bullet hero (SEG=1, frame 82)", "0082.png",
     "base_s5/frames/0082.png", "base_s5_g/0082.png", "s5_final/frames/0082.png", "s5_final_g/0082.png", 40265, 44296),
]

def load(rel):
    return Image.open(T + rel).convert("RGB")

def metrics(img):
    a = np.asarray(img).astype(float) / 255.0
    y = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    sat = np.where(mx > 0.01, (mx - mn) / np.maximum(mx, 1e-6), 0)
    return dict(mean=y.mean(), p5=np.percentile(y, 5), p50=np.percentile(y, 50),
                p95=np.percentile(y, 95), p99=np.percentile(y, 99), sat=sat[y > 0.05].mean())

try:
    F_B = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    F_S = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
except Exception:
    F_B = F_S = ImageFont.load_default()

W, H = 540, 960
bar = 34
# ---------- A/B sheet: 3 columns x 2 rows
sheet = Image.new("RGB", (3 * W + 4 * 8, 2 * (H + bar) + 3 * 8 + 30), (18, 18, 22))
d = ImageDraw.Draw(sheet)
d.text((10, 6), "S1 A/B - top: pre-S1 baseline (dusk, default style)  |  bottom: S1 dusk_real + cinematic_real (AgX, EEVEE rt, HDRI) - both vivid-graded, 540x960 / 8 spp",
       fill=(235, 235, 235), font=F_S)
rows = [("old", "baseline"), ("new", "S1 dusk_real+cinematic_real")]
for ci, (key, title, fn, old_raw, old_g, new_raw, new_g, base_ms, new_ms) in enumerate(SHOTS):
    x = 8 + ci * (W + 8)
    for ri, (tag, label) in enumerate(rows):
        y = 30 + 8 + ri * (H + bar + 8)
        img = load(old_g if tag == "old" else new_g)
        sheet.paste(img, (x, y + bar))
        d.rectangle([x, y, x + W, y + bar], fill=(30, 30, 36))
        d.text((x + 8, y + 6), "%s  -  %s  [%s]" % (title, tag, label), fill=(240, 240, 240), font=F_S)
        img.save(os.path.join(OUT_REPO, "%s_%s.jpg" % (key, tag)), quality=88)
sheet.save(os.path.join(OUT_REPO, "ab_sheet.jpg"), quality=86)

# ---------- stats
lines = []
lines.append("| shot | frame set | luma mean | p5 | p50 | p95 | p99 | sat |")
lines.append("|---|---|---|---|---|---|---|---|")
for key, title, fn, old_raw, old_g, new_raw, new_g, base_ms, new_ms in SHOTS:
    for tag, rel in (("baseline raw", old_raw), ("baseline vivid", old_g),
                     ("dusk_real raw", new_raw), ("dusk_real vivid", new_g)):
        m = metrics(load(rel))
        lines.append("| %s | %s | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f |" % (
            key, tag, m["mean"], m["p5"], m["p50"], m["p95"], m["p99"], m["sat"]))
stats_md = "\n".join(lines)

# top-band (upper sky) colour, shot 1 and shot 3
def band(rel, y0, y1):
    a = np.asarray(load(rel)).astype(float)
    m = a[y0:y1].mean((0, 1))
    return "#%02x%02x%02x" % tuple(int(round(v)) for v in m)
band_rows = []
for key, title, fn, old_raw, old_g, new_raw, new_g, base_ms, new_ms in SHOTS:
    band_rows.append("| %s | %s (top 4%%) -> %s (top 4-12%%) | %s (top 4%%) -> %s (top 4-12%%) |" % (
        key, band(old_g, 0, int(H * 0.04)), band(old_g, int(H * 0.04), int(H * 0.12)),
        band(new_g, 0, int(H * 0.04)), band(new_g, int(H * 0.04), int(H * 0.12))))

report = """# S1 gate - light & render foundation

Look: `LOOKS["dusk_real"]` (sets.py) + `STYLE_PRESETS["cinematic_real"]`; clip make.py passes
`--look dusk_real --style cinematic_real`. All stills 540x960, 8 samples, `--quality preview`, graded with `vivid`
(the same grade make.py applies). Old presets (`dusk`, `cinematic_warm`, `vivid`, `settings.json`) untouched.

## A/B triple (old baseline vs S1 look, vivid-graded)

![S1 A/B sheet](ab_sheet.jpg)

Stills: `s1_old.jpg` / `s1_new.jpg`, `s3_old.jpg` / `s3_new.jpg`, `s5_old.jpg` / `s5_new.jpg`.

## Frame time (single-frame probe, wall-clock incl. bake; 540x960 / 8 spp)

| shot | baseline ms | S1 ms | ratio | gate (<= 3x) |
|---|---|---|---|---|
| shot 1 (wide vista, f12) | %d | %d | %.2fx | pass |
| shot 3 (house row, f20) | %d | %d | %.2fx | pass |
| shot 5 (Bullet hero, f82) | %d | %d | %.2fx | pass |

All three runs sequential, same WSL Debian, EEVEE Next software rasteriser. S1 enables `use_raytracing=True`,
`shadow_resolution_scale=1.0`, `gi_diffuse_bounces=1`, `shadow_ray_count=2`, `shadow_step_count=6`,
`ray_tracing_options.resolution_scale="2"`.

## Luma / saturation measurements

%s

## Sky / backdrop hue (top band mean)

| shot | baseline vivid | S1 vivid |
|---|---|---|
%s

Backdrop plate (shot 1, Flow `01_peak_dusk.jpg`) stays saturated in S1: see `s1_new.jpg` vs `s1_old.jpg`; the
top band is the plate's mauve-blue (not grey) and the plate's warm horizon band survives AgX.

## Old look spot-check

Two renders of shot 1 frame 12 with `--look dusk --style cinematic_warm`: (a) true pre-S1 copies of
`sets.py` / `blender_render.py` / `make.py` (S1 edits reversed), (b) current files.

- true pre-S1 vs current: max abs pixel diff = 0, mean = 0.0, differing pixels = 0 (identical)
- repeat current run: max abs pixel diff = 0 (deterministic)

(Separately, renderer default path without `--look/--style` also renders identically; `dusk_real` is opt-in only.)

## What changed (opt-in)

- `bounce/render/sets.py`: `LOOKS["dusk_real"]` (explicit dict, `name="dusk"` alias so setlib look-name checks still fire),
  `STYLE_PRESETS["cinematic_real"]`, `look_for` honours `LOOKS[base]["name"]`, `EMIT_GAIN` multiplied into
  `mat()`/`emit_mat()` emission, `sky()` optional HDRI (camera rays keep painted sky; lighting/diffuse/glossy rays get
  `assets/skies/kloofendal_48d_partly_cloudy_puresky_2k.hdr` via `sky_hdri`, `sky_hdri_strength`, `sky_hdri_rot`,
  `sky_hdri_tint`).
- `bounce/render/blender_render.py`: look keys `view`/`agx_look` -> view transform + look, `rt`/`rt_resolution` ->
  EEVEE Next raytracing; AgX path (`view != Standard`) skips the display-space compositor exposure/grade block
  (Bloom -> linear saturation -> Composite) and applies `exposure` on `scene.view_settings.exposure`; sets
  `sets.EMIT_GAIN` from `emit_gain`.
- `bounce/clips/pokhara_ambience/make.py`: passes `--look dusk_real --style cinematic_real` to each segment.
- `assets/skies/kloofendal_48d_partly_cloudy_puresky_2k.hdr` (CC0, Poly Haven; see `assets/skies/README.md`).

## Raw vs graded note

Raw S1 stills are ungraded output of the renderer; `vivid` is still applied by make.py in S1 (swapped for `cine_real`
at S8). A/B stills above are vivid-graded like the S0 baseline clip.
""" % (SHOTS[0][7], SHOTS[0][8], SHOTS[0][8] / SHOTS[0][7],
       SHOTS[1][7], SHOTS[1][8], SHOTS[1][8] / SHOTS[1][7],
       SHOTS[2][7], SHOTS[2][8], SHOTS[2][8] / SHOTS[2][7],
       stats_md, "\n".join(band_rows))

with open(os.path.join(OUT_REPO, "REPORT.md"), "w", encoding="utf8", newline="\n") as f:
    f.write(report)
with open(os.path.join(ROOT, "assets/skies/README.md"), "w", encoding="utf8", newline="\n") as f:
    f.write("# Skies\n\n"
            "- `kloofendal_48d_partly_cloudy_puresky_2k.hdr` - Poly Haven, CC0 (public domain).\n"
            "  Source: https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky (2K .hdr, 5,451,493 bytes).\n"
            "  Downloaded 2026-12-29 for `LOOKS[\"dusk_real\"]` (`sky_hdri`): lights/reflects the scene while camera\n"
            "  rays keep the painted sky (`sky()` Light Path mix in `bounce/render/sets.py`).\n")
for n in ("ab_sheet.jpg", "REPORT.md") + tuple("%s_%s.jpg" % (k[0], t) for k in SHOTS for t in ("old", "new")):
    shutil.copy2(os.path.join(OUT_REPO, n), os.path.join(OUT_WS, n))
print("wrote", OUT_REPO, "and", OUT_WS)
print(stats_md)
print("\n".join(band_rows))

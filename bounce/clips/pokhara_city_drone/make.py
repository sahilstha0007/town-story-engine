"""pokhara_city drone showcase: local helper for stills, audio, join and final.

    python3 bounce/clips/pokhara_city_drone/make.py stills [--out DIR] [--res 540x960] [--samples 8]
                                                          [--times 0.5,8,21] [--sheet-only]
    python3 bounce/clips/pokhara_city_drone/make.py audio
    python3 bounce/clips/pokhara_city_drone/make.py join [--frames DIR] [--out MP4] [--res 1080x1920]
    python3 bounce/clips/pokhara_city_drone/make.py final [--res 1080x1920] [--samples 16]
                                                         [--frames DIR] [--out MP4]

stills renders story.STILL_TIMES through render_city_drone.py and builds <out>/stills_sheet.jpg
(default out: bounce/clips/pokhara_city_drone/out/storyboard). --sheet-only skips rendering and
only builds the contact sheet from existing stills in --out.
audio runs make_audio.py. join runs finish.py (grade + audio + encode + ffprobe verify) on a
frames dir; final renders any missing frames 1..720 then joins them.
"""
import argparse
import os
import subprocess
import sys
import time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
B = os.path.join(ENGINE, "bounce")
sys.path[:0] = [os.path.join(B, "tools"), HERE, ENGINE]
import settings  # noqa: E402
import story  # noqa: E402

RENDER = os.path.join(B, "tools", "render_city_drone.py")
FINISH = os.path.join(HERE, "finish.py")
OUT = os.path.join(HERE, "out")
STORYBOARD = os.path.join(OUT, "storyboard")
FINAL_FRAMES = os.path.join(OUT, "final_frames")
FINAL_MP4 = os.path.join(OUT, "pokhara_city_drone_1080p.mp4")
DEFAULT_RES, DEFAULT_SAMPLES = "540x960", 8
FINAL_RES, FINAL_SAMPLES = "1080x1920", 16
FINAL_CHUNK = 24


def _run(args, env=None, quiet=False):
    """Run render_city_drone.py in Blender, streaming our own lines. Returns the summary line."""
    cmd = [settings.blender_exe(), "-b", "--factory-startup", "--python-exit-code", "1",
           "--python", RENDER, "--"] + args
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         env=dict(os.environ, **(env or {})))
    tail, summary = [], ""
    for line in p.stdout:
        line = line.rstrip()
        tail = (tail + [line])[-25:]
        if line.startswith("summary"):
            summary = line
        if not quiet and (line.startswith(("[", "summary")) or "error:" in line.lower()):
            print(line, flush=True)
    if p.wait() != 0:
        print("\n".join(tail), flush=True)
        sys.exit("render failed (exit %d)" % p.returncode)
    return summary


def _sheet(items, out_path, cols, w):
    """items: [(label, png_path)] -> contact sheet JPG."""
    tiles = []
    for label, path in items:
        im = cv2.imread(path)
        if im is None:
            sys.exit("missing still: " + path)
        im = cv2.resize(im, (w, int(im.shape[0] * w / im.shape[1])), interpolation=cv2.INTER_AREA)
        bar = np.zeros((16, w, 3), np.uint8)
        cv2.putText(bar, label, (3, 12), cv2.FONT_HERSHEY_PLAIN, 0.9, (80, 255, 255), 1)
        tiles.append(np.vstack([bar, im]))
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
    cv2.imwrite(out_path, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
    return out_path


def stills(out_dir=None, res=DEFAULT_RES, samples=DEFAULT_SAMPLES, times=None, sheet_only=False):
    out = os.path.abspath(out_dir) if out_dir else STORYBOARD
    os.makedirs(out, exist_ok=True)
    ts = times or story.STILL_TIMES
    if not sheet_only:
        _run(["--out", out, "--res", res, "--samples", str(samples), "--engine", "eevee",
              "--look", "dusk", "--times", ",".join(str(t) for t in ts)])
    items = [(f"{t}s", os.path.join(out, story.still_name(t))) for t in ts]
    cols = 4 if len(items) > 6 else 3
    print("sheet ->", _sheet(items, os.path.join(out, "stills_sheet.jpg"), cols=cols, w=270), flush=True)


def audio():
    subprocess.run([sys.executable, os.path.join(HERE, "make_audio.py")], check=True)


def join(frames=None, out=None, res="1080x1920"):
    frames = os.path.abspath(frames) if frames else FINAL_FRAMES
    out = os.path.abspath(out) if out else FINAL_MP4
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run([sys.executable, FINISH, "--frames", frames, "--out", out, "--fps", str(story.FPS),
                    "--res", res, "--preset", "cine_real", "--expect-seconds", str(int(story.DUR))], check=True)
    return out


def final(res=FINAL_RES, samples=FINAL_SAMPLES, frames=None, out=None):
    frames = os.path.abspath(frames) if frames else FINAL_FRAMES
    os.makedirs(frames, exist_ok=True)
    total = int(round(story.DUR * story.FPS))
    t0 = time.time()
    for c0 in range(1, total + 1, FINAL_CHUNK):
        c1 = min(total, c0 + FINAL_CHUNK - 1)
        missing = [f for f in range(c0, c1 + 1)
                   if not os.path.exists(os.path.join(frames, "%04d.png" % f))]
        if not missing:
            print(f"chunk {c0}-{c1}: already done", flush=True)
            continue
        print(f"chunk {c0}-{c1}: rendering {missing[0]}-{missing[-1]} ({len(missing)} missing)", flush=True)
        _run(["--out", frames, "--fps", str(story.FPS), "--res", res, "--samples", str(samples),
              "--engine", "eevee", "--look", "dusk", "--start", str(missing[0]), "--end", str(missing[-1])])
    have = sum(os.path.exists(os.path.join(frames, "%04d.png" % f)) for f in range(1, total + 1))
    if have != total:
        sys.exit(f"error: {total - have} final frames still missing")
    out_path = join(frames, out, res)
    print(f"done -> {out_path} ({total} frames, {total / story.FPS:.2f}s) in {(time.time() - t0) / 60:.1f} min",
          flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["stills", "audio", "join", "final"])
    ap.add_argument("--out", help="stills: output dir; join/final: output mp4")
    ap.add_argument("--frames", help="join/final: rendered frames dir")
    ap.add_argument("--res", help=f"WxH (stills default {DEFAULT_RES}, join/final default {FINAL_RES})")
    ap.add_argument("--samples", type=int, help=f"stills default {DEFAULT_SAMPLES}, final default {FINAL_SAMPLES}")
    ap.add_argument("--times", help="stills: comma-separated seconds (default story.STILL_TIMES)")
    ap.add_argument("--sheet-only", action="store_true", help="stills: only build the contact sheet")
    a = ap.parse_args()
    if a.mode != "stills" and (a.times or a.sheet_only):
        ap.error("--times/--sheet-only only apply to stills")
    if a.mode == "stills":
        times = None
        if a.times:
            try:
                times = [float(v) for v in a.times.split(",") if v.strip()]
            except ValueError:
                ap.error("--times must be comma-separated seconds")
        stills(a.out, a.res or DEFAULT_RES, a.samples or DEFAULT_SAMPLES, times, a.sheet_only)
    elif a.mode == "audio":
        audio()
    elif a.mode == "join":
        join(a.frames, a.out, a.res or FINAL_RES)
    else:
        final(a.res or FINAL_RES, a.samples or FINAL_SAMPLES, a.frames, a.out)


if __name__ == "__main__":
    main()

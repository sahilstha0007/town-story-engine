"""pokhara_town walkthrough clip: stills, draft playblast, engine probe, final frames + encode.

    python3 bounce/clips/pokhara_town/make.py stills
    python3 bounce/clips/pokhara_town/make.py draft [--start F --end F] [--workers N]
    python3 bounce/clips/pokhara_town/make.py probe
    python3 bounce/clips/pokhara_town/make.py final

draft uses --engine workbench (flat, textured backdrop only): EEVEE at 360x640 costs ~3.2 s/frame whatever the
sample count (1291 frames at 15 fps = ~70 min), and parallel EEVEE got slower. Workbench workers are configurable
with --workers (default 4; use 1 on low-RAM/software-GL machines).
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
B = os.path.join(ENGINE, "bounce")
sys.path[:0] = [os.path.join(B, "tools"), HERE, ENGINE]
import post  # noqa: E402
import settings  # noqa: E402
import story  # noqa: E402

RENDER = os.path.join(B, "tools", "render_town_walk.py")
OUT = os.path.join(HERE, "out")
STORYBOARD = os.path.join(OUT, "storyboard")
DRAFT = os.path.join(OUT, "draft")
FINAL_FRAMES = os.path.join(OUT, "final_frames")
FINAL_MP4 = os.path.join(OUT, "final", "walkthrough_1080p.mp4")
DRAFT_FPS, DRAFT_RES, DRAFT_SAMPLES, DRAFT_WORKERS = 15, "360x640", 4, 4
WORKER_ENV = {"LP_NUM_THREADS": "3"}  # llvmpipe: 4 workers x 3 threads leaves headroom on 16 cores / low RAM
FINAL_CHUNK = 24


def _run(args, env=None, quiet=False):
    """Run render_town_walk.py in Blender, streaming our own lines. Returns the summary line."""
    cmd = [settings.blender_exe(), "-b", "--factory-startup", "--python-exit-code", "1", "--python", RENDER, "--"] + args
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


def stills():
    os.makedirs(STORYBOARD, exist_ok=True)
    _run(["--out", STORYBOARD, "--res", "1080x1920", "--samples", "8", "--engine", "eevee",
          "--times", ",".join(str(t) for t in story.STILL_TIMES)])
    items = [(f"{t}s", os.path.join(STORYBOARD, story.still_name(t))) for t in story.STILL_TIMES]
    print("sheet ->", _sheet(items, os.path.join(STORYBOARD, "stills_sheet.jpg"), cols=4, w=270), flush=True)


def draft(start=None, end=None, workers=None):
    frames_dir = os.path.join(DRAFT, "frames")
    logs = os.path.join(DRAFT, "logs")
    os.makedirs(frames_dir, exist_ok=True)
    os.makedirs(logs, exist_ok=True)
    for f in glob.glob(os.path.join(logs, "*.log")):
        os.remove(f)
    total = int(round(story.DUR * DRAFT_FPS)) + 1
    f0, f1 = max(1, start or 1), min(total, end or total)
    if f0 > f1:
        sys.exit("error: empty frame range")
    if (f0, f1) == (1, total):
        for f in glob.glob(os.path.join(frames_dir, "*.png")):
            os.remove(f)
    n = f1 - f0 + 1
    w = min(workers or DRAFT_WORKERS, n)
    chunks = [((f0 + (n * i) // w), (f0 + (n * (i + 1)) // w) - 1) for i in range(w)]
    t0 = time.time()
    blender = settings.blender_exe()
    procs = []
    for i, (a, b) in enumerate(chunks):
        cmd = [blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", RENDER, "--",
               "--out", frames_dir, "--fps", str(DRAFT_FPS), "--res", DRAFT_RES, "--samples", str(DRAFT_SAMPLES),
               "--engine", "workbench", "--start", str(a), "--end", str(b)]
        log = open(os.path.join(logs, f"w{i}.log"), "w")
        procs.append((subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT,
                                       env=dict(os.environ, **WORKER_ENV)), log, i, a, b))
    failed = False
    for p, log, i, a, b in procs:
        rc = p.wait()
        log.close()
        text = open(os.path.join(logs, f"w{i}.log"), errors="replace").read()
        sums = [ln for ln in text.splitlines() if ln.startswith("summary")]
        print(f"worker {i} frames {a}-{b} exit {rc}: {sums[-1] if sums else '(no summary)'}", flush=True)
        if rc != 0:
            failed = True
            print(text[-1500:], flush=True)
    if failed:
        sys.exit(1)
    dt = time.time() - t0
    got = [f for f in range(f0, f1 + 1) if os.path.exists(os.path.join(frames_dir, "%04d.png" % f))]
    print(f"rendered {len(got)}/{n} frames in {dt:.0f}s = {dt / max(1, len(got)):.2f} s/frame wall "
          f"({len(got) / max(dt, 1e-6):.2f} fps)", flush=True)
    if (f0, f1) != (1, total):
        print("partial range: skipping encode/sheet", flush=True)
        return
    if len(got) != total:
        sys.exit(f"error: {total - len(got)} frames missing, not encoding")
    mp4 = os.path.join(DRAFT, "out.mp4")
    post.encode(frames_dir, mp4, DRAFT_FPS)
    for f in glob.glob(os.path.join(DRAFT, "sheet_*.jpg")):
        os.remove(f)
    src = os.path.join(DRAFT, "_sheet_src")
    shutil.rmtree(src, ignore_errors=True)
    os.makedirs(src)
    for k, f in enumerate(range(1, total + 1, 2 * DRAFT_FPS)):
        p = os.path.join(frames_dir, "%04d.png" % f)
        if os.path.exists(p):
            dst = os.path.join(src, "%04d.png" % f)
            try:
                os.link(p, dst)
            except OSError:
                shutil.copy2(p, dst)
    post.sheet(src, DRAFT, DRAFT_FPS, per=15, cols=5, w=140)
    shutil.rmtree(src, ignore_errors=True)
    print(f"done -> {mp4} ({total} frames, {total / DRAFT_FPS:.2f}s)", flush=True)
    print("sheets ->", ", ".join(sorted(glob.glob(os.path.join(DRAFT, "sheet_*.jpg")))), flush=True)


def probe():
    tmp = tempfile.mkdtemp(prefix="tw_probe_")
    res = {}
    try:
        for engine, samples in (("eevee", 8), ("cycles", 16)):
            s = _run(["--out", tmp, "--res", "1080x1920", "--samples", str(samples), "--engine", engine,
                      "--times", "2,45,84"])
            sec = float(s.split("=")[1].strip().split()[0]) if "=" in s else float("nan")
            res[engine] = sec
            print(f"PROBE {engine} samples {samples}: {s}", flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("probe 1080x1920 sec/frame: eevee(8) %.2f | cycles(16+denoise) %.2f" % (res["eevee"], res["cycles"]),
          flush=True)


def final():
    os.makedirs(FINAL_FRAMES, exist_ok=True)
    total = int(round(story.DUR * story.FPS)) + 1
    t0 = time.time()
    for c0 in range(1, total + 1, FINAL_CHUNK):
        c1 = min(total, c0 + FINAL_CHUNK - 1)
        missing = [f for f in range(c0, c1 + 1)
                   if not os.path.exists(os.path.join(FINAL_FRAMES, "%04d.png" % f))]
        if not missing:
            print(f"chunk {c0}-{c1}: already done", flush=True)
            continue
        print(f"chunk {c0}-{c1}: rendering {missing[0]}-{missing[-1]} ({len(missing)} missing)", flush=True)
        _run(["--out", FINAL_FRAMES, "--fps", str(story.FPS), "--res", "1080x1920", "--samples", "8",
              "--engine", "eevee", "--start", str(missing[0]), "--end", str(missing[-1])])
    have = sum(os.path.exists(os.path.join(FINAL_FRAMES, "%04d.png" % f)) for f in range(1, total + 1))
    if have != total:
        sys.exit(f"error: {total - have} final frames still missing")
    os.makedirs(os.path.dirname(FINAL_MP4), exist_ok=True)
    post.encode(FINAL_FRAMES, FINAL_MP4, story.FPS)
    print(f"done -> {FINAL_MP4} ({total} frames, {total / story.FPS:.2f}s) in {(time.time() - t0) / 60:.1f} min",
          flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["stills", "draft", "probe", "final"])
    ap.add_argument("--start", type=int, help="draft only: first global frame (1-based)")
    ap.add_argument("--end", type=int, help="draft only: last global frame (inclusive)")
    ap.add_argument("--workers", type=int, default=DRAFT_WORKERS,
                    help="draft only: parallel Blender workers (default %(default)s)")
    a = ap.parse_args()
    if (a.start or a.end) and a.mode != "draft":
        ap.error("--start/--end only apply to draft")
    if a.workers < 1:
        ap.error("--workers must be >= 1")
    {"stills": stills, "draft": lambda: draft(a.start, a.end, a.workers), "probe": probe, "final": final}[a.mode]()


if __name__ == "__main__":
    main()

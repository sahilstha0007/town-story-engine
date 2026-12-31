"""Finish pokhara_city drone showcase: grade frames, add ambience, encode MP4, verify.

    python3 bounce/clips/pokhara_city_drone/finish.py --frames <dir> --out <mp4> \\
        [--fps 24] [--res 1080x1920] [--preset cine_real] [--keep-graded] \\
        [--expect-seconds 30]

Frames must be contiguous 0001.png..N.png. Source frames are never touched;
graded copies go to a temp dir (or <out>_graded with --keep-graded).
Audio is rebuilt by make_audio.py next to this file -> audio/final_audio.wav.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from fractions import Fraction

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "bounce", "tools"))
import grade  # noqa: E402

AUDIO = os.path.join(HERE, "audio", "final_audio.wav")


def die(msg):
    print("ERROR:", msg, file=sys.stderr)
    sys.exit(1)


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json",
                        "-show_format", "-show_streams", path], capture_output=True, text=True)
    if r.returncode != 0:
        die("ffprobe failed: " + r.stderr[-400:])
    return json.loads(r.stdout)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--frames", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--res", default="1080x1920")
    ap.add_argument("--preset", default="cine_real")
    ap.add_argument("--keep-graded", action="store_true")
    ap.add_argument("--expect-seconds", type=float, default=30.0)
    a = ap.parse_args()

    try:
        W, H = (int(v) for v in a.res.lower().split("x"))
    except ValueError:
        die("--res must be WxH, e.g. 1080x1920")
    if a.preset not in grade.PRESETS:
        die(f"unknown preset {a.preset!r}; choose from {sorted(grade.PRESETS)}")

    # contiguous 0001..N
    if not os.path.isdir(a.frames):
        die(f"frames dir not found: {a.frames}")
    nums = sorted(int(m.group(1)) for f in os.listdir(a.frames)
                  if (m := re.fullmatch(r"(\d+)\.png", f)))
    if not nums:
        die(f"no PNG frames in {a.frames}")
    n = len(nums)
    if nums != list(range(1, n + 1)):
        missing = sorted(set(range(1, max(nums) + 1)) - set(nums))[:10]
        die(f"frames not contiguous 1..N: have {n} files, max {max(nums)}, missing e.g. {missing}")
    if a.expect_seconds is not None:
        exp = int(round(a.expect_seconds * a.fps))
        if n != exp:
            die(f"expected {exp} frames for {a.expect_seconds}s @ {a.fps}fps, got {n}")
    dur = n / a.fps

    first = cv2.imread(os.path.join(a.frames, "0001.png"), cv2.IMREAD_COLOR)
    if first is None:
        die("cannot read 0001.png")
    if first.shape[1] != W or first.shape[0] != H:
        die(f"frame size {first.shape[1]}x{first.shape[0]} != --res {W}x{H}")
    print(f"frames: {n} contiguous 0001..{n:04d} ({dur:.3f}s @ {a.fps}fps, {W}x{H})")

    # grade into a separate dir
    if a.keep_graded:
        gdir = os.path.splitext(os.path.abspath(a.out))[0] + "_graded"
        if os.path.isdir(gdir):
            shutil.rmtree(gdir)
        os.makedirs(gdir)
    else:
        gdir = tempfile.mkdtemp(prefix="city_drone_graded_")
    pairs = [(os.path.join(a.frames, f"{i:04d}.png"), os.path.join(gdir, f"{i:04d}.png"))
             for i in range(1, n + 1)]
    grade.grade_files(pairs, a.preset)
    print(f"graded {n} frames ({a.preset}) -> {gdir}")

    try:
        # ensure audio exists (rebuilt deterministically)
        subprocess.run([sys.executable, os.path.join(HERE, "make_audio.py")], check=True)
        if not os.path.isfile(AUDIO):
            die("audio missing after make_audio.py: " + AUDIO)

        out = os.path.abspath(a.out)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        cmd = ["ffmpeg", "-v", "error", "-y",
               "-framerate", str(a.fps), "-i", os.path.join(gdir, "%04d.png"),
               "-i", AUDIO,
               "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
               "-r", str(a.fps), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
               "-movflags", "+faststart", "-shortest", out]
        subprocess.run(cmd, check=True)

        # verify
        info = probe(out)
        vs = [s for s in info["streams"] if s["codec_type"] == "video"]
        aus = [s for s in info["streams"] if s["codec_type"] == "audio"]
        v = vs[0] if vs else {}
        au = aus[0] if aus else {}
        fdur = float(info["format"]["duration"])
        fps = Fraction(v.get("avg_frame_rate", "0/1"))
        problems = []
        if v.get("codec_name") != "h264":
            problems.append(f"video codec {v.get('codec_name')} != h264")
        if (v.get("width"), v.get("height")) != (W, H):
            problems.append(f"size {v.get('width')}x{v.get('height')} != {W}x{H}")
        if abs(float(fps) - a.fps) > 0.01:
            problems.append(f"fps {float(fps):.3f} != {a.fps}")
        if not au or au.get("codec_name") != "aac":
            problems.append(f"audio codec {au.get('codec_name')} != aac")
        if au and au.get("channels") != 2:
            problems.append(f"audio channels {au.get('channels')} != 2")
        if abs(fdur - dur) > max(0.15, 1.5 / a.fps):
            problems.append(f"duration {fdur:.3f}s != expected {dur:.3f}s")
        if problems:
            die("output check failed: " + "; ".join(problems))

        size_mb = os.path.getsize(out) / (1024 * 1024)
        print(f"output: {out} ({size_mb:.2f} MiB)")
        print(f"ffprobe: duration={fdur:.3f}s size={info['format']['size']} "
              f"video={v.get('codec_name')} {v.get('width')}x{v.get('height')} fps={float(fps):.3f} "
              f"audio={au.get('codec_name')} {au.get('channels')}ch {au.get('sample_rate')}Hz")
    finally:
        if not a.keep_graded:
            shutil.rmtree(gdir, ignore_errors=True)


if __name__ == "__main__":
    main()

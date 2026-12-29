"""Render + grade + score the pokhara_ambience clip (no voice, no captions).

    python bounce/clips/pokhara_ambience/make.py preview   # 540x960, samples 8
    python bounce/clips/pokhara_ambience/make.py final     # 1080x1920, samples 24
    python bounce/clips/pokhara_ambience/make.py join      # re-join existing segs (no re-render)
"""
import argparse
import glob
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
B = os.path.join(ENGINE, "bounce")
sys.path[:0] = [os.path.join(B, "tools"), HERE]
import grade  # noqa: E402
import post  # noqa: E402
import story  # noqa: E402

STORY = os.path.join(HERE, "story.py")


def render_segment(i, res, samples, quality):
    out = os.path.join(HERE, "segs", str(i))
    cmd = [sys.executable, os.path.join(B, "run.py"), STORY, "--fps", str(story.FPS), "--res", res,
           "--samples", str(samples), "--sheet-only", "--out", out,
           "--look", "dusk_real", "--style", "cinematic_real"]
    if quality:
        cmd += ["--quality", quality]
    r = subprocess.run(cmd, env=dict(os.environ, SEG=str(i)), capture_output=True, text=True)
    ok = "done ->" in r.stdout
    print("segment %d %s %s" % (i, story.SEGMENTS[i][0], "ok" if ok else "FAILED"), flush=True)
    if not ok:
        print(r.stdout[-2500:], r.stderr[-2500:], flush=True)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["preview", "final", "join"])
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    if a.mode == "preview":
        res, samples, quality = "540x960", 8, "preview"
    elif a.mode == "final":
        res, samples, quality = "1080x1920", 24, "final"
    else:
        res = None
    if a.mode != "join":
        with ThreadPoolExecutor(max(1, a.jobs)) as ex:
            oks = list(ex.map(lambda i: render_segment(i, res, samples, quality), range(len(story.SEGMENTS))))
        if not all(oks):
            sys.exit(1)

    fdir = os.path.join(HERE, "frames")
    os.makedirs(fdir, exist_ok=True)
    for f in glob.glob(os.path.join(fdir, "*.png")):
        os.remove(f)
    pairs = []
    for i, (name, t0, t1, _set, _fn) in enumerate(story.SEGMENTS):
        f0, f1 = story.frames_of(t0, t1)
        src = sorted(glob.glob(os.path.join(HERE, "segs", str(i), "frames", "*.png")))
        if len(src) != f1 - f0:
            print("segment %d has %d frames, expected %d" % (i, len(src), f1 - f0))
        for k, s in enumerate(src[: f1 - f0]):
            pairs.append((s, os.path.join(fdir, "%04d.png" % (f0 + k + 1))))
    grade.grade_files(pairs, "vivid")

    subprocess.run([sys.executable, os.path.join(HERE, "make_audio.py")], check=True)
    post.sheet(fdir, HERE, story.FPS, per=story.FPS * 3, cols=8, w=120)
    silent = os.path.join(HERE, "silent.mp4")
    post.encode(fdir, silent, story.FPS)
    out = os.path.join(HERE, "out.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", os.path.join(HERE, "audio", "final_audio.wav"),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    print("done ->", out)


if __name__ == "__main__":
    main()

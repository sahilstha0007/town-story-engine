"""Summarise ~/work subfolders: size, item count, top contents, git/readme hint."""
import os
import subprocess

W = "/home/sahil/work"
for d in sorted(os.listdir(W)):
    p = os.path.join(W, d)
    if not os.path.isdir(p):
        continue
    sz = subprocess.run(["du", "-sh", p], capture_output=True, text=True).stdout.split("\t")[0]
    items = sorted(os.listdir(p))
    n = sum(len(fs) for _, _, fs in os.walk(p))
    hint = ""
    for r in ("README.md", "readme.md", "README.txt", "README"):
        rp = os.path.join(p, r)
        if os.path.isfile(rp):
            line = open(rp, errors="replace").read().strip().splitlines()
            hint = " | " + " ".join(l.strip() for l in line[:4] if l.strip())[:150]
    git = "git" if os.path.isdir(os.path.join(p, ".git")) else ""
    print(f"{d:24s} {sz:>6s} files={n:<5d} {git:3s} {', '.join(items[:8])[:90]}{hint}")

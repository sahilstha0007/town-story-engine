"""List all top-level WSL home dirs: size, file count, notable contents + old/active hints."""
import os
import subprocess
import time

H = "/home/sahil"
now = time.time()
for e in sorted(os.listdir(H)):
    p = os.path.join(H, e)
    if e.startswith(".") or not os.path.isdir(p):
        continue
    sz = subprocess.run(["du", "-sh", p], capture_output=True, text=True).stdout.split("\t")[0]
    n = sum(len(fs) for _, _, fs in os.walk(p))
    mt = time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(p)))
    items = sorted(os.listdir(p))
    print(f"{e:24s} {sz:>6s} files={n:<6d} mtime={mt} items={len(items)}")
    print("    ", ", ".join(items[:14])[:160])

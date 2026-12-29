"""Inventory of WSL home dirs and ~/town-story-engine/pokhara: sizes, file counts, loose files."""
import os
import subprocess

home = "/home/sahil"
print("== home entries")
for e in sorted(os.listdir(home), key=str.lower):
    p = os.path.join(home, e)
    if os.path.isdir(p):
        n = sum(len(fs) for _, _, fs in os.walk(p))
        sz = subprocess.run(["du", "-sh", p], capture_output=True, text=True).stdout.split("\t")[0]
        if e.startswith(".") and sz.endswith("M") and float(sz[:-1].split("K")[0].split("G")[0]) < 50:
            continue
        print(f"  dir  {e:28s} {sz:>6s}  {n:6d} files")
    else:
        print(f"  file {e}")

print("\n== ~/town-story-engine/pokhara/tmp/renders samples")
for e in sorted(os.listdir(f"{home}/pokhara/tmp/renders")):
    print("  ", e)
print("\n== ~/town-story-engine/pokhara/tools/setup")
for e in sorted(os.listdir(f"{home}/pokhara/tools/setup")):
    print("  ", e)
print("\n== ~/town-story-engine/pokhara/notes size breakdown")
out = subprocess.run(["du", "-sh", f"{home}/pokhara/notes/*", f"{home}/pokhara/proofs/*"], capture_output=True, text=True).stdout
print(out)

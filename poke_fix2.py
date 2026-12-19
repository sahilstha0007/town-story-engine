import json, glob

def in_box(cx, cy, cz):
    return abs(cx) < 1.02 and -2.02 < cy < 0.02 and abs(cz) < 0.52

# Test on one file
path = "assets/avatars_classic/prashna/avatar.json"
d = json.load(open(path))
a = d["accessories"][0]
verts = a["verts"]

# We need to start from original faces. Re-read from a backup or recompute.
# Since we already modified, lets

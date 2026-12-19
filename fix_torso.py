import json, glob, os, sys
sys.path.insert(0, ".")
import build_avatar

for path in glob.glob("avatars_classic/prashna*.json"):
    d = json.load(open(path))
    d["body_scale"] = {"torso": 1.0}
    json.dump(d, open(path, "w"), indent=2)
    print("updated spec:", path)

for path in sorted(glob.glob("avatars_classic/prashna*.json")):
    print("building:", path)
    build_avatar.build(path, out_root="assets/avatars_classic")
    print("built:", path)

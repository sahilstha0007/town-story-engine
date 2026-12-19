import json
d = json.load(open("assets/avatars_classic/prashana/avatar.json"))
a = d["accessories"][0]
a["tint"] = [0.45, 0.38, 0.34]
for v in a["verts"]:
    if v,2] < -0.55 and v[1] < 0.10:
        v[2] += 0.78
        v[0] += 0.24 if v[0] >= 0 else -0.24
json.dump(d, open("assets/avatars_classic/prashna/avatar.json", "w"))
print("done", len(a["faces"]))
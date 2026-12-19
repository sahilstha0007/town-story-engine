import json, glob

def in_box(cx, cy, cz):
    return abs(cx) < 1.02 and -2.02 < cy < 0.02 and abs(cz) < 0.52

for path in sorted(glob.glob("assets/avatars_classic/prashna*/avatar.json")):
    d = json.load(open(path))
    a = d["accessories"][0]
    verts = a["verts"]
    faces = a["faces"]
    orig = len(faces)

    def centroid(f):
        va, vb, vc = verts[f[0]], verts[f[1]], verts[f[2]]
        return ((va[0]+vb[0]+vc[0])/3, (va[1]+vb[1]+vc[1])/3, (va[2]+vb[2]+vc[2])/3)

    keep = []
    p1 = 0
    for f in faces:
        cx, cy, cz = centroid(f)
        if in_box(cx, cy, cz) and abs(cx) > 0.82:
            p1 += 1
        else:
            keep.append(f)
    faces = keep

    keep = []
    p2 = 0
    for f in faces:
        cx, cy, cz = centroid(f)
        if in_box(cx, cy, cz) and abs(cx) > 0.68:
            p2 += 1
        else:
            keep.append(f)
    faces = keep

    keep = []
    p3 = 0
    for f in faces:
        cx, cy, cz = centroid(f)
        if abs(cx) > 0.85 and cy < -0.3:
            p3 += 1
        else:
            keep.append(f)
    faces = keep

    keep = []
    p4 = 0
    for f in faces:
        cx, cy, cz = centroid(f)
        if cz < -0.48 and cy < -0.15:
            p4 += 1
        else:
            keep.append(f)
    faces = keep

    a["faces"] = faces
    json.dump(d, open(path, "w"))
    print(path, "pass1=%d pass2=%d pass3=%d pass4=%d kept=%d orig=%d" % (p1, p2, p3, p4, len(faces), orig))

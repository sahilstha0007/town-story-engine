import json

def in_box(cx, cy, cz):
    return abs(cx) < 1.02 and -2.02 < cy < 0.02 and abs(cz) < 0.52

path = "assets/avatars_classic/prashna/avatar.json"
d = json.load(open(path))
a = d["accessories"][0]
verts = a["verts"]
faces = a["faces"]
orig = len(faces)

def centroid(f):
    va, vb, vc = verts[f[0]], verts[f[1]], verts[f[2]]
    return ((va[0]+vb[0]+vc[0])/3, (va[1]+vb[1]+vc[1])/3, (va[2]+vb[2]+vc[2])/3)

# Pass 1: inside box, abs(cx) > 0.82
keep=[]; p1=0
for f in faces:
    cx,cy,cz = centroid(f)
    if in_box(cx,cy,cz) and abs(cx)>0.82: p1+=1
    else: keep.append(f)
faces=keep

# Pass 2: inside box, abs(cx) > 0.68
keep=[]; p2=0
for f in faces:
    cx,cy,cz = centroid(f)
    if in_box(cx,cy,cz) and abs(cx)>0.68: p2+=1
    else: keep.append(f)
faces=keep

# Pass 3: inside box, abs(cx) > 0.85, cy < -0.3
keep=[]; p3=0
for f in faces:
    cx,cy,cz = centroid(f)
    if in_box(cx,cy,cz) and abs(cx)>0.85 and cy < -0.3: p3+=1
    else: keep.append(f)
faces=keep

# Pass 4: cz < -0.48, cy < -0.15
keep=[]; p4=0
for f in faces:
    cx,cy,cz = centroid(f)
    if cz < -0.48 and cy < -0.15: p4+=1
    else: keep.append(f)
faces=keep

a["faces"] = faces
json.dump(d, open(path, "w"))
print("pass1=0 pass2=0 pass3=0 pass4=0 kept=0 orig=0" % (p1,p2,p3,p4,len(faces),orig))

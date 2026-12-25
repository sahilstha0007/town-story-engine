#!/usr/bin/env python3
"""Build Matina (R15): original Newar girl on the real Coco cookbook body recipe.

Body parts come from the Roblox Studio export (animegirl.gltf + parsed OBJ), with the
missing lower arms synthesized from the Prashna template and shaped by the cookbook
hourglass torso pass + inward leg-slide pass. Nothing else from Coco is used: Matina has
her own atlas, face pack, dress, 3D skirt and hair.
"""
import json
import math
import os
import sys

import numpy as np

NAME = "matina_r15"
ROOT = os.path.expanduser("~/town-story-engine")
OUT = os.path.join(ROOT, "assets/avatars_r15", NAME)
GLTF = "/mnt/c/Users/gauta/Downloads/animegirl.gltf"
SRC = "/mnt/c/Users/gauta/Downloads/animegirl1"
PARSED = os.path.expanduser("~/work/white_studio/obj_parsed.json")
TEMPLATE = os.path.join(ROOT, "tools/prashna_template/avatar.json")
PREVIEW = "/mnt/c/Users/gauta/AppData/Local/Temp/opencode/matina_r15_preview"

HIPS = [12.5032053, 2.104356, -7.4482088]

R15 = ["LowerTorso", "UpperTorso", "Head", "LeftUpperArm", "LeftLowerArm", "LeftHand",
       "RightUpperArm", "RightLowerArm", "RightHand", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
       "RightUpperLeg", "RightLowerLeg", "RightFoot"]
PARENT = {
    "LowerTorso": None, "UpperTorso": "LowerTorso", "Head": "UpperTorso",
    "LeftUpperArm": "UpperTorso", "LeftLowerArm": "LeftUpperArm", "LeftHand": "LeftLowerArm",
    "RightUpperArm": "UpperTorso", "RightLowerArm": "RightUpperArm", "RightHand": "RightLowerArm",
    "LeftUpperLeg": "LowerTorso", "LeftLowerLeg": "LeftUpperLeg", "LeftFoot": "LeftLowerLeg",
    "RightUpperLeg": "LowerTorso", "RightLowerLeg": "RightUpperLeg", "RightFoot": "RightLowerLeg",
}
OBJ_PART = {
    "lowertorso": "LowerTorso", "uppertorso": "UpperTorso", "head": "Head",
    "leftupperarm": "LeftUpperArm", "lefthand": "LeftHand",
    "rightupperarm": "RightUpperArm", "righthand": "RightHand",
    "leftupperleg": "LeftUpperLeg", "leftlowerleg": "LeftLowerLeg", "leftfoot": "LeftFoot",
    "rightupperleg": "RightUpperLeg", "rightlowerleg": "RightLowerLeg", "rightfoot": "RightFoot",
}


def r(x, n=5):
    return round(float(x), n)


def q2m(q):
    x, y, z, w = q
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


def _gltf_frames(path):
    g = json.load(open(path))
    nodes = g["nodes"]
    parent = {}
    for i, nd in enumerate(nodes):
        for c in nd.get("children") or []:
            parent[c] = i

    def lmat(nd):
        M = np.eye(4)
        R = q2m(nd["rotation"]) if "rotation" in nd else np.eye(3)
        M[:3, :3] = R @ np.diag(nd.get("scale", [1, 1, 1]))
        if "translation" in nd:
            M[:3, 3] = nd["translation"]
        return M

    cache = {}

    def wm(i):
        if i not in cache:
            cache[i] = (wm(parent[i]) @ lmat(nodes[i])) if i in parent else lmat(nodes[i])
        return cache[i]

    byname = {}
    for i, nd in enumerate(nodes):
        if nd.get("name") and nd["name"] not in byname:
            byname[nd["name"]] = i
    return nodes, byname, wm


def vertex_normals(V, F):
    N = np.zeros_like(V)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    fn = np.cross(b - a, c - a)
    for k in range(3):
        np.add.at(N, F[:, k], fn)
    ln = np.linalg.norm(N, axis=1, keepdims=True)
    ln[ln == 0] = 1.0
    return N / ln


def _leg_tris(parts, side):
    out = []
    for seg in ("UpperLeg", "LowerLeg", "Foot"):
        p = parts[side + seg]
        W = np.asarray(p["verts"], dtype=np.float64) + np.asarray(p["center"], dtype=np.float64)
        out.append(W[np.asarray(p["faces"], dtype=np.int64)])
    return np.concatenate(out, 0)


def _innermost(tris, y):
    cross = (tris[..., 1].min(1) < y) & (tris[..., 1].max(1) > y)
    best = -1e9
    for t in tris[cross]:
        xs = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            y0, y1 = t[a, 1], t[b, 1]
            if (y0 - y) * (y1 - y) < 0:
                xs.append(t[a, 0] + (t[b, 0] - t[a, 0]) * (y - y0) / (y1 - y0))
        if len(xs) >= 2:
            best = max(best, max(xs))
    return best


def centerline_gap_scanlines(parts, n=600):
    """Front-view silhouette check: scanlines from sole to crotch covered across x=0 by the joined legs."""
    left = _leg_tris(parts, "Left")
    lo_y = float(left[..., 1].min())
    gaps = []
    for y in np.linspace(lo_y + 0.004, 0.24, n):
        if _innermost(left, y) < 0.002:
            gaps.append(round(float(y), 3))
    return gaps


def build_body_parts():
    """Return (parts, foot_min_y): 15 R15 body parts on the real cookbook body recipe."""
    import matina_paint as mp

    nodes, byname, wm = _gltf_frames(GLTF)
    hips = wm(byname["LowerTorso"])[:3, 3].copy()
    assert np.allclose(hips, HIPS, atol=1e-4), hips

    def rel(nm):
        return wm(byname[nm])[:3, 3] - hips

    parsed = json.load(open(PARSED))
    for gn, dd in parsed.items():
        assert all(len(f) == 3 for f in dd["faces"]), gn
        assert len(dd["verts"]) == len(dd["uvs"]) == len(dd["normals"]), gn

    parts = {}

    def pack_part(pname, center, pivot, Vloc, N, UV, F, tex):
        assert len(Vloc) == len(N) == len(UV)
        assert max(max(f) for f in F) < len(Vloc)
        parts[pname] = {
            "center": [r(x) for x in center],
            "pivot": [r(x) for x in pivot],
            "parent": PARENT[pname],
            "texture": tex,
            "verts": [[r(a), r(b), r(c)] for a, b, c in Vloc],
            "normals": [[r(a, 4), r(b, 4), r(c, 4)] for a, b, c in N],
            "uvs": [[r(u), r(v)] for u, v in UV],
            "faces": [[int(a), int(b), int(c)] for a, b, c in F],
        }

    # ---- body parts present in the OBJ export
    for gname, pname in OBJ_PART.items():
        d = parsed[gname]
        V = np.asarray(d["verts"], dtype=np.float64) - hips
        center = rel(pname + "_Geo")
        pivot = rel(pname)
        Vloc = V - center
        ext = np.asarray(nodes[byname[pname + "_Geo"]].get("scale", [1, 1, 1]), dtype=np.float64)
        if pname != "Head":
            assert (np.abs(Vloc) <= ext / 2 + 0.02).all(), (pname, np.abs(Vloc).max(0), ext / 2)
        N = np.asarray(d["normals"], dtype=np.float64)
        N = N / np.linalg.norm(N, axis=1, keepdims=True)
        if pname == "Head":
            RX = float(np.abs(Vloc[:, 0]).max())
            RY = float(np.abs(Vloc[:, 1]).max())
            u = 0.5 - Vloc[:, 0] / (2 * RX)
            v = 0.5 - Vloc[:, 1] / (2 * RY)
            back = Vloc[:, 2] > 0.02
            u[back] = 0.02
            v[back] = 0.02
            UV = np.c_[u, v]
            tex = "limb_head.png"
        else:
            U = np.asarray(d["uvs"], dtype=np.float64)
            UV = np.c_[U[:, 0], 1.0 - U[:, 1]]
            tex = "limb_body.png"
        pack_part(pname, center, pivot, Vloc, N, UV, d["faces"], tex)

    # ---- synthesized lower arms (Prashna template topology, rescaled to each Geo box)
    tpl = json.load(open(TEMPLATE))
    aw, ah = float(mp.ATLAS_W), float(mp.ATLAS_H)
    cx, cy = mp.LOWER_ARM_PATCH_CENTER
    cu, cv = cx / aw, cy / ah
    x0, y0, x1, y1 = mp.LOWER_ARM_PATCH_RECT
    for side in ("Left", "Right"):
        pname = side + "LowerArm"
        t = tpl["parts"][pname]
        TV = np.asarray(t["verts"], dtype=np.float64)
        half = np.abs(TV).max(0)
        ext = np.asarray(nodes[byname[pname + "_Geo"]].get("scale", [1, 1, 1]), dtype=np.float64)
        Vloc = TV / half * (ext / 2.0)
        F = np.asarray(t["faces"], dtype=np.int64)
        N = vertex_normals(Vloc, F)
        oldN = np.asarray(t["normals"], dtype=np.float64)
        fn = np.cross(Vloc[F[:, 1]] - Vloc[F[:, 0]], Vloc[F[:, 2]] - Vloc[F[:, 0]])
        assert ((fn * N[F[:, 0]]).sum(1) > 0).mean() > 0.95, pname
        assert (N * oldN).sum(1).mean() > 0.9, pname
        UV = np.c_[cu + (Vloc[:, 0] / (ext[0] / 2)) * (mp.LOWER_ARM_UV_SIZE_PX / aw),
                   cv + (Vloc[:, 1] / (ext[1] / 2)) * (mp.LOWER_ARM_UV_SIZE_PX / ah)]
        px, py = UV[:, 0] * aw, UV[:, 1] * ah
        assert ((px > x0 + 1) & (px < x1 - 1)).all() and ((py > y0 + 1) & (py < y1 - 1)).all(), pname
        pack_part(pname, rel(pname + "_Geo"), rel(pname), Vloc, N, UV, t["faces"], "limb_body.png")

    parts = {k: parts[k] for k in R15}
    assert list(parts) == R15

    # ---- 1) UpperTorso hourglass waist + bust (verbatim from cookbook hourglass_coco.py)
    def smoothstep(a, b, x):
        t = np.clip((x - a) / (b - a), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    p = parts["UpperTorso"]
    c = np.asarray(p["center"], dtype=np.float64)
    V = np.asarray(p["verts"], dtype=np.float64)
    F = np.asarray(p["faces"], dtype=np.int64)
    y = V[:, 1] + c[1]
    Y_LOW, Y_WAIST, Y_HIGH = 0.50, 0.88, 1.36
    bump = np.where(y <= Y_WAIST, smoothstep(Y_LOW, Y_WAIST, y), 1.0 - smoothstep(Y_WAIST, Y_HIGH, y))
    WAIST_K, DEPTH_K = 0.68, 0.86
    V[:, 0] *= 1.0 - (1.0 - WAIST_K) * bump
    V[:, 2] *= 1.0 - (1.0 - DEPTH_K) * bump
    BUST, Y_BUST, S_BUST = 0.24, 1.42, 0.18
    wy = np.exp(-((y - Y_BUST) / S_BUST) ** 2) * (1.0 - smoothstep(1.55, 1.80, y))
    front = np.clip(-V[:, 2] / 0.45, 0.0, 1.0)
    V[:, 2] -= BUST * wy * front
    N = vertex_normals(V, F)
    assert abs(y.min() - 0.40) < 1e-3 and abs(y.max() - 2.16) < 0.01, (y.min(), y.max())
    assert V[:, 1].min() + c[1] > 0.399, V[:, 1].min() + c[1]
    p["verts"] = np.round(V, 5).tolist()
    p["normals"] = np.round(N, 4).tolist()

    # ---- 2) join legs: slide blocky legs inward to meet at x=0
    OVERLAP, S_TOP, S_SHAFT, S_FOOT, Y_TOP, Y_SHAFT = 0.012, 0.013, 0.062, 0.082, -0.34, -0.50

    def leg_shift(yy, seg):
        u = np.clip((Y_TOP - yy) / (Y_TOP - Y_SHAFT), 0.0, 1.0)
        return S_TOP + (S_SHAFT - S_TOP) * (u * u * (3.0 - 2.0 * u)) + (S_FOOT - S_SHAFT if seg == "Foot" else 0.0)

    for side, sgn in (("Left", 1.0), ("Right", -1.0)):
        for seg in ("UpperLeg", "LowerLeg", "Foot"):
            pname = side + seg
            p = parts[pname]
            c = np.asarray(p["center"], dtype=np.float64)
            V = np.asarray(p["verts"], dtype=np.float64)
            F = np.asarray(p["faces"], dtype=np.int64)
            dx = sgn * leg_shift(V[:, 1] + c[1], seg)
            V[:, 0] += dx
            p["verts"] = np.round(V, 5).tolist()
            p["normals"] = np.round(vertex_normals(V, F), 4).tolist()

    gaps = centerline_gap_scanlines(parts)
    assert not gaps, gaps

    foot_ys = [parts[fn]["center"][1] + min(v[1] for v in parts[fn]["verts"]) for fn in ("LeftFoot", "RightFoot")]
    fmin = min(foot_ys)
    return parts, round(fmin, 5)


# --------------------------------------------------------------------------- accessories & outputs
SKIRT_SPEC = {"skirt_color": "#141115", "skirt_drop": 2.03, "skirt_flare": 0.40}
SKIRT_TEX = "acc_matina_skirt.png"
PATUKA_TEX = "acc_matina_patuka.png"
SHAWL_TEX = "acc_matina_shawl.png"
HAIR_TEX = "acc_hair_matina_braid.png"
HAIR_HEX = "#141218"
HAIR_SRC = "/mnt/c/Users/gauta/Downloads/Braid2"
GOLD_HEX = "#D4A43C"
CRIMSON_HEX = "#A81722"
PREVIEW = "/mnt/c/Users/gauta/AppData/Local/Temp/opencode/matina_r15_preview"
_BODY_LAYER_PARTS = ["Head", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand"]
_DRESS_LAYER_PARTS = ["UpperTorso", "LowerTorso", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
                      "RightUpperLeg", "RightLowerLeg", "RightFoot"]


def _finish(name, part, tint_hex, V, F, uv=None, roughness=0.95, specular=0.05, metallic=0.0,
            texture="", layer="dress", acc_id=920001):
    """Wrap r15_clothes._finalize_acc with Matina's authored matte/metallic material fields."""
    import r15_clothes

    acc = r15_clothes._finalize_acc(name, part, tint_hex, V, F, uvs=uv, roughness=roughness, acc_id=acc_id)
    acc.update(specular=specular, metallic=metallic, texture=texture, layer=layer, layer_order=1)
    return acc


def _add_ellipsoid(V, F, c, radii, seg=6, rings=3, frame=None):
    """Low-poly ellipsoid (or oriented lens) appended to (V, F) with outward winding."""
    c = np.asarray(c, dtype=np.float64)
    radii = np.broadcast_to(np.asarray(radii, dtype=np.float64), (3,))
    frame = np.eye(3) if frame is None else np.asarray(frame, dtype=np.float64)
    base = len(V)
    loc = [np.array([0.0, 0.0, 1.0])]
    for phi in np.linspace(math.pi / 2.0, -math.pi / 2.0, rings + 1)[1:-1]:
        for k in range(seg):
            th = 2.0 * math.pi * k / seg
            loc.append(np.array([math.cos(phi) * math.cos(th), math.cos(phi) * math.sin(th), math.sin(phi)]))
    loc.append(np.array([0.0, 0.0, -1.0]))
    W = c + (np.asarray(loc) * radii) @ frame
    V.extend(W.tolist())
    n_ring = rings - 1
    top, bot = base, base + len(W) - 1

    def ring(r, k):
        return base + 1 + r * seg + (k % seg)

    locF = []
    for k in range(seg):
        locF.append([top, ring(0, k), ring(0, k + 1)])
        for r in range(n_ring - 1):
            locF.append([ring(r, k), ring(r + 1, k), ring(r + 1, k + 1)])
            locF.append([ring(r, k), ring(r + 1, k + 1), ring(r, k + 1)])
        locF.append([bot, ring(n_ring - 1, k + 1), ring(n_ring - 1, k)])
    locF = np.asarray(locF, dtype=np.int64)
    tri = W[locF - base]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    flip = np.einsum("ij,ij->i", fn, tri.mean(axis=1) - c) < 0.0
    locF[flip] = locF[flip][:, [0, 2, 1]]
    F.extend(locF.tolist())


def _add_torus(V, F, center, axis, major, minor, seg=16, sides=5):
    """Torus ring (bangle, tie) centred at `center`, hole axis `axis`, outward winding."""
    center = np.asarray(center, dtype=np.float64)
    axis = np.asarray(axis, dtype=np.float64)
    axis /= max(float(np.linalg.norm(axis)), 1e-9)
    ref = np.array([0.0, 1.0, 0.0]) if abs(axis[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(axis, ref)
    u /= max(float(np.linalg.norm(u)), 1e-9)
    w = np.cross(axis, u)
    base = len(V)
    P = []
    for i in range(seg):
        a = 2.0 * math.pi * i / seg
        radial = math.cos(a) * u + math.sin(a) * w
        cc = center + major * radial
        for j in range(sides):
            b = 2.0 * math.pi * j / sides
            P.append(cc + minor * (math.cos(b) * radial + math.sin(b) * axis))
    P = np.asarray(P)
    V.extend(P.tolist())
    locF = []
    for i in range(seg):
        i1 = (i + 1) % seg
        for j in range(sides):
            j1 = (j + 1) % sides
            a0, a1 = base + i * sides + j, base + i1 * sides + j
            b0, b1 = base + i * sides + j1, base + i1 * sides + j1
            locF.append([a0, a1, b1])
            locF.append([a0, b1, b0])
    locF = np.asarray(locF, dtype=np.int64)
    tri = P[locF - base]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    rel = tri.mean(axis=1) - center
    rp = rel - np.outer(rel @ axis, axis)
    rp /= np.maximum(np.linalg.norm(rp, axis=1, keepdims=True), 1e-9)
    outward = tri.mean(axis=1) - (center + major * rp)
    flip = np.einsum("ij,ij->i", fn, outward) < 0.0
    locF[flip] = locF[flip][:, [0, 2, 1]]
    F.extend(locF.tolist())


def _add_loft(V, F, UV, stations, uvs, centers, cap=True):
    """Closed-section loft through `stations` (ns, nr, 3) with UVs (ns, nr, 2); caps at both ends."""
    S = np.asarray(stations, dtype=np.float64)
    UVs = np.asarray(uvs, dtype=np.float64)
    C = np.asarray(centers, dtype=np.float64)
    ns, nr = S.shape[0], S.shape[1]
    base = len(V)
    V.extend(S.reshape(-1, 3).tolist())
    UV.extend(UVs.reshape(-1, 2).tolist())

    def vid(i, k):
        return base + i * nr + (k % nr)

    def emit(a, b, c, ref, fixed=False):
        pa, pb, pc = np.asarray(V[a]), np.asarray(V[b]), np.asarray(V[c])
        fn = np.cross(pb - pa, pc - pa)
        if fixed:
            ok = float(fn @ ref) >= 0.0
        else:
            ok = float(fn @ ((pa + pb + pc) / 3.0 - ref)) >= 0.0
        F.append([a, b, c] if ok else [a, c, b])

    for i in range(ns - 1):
        mid = 0.5 * (C[i] + C[i + 1])
        for k in range(nr):
            a, b, c, d = vid(i, k), vid(i, k + 1), vid(i + 1, k + 1), vid(i + 1, k)
            emit(a, b, c, mid)
            emit(a, c, d, mid)
    if cap:
        for i, i_other, ring_row in ((0, 1, uvs[0]), (ns - 1, ns - 2, uvs[-1])):
            ci = len(V)
            V.append(C[i].tolist())
            UV.append(np.mean(np.asarray(ring_row), axis=0).tolist())
            dirn = C[i] - C[i_other]
            for k in range(nr):
                emit(ci, vid(i, k), vid(i, k + 1), dirn, fixed=True)


def _add_ribbon(V, F, UV, pts, normals, half_w, thickness=0.02, nu=5, arch=0.028,
                u_range=(0.0, 1.0), v_range=(0.015, 0.985)):
    """Thick arched cloth ribbon lofted along a centreline with outward `normals`."""
    P = np.asarray(pts, dtype=np.float64)
    ns = len(P)
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    Nn = np.asarray(normals, dtype=np.float64)
    Nn = Nn - np.sum(Nn * T, axis=1, keepdims=True) * T
    Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9)
    B = np.cross(Nn, T)
    B /= np.maximum(np.linalg.norm(B, axis=1, keepdims=True), 1e-9)
    ss = np.linspace(-1.0, 1.0, nu)
    stations, uvs = [], []
    for i in range(ns):
        v = v_range[0] + (v_range[1] - v_range[0]) * i / (ns - 1)
        outer, inner, uv_ring = [], [], []
        for s in ss:
            u = u_range[0] + (u_range[1] - u_range[0]) * (s + 1.0) / 2.0
            p = P[i] + B[i] * (s * half_w) + Nn[i] * (0.012 - arch * s * s)
            outer.append(p)
            uv_ring.append([u, v])
        for s in ss[::-1]:
            u = u_range[0] + (u_range[1] - u_range[0]) * (s + 1.0) / 2.0
            p = P[i] + B[i] * (s * half_w) + Nn[i] * (0.012 - arch * s * s - thickness)
            inner.append(p)
        stations.append(outer + inner)
        uvs.append(uv_ring + uv_ring[::-1])
    _add_loft(V, F, UV, np.asarray(stations), np.asarray(uvs), P)


def _add_band(V, F, UV, rows_outer, rows_inner, us, vs):
    """Closed wrap band (outer + inner shell, rims) with duplicated back-seam column for clean UVs."""
    ro = np.asarray(rows_outer, dtype=np.float64)
    ri = np.asarray(rows_inner, dtype=np.float64)
    nr, nc = ro.shape[0], ro.shape[1]
    base_o = len(V)
    V.extend(ro.reshape(-1, 3).tolist())
    UV.extend([[us[j], vs[i]] for i in range(nr) for j in range(nc)])
    base_i = len(V)
    V.extend(ri.reshape(-1, 3).tolist())
    UV.extend([[us[j], vs[i]] for i in range(nr) for j in range(nc)])

    def o(i, j):
        return base_o + i * nc + j

    def ii(i, j):
        return base_i + i * nc + j

    for i in range(nr - 1):
        for j in range(nc - 1):
            F.append([o(i, j), o(i + 1, j), o(i, j + 1)])
            F.append([o(i + 1, j), o(i + 1, j + 1), o(i, j + 1)])
            F.append([ii(i, j), ii(i, j + 1), ii(i + 1, j)])
            F.append([ii(i + 1, j), ii(i, j + 1), ii(i + 1, j + 1)])
    for j in range(nc - 1):
        itop, ibot = nr - 1, 0
        F.append([o(itop, j), ii(itop, j), ii(itop, j + 1)])
        F.append([o(itop, j), ii(itop, j + 1), o(itop, j + 1)])
        F.append([o(ibot, j), o(ibot, j + 1), ii(ibot, j + 1)])
        F.append([o(ibot, j), ii(ibot, j + 1), ii(ibot, j)])


def _wrap_skirt_uvs(sk):
    """Duplicate the skirt's shared back-seam column at u=0.95 so seam faces interpolate 0.93->0.95, not 0.93->0.05."""
    V = np.asarray(sk["verts"], dtype=np.float64)
    N = np.asarray(sk["normals"], dtype=np.float64)
    UV = np.asarray(sk["uvs"], dtype=np.float64)
    F = np.asarray(sk["faces"], dtype=np.int64).copy()
    seam = np.where((UV[F, 0].max(axis=1) - UV[F, 0].min(axis=1)) > 0.5)[0]
    assert len(seam) > 0, "expected closed-loop seam faces in skirt"
    new_uv = [list(map(float, row)) for row in UV]
    new_v = [list(map(float, row)) for row in V]
    new_n = [list(map(float, row)) for row in N]
    dup = {}
    for fi in seam:
        f = F[fi].copy()
        for j, vi in enumerate(f):
            vi = int(vi)
            if UV[vi, 0] < 0.5:
                if vi not in dup:
                    dup[vi] = len(new_uv)
                    new_v.append(list(map(float, V[vi])))
                    new_n.append(list(map(float, N[vi])))
                    new_uv.append([float(UV[vi, 0]) + 0.90, float(UV[vi, 1])])
                f[j] = dup[vi]
        F[fi] = f
    if new_uv and new_uv[0]:
        a_uv = np.asarray(new_uv, dtype=np.float64)
        assert a_uv[:, 0].min() >= 0.05 - 1e-6 and a_uv[:, 0].max() <= 0.95 + 1e-6
        spans = a_uv[F, 0].max(axis=1) - a_uv[F, 0].min(axis=1)
        assert spans.max() < 0.05, spans.max()
    sk["verts"] = [[round(x, 5) for x in row] for row in new_v]
    sk["normals"] = [[round(x, 4) for x in row] for row in new_n]
    sk["uvs"] = [[round(u, 5), round(v, 5)] for u, v in new_uv]
    sk["faces"] = F.tolist()
    return sk


def _radial_fns(parts, skirt):
    """World-y radial lookups: torso alone (verts+neck) and body+skirt envelope."""
    import r15_clothes

    ut = parts["UpperTorso"]
    utw = np.asarray(ut["verts"], dtype=np.float64) + np.asarray(ut["center"], dtype=np.float64)
    ft, _, _ = r15_clothes._part_radial_fn(utw, n_y=28, n_th=48)
    lc = np.asarray(parts["LowerTorso"]["center"], dtype=np.float64)
    skw = np.asarray(skirt["verts"], dtype=np.float64) + lc
    fs, slo, shi = r15_clothes._part_radial_fn(skw, n_y=24, n_th=36)

    def torso(y, th_deg):
        return float(ft(y, math.radians(th_deg)))

    def body(y, th_deg):
        r = float(ft(y, math.radians(th_deg)))
        if slo <= y <= shi:
            r = max(r, float(fs(y, math.radians(th_deg))))
        return r

    return torso, body


def _polar(y, th_deg, r):
    th = math.radians(th_deg)
    return np.array([r * math.sin(th), y, -r * math.cos(th)])


def _catmull(ctrl, n=120):
    P = np.asarray(ctrl, dtype=np.float64)
    P = np.vstack([2.0 * P[0] - P[1], P, 2.0 * P[-1] - P[-2]])
    segs = len(P) - 3
    out = []
    for k in range(n):
        u = k / (n - 1.0) * segs
        i = min(int(u), segs - 1)
        t = u - i
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        out.append(0.5 * ((2.0 * p1) + (-p0 + p3) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t * t
                          + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t * t * t))
    return np.asarray(out)


def _arc_param(P):
    return np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


HAIR_S, HAIR_C0, HAIR_OFF = 1.0, np.array([4.90, 2.30, -8.35]), np.array([0.0, -0.13, 0.06])
HAIR_DEEP = np.array([9.0, 8.0, 11.0])


def _sstep(x, e0, e1):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _hair_texture(outdir):
    """Recolour the supplied Braid2 hair half-tone (top-left 256px quadrant) to matte black (#141218)."""
    from PIL import Image

    a = np.asarray(Image.open(os.path.join(HAIR_SRC, "meshpart_diff.png")).convert("RGBA"))[:256, :256]
    lum = a[..., :3].astype(np.float64) @ np.array([0.299, 0.587, 0.114])
    t = np.clip((lum - 26.0) / 139.0, 0.0, 1.0)
    deep, mid = HAIR_DEEP, np.array([22.0, 20.0, 26.0])
    light, sheen = np.array([58.0, 52.0, 64.0]), np.array([92.0, 84.0, 100.0])
    col = deep + (mid - deep) * _sstep(t, 0.05, 0.5)[..., None]
    col = col + (light - col) * _sstep(t, 0.5, 0.9)[..., None]
    col = col + (sheen - col) * (_sstep(t, 0.9, 1.0) * 0.45)[..., None]
    rgb = np.clip(col, 0, 255).round().astype(np.uint8)
    rgb[a[..., 3] < 24] = deep.astype(np.uint8)
    Image.fromarray(rgb, "RGB").resize((512, 512), Image.LANCZOS).save(os.path.join(outdir, HAIR_TEX), optimize=True)


def _parse_obj(path, group):
    V, VT, F, cur = [], [], [], None
    for line in open(path):
        p = line.split()
        if not p:
            continue
        if p[0] == "v":
            V.append([float(x) for x in p[1:4]])
        elif p[0] == "vt":
            VT.append([float(x) for x in p[1:3]])
        elif p[0] == "g":
            cur = p[1]
        elif p[0] == "f" and cur == group:
            F.append([[int(x) for x in tok.split("/")] for tok in p[1:]])
    return np.array(V, dtype=np.float64), np.array(VT, dtype=np.float64), F


def _weld_ids(V):
    key, wid = {}, []
    for p in V:
        k = tuple(np.round(p, 4))
        key.setdefault(k, len(key))
        wid.append(key[k])
    uw = np.zeros((len(key), 3))
    uw[np.array(wid)] = V
    return uw, np.array(wid)


def _hair_scalp_cover(head):
    """Head-hugging shell off the Head mesh itself (same hair texture) covering nape/back/sides, clear of the face."""
    H = np.asarray(head["verts"], dtype=np.float64)
    HF = np.asarray(head["faces"], dtype=np.int64)
    H2 = H + vertex_normals(H, HF) * 0.036
    cen = H2[HF].mean(1)
    keep = HF[~((cen[:, 2] < -0.02) & (np.abs(cen[:, 0]) < 0.46) & (cen[:, 1] < 0.47))]
    used = np.unique(keep)
    remap = {int(v): i for i, v in enumerate(used)}
    V = H2[used]
    u = 0.04 + 0.92 * ((np.arctan2(V[:, 0], -V[:, 2]) / (2.0 * np.pi) + 0.5) % 1.0)
    v = 0.04 + 0.92 * np.clip((V[:, 1] + 0.6) / 1.2, 0.0, 1.0)
    return V, np.array([[remap[int(x)] for x in tri] for tri in keep], dtype=int), np.stack([u, v], 1)


def _build_braid2_hair(parts, outdir):
    """Supplied Braid2 hair at its native size (scale 1.0, mirrored to viewer-right, offset 0,-0.13,+0.06),
    geometry untouched; the nape cover is a separate 620-tri patch so the 6009-tri hair mesh is not resized."""
    _hair_texture(outdir)
    V, VT, F = _parse_obj(os.path.join(HAIR_SRC, "Braid2.obj"), "meshpart")
    uw, wid = _weld_ids(V)
    Q = (uw - HAIR_C0) * HAIR_S
    Q[:, 0] *= -1.0
    Q += HAIR_OFF
    keymap, verts, uvs, tris = {}, [], [], []
    for f in F:
        for tri in ([f[0], f[1], f[2]], [f[0], f[2], f[3]]) if len(f) == 4 else [f]:
            idx = []
            for a in tri:
                key = (a[0] - 1, a[1] - 1)
                if key not in keymap:
                    keymap[key] = len(verts)
                    verts.append(Q[int(wid[a[0] - 1])])
                    uvs.append([float(np.clip(VT[a[1] - 1, 0] * 2.0, 0.002, 0.998)),
                                float(np.clip((1.0 - VT[a[1] - 1, 1]) * 4.0, 0.002, 0.998))])
                idx.append(keymap[key])
            tris.append(idx)
    hair = _finish("matina_hair_braid", "Head", "#FFFFFF", np.array(verts), np.array(tris), uv=np.array(uvs),
                   texture=HAIR_TEX, layer="hair", acc_id=910100)
    assert len(hair["faces"]) == 6009 and len(hair["verts"]) == 17620  # supplied hair mesh stays unmodified in size
    sv, sf, suv = _hair_scalp_cover(parts["Head"])
    patch = _finish("matina_hair_scalp_core", "Head", "#FFFFFF", sv, sf, uv=suv,
                    texture=HAIR_TEX, layer="hair", acc_id=910101)
    return [hair, patch]


def _build_patuka(parts, torso_fn):
    V, F, UV = [], [], []
    n_t, n_y = 36, 4
    us = 0.05 + 0.90 * np.linspace(0.0, 1.0, n_t + 1)
    vs = 0.04 + 0.92 * np.linspace(0.0, 1.0, n_y)
    for y0, y1, off, thick, phase in ((0.80, 1.12, 0.060, 0.024, 0.0), (0.755, 0.99, 0.082, 0.022, 2.1)):
        ro, ri = [], []
        for y in np.linspace(y0, y1, n_y):
            rows_o, rows_i = [], []
            for j in range(n_t + 1):
                t = -math.pi + 2.0 * math.pi * j / n_t
                yy = y + 0.030 * math.sin(t + phase)
                r = torso_fn(yy, math.degrees(t)) + off
                rows_o.append([r * math.sin(t), yy, -r * math.cos(t)])
                rows_i.append([(r - thick) * math.sin(t), yy, -(r - thick) * math.cos(t)])
            ro.append(rows_o)
            ri.append(rows_i)
        _add_band(V, F, UV, ro, ri, us, vs)
    c = np.asarray(parts["UpperTorso"]["center"], dtype=np.float64)
    return _finish("matina_patuka", "UpperTorso", "#FFFFFF", np.asarray(V) - c, F, uv=UV, texture=PATUKA_TEX,
                   layer="dress", acc_id=920410)


def _build_shawl(parts, torso_fn, body_fn):
    V, F, UV = [], [], []
    pts, nrms = [], []
    for t in np.linspace(0.0, 1.0, 18):
        th = -80.0 + 138.0 * t
        y = 2.03 - 1.00 * t
        pts.append(_polar(y, th, torso_fn(y, th) + 0.050))
        a = math.radians(th)
        nrms.append([math.sin(a), 0.06, -math.cos(a)])
    _add_ribbon(V, F, UV, np.array(pts), np.array(nrms), half_w=0.19, thickness=0.020, nu=5, arch=0.018)

    spec = [(2.03, -102, 0.075), (1.96, -112, 0.085), (1.86, -118, 0.090), (1.70, -118, 0.090),
            (1.50, -114, 0.090), (1.28, -108, 0.090), (1.06, -102, 0.090), (0.86, -97, 0.095),
            (0.62, -94, 0.100), (0.38, -92, 0.100), (0.16, -91, 0.100)]
    tail = _catmull([_polar(y, th, body_fn(y, th) + cl) for y, th, cl in spec], n=24)
    tail_n = np.stack([tail[:, 0], np.zeros(len(tail)), tail[:, 2]], axis=1)
    _add_ribbon(V, F, UV, tail, tail_n, half_w=0.15, thickness=0.018, nu=5, arch=0.020)

    c = np.asarray(parts["UpperTorso"]["center"], dtype=np.float64)
    return _finish("matina_shawl", "UpperTorso", "#FFFFFF", np.asarray(V) - c, F, uv=UV, texture=SHAWL_TEX,
                   layer="dress", acc_id=920411)


def _bead_chain(V, F, body_fn, specs, offset, bead_r, step):
    def resample(path, spacing):
        S = _arc_param(path)
        n = max(2, int(round(S[-1] / spacing)) + 1)
        out = []
        for s in np.linspace(0.0, S[-1], n):
            i = int(np.clip(np.searchsorted(S, s), 1, len(S) - 1))
            f = (s - S[i - 1]) / max(S[i] - S[i - 1], 1e-9)
            out.append(path[i - 1] * (1.0 - f) + path[i] * f)
        return np.asarray(out)

    for side in (-1.0, 1.0):
        raw = [_polar(y, side * th, body_fn(y, side * th) + offset) for y, th in specs]
        for c in resample(_catmull(raw, n=40), step)[:-1]:
            _add_ellipsoid(V, F, c, bead_r, seg=6, rings=3)


def _build_neckwear(parts, torso_fn, body_fn):
    utc = np.asarray(parts["UpperTorso"]["center"], dtype=np.float64)
    out = []
    # gold choker + centre drop
    V, F, UV = [], [], []
    n_t, n_y = 28, 2
    us = 0.05 + 0.90 * np.linspace(0.0, 1.0, n_t + 1)
    vs = np.linspace(0.0, 1.0, n_y)
    ro, ri = [], []
    for y in np.linspace(2.040, 2.105, n_y):
        rows_o, rows_i = [], []
        for j in range(n_t + 1):
            t = -math.pi + 2.0 * math.pi * j / n_t
            r = torso_fn(y, math.degrees(t)) + 0.030
            rows_o.append([r * math.sin(t), y, -r * math.cos(t)])
            rows_i.append([(r - 0.020) * math.sin(t), y, -(r - 0.020) * math.cos(t)])
        ro.append(rows_o)
        ri.append(rows_i)
    _add_band(V, F, UV, ro, ri, us, vs)
    _add_ellipsoid(V, F, [0.0, 2.022, -(torso_fn(2.04, 0.0) + 0.040)], 0.032, seg=6, rings=3)
    out.append(_finish("matina_choker_gold", "UpperTorso", GOLD_HEX, np.asarray(V) - utc, F,
                       roughness=0.50, specular=0.35, metallic=1.0, layer="dress", acc_id=920401))

    # gold beaded chain + oval medallion with dangling beads
    gold_specs = [(2.035, 46), (1.955, 39), (1.86, 31), (1.765, 22), (1.68, 13), (1.615, 5), (1.585, 0)]
    GV, GF = [], []
    _bead_chain(GV, GF, body_fn, gold_specs, 0.095, 0.033, 0.10)
    gy = 1.47
    gc = np.array([0.0, gy, -(body_fn(gy, 0.0) + 0.120)])
    _add_ellipsoid(GV, GF, gc, (0.105, 0.135, 0.032), seg=10, rings=4)
    _add_ellipsoid(GV, GF, gc + np.array([0.0, 0.150, 0.004]), (0.030, 0.040, 0.026), seg=6, rings=3)
    for dx, dy, r in ((0.0, -0.185, 0.036), (-0.062, -0.158, 0.026), (0.062, -0.158, 0.026)):
        _add_ellipsoid(GV, GF, gc + np.array([dx, dy, 0.004]), r, seg=6, rings=3)
    out.append(_finish("matina_necklace_gold", "UpperTorso", GOLD_HEX, np.asarray(GV) - utc, GF,
                       roughness=0.50, specular=0.35, metallic=1.0, layer="dress", acc_id=920402))

    # red beaded chain + red pendant stone
    red_specs = [(1.995, 58), (1.90, 48), (1.795, 37), (1.69, 26), (1.59, 15), (1.515, 6), (1.48, 0)]
    RV, RF = [], []
    _bead_chain(RV, RF, body_fn, red_specs, 0.115, 0.035, 0.115)
    _add_ellipsoid(RV, RF, gc + np.array([0.0, 0.0, -0.034]), (0.060, 0.082, 0.022), seg=8, rings=3)
    out.append(_finish("matina_necklace_red", "UpperTorso", CRIMSON_HEX, np.asarray(RV) - utc, RF,
                       roughness=0.95, specular=0.05, layer="dress", acc_id=920403))
    return out


def _build_earrings():
    V, F = [], []
    for s in (-1.0, 1.0):
        _add_ellipsoid(V, F, [s * 0.635, -0.150, -0.005], 0.030, seg=6, rings=3)
        _add_ellipsoid(V, F, [s * 0.640, -0.200, -0.005], (0.022, 0.038, 0.022), seg=6, rings=3)
        _add_ellipsoid(V, F, [s * 0.645, -0.285, -0.005], (0.072, 0.085, 0.072), seg=8, rings=4)
        _add_ellipsoid(V, F, [s * 0.645, -0.390, -0.005], 0.034, seg=6, rings=3)
        for dx in (-0.050, 0.050):
            _add_ellipsoid(V, F, [s * 0.645 + dx, -0.368, -0.005], 0.022, seg=6, rings=3)
    return _finish("matina_earrings_gold", "Head", GOLD_HEX, V, F,
                   roughness=0.50, specular=0.35, metallic=1.0, layer="dress", acc_id=920404)


def _wrist_frames(parts, side):
    la = parts[side + "LowerArm"]
    lc = np.asarray(la["center"], dtype=np.float64)
    W = np.asarray(la["verts"], dtype=np.float64) + lc
    wrist = np.asarray(parts[side + "Hand"]["pivot"], dtype=np.float64)
    elbow = np.asarray(la["pivot"], dtype=np.float64)
    axis = elbow - wrist
    axis /= np.linalg.norm(axis)
    frames = []
    for d in (0.045, 0.092, 0.140):
        s = (W - wrist) @ axis
        P = W[np.abs(s - d) < 0.06]
        base = wrist + axis * d
        rel = P - base
        rel = rel - np.outer(rel @ axis, axis)
        c_off = np.median(rel, axis=0)
        rad = float(np.percentile(np.linalg.norm(rel - c_off, axis=1), 98)) + 0.022
        frames.append((base + c_off, axis, rad))
    return frames, lc


def _build_bangles(parts):
    out = []
    for side, aid, nm in (("Left", 920405, "matina_bangle_left"), ("Right", 920406, "matina_bangle_right")):
        frames, lc = _wrist_frames(parts, side)
        V, F = [], []
        for c, axis, rad in frames:
            _add_torus(V, F, c, axis, rad, 0.016, seg=18, sides=5)
        out.append(_finish(nm, side + "LowerArm", GOLD_HEX, np.asarray(V) - lc, F,
                           roughness=0.50, specular=0.35, metallic=1.0, layer="dress", acc_id=aid))
    return out


def _build_flower():
    c = np.array([-0.640, 0.050, -0.430])
    n = np.array([-0.817, 0.03, -0.575])
    n /= np.linalg.norm(n)
    u = np.cross(np.array([0.0, 1.0, 0.0]), n)
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    V, F = [], []
    for count, dist, radii, lift in ((8, 0.072, (0.074, 0.040, 0.022), 0.012),
                                     (6, 0.048, (0.048, 0.028, 0.020), 0.030)):
        for k in range(count):
            a = 2.0 * math.pi * (k + 0.5 * (count == 6)) / count
            dirv = math.cos(a) * u + math.sin(a) * v
            perp = np.cross(n, dirv)
            _add_ellipsoid(V, F, c + dirv * dist + n * lift, radii, seg=6, rings=3,
                           frame=np.stack([dirv, perp, n], axis=0))
    return _finish("matina_flower", "Head", CRIMSON_HEX, V, F, roughness=0.95, specular=0.05, layer="hair",
                   acc_id=920409)


def build_accessories(parts, outdir):
    """Matina's braided matte hair, long Haku Patasi skirt, patuka, shawl, flower, and gold/red jewellery."""
    import r15_clothes

    sk = r15_clothes._build_pleated_skirt(parts, SKIRT_SPEC, "matina")[0]
    assert len(sk["faces"]) == 3072, len(sk["faces"])
    _wrap_skirt_uvs(sk)
    sk.update(name="matina_skirt3d", texture=SKIRT_TEX, tint=[1.0, 1.0, 1.0],
              roughness=0.95, specular=0.05, metallic=0.0, layer="dress", layer_order=1)
    assert sk["id"] == 920301

    torso_fn, body_fn = _radial_fns(parts, sk)
    patuka = _build_patuka(parts, torso_fn)
    shawl = _build_shawl(parts, torso_fn, body_fn)
    hair = _build_braid2_hair(parts, outdir)
    neckwear = _build_neckwear(parts, torso_fn, body_fn)
    earrings = _build_earrings()
    bangles = _build_bangles(parts)
    flower = _build_flower()
    accs = hair + [sk, patuka, shawl] + neckwear + [earrings] + bangles + [flower]
    assert len({a["name"] for a in accs}) == len(accs), [a["name"] for a in accs]
    assert len({a["id"] for a in accs}) == len(accs), [a["id"] for a in accs]
    return accs


def layer_manifest(accessories, face_source):
    """Ordered bottom->top layers: body, dress, hair."""
    import matina_paint as mp

    head_files = ["limb_head.png"] + [f"limb_head_{e}.png" for e in mp.EXPRESSIONS[1:]]
    dress_accs = [a for a in accessories if a.get("layer") == "dress"]
    hair_accs = [a for a in accessories if a.get("layer") == "hair"]
    dress_tex = []
    for a in dress_accs:
        if a.get("texture") and a["texture"] not in dress_tex:
            dress_tex.append(a["texture"])
    layers = [
        {
            "layer": 1, "name": "body",
            "parts": list(_BODY_LAYER_PARTS),
            "textures": head_files + ["limb_body.png"],
            "pieces": [
                "delivered matina face pack: nine expressions converted to 1024x1024 RGB PNGs "
                "(neutral, blink, happy, smirk, angry, shocked, sad, talking_a, talking_o), each with the red tika baked at forehead centre",
                "skin #FDBA94 on face, neck, upper chest, forearms/hands, bare legs and ankles/feet tops",
            ],
            "accessories": [],
        },
        {
            "layer": 2, "name": "dress",
            "parts": list(_DRESS_LAYER_PARTS),
            "textures": ["limb_body.png"] + [t for t in dress_tex if t != SKIRT_TEX] + [SKIRT_TEX],
            "pieces": [
                "fitted red woven long-sleeve choli with gold trim, dark diagonal chest wrap and V-neck skin",
                "3D ankle-length black Haku Patasi wrap skirt matina_skirt3d (drop 2.03, flare 0.40, 3072 tris) with red geometric diamond borders "
                "painted in acc_matina_skirt.png and diagonal front wrap borders",
                "crimson woven patuka sash (two overlapping wraps around the waist, matina_patuka) textured from acc_matina_patuka.png",
                "ivory shawl with red woven borders (matina_shawl): front diagonal drape + long viewer-right side/back tail, textured from acc_matina_shawl.png",
                "black flats with red geometric woven trim and deep-black soles",
            ],
            "accessories": [{"id": a["id"], "name": a["name"], "part": a["part"]} for a in dress_accs],
        },
        {
            "layer": 3, "name": "hair",
            "textures": [HAIR_TEX],
            "pieces": [
                "supplied Braid2 hair mesh at its native 1.0 size (acc_hair_matina_braid.png, matte black), geometry untouched: near-centre-parted "
                "crown with volume, side-swept curtain bangs, long face-framing locks both sides, and one thick side braid on the viewer-right side; no bun",
                "separate matina_hair_scalp_core cover patch (620 tris) in the same hair texture fully covering the nape/back/sides of the lower head "
                "so no skin shows beneath the hair cap, without resizing the 6009-tri hair mesh, plus the red flower near the viewer-right ear",
            ],
            "accessories": [{"id": a["id"], "name": a["name"], "part": a["part"]} for a in hair_accs],
        },
    ]
    return {"order": [l["name"] for l in layers], "face_source": face_source, "layers": layers}


def write_spec(av, face_source):
    """Write avatars_r15/matina.json and return the spec dict."""
    import matina_paint as mp

    spec = {
        "id": "matina",
        "engine_name": NAME,
        "display_name": "Matina",
        "aliases": ["Love"],
        "meaning": "Matina = Love (Prem); channel Matina Katha = Prem Katha",
        "rig": "R15",
        "age": 18,
        "role_r6": "Matina - original",
        "engine_build": {
            "body_recipe": "real avatar-cookbook R15 recipe: Studio-export animegirl.gltf + animegirl1 OBJ -> 15 parts, "
                           "Prashna-template lower arms, hourglass bust/waist pass, inward leg slide; "
                           "test-proven equal to the Coco body geometry",
            "body_reference": "coco_r15/avatar.json is the read-only geometry test oracle only; no Coco texture, accessory, "
                              "face, hair or colour is reused",
            "face_source": face_source,
            "face": dict(mp.FACE_FILES),
            "skin": mp.SKIN_HEX,
            "shoes": mp.SHOES_HEX,
            "hair_style": "matina_hair_braid",
            "hair_color": HAIR_HEX,
            "outfit": "Newari matte look on 916x568 painted atlas (tools/matina_paint.py): red woven long-sleeve choli with gold trim "
                      "and dark diagonal chest wrap, bare skin legs, black flats with red geometric woven trim; 3D ankle-length black "
                      "Haku Patasi wrap skirt matina_skirt3d (drop 2.03, flare 0.40) with red woven geometric diamond hem and diagonal wrap borders; "
                      "crimson woven patuka sash matina_patuka; ivory shawl matina_shawl with red borders (front diagonal drape + long "
                      "viewer-right side/back tail); gold choker, gold/red beaded necklaces with oval medallion pendant, gold jhumka earrings, "
                      "three gold bangles per wrist, red flower at the viewer-right ear; matte finish (roughness 0.95 / "
                      "specular 0.05 / metallic 0.0) on cloth/hair/skin and gold satin (roughness 0.50 / metallic 1.0) on gold",
            "hair_detail": "supplied Braid2 hair mesh at its native 1.0 size (no scale-up; acc_hair_matina_braid.png, #141218, mirrored, "
                           "offset 0,-0.13,+0.06), geometry untouched: matte-black near-centre-parted crown with volume, side-swept curtain bangs, "
                           "long face-framing locks both sides, and one thick side braid on the viewer-right side (no bun), unchanged 6009-tri "
                           "supplied mesh; the exposed nape/lower-back skin is covered by a separate 620-tri matina_hair_scalp_core patch in the "
                           "same hair texture that hugs the Head mesh (hair mesh not resized or enlarged); "
                           "matina_hair_braid (910100) + matina_hair_scalp_core (910101)",
            "tika": "red tika baked into all nine face PNGs at forehead centre (512,338), radius 26",
            "skirt": dict(SKIRT_SPEC),
            "layers": av["layers"],
            "catalog_items": {},
            "build": "python3 tools/matina_build.py",
            "preview": "python3 tools/matina_build.py --render "
                       "/mnt/c/Users/gauta/AppData/Local/Temp/opencode/matina_r15_preview --res 900 --samples 12",
            "note": "body parts are grouped by layer in avatar.json['layers'] and "
                    "assets/avatars_r15/matina_r15/layer_manifest.json; layers apply bottom -> top: body, dress, hair",
        },
    }
    os.makedirs(os.path.join(ROOT, "avatars_r15"), exist_ok=True)
    with open(os.path.join(ROOT, "avatars_r15", "matina.json"), "w", encoding="utf8") as f:
        json.dump(spec, f, indent=2, ensure_ascii=False)
    return spec


def build_matina(face_dir=None):
    """Build assets/avatars_r15/matina_r15 and avatars_r15/matina.json; returns the output folder."""
    import matina_paint as mp

    os.makedirs(OUT, exist_ok=True)
    parts, fmin = build_body_parts()

    mp.paint_body_atlas(parts).save(os.path.join(OUT, "limb_body.png"), optimize=True)

    face_dir_abs = mp.resolve_face_dir(face_dir)
    faces = mp.load_face_textures(face_dir_abs)
    face_source = "user:" + face_dir_abs
    mp.paint_face_set(OUT, faces)

    mp.paint_skirt_texture().save(os.path.join(OUT, SKIRT_TEX), optimize=True)
    mp.paint_patuka_texture().save(os.path.join(OUT, PATUKA_TEX), optimize=True)
    mp.paint_shawl_texture().save(os.path.join(OUT, SHAWL_TEX), optimize=True)

    accessories = build_accessories(parts, OUT)

    foot_ys = [parts[fn]["center"][1] + min(v[1] for v in parts[fn]["verts"]) for fn in ("LeftFoot", "RightFoot")]
    fmin2 = min(foot_ys)
    assert abs(fmin2 - fmin) < 1e-9, (fmin2, fmin)
    head_c = parts["Head"]["center"]
    head_top = head_c[1] + max(v[1] for v in parts["Head"]["verts"])

    meta = {
        "name": NAME,
        "rig_type": "R15",
        "gender": "female",
        "preset": "custom",
        "jaw_style": "soft_fem",
        "hair_style": "matina_hair_braid",
        "total_height": round(head_top - fmin, 4),
        "eye_height": round(head_c[1] - fmin, 4),
        "hip_height": round(-fmin, 4),
        "foot_min_z": 0.0,
        "root_offset_z": round(-fmin, 5),
        "expressions": list(mp.EXPRESSIONS),
        "joints": list(R15),
    }
    with open(os.path.join(OUT, "rig_meta.json"), "w", encoding="utf8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    layers = layer_manifest(accessories, face_source)
    with open(os.path.join(OUT, "layer_manifest.json"), "w", encoding="utf8") as f:
        json.dump(layers, f, indent=2, ensure_ascii=False)

    av = {
        "name": NAME,
        "rig": "R15",
        "rig_type": "R15",
        "root_part": "LowerTorso",
        "height": 1.0,
        "parts": parts,
        "accessories": accessories,
        "foot_min_y": round(fmin, 5),
        "face_source": face_source,
        "layers": layers,
    }
    with open(os.path.join(OUT, "avatar.json"), "w", encoding="utf8") as f:
        json.dump(av, f, separators=(",", ":"), ensure_ascii=False)
    write_spec(av, face_source)
    return OUT


def render_matina(outdir=None, res=900, samples=12):
    """Render front/q30/side/back full+close previews through bounce/tools/thumb_blender.py."""
    import subprocess

    outdir = outdir or PREVIEW
    os.makedirs(outdir, exist_ok=True)
    views = {"front": 0.0, "q30": 0.55, "side": 1.5708, "back": 3.14159}
    chars = {name: dict(avatar=NAME, joints={}, face=None, yaw=yaw, cam_az=0.0, z=0.0)
             for name, yaw in views.items()}
    job = dict(mode="render", chars=chars, joint_order={}, out=outdir, res=res, samples=samples,
               engine="eevee", look="gfx", fur=False)
    job_path = os.path.join(outdir, "_job.json")
    with open(job_path, "w", encoding="utf8") as f:
        json.dump(job, f, indent=1)
    r = subprocess.run(
        ["/usr/bin/blender", "-b", "--python", os.path.join(ROOT, "bounce", "tools", "thumb_blender.py"), "--", job_path],
        capture_output=True, text=True,
    )
    if "THUMBS DONE" not in r.stdout:
        raise RuntimeError("render failed:\n" + r.stdout[-2000:] + "\n" + r.stderr[-2000:])
    for line in r.stdout.splitlines():
        if line.startswith("WROTE"):
            print(line)
    return outdir


def main():
    import argparse

    ap = argparse.ArgumentParser(description="Build Matina R15 avatar (cookbook body + own face/outfit/hair).")
    ap.add_argument("--faces", default=None, help="folder containing the nine delivered matina face JPEGs")
    ap.add_argument("--render", default=None, help="render preview dir (front/q30/side/back)")
    ap.add_argument("--res", type=int, default=900)
    ap.add_argument("--samples", type=int, default=12)
    args = ap.parse_args()
    out = build_matina(args.faces)
    print("built:", out)
    if args.render:
        render_matina(args.render, res=args.res, samples=args.samples)


if __name__ == "__main__":
    main()

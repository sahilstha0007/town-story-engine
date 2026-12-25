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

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
SKIRT_SPEC = {"skirt_color": "#141115", "skirt_drop": 1.10, "skirt_flare": 0.40}
SKIRT_TEX = "acc_matina_skirt.png"
HAIR_STYLE = "messy_bun"
HAIR_COLOR = "#141218"
HAIR_SCALE = 1.0
PREVIEW = "/mnt/c/Users/gauta/AppData/Local/Temp/opencode/matina_r15_preview"
_BODY_LAYER_PARTS = ["Head", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand"]
_DRESS_LAYER_PARTS = ["UpperTorso", "LowerTorso", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
                      "RightUpperLeg", "RightLowerLeg", "RightFoot"]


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


def build_accessories(parts, outdir):
    """Matina's hair (messy bun, two accessories) and 3D pleated skirt."""
    import r15_clothes
    import r15_hair_styles

    hair = r15_hair_styles.build_hair(HAIR_STYLE, HAIR_COLOR, HAIR_SCALE, outdir, name_prefix="matina")
    assert [a["name"] for a in hair] == ["matina_hair_manhwa", "matina_hair_scalp_core"], [a["name"] for a in hair]
    assert [a["id"] for a in hair] == [910100, 910101]
    assert all(a["texture"] == "acc_hair_matina.png" for a in hair)
    assert os.path.isfile(os.path.join(outdir, "acc_hair_matina.png"))
    for a in hair:
        a["layer"], a["layer_order"] = "hair", 1

    sk = r15_clothes._build_pleated_skirt(parts, SKIRT_SPEC, "matina")[0]
    assert len(sk["faces"]) == 3072, len(sk["faces"])
    _wrap_skirt_uvs(sk)
    sk.update(name="matina_skirt3d", texture=SKIRT_TEX, tint=[1.0, 1.0, 1.0],
              roughness=0.80, specular=0.25, layer="dress", layer_order=1)
    assert sk["id"] == 920301
    accs = hair + [sk]
    assert len({a["name"] for a in accs}) == 3
    return accs


def layer_manifest(accessories, face_source):
    """Ordered bottom->top layers: body, dress, hair."""
    import matina_paint as mp

    head_files = ["limb_head.png"] + [f"limb_head_{e}.png" for e in mp.EXPRESSIONS[1:]]
    skirt = next(a for a in accessories if a["name"] == "matina_skirt3d")
    hair = [a for a in accessories if a.get("layer") == "hair"]
    layers = [
        {
            "layer": 1, "name": "body",
            "parts": list(_BODY_LAYER_PARTS),
            "textures": head_files + ["limb_body.png"],
            "pieces": [
                "delivered matina face pack: nine expressions converted to 1024x1024 RGB PNGs "
                "(neutral, blink, happy, smirk, angry, shocked, sad, talking_a, talking_o)",
                "flat #FDBA94 skin on arms, hands, synthesized lower arms, neck and upper chest",
            ],
            "accessories": [],
        },
        {
            "layer": 2, "name": "dress",
            "parts": list(_DRESS_LAYER_PARTS),
            "textures": ["limb_body.png", SKIRT_TEX],
            "pieces": [
                "fitted black Newar bodice with red woven neckline and waist trim; short black cap sleeves with red woven hems",
                "3D knee-length pleated skirt matina_skirt3d (drop 1.10, flare 0.40, 3072 tris) with red woven hem border and waistband",
                "opaque black tights; black flats with thin red trim and deep-black soles",
            ],
            "accessories": [{"id": skirt["id"], "name": skirt["name"], "part": skirt["part"]}],
        },
        {
            "layer": 3, "name": "hair",
            "textures": ["acc_hair_matina.png"],
            "pieces": [
                "procedural black messy bun (r15_hair_styles messy_bun, #141218): bangs, side locks, bun, matte scalp core",
            ],
            "accessories": [{"id": a["id"], "name": a["name"], "part": a["part"]} for a in hair],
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
            "hair_style": HAIR_STYLE,
            "hair_color": HAIR_COLOR,
            "outfit": "tools/matina_paint.py painted 916x568 atlas: fitted black Newar bodice with red woven neckline and waist trim, "
                      "short black cap sleeves with red woven hems, opaque black tights, black flats with thin red trim; "
                      "plus 3D knee-length pleated skirt matina_skirt3d with red woven hem border and waistband",
            "hair_detail": "procedural black messy bun (r15_hair_styles messy_bun, #141218): bangs, side locks, bun and matte scalp core; "
                           "matina_hair_manhwa (910100) + matina_hair_scalp_core (910101)",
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
        "hair_style": "matina_hair_manhwa",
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
